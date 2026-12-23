"""The findings 17-34 of the review of 2026-12-22 that show in the window: planned copies, the Space map's hidden list, a long search,
closing during a copy."""
import errno
import os
import threading
from types import SimpleNamespace

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtGui import QCloseEvent  # noqa: E402

from dossier.core import queue_journal  # noqa: E402
from dossier.core.planned import PlannedEntry, PlannedList  # noqa: E402
from dossier.core.worker import JobState  # noqa: E402
from dossier.gui.planned_ops import result_of  # noqa: E402
from tests.test_gui_commander import app, pump, world  # noqa: E402,F401
from tests.test_queue_resume import put, turn_on  # noqa: E402
from tests.test_space_map_gui import mapped  # noqa: E402,F401


# 21, 22: planned operations -------------------------------------------------------------------------------------------------------
def test_one_item_planned_into_a_folder_that_is_gone_makes_the_folder_not_a_file_of_its_name(world):
    win, _d, left, right, tmp = world
    put(left, ["report.txt"])
    entry = PlannedEntry("move", (str(left / "report.txt"),), str(right / "Backup"), origin=str(left))
    win.planned_list().add(entry)
    win.run_planned([entry.id])
    pump(win, lambda: not (left / "report.txt").exists())
    assert (right / "Backup" / "report.txt").is_file()


def test_a_new_name_typed_for_a_planned_copy_stays_a_new_name(world):
    win, d, left, right, tmp = world
    put(left, ["report.txt"])
    entry = PlannedEntry("copy", (str(left / "report.txt"),), str(right), origin=str(left))
    win.planned_list().add(entry)
    d.transfer_answer = {"dest": str(right / "other.txt")}
    win.edit_planned(entry)
    pump(win, lambda: win.planned_list().get(entry.id).named)
    win.run_planned([entry.id])
    pump(win, lambda: (right / "other.txt").exists())
    assert (right / "other.txt").is_file()


def test_a_planned_operation_stopped_at_an_error_is_not_done():
    result = SimpleNamespace(aborted=True, damaged=[], failed=[1])
    assert result_of(SimpleNamespace(state=JobState.DONE, result=result), 0) != "done"


def test_a_list_that_cannot_be_read_is_not_written_over(tmp_path, monkeypatch):
    lst = PlannedList(str(tmp_path / "planned.json"))
    lst.add(PlannedEntry("copy", ("C:/a",), "D:/x"))
    before = (tmp_path / "planned.json").read_bytes()

    def locked(path):
        raise PermissionError(errno.EACCES, "in use", path)
    monkeypatch.setattr("dossier.core.planned.read_list", locked)
    assert lst.load() == [] and "in use" in lst.add(PlannedEntry("copy", ("C:/b",), "D:/x"))
    monkeypatch.setattr(queue_journal, "read_list", locked)
    queue_journal.Journal(str(tmp_path / "planned.json")).add(queue_journal.Entry("copy", ["C:/b"], "D:/x"))
    assert (tmp_path / "planned.json").read_bytes() == before


# 20: what is remembered -----------------------------------------------------------------------------------------------------------
def test_a_copy_with_a_filter_is_remembered_with_it(world):
    win, d, left, right, tmp = world
    turn_on(win)
    put(left / "p", ["a.jpg", "big.iso"])
    win.left.refresh()
    pump(win, lambda: win.left.model.row_of("p") is not None)
    win.left.table.setCurrentIndex(win.left.model.index(win.left.model.row_of("p"), 0))
    win.toggle_pause()
    d.transfer_answer = {"only": "*.jpg"}
    win.copy_with_box()
    import time
    from PyQt6.QtWidgets import QApplication
    end = time.time() + 5
    while time.time() < end and not win._jobs:
        QApplication.processEvents()
        time.sleep(0.005)
    win.queue_journal().flush()
    entry, = win.queue_journal().load()
    assert entry.kind == "plan" and not any("big.iso" in op.src for op in entry.ops)
    win.toggle_pause()
    pump(win, lambda: (right / "p" / "a.jpg").exists())


# 30: the Space map ----------------------------------------------------------------------------------------------------------------
def test_nothing_behind_the_map_is_marked_or_renamed(mapped):
    win, _d, left, *_ = mapped
    win.select_all()
    win.invert_selection()
    assert win.selection.paths() == []
    win.selection.add([str(left / "big.iso")])
    assert win._entries_to_rename() is None


# 31: a long search, and closing ---------------------------------------------------------------------------------------------------
def test_a_copy_is_planned_while_a_long_search_runs(world):
    win, _d, left, right, _t = world
    put(left, ["a.txt"])
    win.left.refresh()
    pump(win, lambda: win.left.model.row_of("a.txt") is not None)
    win.left.table.setCurrentIndex(win.left.model.index(win.left.model.row_of("a.txt"), 0))
    over = threading.Event()
    win.cmd_runner.submit("a long search", lambda progress, cancel: over.wait(20))
    try:
        win.copy()
        pump(win, lambda: (right / "a.txt").exists())
    finally:
        over.set()


@pytest.mark.parametrize("quit_command", [False, True])
def test_closing_during_a_copy_asks_first_but_the_quit_command_does_not(world, quit_command):
    win, d, left, right, _t = world
    job = SimpleNamespace(label="Copy", cancel=lambda: None)
    win._jobs.append(job)
    d.confirm_answer = False
    if quit_command:
        win._quit_unasked()
        assert not win.isVisible() and d.confirms == []
    else:
        event = QCloseEvent()
        win.closeEvent(event)
        assert not event.isAccepted() and win.isVisible() and "still running" in d.confirms[-1][1]
    win._jobs.remove(job)
