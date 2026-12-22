"""Rescue copy: copy a file from a failing disk past its unreadable areas, in the manner of ddrescue (Qt-free).

Decided by the owner on 2 Dec 2026 (Ianitor decisions 350A, 351A, 352B). A normal copy loses the whole file when one sector of it
cannot be read; a rescue copy keeps everything that can be read:

* The file is read in blocks of 1 MiB. A block that fails with a bad-media error (``is_bad_media``) is read again in pieces of
  64 KiB, and a piece that fails in pieces of 4 KiB. A 4 KiB piece that still fails is written as zeros and its offset is kept.
* The first pass gets the easy data first: after a 64 KiB piece in which nothing could be read, the rest of that 1 MiB block is not
  tried now (a bad area is not hammered) but left for the second pass.
* After the file, one second pass goes over every hole once more, 4 KiB at a time; what it reads takes the place of the zeros.
* Two time limits, so a dying disk is not worked to death on one file: one bad area (``area_seconds``) and the whole file's bad areas
  (``file_seconds``). Only time spent on failing reads counts; healthy blocks are always read. When the file's limit is spent, a
  failing block becomes a hole at once and the second pass is left out.
* The file keeps its own name (351A); the holes are in the ``RescueReport`` the job's report shows ("copied with damage").

The source is read with the system's cache bypassed where that is practical, so a read that is tried again really goes to the disk:
on Windows the file is opened with ``FILE_FLAG_NO_BUFFERING`` and read at 4 KiB-aligned offsets into a page-aligned buffer
(``_WinReader``; it falls back to a cached handle when the system refuses the flag); elsewhere it is read with ``pread`` and the
cached pages of a failing area are dropped (``posix_fadvise``) before it is tried again. One read the system itself retries cannot be
interrupted: Windows may spend tens of seconds on one bad sector before it answers, and the limits are checked between reads.
"""
from __future__ import annotations

import errno
import os
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from .platform import IS_WINDOWS, longpath
from .progress import CancelToken, ProgressFn, check
from .sizefmt import human_size

BLOCK = 1 << 20                     # the first pass reads this much at a time
PIECE = 64 << 10                    # a failed block is read again in pieces of this size,
SMALL = 4 << 10                     # and a failed piece in pieces of this size; also the alignment of every read
AREA_SECONDS = 30.0                 # the most time spent on one bad area before the copy moves on
FILE_SECONDS = 300.0                # the most time spent on the bad areas of one file

# Windows: ERROR_CRC (data error, cyclic redundancy check), ERROR_SECTOR_NOT_FOUND, ERROR_READ_FAULT, ERROR_IO_DEVICE
BAD_MEDIA_WINERRORS = (23, 27, 30, 1117)
BAD_MEDIA_ERRNOS = (errno.EIO,)


class BadMedia(OSError):
    """A read failed because the disk could not read that place (a bad sector), not because of the file or the program."""


def is_bad_media(error: BaseException) -> bool:
    """Whether a failed read is the disk's own fault: an unreadable sector. Such an error is what turns a copy into a rescue copy."""
    if isinstance(error, BadMedia):
        return True
    if not isinstance(error, OSError):
        return False
    winerror = getattr(error, "winerror", None)
    if winerror is not None:
        return winerror in BAD_MEDIA_WINERRORS
    return error.errno in BAD_MEDIA_ERRNOS


def explain_read_error(error: OSError, path: Optional[str], offset: int) -> OSError:
    """Python's own read on Windows turns a bad sector into a plain "invalid argument" (the C library knows no better name for
    ERROR_CRC). When ``path`` is a plain local file and the error is that vague one, the place is read once more through the system's
    own call to learn the real cause: a ``BadMedia`` error when it was the disk, ``error`` unchanged otherwise."""
    if path is None or is_bad_media(error) or not IS_WINDOWS or getattr(error, "winerror", None) is not None \
            or error.errno not in (errno.EINVAL, errno.EIO):
        return error
    try:
        reader = open_raw(path)
    except OSError:
        return error
    try:
        reader.read_at(offset - offset % SMALL, BLOCK)
    except OSError as e:
        if is_bad_media(e):
            return BadMedia(e.errno or errno.EIO, f"the disk could not read this file at byte {offset:,} ({e.strerror or e})",
                            path)
    finally:
        reader.close()
    return error


# readers --------------------------------------------------------------------------------------------------------------------
class _PosixReader:
    def __init__(self, path: str) -> None:
        self.fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))

    def read_at(self, offset: int, n: int) -> bytes:
        return os.pread(self.fd, n, offset)

    def forget(self, offset: int, n: int) -> None:
        """Drop the cached pages of a place about to be tried again, so the disk is asked and not the cache."""
        advise = getattr(os, "posix_fadvise", None)
        if advise is not None:
            try:
                advise(self.fd, offset, n, os.POSIX_FADV_DONTNEED)
            except OSError:
                pass

    def close(self) -> None:
        os.close(self.fd)


class _WinReader:
    """A Windows file handle read at given offsets with ``ReadFile``. Unbuffered by default: every read goes to the disk, which needs
    sector-aligned offsets and sizes and an aligned buffer (``VirtualAlloc`` gives a page-aligned one; 4 KiB covers 512-byte and
    4K-sector disks). The errors keep their Windows code (``winerror``), which is how a bad sector is told from anything else."""

    def __init__(self, path: str, unbuffered: bool = True) -> None:
        import ctypes
        from ctypes import wintypes
        self._ctypes = ctypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                                  wintypes.HANDLE]
        k.CreateFileW.restype = wintypes.HANDLE
        k.ReadFile.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
        k.ReadFile.restype = wintypes.BOOL
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.VirtualAlloc.argtypes = [wintypes.LPVOID, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        k.VirtualAlloc.restype = wintypes.LPVOID
        k.VirtualFree.argtypes = [wintypes.LPVOID, ctypes.c_size_t, wintypes.DWORD]
        self._k = k
        GENERIC_READ, SHARE_ALL, OPEN_EXISTING, NO_BUFFERING = 0x80000000, 0x7, 3, 0x20000000
        invalid = wintypes.HANDLE(-1).value
        self.handle = k.CreateFileW(longpath(path), GENERIC_READ, SHARE_ALL, None, OPEN_EXISTING,
                                    NO_BUFFERING if unbuffered else 0, None)
        if self.handle in (None, invalid):
            raise ctypes.WinError(ctypes.get_last_error())
        self.unbuffered = unbuffered
        self.buffer = k.VirtualAlloc(None, BLOCK, 0x3000, 0x04)          # MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE
        if not self.buffer:
            k.CloseHandle(self.handle)
            raise ctypes.WinError(ctypes.get_last_error())

        class _Overlapped(ctypes.Structure):
            _fields_ = [("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t), ("Offset", wintypes.DWORD),
                        ("OffsetHigh", wintypes.DWORD), ("hEvent", wintypes.HANDLE)]
        self._overlapped = _Overlapped

    def read_at(self, offset: int, n: int) -> bytes:
        ctypes = self._ctypes
        from ctypes import wintypes
        n = min(n, BLOCK)
        want = -(-n // SMALL) * SMALL                    # whole sectors: the end of the file is read past, the extra is not kept
        place = self._overlapped(0, 0, offset & 0xFFFFFFFF, offset >> 32, None)
        got = wintypes.DWORD(0)
        if not self._k.ReadFile(self.handle, self.buffer, want, ctypes.byref(got), ctypes.byref(place)):
            code = ctypes.get_last_error()
            if code == 38:                               # ERROR_HANDLE_EOF: at or past the end
                return b""
            raise ctypes.WinError(code)
        return ctypes.string_at(self.buffer, min(got.value, n))

    def forget(self, offset: int, n: int) -> None:
        pass                                             # nothing is cached for an unbuffered handle

    def close(self) -> None:
        self._k.VirtualFree(self.buffer, 0, 0x8000)      # MEM_RELEASE
        self._k.CloseHandle(self.handle)


def open_raw(path: str):
    """A reader of ``path`` for the rescue copy: ``read_at(offset, n)``, ``forget(offset, n)`` and ``close()``."""
    if not IS_WINDOWS:
        return _PosixReader(path)
    reader = _WinReader(path)
    try:
        reader.read_at(0, SMALL)                         # the flag needs a disk that takes 4 KiB-aligned reads; nearly all do
    except OSError as e:
        if getattr(e, "winerror", None) == 87:           # ERROR_INVALID_PARAMETER: it does not; use the cached handle
            reader.close()
            return _WinReader(path, unbuffered=False)
    return reader


# the rescue copy ----------------------------------------------------------------------------------------------------------------
@dataclass
class RescueOptions:
    """How hard a rescue copy tries. ``opener`` and ``clock`` are for the tests (a fake disk, a fake clock)."""
    area_seconds: float = AREA_SECONDS
    file_seconds: float = FILE_SECONDS
    opener: Callable = open_raw
    clock: Callable[[], float] = time.monotonic


@dataclass
class RescueReport:
    """What a rescue copy could not read: ``holes`` are (offset, length) in file order, written as zeros in the copy."""
    path: str
    size: int
    holes: list = field(default_factory=list)
    out_of_time: bool = False          # a time limit was reached: some of the holes were not tried again
    seconds_on_bad_areas: float = 0.0
    saved_as: str = ""                 # where the damaged copy went when an older file has its name (that one was left as it is)

    @property
    def lost(self) -> int:
        return sum(n for _o, n in self.holes)

    @property
    def damaged(self) -> bool:
        return bool(self.holes)

    def describe(self, most: int = 5) -> str:
        """``12.0 KB of 4.1 GB could not be read, at offsets 1,048,576 (4.0 KB), ...`` (empty when nothing was lost)."""
        if not self.holes:
            return ""
        places = ", ".join(f"{o:,} ({human_size(n, long=True)})" for o, n in self.holes[:most])
        more = len(self.holes) - most
        text = (f"{human_size(self.lost, long=True)} of {human_size(self.size, long=True)} could not be read and "
                f"{'were' if self.lost != 1 else 'was'} written as zeros, at offset{'s' if len(self.holes) != 1 else ''} {places}"
                + (f" and {more} more place{'s' if more != 1 else ''}" if more > 0 else ""))
        if self.out_of_time:
            text += "; the time limit for a failing disk was reached, so not every place was tried twice"
        if self.saved_as:
            text += f"; the older file there was kept, and the damaged copy is beside it as {os.path.basename(self.saved_as)}"
        return text


def _merge(holes: list) -> list:
    out: list = []
    for o, n in sorted(holes):
        if out and out[-1][0] + out[-1][1] >= o:
            last_o, last_n = out[-1]
            out[-1] = (last_o, max(last_o + last_n, o + n) - last_o)
        else:
            out.append((o, n))
    return out


def rescue_copy(src: str, size: int, writer, *, options: Optional[RescueOptions] = None, progress: Optional[ProgressFn] = None,
                cancel: Optional[CancelToken] = None, throttle=None) -> RescueReport:
    """Copy the first ``size`` bytes of the local file ``src`` into ``writer`` (an open binary file at position 0), going past what
    cannot be read (see the module text). ``writer`` must be able to seek for the second pass to put back what it recovers; one
    that cannot gets no second pass. A source shorter than ``size`` ends the copy early (the caller sees the short copy). Errors
    other than bad media (the file went away, the target is full) are raised as in any copy."""
    opts = options or RescueOptions()
    clock = opts.clock
    report = RescueReport(src, size)
    holes: list = []                                     # (offset, length) of zeros written, in file order
    spent = [0.0]                                        # seconds on bad areas in this file
    reader = opts.opener(src)
    try:
        written = 0

        def put(data: bytes) -> None:
            nonlocal written
            writer.write(data)
            written += len(data)
            if throttle is not None:
                throttle.wait(len(data), cancel)
            if progress:
                progress(written, size)

        def hole(offset: int, n: int) -> None:
            holes.append((offset, n))
            put(bytes(n))

        def file_time_left() -> bool:
            return spent[0] < opts.file_seconds

        def read(offset: int, n: int) -> Optional[bytes]:
            """The bytes, or None for bad media; a short read in the middle of the file is padded (the file shrank: caller's check)."""
            try:
                return reader.read_at(offset, n)
            except OSError as e:
                if not is_bad_media(e):
                    raise
                return None

        def rescue_block(start: int, n: int, area_began: float) -> None:
            def out_of_time() -> bool:
                now = clock() - area_began
                return spent[0] + now >= opts.file_seconds or now >= opts.area_seconds

            end = start + n
            pos = start
            while pos < end:
                check(cancel)
                p = min(PIECE, end - pos)
                if out_of_time():
                    report.out_of_time = True
                    hole(pos, end - pos)
                    return
                data = read(pos, p)
                if data is not None:
                    put(data + bytes(p - len(data)) if len(data) < p else data)
                    pos += p
                    continue
                any_read = False
                q_pos = pos
                while q_pos < pos + p:
                    check(cancel)
                    q = min(SMALL, pos + p - q_pos)
                    if out_of_time():
                        report.out_of_time = True
                        hole(q_pos, pos + p - q_pos)
                        q_pos = pos + p
                        break
                    data = read(q_pos, q)
                    if data is None:
                        hole(q_pos, q)
                    else:
                        put(data[:q] + bytes(q - len(data)) if len(data) < q else data)
                        any_read = True
                    q_pos += q
                pos += p
                if not any_read and pos < end:
                    hole(pos, end - pos)                 # a dead area: the rest of the block waits for the second pass
                    return

        pos = 0
        while pos < size:
            check(cancel)
            n = min(BLOCK, size - pos)
            began = clock()
            data = read(pos, n)
            if data is None:
                if file_time_left():
                    rescue_block(pos, n, began)
                else:
                    report.out_of_time = True
                    hole(pos, n)
                spent[0] += clock() - began
            else:
                if not data:
                    break                                # the file got shorter than it was listed
                put(data)
                if len(data) < n:
                    break
            pos += n

        holes = _merge(holes)
        if holes and file_time_left() and _can_seek(writer):
            holes = _second_pass(reader, writer, holes, opts, spent, report, cancel)
        report.holes = holes
        report.seconds_on_bad_areas = spent[0]
    finally:
        reader.close()
    return report


def _can_seek(writer) -> bool:
    try:
        return bool(writer.seekable())
    except (AttributeError, OSError):
        return False


def _second_pass(reader, writer, holes: list, opts: RescueOptions, spent: list, report: RescueReport, cancel) -> list:
    """Every hole once more, 4 KiB at a time; what is read now replaces its zeros. Returns the holes that are left."""
    clock = opts.clock
    left: list = []
    end_of_data = writer.tell()
    began = clock()
    try:
        for o, n in holes:
            pos = o
            while pos < o + n:
                check(cancel)
                q = min(SMALL, o + n - pos)
                if spent[0] + (clock() - began) >= opts.file_seconds:
                    report.out_of_time = True
                    left.append((pos, o + n - pos))
                    break
                reader.forget(pos, q)
                try:
                    data = reader.read_at(pos, q)
                except OSError as e:
                    if not is_bad_media(e):
                        raise
                    left.append((pos, q))
                else:
                    if len(data) < q:
                        data = data + bytes(q - len(data))
                    writer.seek(pos)
                    writer.write(data[:q])
                pos += q
    finally:
        spent[0] += clock() - began
        writer.seek(end_of_data)
    return _merge(left)
