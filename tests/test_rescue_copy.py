"""The rescue copy (core/rescue.py, Ianitor decisions 350A, 351A, 352B of 2 Dec 2026): a copy from a failing disk reads past what cannot
be read, writes zeros there, keeps the file under its own name and says where; a normal copy that meets a bad sector asks once per job.
The disk is a fake one that fails at chosen offsets; a fake clock stands for the minutes a dying disk takes."""
import errno
import io
import os

import pytest

from dossier.core import joblog, ops, rescue, transfer
from dossier.core.ops import ExecOptions, execute, plan_copy
from dossier.core.rescue import BLOCK, PIECE, SMALL, RescueOptions, rescue_copy
from dossier.core.vfs import LocalFileSystem

T0 = 1_600_000_000
ALWAYS = 10 ** 9


def bad_sector() -> OSError:
    e = OSError(errno.EINVAL, "Data error (cyclic redundancy check)")
    e.winerror = 23
    return e


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class FakeDisk:
    """Reads ``data``; a read touching a bad 4 KiB piece fails while that piece still has failures left (``bad``: offset -> how many
    reads fail). Each failing read costs ``cost`` seconds on the clock, as a real disk's retries do."""

    def __init__(self, data: bytes, bad: dict, clock: Clock = None, cost: float = 0.0) -> None:
        self.data, self.bad, self.clock, self.cost = data, dict(bad), clock, cost
        self.reads: list = []
        self.closed = False

    def read_at(self, offset: int, n: int) -> bytes:
        self.reads.append((offset, n))
        hit = [p for p in self.bad if offset <= p < offset + n and self.bad[p] > 0]
        if hit:
            for p in hit:
                self.bad[p] -= 1
            if self.clock is not None:
                self.clock.now += self.cost
            raise bad_sector()
        return self.data[offset:offset + n]

    def forget(self, offset: int, n: int) -> None:
        pass

    def close(self) -> None:
        self.closed = True


def pattern(size: int) -> bytes:
    return bytes((i * 7 + i // 4096) % 251 for i in range(size))


def run(data: bytes, bad: dict, **opts):
    clock = opts.pop("clock", Clock())
    disk = FakeDisk(data, bad, clock, opts.pop("cost", 0.0))
    out = io.BytesIO()
    report = rescue_copy("disk", len(data), out, options=RescueOptions(opener=lambda _p: disk, clock=clock, **opts))
    return out.getvalue(), report, disk


def zeroed(data: bytes, holes) -> bytes:
    b = bytearray(data)
    for o, n in holes:
        b[o:o + n] = bytes(n)
    return bytes(b)


# the reader ------------------------------------------------------------------------------------------------------------------------
def test_a_healthy_file_is_copied_whole_in_blocks():
    data = pattern(3 * BLOCK + 1234)
    out, report, disk = run(data, {})
    assert out == data and not report.damaged and report.describe() == ""
    assert all(n == BLOCK or o == 3 * BLOCK for o, n in disk.reads) and disk.closed


def test_an_unreadable_piece_becomes_zeros_and_its_offset_is_kept():
    data = pattern(3 * BLOCK)
    where = BLOCK + 2 * PIECE + 3 * SMALL
    out, report, _disk = run(data, {where: ALWAYS})
    assert report.holes == [(where, SMALL)]
    assert out == zeroed(data, report.holes) and len(out) == len(data)
    assert report.lost == SMALL
    assert report.describe().startswith("4.0 KB of 3.0 MB could not be read") and f"{where:,}" in report.describe()


def test_the_failed_block_is_split_into_64k_then_4k_pieces():
    data = pattern(2 * BLOCK)
    where = PIECE + SMALL
    _out, _report, disk = run(data, {where: ALWAYS})
    sizes = [n for o, n in disk.reads]
    assert sizes[0] == BLOCK and PIECE in sizes and SMALL in sizes
    # only the failing 64 KiB piece was read in 4 KiB pieces in the first pass
    first_pass = disk.reads[:disk.reads.index((BLOCK, BLOCK)) + 1]
    assert {o for o, n in first_pass if n == SMALL} == {PIECE + k * SMALL for k in range(PIECE // SMALL)}


def test_the_second_pass_recovers_a_piece_that_reads_the_second_time():
    data = pattern(2 * BLOCK)
    where = 5 * PIECE
    out, report, _disk = run(data, {where: 3})          # the 1 MiB, the 64 KiB and the 4 KiB read fail; the second pass reads it
    assert out == data and report.holes == [] and not report.damaged


def test_a_dead_64k_piece_is_not_hammered_its_block_waits_for_the_second_pass():
    data = pattern(2 * BLOCK)
    dead = {PIECE * 2 + k * SMALL: ALWAYS for k in range(PIECE // SMALL)}
    out, report, disk = run(data, dead)
    assert report.holes == [(2 * PIECE, PIECE)]
    assert out == zeroed(data, report.holes)
    first_pass = disk.reads[:disk.reads.index((BLOCK, BLOCK)) + 1]
    assert not any(o >= 3 * PIECE and o < BLOCK for o, _n in first_pass)   # the rest of the block was left for later
    assert any(o == 3 * PIECE for o, _n in disk.reads)                     # and the second pass read it


def test_the_time_limit_of_one_bad_area_moves_the_copy_on():
    data = pattern(3 * BLOCK)
    bad = {k * SMALL: ALWAYS for k in range(0, BLOCK // SMALL, 2)}          # every other 4 KiB piece of the first block
    out, report, _disk = run(data, bad, cost=10.0, area_seconds=30.0, file_seconds=1000.0)
    assert report.out_of_time and "time limit" in report.describe()
    assert out[BLOCK:] == data[BLOCK:]                                        # the healthy rest of the file is all there
    assert report.lost < BLOCK and report.holes[-1][0] + report.holes[-1][1] <= BLOCK


def test_the_time_limit_of_the_file_stops_splitting_and_the_second_pass():
    data = pattern(4 * BLOCK)
    bad = {0: ALWAYS, BLOCK + SMALL: ALWAYS, 2 * BLOCK + SMALL: ALWAYS}
    clock = Clock()
    out, report, disk = run(data, bad, clock=clock, cost=20.0, area_seconds=1000.0, file_seconds=50.0)
    assert report.out_of_time
    # 60 s went on the first block; after that a failing block is a hole at once, never split, and no second pass is made
    assert report.holes == [(0, 3 * BLOCK)]
    assert [o for o, _n in disk.reads if o >= BLOCK] == [BLOCK, 2 * BLOCK, 3 * BLOCK]
    assert out[3 * BLOCK:] == data[3 * BLOCK:]


def test_errors_that_are_not_the_disk_are_raised():
    class Gone(FakeDisk):
        def read_at(self, offset, n):
            raise FileNotFoundError(errno.ENOENT, "gone")
    out = io.BytesIO()
    with pytest.raises(FileNotFoundError):
        rescue_copy("disk", 10, out, options=RescueOptions(opener=lambda _p: Gone(b"", {})))


def test_bad_media_is_told_by_its_windows_code_or_eio():
    assert rescue.is_bad_media(bad_sector())
    for code in (23, 27, 30, 1117):
        e = OSError(errno.EINVAL, "x")
        e.winerror = code
        assert rescue.is_bad_media(e)
    assert rescue.is_bad_media(OSError(errno.EIO, "x"))
    assert not rescue.is_bad_media(PermissionError(errno.EACCES, "x"))
    assert not rescue.is_bad_media(FileNotFoundError(errno.ENOENT, "x"))
    busy = OSError(errno.EACCES, "x")
    busy.winerror = 32
    assert not rescue.is_bad_media(busy)


def test_a_vague_read_error_on_a_healthy_place_stays_what_it_was(tmp_path):
    f = tmp_path / "healthy.bin"
    f.write_bytes(pattern(3 * SMALL))
    vague = OSError(errno.EINVAL, "Invalid argument")
    assert rescue.explain_read_error(vague, str(f), SMALL) is vague
    assert rescue.explain_read_error(vague, None, 0) is vague


def test_the_real_reader_reads_a_healthy_file_unbuffered(tmp_path):
    data = pattern(BLOCK + 5000)
    f = tmp_path / "healthy.bin"
    f.write_bytes(data)
    reader = rescue.open_raw(str(f))
    try:
        assert reader.read_at(0, BLOCK) == data[:BLOCK]
        assert reader.read_at(BLOCK, BLOCK) == data[BLOCK:]
        assert reader.read_at(BLOCK + SMALL, SMALL) == data[BLOCK + SMALL:]
        assert reader.read_at(4 * BLOCK, SMALL) == b""
    finally:
        reader.close()
    out = io.BytesIO()
    report = rescue_copy(str(f), len(data), out)
    assert out.getvalue() == data and not report.damaged


# copy_file --------------------------------------------------------------------------------------------------------------------------
def test_copy_file_in_rescue_mode_keeps_the_name_and_returns_the_report(tmp_path):
    data = pattern(2 * BLOCK + 100)
    src = tmp_path / "a" / "film.mkv"
    src.parent.mkdir()
    src.write_bytes(data)
    os.utime(src, (T0, T0))
    dst = tmp_path / "b" / "film.mkv"
    dst.parent.mkdir()
    fs = LocalFileSystem()
    where = BLOCK + PIECE
    options = RescueOptions(opener=lambda p: FakeDisk(open(p, "rb").read(), {where: ALWAYS}))
    report = transfer.copy_file(fs, str(src), fs, str(dst), rescue=options)
    assert report.holes == [(where, SMALL)]
    assert dst.read_bytes() == zeroed(data, report.holes)
    assert int(dst.stat().st_mtime) == T0
    assert sorted(os.listdir(dst.parent)) == ["film.mkv"]                      # no part file, no note
    assert transfer.copy_file(fs, str(src), fs, str(tmp_path / "b" / "plain.mkv")) is None


# the job: asked once, then the rest goes the same way -------------------------------------------------------------------------------
def bad_disk(monkeypatch, bad_names: set, holes_at: int = SMALL):
    """A normal copy of a file in ``bad_names`` fails with a bad sector; a rescue copy reads it from a fake disk with one bad piece."""
    real = transfer.copy_file
    calls = []

    def copy_file(src_fs, src, dst_fs, dst, **kw):
        calls.append((os.path.basename(src), kw.get("rescue") is not None))
        if os.path.basename(src) in bad_names and kw.get("rescue") is None:
            raise bad_sector()
        if kw.get("rescue") is not None:
            bad = {holes_at: ALWAYS} if os.path.basename(src) in bad_names else {}
            kw["rescue"] = RescueOptions(opener=lambda p: FakeDisk(open(p, "rb").read(), bad))
        return real(src_fs, src, dst_fs, dst, **kw)

    monkeypatch.setattr(ops, "copy_file", copy_file)
    return calls


def three_files(tmp_path):
    names = ["a.bin", "b.bin", "c.bin"]
    for n in names:
        (tmp_path / "src").mkdir(exist_ok=True)
        (tmp_path / "src" / n).write_bytes(pattern(3 * SMALL))
    (tmp_path / "dst").mkdir()
    fs = LocalFileSystem()
    return fs, plan_copy(fs, [str(tmp_path / "src" / n) for n in names], str(tmp_path / "dst"))


def test_a_bad_sector_asks_once_and_yes_makes_the_rest_of_the_job_a_rescue_copy(tmp_path, monkeypatch):
    calls = bad_disk(monkeypatch, {"a.bin", "c.bin"})
    fs, plan = three_files(tmp_path)
    asked = []
    result = execute(plan, fs, options=ExecOptions(workers=1, retry_delay=0,
                                                   on_bad_media=lambda op, text: asked.append(os.path.basename(op.src)) or True))
    assert asked == ["a.bin"]                                                  # once per job
    assert result.rescue and not result.failed
    assert [os.path.basename(r.op.src) for r in result.damaged] == ["a.bin", "c.bin"]
    assert [r.status for r in result.results] == ["done"] * 3
    assert calls == [("a.bin", False), ("a.bin", True), ("b.bin", True), ("c.bin", True)]   # redone, then the rest in rescue mode
    assert (tmp_path / "dst" / "a.bin").read_bytes() == zeroed(pattern(3 * SMALL), [(SMALL, SMALL)])
    assert (tmp_path / "dst" / "b.bin").read_bytes() == pattern(3 * SMALL)
    text = result.damaged[0].outcome_text
    assert text.startswith("copied with damage: 4.0 KB of 12.0 KB could not be read") and "4,096" in text


def test_no_keeps_todays_behaviour_and_is_not_asked_again(tmp_path, monkeypatch):
    bad_disk(monkeypatch, {"a.bin", "c.bin"})
    fs, plan = three_files(tmp_path)
    asked = []
    result = execute(plan, fs, options=ExecOptions(workers=1, retry_delay=0, on_bad_media=lambda op, text: asked.append(op) or False))
    assert len(asked) == 1 and result.rescue_declined and not result.rescue
    assert sorted(os.path.basename(r.op.src) for r in result.failed) == ["a.bin", "c.bin"]
    assert not result.damaged
    assert sorted(os.listdir(tmp_path / "dst")) == ["b.bin"]                   # nothing half-made is left


def test_nobody_to_ask_goes_on_as_a_rescue_copy_by_default(tmp_path, monkeypatch):
    bad_disk(monkeypatch, {"b.bin"})
    fs, plan = three_files(tmp_path)
    result = execute(plan, fs, options=ExecOptions(workers=1, retry_delay=0))
    assert result.rescue and [os.path.basename(r.op.src) for r in result.damaged] == ["b.bin"]
    unattended_no = execute(plan_copy(fs, [str(tmp_path / "src" / "b.bin")], str(tmp_path / "dst2"), make_dest=True), fs,
                            options=ExecOptions(workers=1, retry_delay=0, rescue_unasked=False))
    assert len(unattended_no.failed) == 1 and not unattended_no.rescue


def test_several_workers_still_ask_only_once(tmp_path, monkeypatch):
    bad_disk(monkeypatch, {f"f{n}.bin" for n in range(8)})
    (tmp_path / "src").mkdir()
    for n in range(8):
        (tmp_path / "src" / f"f{n}.bin").write_bytes(pattern(2 * SMALL))
    fs = LocalFileSystem()
    plan = plan_copy(fs, [str(tmp_path / "src" / f"f{n}.bin") for n in range(8)], str(tmp_path / "dst"), make_dest=True)
    asked = []
    result = execute(plan, fs, options=ExecOptions(workers=4, retry_delay=0, on_bad_media=lambda op, text: asked.append(op) or True))
    assert len(asked) == 1 and len(result.damaged) == 8


def test_the_log_lists_a_damaged_file_and_is_always_offered(tmp_path, monkeypatch):
    bad_disk(monkeypatch, {"a.bin"})
    fs, plan = three_files(tmp_path)
    result = execute(plan, fs, options=ExecOptions(workers=1, retry_delay=0))
    assert joblog.is_big(result, 1.0)
    text = joblog.markdown(result, "Copy", T0, T0 + 5)
    assert "3 done (1 copied with damage)" in text
    assert "copied with damage: 4.0 KB of 12.0 KB" in text


def test_a_folder_moved_to_another_drive_keeps_its_originals_when_a_copy_is_damaged(tmp_path, monkeypatch):
    """A move across drives is a copy of the tree and a finishing step; a damaged copy must never let the originals go."""
    bad_disk(monkeypatch, {"a.bin"})
    fs, plan = three_files(tmp_path)
    result = execute(plan, fs, options=ExecOptions(workers=1, retry_delay=0))
    indexed = list(enumerate(plan.ops))
    outcomes = {i: (r, []) for i, r in enumerate(result.results)}
    finish = ops.Op(ops.Kind.FINISH_MOVE, str(tmp_path / "src"), str(tmp_path / "dst"), group=plan.ops[0].group)
    with pytest.raises(OSError, match="copied with damage"):
        ops._finish_move(finish, indexed, outcomes, fs, {i: ops._version(fs, op.src) for i, op in indexed})
    assert sorted(os.listdir(tmp_path / "src")) == ["a.bin", "b.bin", "c.bin"]


def test_a_damaged_copy_never_takes_the_place_of_an_older_good_one(tmp_path, monkeypatch):
    bad_disk(monkeypatch, {"a.bin"})
    fs, _plan = three_files(tmp_path)
    (tmp_path / "dst" / "a.bin").write_bytes(b"the good backup")
    plan = plan_copy(fs, [str(tmp_path / "src" / "a.bin")], str(tmp_path / "dst")).resolve(ops.Resolution.OVERWRITE, fs)
    result = execute(plan, fs, options=ExecOptions(workers=1, retry_delay=0), trasher=os.remove)
    assert (tmp_path / "dst" / "a.bin").read_bytes() == b"the good backup"
    assert (tmp_path / "dst" / "a (damaged).bin").read_bytes() == zeroed(pattern(3 * SMALL), [(SMALL, SMALL)])
    assert "a (damaged).bin" in result.damaged[0].outcome_text
