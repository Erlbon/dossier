"""Shared test housekeeping.

A window that a test closed is only hidden: Qt keeps it, its menus, its timers and its signal connections for as long as the program
runs, and every later ``processEvents`` has to serve all of them. After a few hundred tests a window that opened in a second took
fifteen. So after every test the windows and menus that are still there are really deleted.

Every test also gets an assistant folder of its own: a window started by a test must never read (or write) the settings, the state and the
requests of the assistant feature on the computer the tests run on.

Nothing a test deletes "to the Recycle Bin" reaches the real one: it goes to a fake bin under the test's own ``tmp_path``
(the ``recycle_bin`` fixture).
"""
import os
import sys
import traceback

import pytest

# One platform for every run: a single test file run alone used the real desktop (and took the focus) while a full run was offscreen,
# only because some test module that happened to be collected first set it.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Run from a git hook (the pre-push gate), git hands its own repository down in these variables; in a worktree that sent the tests' own
# scratch repositories (`git -C <tmp> add`) to Dossier's repository instead, and they failed with exit 128 (2026-12-02).
for _name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_OBJECT_DIRECTORY"):
    os.environ.pop(_name, None)


@pytest.fixture(autouse=True)
def _callback_errors_fail_the_test():
    """An exception in a Qt callback (a timer, a slot) reaches ``sys.excepthook``; with Python's own hook there PyQt aborts the whole
    process (exit 0xC0000409, no trace), which once ended a full run in the middle. Here such an exception is kept and fails the test
    it happened in."""
    caught = []
    before = sys.excepthook
    sys.excepthook = lambda kind, value, tb: caught.append("".join(traceback.format_exception(kind, value, tb)))
    yield
    sys.excepthook = before
    if caught:
        pytest.fail("an exception in a Qt callback:" + chr(10) + caught[0], pytrace=False)


@pytest.fixture(autouse=True)
def _own_assistant_folder(tmp_path, monkeypatch):
    from dossier.assistant import paths
    monkeypatch.setenv(paths.ENV, str(tmp_path / "_assistant"))


@pytest.fixture(autouse=True)
def _auto_refresh_off_unless_a_test_asks(monkeypatch):
    """The panels would refresh themselves while a test is changing files under them: off here, and a test of auto refresh switches it on."""
    try:
        from dossier.gui import auto_refresh
    except ImportError:                          # no Qt in this environment
        return
    monkeypatch.setattr(auto_refresh, "DEFAULT_LOCAL", False)


@pytest.fixture(autouse=True)
def _patient_listings(request, monkeypatch):
    """A panel waits ``NAV_BUDGET`` (0.15 s) for a folder, then shows the old one and goes on listing it on a thread. Most tests read
    the panel straight after opening a folder; on a busy machine (a virus scanner, a full test run) a listing took longer now and
    then, the test read the old rows, and about one full run in four failed. So tests wait up to 10 s here; tests of slow folders
    are marked ``short_nav_budget`` and keep the real budget."""
    if request.node.get_closest_marker("short_nav_budget"):
        return
    try:
        from dossier.gui import panel
    except ImportError:                          # no Qt in this environment
        return
    monkeypatch.setattr(panel, "NAV_BUDGET", 10.0)


@pytest.fixture(autouse=True)
def _platform_font_for_the_tests(monkeypatch):
    """The first theme applied loads Roda's fonts and makes Jost the program's font. The offscreen platform has no fixed-width font of its
    own, so with Jost loaded the notepad's block selection and the column fitting change under the tests. Here the program keeps the
    platform's font; the test of the fonts runs in a process of its own."""
    try:
        from dossier.gui import look
    except ImportError:                          # no Qt in this environment
        return
    monkeypatch.setattr(look, "_fonts_installed", True)


@pytest.fixture(autouse=True)
def _zoom_jumps_unless_a_test_asks(request, monkeypatch):
    """Zoom, fit and 1:1 glide in the viewers (93A); tests read the zoom straight after a key, so here it jumps. A test of the glide
    is marked ``glides``."""
    if request.node.get_closest_marker("glides"):
        return
    try:
        from dossier.gui import image_view
    except ImportError:                          # no Qt in this environment
        return
    monkeypatch.setattr(image_view, "GLIDE_MS", 0)


@pytest.fixture(autouse=True)
def _never_close_the_owners_dossier(monkeypatch):
    """``dossier quit`` closes an older Dossier by sending its windows Windows' close request: a test must never reach the Dossier
    the owner has open on the computer the tests run on."""
    from dossier.core import platform
    monkeypatch.setattr(platform, "ask_windows_to_close", lambda *a, **k: [])


@pytest.fixture(autouse=True)
def _delete_leftover_windows():
    yield
    widgets = sys.modules.get("PyQt6.QtWidgets")
    core = sys.modules.get("PyQt6.QtCore")
    if widgets is None or core is None:
        return                                   # a test that never used Qt
    app = widgets.QApplication.instance()
    if app is None:
        return
    for w in app.topLevelWidgets():
        try:
            w.close()
            w.deleteLater()
        except RuntimeError:                     # already deleted by its owner
            pass
    app.processEvents()
    app.sendPostedEvents(None, core.QEvent.Type.DeferredDelete.value)
    app.processEvents()


class FakeRecycleBin:
    """Stands in for the Recycle Bin: moves each item into a folder of the test's own and remembers where it came from."""

    def __init__(self, folder):
        self.folder = folder
        self.trashed: list = []

    def __call__(self, paths) -> None:
        import shutil
        for path in [paths] if isinstance(paths, (str, bytes, os.PathLike)) else list(paths):
            path = os.fsdecode(path)
            if not os.path.lexists(path):
                raise OSError(f"File not found: {path}")      # as send2trash does
            self.folder.mkdir(exist_ok=True)
            shutil.move(path, str(self.folder / f"{len(self.trashed)}-{os.path.basename(path.rstrip('/' + chr(92)))}"))
            self.trashed.append(path)


@pytest.fixture(autouse=True)
def recycle_bin(tmp_path, monkeypatch):
    """No test sends anything to the real Recycle Bin of the computer the tests run on (726 leftovers were found there on
    27 Nov 2026). ``ops.default_trash`` imports ``send2trash`` when it is called, and most callers hold ``default_trash`` itself
    (``execute``'s default, ``from ..core.ops import default_trash``), so a patch of ``ops.default_trash`` misses them: the fake bin
    goes in at ``send2trash.send2trash``, under every caller."""
    bin_ = FakeRecycleBin(tmp_path / "_recycle_bin")
    try:
        import send2trash
    except ImportError:                          # no send2trash here: default_trash refuses, nothing reaches a bin
        return bin_
    monkeypatch.setattr(send2trash, "send2trash", bin_)
    return bin_


@pytest.fixture(autouse=True)
def _no_real_tailscale(monkeypatch):
    """A test window never runs the Tailscale program of the computer the tests run on (and never lists its devices)."""
    from dossier.core import tailnet
    monkeypatch.setattr(tailnet, "find_tailscale", lambda: "")
