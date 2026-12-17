"""The Space map as a panel tab (the owner, 2026-12-10: "open in one of the panes, like a tab", "B, tab only shows the map"):
the map button, View > Space Map and right-click > Space Map open a tab whose list is replaced by the map; gdu reads on a
thread; a click on a folder's block goes into it (the panel's folder follows, so Back and the address work); Backspace goes
up; the Colour switch and its legend; Biggest Files in the other panel; the faster read through the administrator prompt;
and the offer of gdu when there is none. A fake gdu writes the list; no window is shown."""
import os
import time

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QMouseEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from dossier.core import spacemap  # noqa: E402
from dossier.gui import space_map  # noqa: E402
from tests.test_gui_commander import app, pump, world  # noqa: E402,F401
from tests.test_spacemap import MB, FakeGdu, dir_, file_, gdu_json, lump  # noqa: E402


def wait(until, timeout=8.0):
    end = time.time() + timeout
    while time.time() < end:
        QApplication.processEvents()
        if until():
            return
        time.sleep(0.005)
    raise AssertionError("timed out")


def tree(root):
    return dir_(root,
                dir_("Videos", file_("film.mp4", 40 * MB), dir_("Holiday", file_("beach.mkv", 9 * MB), file_("sea.mkv", 7 * MB))),
                dir_("Docs", file_("book.pdf", 6 * MB), lump(2 * MB, 40)),
                file_("big.iso", 20 * MB))


def make_folders(left):
    """The folders (and files) the fake gdu reports, on the disk, so the panel can go into them."""
    (left / "Videos" / "Holiday").mkdir(parents=True)
    (left / "Docs").mkdir()
    for rel, size in (("Videos/film.mp4", 4000), ("Videos/Holiday/beach.mkv", 3000), ("Videos/Holiday/sea.mkv", 2000),
                      ("Docs/book.pdf", 1000), ("big.iso", 5000)):
        (left / rel).write_bytes(b"x" * size)


@pytest.fixture
def mapped(world, monkeypatch):
    """A map tab on the left panel's folder, read by a fake gdu."""
    win, d, left, right, tmp = world
    make_folders(left)
    fake = FakeGdu(gdu_json(tree(str(left)), {"ianitor_source": "walk"}))
    exe = tmp / "gdu.exe"
    exe.write_bytes(b"MZ")
    monkeypatch.setattr(win, "find_gdu", lambda: str(exe))
    monkeypatch.setattr(win, "space_map_work_dir", lambda: str(tmp / "work"))
    monkeypatch.setattr(win, "_space_map_kwargs", lambda: {"popen": fake})
    monkeypatch.setattr(spacemap, "knows_lean", lambda exe: True)
    win.left.space_map_button.click()
    state = win.left.map_state()
    wait(lambda: state is not None and state.scan is not None and not state.reading)
    pump(win, lambda: win.left.is_map)
    return win, d, left, right, tmp, state, fake


def blocks(pane, depth=0):
    pane.map.resize(800, 600)
    pane.map.grab()                                          # paints, which lays out the blocks
    return [h[4] for h in pane.map.hits if h[2] == depth]


def click_block(pane, name, button=Qt.MouseButton.LeftButton, on_title=False):
    """Click a block: in its middle (where a big folder's own blocks are drawn), or on its name."""
    blocks(pane)
    hit = next(h for h in pane.map.hits if h[4] == name)
    at = hit[0].topLeft() + QPointF(8, 8) if on_title else hit[0].center()
    for kind in (QMouseEvent.Type.MouseButtonPress, QMouseEvent.Type.MouseButtonRelease):
        event = QMouseEvent(kind, QPointF(at), pane.map.mapToGlobal(QPointF(at)), button, button, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(pane.map, event)
    QApplication.processEvents()


def test_the_button_sits_with_flatten_and_folder_sizes(world):
    win, *_ = world
    group = [win.left.tool_group.layout().itemAt(i).widget() for i in range(win.left.tool_group.layout().count())]
    assert group == [win.left.sizes_button, win.left.flatten_button, win.left.space_map_button, win.left.refresh_button]
    assert "Space map" in win.left.space_map_button.toolTip()
    assert not win.left.space_map_button.icon().isNull()


def test_the_button_opens_a_map_tab_that_reads_the_folder_with_gdu(mapped):
    win, _d, left, _right, tmp, state, fake = mapped
    panel = win.left
    assert panel.tabs.count() == 2 and panel.tabs.tabText(panel.tabs.currentIndex()) == "Map: left"
    assert panel.stack.currentWidget() is panel.map_pane and panel.path == str(left)
    assert fake.calls[0][-1] == str(left) and "--ianitor" in fake.calls[0]
    assert blocks(panel.map_pane) == ["Videos", "big.iso", "Docs"]
    assert "Holiday" in blocks(panel.map_pane, 1)                 # the biggest blocks show their own folders
    status = panel.map_pane.status.text()
    assert "walking the folders" in status and "Nothing here changes the disk" in status
    assert os.listdir(tmp / "work") == []                          # gdu's list is removed once it is read
    panel.tabs.setCurrentIndex(0)                                  # the first tab is still a list
    pump(win, lambda: not panel.is_map)
    assert panel.stack.currentWidget() is panel.table


def test_no_command_reaches_the_hidden_list(mapped):
    win, _d, left, _right, *_ = mapped
    panel = win.left
    assert panel.is_map
    assert panel.targets() == [] and panel.current_entry() is None
    win.selection.add([str(left / "big.iso")])                    # even a marked file in the hidden list
    assert panel.targets() == []


def test_a_click_goes_into_the_folder_and_the_panel_follows(mapped):
    win, _d, left, *_ = mapped
    panel, pane = win.left, win.left.map_pane
    click_block(pane, "Videos")                                    # on its film.mp4, drawn inside: still Videos
    pump(win, lambda: panel.path == str(left / "Videos"))
    assert panel.is_map and pane.node().name == "Videos"
    assert panel.tabs.tabText(panel.tabs.currentIndex()) == "Map: Videos"
    click_block(pane, "Holiday")
    pump(win, lambda: panel.path == str(left / "Videos" / "Holiday"))
    QTest.keyClick(pane, Qt.Key.Key_Backspace)
    pump(win, lambda: panel.path == str(left / "Videos"))
    panel.history_back()                                           # Alt+Left: the panel's own history
    pump(win, lambda: panel.path == str(left / "Videos" / "Holiday"))
    assert pane.node().name == "Holiday"
    panel.set_folder(str(left))
    pump(win, lambda: panel.path == str(left))
    QTest.keyClick(pane, Qt.Key.Key_Backspace)                     # the top of the map: Backspace stays
    QApplication.processEvents()
    assert panel.path == str(left) and panel.is_map
    click_block(pane, "big.iso")                                   # a file is not a folder to go into
    QApplication.processEvents()
    assert panel.path == str(left)


def test_the_arrow_goes_up_and_above_the_top_the_tab_is_a_list_again(mapped):
    win, _d, left, *_ = mapped
    panel, pane = win.left, win.left.map_pane
    assert pane.up_button.x() < pane.colour_button.x() < pane.read_button.x()      # the arrow stands left, the buttons right of it
    click_block(pane, "Videos")
    pump(win, lambda: panel.path == str(left / "Videos"))
    pane.up_button.click()
    pump(win, lambda: panel.path == str(left))
    assert panel.is_map
    pane.up_button.click()                                                          # above the map's own top: the list's ".." row
    pump(win, lambda: panel.path == os.path.dirname(str(left)) and not panel.is_map)


def test_a_folder_outside_the_map_turns_the_tab_into_a_list(mapped):
    win, _d, _left, right, *_ = mapped
    panel = win.left
    panel.set_folder(str(right))
    pump(win, lambda: panel.path == str(right))
    assert not panel.is_map and panel.map_state() is None
    assert panel.tabs.tabText(panel.tabs.currentIndex()) == "right"


def test_the_colour_switch_and_its_legend(mapped):
    win, *_ = mapped
    pane = win.left.map_pane
    assert pane.colour_button.text() == "Colour: Folders" and not pane.legend.isVisibleTo(pane)
    pane.colour_button.click()
    assert pane.map.by_kind and pane.colour_button.text() == "Colour: Kinds of File"
    assert pane.legend.isVisibleTo(pane) and "Videos" in pane.legend.text()
    videos = next(n for n in pane.node().children if n.name == "Videos")
    assert pane.map.colour_of(videos, 0) == space_map.KIND_COLOURS["Videos"]


def test_a_big_box_lists_its_biggest_files_inside_itself(mapped, monkeypatch):
    """The owner, 2026-12-10: "you can right-click there and ask for the files to be listed. Only the biggest boxes have room
    for that. Do NOT mix the other pane into this"."""
    win, _d, left, right, *_ = mapped
    pane = win.left.map_pane
    right_tabs, right_path = win.right.tabs.count(), win.right.path
    menus = []
    monkeypatch.setattr(pane, "_popup", lambda menu, pos: menus.append(menu))
    click_block(pane, "Videos", Qt.MouseButton.RightButton, on_title=True)
    assert [a.text() for a in menus[-1].actions()] == ["Go Into", "List the Biggest Files Here"]
    menus[-1].actions()[1].trigger()
    assert str(left / "Videos") in win.left.map_state().listed
    assert blocks(pane, 1)[:3] == ["film.mp4", os.path.join("Holiday", "beach.mkv"), os.path.join("Holiday", "sea.mkv")]
    assert "Holiday" not in blocks(pane, 1)                       # the list in place of the box's folders
    click_block(pane, "film.mp4", Qt.MouseButton.RightButton)     # a listed file: the box's menu, no Go Into
    assert [a.text() for a in menus[-1].actions()] == ["Show the Folders Again"]
    menus[-1].actions()[0].trigger()
    assert not win.left.map_state().listed and "Holiday" in blocks(pane, 1)
    assert (win.right.tabs.count(), win.right.path) == (right_tabs, right_path)   # the other panel is never touched


def test_a_small_box_has_no_room_for_a_list(mapped, monkeypatch):
    win, *_ = mapped
    pane = win.left.map_pane
    menus = []
    monkeypatch.setattr(pane, "_popup", lambda menu, pos: menus.append(menu))
    pane.map.resize(200, 150)
    pane.map.grab()
    hit = next(h for h in pane.map.hits if h[4] == "Videos")
    at = hit[0].topLeft() + QPointF(8, 8)
    for kind in (QMouseEvent.Type.MouseButtonPress, QMouseEvent.Type.MouseButtonRelease):
        QApplication.sendEvent(pane.map, QMouseEvent(kind, at, pane.map.mapToGlobal(at), Qt.MouseButton.RightButton,
                                                     Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier))
    assert [a.text() for a in menus[-1].actions()] == ["Go Into"]


def test_read_faster_asks_for_administrator_and_reads_the_file_table(mapped, monkeypatch):
    win, _d, left, _right, _tmp, state, _fake = mapped
    pane = win.left.map_pane
    monkeypatch.setattr(space_map, "IS_WINDOWS", True)
    monkeypatch.setattr(space_map, "is_elevated", lambda: False)
    pane.refresh()
    assert pane.faster_button.isVisibleTo(pane)
    asked = []

    def start_elevated(argv, cancel):
        asked.append(argv)
        with open(argv[argv.index("-o") + 1], "w", encoding="utf-8") as f:
            f.write(gdu_json(tree(str(left)), {"ianitor_source": "mft"}))
        return 0
    monkeypatch.setattr(win, "_space_map_kwargs", lambda: {"start_elevated": start_elevated})
    first = state.scan
    pane.faster_button.click()
    wait(lambda: state.scan is not first and not state.reading)
    assert asked and "--ianitor" in asked[0]
    assert "file table" in pane.status.text()
    assert not pane.faster_button.isVisibleTo(pane)                 # read from the file table already


def test_a_refused_prompt_keeps_the_map(mapped, monkeypatch):
    win, _d, _left, _right, _tmp, state, _fake = mapped
    first = state.scan
    monkeypatch.setattr(win, "_space_map_kwargs", lambda: {"start_elevated": lambda argv, cancel: None})
    win.read_space_map(state, elevated=True)
    wait(lambda: not state.reading)
    assert state.scan is first and "answered No" in win.left.map_pane.status.text()


def test_closing_the_tab_stops_the_reading(mapped):
    win, _d, _left, _right, _tmp, state, _fake = mapped
    state.cancel = space_map.CancelToken()
    win.left.close_tab(win.left.tabs.currentIndex())
    assert state.cancel.cancelled


def test_a_map_tab_comes_back_after_a_restart_as_its_folder(mapped):
    win, _d, left, *_ = mapped
    assert win.left.tab_paths() == [str(left), str(left)]


def test_gdu_failing_is_said_in_the_tab(world, monkeypatch):
    win, _d, left, right, tmp = world
    monkeypatch.setattr(win, "find_gdu", lambda: "gdu.exe")
    monkeypatch.setattr(win, "space_map_work_dir", lambda: str(tmp / "work"))
    monkeypatch.setattr(win, "_space_map_kwargs", lambda: {"popen": FakeGdu("", code=1, err=b"access denied")})
    monkeypatch.setattr(spacemap, "knows_lean", lambda exe: False)
    win.space_map()
    state = win.left.map_state()
    wait(lambda: not state.reading and bool(state.failed))
    pump(win, lambda: win.left.is_map)
    assert "access denied" in win.left.map_pane.map.message and "could not read" in win.left.map_pane.status.text()


def test_no_gdu_offers_the_download_and_then_opens_the_map(world, monkeypatch):
    win, d, left, right, tmp = world
    monkeypatch.setattr(spacemap, "can_download", lambda: True)
    monkeypatch.setattr(win, "read_space_map", lambda state, elevated=False: None)
    fetched = []
    monkeypatch.setattr(win, "find_gdu", lambda: os.path.join(fetched[0], "gdu.exe") if fetched else "")
    d.confirm_answer = False
    win.space_map()
    assert d.confirms and "Download gdu.exe" in d.confirms[-1][1] and win.left.map_state() is None

    def download(dest, progress, cancel):
        fetched.append(dest)
        return os.path.join(dest, "gdu.exe")
    monkeypatch.setattr(spacemap, "download_gdu", download)
    d.confirm_answer = True
    win.space_map()
    wait(lambda: win.left.map_state() is not None)
    assert fetched[0] == win.space_map_tools_dir()
    assert os.path.dirname(win.space_map_tools_dir()) == os.path.dirname(win.settings.fileName())


def test_without_a_download_the_user_is_told_how_to_install_gdu(world, monkeypatch):
    win, d, *_ = world
    monkeypatch.setattr(win, "find_gdu", lambda: "")
    monkeypatch.setattr(spacemap, "can_download", lambda: False)
    win.space_map()
    assert "package manager" in d.infos[-1][1] and win.left.map_state() is None


def test_the_menus_offer_the_space_map(world):
    win, d, left, right, tmp = world
    view = next(a.menu() for a in win.menuBar().actions() if a.text().replace("&", "") == "View")
    assert "Space Map" in [a.text().split("\t")[0] for a in view.actions()]
    (left / "sub").mkdir()
    win.left.refresh()
    pump(win, lambda: "sub" in [win.left.model.entry_at(r).name for r in range(win.left.model.entry_count())])
    row = next(r for r in range(win.left.model.entry_count()) if win.left.model.entry_at(r).name == "sub")
    assert "Space Map" in [a.text().split("\t")[0] for a in win.build_context_menu(win.left, row).actions()]
    assert "Space Map" in [a.text().split("\t")[0] for a in win.build_context_menu(win.left, -1).actions()]


def test_the_right_click_maps_the_folder_it_was_on(world, monkeypatch):
    win, d, left, right, tmp = world
    (left / "sub").mkdir()
    win.left.refresh()
    pump(win, lambda: "sub" in [win.left.model.entry_at(r).name for r in range(win.left.model.entry_count())])
    row = next(r for r in range(win.left.model.entry_count()) if win.left.model.entry_at(r).name == "sub")
    monkeypatch.setattr(win, "find_gdu", lambda: "gdu.exe")
    monkeypatch.setattr(win, "read_space_map", lambda state, elevated=False: None)
    menu = win.build_context_menu(win.left, row)
    next(a for a in menu.actions() if a.text().split("\t")[0] == "Space Map").trigger()
    pump(win, lambda: win.left.map_state() is not None and win.left.path == str(left / "sub"))
    assert win.left.map_state().root == str(left / "sub")
