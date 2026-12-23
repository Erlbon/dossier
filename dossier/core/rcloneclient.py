"""Cloud services as folders through rclone (MIT): ``rclone://<remote>/path`` behind the same calls ``SftpFileSystem`` already knows.

rclone knows about 70 services (OneDrive, Dropbox, S3, Backblaze B2 ...). Dossier runs its program, never links it
(the owner, 2026-12-22, cards 130-135, all as recommended):

* **130A:** the program is found on the PATH or in ``tools`` of the settings folder; on Windows the pinned release is offered
  for download and kept only when its checksum matches. It is never bundled.
* **131A:** the connections are in Dossier's own rclone file in the settings folder, never the owner's ``rclone.conf``. rclone
  encrypts that file itself; the key is kept in the system's password store. Tokens that rclone refreshes land in the same file.
* **132A:** a new connection is made from rclone's own list of services and their settings (``providers``); rclone starts the
  browser sign-in.
* **134A:** every copy goes through Dossier's copy engine (``transfer.copy_file``): reads are range requests, a write is made in a
  temporary file and uploaded when the file is closed, as for Google Drive.
* **135A:** one ``rclone rcd`` per connected remote, on 127.0.0.1 only, behind a password made fresh for each start. It ends when
  the connection is closed.
"""
from __future__ import annotations

import base64
import errno
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from typing import Callable, Optional

from .platform import IS_WINDOWS, find_program, no_window_flags
from .progress import check
from .sftp_proto import (EXCL_FLAG, FAILURE, NO_SUCH_FILE, PERMISSION_DENIED, S_IFDIR, S_IFREG, WRITE_FLAG, Attrs, Name, SftpError,
                         error_for)
from .spacemap import fetch_checked

# The pinned program (rclone.org, MIT): Windows amd64. The checksum is of the zip, as rclone publishes it in SHA256SUMS.
RCLONE_VERSION = "1.76.1"
RCLONE_URL = f"https://downloads.rclone.org/v{RCLONE_VERSION}/rclone-v{RCLONE_VERSION}-windows-amd64.zip"
RCLONE_SHA256 = "dd427474e0cdb8bf1461c742340c893f153ec7bede92e5c1c80659248ec1dfa8"
RCLONE_ZIP_SIZE = 31728496
RCLONE_PAGE = "https://rclone.org/downloads/"
INSTALL_HINT = ("Install rclone from rclone.org/downloads (or with your package manager), then add the cloud service again.")
KEY_ACCOUNT = "rclone-config"
BIN_SERVICES = ("onedrive", "dropbox", "box")        # 133B: services that keep a deleted file for a while; every other one says permanent
START_SECONDS = 15
STOP_SECONDS = 3


def tools_dir(settings_dir: str) -> str:
    return os.path.join(settings_dir, "tools")


def find_rclone(tools: str = "", which: Callable = find_program) -> str:
    """rclone's program, ``""`` when there is none: one on the PATH first, then the one downloaded into ``tools``."""
    found = which("rclone")
    if found:
        return found
    exe = os.path.join(tools, "rclone.exe" if IS_WINDOWS else "rclone") if tools else ""
    return exe if exe and os.path.isfile(exe) else ""


def can_download() -> bool:
    return IS_WINDOWS


def download_rclone(dest_dir: str, progress: Optional[Callable[[int, int], None]] = None, cancel=None, urlopen=None,
                    url: str = RCLONE_URL, sha256: str = RCLONE_SHA256) -> str:
    """Fetch the pinned release into ``dest_dir`` and take ``rclone.exe`` out of it; the path of the program. The zip is kept only
    when its checksum matches."""
    archive = os.path.join(dest_dir, "rclone.zip")
    fetch_checked(url, archive, sha256, RCLONE_ZIP_SIZE, "rclone", progress, cancel, urlopen)
    final = os.path.join(dest_dir, "rclone.exe")
    try:
        with zipfile.ZipFile(archive) as z:
            member = next(n for n in z.namelist() if n.endswith("/rclone.exe") or n == "rclone.exe")
            with z.open(member) as src, open(final + ".part", "wb") as out:
                shutil.copyfileobj(src, out)
        os.replace(final + ".part", final)
    finally:
        for leftover in (archive, final + ".part"):
            if os.path.exists(leftover):
                os.remove(leftover)
    return final


# the settings file and its key -------------------------------------------------------------------------------------------------------
def config_path(settings_dir: str) -> str:
    return os.path.join(settings_dir, "rclone.conf")


def config_key(get_secret: Callable, set_secret: Callable, conf: str) -> str:
    """The key of Dossier's rclone file ``conf``, from the system's password store (made and kept there the first time). Empty when
    this computer has no password store: then nothing can be kept safely. An existing file whose key does not come back is an
    error: the store may only be locked for the moment, and a new key would replace the one that opens the file."""
    key = get_secret(KEY_ACCOUNT)
    if not key:
        if os.path.isfile(conf):
            raise OSError("The key to your cloud connections could not be read from the system's password store, so nothing was changed. "
                          "Try again, or restart the computer. If the key is really gone, the connections cannot be opened any more: "
                          f"delete {conf} to start over.")
        key = secrets.token_urlsafe(32)
        if not set_secret(KEY_ACCOUNT, key):
            return ""
    return key


def _env(conf: str, key: str) -> dict:
    return {**os.environ, "RCLONE_CONFIG": conf, "RCLONE_CONFIG_PASS": key, "DOSSIER_RCLONE_KEY": key}


def _run(exe: str, args: list, conf: str, key: str, cancel=None, timeout: Optional[float] = None) -> str:
    """One rclone command with the key in its environment (never on its command line). Its output, or the message of its failure
    as an ``OSError``. A cancel ends the program."""
    proc = subprocess.Popen([exe, "--config", conf] + args, env=_env(conf, key), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, creationflags=no_window_flags())
    box: dict = {}
    thread = threading.Thread(target=lambda: box.update(out=proc.communicate()), daemon=True)
    thread.start()
    waited = 0.0
    while thread.is_alive():
        thread.join(0.2)
        waited += 0.2
        if (cancel is not None and getattr(cancel, "cancelled", False)) or (timeout is not None and waited > timeout):
            proc.kill()
            thread.join()
            raise InterruptedError("cancelled")
    out, err = box["out"]
    if proc.returncode:
        raise OSError(_last_error(err.decode("utf-8", "replace")) or f"rclone stopped with code {proc.returncode}")
    return out.decode("utf-8", "replace")


def _last_error(text: str) -> str:
    lines = [ln for ln in text.splitlines() if "ERROR" in ln or "CRITICAL" in ln or "Failed" in ln]
    return (lines[-1] if lines else text.strip()).split(": ", 1)[-1][:300]


def ensure_config(exe: str, conf: str, key: str) -> None:
    """Make Dossier's rclone file, encrypted with ``key``, when it is not there yet."""
    if os.path.isfile(conf):
        return
    os.makedirs(os.path.dirname(conf), exist_ok=True)
    open(conf, "w").close()
    command = "cmd /c echo %DOSSIER_RCLONE_KEY%" if IS_WINDOWS else "printenv DOSSIER_RCLONE_KEY"
    try:
        _run(exe, ["config", "encryption", "set", "--password-command", command], conf, key)
    except BaseException:
        os.remove(conf)
        raise


def providers(exe: str, conf: str, key: str) -> list:
    """The services rclone knows, each with its settings (``Name``, ``Description``, ``Options``), sorted by description."""
    ensure_config(exe, conf, key)
    found = json.loads(_run(exe, ["config", "providers"], conf, key))
    return sorted((p for p in found if p.get("Name") not in ("local", "memory", "alias")), key=lambda p: p.get("Description", "").lower())


def create_remote(exe: str, conf: str, key: str, name: str, service: str, values: dict, cancel=None) -> None:
    """Add a remote called ``name`` of kind ``service`` to Dossier's file. For a service that signs in through the browser, rclone
    opens the browser and waits; ``cancel`` ends it. The values hold passwords and keys, so they go to a running rclone: every program
    on the computer can read a command line."""
    ensure_config(exe, conf, key)
    client = RcloneClient(exe, conf, key, name)
    box: dict = {}

    def create() -> None:
        try:
            client.call("config/create", {"name": name, "type": service, "parameters": {k: v for k, v in values.items() if v != ""},
                                          "opt": {"obscure": True}})
        except OSError as e:
            box["error"] = e
    try:
        client.start(cancel)
        thread = threading.Thread(target=create, daemon=True)
        thread.start()
        while thread.is_alive():
            thread.join(0.2)
            check(cancel)
    finally:
        client.close()
    if "error" in box:
        raise box["error"]


def delete_remote(exe: str, conf: str, key: str, name: str) -> None:
    _run(exe, ["config", "delete", name], conf, key)


def has_remote(exe: str, conf: str, key: str, name: str) -> bool:
    return name + ":" in _run(exe, ["listremotes"], conf, key).split()


def has_bin(service: str) -> bool:
    return service in BIN_SERVICES


# the connection ---------------------------------------------------------------------------------------------------------------------
def _when(text: str) -> float:
    try:
        text = re.sub(r"(\.\d{6})\d+", r"\1", text)                               # rclone writes seven fractional digits: Python reads six
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0.0


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class RcloneClient:
    """What ``SftpFileSystem`` asks of a connection, answered by one ``rclone rcd`` for one remote."""
    exact_listings = True

    def __init__(self, exe: str, conf: str, key: str, remote: str) -> None:
        self.exe, self.conf, self.key, self.remote = exe, conf, key, remote
        self.fs = remote + ":"
        self.version = 0
        self.extensions: dict = {}
        self.account = ""
        self._stopped = False
        self._spools: dict = {}                      # path -> (time, local copy, size) of the files whose size the service does not say
        self._proc: Optional[subprocess.Popen] = None
        self._log = None
        self._handles: dict = {}
        self._next = 0
        self._lock = threading.Lock()
        self._spool_lock = threading.Lock()

    @property
    def closed(self) -> bool:
        return self._stopped or self._proc is None or self._proc.poll() is not None

    def connect(self, cancel=None) -> None:
        """Start rclone for this remote and check that it can list the top (so a bad sign-in shows now, not at the first click).
        However it fails, or when it is cancelled, the program is ended."""
        try:
            self._connect(cancel)
        except BaseException:
            self.close()
            raise

    def _connect(self, cancel) -> None:
        self.start(cancel)
        self._rc("operations/list", {"fs": self.fs, "remote": "", "opt": {"NoMimeType": True}})
        check(cancel)

    def call(self, name: str, params: dict) -> dict:
        """A call that takes as long as the user does (a sign-in in the browser)."""
        return self._rc(name, params, timeout=None)

    def start(self, cancel=None) -> None:
        port = _free_port()
        password = secrets.token_urlsafe(24)
        self._auth = "Basic " + base64.b64encode(f"dossier:{password}".encode()).decode()
        self._base = f"http://127.0.0.1:{port}"
        self._log = tempfile.TemporaryFile()
        env = {**_env(self.conf, self.key), "RCLONE_RC_USER": "dossier", "RCLONE_RC_PASS": password}     # not on the command line
        self._proc = subprocess.Popen([self.exe, "--config", self.conf, "rcd", "--rc-addr", f"127.0.0.1:{port}", "--rc-serve"],
                                      env=env, stdin=subprocess.DEVNULL, stdout=self._log, stderr=self._log,
                                      creationflags=no_window_flags())
        deadline = time.monotonic() + START_SECONDS
        while True:
            check(cancel)
            if self._proc.poll() is not None:
                raise ConnectionError(self._why("rclone did not start"))
            try:
                self._rc("core/version")
                break
            except ConnectionError:
                if time.monotonic() > deadline:
                    raise ConnectionError("rclone did not answer in time")
                time.sleep(0.1)

    def _why(self, fallback: str) -> str:
        self._log.seek(0)
        return _last_error(self._log.read().decode("utf-8", "replace")) or fallback

    def close(self) -> None:
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
        proc = self._proc
        if proc is not None:
            proc.terminate()                         # first of all: a closing Dossier may end before the rest is done
        with self._lock:
            for state in self._handles.values():
                if state.get("dir"):
                    if state["file"] is not None:
                        state["file"].close()
                    shutil.rmtree(state["dir"], ignore_errors=True)
            self._handles.clear()
            for _mtime, local, _size in self._spools.values():
                shutil.rmtree(os.path.dirname(local), ignore_errors=True)
            self._spools.clear()
        if proc is None:
            return
        try:
            proc.wait(STOP_SECONDS)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        if self._log is not None:
            self._log.close()

    # the web ----------------------------------------------------------------------------------------------------------------------
    def _rc(self, call: str, params: Optional[dict] = None, path: str = "", timeout: Optional[float] = 600) -> dict:
        """One call. ``timeout`` None for what takes as long as the file is big: rclone itself gives up on a service that is silent."""
        if self._stopped:
            raise ConnectionError("the connection to the cloud service was closed")
        request = urllib.request.Request(f"{self._base}/{call}", json.dumps(params or {}).encode(),
                                         {"Authorization": self._auth, "Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                data = reply.read()
        except urllib.error.HTTPError as e:
            raise self._error(e.read(), e.code, path) from None
        except (urllib.error.URLError, OSError) as e:
            raise ConnectionError(f"rclone does not answer: {e}") from None
        return json.loads(data) if data.strip() else {}

    @staticmethod
    def _error(data: bytes, status: int, path: str) -> OSError:
        try:
            text = str(json.loads(data).get("error", ""))
        except (ValueError, AttributeError):
            text = data.decode("utf-8", "replace")[:200]
        low = text.lower()
        if status == 404 or "not found" in low or "doesn't exist" in low:
            return error_for(NO_SUCH_FILE, "no such file", path)
        if "not empty" in low:
            return OSError(errno.ENOTEMPTY, "the folder is not empty", path)
        if "permission" in low or "forbidden" in low or "access denied" in low:
            return error_for(PERMISSION_DENIED, text, path)
        return SftpError(FAILURE, text or f"rclone answered {status}", path)

    # the tree ---------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _rel(path: str) -> str:
        return "/".join(p for p in path.split("/") if p and p != ".")               # a backslash is part of a name there

    @staticmethod
    def _attrs(item: dict) -> Attrs:
        mtime = int(_when(item.get("ModTime", "")))
        if item.get("IsDir"):
            return Attrs(size=0, perm=S_IFDIR | 0o755, atime=mtime, mtime=mtime, flags=1 | 4 | 8)
        return Attrs(size=max(0, int(item.get("Size", 0))), perm=S_IFREG | 0o644, atime=mtime, mtime=mtime, flags=1 | 4 | 8)

    def realpath(self, path: str) -> str:
        return "/" + self._rel(path)

    def _item(self, path: str) -> dict:
        item = self._rc("operations/stat", {"fs": self.fs, "remote": self._rel(path), "opt": {"NoMimeType": True}}, path).get("item")
        if not item:
            raise error_for(NO_SUCH_FILE, "no such file", path)
        return item

    def stat(self, path: str, follow: bool = True) -> Attrs:
        item = self._item(path)
        attrs = self._attrs(item)
        if not attrs.is_dir and int(item.get("Size", 0)) < 0:
            attrs.size = self._spool(path, item)[1]
        return attrs

    def _spool(self, path: str, item: dict) -> tuple:
        """``(local copy, size)`` of a file whose size the service does not say (a Google document is made when it is asked for): it is
        fetched whole, once for each version, so its size and its contents are of one and the same file."""
        rel, stamp = self._rel(path), item.get("ModTime", "")
        with self._spool_lock:
            known = self._spools.get(rel)
            if known is None or known[0] != stamp:
                folder = tempfile.mkdtemp(prefix="dossier-rclone-")
                local = os.path.join(folder, "download")
                try:
                    self._rc("operations/copyfile", {"srcFs": self.fs, "srcRemote": rel, "dstFs": folder, "dstRemote": "download"}, path,
                             timeout=None)
                    size = os.path.getsize(local)
                except BaseException:
                    shutil.rmtree(folder, ignore_errors=True)
                    raise
                if known is not None:
                    shutil.rmtree(os.path.dirname(known[1]), ignore_errors=True)
                known = self._spools[rel] = (stamp, local, size)
            return known[1], known[2]

    def listdir(self, path: str) -> list:
        items = self._rc("operations/list", {"fs": self.fs, "remote": self._rel(path), "opt": {"NoMimeType": True}}, path)["list"]
        return [Name(i["Name"], "", self._attrs(i)) for i in items]

    def readlink(self, path: str) -> str:
        raise OSError(errno.EINVAL, "a cloud service has no links", path)

    def set_mtime(self, path: str, mtime: float) -> None:
        stamp = datetime.fromtimestamp(mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        try:
            self._rc("core/command", {"command": "touch", "arg": [self.fs + self._rel(path)], "opt": {"timestamp": stamp}}, path)
        except SftpError:
            pass                                      # a service that cannot keep the time gives the file the time of the upload

    # changes ----------------------------------------------------------------------------------------------------------------------
    def _exists(self, path: str) -> bool:
        try:
            self._item(path)
            return True
        except FileNotFoundError:
            return False

    def mkdir(self, path: str, perm: int = 0o755) -> None:
        if self._exists(path):
            raise FileExistsError(errno.EEXIST, "it already exists", path)
        self._rc("operations/mkdir", {"fs": self.fs, "remote": self._rel(path)}, path)

    def rmdir(self, path: str) -> None:
        self._rc("operations/rmdir", {"fs": self.fs, "remote": self._rel(path)}, path)

    def remove(self, path: str) -> None:
        self._rc("operations/deletefile", {"fs": self.fs, "remote": self._rel(path)}, path)

    def rename(self, old: str, new: str, overwrite: bool = False) -> None:
        if not overwrite and self._exists(new):                       # rclone's move replaces what is there without asking
            raise FileExistsError(errno.EEXIST, "it already exists", new)
        if self._item(old).get("IsDir"):
            self._rc("sync/move", {"srcFs": self.fs + self._rel(old), "dstFs": self.fs + self._rel(new), "createEmptySrcDirs": True,
                                   "deleteEmptySrcDirs": True}, old, timeout=None)
        else:
            self._rc("operations/movefile", {"srcFs": self.fs, "srcRemote": self._rel(old), "dstFs": self.fs,
                                             "dstRemote": self._rel(new), "_config": {"IgnoreTimes": True}}, old, timeout=None)

    # contents ---------------------------------------------------------------------------------------------------------------------
    def open(self, path: str, flags: int) -> bytes:
        if flags & WRITE_FLAG:
            if flags & EXCL_FLAG and self._exists(path):
                raise FileExistsError(errno.EEXIST, "the file already exists", path)
            folder = tempfile.mkdtemp(prefix="dossier-rclone-")
            state = {"path": path, "dir": folder, "file": open(os.path.join(folder, "upload"), "wb"), "size": 0}
        else:
            item = self._item(path)
            if item.get("IsDir"):
                raise error_for(NO_SUCH_FILE, "it is a folder", path)
            size, local = int(item.get("Size", 0)), ""
            if size < 0:
                local, size = self._spool(path, item)
            state = {"path": path, "dir": "", "file": None, "size": size, "local": local}
        with self._lock:
            self._next += 1
            handle = str(self._next).encode()
            self._handles[handle] = state
        return handle

    def read_blocks(self, handle: bytes, offset: int, count: int, path: str = "") -> bytes:
        state = self._handles.get(handle)
        if state is None:
            raise error_for(FAILURE, "the file is not open", path)
        size = state["size"]
        if offset >= size:
            return b""
        if state["local"]:
            with open(state["local"], "rb") as f:
                f.seek(offset)
                return f.read(count)
        last = min(offset + count, size) - 1
        # --rc-serve answers /[remote:]/path, a byte range included
        url = f"{self._base}/[{self.fs}]/{urllib.parse.quote(self._rel(state['path']))}"
        request = urllib.request.Request(url, headers={"Authorization": self._auth, "Range": f"bytes={offset}-{last}"})
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                body = reply.read()
                return body if reply.status == 206 else body[offset:offset + count]
        except urllib.error.HTTPError as e:
            if e.code == 416:
                return b""
            raise self._error(e.read(), e.code, state["path"]) from None
        except (urllib.error.URLError, OSError) as e:
            raise ConnectionError(f"rclone does not answer: {e}") from None

    def write_blocks(self, handle: bytes, offset: int, data: bytes, path: str = "") -> None:
        state = self._handles[handle]
        if offset != state["size"]:
            raise OSError(errno.EINVAL, "a cloud file can only be written from its start, in order", state["path"])
        state["file"].write(data)
        state["size"] += len(data)

    def drop_handle(self, handle: bytes) -> None:
        state = self._handles.pop(handle, None)
        if state is not None and state["dir"]:
            state["file"].close()
            shutil.rmtree(state["dir"], ignore_errors=True)

    def close_handle(self, handle: bytes) -> None:
        state = self._handles.pop(handle, None)
        if state is None or not state["dir"]:
            return
        try:
            state["file"].close()
            # IgnoreTimes: a new file of the same size and time as the old one must still replace it
            self._rc("operations/copyfile", {"srcFs": state["dir"], "srcRemote": "upload", "dstFs": self.fs,
                                             "dstRemote": self._rel(state["path"]), "_config": {"IgnoreTimes": True}}, state["path"],
                     timeout=None)
        finally:
            shutil.rmtree(state["dir"], ignore_errors=True)
