"""The F3 viewer in its modes: a picture, a binary file as hex, Markdown rendered; chosen by content, switchable, safe."""
import os
import struct
import time

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt, QUrl  # noqa: E402
from PyQt6.QtGui import QGuiApplication, QImage  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from dossier.core import markdownsafe  # noqa: E402
from dossier.gui.viewer import TextViewerWindow  # noqa: E402
from tests.test_gui_commander import pump, world  # noqa: E402,F401
from tests.test_viewer import app, settle  # noqa: E402,F401
from tests.test_viewmodes import sample_block, tiff  # noqa: E402
from tests.helpers import settle  # noqa: E402


def wait(until, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        QApplication.processEvents()
        if until():
            return
        time.sleep(0.005)
    raise AssertionError("timed out")


def picture(path, w=40, h=20, fmt="PNG"):
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(0x3366CC)
    assert img.save(str(path), fmt)
    return str(path)


def photo_with_exif(path, w=40, h=20, orientation=6):
    """A JPEG whose EXIF says it was taken with the camera turned (orientation 6: a quarter turn right)."""
    plain = picture(path, w, h, "JPG")
    data = open(plain, "rb").read()
    block = tiff([(0x010F, 2, ["Canon"]), (0x0110, 2, ["EOS R6"]), (0x0112, 3, [orientation])],
                 [(0x829A, 5, [(1, 250)]), (0x8827, 3, [400])])
    payload = b"Exif\x00\x00" + block
    open(plain, "wb").write(data[:2] + b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload + data[2:])
    return plain


@pytest.fixture
def viewer(app):
    made = []

    def make(paths, index=0):
        win = TextViewerWindow([str(p) for p in paths], index)
        win.show()
        made.append(win)
        return win
    yield make
    for w in made:
        w.close()


# pictures -------------------------------------------------------------------------------------------------------------------------
def test_a_picture_opens_as_an_image_fitted_to_the_window_with_hex_as_the_other_view(viewer, tmp_path):
    win = viewer([picture(tmp_path / "a.png", 400, 300)])
    assert win.mode == "image" and win.stack.currentWidget() is win.image_page
    wait(lambda: win.image_page.view.has_image())
    assert win.image_page.view.image_size() == (400, 300) and "400 x 300" in win.position.text()
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["Image", "Hex"]
    view = win.image_page.view
    win.resize(300, 300)
    QApplication.processEvents()
    assert view.zoom < 1.0                                         # a big picture is fitted into a small window
    view.actual_size()
    assert view.zoom == 1.0
    view.zoom_by(2.0)
    assert abs(view.zoom - 2.0) < 1e-6 and "200%" in (win._update_status() or win.position.text())
    view.fit()
    assert view.zoom < 1.0


def test_a_small_picture_is_never_enlarged_by_fit_and_turning_swaps_its_sides(viewer, tmp_path):
    win = viewer([picture(tmp_path / "s.png", 40, 20)])
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    view.fit()
    assert view.zoom == 1.0
    assert (view._item.boundingRect().width(), view._item.boundingRect().height()) == (40, 20)
    view.turn(1)
    assert (view._item.boundingRect().width(), view._item.boundingRect().height()) == (20, 40)
    view.turn(-1)
    assert view._item.boundingRect().width() == 40
    view.toggle_fit()
    assert view.zoom == 1.0


def test_a_photo_is_turned_upright_by_its_exif_and_the_info_panel_shows_the_exif(viewer, tmp_path):
    win = viewer([photo_with_exif(tmp_path / "p.jpg", 40, 20, 6)])
    wait(lambda: win.image_page.view.has_image())
    assert win.image_page.view.image_size() == (20, 40)           # stored 40 x 20, taken with the camera turned
    win.image_info.setChecked(True)
    assert not win.image_page.info.isHidden()
    texts = []
    tree = win.image_page.info

    def walk(item):
        texts.append(" ".join(item.text(i) for i in range(2)))
        for k in range(item.childCount()):
            walk(item.child(k))
    for i in range(tree.topLevelItemCount()):
        walk(tree.topLevelItem(i))
    joined = "\n".join(texts)
    assert "Canon EOS R6" in joined and "1/250 s" in joined and "ISO 400" in joined and "20 x 40 pixels" in joined
    win.image_info.setChecked(False)
    assert win.image_page.info.isHidden()


def test_a_picture_without_exif_says_so_and_a_picture_that_cannot_be_decoded_offers_hex(viewer, tmp_path):
    win = viewer([picture(tmp_path / "plain.png")])
    wait(lambda: win.image_page.view.has_image())
    win.image_info.setChecked(True)
    assert "no EXIF block" in str([win.image_page.info.topLevelItem(i).child(0).text(1) for i in range(win.image_page.info.topLevelItemCount())])
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)
    bad = viewer([broken])
    wait(lambda: "cannot be decoded" in bad.status.text())
    bad.mode_box.setCurrentIndex(bad.mode_box.findData("hex"))
    assert bad.mode == "hex" and bad.hexfile is not None


def test_the_content_decides_not_the_name(viewer, tmp_path):
    odd = tmp_path / "photo.dat"
    odd.write_bytes(open(picture(tmp_path / "tmp.png"), "rb").read())
    assert viewer([odd]).mode == "image"
    text = tmp_path / "fake.jpg"
    text.write_text("this is only text\n")
    win = viewer([text])
    settle(win)
    assert win.mode == "text"


def test_next_and_previous_step_between_files_of_different_kinds(viewer, tmp_path):
    a, b = picture(tmp_path / "a.png"), tmp_path / "b.txt"
    b.write_text("hello\n")
    win = viewer([a, b])
    wait(lambda: win.image_page.view.has_image())
    win.step(1)
    settle(win)
    assert win.mode == "text" and win.stack.currentWidget() is win.view and win.image_page.view.has_image() is False
    win.step(1)
    assert win.mode == "image"


# hex ------------------------------------------------------------------------------------------------------------------------------
def make_bin(tmp_path, n=1000):
    p = tmp_path / "data.bin"
    p.write_bytes(bytes(i % 256 for i in range(n)))
    return p


def test_a_binary_file_opens_as_hex_and_the_cursor_selection_and_copy_work(viewer, tmp_path):
    win = viewer([make_bin(tmp_path)])
    assert win.mode == "hex" and win.hexfile.size == 1000 and win.stack.currentWidget() is win.hex
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["Hex", "Text"]
    hexv = win.hex
    assert hexv.cursor == 0 and "Offset 0x0" in win.position.text() and "8-bit 0" in win.status.text()
    QTest.keyClick(hexv, Qt.Key.Key_Right)
    QTest.keyClick(hexv, Qt.Key.Key_Down)
    assert hexv.cursor == 17
    QTest.keyClick(hexv, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    QTest.keyClick(hexv, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    assert hexv.selection() == (17, 3) and "3 bytes selected" in win.position.text()
    hexv.copy_hex()
    assert QGuiApplication.clipboard().text() == "11 12 13"
    hexv.copy_text()
    assert QGuiApplication.clipboard().text() == "..."
    QTest.keyClick(hexv, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
    assert hexv.cursor == 999
    QTest.keyClick(hexv, Qt.Key.Key_Home, Qt.KeyboardModifier.ControlModifier)
    assert hexv.cursor == 0
    QTest.keyClick(hexv, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    assert hexv.selection() == (0, 1000)


def test_clicking_a_byte_in_the_hex_or_the_text_column_puts_the_cursor_on_it(viewer, tmp_path):
    win = viewer([make_bin(tmp_path)])
    hexv = win.hex
    win.resize(900, 500)
    QApplication.processEvents()
    from PyQt6.QtCore import QPoint
    y = hexv.lh * 2 + 3                                            # the third row: offsets 0x20 to 0x2F
    QTest.mouseClick(hexv.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(hexv._byte_x(5) + 2, y))
    assert hexv.cursor == 32 + 5
    QTest.mouseClick(hexv.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(hexv._byte_x(12) + 2, y))
    assert hexv.cursor == 32 + 12                                  # past the gap in the middle
    QTest.mouseClick(hexv.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(hexv._text_x() + 3 * hexv.cw + 1, y))
    assert hexv.cursor == 32 + 3


def test_the_hex_find_looks_for_text_or_bytes_forward_and_back_and_goto_jumps(viewer, tmp_path):
    p = tmp_path / "f.bin"
    p.write_bytes(b"\x00" * 100 + b"Needle" + b"\x00" * 100 + b"needle" + b"\x00" * 10)
    win = viewer([p])
    def searched():
        wait(lambda: win._job is not None and win._job.state.name in ("DONE", "CANCELLED", "FAILED") and win.status.text() != "Searching...")

    win.find_edit.setText("needle")
    win.find(forward=True)
    searched()
    assert win.hex.match == (100, 6) and "0x64" in win.status.text()            # case is ignored unless asked for
    win.find(forward=True)
    searched()
    assert win.hex.match == (206, 6)
    win.case.setChecked(True)
    win.find(forward=False)                                                     # exact case: only the lower-case one counts
    searched()
    assert win.hex.match == (206, 6) and "0xCE" in win.status.text()
    win.case.setChecked(False)
    win.hex_find_kind.setCurrentIndex(1)
    win.find_edit.setText("4E 65 65")                                           # bytes are always exact: the capital N
    win.find(forward=True)
    searched()
    assert "Found at offset 0x64" in win.status.text()
    win.find_edit.setText("zz")
    win.find(forward=True)
    assert "pairs of digits" in win.status.text()
    win.hex.goto(150)
    assert win.hex.cursor == 150
    win.hex.goto(10_000)                                            # past the end: the last byte
    assert win.hex.cursor == win.hexfile.size - 1


def test_a_text_file_can_be_seen_as_hex_and_back(viewer, tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes(b"ABC\n")
    win = viewer([p])
    settle(win)
    assert win.mode == "text"
    win.mode_box.setCurrentIndex(win.mode_box.findData("hex"))
    assert win.mode == "hex" and win.hexfile.read(0, 4) == b"ABC\n"
    win.mode_box.setCurrentIndex(win.mode_box.findData("text"))
    settle(win)
    assert win.mode == "text" and win.hexfile is None


# Markdown -------------------------------------------------------------------------------------------------------------------------
def md(tmp_path, text, name="doc.md"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_a_markdown_file_is_rendered_with_its_source_one_choice_away(viewer, tmp_path):
    win = viewer([md(tmp_path, "# Title\n\nSome **bold** text.\n\n- one\n- two\n")])
    assert win.mode == "markdown" and win.stack.currentWidget() is win.markdown
    plain = win.markdown.toPlainText()
    assert "Title" in plain and "bold" in plain and "#" not in plain and "**" not in plain
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["Markdown", "Text", "Hex"]
    win.mode_box.setCurrentIndex(win.mode_box.findData("text"))
    settle(win)
    assert win.mode == "text" and win.view.total == 6


def test_raw_html_in_markdown_is_shown_as_text_and_never_run(viewer, tmp_path):
    win = viewer([md(tmp_path, "# T\n\n<script>alert(1)</script> and <b>bold</b>\n\n`<i>code</i>`\n")])
    plain = win.markdown.toPlainText()
    assert "<script>alert(1)</script>" in plain and "<b>bold</b>" in plain and "<i>code</i>" in plain
    assert "<script" not in win.markdown.toHtml().replace("&lt;script", "")


def test_links_open_only_the_web_mail_and_files_on_this_computer(viewer, tmp_path, monkeypatch):
    other = md(tmp_path, "# Other\n", "other.md")
    win = viewer([md(tmp_path, "[x](a)\n")])
    opened = []
    monkeypatch.setattr("dossier.gui.markdown_view.QDesktopServices.openUrl", lambda url: opened.append(url.toString()) or True)
    win.markdown._clicked(QUrl("https://example.com/page"))
    win.markdown._clicked(QUrl("mailto:me@example.com"))
    assert opened == ["https://example.com/page", "mailto:me@example.com"]
    win.markdown._clicked(QUrl("javascript:alert(1)"))
    assert "not opened" in win.status.text() and len(opened) == 2
    win.markdown._clicked(QUrl("ftp://host/file"))
    assert len(opened) == 2
    win.markdown._clicked(QUrl("other.md"))                         # a file beside this one: shown next, in this window
    wait(lambda: win.paths[-1] == str(other) or str(other) in win.paths)
    assert win.paths[win.index] == str(other) and "Other" in win.markdown.toPlainText()
    win.step(-1)
    assert win.paths[win.index].endswith("doc.md")
    win.markdown._clicked(QUrl("missing-file.md"))
    assert "No such file" in win.status.text()


def test_a_word_document_shows_its_text_and_a_damaged_one_points_to_hex(viewer, tmp_path):
    import os
    import shutil
    word = str(tmp_path / "1910.doc")
    shutil.copy(os.path.join(os.path.dirname(__file__), "data", "word97.doc"), word)
    win = viewer([word])
    wait(lambda: "Word 97 document" in win.status.text())
    assert win.mode == "document" and win.stack.currentWidget() is win.markdown
    assert win.markdown.toPlainText().startswith("Vrakkart 1910")
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["Document", "Hex"]
    assert not win.floating.buttons["edit"].isVisibleTo(win) and win.floating.buttons["find"].isVisibleTo(win)
    win.find_edit.setText("blåbær")
    win.find(forward=True)
    assert win.markdown.textCursor().selectedText() == "Blåbær"
    win._edit(False)
    assert "not edited as text" in win.status.text()
    damaged = tmp_path / "bad.doc"
    damaged.write_bytes(open(word, "rb").read()[:3000])
    bad = viewer([str(damaged)])
    wait(lambda: "Hex shows" in bad.status.text())
    assert bad.mode == "document" and "damaged" in bad.status.text()


def test_a_document_that_is_slow_to_draw_is_shown_plain_and_says_when_it_is_cut(viewer, tmp_path, monkeypatch):
    from tests.test_officedoc import make_docx, para
    word = viewer([make_docx(tmp_path / "word.docx", para("a" * 5000))])        # Qt's time grows with the square of a word's length
    wait(lambda: "Word document" in word.status.text())
    assert [len(line) for line in word.markdown.toPlainText().split("\n")] == [2000, 2000, 1000]
    assert "first part" not in word.status.text()
    form = "<w:tbl>" + ("<w:tr>" + "<w:tc><w:p/></w:tc>" * 3 + "</w:tr>") * 3000 + "</w:tbl>"
    table = viewer([make_docx(tmp_path / "table.docx", para("The form") + form)])
    wait(lambda: "Word document" in table.status.text())
    assert "The form" in table.markdown.toPlainText() and "<table" not in table.markdown.toHtml()
    monkeypatch.setattr(markdownsafe, "MAX_PLAIN", 2000)
    long = viewer([make_docx(tmp_path / "long.docx", para("b" * 5000))])
    wait(lambda: "this is the first part" in long.status.text())
    assert long.markdown.toPlainText().strip() == "b" * 2000


def test_an_excel_workbook_shows_its_values_in_a_grid_with_a_tab_per_sheet(viewer, tmp_path):
    import os
    import shutil
    book = str(tmp_path / "vrak.xls")
    shutil.copy(os.path.join(os.path.dirname(__file__), "data", "book.xls"), book)
    win = viewer([book])
    wait(lambda: "Excel 97 workbook" in win.status.text())
    page = win.sheet_page
    assert win.mode == "sheet" and win.stack.currentWidget() is page
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["Spreadsheet", "Hex"]
    assert [page.tabs.tabText(i) for i in range(page.tabs.count())] == ["Vrak", "Andre (hidden)"]
    assert page.model.headerData(2, Qt.Orientation.Horizontal) == "C" and page.model.headerData(1, Qt.Orientation.Vertical) == "2"
    assert page.model.data(page.model.index(1, 2)) == "1910-03-14"
    assert win.position.text().startswith("A1") and "6 rows x 7 columns" in win.position.text()
    assert win.position.width() >= win.position.sizeHint().width()          # the bar grew to fit the readout
    win.find_edit.setText("blåbær")
    win.find(forward=True)
    assert win.status.text() == "Found" and page.table.currentIndex().row() == 2 and win.position.text().startswith("A3")
    win.find(forward=True)
    assert win.status.text() == "Found" and page.table.currentIndex().row() == 3        # A4 holds it too
    win.find(forward=True)
    assert win.status.text() == "Found after wrapping around"
    win.find_edit.setText("nowhere")
    win.find(forward=True)
    assert win.status.text() == "Not found: nowhere"
    page.table.selectionModel().clearSelection()
    sel = page.table.selectionModel()
    from PyQt6.QtCore import QItemSelection, QItemSelectionModel
    sel.select(QItemSelection(page.model.index(0, 0), page.model.index(1, 2)), QItemSelectionModel.SelectionFlag.ClearAndSelect)
    QApplication.clipboard().clear()
    page.table.setFocus()
    QTest.keyClick(page.table, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
    assert QApplication.clipboard().text() == "Ship\tYear\tLost\nHaabet\t1910\t1910-03-14"
    assert win.status.text() == "Copied 6 cells"
    page.tabs.setCurrentIndex(1)
    assert page.model.data(page.model.index(0, 0)) == "second sheet" and "1 rows x 1 columns" in win.position.text()
    win._edit(False)
    assert "not edited as text" in win.status.text()
    damaged = tmp_path / "bad.xls"
    damaged.write_bytes(open(book, "rb").read()[:3000])
    bad = viewer([str(damaged)])
    wait(lambda: "Hex shows" in bad.status.text())
    assert bad.mode == "sheet" and bad.sheet_page.model.rowCount() == 0


def test_an_epub_shows_one_chapter_at_a_time_with_steps_and_a_chapter_menu(viewer, tmp_path):
    from tests.test_readers import make_epub
    win = viewer([make_epub(tmp_path / "book.epub")])
    wait(lambda: "EPUB book" in win.status.text())
    assert win.mode == "document" and "2 chapters" in win.status.text()
    assert win.markdown.toPlainText().startswith("One") and win.position.text() == "Chapter 1 of 2"
    assert win.floating.buttons["chap_next"].isVisibleTo(win) and win.position.isVisibleTo(win)
    win.step_chapter(1)
    assert win.markdown.toPlainText().startswith("Two") and win.position.text() == "Chapter 2 of 2"
    assert win.status.text() == "The Sea"
    win.step_chapter(1)                                                  # stays on the last one
    assert win.position.text() == "Chapter 2 of 2"
    menu = win._settings_menu()
    chapters = next(a.menu() for a in menu.actions() if a.text() == "Chapter")
    assert [a.text() for a in chapters.actions()] == ["1. The Wreck", "2. The Sea"]
    chapters.actions()[0].trigger()
    assert win.markdown.toPlainText().startswith("One")
    word = viewer([os.path.join(os.path.dirname(__file__), "data", "word97.doc")])   # one text: no chapter buttons
    wait(lambda: "Word 97 document" in word.status.text())
    assert not word.floating.buttons["chap_next"].isVisibleTo(word) and not word.position.isVisibleTo(word)


def test_a_pdf_shows_its_pages_with_zoom_and_find(viewer, tmp_path):
    pdf = os.path.join(os.path.dirname(__file__), "data", "two-pages.pdf")
    win = viewer([pdf])
    assert win.mode == "pdf" and win.stack.currentWidget() is win.pdf_page
    assert "2 pages" in win.status.text() and win.position.text().startswith("Page 1 of 2")
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["PDF", "Hex"]
    assert win.floating.buttons["in"].isVisibleTo(win) and not win.floating.buttons["edit"].isVisibleTo(win)
    win._zoom("actual_size")
    assert win.position.text().endswith("100%")
    win._zoom("zoom_by", 1.25)
    assert win.position.text().endswith("125%")
    win.find_edit.setText("needle")
    win.find(forward=True)
    wait(lambda: win.status.text() == "Found")
    assert win.pdf_page.view.pageNavigator().currentPage() == 1 and win.position.text().startswith("Page 2 of 2")
    win.find_edit.setText("nowhere at all")
    win.find(forward=True)
    wait(lambda: win.status.text().startswith("Not found"), timeout=8)
    locked = tmp_path / "bad.pdf"
    locked.write_bytes(b"%PDF-1.7\n" + b"\x00" * 200)
    bad = viewer([str(locked)])
    assert bad.mode == "pdf" and "Hex shows" in bad.status.text()


def test_the_info_panel_shows_a_documents_own_facts_and_follows_the_mode(viewer, tmp_path):
    import zipfile
    path = tmp_path / "a.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", "<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'>"
                   "<w:body><w:p><w:r><w:t>Hello</w:t></w:r></w:p></w:body></w:document>")
        z.writestr("docProps/core.xml", '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/'
                   'core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>Ola Nordmann</dc:creator>'
                   "</cp:coreProperties>")
    win = viewer([str(path)])
    wait(lambda: "Word document" in win.status.text())
    assert win.floating.buttons["info"].isVisibleTo(win) and not win.doc_info.isVisibleTo(win)
    win._toggle_info()                                                    # I
    assert win.doc_info.isVisibleTo(win)
    tree = {win.doc_info.topLevelItem(i).text(0): {win.doc_info.topLevelItem(i).child(j).text(0):
                                                   win.doc_info.topLevelItem(i).child(j).text(1)
                                                   for j in range(win.doc_info.topLevelItem(i).childCount())}
            for i in range(win.doc_info.topLevelItem(0).treeWidget().topLevelItemCount())}
    assert tree["File"]["Name"] == "a.docx" and tree["Document"]["Author"] == "Ola Nordmann"
    win.enter_mode("hex")                                                 # not a mode with a panel: it goes away
    assert not win.doc_info.isVisibleTo(win)
    win.enter_mode("document")
    wait(lambda: win.doc_info.isVisibleTo(win))                           # and comes back: the switch stayed on


def test_a_csv_opens_in_the_grid_with_its_source_one_choice_away(viewer, tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("Ship;Year\nHaabet;1910\n", encoding="utf-8")
    win = viewer([str(path)])
    wait(lambda: "CSV file" in win.status.text())
    assert win.sheet_page.model.data(win.sheet_page.model.index(1, 1)) == "1910"
    assert [win.mode_box.itemText(i) for i in range(win.mode_box.count())] == ["Spreadsheet", "Text", "Hex"]
    assert "Enter" not in win.status.text()                              # a CSV stays in the viewer on Enter


def test_a_big_markdown_file_is_shown_as_text_and_find_works_in_the_rendered_view(viewer, tmp_path):
    big = md(tmp_path, "word " * 60000, "big.md")
    win = viewer([big])
    settle(win)
    assert win.mode == "text" and "too big to render" in win.status.text()
    for name, text in (("list.md", "- a\n" * 30_000), ("table.md", "a|b\n-|-\n" + "a|b\n" * 30_000), ("word.md", "a" * 200_000)):
        slow = viewer([md(tmp_path, text, name)])                        # over 20 seconds with the whole program frozen before
        settle(slow)
        assert slow.mode == "text" and "Too much to render" in slow.status.text()
    small = viewer([md(tmp_path, "# Head\n\nfind the Needle here\n\nanother needle\n", "s.md")])
    small.find_edit.setText("needle")
    small.find(forward=True)
    assert small.markdown.textCursor().selectedText().lower() == "needle" and small.status.text() == "Found"
    small.find(forward=True)
    small.find(forward=True)
    assert "wrapping" in small.status.text()


# the window opens a picture with its folder ---------------------------------------------------------------------------------------
def test_f3_on_one_picture_steps_through_the_pictures_of_its_folder(world, tmp_path):
    win, d, left, right, tmp = world
    for n in ("img10.png", "img2.png", "img1.png"):
        picture(left / n)
    (left / "notes.txt").write_text("x")
    win.left.refresh()
    pump(win, lambda: win.left.model.entry_count() >= 5)
    win.left.table.setCurrentIndex(win.left.model.index(win.left.model.row_of("img2.png"), 0))
    win.view_file()
    settle(win)
    viewer = win.viewers[0]
    assert [p.rsplit("\\", 1)[-1].rsplit("/", 1)[-1] for p in viewer.paths] == ["img1.png", "img2.png", "img10.png"]
    assert viewer.index == 1 and viewer.mode == "image"
    viewer.close()


# the wheel -------------------------------------------------------------------------------------------------------------------------------
def wheel(view, delta, mods=Qt.KeyboardModifier.NoModifier):
    from PyQt6.QtCore import QPoint, QPointF
    from PyQt6.QtGui import QWheelEvent
    pos = QPointF(10, 10)
    ev = QWheelEvent(pos, view.viewport().mapToGlobal(pos), QPoint(0, 0), QPoint(0, delta), Qt.MouseButton.NoButton, mods,
                     Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(view.viewport(), ev)
    QApplication.processEvents()


def test_the_wheel_steps_to_the_next_and_previous_picture_and_ctrl_wheel_still_zooms(viewer, tmp_path):
    paths = [picture(tmp_path / f"p{n}.png", 40 + n, 20) for n in range(3)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    assert win.index == 0
    wheel(view, -120)                                    # one notch down: the next picture
    wait(lambda: win.index == 1 and view.has_image())
    wheel(view, -120)
    wait(lambda: win.index == 2 and view.has_image())
    wheel(view, 120)                                     # up: back
    wait(lambda: win.index == 1 and view.has_image())
    before = view.zoom
    wheel(view, 120, Qt.KeyboardModifier.ControlModifier)
    assert win.index == 1 and view.zoom > before        # Ctrl+wheel zooms and does not step


def test_the_arrows_page_keys_space_and_backspace_step_through_the_pictures(viewer, tmp_path):
    paths = [picture(tmp_path / f"k{n}.png") for n in range(3)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    for key, index in ((Qt.Key.Key_Right, 1), (Qt.Key.Key_Space, 2), (Qt.Key.Key_Left, 1), (Qt.Key.Key_Backspace, 0),
                       (Qt.Key.Key_PageDown, 1), (Qt.Key.Key_PageUp, 0)):
        QTest.keyClick(view, key)
        wait(lambda: win.index == index and view.has_image())


def test_the_arrows_scroll_a_zoomed_picture_before_they_step(viewer, tmp_path):
    paths = [picture(tmp_path / f"z{n}.png", 800, 600) for n in range(2)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    view.actual_size()
    view.zoom_by(4)
    QTest.keyClick(view, Qt.Key.Key_Right)
    assert win.index == 0                                # it scrolls instead
    QTest.keyClick(view, Qt.Key.Key_0)                   # fitted again: the arrow steps
    QTest.keyClick(view, Qt.Key.Key_Right)
    wait(lambda: win.index == 1)


def test_small_touchpad_steps_add_up_to_one_picture(viewer, tmp_path):
    paths = [picture(tmp_path / f"q{n}.png") for n in range(2)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    for _ in range(3):
        wheel(view, -30)
    assert win.index == 0                                # 90 so far: not yet a notch
    wheel(view, -30)
    wait(lambda: win.index == 1)


# the setting ----------------------------------------------------------------------------------------------------------------------------
def test_the_wheel_table_falls_back_to_the_defaults_for_anything_unknown():
    from dossier.core import wheel
    assert wheel.clean(None) == wheel.DEFAULTS
    assert wheel.clean({"plain": "zoom", "ctrl": "bogus"}) == {"plain": "zoom", "ctrl": "zoom", "shift": "scroll"}
    assert wheel.key_for(True, True) == "ctrl" and wheel.key_for(False, True) == "shift" and wheel.key_for(False, False) == "plain"


def test_the_viewer_does_what_the_table_says(viewer, tmp_path):
    paths = [picture(tmp_path / f"w{n}.png", 400, 300) for n in range(2)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    win.set_wheel_map({"plain": "zoom", "ctrl": "step", "shift": "none"})
    before = view.zoom
    wheel(view, 120)
    assert win.index == 0 and view.zoom > before                          # plain wheel zooms now
    wheel(view, -120, Qt.KeyboardModifier.ControlModifier)
    wait(lambda: win.index == 1 and view.has_image())                     # Ctrl+wheel steps
    zoom = view.zoom
    wheel(view, 120, Qt.KeyboardModifier.ShiftModifier)
    assert win.index == 1 and view.zoom == zoom                           # nothing


def test_scrolling_actions_move_the_bars_of_a_zoomed_picture(viewer, tmp_path):
    win = viewer([picture(tmp_path / "big.png", 800, 600)])
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    view.actual_size()
    view.zoom_by(4)
    win.set_wheel_map({"plain": "scroll", "ctrl": "scroll_sideways", "shift": "none"})
    vbar, hbar = view.verticalScrollBar(), view.horizontalScrollBar()
    vbar.setValue(vbar.maximum() // 2)
    hbar.setValue(hbar.maximum() // 2)
    v0, h0 = vbar.value(), hbar.value()
    wheel(view, -120)
    assert vbar.value() > v0 and abs(hbar.value() - h0) < 20          # (the view recentres a few pixels sideways)
    wheel(view, -120, Qt.KeyboardModifier.ControlModifier)
    assert hbar.value() > h0


def test_the_wheel_dialog_keeps_the_choices_and_open_viewers_follow(world, tmp_path, monkeypatch):
    from dossier.gui.wheel_settings import WheelDialog
    win, _d, left, _r, _t = world
    picture(left / "a.png")
    picture(left / "b.png")
    win.left.refresh()
    pump(win, lambda: win.left.model.row_of("a.png") >= 0)
    win.left.table.setCurrentIndex(win.left.model.index(win.left.model.row_of("a.png"), 0))
    win.view_file()
    settle(win)
    wait(lambda: win.viewers and win.viewers[0].image_page.view.has_image())
    assert win.wheel_map() == {"plain": "scroll_step", "ctrl": "zoom", "shift": "scroll"}
    assert win.viewers[0].image_page.view.wheel_map == win.wheel_map()

    def choose(self, dlg):
        dlg.boxes["plain"].setCurrentIndex(dlg.boxes["plain"].findData("zoom"))
        dlg.boxes["ctrl"].setCurrentIndex(dlg.boxes["ctrl"].findData("step"))
        return True
    monkeypatch.setattr(type(win), "_run_wheel_dialog", choose)
    win.open_wheel_settings()
    assert win.wheel_map() == {"plain": "zoom", "ctrl": "step", "shift": "scroll"}
    assert win.viewers[0].image_page.view.wheel_map["plain"] == "zoom"
    dlg = WheelDialog(win, win.wheel_map())
    dlg.defaults.click()
    assert dlg.values() == {"plain": "scroll_step", "ctrl": "zoom", "shift": "scroll"}


def test_the_default_wheel_scrolls_a_zoomed_picture_and_steps_at_its_end(viewer, tmp_path, monkeypatch):
    from dossier.gui import image_view
    monkeypatch.setattr(image_view, "SETTLE", 0.0)
    paths = [picture(tmp_path / f"s{n}.png", 800, 600) for n in range(2)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    wheel(view, -120)                                    # the picture fits the window: the first notch steps at once
    wait(lambda: win.index == 1 and view.has_image())
    wheel(view, 120)
    wait(lambda: win.index == 0 and view.has_image())
    view.actual_size()
    view.zoom_by(4)
    bar = view.verticalScrollBar()
    assert bar.maximum() > bar.minimum()
    bar.setValue(bar.minimum())
    wheel(view, -120)                                    # zoomed: it scrolls down, and stays on this picture
    assert bar.value() > bar.minimum() and win.index == 0
    bar.setValue(bar.maximum())
    wheel(view, -120)                                    # at the bottom: the next picture
    wait(lambda: win.index == 1 and view.has_image())
    view.actual_size()
    view.zoom_by(4)
    bar.setValue(bar.minimum())
    wheel(view, 120)                                     # at the top, wheel up: the previous picture
    wait(lambda: win.index == 0 and view.has_image())


def test_a_spin_that_is_still_scrolling_does_not_jump_to_the_next_picture(viewer, tmp_path):
    paths = [picture(tmp_path / f"t{n}.png", 800, 600) for n in range(2)]
    win = viewer(paths)
    wait(lambda: win.image_page.view.has_image())
    view = win.image_page.view
    view.actual_size()
    view.zoom_by(4)
    bar = view.verticalScrollBar()
    bar.setValue(bar.maximum() - 50)
    wheel(view, -120)                                    # reaches the bottom, still scrolling
    wheel(view, -120)                                    # the same spin goes on: not a step yet
    assert win.index == 0


def shown(win):
    """The keys of the buttons in the bar that are shown."""
    return {k for k, b in win.floating.buttons.items() if b.isVisibleTo(win.floating.bar)}


def test_one_floating_bar_serves_every_kind_of_file_with_the_buttons_that_fit(viewer, tmp_path):
    a, b = picture(tmp_path / "a.png", 400, 300), picture(tmp_path / "b.png", 40, 20)
    (tmp_path / "n.txt").write_text("text" + chr(10))
    win = viewer([a, b, str(tmp_path / "n.txt")])
    bar = win.floating
    assert bar.enabled and bar.is_visible()
    assert shown(win) >= {"prev", "next", "out", "in", "fit", "actual", "left", "right", "info", "settings", "close"}
    assert not shown(win) & {"find", "goto", "edit"}                                      # a picture is not searched or edited
    wait(lambda: win.image_page.view.has_image())
    bar.buttons["next"].click()
    assert win.index == 1
    win.step(1)
    assert win.mode == "text" and bar.enabled
    assert shown(win) >= {"prev", "next", "find", "goto", "edit", "settings", "close"}
    assert not shown(win) & {"out", "in", "fit", "left", "right", "info"}
    win.step(-1)
    assert "out" in shown(win)


def test_the_old_toolbar_and_status_line_are_gone_and_the_pill_has_the_settings(viewer, tmp_path):
    win = viewer([picture(tmp_path / "a.png")])
    assert not hasattr(win, "toolbar") and win.statusBar().isHidden()
    wait(lambda: win.image_page.view.has_image())
    win.floating.buttons["info"].click()
    assert win.image_info.isChecked() and win.image_page.info.isVisibleTo(win.image_page)
    win.floating.buttons["info"].click()
    assert not win.image_info.isChecked()
    only = viewer([picture(tmp_path / "solo.png")])
    assert not only.floating.buttons["prev"].isVisibleTo(only.floating.bar)               # a single picture: nothing to step to


def test_the_settings_menu_offers_view_as_and_for_text_the_encoding_and_follow(viewer, tmp_path):
    p = tmp_path / "log.txt"
    p.write_text("one" + chr(10))
    win = viewer([str(p)])
    menu = win._settings_menu()
    names = [a.text() for a in menu.actions() if a.text()]
    assert names == ["View As", "Encoding", "Word Wrap" + chr(9) + "W", "Follow the End of the File"]
    view_as = next(a for a in menu.actions() if a.text() == "View As").menu()
    view_as.actions()[1].trigger()                                                        # the second way to see it: hex
    assert win.mode != "text"
    assert [a.text() for a in win._settings_menu().actions() if a.text()] == ["View As"]   # no encoding for hex


def test_find_is_a_strip_that_shows_on_request_and_esc_hides_it_before_closing(viewer, tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("hello needle" + chr(10))
    win = viewer([str(p)])
    assert not win.find_strip.isVisibleTo(win)
    win.floating.buttons["find"].click()
    assert win.find_strip.isVisibleTo(win)
    win._escape()
    assert not win.find_strip.isVisibleTo(win) and win.isVisible()


def test_f3_shows_the_slider_for_several_pictures_but_not_for_text(viewer, tmp_path):
    """Question 84A in F3: the strip above the bar is for pictures only, and only when there is more than one file."""
    from PyQt6.QtGui import QColor, QImage
    pics = []
    for n in ("a.png", "b.png", "c.png"):
        image = QImage(40, 30, QImage.Format.Format_RGB32)
        image.fill(QColor("#4f7a4a"))
        image.save(str(tmp_path / n))
        pics.append(str(tmp_path / n))
    win = viewer(pics)
    wait(lambda: win.mode == "image")
    win.floating.show_fully()
    assert not win.floating.slider.isHidden()
    texts = [str(tmp_path / "x.txt"), str(tmp_path / "y.txt")]
    for t in texts:
        open(t, "w", encoding="utf-8").write("hello")
    win2 = viewer(texts)
    wait(lambda: win2.mode == "text")
    win2.floating.show_fully()
    assert win2.floating.slider.isHidden()
