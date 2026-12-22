"""SFTP servers as folders: ``sftp://user@host:port/path`` behind the common ``FileSystem`` interface.

Every window, viewer, search and copy command that works on a local folder works on these paths, because they only ever talk to the
interface. A server is a *session* (a live connection, made by ``sshlink.connect`` after the owner agreed to the host key and gave a
password); a path of a server that is not connected raises ``NotConnected`` (a ``ConnectionError``) and the window offers to connect.
A connection can be read-only (the default for a new one): then every write, rename and delete is refused here, whatever a command asks.

There is no recycle bin on a server: a delete is permanent, and ``is_remote`` tells the operations layer so that it can say so.
"""
from __future__ import annotations

import errno
import posixpath
import threading
from dataclasses import dataclass
from typing import Optional

from . import remote_commands
from .rcloneclient import BIN_SERVICES
from .sftp_proto import SftpClient, SftpReadFile, SftpWriteFile
from .vfs import Entry, FileSystem, NotWritable


def _close_quietly(client) -> None:
    try:
        client.close()
    except Exception:                    # a client of a dead server may fail in any way while it closes; nobody waits for the answer
        pass

SCHEME = "sftp"
ROOT = "sftp://"
SCHEMES = ("sftp", "scp", "webdav", "ftp", "opds", "subsonic", "gdrive", "rclone")   # rclone: rcloneclient.py; gdrive: gdriveclient.py; sftp: the SFTP service; scp: a shell on the server (shellclient.py); webdav: davclient.py


class NotConnected(ConnectionError):
    """The path belongs to a server there is no connection to (yet, or any more)."""

    def __init__(self, authority: str) -> None:
        super().__init__(f"not connected to {authority}")
        self.authority = authority


def scheme_of(path: str) -> str:
    """``sftp`` or ``scp`` for the path of a server (``sftp`` when it names neither)."""
    head = path.partition("://")[0]
    return head if head in SCHEMES else SCHEME


def split_path(path: str) -> tuple:
    """``(authority, remote path)`` of ``sftp://user@host:22/a/b`` (or ``scp://...``); the remote path always starts with ``/``."""
    rest = path.partition("://")[2] if path.partition("://")[0] in SCHEMES else path
    authority, slash, tail = rest.partition("/")
    return authority, posixpath.normpath("/" + tail) if tail.strip("/") else "/"


def make_path(authority: str, remote: str, scheme: str = SCHEME) -> str:
    return f"{scheme}://" + authority + (remote if remote.startswith("/") else "/" + remote)


@dataclass
class Session:
    authority: str
    client: SftpClient
    read_only: bool = True
    base: str = ""                    # a prefix put before every remote path (a fixed folder the whole session lives in)
    home: str = "/"                   # where the server put us at login: where the connection opens
    scheme: str = SCHEME              # which kind of connection: sftp, or scp (a shell)
    service: str = ""                 # rclone: the kind of cloud service (onedrive, s3 ...)
    commands: object = None           # a shell on the server for checksums and copies there, when the owner allows commands (remote_commands.py)

    def remote(self, remote_path: str) -> str:
        return (self.base.rstrip("/") + remote_path) if self.base else remote_path

    def local(self, remote_path: str) -> str:
        """The virtual path for a path the server gave back (the inverse of ``remote``)."""
        if self.base and remote_path.startswith(self.base.rstrip("/")):
            return remote_path[len(self.base.rstrip("/")):] or "/"
        return remote_path

    @property
    def alive(self) -> bool:
        return not self.client.closed


def _entry(session: Session, folder: str, name: str, attrs, size_of_link=None) -> Entry:
    is_link = attrs.is_link
    is_dir = attrs.is_dir
    path = make_path(session.authority, posixpath.join(folder, name), session.scheme)
    return Entry(name, path, is_dir, 0 if is_dir else attrs.size, float(attrs.mtime), is_link, attrs=attrs.perm & 0o7777,
                 atime=float(attrs.atime))


APPENDING_SCHEMES = ("sftp", "scp", "ftp")


class SftpFileSystem(FileSystem):
    writable = True
    sep = "/"
    case_sensitive = True
    is_remote = True                  # no recycle bin, slow, may drop: the operations layer asks

    def __init__(self, scheme: str = SCHEME) -> None:
        self.scheme = scheme
        # reconnect(authority) -> a new Session, or None: set by the window and the assistant (sshlink.reconnect_session), so a session that
        # died mid-job is made again from the saved login, never with a question (copy plan step 1)
        self.reconnect = None
        self._reconnect_lock = threading.Lock()
        self.sessions: dict = {}

    # sessions -------------------------------------------------------------------------------------------------------------------------
    def add_session(self, session: Session) -> None:
        old = self.sessions.get(session.authority)
        self.sessions[session.authority] = session
        if old is not None and old is not session:
            old.client.close()
            if old.commands is not None and old.commands is not old.client:
                old.commands.close()                             # the shell for commands on the server goes with it, as in drop

    def drop(self, authority: str, wait: bool = True) -> None:
        """Forget the connection to ``authority`` and close it. A request stuck on a dead server holds the client until its timeout
        (up to a minute), and closing waits for it: with ``wait=False`` the closing happens on a thread of its own, so a window that
        disconnects never waits; the connection is gone from ``sessions`` at once either way."""
        session = self.sessions.pop(authority, None)
        if session is None:
            return
        clients = [session.client] + ([session.commands] if session.commands is not None and session.commands is not session.client else [])
        for client in clients:                                    # the shell for commands on the server goes with it
            if wait:
                client.close()
            else:
                threading.Thread(target=_close_quietly, args=(client,), daemon=True, name="dossier-disconnect").start()

    def connected(self, authority: str) -> bool:
        s = self.sessions.get(authority)
        return s is not None and s.alive

    def _session(self, path: str) -> tuple:
        authority, remote = split_path(path)
        session = self.sessions.get(authority)
        if session is not None and not session.alive and self.reconnect is not None:
            session = self._reconnected(authority, session)
        if session is None or not session.alive:
            raise NotConnected(authority)
        return session, remote

    def _reconnected(self, authority: str, dead: Session):
        """A session that was connected and died: made again from the saved login (one thread at a time; the others find it done). A
        network that is still away raises ConnectionResetError, so the copy waits and tries again; a login that needs a question gives
        None (NotConnected: nothing to wait for)."""
        with self._reconnect_lock:
            current = self.sessions.get(authority)
            if current is not dead:                                # made again by another thread, or the owner disconnected: never undo that
                return current if current is not None and current.alive else None
            fresh = self.reconnect(authority)
            if fresh is None:
                self.drop(authority)                               # refused once is enough: no login per file (a server bans for that)
                return None
            fresh.read_only = dead.read_only                       # the switch as the owner left it, even if changed since connecting
            self.add_session(fresh)
            return fresh

    def is_writable(self, path: str) -> bool:
        authority, _remote = split_path(path)
        session = self.sessions.get(authority)
        return session is not None and session.alive and not session.read_only

    def has_bin(self, path: str) -> bool:
        session = self.sessions.get(split_path(path)[0])
        return session is not None and session.service in BIN_SERVICES

    def _need_write(self, path: str):
        session, remote = self._session(path)
        if session.read_only:
            raise NotWritable(path)
        return session, remote

    # path functions ---------------------------------------------------------------------------------------------------------------------
    @property
    def root(self) -> str:
        return f"{self.scheme}://"

    def join(self, base: str, *parts: str) -> str:
        authority, remote = split_path(base)
        for part in parts:
            if part.strip("/"):
                remote = posixpath.join(remote, part.strip("/"))
        return make_path(authority, remote, self.scheme)

    def basename(self, path: str) -> str:
        authority, remote = split_path(path)
        return posixpath.basename(remote) or authority

    def dirname(self, path: str) -> str:
        authority, remote = split_path(path)
        return make_path(authority, posixpath.dirname(remote) or "/", self.scheme)

    def is_root(self, path: str) -> bool:
        return split_path(path)[1] == "/"

    def parent(self, path: str) -> Optional[str]:
        return None if self.is_root(path) else self.dirname(path)

    # the contract -----------------------------------------------------------------------------------------------------------------------
    def list(self, path: str) -> list:
        session, remote = self._session(path)
        names = session.client.listdir(session.remote(remote))
        out = []
        for n in names:
            entry = _entry(session, remote, n.name, n.attrs)
            if n.attrs.is_link:                              # a link to a folder is a folder to the person looking
                try:
                    target = session.client.stat(session.remote(posixpath.join(remote, n.name)))
                    entry = _entry(session, remote, n.name, target)
                    entry = Entry(entry.name, entry.path, entry.is_dir, entry.size, entry.mtime, True, attrs=entry.attrs, atime=entry.atime)
                except OSError:
                    pass                                      # a broken link stays a link
            out.append(entry)
        return out

    def stat(self, path: str) -> Entry:
        session, remote = self._session(path)
        attrs = session.client.stat(session.remote(remote))
        name = posixpath.basename(remote) or session.authority
        return _entry(session, posixpath.dirname(remote), name, attrs) if remote != "/" else \
            Entry(name, make_path(session.authority, "/", session.scheme), True, 0, float(attrs.mtime), False, attrs=attrs.perm & 0o7777)

    def open_read(self, path: str):
        session, remote = self._session(path)
        attrs = session.client.stat(session.remote(remote))
        return SftpReadFile(session.client, session.remote(remote), attrs.size)

    def mkdir(self, path: str, *, parents: bool = False, exist_ok: bool = False) -> None:
        session, remote = self._need_write(path)
        if parents:
            chain, cur = [], remote
            while cur not in ("/", ""):
                chain.append(cur)
                cur = posixpath.dirname(cur)
            for part in reversed(chain):
                try:
                    session.client.mkdir(session.remote(part))
                except OSError:
                    if not self._is_dir(session, part):
                        raise
            return
        try:
            session.client.mkdir(session.remote(remote))
        except OSError:
            if exist_ok and self._is_dir(session, remote):
                return
            if self._exists(session, remote):
                raise FileExistsError(remote)
            raise

    @staticmethod
    def _exists(session: Session, remote: str) -> bool:
        try:
            session.client.stat(session.remote(remote))
            return True
        except OSError:
            return False

    @staticmethod
    def _is_dir(session: Session, remote: str) -> bool:
        try:
            return session.client.stat(session.remote(remote)).is_dir
        except OSError:
            return False

    def rename(self, src: str, dst: str, *, overwrite: bool = False) -> None:
        session, rsrc = self._need_write(src)
        session2, rdst = self._session(dst)
        if session2 is not session:
            raise OSError(errno.EXDEV, "a rename cannot go from one server to another")
        if not overwrite and self._exists(session, rdst):
            raise FileExistsError(dst)
        session.client.rename(session.remote(rsrc), session.remote(rdst), overwrite=overwrite)

    # work on the server itself (remote_commands.py) ----------------------------------------------------------------------------------
    def copy_on_server(self, src: str, dst: str) -> bool:
        """Copy ``src`` to the new name ``dst`` with a command on the server, when both are on one server that allows commands."""
        try:
            session, rsrc = self._session(src)
            session2, rdst = self._need_write(dst)
        except OSError:
            return False
        if session2 is not session or session.commands is None:
            return False
        return remote_commands.copy(session.commands, session.remote(rsrc), session.remote(rdst))

    def sha256_on_server(self, path: str) -> Optional[str]:
        """The SHA-256 of ``path`` worked out on the server, or None (commands not allowed, or no sha256sum there)."""
        try:
            session, remote = self._session(path)
        except OSError:
            return None
        return remote_commands.sha256(session.commands, session.remote(remote)) if session.commands is not None else None

    def remove(self, path: str) -> None:
        session, remote = self._need_write(path)
        attrs = session.client.stat(session.remote(remote), follow=False)
        if attrs.is_dir:
            session.client.rmdir(session.remote(remote))
        else:
            session.client.remove(session.remote(remote))

    def open_write(self, path: str, *, exclusive: bool = False):
        session, remote = self._need_write(path)
        return SftpWriteFile(session.client, session.remote(remote), exclusive)

    def can_append(self, path: str) -> bool:
        # SFTP, a shell (SCP) and FTP (APPE) write on from a file's end; WebDAV and Google Drive (which share this class) cannot
        return self.scheme in APPENDING_SCHEMES

    def open_append(self, path: str):
        session, remote = self._need_write(path)
        return SftpWriteFile(session.client, session.remote(remote), append=True)

    def make_twin(self, path: str, twin: str) -> bool:
        session, remote = self._need_write(path)
        make_like = getattr(session.client, "make_like", None)          # SFTP and a shell: the others cannot keep the owner
        if make_like is None or session.client.stat(session.remote(remote), follow=False).is_link:
            return False
        new = session.remote(split_path(twin)[1])
        try:
            make_like(session.remote(remote), new)
            return True
        except ConnectionError:
            raise
        except OSError:                                                  # no right to make files there, or to give them that owner
            try:
                session.client.remove(new)
            except OSError:
                pass
            return False

    def set_mtime(self, path: str, mtime: float) -> None:
        session, remote = self._need_write(path)
        session.client.set_mtime(session.remote(remote), mtime)

