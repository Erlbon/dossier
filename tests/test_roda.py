"""Follow Roda (the owner, 2026-12-07): reading Roda's theme, and the theme manager following it live."""
import json
import os
import time

import pytest

from dossier.core import roda


def write_settings(path, theme, bom=True, **more):
    data = {"Theme": theme, "FollowWindowsMode": False, **more}
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + json.dumps(data, indent=2).encode("utf-8"))


@pytest.mark.parametrize("name,key", [
    ("Metal Light", "metal-light"), ("Metal Dark", "metal-dark"), ("Light", "light"), ("Dark", "dark"),
    ("Glass", "dark"),                                   # a see-through Dark; the frost stays Dossier's own switch
    ("Default", "dark"), ("Ianitor", "dark"), ("Cairo", "dark"), ("Ianitor Light", "light"),   # Roda's old names
    ("metal light", "metal-light"), ("Metal Dark.xaml", "metal-dark"), ("  Light ", "light"),
    ("My Own Theme", None), ("", None), (None, None),
])
def test_roda_names_map_to_dossier_themes(name, key):
    assert roda.dossier_theme(name) == key


def test_reads_the_theme_from_rodas_settings_file(tmp_path):
    f = tmp_path / "settings.json"
    write_settings(f, "Metal Light")                     # Roda writes a byte order mark
    assert roda.roda_theme(str(f)) == "Metal Light" and roda.current(str(f)) == "metal-light"
    write_settings(f, "Metal Dark", bom=False)
    assert roda.current(str(f)) == "metal-dark"
    assert roda.installed(str(f))


def test_nothing_to_follow_gives_none(tmp_path):
    missing = tmp_path / "nothing.json"
    assert roda.current(str(missing)) is None and not roda.installed(str(missing))
    half = tmp_path / "half.json"
    half.write_text('{"Theme": "Metal')                  # Roda in the middle of writing
    assert roda.current(str(half)) is None
    other = tmp_path / "other.json"
    other.write_text('["not", "a", "settings", "object"]')
    assert roda.current(str(other)) is None
    no_theme = tmp_path / "no_theme.json"
    no_theme.write_text('{"TaskbarMode": 1}')
    assert roda.current(str(no_theme)) is None


def test_the_settings_path_is_under_local_app_data(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert roda.settings_path() == os.path.join(str(tmp_path), "Roda", "settings.json")
    monkeypatch.delenv("LOCALAPPDATA")
    assert roda.settings_path() is None and roda.current() is None


# --- the theme manager ------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    pytest.importorskip("PyQt6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def wait_for(app, condition, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        app.processEvents()
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def test_follow_roda_wears_rodas_theme_and_changes_with_it(app, tmp_path, monkeypatch):
    from dossier.gui import theme
    folder = tmp_path / "Roda"
    folder.mkdir()
    f = folder / "settings.json"
    write_settings(f, "Metal Light")
    mgr = theme.ThemeManager(app, "roda", roda_path=str(f))
    try:
        assert mgr.roda_available() and theme.current_name() == "metal-light"
        seen = []
        mgr.changed.connect(lambda: seen.append(theme.current_name()))
        write_settings(f, "Metal Dark")                                   # Roda switches: Dossier follows
        assert wait_for(app, lambda: theme.current_name() == "metal-dark"), theme.current_name()
        tmp = folder / "settings.json.tmp"                                # a file replaced, not written in place
        write_settings(tmp, "Light")
        for left in range(20, -1, -1):                                    # Windows refuses while another program (a virus scanner) reads it
            try:
                os.replace(tmp, f)
                break
            except PermissionError:
                if not left:
                    raise
                time.sleep(0.1)
        assert wait_for(app, lambda: theme.current_name() == "light"), theme.current_name()
        write_settings(f, "Light", TaskbarMode=2)                         # another setting changed: no redraw
        wait_for(app, lambda: False, timeout=theme.RODA_SETTLE_MS / 1000 + 0.4)
        assert seen.count("light") == 1
    finally:
        mgr.set_scheme("light")
        mgr.deleteLater()


def test_follow_roda_falls_back_to_follow_system(app, tmp_path, monkeypatch):
    from dossier.gui import theme
    monkeypatch.setattr(theme, "system_is_dark", lambda _app: True)
    f = tmp_path / "settings.json"
    mgr = theme.ThemeManager(app, "roda", roda_path=str(f), when_dark="metal-dark")
    try:
        assert not mgr.roda_available() and theme.current_name() == "metal-dark"   # no Roda: the Follow System theme
        write_settings(f, "My Own Theme")                                 # a theme Dossier has nothing for
        mgr.apply()
        assert theme.current_name() == "metal-dark"
    finally:
        mgr.set_scheme("light")
        mgr.deleteLater()


def test_the_file_is_watched_only_while_following_roda(app, tmp_path):
    from dossier.gui import theme
    f = tmp_path / "settings.json"
    write_settings(f, "Dark")
    mgr = theme.ThemeManager(app, "light", roda_path=str(f))
    try:
        assert mgr._roda_watch is None
        mgr.set_scheme("roda")
        assert mgr._roda_watch is not None and str(f) in [os.path.normpath(p) for p in mgr._roda_watch.files()]
        assert theme.current_name() == "dark"
        mgr.set_scheme("metal-light")
        assert mgr._roda_watch is None and theme.current_name() == "metal-light"
    finally:
        mgr.set_scheme("light")
        mgr.deleteLater()
