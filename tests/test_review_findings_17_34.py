"""The medium and low findings of the review of 2026-12-22 (17-34) that need no window: what each one used to do is in the test's name."""
import errno
import os
import stat
import subprocess
import zipfile

import pytest

from dossier.assistant import planning, tools as assistant_tools
from dossier.core import davclient, filetimes, manifest, ops, tools, trash, transfer, zipwrite
from dossier.core import folder_states as states
from dossier.core.memfs import MemoryFileSystem
from dossier.core.platform import IS_WINDOWS
from dossier.core.progress import CancelToken, Cancelled
from dossier.core.queue_journal import plan_entry, remaining_plan, settle_leftovers
from dossier.core.rcloneclient import RcloneClient
from dossier.core.sftp_proto import WRITE_FLAG, SftpWriteFile
from dossier.core.transfer import copy_file
from dossier.core.vfs import LocalFileSystem
from dossier.core.zipfs import ZipFileSystem, archive_root
from tests.test_assistant import ctx_for, home  # noqa: F401
from tests.test_core_review_fixes import _make_junction
from tests.test_move_folder_across_drives import OtherDrive

fs = LocalFileSystem()
windows_only = pytest.mark.skipif(not IS_WINDOWS, reason="a Windows thing")
STARTED = 1_800_000_000.0


# 17, 18: the assistant ------------------------------------------------------------------------------------------------------------
@windows_only
def test_the_assistant_deletes_the_link_it_names_and_not_the_folder_behind_it(home):
    _tmp, allowed = home
    (allowed / "real").mkdir()
    (allowed / "real" / "keep.txt").write_text("k")
    _make_junction(allowed / "link", allowed / "real")
    ctx = ctx_for(allowed, changes=True)
    pid = assistant_tools.call(ctx, "plan_delete", {"paths": [str(allowed / "link")]})["plan_id"]
    plan, = planning.build_plans(fs, ctx.plans[pid], [str(allowed)]).plans
    assert [os.path.basename(op.src) for op in plan.ops] == ["link"]


@windows_only
def test_a_link_that_leads_out_of_the_allowed_folders_is_still_refused(home):
    tmp, allowed = home
    (tmp / "private").mkdir()
    _make_junction(allowed / "link", tmp / "private")
    with pytest.raises(assistant_tools.Denied):
        assistant_tools.call(ctx_for(allowed, changes=True), "plan_delete", {"paths": [str(allowed / "link")]})


def test_the_assistant_is_not_told_done_for_a_damaged_or_stopped_change():
    op = ops.Op(ops.Kind.COPY, "a", "b")
    whole = ops.Result([ops.OpResult(op, "done")])
    damaged = ops.Result([ops.OpResult(op, "done", damage=object())])
    stopped = ops.Result([ops.OpResult(op, "done")], cancelled=True)
    assert planning.outcome([whole])[0] == "done"
    assert planning.outcome([whole, damaged])[:2] == ("failed", "2 steps done, 1 of them copied with damage (the disk could not read all of it)")
    assert planning.outcome([stopped])[0] == "failed" and "stopped" in planning.outcome([stopped])[1]


# 19: a batch file as a tool -------------------------------------------------------------------------------------------------------
@windows_only
def test_a_file_name_is_no_command_to_a_batch_file(tmp_path):
    bat = tmp_path / "tool.bat"
    bat.write_text("@echo %*\n")
    tool = tools.Tool("t", str(bat), "/x {file}")
    name = str(tmp_path / "a&echo.INJECTED&b.txt")
    line = tools.windows_arguments(tool, ["/x", name])
    said = subprocess.run(f'cmd /d /c ""{bat}" {line}"', capture_output=True, text=True).stdout
    assert said.splitlines() == [f'/x "{name}"']
    with pytest.raises(tools.BadTool):
        tools.windows_arguments(tool, [str(tmp_path / "%OS%.txt")])


# 20: going on after a restart -----------------------------------------------------------------------------------------------------
def stopped_move():
    """A folder on its way to another drive when Dossier stopped: a.jpg was copied, b.jpg was not, and no original is gone yet."""
    disk = OtherDrive()
    disk.makedirs("mem://dst/P")
    disk.makedirs("mem://src/P")
    for name in ("a.jpg", "b.jpg"):
        disk.put(f"mem://src/P/{name}", name.encode() * 100)
        disk.set_mtime(f"mem://src/P/{name}", 1_700_000_000)
    disk.put("mem://dst/P/a.jpg", b"a.jpg" * 100)
    disk.set_mtime("mem://dst/P/a.jpg", 1_700_000_000)
    return disk


@pytest.mark.parametrize("kept_as", ["intention", "steps"])
def test_a_folder_move_that_goes_on_takes_every_original_away(monkeypatch, kept_as):
    monkeypatch.setattr(ops, "same_volume", lambda fs, a, b: False)
    disk = stopped_move()
    plan = ops.plan_move(disk, ["mem://src/P"], "mem://dst")
    if kept_as == "steps":
        entry = plan_entry(plan)
        entry.started = STARTED
        plan = remaining_plan(entry, disk)
    else:
        plan = settle_leftovers(plan, disk, STARTED)
    assert not plan.conflicts and not ops.execute(plan, disk).failed
    assert [e.name for e in disk.list("mem://src")] == [] and sorted(e.name for e in disk.list("mem://dst/P")) == ["a.jpg", "b.jpg"]


def test_a_copy_that_is_there_but_not_the_same_keeps_the_original(monkeypatch):
    monkeypatch.setattr(ops, "same_volume", lambda fs, a, b: False)
    disk = stopped_move()
    disk.put("mem://dst/P/a.jpg", b"WRONG" * 100)                      # the size and the time of the original, not its content
    disk.set_mtime("mem://dst/P/a.jpg", 1_700_000_000)
    plan = settle_leftovers(ops.plan_move(disk, ["mem://src/P"], "mem://dst"), disk, STARTED)
    assert ops.execute(plan, disk).failed
    assert sorted(e.name for e in disk.list("mem://src/P")) == ["a.jpg", "b.jpg"]


@pytest.mark.parametrize("text", ["EDITED....", "EDITED...., and longer"])
def test_a_copy_edited_since_is_asked_about_not_written_over(tmp_path, text):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    dst.mkdir()
    (src / "a.txt").write_text("0123456789")
    os.utime(src / "a.txt", (1_700_000_000, 1_700_000_000))
    plan = ops.plan_copy(fs, [str(src / "a.txt")], str(dst))
    entry = plan_entry(plan)
    entry.started = STARTED
    (dst / "a.txt").write_text(text)
    os.utime(dst / "a.txt", (STARTED + 60, STARTED + 60))
    assert len(remaining_plan(entry, fs).conflicts) == 1
    assert len(settle_leftovers(ops.plan_copy(fs, [str(src / "a.txt")], str(dst)), fs, STARTED).conflicts) == 1


# 23, 26: archives -----------------------------------------------------------------------------------------------------------------
def test_an_entry_is_changed_by_the_name_the_list_shows_and_a_change_of_nothing_is_an_error(tmp_path):
    z = str(tmp_path / "a.zip")
    with zipfile.ZipFile(z, "w") as zf:
        for name in ("./dot.txt", "./old.txt", "stays.txt"):
            zf.writestr(name, name)
    zipwrite.rewrite(z, remove=["dot.txt"], rename={"old.txt": "new.txt"}, trasher=os.remove)
    assert zipfile.ZipFile(z).namelist() == ["new.txt", "stays.txt"]
    with pytest.raises(zipwrite.ZipWriteError, match="not in the archive"):
        zipwrite.rewrite(z, remove=["gone.txt"], trasher=os.remove)


def test_entries_that_lead_outside_the_archive_are_named(tmp_path):
    z = str(tmp_path / "slip.zip")
    with zipfile.ZipFile(z, "w") as zf:
        for name in ("ok.txt", "../out.txt", "./"):
            zf.writestr(name, "")
    zips = ZipFileSystem()
    assert [e.name for e in zips.list(archive_root(z))] == ["ok.txt"] and zips.left_out(archive_root(z)) == ["../out.txt"]


# 24, 25: folders that lead elsewhere, or cannot be read ---------------------------------------------------------------------------
@windows_only
def test_touch_does_not_go_through_a_junction(tmp_path):
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "f.txt").write_text("x")
    (tmp_path / "in").mkdir()
    _make_junction(tmp_path / "in" / "j", tmp_path / "outside")
    assert [os.path.basename(p) for p, _d in filetimes._walk([str(tmp_path / "in")], True, None)] == ["in", "j"]


class Locked(LocalFileSystem):
    """A folder called ``locked`` cannot be listed."""

    def list(self, path):
        if os.path.basename(path) == "locked":
            raise PermissionError(errno.EACCES, "no access", path)
        return super().list(path)


def test_a_folder_that_cannot_be_read_is_in_the_manifest_and_nothing_is_said_about_its_files(tmp_path):
    (tmp_path / "d" / "locked").mkdir(parents=True)
    (tmp_path / "d" / "locked" / "f.txt").write_text("x")
    whole = manifest.build(fs, str(tmp_path / "d"))
    path = str(tmp_path / "m.csv")
    manifest.write(manifest.build(Locked(), str(tmp_path / "d")), path)
    partly = manifest.read(path)
    assert [(i.rel, i.error) for i in partly] == [("locked/", "no access")]
    assert [(r.rel, r.status) for r in manifest.diff(whole, partly).rows] == [("locked/", manifest.UNREADABLE), ("locked/f.txt", manifest.UNREADABLE)]
    changes = states.compare(whole, partly)
    assert changes.rows == [] and changes.unreadable == ["locked/"]
    with pytest.raises(PermissionError):
        manifest.build(Locked(), str(tmp_path / "d" / "locked"))


# 27: the bin ----------------------------------------------------------------------------------------------------------------------
@windows_only
def test_read_only_items_leave_the_bin_and_what_a_link_leads_to_stays(tmp_path):
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "k.txt").write_text("k")
    folder = tmp_path / "$R1"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "f.txt").write_text("x")
    _make_junction(folder / "link", tmp_path / "keep")
    os.chmod(folder / "sub" / "f.txt", stat.S_IREAD)
    subprocess.run(["attrib", "+R", str(folder / "sub")], check=True)

    class Item:
        name, path, record, is_dir = "x", str(folder), str(tmp_path / "$I1"), True
    assert trash.remove_for_good([Item]) == (1, [])
    assert not folder.exists() and (tmp_path / "keep" / "k.txt").exists()


# 28, 29: servers ------------------------------------------------------------------------------------------------------------------
def test_a_webdav_change_done_only_in_part_is_an_error(monkeypatch):
    client = davclient.DavClient("host", 80, secure=False)
    body = b"<d:multistatus xmlns:d='DAV:'><d:response><d:href>/a/b</d:href><d:status>HTTP/1.1 423 Locked</d:status></d:response></d:multistatus>"
    monkeypatch.setattr(client, "request", lambda *a, **k: davclient.Reply(207, {}, body))
    with pytest.raises(OSError, match="only part of it"):
        client.remove("/a")
    with pytest.raises(OSError, match="only part of it"):
        client.rename("/a", "/b")


def test_a_cancelled_copy_is_not_uploaded(tmp_path, monkeypatch):
    (tmp_path / "big.bin").write_bytes(bytes(3 << 20))
    client = davclient.DavClient("host", 80, secure=False)
    asked = []
    monkeypatch.setattr(client, "request", lambda method, *a, **k: asked.append(method))
    token = CancelToken()

    class Cloud(MemoryFileSystem):
        def open_write(self, path, *, exclusive=False):
            return SftpWriteFile(client, "/big.bin")
    cloud = Cloud()
    cloud.makedirs("mem://d")
    with pytest.raises(Cancelled):
        copy_file(fs, str(tmp_path / "big.bin"), cloud, "mem://d/big.bin", cancel=token, progress=lambda d, t: token.cancel())
    assert asked == [] and client._handles == {}


def test_a_backslash_stays_part_of_a_cloud_file_s_name():
    assert RcloneClient._rel("/docs/a\\b.txt") == "docs/a\\b.txt"


# 32: a move to another drive ------------------------------------------------------------------------------------------------------
def test_a_moved_folder_keeps_its_date(tmp_path, monkeypatch):
    monkeypatch.setattr(ops, "same_volume", lambda fs, a, b: False)
    (tmp_path / "src" / "P").mkdir(parents=True)
    (tmp_path / "dst").mkdir()
    (tmp_path / "src" / "P" / "f.txt").write_text("x")
    os.utime(tmp_path / "src" / "P", (1_600_000_000, 1_600_000_000))
    assert not ops.execute(ops.plan_move(fs, [str(tmp_path / "src" / "P")], str(tmp_path / "dst")), fs).failed
    assert not (tmp_path / "src" / "P").exists() and abs((tmp_path / "dst" / "P").stat().st_mtime - 1_600_000_000) < 3


def test_a_read_only_copy_is_flushed_and_stays_read_only(tmp_path, monkeypatch):
    f = tmp_path / "ro.txt"
    f.write_text("x")
    os.chmod(f, stat.S_IREAD)
    flushed, real = [], os.fsync
    monkeypatch.setattr(transfer.os, "fsync", lambda fd: (flushed.append(fd), real(fd)))
    transfer.flush_file(str(f))
    assert len(flushed) == 1 and not os.stat(f).st_mode & stat.S_IWRITE
    os.chmod(f, stat.S_IREAD | stat.S_IWRITE)


@windows_only
@pytest.mark.parametrize("way", ["overwrite", "resumable"])
def test_a_copy_written_by_hand_keeps_the_other_streams_and_the_date(tmp_path, monkeypatch, way):
    src, dst = tmp_path / "a.txt", tmp_path / "b.txt"
    src.write_text("x" * 100)
    with open(f"{src}:Zone.Identifier", "w") as f:
        f.write("[ZoneTransfer]")
    os.utime(src, (1_600_000_000, 1_600_000_000))
    if way == "overwrite":
        dst.write_text("old")
    else:
        monkeypatch.setattr(transfer, "RESUME_MIN", 10)
    copy_file(fs, str(src), fs, str(dst), overwrite=way == "overwrite")
    with open(f"{dst}:Zone.Identifier") as f:
        assert f.read() == "[ZoneTransfer]"
    assert abs(dst.stat().st_mtime - 1_600_000_000) < 3
