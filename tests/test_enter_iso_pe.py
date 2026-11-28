"""Enter on an .iso in a Windows PE did nothing at all, while Ctrl+PageDown opened it (Ianitor test, 2026-11-28). Enter's path had two
ends that said nothing: its archive check ran on a thread that died unseen on anything but an OSError, and a file handed to the system
that has no program for it (a PE has none for .iso) failed without a word. Both now say so in the status line."""
import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtGui import QDesktopServices  # noqa: E402

from dossier.core import archives  # noqa: E402
from tests.helpers import settle  # noqa: E402
from tests.test_gui_commander import app, key, pump, world  # noqa: E402,F401
from tests.test_window_thread_io import put_cursor  # noqa: E402


def fake_7z(monkeypatch, tmp):
    exe = tmp / "7z.exe"
    exe.write_bytes(b"")
    monkeypatch.setattr(archives, "find_seven_zip", lambda: str(exe))
    monkeypatch.setattr(archives.ExternalBackend, "members",
                        lambda self, archive: [archives.Member("setup.exe", False, 3), archives.Member("boot", True)])


def like_a_pe(monkeypatch, opened):
    """What a plain WinPE running as SYSTEM lacks: the user folders, and any program for most file types."""
    for name in ("LOCALAPPDATA", "APPDATA", "USERPROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda url: opened.append(url.toLocalFile()) and False))


def test_enter_opens_an_iso_like_ctrl_page_down(world, monkeypatch):
    win, d, left, right, tmp = world
    (left / "big.iso").write_bytes(b"\0" * 64)
    fake_7z(monkeypatch, tmp)
    opened = []
    like_a_pe(monkeypatch, opened)
    put_cursor(win, "big.iso")
    key(win, Qt.Key.Key_Return)
    pump(win, lambda: win.left.path.startswith("zip://") and win.left.model.row_of("setup.exe") >= 0)
    assert not opened                                                    # opened as a folder, never handed to the system


def test_a_crash_in_enters_archive_check_is_said_not_swallowed(world, monkeypatch):
    win, d, left, right, tmp = world
    (left / "big.iso").write_bytes(b"\0" * 64)

    def broken(path):
        raise RuntimeError("no reader today")
    monkeypatch.setattr(archives, "opens_by_name", broken)
    put_cursor(win, "big.iso")
    key(win, Qt.Key.Key_Return)
    pump(win, lambda: "no reader today" in win.status.text())
    assert "big.iso could not be read as an archive" in win.status.text() and not win.left.path.startswith("zip://")


def test_a_file_with_no_program_says_so(world, monkeypatch):
    win, d, left, right, tmp = world
    (left / "disk.img").write_bytes(bytes(range(256)))                   # binary: goes to the system, which has no program for it
    opened = []
    like_a_pe(monkeypatch, opened)
    put_cursor(win, "disk.img")
    key(win, Qt.Key.Key_Return)
    pump(win, lambda: "No program" in win.status.text())
    settle(win)
    assert opened and win.status.text() == "No program is set to open disk.img. F3 views it."


def test_an_iso_with_no_reader_and_no_program_points_at_ctrl_page_down(world, monkeypatch):
    win, d, left, right, tmp = world
    (left / "big.iso").write_bytes(b"\0" * 64)
    monkeypatch.setattr(archives, "opens_by_name", lambda path: False)
    monkeypatch.setattr(archives, "missing_reader_by_name", lambda path: "")
    opened = []
    like_a_pe(monkeypatch, opened)
    put_cursor(win, "big.iso")
    key(win, Qt.Key.Key_Return)
    pump(win, lambda: "No program" in win.status.text())
    assert "Ctrl+PageDown" in win.status.text()
