"""Dossier registers its own file types (questions 98-105): the document, spreadsheet and PDF groups, the default where nobody chose
(never over the user's own UserChoice), the .reg file for a build, ``dossier register`` / ``unregister``, and ``dossier view`` /
``dossier open`` for files that are not pictures. Against a fake registry, never the real one."""
import codecs
import json

import pytest

from dossier.core import file_associations as F
from tests.test_file_associations import EXE, FakeRegistry, classes

BS = chr(92)
PE_EXE = "X:" + BS + "Program Files" + BS + "Dossier" + BS + "dossier.exe"


# the groups -----------------------------------------------------------------------------------------------------------------------
def test_the_new_groups_open_the_viewer_on_its_own():
    for group in (F.DOCUMENTS, F.SHEETS, F.PDFS):
        assert group.verb == "view"
    assert F.groups_named([]) == list(F.GROUPS) and F.groups_named(["all"]) == list(F.GROUPS)
    assert F.groups_named(["pdf", "sheets", "pictures", "pdf"]) == [F.PDFS, F.SHEETS, F.PICTURES]
    with pytest.raises(ValueError):
        F.groups_named(["movies"])
    assert len({g.progid for g in F.GROUPS}) == len(F.GROUPS) == len(F.BY_KEY)


def test_ps1_and_inf_are_text_and_csv_defaults_to_the_notepad():
    assert ".ps1" in F.TEXTS.extensions and ".inf" in F.TEXTS.extensions                  # 100A
    assert ".csv" in F.TEXTS.extensions and ".csv" in F.SHEETS.extensions
    assert F.default_group(".csv") is F.TEXTS                                                 # 101A
    assert F.default_group(".xlsx") is F.SHEETS and F.default_group(".pdf") is F.PDFS and F.default_group(".exe") is None
    for unsafe in (".bat", ".cmd", ".reg", ".exe", ".db"):
        assert F.default_group(unsafe) is None


def test_turning_one_csv_group_off_keeps_the_type_supported_for_the_other():
    reg = FakeRegistry()
    F.enable(reg, F.TEXTS, EXE)
    F.enable(reg, F.SHEETS, EXE)
    F.disable(reg, F.SHEETS)
    supported = classes("Applications", "dossier.exe", "SupportedTypes")
    assert (supported, ".csv") in reg.values and (supported, ".xlsx") not in reg.values
    assert (classes(".csv", "OpenWithProgids"), "Dossier.Text") in reg.values
    assert (classes(".csv", "OpenWithProgids"), "Dossier.Sheet") not in reg.values
    F.disable(reg, F.TEXTS)
    assert reg.values == {}


# the default (104A) ------------------------------------------------------------------------------------------------------------------
def test_default_sets_the_extension_and_unregister_puts_the_old_one_back():
    reg = FakeRegistry()
    reg.set_value(classes(".txt"), "", "txtfile")
    reg.set_value(classes(".txt", "OpenWithProgids"), "txtfile", None)
    before = dict(reg.values)
    done = F.register(reg, [F.TEXTS], EXE, default=True)
    assert reg.values[(classes(".txt"), "")] == "Dossier.Text"
    assert reg.values[(classes(".txt"), F.PREVIOUS)] == "txtfile"
    assert reg.values[(classes(".md"), "")] == "Dossier.Text" and reg.values[(classes(".md"), F.PREVIOUS)] == ""
    assert F.is_default(reg, F.TEXTS) and done.theirs == []
    F.register(reg, [F.TEXTS], EXE, default=True)                                     # again: the kept value is not overwritten
    assert reg.values[(classes(".txt"), F.PREVIOUS)] == "txtfile"
    F.unregister(reg, [F.TEXTS])
    assert reg.values == before


def test_a_default_someone_else_set_since_is_left_alone():
    reg = FakeRegistry()
    F.register(reg, [F.PDFS], EXE, default=True)
    reg.set_value(classes(".pdf"), "", "AcroExch.Document")
    F.unregister(reg, [F.PDFS])
    assert reg.values == {(classes(".pdf"), ""): "AcroExch.Document"}


def test_the_users_own_choice_is_never_written_and_is_reported():
    reg = FakeRegistry()
    chosen = {".txt": "Applications" + BS + "notepad++.exe", ".md": "Dossier.Text"}
    done = F.register(reg, [F.TEXTS], EXE, default=True, user_choice=chosen.get)
    assert done.theirs == [(".txt", chosen[".txt"])]                                      # .md is already Dossier: nothing to say
    assert not any("UserChoice" in path for path, _n in reg.values)


def test_csv_gets_the_notepad_as_default_even_when_the_sheet_group_comes_first_on_the_line():
    reg = FakeRegistry()
    F.register(reg, [F.SHEETS, F.TEXTS], EXE, default=True)
    assert reg.values[(classes(".csv"), "")] == "Dossier.Text"
    assert reg.values[(classes(".xlsx"), "")] == "Dossier.Sheet"
    reg2 = FakeRegistry()
    F.register(reg2, [F.SHEETS], EXE, default=True)                                     # the notepad group is not asked for
    assert (classes(".csv"), "") not in reg2.values


def test_without_default_no_extension_default_is_written():
    reg = FakeRegistry()
    F.register(reg, list(F.GROUPS), EXE)
    assert not any(n in ("", F.PREVIOUS) and path.split(BS)[-1].startswith(".") for path, n in reg.values)


# the .reg file (102A) -----------------------------------------------------------------------------------------------------------------
def test_the_reg_file_writes_under_the_loaded_hive_and_escapes_paths(tmp_path):
    root = "HKEY_LOCAL_MACHINE" + BS + "IANITOR_ASSOC"
    reg = F.RegFile(root)
    F.register(reg, [F.TEXTS], PE_EXE, default=True, keep_previous=False)
    text = reg.text()
    crlf = chr(13) + chr(10)
    assert text.startswith("Windows Registry Editor Version 5.00" + crlf + crlf) and text.endswith(crlf)
    assert "[" + root + BS + "Classes" + BS + "Dossier.Text" + BS + "shell" + BS + "open" + BS + "command]" in text
    escaped = PE_EXE.replace(BS, BS + BS)
    assert '@="' + BS + '"' + escaped + BS + '" edit ' + BS + '"%1' + BS + '""' in text
    assert "[" + root + BS + "Classes" + BS + ".txt]" + crlf + '@="Dossier.Text"' in text
    assert '"Dossier.Text"=hex(0):' in text                                                  # OpenWithProgids, REG_NONE
    assert F.PREVIOUS not in text                                                             # a file cannot know the old value
    assert "SOFTWARE" not in text.split(crlf, 2)[2]
    out = tmp_path / "dossier.reg"
    reg.write(str(out))
    data = out.read_bytes()
    assert data.startswith(codecs.BOM_UTF16_LE) and data[2:].decode("utf-16-le") == text


def test_the_default_roots():
    assert F.RegFile(F.RegFile.MACHINE).full_key(classes(".pdf")) == "HKEY_LOCAL_MACHINE" + BS + "SOFTWARE" + BS + "Classes" + BS + ".pdf"
    assert F.RegFile(F.RegFile.USER + BS).full_key(classes(".pdf")) == "HKEY_CURRENT_USER" + BS + "Software" + BS + "Classes" + BS + ".pdf"


# the command line -----------------------------------------------------------------------------------------------------------------------
def run(argv, capsys):
    from redactor_common.cli import run as run_cli                      # as the program does: a mistake becomes a message and code 2
    from dossier.cli import main
    code = run_cli(main, list(argv))
    return code, capsys.readouterr()


def test_register_writes_a_reg_file_for_a_build(tmp_path, capsys):
    out = tmp_path / "assoc.reg"
    root = "HKEY_LOCAL_MACHINE" + BS + "IANITOR_ASSOC"
    code, printed = run(["register", "--machine", "--default", "--exe", PE_EXE, "--reg-file", str(out), "--root", root], capsys)
    assert code == 0, printed.err
    text = out.read_bytes()[2:].decode("utf-16-le")
    for group in F.GROUPS:
        assert "[" + root + BS + "Classes" + BS + group.progid + "]" in text
    assert "[" + root + BS + "Classes" + BS + ".docx]" + chr(13) + chr(10) + '@="Dossier.Document"' in text
    assert "Dossier Notepad (edit): the default for" in printed.out and "also offered for .csv" in printed.out


def test_register_json_and_picked_groups(tmp_path, capsys):
    out = tmp_path / "a.reg"
    code, printed = run(["register", "pdf", "--exe", PE_EXE, "--reg-file", str(out), "--json"], capsys)
    assert code == 0
    doc = json.loads(printed.out)
    assert doc["groups"] == ["pdf"] and doc["results"][0]["progid"] == "Dossier.PDF" and doc["default"] is False
    text = out.read_bytes()[2:].decode("utf-16-le")
    assert "HKEY_CURRENT_USER" + BS + "Software" + BS + "Classes" + BS + "Dossier.PDF" in text and "Dossier.Text" not in text


@pytest.mark.parametrize("argv, words", [
    (["register", "movies", "--exe", "x.exe", "--reg-file", "a.reg"], "no such group"),
    (["register", "--exe", "x.exe", "--root", "HKEY_LOCAL_MACHINE" + BS + "X"], "--root only"),
])
def test_register_mistakes_are_explained(argv, words, capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, printed = run(argv, capsys)
    assert code == 2 and words in printed.err


def test_from_source_the_exe_must_be_named(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, printed = run(["register", "--reg-file", "a.reg"], capsys)
    assert code == 2 and "--exe" in printed.err and not (tmp_path / "a.reg").exists()


def test_register_and_unregister_live_go_through_the_registry(monkeypatch, capsys):
    from dossier.cli import commands
    fake, machines = FakeRegistry(), []
    monkeypatch.setattr(commands, "_registry_for", lambda args: machines.append(args.machine) or fake)
    monkeypatch.setattr(F, "user_choice_reader", lambda reg=None: {".txt": "Applications" + BS + "notepad++.exe"}.get)
    code, printed = run(["register", "text", "--default", "--exe", EXE], capsys)
    assert code == 0 and fake.values[(classes(".md"), "")] == "Dossier.Text"
    assert ".txt: you chose" in printed.out
    code, _p = run(["unregister", "text", "--machine"], capsys)
    assert code == 0 and fake.values == {} and machines == [False, True]


# dossier open / dossier view for documents, sheets and PDFs (98A) ------------------------------------------------------------------
def test_open_routes_documents_sheets_and_pdfs_to_the_viewer(tmp_path):
    from dossier.core.viewmodes import open_route
    from dossier.gui.app import routed_open
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4" + bytes(40))
    db = tmp_path / "data.sqlite"
    db.write_bytes(b"SQLite format 3\x00" + bytes(100))
    csv = tmp_path / "t.csv"
    csv.write_text("a,b" + chr(10) + "1,2", encoding="utf-8")
    assert open_route(str(pdf)) == "view" and open_route(str(db)) == "view"
    assert open_route(str(csv)) == "edit"                                                   # text underneath: the notepad (101A)
    assert routed_open(["open", str(pdf)]) == ["view", str(pdf)]


def test_view_sends_files_that_are_not_pictures_to_the_f3_viewer(tmp_path):
    from dossier.gui import viewer_app
    png = tmp_path / "a.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(20))
    pdf = tmp_path / "b.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    assert viewer_app.files_for([str(png)]) == [] and viewer_app.files_for([str(tmp_path)]) == []
    assert viewer_app.files_for([str(pdf)]) == [str(pdf)]
    assert viewer_app.files_for([str(png), str(pdf)]) == [str(png), str(pdf)]              # mixed: all of them in the F3 viewer
    assert viewer_app.files_for([str(tmp_path / "missing.docx")]) == []


def test_f4_in_the_viewer_on_its_own_starts_the_notepad():
    from dossier.gui import viewer_app
    started = []
    viewer_app.start_notepad("C:" + BS + "a.txt", popen=started.append)
    assert started[0][-2:] == ["edit", "C:" + BS + "a.txt"]


def test_view_opens_a_document_in_the_viewer_window_alone(tmp_path):
    pytest.importorskip("PyQt6")
    from dossier.gui import viewer_app
    from dossier.gui.viewer import TextViewerWindow
    doc = tmp_path / "notes.rtf"
    doc.write_text("{" + BS + "rtf1 hello}", encoding="ascii")
    import PyQt6.QtWidgets as W
    app = W.QApplication.instance() or W.QApplication(["test"])
    from dossier.gui.app_settings import open_settings
    settings = open_settings(str(tmp_path / "dossier.ini"))
    window = viewer_app.view_files(app, [str(doc)], None, settings, show=False)
    try:
        assert isinstance(window, TextViewerWindow) and window.paths == [str(doc)]
    finally:                                     # gone for good, so no window is left over the screen for the next tests
        from PyQt6.QtCore import QCoreApplication, QEvent
        window.quit_listener.server.close()
        window.close()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        app.processEvents()
