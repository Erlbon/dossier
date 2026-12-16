"""Explorer mode (questions 117-123): one panel with a folder tree, no F-key bar or command line, copy asks "to where?"."""
import os

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402

from dossier.gui.main_window import MainWindow  # noqa: E402
from tests.test_gui_commander import FakeDialogs, app, key, pump  # noqa: E402,F401


@pytest.fixture
def explorer(app, tmp_path):
    here = tmp_path / "here"
    there = tmp_path / "there"
    here.mkdir()
    there.mkdir()
    dialogs = FakeDialogs()
    win = MainWindow(settings_path=str(tmp_path / "s.ini"), start=(str(here), None), dialogs=dialogs, mode="explorer")
    win.show()
    yield win, dialogs, here, there, tmp_path
    win.close()


def test_a_start_in_explorer_mode_shows_one_panel_and_a_tree_and_no_bars(explorer):
    win, _d, here, _t, _tmp = explorer
    assert win.explorer and win.explorer_column.isVisibleTo(win) and win.sidebar.isVisibleTo(win)
    assert not win.right.isVisibleTo(win) and not win.fkeys.isVisibleTo(win) and not win.command_row.isVisibleTo(win)
    assert win.left.path == str(here)


def test_the_start_option_is_not_remembered_but_the_switch_is(explorer, tmp_path, app):
    win, *_ = explorer
    assert str(win.settings.value("view/mode", "commander")) == "commander"
    again = MainWindow(settings_path=str(tmp_path / "s.ini"))
    assert not again.explorer
    again.close()
    win.act_mode_explorer.trigger()
    win.act_mode_commander.trigger()
    win.act_mode_explorer.trigger()
    plain = MainWindow(settings_path=str(tmp_path / "s.ini"))
    assert plain.explorer
    plain.set_mode("commander")
    plain.close()


def test_switching_back_brings_the_commander_window_back(explorer):
    win, *_ = explorer
    win.set_mode("commander", save=False)
    assert win.right.isVisibleTo(win) and win.fkeys.isVisibleTo(win) and win.command_row.isVisibleTo(win)
    assert not win.explorer_column.isVisibleTo(win)


def test_a_click_in_the_tree_opens_the_folder_and_the_tree_follows_the_list(explorer):
    win, _d, here, there, _tmp = explorer
    win.explorer_tree.folder_chosen.emit(str(there))
    pump(win, lambda: win.left.path == str(there))
    win.left.set_folder(str(here))
    pump(win, lambda: win.left.path == str(here))
    current = win.explorer_tree.model_.filePath(win.explorer_tree.currentIndex())
    assert os.path.normpath(current) == str(here)


def test_f5_asks_to_where_and_copies_there_and_never_into_the_hidden_panel(explorer):
    win, dialogs, here, there, tmp = explorer
    hidden = tmp / "hidden"
    hidden.mkdir()
    win.right.set_folder(str(hidden))
    (here / "a.txt").write_text("A")
    win.left.refresh()
    pump(win, lambda: win.left.model.entry_count() > 1)
    win.left.table.setCurrentIndex(win.left.model.index(1, 0))
    dialogs.texts.append(str(there))
    key(win, Qt.Key.Key_F5)
    pump(win, lambda: (there / "a.txt").exists())
    assert (there / "a.txt").read_text() == "A" and (here / "a.txt").exists()
    assert os.listdir(hidden) == []


def test_cancelling_the_question_copies_nothing(explorer):
    win, dialogs, here, there, _tmp = explorer
    (here / "a.txt").write_text("A")
    win.left.refresh()
    pump(win, lambda: win.left.model.entry_count() > 1)
    win.left.table.setCurrentIndex(win.left.model.index(1, 0))
    key(win, Qt.Key.Key_F5)
    pump(win, timeout=0.3)
    assert not (there / "a.txt").exists()


def test_roda_opens_this_pc_as_the_home_page(app, tmp_path):
    win = MainWindow(settings_path=str(tmp_path / "s.ini"), start=("home://", None), dialogs=FakeDialogs(), mode="explorer")
    win.show()
    pump(win, lambda: win.left.is_home)
    assert win.left.is_home
    win.close()
