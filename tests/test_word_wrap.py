"""Word wrap in the F3 viewer's text page (W, the gear's menu, remembered) and in the F4 notepad (Alt+Z, View menu, remembered)."""
import os

import pytest

pytest.importorskip("PyQt6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, QSettings, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from dossier.gui.line_view import wrap_rows  # noqa: E402
from dossier.gui.viewer import WRAP_KEY, TextViewerWindow  # noqa: E402
from tests.helpers import activate_window  # noqa: E402
from tests.test_viewer import settle  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def viewer(app, tmp_path):
    made = []

    def make(text: str, settings=None, name="long.txt"):
        p = tmp_path / name
        p.write_text(text, encoding="utf-8")
        win = TextViewerWindow([str(p)], 0)
        if settings is not None:
            win.set_picture_services(settings=settings)
        win.resize(700, 400)
        win.show()
        activate_window(win)                 # window shortcuts (W) only fire in an active window
        settle(win)
        made.append(win)
        return win

    yield make
    for w in made:
        w.close()


def ini(tmp_path):
    return QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)


PROSE = " ".join(f"word{i}" for i in range(400))          # one long line of short words


def test_rows_break_after_a_space_and_cut_a_word_longer_than_a_row():
    assert wrap_rows("short", 10) == [(0, 5)]
    rows = wrap_rows("aaa bbb ccc ddd", 8)
    assert rows == [(0, 8), (8, 15)]                       # "aaa bbb " and "ccc ddd"
    assert wrap_rows("x" * 25, 10) == [(0, 10), (10, 20), (20, 25)]
    text = PROSE
    rows = wrap_rows(text, 37)
    assert rows[0][0] == 0 and rows[-1][1] == len(text)
    assert all(a[1] == b[0] for a, b in zip(rows, rows[1:]))           # nothing is lost or shown twice
    assert all(text[e - 1] == " " for _s, e in rows[:-1])              # every row but the last ends after a space


def test_the_viewer_wraps_by_default_and_has_no_sideways_scrolling(viewer):
    win = viewer(PROSE + "\nsecond line\n")
    view = win.view
    assert view.wrap
    rows = view.layout()
    assert len(rows) > 3 and all(n == 0 for n, _s, _e in rows[:3])    # the first line takes several rows
    assert view.horizontalScrollBar().maximum() == 0


def test_w_and_the_menu_switch_wrap_and_the_choice_is_remembered(viewer, tmp_path):
    settings = ini(tmp_path)
    win = viewer(PROSE, settings=settings)
    assert win.view.wrap
    QTest.keyClick(win, Qt.Key.Key_W)
    assert not win.view.wrap and settings.value(WRAP_KEY) == "false"
    assert len(win.view.layout()) == 1                     # one row: the whole line, scrolled sideways
    menu = win._settings_menu()
    wrap = next(a for a in menu.actions() if a.text().startswith("Word Wrap"))
    assert not wrap.isChecked()
    wrap.trigger()
    assert win.view.wrap and settings.value(WRAP_KEY) == "true"
    QTest.keyClick(win, Qt.Key.Key_W)
    later = viewer(PROSE, settings=ini(tmp_path), name="other.txt")
    assert not later.view.wrap                             # the next viewer starts as the last one was left


def test_keys_scroll_by_rows_through_a_line_taller_than_the_window(viewer):
    win = viewer("first\n" + " ".join(["filler"] * 3000) + "\nlast\n")
    view = win.view
    view.setFocus()
    QTest.keyClick(view, Qt.Key.Key_Down)
    QTest.keyClick(view, Qt.Key.Key_Down)
    assert (view.top, view.top_row) == (1, 1)               # into the tall line, a row at a time
    QTest.keyClick(view, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
    assert view.at_end()
    assert view.layout()[-1][0] == 2 or any(n == 2 for n, _s, _e in view.layout())    # "last" is on the screen
    before = (view.top, view.top_row)
    QTest.keyClick(view, Qt.Key.Key_Down)
    assert (view.top, view.top_row) == before              # nothing below the end
    QTest.keyClick(view, Qt.Key.Key_Home, Qt.KeyboardModifier.ControlModifier)
    assert (view.top, view.top_row) == (0, 0)


def test_a_found_word_deep_in_a_wrapped_line_is_scrolled_into_sight(viewer):
    line = " ".join(["filler"] * 3000) + " needle " + " ".join(["filler"] * 100)
    win = viewer(line + "\n")
    view = win.view
    col = line.index("needle")
    view.show_match(0, col, 6)
    assert view.is_shown(0, col)


def test_a_click_on_a_wrapped_row_picks_the_character_under_it(viewer):
    win = viewer(PROSE + "\n")
    view = win.view
    n, v0, _v1 = view.layout()[1]                           # the second screen row of the first line
    x = int(view.gutter() + 2 * view.cw + 1)
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(x, view.lh + 2))
    assert view.head == (0, v0 + 2)


def test_without_wrap_the_view_scrolls_as_before(viewer, tmp_path):
    settings = ini(tmp_path)
    settings.setValue(WRAP_KEY, "false")
    win = viewer("\n".join(f"line {i} " + "x" * 300 for i in range(200)), settings=settings)
    view = win.view
    assert not view.wrap and view.horizontalScrollBar().maximum() > 0
    view.setFocus()
    QTest.keyClick(view, Qt.Key.Key_PageDown)
    assert view.top == view.visible_lines - 1 and view.top_row == 0


# the notepad ------------------------------------------------------------------------------------------------------------
def test_the_notepad_wraps_by_default_alt_z_switches_it_and_it_is_remembered(app, tmp_path):
    pytest.importorskip("PyQt6.Qsci")
    from dossier.core.textedit import load_document
    from dossier.gui.notepad import new_page
    from tests.test_gui_commander import FakeDialogs
    p = tmp_path / "n.txt"
    p.write_text(PROSE, encoding="utf-8")
    settings = ini(tmp_path)
    win = new_page(load_document(str(p)), FakeDialogs(), settings)
    try:
        win.show()
        activate_window(win)
        wrap_word = win.editor.WrapMode.WrapWord
        assert win.editor.wrapMode() == wrap_word and win.act_wrap.isChecked()
        assert win.act_wrap in win.view_menu.actions() and win.act_wrap in win.settings_menu.actions()
        QTest.keyClick(win.editor, Qt.Key.Key_Z, Qt.KeyboardModifier.AltModifier)
        assert win.editor.wrapMode() == win.editor.WrapMode.WrapNone
        assert settings.value("editor/word_wrap") == "false"
        assert win.editor.text() == PROSE                  # Alt+Z typed nothing
    finally:
        win.mark_clean()
        win.close()
    again = new_page(load_document(str(p)), FakeDialogs(), ini(tmp_path))
    try:
        assert not again.act_wrap.isChecked() and again.editor.wrapMode() == again.editor.WrapMode.WrapNone
    finally:
        again.mark_clean()
        again.close()
