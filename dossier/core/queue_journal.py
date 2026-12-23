"""A short list of the copies, moves and deletes that were started, kept on disk so they can be continued after a restart.

It is opt-in (Settings > Copy and Move) because it names folders and files. What is kept for a copy, move or delete is the *intention*,
not the plan: what was asked for, the items, and where they were going. After a restart the plan is made again from what is still
there: a source that was already moved is gone and drops out by itself, a file that was copied completely is recognised as identical to
its source and skipped. A half-written file is never mistaken for done: a big file or one that replaces another is written as
``name.dossier-part`` and renamed at the end, and a small new file, which the system copies straight to its name at full size, still
has the time it was made, after the job started, so it is copied again (``is_leftover``). An entry is taken off the list when its operation finishes or the owner cancels
it; it stays when the program is closed or killed while the operation is running or waiting, and when it ended with failed steps
(``note`` then says so).

Anything else that runs as a plan (unpack, synchronise, copy with flatten, what the assistant asks for) is kept as a *plan* entry: the
steps themselves, with the owner's conflict choices already in them. After a restart ``remaining_plan`` drops the steps that are done
(the source is gone, or the destination is already the same file), so only what is left runs.
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, fields, replace
from typing import Optional

from .ops import Kind, Op, Plan, Resolution, conflict_rows, looks_identical
from .transfer import read_exact
from .vfs import FileSystem, stat_or_none

MAX_ENTRIES = 50
KINDS = ("copy", "move", "delete", "plan")
PLAN_KINDS = (Kind.COPY, Kind.MOVE, Kind.DELETE, Kind.FINISH_MOVE)    # a plan with none of these (renames, new folders) is not kept
MAX_PLAN_OPS = 100_000
SAME_TIME = 2.0                                                         # seconds (FAT keeps two)
_SETTLED = ("conflict", "dst_is_dir", "dst_mtime", "dst_size")          # a plan is kept after its conflicts were settled


@dataclass
class Entry:
    kind: str                                   # copy | move | delete | plan
    sources: list
    dest: str = ""                              # the folder the items were going to (copy, move)
    to_trash: bool = True                       # delete: to the recycle bin (False: for good)
    title: str = ""
    started: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    ops: list = field(default_factory=list)     # plan: the steps still to do (Op objects)
    note: str = ""                              # for example "3 failed last time"

    def to_json(self) -> dict:
        data = {k: v for k, v in self.__dict__.items() if k != "ops"}
        if self.ops:
            data["ops"] = [_op_to_json(op) for op in self.ops]
        return data

    def describe(self) -> str:
        return self._describe() + (f" ({self.note})" if self.note else "")

    def _describe(self) -> str:
        if self.kind == "plan":
            n = len(self.ops)
            return f"{self.title or 'Operation'}: {n:,} step{'s' if n != 1 else ''}"
        n = len(self.sources)
        items = f"{n} item{'s' if n != 1 else ''}"
        if self.kind == "delete":
            return f"Delete {items}" + ("" if self.to_trash else " permanently")
        return f"{'Move' if self.kind == 'move' else 'Copy'} {items} to {self.dest}"


_OP_DEFAULTS = {f.name: f.default for f in fields(Op) if f.name != "kind"}


def _op_to_json(op: Op) -> dict:
    data = {"kind": op.kind.value}
    for name, default in _OP_DEFAULTS.items():
        if name not in _SETTLED and getattr(op, name) != default:
            data[name] = getattr(op, name)
    return data


def _op_from_json(data) -> Optional[Op]:
    try:
        kwargs = {k: type(_OP_DEFAULTS[k])(v) for k, v in data.items() if k in _OP_DEFAULTS and k not in _SETTLED}
        return Op(Kind(data["kind"]), **kwargs)
    except (KeyError, TypeError, ValueError):
        return None


def _entry_from(data) -> Optional[Entry]:
    if not isinstance(data, dict) or data.get("kind") not in KINDS:
        return None
    sources = [str(s) for s in data.get("sources", []) if s] if isinstance(data.get("sources"), list) else []
    ops: list = []
    if data["kind"] == "plan":
        raw = data.get("ops") if isinstance(data.get("ops"), list) else []
        ops = [op for op in (_op_from_json(d) for d in raw if isinstance(d, dict)) if op is not None]
        if not ops:
            return None
    elif not sources:
        return None
    return Entry(data["kind"], sources, str(data.get("dest", "")), bool(data.get("to_trash", True)), str(data.get("title", "")),
                 float(data.get("started", 0) or 0), str(data.get("id") or uuid.uuid4().hex), ops, str(data.get("note", "")))


def plan_entry(plan: Plan) -> Optional[Entry]:
    """The entry that keeps a settled plan, or None when it is not worth keeping (only renames and new folders) or too big."""
    if not plan.ops or len(plan.ops) > MAX_PLAN_OPS or not any(op.kind in PLAN_KINDS for op in plan.ops):
        return None
    return Entry("plan", [], title=plan.title, ops=list(plan.ops))


def remaining_plan(entry: Entry, fs: FileSystem) -> Plan:
    """The steps of a plan entry that are still to do. A step whose source is gone was done (or the item went away); a copy whose
    destination is already the same file (same size, same time to the second) was made before the program stopped, unless it is a
    leftover the stopped run was still writing (``is_leftover``), which is copied again over it. Any other file in the way that is newer
    than the job, or that the job was not to replace, is a conflict for the owner. Nothing else is dropped: a folder step merges, and
    a move across drives still needs its originals taken away (``_already_made``)."""
    kept = []
    for op in entry.ops:
        if op.kind is Kind.MKDIR:
            kept.append(op)
            continue
        try:
            src = stat_or_none(fs, op.src) if op.src else None
            if src is None:
                continue
            dst = stat_or_none(fs, op.dst) if op.kind in (Kind.COPY, Kind.MOVE) and not op.is_dir else None
        except OSError:
            kept.append(op)                      # cannot tell (a server that does not answer): leave the step in
            continue
        if dst is None:
            kept.append(op)
        elif not dst.is_dir and is_leftover(fs, op.src, src.size, op.dst, dst.size, dst.mtime, entry.started):
            kept.append(replace(op, overwrite=True))     # what the stopped run was still writing: copied again over it
        elif not dst.is_dir and dst.size == src.size and abs(dst.mtime - op.src_mtime) <= SAME_TIME:
            kept += _already_made(op)
        elif op.overwrite and not dst.is_dir and dst.mtime < entry.started - SAME_TIME:
            kept.append(op)                              # the older file it was to replace
        else:
            kept.append(replace(op, overwrite=False, conflict="a folder is in the way" if dst.is_dir else "already exists",
                                dst_is_dir=dst.is_dir, dst_mtime=dst.mtime, dst_size=dst.size))
    return Plan(entry.title or "Continue", tuple(kept))


def _already_made(op: Op) -> list:
    """What is left of a step whose copy is there: nothing of a copy; of a move, taking the original away once the copy is proved whole."""
    moving = op.kind is Kind.MOVE or op.group
    return [replace(op, made=True, overwrite=False, conflict="", dst_mtime=0.0, dst_size=0)] if moving else []


def read_list(path: str) -> list:
    """The list in a JSON file; none when there is no file yet. Raises ``OSError`` or ``ValueError`` when there is one that cannot be read:
    writing a list made without it would lose what is in it."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return []
    return data if isinstance(data, list) else []


class Journal:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.RLock()
        self._pool: Optional[ThreadPoolExecutor] = None
        self._gone: set = set()                   # ids taken off, so a slow background write cannot bring one back

    def load(self) -> list:
        """Every entry; a missing, empty or damaged file is an empty list (never an error)."""
        try:
            return self._entries()
        except OSError:
            return []

    def _entries(self) -> list:
        """As ``load``, but a file that is there and cannot be opened is an ``OSError``: it must not be written over."""
        try:
            items = read_list(self.path)
        except ValueError:
            items = []
        return [e for e in (_entry_from(d) for d in items) if e is not None][:MAX_ENTRIES]

    def _save(self, entries: list) -> None:
        try:
            if not entries:
                if os.path.exists(self.path):
                    os.remove(self.path)
                return
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            part = self.path + ".part"
            with open(part, "w", encoding="utf-8") as f:
                json.dump([e.to_json() for e in entries], f, ensure_ascii=False, separators=(",", ":"))
            os.replace(part, self.path)
        except OSError:
            pass                                 # a list that cannot be written must never stop a copy

    def add(self, entry: Entry) -> None:
        with self._lock:
            self._gone.discard(entry.id)
            try:
                entries = [e for e in self._entries() if e.id != entry.id]
            except OSError:
                return                               # as in _save: a list that cannot be kept must never stop a copy
            entries.append(entry)
            self._save(entries[-MAX_ENTRIES:])

    def add_later(self, entry: Entry) -> None:
        """``add`` on a thread, for a plan with many steps (the window's thread does not wait for the disk). The writes go one after the
        other in the order they were asked for, and an entry that is taken off before its write happens is not written."""
        def write() -> None:
            with self._lock:
                if entry.id not in self._gone:
                    self.add(entry)
        with self._lock:
            self._gone.discard(entry.id)
            if self._pool is None:
                self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="dossier-journal")
        self._pool.submit(write)

    def flush(self) -> None:
        """Wait until the writes asked for so far are on disk."""
        if self._pool is not None:
            self._pool.submit(lambda: None).result()

    def remove(self, entry_id: str) -> None:
        with self._lock:
            self._gone.add(entry_id)
            entries = self.load()
            kept = [e for e in entries if e.id != entry_id]
            if len(kept) != len(entries):
                self._save(kept)

    def clear(self) -> None:
        with self._lock:
            self._gone.update(e.id for e in self.load())
            self._save([])


def is_leftover(fs: FileSystem, src: str, src_size: int, dst: str, dst_size: int, dst_mtime: float, started: float) -> bool:
    """A file the interrupted run was still writing when it stopped. A small file is copied straight to its name by the system, which
    reserves the full size at once, so a cut-off copy has the right size; but it has the time it was made, after the job started,
    where a finished copy carries the source's time. A copy someone has worked in since looks the same from outside, so both are read:
    a leftover is its source as far as it was written, and zeros after that."""
    if not (started > 0 and dst_size == src_size and dst_mtime >= started - SAME_TIME):
        return False
    cut = False
    try:
        with fs.open_read(src) as a, fs.open_read(dst) as b:
            while True:
                x, y = read_exact(a, 1 << 20), read_exact(b, 1 << 20)
                if not y:
                    return True
                if not cut and x != y:
                    at = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), len(x))
                    cut, y = True, y[at:]
                if cut and y.strip(bytes(1)):
                    return False
    except OSError:
        return False


def settle_leftovers(plan: Plan, fs: FileSystem, started: float) -> Plan:
    """Settle the clashes that are only what the interrupted run (begun at ``started``) left behind: a leftover it was still writing is
    copied again without a question, and only then a file with the source's size and time is the copy already made (``_already_made``).
    Every other clash stays for the owner."""
    choices: dict = {}
    ops = list(plan.ops)
    for row in conflict_rows(plan, fs):
        op = ops[row.index]
        if row.can_overwrite and is_leftover(fs, op.src, op.size, op.dst, op.dst_size, op.dst_mtime, started):
            choices[row.index] = Resolution.OVERWRITE
        elif row.can_overwrite and looks_identical(op):
            made = _already_made(op)
            if made:
                ops[row.index] = made[0]
            else:
                choices[row.index] = Resolution.SKIP
    if ops != list(plan.ops):
        plan = replace(plan, ops=tuple(ops))
    return plan.resolve_each(choices, fs) if choices else plan
