"""F4 on a file on a server, or inside a zip: edit a private copy and write it back on save.

The file is copied to Dossier's temporary folder (``zipfs.local_copy``) and opened in the notepad or in the editor program of
Settings > Opening Files. Each save writes it back: uploaded to the server, or put into the zip by one ``zipwrite.rewrite``. Before
writing, the original is looked at again; when it changed since it was copied (its size or time differ), nothing is written and the
owner is told, so another person's change is never overwritten. A server whose read-only switch is on is never written to, and
only zip and zip-based archives can be changed (7z and RAR stay read-only). On an SFTP or SCP server the new version is written
beside the old one and takes its place when it is complete; where the owner and permissions could not be kept that way, and on the
other kinds of server, the file is written over. The local copy is kept until the program ends, and longer when it holds an edit that
could not be written back; a closing window waits for a write that is under way.
"""
from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass
from typing import Optional

from PyQt6.QtCore import QEventLoop, QFileSystemWatcher, QTimer
from PyQt6.QtWidgets import QApplication

from ..core import zipfs, zipwrite
from ..core.drives import no_recycle_bin
from ..core.ops import default_trash
from ..core.transfer import PART_SUFFIX, Swap, side_name
from .background import run_in_background
from .zip_edit import zip_parts

WRITE_BACK_DELAY_MS = 600            # an editor program may write a file in several steps: write back once it is still
CLOSE_WAIT = 30.0                    # seconds a closing window waits for the writes that are under way


@dataclass
class RemoteEdit:
    origin: str                      # the server path, or the zip:// path of the member
    local: str                       # the private copy that is edited
    stamp: Optional[tuple]           # (size, whole seconds) of the original (of the archive, for a zip) when it was copied or last
                                     # written; None after a write over it was cut off: what is there now is our own half
    archive: str = ""
    inside: str = ""


def _stamp_of_archive(archive: str) -> tuple:
    st = os.stat(archive)
    return st.st_size, int(st.st_mtime)


class RemoteEditMixin:
    """Part of ``MainWindow``."""

    def _remote_edits(self) -> dict:
        return self.__dict__.setdefault("_remote_edit_map", {})

    def remote_edit_of(self, local: str):
        return self._remote_edits().get(os.path.normcase(local))

    def local_copy_of(self, origin: str) -> str:
        """The private copy an edit of ``origin`` already has ("" when none)."""
        return next((r.local for r in self._remote_edits().values() if r.origin == origin), "")

    def prepare_remote_edit(self, path: str) -> tuple:
        """``(RemoteEdit, problem)``: the original is checked and copied. Opens files: called on a thread."""
        parts = zip_parts(path)
        if parts is not None or path.startswith("zip://"):
            archive, inside = parts if parts is not None else ("", "")
            reason = zipwrite.why_not_editable(archive) if archive else "this is not inside a zip"
            if reason:
                return None, f"Items inside this archive cannot be changed: {reason}. Copy the file out to edit it."
            stamp = _stamp_of_archive(archive)
        else:
            e = self.fs.stat(path)                               # first: a server that is not connected says so itself
            if not self.fs.is_writable(path):
                return None, ("This server is set to read-only. To change files there, edit the server on the Home page and switch "
                              "read-only off.")
            stamp, archive, inside = (e.size, int(e.mtime)), "", ""
        local = zipfs.local_copy(self.fs, path)
        return RemoteEdit(path, local, stamp, archive, inside), ""

    def register_remote_edit(self, edit: RemoteEdit) -> None:
        self._remote_edits()[os.path.normcase(edit.local)] = edit

    def watch_remote_edit(self, edit: RemoteEdit) -> None:
        """For an editor program: write back whenever the copy changes (and is still for a moment)."""
        watcher = self.__dict__.get("_remote_edit_watcher")
        if watcher is None:
            watcher = self._remote_edit_watcher = QFileSystemWatcher(self)
            self._remote_edit_timers = {}
            watcher.fileChanged.connect(self._remote_copy_changed)
        watcher.addPath(edit.local)

    def _remote_copy_changed(self, local: str) -> None:
        if os.path.exists(local) and local not in self._remote_edit_watcher.files():
            self._remote_edit_watcher.addPath(local)      # an editor that saves by replacing the file: watch the new one
        timer = self._remote_edit_timers.get(local)
        if timer is None:
            timer = self._remote_edit_timers[local] = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda p=local: self.write_back(p))
        timer.start(WRITE_BACK_DELAY_MS)

    def write_back(self, local: str) -> None:
        """Put the saved copy back where it came from, unless the original changed since it was copied."""
        timer = self.__dict__.get("_remote_edit_timers", {}).get(local)
        if timer is not None:
            timer.stop()
        edit = self.remote_edit_of(local)
        if edit is None:
            return
        trasher = (os.remove if no_recycle_bin(edit.archive) else (self.trasher or default_trash)) if edit.archive else None

        zipfs.keep_copy(local)

        def work(progress, cancel) -> str:
            """Why the edit was not written back ("" when it was)."""
            try:
                now = _stamp_of_archive(edit.archive) if edit.archive else self._stamp_on_server(edit)
                if edit.stamp is not None and now != edit.stamp:
                    return (f"{edit.origin} was changed by someone else after you opened it, so your version was not written back. "
                            f"It is kept here: {local}")
                if edit.archive:
                    zipwrite.rewrite(edit.archive, add=[(edit.inside, local)], cancel=cancel, progress=progress, trasher=trasher)
                    edit.stamp = _stamp_of_archive(edit.archive)
                else:
                    self._write_to_server(edit, cancel)
            except OSError as e:
                return f"{edit.origin} could not be written: {e}{chr(10) * 2}Your version is kept here: {local}"
            zipfs.keep_copy(local, False)
            return ""

        def done(problem: str) -> None:
            name = os.path.basename(local)
            if problem:
                self.dialogs.info("Edit", problem)
                return
            for panel in (self.left, self.right):
                if not panel.is_home and (panel.path == self.fs.dirname(edit.origin) or edit.archive):
                    panel.refresh()
            self._say(f"Wrote {name} back to {'the zip' if edit.archive else 'the server'}")

        run_in_background(self, self.cmd_runner, "Writing the file back", work, on_result=done, tracked=self._write_backs(),
                          failed_title="Edit")

    def _write_backs(self) -> list:
        """The writes under way: apart from the other background jobs, which a closing window cancels."""
        return self.__dict__.setdefault("_write_back_jobs", [])

    def _stamp_on_server(self, edit: RemoteEdit) -> tuple:
        e = self.fs.stat(edit.origin)
        return e.size, int(e.mtime)

    def _write_to_server(self, edit: RemoteEdit, cancel) -> None:
        fs = self.fs.fs_for(edit.origin)
        twin = side_name(fs, edit.origin, PART_SUFFIX)
        if not fs.make_twin(edit.origin, twin):
            edit.stamp = None
            with open(edit.local, "rb") as src, fs.open_write(edit.origin) as dst:       # no cancel: it would leave half a file
                shutil.copyfileobj(src, dst, 1024 * 1024)
            edit.stamp = self._stamp_on_server(edit)
            return
        swap = Swap(fs, edit.origin, None, permanent=True)
        try:
            with open(edit.local, "rb") as src, fs.open_write(twin) as dst:
                while chunk := src.read(1024 * 1024):
                    cancel.check()
                    dst.write(chunk)
            if fs.stat(twin).size != os.path.getsize(edit.local):
                raise OSError("the server did not keep the whole file")
            swap.prepare()
            try:
                fs.rename(twin, edit.origin)
            except BaseException:
                swap.rollback()
                raise
        except BaseException:
            try:
                fs.remove(twin)
            except OSError:
                pass
            raise
        edit.stamp = self._stamp_on_server(edit)
        swap.commit()

    def finish_write_backs(self) -> bool:
        """Before the window closes: let the writes under way end, those of a save made while closing included. False when one is
        still not done and the user would rather keep the window open."""
        if self.__dict__.get("_finishing_write_backs"):
            return False                                                 # asked to close again while it waits
        self._finishing_write_backs = True
        try:
            for local, timer in list(self.__dict__.get("_remote_edit_timers", {}).items()):
                if timer.isActive():
                    self.write_back(local)
            end = time.monotonic() + CLOSE_WAIT
            while self._write_backs() and time.monotonic() < end:
                QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
                time.sleep(0.01)
            return not self._write_backs() or self.dialogs.confirm(
                "Close Dossier", "A file you edited is still being written back to its server or zip. If you close now it may not get "
                                 "there; your version then stays in Dossier's temporary folder.", "Close Anyway")
        finally:
            self._finishing_write_backs = False
