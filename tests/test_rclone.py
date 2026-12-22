"""Cloud services through rclone: the connection (a real ``rclone rcd`` on a folder of the disk, so these tests need rclone on the PATH and
are skipped without it), the copy engine on top of it, the encrypted settings file, the download and the saved connection."""
import hashlib
import io
import os
import shutil
import zipfile
from datetime import datetime, timezone

import pytest

from dossier.core import ops, rcloneclient, servers
from dossier.core.progress import Cancelled, CancelToken
from dossier.core.rcloneclient import RcloneClient
from dossier.core.sftpfs import NotConnected, Session, SftpFileSystem
from dossier.core.transfer import PART_SUFFIX, copy_file
from dossier.core.vfs import LocalFileSystem, NotWritable

EXE = shutil.which("rclone")
needs_rclone = pytest.mark.skipif(not EXE, reason="rclone is not installed")
ROOT = "rclone://rc-test"
KEY = "test-key"


@pytest.fixture
def cloud(tmp_path):
    """A remote ``rc-test`` that is a folder of the disk, in an encrypted settings file made the way Dossier makes it."""
    conf = str(tmp_path / "settings" / "rclone.conf")
    top = tmp_path / "cloud"
    top.mkdir()
    rcloneclient.create_remote(EXE, conf, KEY, "rc-test", "alias", {"remote": str(top)})
    return conf, top


def connect(conf: str, read_only: bool = False, service: str = "alias"):
    client = RcloneClient(EXE, conf, KEY, "rc-test")
    client.connect()
    fs = SftpFileSystem("rclone")
    fs.add_session(Session("rc-test", client, read_only=read_only, scheme="rclone", service=service))
    return fs, client


@pytest.fixture
def fs(cloud):
    fs, client = connect(cloud[0])
    yield fs
    client.close()


@needs_rclone
def test_the_settings_file_is_encrypted_and_listing_reads_the_folder(cloud):
    conf, top = cloud
    assert open(conf, encoding="utf-8").read().startswith("# Encrypted rclone configuration File")
    (top / "a.txt").write_bytes(b"hello")
    (top / "sub").mkdir()
    fs, client = connect(conf)
    try:
        assert sorted((e.name, e.is_dir) for e in fs.list(ROOT + "/")) == [("a.txt", False), ("sub", True)]
        assert fs.stat(ROOT + "/a.txt").size == 5
        with fs.open_read(ROOT + "/a.txt") as f:
            f.seek(1)
            assert f.read(3) == b"ell"
        with pytest.raises(FileNotFoundError):
            fs.stat(ROOT + "/nope")
    finally:
        client.close()


@needs_rclone
def test_a_file_copied_up_and_down_keeps_its_bytes_and_time(fs, tmp_path):
    local = LocalFileSystem()
    src = tmp_path / "src.bin"
    data = os.urandom(300_000)
    src.write_bytes(data)
    os.utime(src, (1_600_000_000, 1_600_000_000))
    copy_file(local, str(src), fs, ROOT + "/up.bin")
    assert fs.stat(ROOT + "/up.bin").size == len(data)
    assert int(fs.stat(ROOT + "/up.bin").mtime) == 1_600_000_000
    back = tmp_path / "back.bin"
    copy_file(fs, ROOT + "/up.bin", local, str(back))
    assert back.read_bytes() == data


@needs_rclone
def test_a_replaced_file_of_the_same_size_and_time_really_is_replaced(fs, cloud, tmp_path):
    (cloud[1] / "f.txt").write_bytes(b"BB")
    os.utime(cloud[1] / "f.txt", (1_600_000_000, 1_600_000_000))
    src = tmp_path / "f.txt"
    src.write_bytes(b"AA")
    os.utime(src, (1_600_000_000, 1_600_000_000))
    copy_file(LocalFileSystem(), str(src), fs, ROOT + "/f.txt", overwrite=True)
    assert (cloud[1] / "f.txt").read_bytes() == b"AA"


@needs_rclone
def test_a_rename_never_replaces_unless_asked_and_a_folder_empties_before_it_goes(fs, cloud):
    top = cloud[1]
    (top / "a.txt").write_bytes(b"A")
    (top / "b.txt").write_bytes(b"B")
    with pytest.raises(FileExistsError):
        fs.rename(ROOT + "/a.txt", ROOT + "/b.txt")
    assert (top / "b.txt").read_bytes() == b"B"
    fs.rename(ROOT + "/a.txt", ROOT + "/b.txt", overwrite=True)
    assert (top / "b.txt").read_bytes() == b"A" and not (top / "a.txt").exists()
    fs.mkdir(ROOT + "/d")
    (top / "d" / "x").write_bytes(b"x")
    with pytest.raises(OSError):
        fs.remove(ROOT + "/d")
    assert (top / "d" / "x").exists()


@needs_rclone
def test_a_read_only_connection_changes_nothing(cloud):
    (cloud[1] / "keep.txt").write_bytes(b"k")
    fs, client = connect(cloud[0], read_only=True)
    try:
        with pytest.raises(NotWritable):
            fs.remove(ROOT + "/keep.txt")
        with pytest.raises(NotWritable):
            fs.open_write(ROOT + "/new.txt")
        assert (cloud[1] / "keep.txt").exists()
    finally:
        client.close()


@needs_rclone
def test_a_cancelled_copy_leaves_neither_a_target_nor_a_part_file(fs, cloud, tmp_path):
    src = tmp_path / "big.bin"
    src.write_bytes(os.urandom(2_000_000))
    token = CancelToken()
    with pytest.raises(Cancelled):
        copy_file(LocalFileSystem(), str(src), fs, ROOT + "/big.bin", cancel=token, chunk_size=100_000,
                  progress=lambda done, total: token.cancel() if done > 300_000 else None)
    assert sorted(os.listdir(cloud[1])) == []


@needs_rclone
def test_a_connection_that_died_is_not_connected_and_close_ends_rclone(cloud):
    fs, client = connect(cloud[0])
    client._proc.kill()
    client._proc.wait()
    with pytest.raises(NotConnected):
        fs.list(ROOT + "/")
    client.close()
    assert client.closed


@needs_rclone
def test_a_delete_on_a_service_with_a_bin_says_so_and_on_any_other_says_permanent(cloud):
    (cloud[1] / "x.txt").write_bytes(b"x")
    for service, words in (("onedrive", "bin"), ("alias", "permanently")):
        fs, client = connect(cloud[0], service=service)
        try:
            plan = ops.plan_delete(fs, [ROOT + "/x.txt"])
            assert words in " ".join(plan.warnings)
        finally:
            client.close()


def test_a_service_known_to_keep_deleted_files_is_told_apart():
    assert rcloneclient.has_bin("onedrive") and not rcloneclient.has_bin("s3")


def test_rclone_writes_seven_digits_of_a_second_and_the_time_still_reads():
    assert rcloneclient._when("2026-12-22T20:51:52.2096164+01:00") == datetime(2026, 12, 22, 19, 51, 52, 209616, tzinfo=timezone.utc).timestamp()


def test_the_key_is_made_once_and_kept_in_the_password_store():
    kept = {}
    first = rcloneclient.config_key(lambda a: kept.get(a, ""), lambda a, v: kept.setdefault(a, v) and True)
    assert first and rcloneclient.config_key(lambda a: kept.get(a, ""), lambda a, v: False) == first
    assert rcloneclient.config_key(lambda a: "", lambda a, v: False) == ""


def fake_download(body: bytes):
    class Response:
        headers = {"Content-Length": str(len(body))}

        def __init__(self):
            self._io = io.BytesIO(body)

        def read(self, n):
            return self._io.read(n)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    return lambda url, timeout: Response()


def test_the_download_keeps_rclone_only_when_the_checksum_matches(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("rclone-v1-windows-amd64/rclone.exe", b"program")
    data = buf.getvalue()
    exe = rcloneclient.download_rclone(str(tmp_path / "tools"), urlopen=fake_download(data), sha256=hashlib.sha256(data).hexdigest())
    assert open(exe, "rb").read() == b"program" and os.listdir(tmp_path / "tools") == ["rclone.exe"]
    with pytest.raises(ValueError):
        rcloneclient.download_rclone(str(tmp_path / "other"), urlopen=fake_download(data), sha256="0" * 64)
    assert os.listdir(tmp_path / "other") == []


def test_a_saved_cloud_connection_keeps_its_service_and_never_a_secret():
    c = servers.Connection("My OneDrive", "rc-ab12cd34", protocol="rclone", service="onedrive")
    assert c.problem() == "" and c.url("/") == "rclone://rc-ab12cd34/"
    (back,) = servers.from_json(servers.to_json([c]))
    assert back.service == "onedrive" and back.protocol == "rclone" and back.read_only
    assert "password" not in servers.to_json([c]).replace('"save_password": false', "")
