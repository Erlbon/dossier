"""The Space map: what fills a folder or a drive, as blocks as big as what they hold (the owner, 2026-12-10, 110A-113C).

gdu (MIT, Go) reads the disk and writes its JSON (the ncdu export format, ``[1,2,{meta},[{root},...]]``) to a file; this
module reads that file into a lean tree and lays it out as a squarified treemap (Bruls, Huizing, van Wijk 2000). It is a
port of Ianitor's ``IanitorDiskSpace.ps1``, which does the same for Ianitor's Disk space map. No window code here.

112B: gdu only. Without gdu there is no map: Windows offers the pinned Erlbon/gdu build for download (its sha256 is checked),
elsewhere the user installs gdu with the package manager. Erlbon/gdu's ``--ianitor`` switch gives a lean export (the small
files of a folder lumped into one ``<small files>`` entry, the file types of the whole tree in the meta) and reads the NTFS
file table ($MFT) when it runs as administrator (113C), which is several times faster than walking the folders. Stock gdu's
full export is read too, more slowly.

The tree is lean as it is read: a file below the threshold, and a folder whose total is below it, is not kept as its own
node; its size goes into its folder's lump. The threshold is one part in 250,000 of the whole, at least ``MIN_KEEP``:
smaller than a pixel of the map on any screen. Nothing here changes the disk.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from .platform import IS_WINDOWS, find_program, no_window_flags

# The pinned engine (Erlbon/gdu, MIT): Windows amd64 only.
GDU_RELEASE = "ianitor-2026-12-09"
GDU_URL = "https://github.com/Erlbon/gdu/releases/download/ianitor-2026-12-09/gdu.exe"
GDU_SHA256 = "03117519c92258a1332eeae5d32b934293e4ce288626005760842aa5d5a46301"
GDU_SIZE = 20045312
GDU_PAGE = "https://github.com/Erlbon/gdu/releases/tag/ianitor-2026-12-09"
GDU_NAMES = ("gdu.exe", "gdu_windows_amd64.exe", "gdu", "gdu-go", "gdu_linux_amd64", "gdu_darwin_arm64")
INSTALL_HINT = ("Install gdu with your package manager, for example sudo apt install gdu (Debian, Ubuntu), sudo dnf install gdu "
                "(Fedora) or brew install gdu (a Mac), then open the Space map again.")

MIN_KEEP = 64 * 1024              # never keep a node smaller than this as its own block
SHARE = 250_000                   # nor one smaller than this part of the whole
FOLDER_MIN = "64K"                # what a lean scan of a folder (not a whole drive) keeps as its own entry
LUMP_NAME = "<small files>"


class Node:
    """A folder, a file, or a folder's small files lumped together (``is_lump``). ``size`` is the size on disk (gdu's
    dsize), ``asize`` the apparent size, ``count`` the files below a folder (1 for a file)."""

    __slots__ = ("name", "size", "asize", "count", "is_dir", "children", "lump", "lump_count", "types", "parent", "given",
                 "is_lump", "_kind", "__weakref__")

    def __init__(self, name: str, is_dir: bool, parent: Optional["Node"] = None) -> None:
        self.name = name
        self.size = 0.0
        self.asize = 0.0
        self.count = 0.0
        self.is_dir = is_dir
        self.children: list = []
        self.lump = 0.0                # the small files (and small folders) of this folder, summed
        self.lump_count = 0.0
        self.types: dict = {}          # extension -> size on disk of this folder's own files, the lumped ones too
        self.parent = parent
        self.given = False             # gdu gave this folder's totals
        self.is_lump = False
        self._kind: Optional[str] = None

    def __repr__(self) -> str:
        return f"Node({self.name!r}, {int(self.size)})"


@dataclass
class Scan:
    """One reading of a folder or a drive."""
    root: Node
    meta: dict = field(default_factory=dict)
    seconds: float = 0.0
    error: str = ""                    # a part of the file could not be read

    @property
    def source(self) -> str:
        """``mft`` (the NTFS file table), ``walk`` (the folders walked), or ``""`` (stock gdu: it walks)."""
        return str(self.meta.get("ianitor_source", "")) if isinstance(self.meta, dict) else ""


# ---- reading gdu's JSON -----------------------------------------------------------------------------------------------------

def _number(entry: dict, *keys) -> Optional[float]:
    for k in keys:
        v = entry.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v)
    return None


def extension(name: str) -> str:
    """A file's extension as the map counts it: lower case with its dot, at most 12 letters after the dot; ``""`` when none."""
    x = name.rfind(".")
    if x <= 0 or x >= len(name) - 1 or len(name) - x > 13:
        return ""
    return name[x:].lower()


class _Reader:
    def __init__(self, root_name: str, min_keep: float) -> None:
        self.stack: list = []
        self.root: Optional[Node] = None
        self.meta: dict = {}
        self.open_next = False
        self.root_name = root_name
        self.min_keep = float(min_keep)
        self.thr = max(float(min_keep), 1024.0 * 1024.0)   # until the root's total says otherwise

    def open_dir(self, entry: dict) -> None:
        top = self.stack[-1] if self.stack else None
        name = str(entry.get("name", ""))
        if top is None and self.root_name:
            name = self.root_name
        n = Node(name, True, top)
        d = _number(entry, "gdu_dsize")
        a = _number(entry, "gdu_asize")
        if d is not None or a is not None:
            n.given = True
            n.size = d if d is not None else (a or 0.0)
            n.asize = a if a is not None else n.size
            c = _number(entry, "count", "items")
            n.count = c or 0.0
        if top is None:
            self.root = n
            if n.given:
                self.thr = max(self.min_keep, n.size / SHARE)
        self.stack.append(n)

    def close_dir(self) -> None:
        if not self.stack:
            return
        n = self.stack.pop()
        if n.given:
            # gdu gave the folder's totals: its lump is what is not kept
            n.lump = max(0.0, n.size - sum(k.size for k in n.children))
            n.lump_count = max(0.0, n.count - sum(k.count for k in n.children))
        p = n.parent
        if p is None or not self.stack:
            return
        if not p.given:
            p.size += n.size
            p.asize += n.asize
            p.count += n.count
        if n.size < self.thr:
            p.lump += n.size
            p.lump_count += n.count
            for k, v in n.types.items():
                p.types[k] = p.types.get(k, 0.0) + v
        else:
            p.children.append(n)

    def file(self, entry: dict) -> None:
        if not self.stack:
            return
        top = self.stack[-1]
        d = _number(entry, "dsize", "asize") or 0.0
        a = _number(entry, "asize")
        a = d if a is None else a
        if entry.get("ianitor_lump") is True:
            c = _number(entry, "count")
            c = 1.0 if c is None else c
            top.lump += d
            top.lump_count += c
            if not top.given:
                top.size += d
                top.asize += a
                top.count += c
            return
        name = str(entry.get("name", ""))
        e = extension(name)
        top.types[e] = top.types.get(e, 0.0) + d
        if d >= self.thr:
            f = Node(name, False, top)
            f.size, f.asize, f.count = d, a, 1.0
            top.children.append(f)
        else:
            top.lump += d
            top.lump_count += 1
        if not top.given:
            top.size += d
            top.asize += a
            top.count += 1

    def value(self, v) -> None:
        if isinstance(v, dict):
            if self.open_next:
                self.open_next = False
                self.open_dir(v)
            elif not self.stack and self.root is None and not self.meta:
                self.meta = v
            else:
                self.file(v)
        else:
            self.open_next = False                       # the 1 and 2 at the head of the outer array

    def close_array(self) -> None:
        self.open_next = False
        if self.stack:
            self.close_dir()


_WHITE = " \t\r\n,:"


def read_gdu_json(path: str, root_name: str = "", min_keep: float = MIN_KEEP, cancel=None,
                  progress: Optional[Callable[[int, int], None]] = None, chunk: int = 1 << 22) -> Scan:
    """Read gdu's (or ncdu's) JSON export at ``path`` into a lean tree. ``root_name``: the name the root gets (the path that
    was read; default: gdu's own). A file cut off part way (gdu stopped) keeps what was read. ``cancel`` is polled; a
    cancelled read raises ``InterruptedError``."""
    total = max(1, os.path.getsize(path))
    r = _Reader(root_name, min_keep)
    decoder = json.JSONDecoder()
    error = ""
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        buf = ""
        pos = 0
        eof = False
        done_bytes = 0
        steps = 0

        def more() -> bool:
            nonlocal buf, pos, eof, done_bytes
            data = f.read(chunk)
            if not data:
                eof = True
                return False
            done_bytes += len(data)
            buf = buf[pos:] + data
            pos = 0
            return True

        more()
        while True:
            n = len(buf)
            while pos < n and buf[pos] in _WHITE:
                pos += 1
            if pos >= n:
                if eof or not more():
                    break
                continue
            ch = buf[pos]
            if ch == "[":
                r.open_next = True
                pos += 1
                continue
            if ch == "]":
                r.close_array()
                pos += 1
                continue
            try:
                v, end = decoder.raw_decode(buf, pos)
            except json.JSONDecodeError:
                if not eof and more():
                    continue
                error = "the end of the file is not a gdu entry"
                break
            if end >= n and not eof and ch not in "{\"":
                if more():                                  # a number at the end of the buffer may go on
                    continue
            pos = end
            r.value(v)
            steps += 1
            if steps % 20000 == 0:
                if cancel is not None and getattr(cancel, "cancelled", False):
                    raise InterruptedError("cancelled")
                if progress is not None:
                    progress(min(done_bytes, total), total)
    while r.stack:                                          # a cut-off file: close what is still open
        r.close_dir()
    if r.root is None:
        raise ValueError("This is not a list gdu wrote: no folder in it.")
    sort_tree(r.root)
    return Scan(r.root, r.meta if isinstance(r.meta, dict) else {}, 0.0, error)


def sort_tree(node: Node) -> None:
    """Biggest first, all the way down (the map and the lists both want that order)."""
    todo = [node]
    while todo:
        n = todo.pop()
        if len(n.children) > 1:
            n.children.sort(key=lambda k: -k.size)
        todo.extend(k for k in n.children if k.is_dir)


# ---- what the map shows -----------------------------------------------------------------------------------------------------

def node_path(node: Node) -> str:
    """The full path of a node (a lump: its folder's)."""
    if node.is_lump:
        node = node.parent
    parts = []
    n = node
    while n is not None:
        parts.append(n.name)
        n = n.parent
    parts.reverse()
    return os.path.join(*parts) if parts else ""


def show_name(node: Node) -> str:
    """The name on a block and in the lists: a drive as ``C:``, a folder that was read whole by its full path."""
    if node.is_lump:
        return lump_name(node.parent)
    n = node.name
    if len(n) in (2, 3) and n[1] == ":" and n[0].isalpha() and n[2:] in ("", "\\", "/"):
        return n[:2].upper()
    if node.parent is None:                                  # the folder that was read, named by its full path
        return os.path.basename(n.rstrip("\\/")) or n
    return n


def lump_name(folder: Node) -> str:
    c = int(folder.lump_count)
    return f"Small files ({c:,})" if c > 0 else "Small files"


def items(node: Node) -> list:
    """What the map draws for a folder: its kept children, and one block for its small files when there are any, biggest
    first."""
    if node is None or not node.is_dir:
        return []
    out = [k for k in node.children if k.size > 0]
    if node.lump > 0:
        lump = Node(LUMP_NAME, False, node)
        lump.is_lump = True
        lump.size = lump.asize = node.lump
        lump.count = node.lump_count
        i = 0
        while i < len(out) and out[i].size >= lump.size:
            i += 1
        out.insert(i, lump)
    return out


def chain_end(node: Node) -> Node:
    """The last folder of a chain of folders that each hold only one folder (ModelMgr > Plugins > Image: Image): such a chain
    is one block, and a click goes to its end."""
    n = node
    while n.is_dir and len(n.children) == 1 and n.children[0].is_dir and n.lump <= 0:
        n = n.children[0]
    return n


def chain_name(node: Node) -> str:
    """``ModelMgr \\ Plugins \\ Image`` for a chain, else the node's own name."""
    parts = [show_name(node)]
    n = node
    while n.is_dir and len(n.children) == 1 and n.children[0].is_dir and n.lump <= 0:
        n = n.children[0]
        parts.append(show_name(n))
    return " \\ ".join(parts)


def up_target(node: Node, home: Node) -> Optional[Node]:
    """The folder above ``node``, past the folders of a chain (they would only lead back here); None at ``home``."""
    if node is home or node.parent is None:
        return None
    p = node.parent
    while p is not None and p is not home and chain_end(p) is node:
        p = p.parent
    if p is None or chain_end(p) is node:
        return None
    return p


def contains(root: str, path: str) -> bool:
    """``path`` is ``root`` or below it (names compared as the system does)."""
    r = os.path.normcase(os.path.normpath(root))
    p = os.path.normcase(os.path.normpath(path))
    return p == r or p.startswith(r.rstrip(os.sep) + os.sep)


def find_node(root: Node, path: str) -> Node:
    """The deepest kept folder on the way to ``path`` (the root when ``path`` is not below it)."""
    base = os.path.normcase(os.path.normpath(root.name))
    want = os.path.normcase(os.path.normpath(path))
    if want == base:
        return root
    rest = os.path.relpath(want, base) if want.startswith(base) else ""
    if not rest or rest.startswith(".."):
        return root
    n = root
    for part in rest.split(os.sep):
        nxt = next((k for k in n.children if k.is_dir and os.path.normcase(k.name) == part), None)
        if nxt is None:
            break
        n = nxt
    return n


def biggest(node: Node, top: int = 12) -> list:
    """"Biggest in Users": the folder's blocks, a child folder that holds blocks of its own shown by them instead
    (``Ola \\ Videos``), biggest first. Rows: (text, node)."""
    rows = []
    for k in items(node):
        inner = items(k) if k.is_dir else []
        if k.is_dir and k.children and inner:
            rows += [(show_name(k) + " \\ " + show_name(g), g) for g in inner]
        else:
            rows.append((show_name(k), k))
    rows.sort(key=lambda r: -r[1].size)
    return rows[:top]


KINDS = {
    "Videos": (".mp4", ".mkv", ".avi", ".mov", ".wmv", ".m4v", ".mpg", ".mpeg", ".ts", ".webm", ".flv", ".3gp", ".vob", ".m2ts"),
    "Pictures": (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".heic", ".tif", ".tiff", ".raw", ".cr2", ".nef", ".arw", ".dng", ".webp",
                 ".psd"),
    "Music": (".mp3", ".flac", ".wav", ".m4a", ".aac", ".ogg", ".wma", ".opus", ".aiff"),
    "Documents": (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".odt", ".rtf", ".epub", ".pst", ".ost", ".msg",
                  ".eml", ".csv", ".cbz", ".cbr", ".mobi", ".azw3"),
    "Disk images": (".iso", ".vhd", ".vhdx", ".vmdk", ".vdi", ".img", ".wim", ".esd", ".qcow2", ".dmg"),
    "Archives": (".zip", ".7z", ".rar", ".cab", ".gz", ".tar", ".xz", ".bz2", ".zst", ".msi", ".msu", ".appx", ".msix", ".deb", ".rpm"),
    "Programs": (".exe", ".dll", ".mui", ".ocx", ".drv", ".so", ".pak", ".bin", ".node", ".jar", ".pyd", ".dylib", ".asar", ".rll",
                 ".pri", ".msp"),
    "System": (".sys", ".dat", ".log", ".etl", ".evtx", ".db", ".edb", ".mdb", ".sdf", ".tmp", ".cache", ".pf", ".blf", ".regtrans-ms",
               ".sqlite"),
    "AI models": (".safetensors", ".gguf", ".onnx", ".pt", ".pth", ".ckpt", ".h5", ".tflite", ".npz", ".npy"),
    "Code": (".lib", ".a", ".pdb", ".obj", ".o", ".h", ".hpp", ".c", ".cpp", ".cs", ".py", ".pyc", ".js", ".mjs", ".go", ".java",
             ".class", ".rs", ".rb", ".php", ".lua", ".ipynb", ".map", ".ps1", ".psm1"),
    "Web": (".html", ".htm", ".css", ".json", ".xml", ".yaml", ".yml", ".svg", ".woff", ".woff2"),
    "Fonts": (".ttf", ".otf", ".ttc", ".fon"),
}
_KIND_OF = {e: k for k, exts in KINDS.items() for e in exts}
SMALL = "Small files"
NO_EXTENSION = "No extension"
OTHER = "Other"


def kind_of(ext: str) -> str:
    """``.mp4`` -> ``Videos``; ``""`` -> ``No extension``; one not in the table -> ``Other``."""
    if ext == "":
        return NO_EXTENSION
    return _KIND_OF.get(ext, OTHER)


def type_totals(node: Node) -> dict:
    """Extension -> size over the folder and everything below it that was read (a lumped folder's types went to its folder)."""
    t: dict = {}
    todo = [node]
    while todo:
        n = todo.pop()
        if not n.is_dir:
            continue
        for e, v in n.types.items():
            t[e] = t.get(e, 0.0) + v
        todo.extend(k for k in n.children if k.is_dir)
    return t


def main_kind(node: Node) -> str:
    """The kind of file that fills most of a block: ``Videos``, ``Programs``...; ``Small files`` for a lump."""
    if node.is_lump:
        return SMALL
    if not node.is_dir:
        return kind_of(extension(node.name))
    if node._kind is None:
        kinds: dict = {}
        for e, v in type_totals(node).items():
            if e == "*":
                continue
            k = kind_of(e)
            kinds[k] = kinds.get(k, 0.0) + v
        node._kind = max(kinds, key=kinds.get) if kinds and max(kinds.values()) > 0 else SMALL
    return node._kind


@dataclass
class TypeRow:
    kind: str
    size: float
    text: str


def file_types(node: Node, meta: Optional[dict] = None, top: int = 8) -> list:
    """"File types": kinds of file, biggest first, each with its two biggest extensions (``Videos (.mp4 .mkv)``). For the
    root of an Erlbon/gdu export the totals come from its meta (counted over every file, the lumped ones too)."""
    t = type_totals(node)
    types = (meta or {}).get("ianitor_types") if node.parent is None else None
    if isinstance(types, dict) and types:
        t = {}
        for e, v in types.items():
            size = v[0] if isinstance(v, list) and v else v
            if isinstance(size, (int, float)):
                t[str(e).lower()] = float(size)
    kinds: dict = {}
    exts: dict = {}
    known = 0.0
    for e, v in t.items():
        k = kind_of(e) if e != "*" else OTHER
        known += v
        kinds[k] = kinds.get(k, 0.0) + v
        exts.setdefault(k, {})[e] = v
    rows = []
    for k, size in kinds.items():
        top2 = [e for e, _v in sorted(exts[k].items(), key=lambda kv: -kv[1]) if e and e != "*"][:2]
        rows.append(TypeRow(k, size, k + (f" ({' '.join(top2)})" if top2 else "")))
    rest = node.size - known
    if rest > max(1024.0 * 1024.0, node.size * 0.01):
        rows.append(TypeRow(SMALL, rest, SMALL))
    rows.sort(key=lambda r: -r.size)
    return [r for r in rows if r.size > 0][:top]


def kind_files(node: Node, kind: Optional[str], top: int = 200) -> list:
    """The named files of one kind (None: of every kind) under ``node``, biggest first (small files were only counted, never
    named)."""
    out = []
    todo = [node]
    while todo:
        n = todo.pop()
        for k in n.children:
            if k.is_dir:
                todo.append(k)
            elif kind is None or kind_of(extension(k.name)) == kind:
                out.append(k)
    out.sort(key=lambda k: -k.size)
    return out[:top]


# ---- the treemap layout: squarified (Bruls, Huizing, van Wijk 2000) -------------------------------------------------------------

def _worst(total: float, biggest_: float, smallest: float, side: float) -> float:
    if total <= 0 or smallest <= 0:
        return float("inf")
    s2 = total * total
    w2 = side * side
    return max((w2 * biggest_) / s2, s2 / (w2 * smallest))


def squarify(sizes: list, x: float, y: float, w: float, h: float) -> list:
    """Rectangles ``(x, y, w, h)`` for ``sizes`` (biggest first) filling the box, in the same order, each as close to a square as
    the row it is in allows."""
    total = sum(max(0.0, float(s)) for s in sizes)
    if total <= 0 or w <= 0 or h <= 0:
        return [(x, y, 0.0, 0.0) for _ in sizes]
    scale = (w * h) / total
    areas = [max(0.0, float(s)) * scale for s in sizes]
    out: list = []
    i, n = 0, len(areas)
    while i < n:
        side = min(w, h)
        row_sum, row_max, row_min = areas[i], areas[i], areas[i]
        j = i + 1
        while j < n:
            a = areas[j]
            if a <= 0:
                break
            if _worst(row_sum + a, max(row_max, a), min(row_min, a), side) <= _worst(row_sum, row_max, row_min, side):
                row_sum += a
                row_max = max(row_max, a)
                row_min = min(row_min, a)
                j += 1
            else:
                break
        row = areas[i:j]
        if w >= h:
            cw = row_sum / h if h > 0 else 0.0
            cy = y
            for a in row:
                ch = a / cw if cw > 0 else 0.0
                out.append((x, cy, cw, ch))
                cy += ch
            x += cw
            w -= cw
        else:
            rh = row_sum / w if w > 0 else 0.0
            cx = x
            for a in row:
                cw2 = a / rh if rh > 0 else 0.0
                out.append((cx, y, cw2, rh))
                cx += cw2
            y += rh
            h -= rh
        i = j
        while i < n and areas[i] <= 0:                      # nothing to draw: an empty box where it would go
            out.append((x, y, 0.0, 0.0))
            i += 1
    return out


# ---- gdu ----------------------------------------------------------------------------------------------------------------------

def tools_dir(settings_dir: str) -> str:
    """Where a downloaded gdu goes: ``tools`` in Dossier's settings folder."""
    return os.path.join(settings_dir, "tools")


def find_gdu(configured: str = "", tools: str = "", which: Callable = find_program, environ=None) -> str:
    """gdu's program, ``""`` when there is none: the one chosen in the settings, the one downloaded into ``tools``, one on the
    PATH, then the Ianitor stick's (``X:\\Program Files\\gdu``) and Program Files'."""
    environ = os.environ if environ is None else environ
    if configured and os.path.isfile(configured):
        return configured
    if tools:
        for name in GDU_NAMES:
            p = os.path.join(tools, name)
            if os.path.isfile(p):
                return p
    for name in GDU_NAMES:
        found = which(name)
        if found:
            return found
    folders = []
    if environ.get("SystemDrive"):
        folders.append(os.path.join(environ["SystemDrive"] + os.sep, "Program Files", "gdu"))     # X:\Program Files\gdu in the PE
    if environ.get("ProgramFiles"):
        folders.append(os.path.join(environ["ProgramFiles"], "gdu"))
    for folder in folders:
        for name in ("gdu.exe", "gdu_windows_amd64.exe"):
            p = os.path.join(folder, name)
            if os.path.isfile(p):
                return p
    return ""


_LEAN_CACHE: dict = {}


def knows_lean(exe: str, run: Callable = subprocess.run) -> bool:
    """Does this gdu know ``--ianitor`` (Erlbon/gdu)? Read from its help text, with no window."""
    try:
        key = (exe, os.path.getmtime(exe))
    except OSError:
        key = (exe, 0)
    if key in _LEAN_CACHE:
        return _LEAN_CACHE[key]
    try:
        done = run([exe, "--help"], capture_output=True, timeout=10, creationflags=no_window_flags(), stdin=subprocess.DEVNULL)
        text = (done.stdout or b"") + (done.stderr or b"")
        lean = b"--ianitor" in text if isinstance(text, bytes) else "--ianitor" in text
    except (OSError, subprocess.SubprocessError, ValueError):
        lean = False
    _LEAN_CACHE[key] = lean
    return lean


def is_whole_drive(path: str) -> bool:
    """A drive or a mount point (``C:\\``, ``/``), where a lean scan keeps gdu's own 1 MB lower limits."""
    try:
        return os.path.ismount(path)
    except OSError:
        return False


def gdu_command(exe: str, root: str, out: str, lean: bool) -> list:
    """gdu's command line: no TUI (``-n``), no progress (``-p``), the JSON to ``out``. Erlbon/gdu's lean export when it has
    one; a folder (not a whole drive) keeps files and folders of 64 KB and more as their own entries."""
    if len(root) == 2 and root[1] == ":":
        root += "\\"
    argv = [exe, "-n", "-p"]
    if lean:
        argv.append("--ianitor")
        if not is_whole_drive(root):
            argv += ["--min-file-size", FOLDER_MIN, "--min-dir-size", FOLDER_MIN]
    return argv + ["-o", out, root]


class GduFailed(Exception):
    pass


class AdminRefused(Exception):
    """The administrator prompt was answered No."""


def run_gdu(argv: list, cancel=None, elevated: bool = False, start_elevated: Optional[Callable] = None,
            popen: Callable = subprocess.Popen) -> None:
    """Run gdu and wait for it, polling ``cancel`` (a cancelled run is ended and raises ``InterruptedError``). ``elevated``:
    through the administrator prompt (Windows), with no window; ``AdminRefused`` when it is answered No."""
    if elevated:
        from .platform import run_as_admin
        code = (start_elevated or run_as_admin)(argv, cancel)
        if code is None:
            raise AdminRefused("The administrator prompt was answered No.")
        if cancel is not None and getattr(cancel, "cancelled", False):
            raise InterruptedError("cancelled")
        if code != 0:
            raise GduFailed(f"gdu stopped with code {code}.")
        return
    proc = popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                 creationflags=no_window_flags(), cwd=os.path.dirname(argv[0]) or None)
    err = b""
    while True:
        try:
            _out, err = proc.communicate(timeout=0.25)
            break
        except subprocess.TimeoutExpired:
            if cancel is not None and getattr(cancel, "cancelled", False):
                proc.kill()
                proc.communicate()
                raise InterruptedError("cancelled")
    if proc.returncode != 0:
        text = (err or b"").decode("utf-8", "replace").strip().splitlines()
        raise GduFailed((text[-1] if text else f"gdu stopped with code {proc.returncode}.")[:400])


def scan(exe: str, root: str, work_dir: str, cancel=None, elevated: bool = False, lean: Optional[bool] = None,
         progress: Optional[Callable[[int, int], None]] = None, **run_kwargs) -> Scan:
    """Read ``root`` with gdu into a tree: gdu writes its JSON into ``work_dir`` (removed again), then it is read."""
    started = time.monotonic()
    lean = knows_lean(exe) if lean is None else lean
    os.makedirs(work_dir, exist_ok=True)
    out = os.path.join(work_dir, f"gdu-{os.getpid()}-{int(started * 1000)}.json")
    try:
        run_gdu(gdu_command(exe, root, out, lean), cancel, elevated, **run_kwargs)
        if not os.path.isfile(out):
            raise GduFailed("gdu wrote no list.")
        result = read_gdu_json(out, root_name=root, cancel=cancel, progress=progress)
    finally:
        try:
            os.remove(out)
        except OSError:
            pass
    result.seconds = time.monotonic() - started
    return result


# ---- the download (Windows: 112B) ---------------------------------------------------------------------------------------------

def can_download() -> bool:
    """The pinned gdu is a Windows program; elsewhere gdu comes from the package manager."""
    return IS_WINDOWS


def fetch_checked(url: str, dest: str, sha256: str, size: int, what: str, progress: Optional[Callable[[int, int], None]] = None,
                  cancel=None, urlopen=None) -> None:
    """Download ``url`` to ``dest`` and keep it only when its sha256 is ``sha256``. Nothing is left behind when the download fails,
    is cancelled (``InterruptedError``) or does not match (``ValueError``, naming ``what``)."""
    from urllib.request import Request, urlopen as _urlopen
    urlopen = urlopen or _urlopen
    request = Request(url, headers={"User-Agent": "Dossier"})             # rclone.org answers 403 to Python's own name
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    digest = hashlib.sha256()
    try:
        with urlopen(request, timeout=30) as response, open(part, "wb") as f:
            total = int(response.headers.get("Content-Length") or size)
            done = 0
            while True:
                if cancel is not None and getattr(cancel, "cancelled", False):
                    raise InterruptedError("cancelled")
                block = response.read(1 << 16)
                if not block:
                    break
                f.write(block)
                digest.update(block)
                done += len(block)
                if progress is not None:
                    progress(done, total)
        if digest.hexdigest().lower() != sha256.lower():
            raise ValueError(f"The downloaded {what} is not the expected file (its checksum differs). Nothing was kept.")
        os.replace(part, dest)
    finally:
        if os.path.exists(part):
            try:
                os.remove(part)
            except OSError:
                pass


def download_gdu(dest_dir: str, progress: Optional[Callable[[int, int], None]] = None, cancel=None, urlopen=None,
                 url: str = GDU_URL, sha256: str = GDU_SHA256) -> str:
    """Fetch the pinned gdu into ``dest_dir`` and check its sha256; the path of ``gdu.exe``."""
    final = os.path.join(dest_dir, "gdu.exe")
    fetch_checked(url, final, sha256, GDU_SIZE, "gdu", progress, cancel, urlopen)
    return final
