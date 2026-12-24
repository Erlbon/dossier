"""File operations as plans (spec section 4, principle 3: planned, shown, then committed).

``plan_*`` functions only look at the file system and return a ``Plan``: the exact list of
steps, the conflicts found and the warnings. Nothing changes until ``execute`` runs a plan
that has no unresolved conflict. Every step that can be reverted is journaled for undo
(``undo_log.py``).

Limits of this first version, each reported to the user rather than hidden:
  * everything happens inside ONE file system (copy between sources comes with the VFS work);
  * symbolic links and junctions are skipped with a warning, never followed;
  * a folder cannot be moved to another drive yet (files can: copy, verify, delete);
  * deleting to the recycle bin or trash cannot be undone from here (the bin keeps the item).
"""
from __future__ import annotations

import errno
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Callable, Iterable, Optional, Sequence

from . import sharing
from .drives import drive_of, is_network_path, list_drives, on_removable_drive
from .platform import IS_WINDOWS, SERVER_SCHEMES, has_scheme, is_case_only_change, longpath, needs_exact_path, path_key, strip_longpath
from .progress import Cancelled, CancelToken, ProgressFn, SpeedLimit, check
from .rescue import RescueOptions, is_bad_media
from .transfer import Swap, carry_tags, copy_file, flush_file, move_item as _move_item, verify_copy
from .undo_log import Step, UndoAction, UndoLog
from .vfs import Entry, FileSystem, NotWritable, sort_entries, stat_or_none


class Kind(str, Enum):
    COPY = "copy"      # one file
    MKDIR = "mkdir"    # a folder created for a copy (merges if it already exists)
    MOVE = "move"      # file or folder to another folder
    RENAME = "rename"  # same folder, new name
    DELETE = "delete"
    FINISH_MOVE = "finish_move"   # the last step of a folder moved to another drive: removes what was copied


class Resolution(Enum):
    OVERWRITE = "overwrite"
    SKIP = "skip"
    KEEP_BOTH = "keep both"
    OVERWRITE_IF_NEWER = "overwrite if newer"


@dataclass(frozen=True)
class Op:
    kind: Kind
    src: str = ""
    dst: str = ""
    size: int = 0
    is_dir: bool = False
    src_mtime: float = 0.0
    overwrite: bool = False
    to_trash: bool = True
    conflict: str = ""          # not empty = unresolved; the text says why
    dst_is_dir: bool = False    # what is in the way
    dst_mtime: float = 0.0
    dst_size: int = 0           # the size of what is in the way (for the per-file conflict dialog)
    group: int = 0              # the steps of a folder moved to another drive belong together
    made: bool = False          # an interrupted run already made this copy: it is compared with its original, not copied again


class PlanNotReady(Exception):
    """``execute`` was given a plan that still has conflicts or blocking problems."""


@dataclass(frozen=True)
class Plan:
    title: str
    ops: tuple = ()
    warnings: tuple = ()
    blocking: tuple = ()
    skipped: tuple = ()          # paths left out (nothing to do, vanished, or skipped by the user)

    @property
    def conflicts(self) -> list:
        return [i for i, op in enumerate(self.ops) if op.conflict]

    @property
    def executable(self) -> bool:
        return bool(self.ops) and not self.blocking and not self.conflicts

    @property
    def total_work(self) -> int:
        """Progress denominator: bytes for copies and for moved files (a move to another drive copies them), one unit
        for every other step."""
        return sum(max(op.size, 1) if op.kind is Kind.COPY or (op.kind is Kind.MOVE and not op.is_dir) else 1
                   for op in self.ops)

    @property
    def permanent_note(self) -> str:
        """The warning of ``with_bin_note``, or "" when no older file is lost for good."""
        return next((w for w in self.warnings if w.endswith(_BIN_NOTE_TAIL)), "")

    @property
    def left_out(self) -> list:
        """The warnings about items this plan does not carry out, though they were asked for."""
        return [w for w in self.warnings if w.startswith(("link skipped", "left out,", "no longer there"))]

    def resolve_each(self, choices: dict, fs: FileSystem) -> "Plan":
        """Settle conflicts one by one: ``choices`` maps a step number to the Resolution for that step. Steps not named
        stay in conflict. The highest step goes first, so dropping one never shifts the numbers still to be used."""
        plan = self
        for i in sorted(choices, reverse=True):
            plan = plan.resolve(choices[i], fs, only=[i], note=False)
        return plan.with_bin_note()          # once at the end: per choice it made a few hundred conflicts take a minute

    def resolve(self, resolution: Resolution, fs: FileSystem, only: Optional[Iterable[int]] = None, *, note: bool = True) -> "Plan":
        """Settle conflicts (all of them, or the listed step numbers). Returns a new plan. ``note``: say in the warnings how many
        older files will be gone for good (``with_bin_note``); a caller settling many one by one asks for it once at the end."""
        chosen = None if only is None else set(only)
        ops = list(self.ops)
        skipped = list(self.skipped)
        drop: set = set()
        for i, op in enumerate(ops):
            if not op.conflict or (chosen is not None and i not in chosen):
                continue
            if resolution is Resolution.SKIP:
                drop.add(i)
                skipped.append(op.dst)
            elif resolution is Resolution.KEEP_BOTH:
                taken = {path_key(o.dst) for j, o in enumerate(ops) if j != i and o.dst}
                new_dst = _unique_name(fs, op.dst, op.is_dir, taken)
                if op.kind is Kind.MKDIR:   # children were planned under the old folder name
                    old_prefix = op.dst.rstrip(fs.sep) + fs.sep
                    for j in range(i + 1, len(ops)):
                        if ops[j].kind is Kind.FINISH_MOVE and ops[j].dst == op.dst:
                            ops[j] = replace(ops[j], dst=new_dst)
                        elif ops[j].dst.startswith(old_prefix):
                            moved = new_dst + fs.sep + ops[j].dst[len(old_prefix):]
                            still = ops[j].conflict if ops[j].conflict != _SAME_ITEM else ""
                            ops[j] = replace(ops[j], dst=moved, conflict=still)
                ops[i] = replace(op, dst=new_dst, conflict="", dst_is_dir=False, dst_mtime=0.0, dst_size=0)
            else:
                if not _can_overwrite(op):
                    ops[i] = replace(op, conflict=_NO_OVERWRITE)
                elif resolution is Resolution.OVERWRITE_IF_NEWER and op.src_mtime <= op.dst_mtime:
                    drop.add(i)
                    skipped.append(op.dst)
                else:
                    ops[i] = replace(op, overwrite=True, conflict="")
        kept = tuple(op for i, op in enumerate(ops) if i not in drop)
        plan = replace(self, ops=kept, skipped=tuple(skipped))
        return plan.with_bin_note() if note else plan

    def with_bin_note(self) -> "Plan":
        """The plan with one warning, first in the list, saying how many older files an overwrite deletes for good (no recycle bin
        where they are); an earlier count is replaced. Each folder is looked up once, not each file."""
        no_bin: dict = {}
        gone = 0
        for op in self.ops:
            if op.overwrite:
                folder = os.path.dirname(op.dst) if not has_scheme(op.dst) else op.dst.rsplit("/", 1)[0]
                if folder not in no_bin:
                    no_bin[folder] = _no_bin(op.dst)
                gone += no_bin[folder]
        warnings = tuple(w for w in self.warnings if not w.endswith(_BIN_NOTE_TAIL))
        if gone:
            warnings = (f"{gone} older file{'s' if gone != 1 else ''} on a network drive, server or USB stick will be deleted "
                        f"permanently when replaced: {_BIN_NOTE_TAIL}",) + warnings
        return replace(self, warnings=warnings)


def looks_identical(op: "Op") -> bool:
    """A file that is in the way and has the same size and the same modified time as the one being copied, as Compare judges it
    (two seconds for FAT, or exactly one hour off after a summer-time change). A time that is not known (0) is never the same. Not proof
    of equal content, only a good reason to skip it; "Skip what is already there and the same" uses this too."""
    from .compare import times_agree
    return (not op.is_dir and not op.dst_is_dir and op.src_mtime > 0 and op.dst_mtime > 0 and op.size == op.dst_size
            and times_agree(op.src_mtime, op.dst_mtime))


@dataclass(frozen=True)
class ConflictRow:
    """One unresolved step of a plan, as the conflict dialog shows it."""
    index: int                  # the step number in the plan
    path: str
    name: str
    size: int
    src_mtime: float
    dst_size: int
    dst_mtime: float
    can_overwrite: bool         # False for folders and for the item itself
    identical: bool
    newer: bool
    older: bool
    same_name: bool = False     # another item of this batch gets the name


def _can_overwrite(op: "Op") -> bool:
    """Never a folder, the item itself, or a name another item of the same batch gets: that would replace what was just put there."""
    return not (op.is_dir or op.dst_is_dir or op.conflict in (_SAME_ITEM, SAME_NAME) or path_key(op.src) == path_key(op.dst))


def conflict_rows(plan: "Plan", fs: FileSystem) -> list:
    """The conflicts of a plan as rows for a dialog (a conflict that is only a name clash inside the batch counts too)."""
    rows = []
    for i in plan.conflicts:
        op = plan.ops[i]
        rows.append(ConflictRow(i, op.dst, fs.basename(op.dst), op.size, op.src_mtime, op.dst_size, op.dst_mtime, _can_overwrite(op),
                                looks_identical(op), op.src_mtime > op.dst_mtime + 2.0, op.src_mtime < op.dst_mtime - 2.0,
                                op.conflict == SAME_NAME))
    return rows


_SAME_ITEM = "this is the same item"
SAME_NAME = "two items in this batch would get the same name"
_BIN_NOTE_TAIL = "a network drive, server or USB stick has no recycle bin, and this cannot be undone"
_NO_OVERWRITE = "a folder, the item itself, or another item of this batch cannot be overwritten: skip it or keep both"


# names ---------------------------------------------------------------------------------
_WIN_BAD = '<>:"|?*'
_WIN_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def check_name(name: str) -> str:
    """Why ``name`` cannot be a single file name here, or an empty string if it can."""
    if not name or name in (".", ".."):
        return "the name is empty"
    if "/" in name or "\x00" in name or (IS_WINDOWS and "\\" in name):
        return "a name cannot contain a path separator"
    if IS_WINDOWS:
        if any(c in _WIN_BAD or ord(c) < 32 for c in name):
            return "Windows does not allow these characters in a name: < > : \" | ? *"
        if name[-1] in " .":
            return "Windows does not allow a name that ends with a space or a dot"
        if name.split(".")[0].upper() in _WIN_RESERVED:
            return "Windows reserves this name"
    return ""


# planning --------------------------------------------------------------------------------
_stat = stat_or_none          # the one helper, in vfs.py


def _within(fs: FileSystem, child: str, parent: str) -> bool:
    c, p = path_key(child), path_key(parent)
    return c == p or c.startswith(p.rstrip(fs.sep) + fs.sep)


def _unique_name(fs: FileSystem, dst: str, is_dir: bool, taken: set) -> str:
    folder, base = fs.dirname(dst), fs.basename(dst)
    stem, ext = (base, "") if is_dir else os.path.splitext(base)
    n = 2
    while True:
        cand = fs.join(folder, f"{stem} ({n}){ext}")
        if path_key(cand) not in taken and _stat(fs, cand) is None:
            return cand
        n += 1


def _no_bin(path: str) -> bool:
    """No recycle bin at ``path`` (a network drive, a server, a USB stick on Windows): a delete or a replaced file there is gone
    for good, and the plan says so first. (``drives.no_recycle_bin``, by way of this module's names, which tests replace.)"""
    return is_network_path(path) or on_removable_drive(path)


def _same_file(fs: FileSystem, a: str, b: str) -> bool:
    """Whether two paths on this computer are one file or folder by two names (a folder on a mapped drive letter and the
    network path behind it, a subst drive, a junction on the way). Servers and archives never count."""
    if fs.scheme or has_scheme(a) or has_scheme(b):
        return False
    try:
        return os.path.samefile(longpath(a), longpath(b))
    except (OSError, ValueError):
        return False


def _placed(fs: FileSystem, src: str, dst: str, taken: set, is_dir: bool) -> dict:
    """Conflict fields for putting ``src`` at ``dst``; ``taken`` holds the targets already planned."""
    key = path_key(dst)
    fields: dict = {}
    existing = _stat(fs, dst)
    if key in taken:
        fields["conflict"] = SAME_NAME
    elif path_key(src) == key or (existing is not None and _same_file(fs, src, dst)):
        fields["conflict"] = _SAME_ITEM       # also one item reached by two names (a mapped drive and its network path)
    elif existing is not None:
        if is_dir and existing.is_dir:
            pass                              # folders merge; their contents are checked one by one
        else:
            fields["conflict"] = "a folder is in the way" if existing.is_dir else "already exists"
    if existing is not None:
        fields["dst_is_dir"] = existing.is_dir
        fields["dst_mtime"] = existing.mtime
        fields["dst_size"] = existing.size
    taken.add(key)
    return fields


def _unsafe_name(src: str, dest_dir: str, name: str) -> str:
    """Why an item of a server or an archive cannot get its own name on this computer ("" when it can). Such a name is whatever the other side
    says: ``..\\..\\x.bat`` or ``C:\\x.bat`` is one name on a Linux server, and a way out of the chosen folder on Windows."""
    return check_name(name) if has_scheme(src) and not has_scheme(dest_dir) else ""


def local_name(name: str) -> str:
    """``name`` as a file on this computer can have it, for a temporary copy: unchanged unless it could not be a single name here."""
    from .catalogclient import safe_name
    return safe_name(name) if check_name(name) else name


def _tree_ops(fs: FileSystem, src: str, dst: str, taken: set, ops: list, warnings: list, watch=None) -> None:
    if watch is not None:
        watch(len(ops))                       # told once per folder: how far the plan is, and the place to cancel
    ops.append(Op(Kind.MKDIR, src, dst, is_dir=True, **_placed(fs, src, dst, taken, True)))
    for e in sort_entries(fs.list(src)):
        child_src = fs.join(src, fs.basename(e.path))
        child_dst = fs.join(dst, fs.basename(e.path))
        why = _unsafe_name(child_src, dst, fs.basename(e.path))
        if why:
            warnings.append(f"left out, {why}: {child_src}")
        elif e.is_link:
            warnings.append(f"link skipped (links are not followed): {child_src}")
        elif e.is_dir:
            _tree_ops(fs, child_src, child_dst, taken, ops, warnings, watch)
        else:
            ops.append(Op(Kind.COPY, child_src, child_dst, size=e.size, src_mtime=e.mtime,
                          **_placed(fs, child_src, child_dst, taken, False)))


def _flat_files(fs: FileSystem, src: str, warnings: list) -> Iterable[Entry]:
    for e in sort_entries(fs.list(src)):
        if e.is_link:
            warnings.append(f"link skipped (links are not followed): {e.path}")
        elif e.is_dir:
            yield from _flat_files(fs, e.path, warnings)
        else:
            yield e


_TRIM = chr(92) + "/"


def _clean_sources(fs: FileSystem, sources: Sequence[str], what: str, blocking: list) -> list:
    """The sources without trailing separators. An item that has no name of its own (a drive root, ``/``) cannot be
    copied, moved or deleted as one item: it would pour its contents straight into the destination."""
    out = []
    for src in sources:
        trimmed = src.rstrip(_TRIM) if not has_scheme(src) else src
        if not has_scheme(src) and not fs.basename(trimmed):
            blocking.append(f"cannot {what} {src or 'an empty path'} as one item: open it and mark what you need")
            continue
        out.append(trimmed if trimmed else src)
    return out


def _check_destination(fs: FileSystem, dest_dir: str, blocking: list) -> None:
    d = _stat(fs, dest_dir)
    if d is None or not d.is_dir:
        blocking.append(f"the destination folder does not exist: {dest_dir}")
    elif not fs.is_writable(dest_dir):
        blocking.append("this folder is read-only (items inside an archive cannot be added or changed yet)")


def _check_sources_writable(fs: FileSystem, sources: Sequence[str], what: str, blocking: list) -> None:
    if any(sharing.is_share_root(s) for s in sources):
        blocking.append(f"cannot {what} another computer's shared folders themselves; open one to work on the files in it")
    elif any(not fs.is_writable(s) for s in sources):
        blocking.append(f"cannot {what} items inside an archive (read-only); copy them out instead")


def plan_copy(fs: FileSystem, sources: Sequence[str], dest_dir: str, *, flatten: bool = False, watch=None, make_dest: bool = False,
              new_name: str = "", only: str = "") -> Plan:
    """Copy files and folders into ``dest_dir``. ``flatten`` puts every file straight into it. ``watch(n)`` is called
    as the plan grows (``n`` steps so far); it may raise ``Cancelled`` to stop a plan of a huge tree.

    ``make_dest``: a missing destination is made first (the plan's first steps). ``new_name``: the one source gets this name there
    (copy as). ``only``: a name pattern (``*.jpg;*.png !thumb*``, as Mark by Pattern): only files that match are copied, and
    folders only when something in them is."""
    ops: list = []
    warnings: list = []
    blocking: list = []
    skipped: list = []
    taken: set = set()
    if make_dest:
        ops.extend(Op(Kind.MKDIR, "", folder, is_dir=True) for folder in _folders_to_make(fs, dest_dir, blocking))
    else:
        _check_destination(fs, dest_dir, blocking)
    cleaned = _clean_sources(fs, sources, "copy", blocking)
    if new_name and len(cleaned) != 1:
        blocking.append("a new name is for one item only")
    elif new_name and check_name(new_name):
        blocking.append(f"{new_name}: {check_name(new_name)}")
    wanted = None
    if only:
        from .patterns import parse
        pattern = parse(only, case_sensitive=fs.case_sensitive)
        wanted = lambda name: pattern.matches(name, False)          # noqa: E731
    for src in cleaned:
        if watch is not None:
            watch(len(ops))
        e = _stat(fs, src)
        name = new_name or fs.basename(src)
        if e is None:
            warnings.append(f"no longer there, left out: {src}")
            skipped.append(src)
        elif e.is_link:
            warnings.append(f"link skipped (links are not followed): {src}")
            skipped.append(src)
        elif _unsafe_name(src, dest_dir, name):
            warnings.append(f"left out, {_unsafe_name(src, dest_dir, name)}: {src}")
            skipped.append(src)
        elif e.is_dir:
            if _within(fs, dest_dir, src) and path_key(dest_dir) != path_key(fs.dirname(src)):
                blocking.append(f"cannot copy a folder into itself: {src}")
            elif flatten:
                for f in _flat_files(fs, src, warnings):
                    if wanted is not None and not wanted(fs.basename(f.path)):
                        continue
                    why = _unsafe_name(f.path, dest_dir, fs.basename(f.path))
                    if why:
                        warnings.append(f"left out, {why}: {f.path}")
                        continue
                    dst = fs.join(dest_dir, fs.basename(f.path))
                    ops.append(Op(Kind.COPY, f.path, dst, size=f.size, src_mtime=f.mtime,
                                  **_placed(fs, f.path, dst, taken, False)))
            else:
                _tree_ops(fs, src, fs.join(dest_dir, name), taken, ops, warnings, watch)
        elif wanted is not None and not wanted(fs.basename(src)):
            skipped.append(src)
        else:
            dst = fs.join(dest_dir, name)
            ops.append(Op(Kind.COPY, src, dst, size=e.size, src_mtime=e.mtime, **_placed(fs, src, dst, taken, False)))
    if wanted is not None:
        ops = _only_matching(fs, ops, wanted)
    return Plan("Copy", tuple(ops), tuple(warnings), tuple(blocking), tuple(skipped))


def _only_matching(fs: FileSystem, ops: list, wanted) -> list:
    """The steps of a filtered copy: the files whose names ``wanted`` accepts, and the folders that hold one of them (a copy of
    ``*.jpg`` from a tree does not leave a trail of empty folders). The destination's own folders made first stay."""
    files = [op for op in ops if op.kind is Kind.COPY and wanted(fs.basename(op.src))]
    needed: set = set()
    for op in files:
        here = fs.dirname(op.dst)
        while here and path_key(here) not in needed:
            needed.add(path_key(here))
            above = fs.dirname(here)
            if above == here:
                break
            here = above
    keep = {id(op) for op in files}
    return [op for op in ops if id(op) in keep or (op.kind is Kind.MKDIR and (not op.src or path_key(op.dst) in needed))]


def skip_same(plan: Plan, fs: FileSystem, by_content: bool = False, cancel: Optional[CancelToken] = None, watch=None) -> Plan:
    """Copy plan step 5, "finish the job": leave out every file that is already at its destination and the same, so a second run after a
    failed one copies only what is missing or changed, with no questions. The same means what the conflict box calls identical (size and
    time, with the summer-time hour), or with ``by_content`` (Verify on) the same size and bytes, which reads both files: call it on a
    thread, with the planning job's ``cancel`` and ``watch(n)`` so its Cancel stops the reading."""
    from .compare import same_content
    keep, skipped = [], list(plan.skipped)
    for n, op in enumerate(plan.ops):
        if watch is not None:
            watch(n)
        check(cancel)
        same = (op.kind is Kind.COPY and bool(op.conflict)
                and (not op.is_dir and not op.dst_is_dir and op.dst_size == op.size and same_content(fs, op.src, op.dst, cancel)
                     if by_content else looks_identical(op)))
        if same:
            skipped.append(op.dst)
        else:
            keep.append(op)
    if len(keep) == len(plan.ops):
        return plan
    left = len(plan.ops) - len(keep)
    note = f"{left:,} file{'s are' if left != 1 else ' is'} already there and the same: left out"
    return replace(plan, ops=tuple(keep), skipped=tuple(skipped), warnings=plan.warnings + (note,))


def bad_relative(rel: str) -> str:
    """Why ``rel`` cannot be a path below a folder ("" when it can): it must be relative, with no ``..``, no drive and no empty part."""
    if not isinstance(rel, str) or not rel.strip():
        return "an empty path"
    parts = rel.replace(chr(92), "/").split("/")
    if rel.startswith(("/", chr(92))) or ":" in parts[0] or any(p in ("", ".", "..") for p in parts):
        return f"not a path below the folder: {rel}"
    return ""


def plan_copy_paths(fs: FileSystem, source_root: str, dest_root: str, rels: Sequence[str], *, watch=None) -> Plan:
    """Copy the files at ``rels`` (paths below ``source_root``, with ``/``) to the same places below ``dest_root``, making the folders
    that are missing. For copying what a comparison found missing on the other side, scattered over many folders, without copying
    the rest of those folders. A name that is taken is a conflict, as in ``plan_copy``."""
    ops: list = []
    warnings: list = []
    blocking: list = []
    skipped: list = []
    taken: set = set()
    made: set = set()
    _check_destination(fs, dest_root, blocking)
    if blocking:
        return Plan("Copy", (), (), tuple(blocking), ())
    for rel in rels:
        why = bad_relative(rel)
        if why:
            blocking.append(why)
            continue
        if watch is not None and len(ops) % 200 == 0:
            watch(len(ops))
        parts = rel.replace(chr(92), "/").split("/")
        src = fs.join(source_root, *parts)
        why = next((w for w in (_unsafe_name(src, dest_root, part) for part in parts) if w), "")
        if why:
            blocking.append(f"{rel}: {why}")
            continue
        e = _stat(fs, src)
        if e is None:
            warnings.append(f"no longer there, left out: {src}")
            skipped.append(src)
            continue
        if e.is_link:
            warnings.append(f"link skipped (links are not followed): {src}")
            skipped.append(src)
            continue
        for depth in range(1, len(parts)):                    # the folders on the way, top first, made once
            key = "/".join(parts[:depth])
            if key in made:
                continue
            made.add(key)
            dst_dir = fs.join(dest_root, *parts[:depth])
            there = _stat(fs, dst_dir)
            if there is not None and there.is_dir:
                continue
            ops.append(Op(Kind.MKDIR, fs.join(source_root, *parts[:depth]), dst_dir, is_dir=True,
                          **_placed(fs, fs.join(source_root, *parts[:depth]), dst_dir, taken, True)))
        dst = fs.join(dest_root, *parts)
        if e.is_dir:
            _tree_ops(fs, src, dst, taken, ops, warnings, watch)
        else:
            ops.append(Op(Kind.COPY, src, dst, size=e.size, src_mtime=e.mtime, **_placed(fs, src, dst, taken, False)))
    return Plan("Copy", tuple(ops), tuple(warnings), tuple(blocking[:20]), tuple(skipped))


def same_volume(fs: FileSystem, a: str, b: str) -> bool:
    """Whether a rename from ``a`` to ``b`` stays on one drive. A virtual file system counts as one volume (it decides whether it
    can rename), but not the same one as another file system or another server: that is a copy and a delete. A failed look counts
    as one drive too."""
    if fs.scheme:
        return True
    if has_scheme(a) or has_scheme(b):
        return _place(a) == _place(b)
    try:
        if IS_WINDOWS:
            return os.path.splitdrive(os.path.abspath(a))[0].lower() == os.path.splitdrive(os.path.abspath(b))[0].lower()
        return os.lstat(a).st_dev == os.stat(b).st_dev     # a link is where it is, not where it points
    except OSError:
        return True


def _place(path: str) -> str:
    """Which file system (and, for a server, which one) a path is on: the part before the first slash after ``scheme://``."""
    if not has_scheme(path):
        return ""
    scheme, _sep, rest = path.partition("://")
    return scheme + "://" + (rest.split("/", 1)[0] if scheme + "://" in SERVER_SCHEMES else "")


def _folders_to_make(fs: FileSystem, folder: str, blocking: list) -> list:
    """The folders that are missing from ``folder`` up to the first one that is there, the topmost first. A file in the way, or a read-only
    place, is said in ``blocking``."""
    missing: list = []
    here = folder
    while True:
        found = _stat(fs, here)
        if found is not None:
            if not found.is_dir:
                blocking.append(f"cannot make {folder}: {here} is a file")
            elif not fs.is_writable(here):
                blocking.append("this folder is read-only (items inside an archive cannot be added or changed yet)")
            break
        missing.append(here)
        above = fs.dirname(here)
        if not above or above == here:
            blocking.append(f"the destination folder does not exist: {folder}")
            break
        here = above
    return missing[::-1]


def plan_move(fs: FileSystem, sources: Sequence[str], dest_dir: str, *, watch=None, make_dest: bool = False, new_name: str = "") -> Plan:
    """Move ``sources`` into ``dest_dir``. With ``make_dest`` a missing destination (and the folders above it) is not an error: the plan begins
    with steps that make it, so nothing is made until the plan runs. ``new_name``: the one source gets this name there."""
    ops: list = []
    warnings: list = []
    blocking: list = []
    skipped: list = []
    taken: set = set()
    if make_dest:
        ops.extend(Op(Kind.MKDIR, "", folder, is_dir=True) for folder in _folders_to_make(fs, dest_dir, blocking))
    else:
        _check_destination(fs, dest_dir, blocking)
    _check_sources_writable(fs, sources, "move", blocking)
    cleaned = _clean_sources(fs, sources, "move", blocking)
    if new_name and len(cleaned) != 1:
        blocking.append("a new name is for one item only")
    elif new_name and check_name(new_name):
        blocking.append(f"{new_name}: {check_name(new_name)}")
    for src in cleaned:
        if watch is not None:
            watch(len(ops))
        e = _stat(fs, src)
        name = new_name or fs.basename(src)
        dst = fs.join(dest_dir, name)
        if e is None:
            warnings.append(f"no longer there, left out: {src}")
            skipped.append(src)
        elif _unsafe_name(src, dest_dir, name):
            warnings.append(f"left out, {_unsafe_name(src, dest_dir, name)}: {src}")
            skipped.append(src)
        elif path_key(src) == path_key(dst) or _same_file(fs, src, dst):
            warnings.append(f"already in that folder, left out: {src}")
            skipped.append(src)
        elif e.is_dir and _within(fs, dest_dir, src):
            blocking.append(f"cannot move a folder into itself: {src}")
        elif e.is_link and not same_volume(fs, src, dest_dir):
            # a copy would take what the link points at, and finishing the move would then empty that place
            blocking.append(f"a link cannot be moved to another drive (make a new link there instead): {src}")
        elif e.is_dir and not same_volume(fs, src, dest_dir):
            # another drive: copy the whole tree (folders merge, as in a copy), then take away the source files
            # that really were copied. Nothing is removed from the source unless every copy succeeded.
            group = len([o for o in ops if o.kind is Kind.FINISH_MOVE]) + 1
            first = len(ops)
            _tree_ops(fs, src, dst, taken, ops, warnings, watch)
            for k in range(first, len(ops)):
                ops[k] = replace(ops[k], group=group)
            ops.append(Op(Kind.FINISH_MOVE, src, dst, is_dir=True, group=group))
        else:
            fields = _placed(fs, src, dst, taken, False)   # a folder never merges on a move
            ops.append(Op(Kind.MOVE, src, dst, size=e.size, is_dir=e.is_dir, src_mtime=e.mtime, **fields))
    return Plan("Move", tuple(ops), tuple(warnings), tuple(blocking), tuple(skipped))


def plan_rename_many(fs: FileSystem, pairs: Sequence[tuple]) -> Plan:
    """Rename ``(path, new_name)`` pairs. A target that exists, even one that is itself being
    renamed in this batch, is a conflict, so swaps and chains are never done half way."""
    ops: list = []
    warnings: list = []
    blocking: list = []
    skipped: list = []
    taken: set = set()
    _check_sources_writable(fs, [p for p, _n in pairs], "rename", blocking)
    for src, new_name in pairs:
        why = check_name(new_name)
        e = _stat(fs, src)
        if why:
            blocking.append(f"{fs.basename(src)}: {why}")
            continue
        if e is None:
            warnings.append(f"no longer there, left out: {src}")
            skipped.append(src)
            continue
        dst = fs.join(fs.dirname(src), new_name)
        if fs.basename(src) == new_name:
            skipped.append(src)
            continue
        # only differs in case, on a case-insensitive system (Windows, or a Mac or FAT volume that ignores case)
        case_only = path_key(src) == path_key(dst) or (not fs.scheme and is_case_only_change(src, dst))
        if case_only:
            ops.append(Op(Kind.RENAME, src, dst, is_dir=e.is_dir, size=e.size, src_mtime=e.mtime))
            taken.add(path_key(dst))
        else:
            ops.append(Op(Kind.RENAME, src, dst, is_dir=e.is_dir, size=e.size, src_mtime=e.mtime,
                          **_placed(fs, src, dst, taken, False)))
    return Plan("Rename", tuple(ops), tuple(warnings), tuple(blocking), tuple(skipped))


def plan_rename(fs: FileSystem, path: str, new_name: str) -> Plan:
    return plan_rename_many(fs, [(path, new_name)])


def plan_delete(fs: FileSystem, sources: Sequence[str], *, to_trash: bool = True) -> Plan:
    ops: list = []
    warnings: list = []
    skipped: list = []
    blocking: list = []
    no_bin = binned = 0
    _check_sources_writable(fs, sources, "delete", blocking)
    for src in _clean_sources(fs, sources, "delete", blocking):
        e = _stat(fs, src)
        if e is None:
            warnings.append(f"no longer there, left out: {src}")
            skipped.append(src)
        else:
            on_network = to_trash and _no_bin(src)                # a network drive or a USB stick has no recycle bin
            ops.append(Op(Kind.DELETE, src, is_dir=e.is_dir, size=e.size, src_mtime=e.mtime,
                          to_trash=to_trash and not on_network))
            no_bin += on_network
            binned += on_network and fs.has_bin(src)
    if ops and not to_trash:
        warnings.append("these items will be deleted permanently and cannot be brought back")
    elif no_bin and binned == no_bin:                             # a cloud service that keeps deleted files for a while (card 133B)
        warnings.append(f"{no_bin} item{'s are' if no_bin != 1 else ' is'} on a cloud service: Dossier cannot bring "
                        f"{'them' if no_bin != 1 else 'it'} back, but the service keeps {'them' if no_bin != 1 else 'it'} in its own bin for a while")
    elif no_bin:
        warnings.append(f"{no_bin} item{'s are' if no_bin != 1 else ' is'} on a network drive, server or USB stick, which has no recycle bin: "
                        f"{'they' if no_bin != 1 else 'it'} will be deleted permanently and cannot be brought back")
    return Plan("Delete" if not to_trash else "Delete to the recycle bin", tuple(ops), tuple(warnings), tuple(blocking), tuple(skipped))


# executing -----------------------------------------------------------------------------------
Trasher = Callable[[str], None]


def describe_op(op: "Op") -> str:
    """One line for a planned step: what it does and to what (the command line and the Health window's preview show it)."""
    kind = op.kind.value
    if op.dst:
        return f"{kind:<6} {op.src}  ->  {op.dst}" if op.src else f"{kind:<6} {op.dst}"
    return f"{kind:<6} {op.src}"


def default_trash(path: str) -> None:
    """Send one item to the recycle bin (Windows) or the freedesktop trash (Linux)."""
    try:
        from send2trash import send2trash
    except ImportError as e:  # the item stays where it is
        raise OSError("the recycle bin is not available (send2trash is not installed)") from e
    if needs_exact_path(path):                 # the shell drops the dot or space at the end and would take the neighbour with that name
        raise OSError("Windows' recycle bin cannot take a name that ends with a dot or a space: rename it first, or delete it permanently")
    send2trash(os.path.normpath(strip_longpath(path)))


@dataclass
class OpResult:
    op: Op
    status: str            # done | skipped | failed | cancelled
    error: str = ""
    attempts: int = 1      # more than one when a locked file was tried again
    seconds: float = 0.0   # how long the step took, waits for a locked file or the network included (the Export Log shows it)
    damage: Optional[object] = None   # a rescue copy that could not read all of its original: its RescueReport (status stays "done")

    @property
    def outcome_text(self) -> str:
        """The step's result in words, for reports and logs: "copied with damage: 12.0 KB of ..." for a rescue copy with holes."""
        if self.status == "done" and self.damage is not None:
            return "copied with damage: " + self.damage.describe(most=50)
        return self.status + (f": {self.error}" if self.error else "")


@dataclass
class Result:
    results: list = field(default_factory=list)
    cancelled: bool = False
    aborted: bool = False                          # the user chose to stop after an error: later steps never started
    action: Optional[UndoAction] = None
    tags_lost: list = field(default_factory=list)  # copies whose drive cannot hold the tags of the original
    rescue: bool = False                           # the job went on as a rescue copy (it met a disk that cannot read some places)
    rescue_declined: bool = False                  # it met one, and the owner said no to the rescue copy

    @property
    def damaged(self) -> list:
        """Files copied with damage: in place under their own names, with zeros where the disk could not be read."""
        return [r for r in self.results if r.status == "done" and r.damage is not None]

    @property
    def retried(self) -> list:
        return [r for r in self.results if r.attempts > 1]

    @property
    def failed(self) -> list:
        return [r for r in self.results if r.status == "failed"]

    @property
    def done(self) -> list:
        return [r for r in self.results if r.status == "done"]


@dataclass
class SelectionEffects:
    moved: dict = field(default_factory=dict)     # old path -> new path
    removed: list = field(default_factory=list)   # paths that no longer exist


def selection_effects(result: Result) -> SelectionEffects:
    """What a finished (or cancelled) run did to paths, so the shared selection can follow it."""
    effects = SelectionEffects()
    for r in result.results:
        if r.status == "done" and r.op.kind is Kind.DELETE:
            effects.removed.append(r.op.src)
        elif r.status == "done" and r.op.kind in (Kind.MOVE, Kind.RENAME, Kind.FINISH_MOVE):
            effects.moved[r.op.src] = r.op.dst
    return effects


def _remove_tree(fs: FileSystem, path: str, cancel: Optional[CancelToken] = None) -> None:
    check(cancel)                                 # closing the window or pressing Cancel stops a big delete between items
    e = fs.stat(path)
    if e.is_dir and not e.is_link:
        for child in fs.list(path):
            _remove_tree(fs, fs.join(path, fs.basename(child.path)), cancel)
    fs.remove(path)


SMALL_FILE_LIMIT = 8 * 1024 * 1024        # files up to this size are copied by several workers at once
MIN_FILES_FOR_WORKERS = 4                 # fewer small files than this are not worth a pool


@dataclass
class ExecOptions:
    """How a plan is run. The defaults are what a user wants without asking."""
    workers: Optional[int] = None         # None: choose by the target; 1 forces one file at a time
    small_limit: int = SMALL_FILE_LIMIT
    retries: int = 3                      # extra tries for a locked file (the virus scanner has it for a moment)
    retry_delay: float = 0.25             # first wait; doubles each try
    network_retries: int = 20             # extra tries when the network or the server went away (robocopy /R); about nine minutes
    network_wait: float = 30.0            # the longest wait between them, in seconds (robocopy /W); the first ones are shorter
    on_wait: Optional[Callable] = None    # (op, try number, of how many, seconds, error text): a network wait has begun
    folder_times: bool = True             # a folder the copy made gets the modified time of the folder it copies (robocopy /DCOPY:T)
    limit_bps: Optional[int] = None       # copy speed limit in bytes per second, for all workers together
    verify: bool = False                  # read every copy back and compare it with the original (C6)
    flush: Optional[bool] = None          # push the data to the device at the end: None = only for removable and network targets
    native_copy: bool = True              # large local files go through the operating system's own copy (C5)
    on_item: Optional[Callable] = None    # (op, number started, number of steps): which item is being worked on
    on_file_bytes: Optional[Callable] = None   # (op, bytes done, size): a big file's own progress (big files go one at a time)
    on_error: Optional[Callable] = None   # (op, error text) -> "retry" | "skip" | "abort", after the retries ran out
    rescue: bool = False                  # copy every local file as a rescue copy from the start (core/rescue.py)
    rescue_options: Optional[RescueOptions] = None   # the time limits of a rescue copy (None: the defaults)
    on_bad_media: Optional[Callable] = None    # (op, error text) -> True to go on as a rescue copy; asked once per job (352B)
    rescue_unasked: bool = True           # the answer when nobody is asked (no on_bad_media): go on as a rescue copy


SKIP, RETRY, ABORT = "skip", "retry", "abort"
_BUSY_WINERRORS = (5, 32, 33)             # access denied, sharing violation, lock violation
_BUSY_ERRNOS = (errno.EBUSY, errno.ETXTBSY, errno.EAGAIN)


def is_transient(error: OSError) -> bool:
    """A failure that may pass by itself: a file another program holds for a moment. A missing file, a full
    disk, a read-only system or a name that is taken will not."""
    if isinstance(error, (FileNotFoundError, FileExistsError, NotADirectoryError, IsADirectoryError)):
        return False
    if isinstance(error, NotWritable):
        return False
    if error.errno == errno.ENOSPC:
        return False
    return (isinstance(error, PermissionError) or getattr(error, "winerror", None) in _BUSY_WINERRORS
            or error.errno in _BUSY_ERRNOS)


_NET_WINERRORS = (53, 59, 64, 121, 1231, 1236, 2250)   # network path not found, unexpected network error, the network name is no longer
#                                                      # available, semaphore timeout, network unreachable, connection aborted,
#                                                      # the network connection does not exist
_NET_ERRNOS = tuple(getattr(errno, n) for n in ("ETIMEDOUT", "ECONNRESET", "ECONNABORTED", "EHOSTUNREACH", "ENETUNREACH", "ENETDOWN",
                                                "ENETRESET", "EPIPE", "EHOSTDOWN") if hasattr(errno, n))


def is_network_error(error: OSError) -> bool:
    """A failure of the network or the server, not of the file: worth waiting for, longer than for a locked file. A server session
    that is gone for good (``NotConnected``: nobody is logging in again) is not."""
    if type(error).__name__ == "NotConnected":
        return False
    if isinstance(error, (TimeoutError, ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
        return True
    return getattr(error, "winerror", None) in _NET_WINERRORS or error.errno in _NET_ERRNOS


def network_wait(tries: int, longest: float) -> float:
    """The wait before network retry ``tries`` (0 for the first): 5, 10, 20 seconds and so on, never longer than ``longest``."""
    return min(longest, 5.0 * (2 ** tries))


def target_kind(plan: Plan) -> str:
    """What the files are copied to: fixed, removable, network, optical (fixed when it cannot be told)."""
    try:
        dest = next((op.dst for op in plan.ops if op.kind in (Kind.COPY, Kind.MOVE)), "")
        drive = drive_of(dest, list_drives()) if dest else None
        return drive.kind if drive else "fixed"
    except Exception:                          # the drive list must never stop a copy
        return "fixed"


def choose_workers(fs: FileSystem, plan: Plan, small_count: int, options: ExecOptions) -> int:
    """How many files to copy at once. The cost of a small file is mostly waiting (the virus scanner, the
    file system), so several at once is much faster on a normal disk; on a USB stick, a network share or an
    optical drive it only makes the device seek, so there it is kept low. A single big file never gets a pool."""
    if options.workers is not None:
        return max(1, options.workers)
    if small_count < MIN_FILES_FOR_WORKERS:
        return 1
    cpus = os.cpu_count() or 4
    if fs.scheme:                              # a virtual or remote system: a few connections, never a flood
        return min(4, cpus)
    kind = target_kind(plan)
    if kind in ("removable", "network"):
        return 2
    if kind == "optical":
        return 1
    return max(2, min(8, cpus))


class _Progress:
    """Overall progress that several workers add to. Each running file reports its own bytes; this keeps the
    sum, and a file that ends (done or failed) is counted in full so the bar reaches the end."""

    def __init__(self, callback: Optional[ProgressFn], total: int) -> None:
        self._callback, self._total = callback, total
        self._lock = threading.Lock()
        self._done = 0
        self._seen: dict = {}

    def partial(self, key: int, done_in_item: int) -> None:
        with self._lock:
            self._done += done_in_item - self._seen.get(key, 0)
            self._seen[key] = done_in_item
            self._emit()

    def finish(self, key: int, unit: int) -> None:
        self.partial(key, unit)

    def _emit(self) -> None:
        if self._callback is not None:
            self._callback(min(self._done, self._total), self._total)


def execute(
    plan: Plan,
    fs: FileSystem,
    *,
    progress: Optional[ProgressFn] = None,
    cancel: Optional[CancelToken] = None,
    trasher: Trasher = default_trash,
    undo_log: Optional[UndoLog] = None,
    options: Optional[ExecOptions] = None,
) -> Result:
    """Run a plan. One failing step is reported and the rest carry on; cancel stops promptly (a half-copied
    file is removed), and what was already done stays undoable.

    Order of work: the folders to create first, then the small files by several workers at once, then the big
    files one at a time, then every other step (moves, renames, deletes) in plan order. The undo journal and
    the list of results are always in plan order, whatever order the workers finished in."""
    if not plan.executable:
        raise PlanNotReady("; ".join(plan.blocking) or "the plan has unresolved conflicts or nothing to do")
    opts = options or ExecOptions()
    copies_all = [op for op in plan.ops if op.kind is Kind.COPY]
    local_target = fs.scheme == "" and all(not has_scheme(op.dst) for op in copies_all)
    flush_wanted = opts.flush if opts.flush is not None else target_kind(plan) in ("removable", "network")
    want_flush = bool(flush_wanted and local_target and copies_all)
    flush_moves = bool(flush_wanted and fs.scheme == "")    # a file moved to another drive is flushed before its original goes
    verify_extra = sum(max(op.size, 1) for op in copies_all) if opts.verify else 0     # reading back is work too
    flush_share = max(len(copies_all), plan.total_work // 50) if want_flush else 0        # the last 2 percent of the bar
    done = _Progress(progress, plan.total_work + verify_extra + flush_share)
    outcomes: dict = {}                              # plan index -> (OpResult, [Step])
    copied_from: dict = {}                           # plan index -> the size and time of an original when its copy began (a folder's move)
    tags_lost: list = []                             # copies that could not get the tags of their originals
    trash_lock = threading.Lock()                    # the recycle bin is asked one item at a time
    ask_lock = threading.Lock()                      # so is the user
    stop = threading.Event()                         # set when the user chose to abort
    started, started_lock = [0], threading.Lock()
    network_down = threading.Event()                 # set when the network stayed away through every wait: later files fail at once
    made_folders: list = []                          # folders this run made, to get their originals' times at the end
    made_lock = threading.Lock()
    visible_steps = sum(1 for op in plan.ops if op.kind is not Kind.MKDIR)
    limit = SpeedLimit(opts.limit_bps) if opts.limit_bps else None
    pause = time.sleep if opts.retry_delay else (lambda _s: None)
    rescue_on = threading.Event()                    # set: local files are copied as rescue copies (asked once per job, 352B)
    if opts.rescue:
        rescue_on.set()
    rescue_answer: list = [None]                     # the owner's answer to "go on as a rescue copy?", once it was asked
    rescue_opts = opts.rescue_options or RescueOptions()

    def safe_trasher(path: str) -> None:
        with trash_lock:
            trasher(path)

    def wait_to_retry(seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if cancel is not None and cancel.cancelled:
                raise Cancelled()
            pause(min(0.05, max(0.0, end - time.monotonic())))

    def run_one(i: int, op: Op) -> None:
        try:
            check(cancel)                            # waits here while paused, so no kind of step begins during a pause
        except Cancelled:
            return                                   # never started: it has no result
        if (cancel is not None and cancel.cancelled) or stop.is_set():
            return                                   # never started: it has no result
        counts_bytes = op.kind is Kind.COPY or (op.kind is Kind.MOVE and not op.is_dir)
        if opts.on_item is not None and op.kind is not Kind.MKDIR:
            with started_lock:
                started[0] += 1
                number = started[0]
            opts.on_item(op, number, visible_steps)
        size_unit = max(op.size, 1) if counts_bytes else 1
        unit = size_unit * (2 if opts.verify and op.kind is Kind.COPY else 1)
        file_bytes = opts.on_file_bytes if counts_bytes and op.size > opts.small_limit else None

        def sub(d: int, _t: int) -> None:
            if progress:
                done.partial(i, min(d, size_unit))
            if file_bytes is not None:
                file_bytes(op, min(d, op.size), op.size)
        if not progress and file_bytes is None:
            sub = None
        sub_verify = (lambda d: done.partial(i, size_unit + min(d, size_unit))) if progress else None
        attempts, tries, net_tries = 0, 0, 0
        began = time.monotonic()
        in_folder_move = op.kind is Kind.COPY and op.group > 0
        made_from = None                             # the original of a folder made here: its time is read now, a move takes it away
        if op.kind is Kind.MKDIR and opts.folder_times and op.src and _stat(fs, op.dst) is None:
            made_from = _stat(fs, op.src)
        while True:
            steps: list = []
            attempts += 1
            rescuing = rescue_on.is_set() and op.kind is Kind.COPY
            try:
                report = None
                if op.kind is Kind.FINISH_MOVE:
                    _finish_move(op, indexed, outcomes, fs, copied_from, flush=flush_moves)
                else:
                    if in_folder_move:
                        copied_from[i] = _version(fs, op.src)
                    report = _run_op(op, fs, steps, sub, cancel, safe_trasher, limit, opts.native_copy,
                                     sub_verify if opts.verify and not rescuing else False, tags_lost, flush=flush_moves,
                                     rescue=rescue_opts if rescuing else None)
                damage = report if report is not None and report.damaged else None
                if damage is not None and damage.saved_as:
                    op = replace(op, dst=damage.saved_as, overwrite=False)
                outcome = OpResult(op, "done", attempts=attempts, damage=damage)
                done.finish(i, unit)
                network_down.clear()                 # something worked: the network is back
                if made_from is not None:
                    with made_lock:
                        made_folders.append((op.dst, made_from.mtime))
                break
            except Cancelled:
                outcome = OpResult(op, "cancelled", attempts=attempts)
                break
            except OSError as e:
                if not rescuing and op.kind is Kind.COPY and is_bad_media(e) and _can_rescue(fs, op):
                    with ask_lock:                   # one question per job; a second worker waits for the first answer
                        if rescue_answer[0] is None and not stop.is_set():
                            rescue_answer[0] = (bool(opts.on_bad_media(op, str(e))) if opts.on_bad_media is not None
                                                else opts.rescue_unasked)
                            if rescue_answer[0]:
                                rescue_on.set()
                    if rescue_on.is_set():
                        done.partial(i, 0)
                        continue                     # this file again, as a rescue copy; the rest of the job copies that way too
                if is_network_error(e) and net_tries < opts.network_retries and not network_down.is_set():
                    seconds = network_wait(net_tries, opts.network_wait)
                    if opts.on_wait is not None:
                        opts.on_wait(op, net_tries + 1, opts.network_retries, seconds, str(e))
                    try:
                        wait_to_retry(seconds)
                    except Cancelled:
                        outcome = OpResult(op, "cancelled", attempts=attempts)
                        break
                    net_tries += 1
                    if net_tries >= opts.network_retries:
                        network_down.set()           # this was the last wait: after it, nobody else waits all over again
                    done.partial(i, 0)
                    continue
                if is_transient(e) and tries < opts.retries:
                    try:
                        wait_to_retry(opts.retry_delay * (2 ** tries))
                    except Cancelled:
                        outcome = OpResult(op, "cancelled", attempts=attempts)
                        break
                    tries += 1
                    done.partial(i, 0)
                    continue
                decision = SKIP
                if opts.on_error is not None:
                    with ask_lock:
                        decision = ABORT if stop.is_set() else opts.on_error(op, str(e))
                if decision == RETRY and not (cancel is not None and cancel.cancelled):
                    tries = 0
                    done.partial(i, 0)
                    continue
                if decision == ABORT:
                    stop.set()
                outcome = OpResult(op, "failed", str(e), attempts=attempts)
                done.finish(i, unit)
                break
        outcome.seconds = time.monotonic() - began
        outcomes[i] = (outcome, steps)

    indexed = list(enumerate(plan.ops))
    folders = [(i, op) for i, op in indexed if op.kind is Kind.MKDIR]
    copies = [(i, op) for i, op in indexed if op.kind is Kind.COPY]
    small = [(i, op) for i, op in copies if op.size <= opts.small_limit]
    big = [(i, op) for i, op in copies if op.size > opts.small_limit]
    others = [(i, op) for i, op in indexed if op.kind not in (Kind.MKDIR, Kind.COPY)]
    workers = choose_workers(fs, plan, len(small), opts)
    try:
        for i, op in folders:
            run_one(i, op)
        if workers > 1 and len(small) > 1:
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="dossier-copy") as pool:
                for future in [pool.submit(run_one, i, op) for i, op in small]:
                    future.result()                  # a bug in a worker is raised here, not swallowed
        else:
            for i, op in small:
                run_one(i, op)
        for i, op in big + others:
            run_one(i, op)
        _set_folder_times(fs, made_folders)
        if want_flush and not stop.is_set() and not (cancel is not None and cancel.cancelled):
            _flush_pass(outcomes, done, flush_share, cancel)
    finally:
        result = Result()
        result.tags_lost = list(tags_lost)
        steps_in_order: list = []
        for i in sorted(outcomes):
            outcome, steps = outcomes[i]
            result.results.append(outcome)
            steps_in_order.extend(steps)
            if outcome.status == "cancelled":
                result.cancelled = True
        if cancel is not None and cancel.cancelled and len(outcomes) < len(plan.ops):
            result.cancelled = True
        result.aborted = stop.is_set()
        result.rescue = rescue_on.is_set()
        result.rescue_declined = rescue_answer[0] is False
        if steps_in_order:
            result.action = UndoAction(plan.title, steps_in_order)
            if undo_log is not None:
                undo_log.push(result.action)
    return result


def _set_folder_times(fs: FileSystem, folders: list) -> None:
    """Give each folder the copy made the modified time of the folder it copies. Writing into a folder changes its time, so this
    comes after everything else, deepest folder first. A time that cannot be set is left (a folder's time is never worth a failure)."""
    for dst, mtime in sorted(folders, key=lambda f: len(f[0]), reverse=True):
        try:
            fs.set_mtime(dst, mtime)
        except Exception:   # noqa: BLE001 -- see above
            pass


def _flush_pass(outcomes: dict, done: _Progress, share: int, cancel) -> None:
    """Push every copied file to the device, so "done" means the data is there and not only in the cache. A file
    that cannot be flushed is reported as failed; the bar moves one step per file inside its last 2 percent."""
    copied = [(i, o) for i, (o, _s) in sorted(outcomes.items()) if o.status == "done" and o.op.kind is Kind.COPY]
    each = max(1, share // max(1, len(copied)))
    for n, (i, outcome) in enumerate(copied):
        if cancel is not None and cancel.cancelled:
            return
        try:
            flush_file(outcome.op.dst)
        except OSError as e:
            outcomes[i] = (OpResult(outcome.op, "failed", f"copied, but could not be flushed to the device: {e}",
                                    attempts=outcome.attempts), outcomes[i][1])
        done.finish(-1 - n, each)


def _version(fs: FileSystem, path: str) -> tuple:
    e = fs.stat(path)
    return e.size, e.mtime


def _finish_move(op: Op, indexed: list, outcomes: dict, fs: FileSystem, copied_from: dict, flush: bool = False) -> None:
    """The last step of a folder moved to another drive. Only when every file of the folder was copied (and has
    the size of its original, which was not changed since: ``copied_from``) are the originals removed, then the folders that
    are empty by then; otherwise nothing is touched and the user is told. ``flush`` pushes every copy to the device first (a stick or a share),
    so the originals never go while the copies are only in the cache. Nothing is journaled: this move has no undo."""
    members = [(i, o) for i, o in indexed if o.group == op.group and o.kind in (Kind.COPY, Kind.MKDIR)]
    files = [(i, o) for i, o in members if o.kind is Kind.COPY]
    not_done = [o for i, o in files if i not in outcomes or outcomes[i][0].status != "done"]
    if not_done:
        raise OSError(f"{len(not_done)} of {len(files)} files were not copied, so nothing was removed from {op.src}")
    damaged = [o for i, o in files if getattr(outcomes[i][0], "damage", None) is not None]
    if damaged:                                   # a rescue copy is never a reason to remove the only whole-as-can-be original
        raise OSError(f"{len(damaged)} of {len(files)} files were copied with damage (the disk could not read all of them), "
                      f"so nothing was removed from {op.src}")
    for _i, o in files:
        if _same_file(fs, o.src, o.dst):
            raise OSError(f"{fs.basename(o.src)} and its copy are the same file (one place by two names), so nothing was removed from {op.src}")
        if fs.stat(o.dst).size != fs.stat(o.src).size:
            raise OSError(f"the copy of {fs.basename(o.src)} does not match the original, so nothing was removed from {op.src}")
    if flush:
        for _i, o in files:
            try:
                flush_file(o.dst)
            except OSError as e:
                raise OSError(f"the copy of {fs.basename(o.src)} could not be written through to the device ({e.strerror or e}), "
                              f"so nothing was removed from {op.src}") from e
    changed = [o for i, o in files if _version(fs, o.src) != copied_from[i]]
    if changed:
        raise OSError(f"{fs.basename(changed[0].src)} was changed while the folder was being moved, so nothing was removed from {op.src}")
    stuck = []
    for _i, o in files:
        try:
            fs.remove(o.src)
        except OSError as e:
            stuck.append(f"{fs.basename(o.src)}: {e.strerror or e}")
    folders = sorted((o.src for _i, o in members if o.kind is Kind.MKDIR), key=len, reverse=True)
    for folder in folders:
        try:
            fs.remove(folder)                     # only succeeds when it is empty
        except OSError:
            pass
    if stuck:
        raise OSError(f"copied, but {len(stuck)} originals could not be removed: " + "; ".join(stuck[:3]))


def _can_rescue(fs: FileSystem, op: Op) -> bool:
    """Whether a copy can go on as a rescue copy: its original is a plain file on a local disk (the rescue reader reads the disk
    itself; a server or an archive has no sectors to go round)."""
    try:
        return fs.scheme == "" and not has_scheme(op.src) and fs.writable and fs.system_copy_path(op.src) is not None
    except Exception:   # noqa: BLE001 -- a question about the file system must never stop a copy
        return False


def _use_made_copy(op: Op, fs: FileSystem, cancel, flush: bool) -> None:
    """A step whose copy an interrupted run made: proved the same by content. The original of a moved file then goes, as it would have
    (a file of a moved folder goes with the folder, ``_finish_move``)."""
    if _same_file(fs, op.src, op.dst):
        raise OSError(f"{fs.basename(op.src)} and its copy are the same file (one place by two names), so nothing was changed")
    before = _version(fs, op.src)
    verify_copy(fs, op.src, fs, op.dst, cancel=cancel)
    if op.kind is Kind.MOVE:
        if flush:
            flush_file(op.dst)
        if _version(fs, op.src) != before:
            raise OSError("the original was changed while it was being moved: it was kept, beside the copy made of it")
        fs.remove(op.src)


def _run_op(op: Op, fs: FileSystem, steps: list, progress, cancel, trasher: Trasher, throttle=None,
            native: bool = True, verify=False, tags_lost=None, flush: bool = False, rescue=None):
    """One step. A copy returns what ``copy_file`` returns (a ``RescueReport`` for a rescue copy); every other step None."""
    if op.kind is Kind.MKDIR:
        existing = _stat(fs, op.dst)
        if existing is None:
            fs.mkdir(op.dst, parents=True)
            if op.src:                                             # a folder made for a move has no original
                carry_tags(fs, op.src, fs, op.dst, tags_lost)      # a new folder gets the tags of the one it copies
        elif not existing.is_dir:
            raise FileExistsError(op.dst)
        return
    if op.kind is Kind.DELETE:
        if op.to_trash:
            trasher(op.src)
        else:
            _remove_tree(fs, op.src, cancel)
        return
    if op.made:
        _use_made_copy(op, fs, cancel, flush)
        return
    # An existing target is replaced by a swap: it moves aside only when the new data is complete, and goes to the
    # bin only when the new file is in place. Whatever fails before that leaves the old file where it was.
    no_bin = op.overwrite and _no_bin(op.dst)
    swap = Swap(fs, op.dst, trasher, permanent=no_bin) if op.overwrite and _stat(fs, op.dst) is not None else None
    # Verify reads the new data back while it is still the part file: a copy that does not match is removed and an
    # older file it was to replace stays exactly where it was.
    if op.kind is Kind.COPY:
        check_part = (lambda part: verify_copy(fs, op.src, fs, part, progress=verify, cancel=cancel)) if verify is not False else None
        return copy_file(fs, op.src, fs, op.dst, progress=progress, cancel=cancel, throttle=throttle, native=native,
                         overwrite=swap is not None, swap=swap, tags_lost=tags_lost, check_part=check_part, rescue=rescue)
    else:                                     # MOVE or RENAME
        check_part = (lambda part: verify_copy(fs, op.src, fs, part, cancel=cancel)) if verify is not False else None
        renamed = _move_item(fs, op.src, op.dst, op.is_dir, cancel, progress=progress, throttle=throttle, swap=swap,
                             tags_lost=tags_lost, check_part=check_part, flush=flush)
        if renamed and swap is None:              # only a plain rename can be put back; a copy and delete cannot
            steps.append(Step("moved", op.src, op.dst))
