"""Changing a zip or zip-based file from the file lists: copy and move into an open zip, delete, rename and make folders inside it.

The panel shows an open archive as ``zip://<archive>!/<inside>``. Every change here is one ``zipwrite.rewrite``: a new archive is
written beside the old one and swapped in at the end, the old one going to the recycle bin (a network drive has none: it is
deleted there, and the confirmation says so). A failure or a cancel leaves the original untouched. Only zip and zip-based files can
be changed; for 7z, RAR and the others the reason is shown and Convert Archive to Zip is the way out.
"""
from __future__ import annotations

import os
import zipfile

from ..core import zipwrite
from ..core.drives import no_recycle_bin
from ..core.ops import check_name, default_trash, plan_delete
from ..core.platform import has_scheme
from .background import run_in_background

PREFIX = "zip://"


def zip_parts(path: str):
    """``(archive, inside)`` of a ``zip://archive!/inside`` path, from the text alone (no disk), or None for any other path."""
    if not path.startswith(PREFIX):
        return None
    rest = path[len(PREFIX):]
    at = rest.find("!/")
    if at < 0:
        return (rest[:-1], "") if rest.endswith("!") else None
    return rest[:at], rest[at + 2:].strip("/")


def _contents(source: str, top: str, watch=lambda n: None) -> tuple:
    """``(items, skipped)`` of a source to put into a zip: ``(name inside, path, is_dir, state)`` each, and what cannot go in. The state
    (size and time) tells whether a file is still the one that went in."""
    items, skipped = [], []
    for arc, path, is_dir in zipwrite._walk(source, top, skipped, None):
        watch(len(items))
        st = os.stat(path)
        items.append((arc, path, is_dir, None if is_dir else (st.st_size, st.st_mtime_ns)))
    return items, skipped


def _unchanged(source: str, top: str, items: list) -> bool:
    """Whether ``source`` still holds exactly ``items``."""
    try:
        return _contents(source, top) == (items, [])
    except OSError:                                                      # something in it went away meanwhile
        return False


def _size_text(n: int) -> str:
    return f"{n / 1048576:,.1f} MB" if n >= 1048576 else f"{n:,} bytes"


class ZipEditMixin:
    """Part of ``MainWindow``."""

    # the common part -------------------------------------------------------------------------------------------------------
    def _in_zip(self, panel=None) -> bool:
        return zip_parts((panel or self.active).path) is not None

    def _bin_note(self, archive: str) -> str:
        return ("The old file is deleted for good (a network drive or a USB stick has no recycle bin)." if no_recycle_bin(archive)
                else "The old file goes to the recycle bin.")

    def _rewrite_zip(self, archive: str, title: str, what: str, **edit) -> None:
        """Run one rewrite on a thread: progress with Cancel, then refresh both panels and say what was done."""
        trasher = os.remove if no_recycle_bin(archive) else (self.trasher or default_trash)

        def work(progress, cancel):
            return zipwrite.rewrite(archive, cancel=cancel, progress=progress, trasher=trasher, **edit)

        def finished(result) -> None:
            for panel in (self.left, self.right):
                panel.refresh()
            self._say(f"{what} in {os.path.basename(archive)}")

        run_in_background(self, self.cmd_runner, title, work, on_result=finished, tracked=self._size_jobs, failed_title=title)

    # copy and move into an open zip ----------------------------------------------------------------------------------------
    def _into_zip(self, sources: list, dest: str, move: bool) -> None:
        title = "Move into Zip" if move else "Copy into Zip"
        archive, inside = zip_parts(dest)
        if any(has_scheme(s) for s in sources):
            self.dialogs.info(title, "Only items on a drive of this computer can be put into a zip. Unpack the archive first "
                                     "(Alt+F9), or copy from a normal folder.")
            return

        def build(watch):
            reason = zipwrite.why_not_editable(archive)
            if reason:
                raise zipwrite.ZipWriteError(reason)
            add, files, size, skipped, whole = [], 0, 0, [], {}
            own = os.path.basename(archive).casefold()
            for source in sources:
                top = (inside + "/" if inside else "") + os.path.basename(source.rstrip("/" + chr(92)))
                items, left = _contents(source, top, lambda n: watch(len(add) + n))
                for arc, path, is_dir, state in items:
                    if not is_dir and os.path.basename(path).casefold() == own and os.path.samefile(path, archive):
                        raise zipwrite.ZipWriteError(f"{os.path.basename(archive)} is among the items, and a zip cannot be put into itself")
                    add.append((arc, None if is_dir else path))
                    if not is_dir:
                        files += 1
                        size += state[0]
                skipped += left
                if not left:
                    whole[source] = (top, items)
            with zipfile.ZipFile(archive) as z:
                have = {n.rstrip("/") for n in z.namelist()}
            clash = sum(1 for arc, _p in add if arc in have)
            return add, files, size, clash, skipped, whole

        def then(found) -> None:
            add, files, size, clash, skipped, whole = found
            if not add:
                self._say("Nothing to put into the zip")
                return
            text = (f"{'Move' if move else 'Copy'} {files:,} file{'s' if files != 1 else ''} ({_size_text(size)}) into "
                    f"{os.path.basename(archive)}{' / ' + inside if inside else ''}?{chr(10) * 2}"
                    f"The zip is written again as a new file that replaces the old one. {self._bin_note(archive)}")
            if clash:
                text += f"{chr(10) * 2}{clash:,} entr{'ies' if clash != 1 else 'y'} with the same name will be replaced."
            if skipped:
                text += (f"{chr(10) * 2}{len(skipped):,} item{'s' if len(skipped) != 1 else ''} cannot go in: {skipped[0][0]} "
                         f"({skipped[0][1]}){' and more' if len(skipped) > 1 else ''}."
                         + (" What holds them is copied, and stays where it is." if move else ""))
            if move and any(no_recycle_bin(s) for s in sources):
                text += f"{chr(10)}The originals are deleted for good once the zip is written (no recycle bin where they are)."
            elif move:
                text += f"{chr(10)}The originals go to the {self._bin_name()} once the zip is written."
            if not self.dialogs.confirm(title, text, "Move" if move else "Copy"):
                return
            self._write_into_zip(archive, add, whole if move else {}, title)

        self._plan_in_background("Reading the items", build, then)

    def _bin_name(self) -> str:
        return "recycle bin"

    def _write_into_zip(self, archive: str, add: list, originals: dict, title: str) -> None:
        """Write ``add`` into the zip. ``originals`` (a move) are the sources that went in whole, each with what ``_contents`` said of
        it: one that is still the same afterwards is deleted, one that changed meanwhile stays."""
        trasher = os.remove if no_recycle_bin(archive) else (self.trasher or default_trash)

        def work(progress, cancel):
            result = zipwrite.rewrite(archive, add=add, cancel=cancel, progress=progress, trasher=trasher)
            return result, [s for s, (top, items) in originals.items() if _unchanged(s, top, items)]

        def finished(outcome) -> None:
            result, to_delete = outcome
            for panel in (self.left, self.right):
                panel.refresh()
            self._say(f"Put {result.files:,} entries into {os.path.basename(archive)}" if not to_delete else
                      f"Moved into {os.path.basename(archive)}; the originals are being deleted")
            changed = [s for s in originals if s not in to_delete]
            if changed:
                self.dialogs.info(title, f"{changed[0]}{' and others' if len(changed) > 1 else ''} changed while the zip was written, so "
                                         "the original stays where it is.")
            if to_delete:
                plan = plan_delete(self.fs, to_delete, to_trash=True)
                if plan.ops and not plan.blocking:
                    self._run(plan, unmark=to_delete)

        run_in_background(self, self.cmd_runner, "Writing the zip", work, on_result=finished, tracked=self._size_jobs,
                          failed_title=title)

    # delete, rename and new folder inside an open zip ------------------------------------------------------------------------
    def _delete_in_zip(self, sources: list) -> None:
        parts = [zip_parts(s) for s in sources]
        if not parts or any(p is None for p in parts):
            return
        archive = parts[0][0]
        inside = [p[1] for p in parts if p[1]]
        if not inside:
            self.dialogs.info("Delete", "Select the entries inside the archive to delete them.")
            return
        names = chr(10).join(os.path.basename(n) for n in inside[:6])
        more = "" if len(inside) <= 6 else f"{chr(10)}and {len(inside) - 6} more"
        if not self.dialogs.confirm("Delete from Zip", f"Delete {len(inside)} item{'s' if len(inside) != 1 else ''} from "
                                    f"{os.path.basename(archive)}? The zip is written again without "
                                    f"{'them' if len(inside) != 1 else 'it'}. {self._bin_note(archive)}{chr(10) * 2}{names}{more}",
                                    "Delete"):
            return
        self.selection.remove(sources)
        self._rewrite_zip(archive, "Delete from Zip", f"Deleted {len(inside)} item{'s' if len(inside) != 1 else ''}", remove=inside)

    def _rename_in_zip(self, entry) -> None:
        parts = zip_parts(entry.path)
        if parts is None or not parts[1]:
            return
        archive, inside = parts
        old = os.path.basename(inside)
        new = self.dialogs.ask_name("Rename", "New name:", old, entry.is_dir)
        if not new or new == old:
            return
        why = check_name(new)
        if why:
            self.dialogs.info("Rename", why[0].upper() + why[1:] + ".")
            return
        parent = inside.rsplit("/", 1)[0] + "/" if "/" in inside else ""
        self._rewrite_zip(archive, "Rename in Zip", f"Renamed {old} to {new}", rename={inside: parent + new})

    def _new_folder_in_zip(self) -> None:
        archive, inside = zip_parts(self.active.path)
        answer = self.dialogs.ask_text("New Folder", "Folder name (a\\b\\c makes folders inside each other):")
        if not answer:
            return
        parts = [p for p in answer.replace("\\", "/").split("/") if p.strip()]       # a\b\c: one folder in the other, as on disk
        why = "" if parts else "the name is empty"
        for part in parts:
            why = why or check_name(part)
        if why:
            self.dialogs.info("New Folder", why[0].upper() + why[1:] + ".")
            return
        name = "/".join(parts)
        self._rewrite_zip(archive, "New Folder in Zip", f"Made the folder {name}",
                          add=[((inside + "/" if inside else "") + name, None)])
