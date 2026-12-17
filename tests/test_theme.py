"""Colour schemes: readable pairs (WCAG), switching, and no dimmed panel."""
import os

import pytest

pytest.importorskip("PyQt6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtGui import QColor, QPalette  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from dossier.gui import theme  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize("name,t", list(theme.THEMES.items()))
def test_text_pairs_are_readable(name, t):
    tabs = theme.tab_colors(t)
    pairs = {
        "text on page": (t["fg"], t["bg"]),
        "text on card": (t["fg"], t["card"]),
        "text on cursor row": (t["cursor_fg"], t["cursor_bg"]),
        "marked text on page": (t["marked"], t["bg"]),
        "marked text on cursor row": (t["marked"], t["cursor_bg"]),
        "dim text on page": (t["dim"], t["bg"]),
        "dim text on card": (t["dim"], t["card"]),
        "marked text on card": (t["marked"], t["card"]),
        "text on the quiet cursor row of the inactive panel": (t["fg"], t["line"]),
        "marked text on the quiet cursor row": (t["marked"], t["line"]),
        "danger on page": (t["danger"], t["bg"]),
        "button text on accent": (t["accent_fg"], t["accent"]),
        "text on the dark gold of the inactive panel": (tabs["dim_text"], tabs["dim_fill"]),
        "text on a blue tab": (tabs["blue_text"], tabs["blue_fill"]),
        "text on a hovered blue tab": (tabs["blue_text"], tabs["blue_hover"]),
    }
    for what, (a, b) in pairs.items():
        assert theme.contrast(a, b) >= 4.5, f"{name}: {what} is only {theme.contrast(a, b):.2f}:1"


@pytest.mark.parametrize("t", list(theme.THEMES.values()))
def test_the_cursor_row_is_visibly_different_from_the_page(t):
    assert theme.contrast(t["cursor_bg"], t["bg"]) >= 1.3


def test_the_two_schemes_really_differ():
    assert theme.luminance(theme.LIGHT["bg"]) > 0.8 > 0.2 > theme.luminance(theme.DARK["bg"])


def test_palette_carries_the_tokens(app):
    p = theme.build_palette(theme.DARK)
    assert p.color(QPalette.ColorRole.Base) == QColor(theme.DARK["bg"])
    assert p.color(QPalette.ColorRole.Highlight) == QColor(theme.DARK["cursor_bg"])


def test_manager_switches_and_reports_the_change(app):
    mgr = theme.ThemeManager(app, "light")
    seen = []
    mgr.changed.connect(lambda: seen.append(1))
    assert theme.current()["bg"] == theme.LIGHT["bg"]
    mgr.set_scheme("dark")
    assert theme.current()["bg"] == theme.DARK["bg"] and seen
    assert app.palette().color(QPalette.ColorRole.Base) == QColor(theme.DARK["bg"])
    mgr.set_scheme("nonsense")           # unknown names are ignored
    assert mgr.scheme == "dark"


def test_auto_follows_the_system(app, monkeypatch):
    monkeypatch.setattr(theme, "system_is_dark", lambda _app: True)
    mgr = theme.ThemeManager(app, "auto")
    assert theme.current()["bg"] == theme.DARK["bg"]
    monkeypatch.setattr(theme, "system_is_dark", lambda _app: False)
    mgr.apply()
    assert theme.current()["bg"] == theme.LIGHT["bg"]


@pytest.mark.parametrize("tokens", list(theme.THEMES.values()))
def test_tab_text_is_readable_on_both_kinds_of_tab(tokens):
    c = theme.tab_colors(tokens)
    assert theme.contrast(c["active_text"], c["active_fill"]) >= 4.5
    assert theme.contrast(c["inactive_text"], c["inactive_fill"]) >= 4.5
    assert theme.contrast(c["inactive_text"], c["hover_fill"]) >= 4.5


@pytest.mark.parametrize("tokens", list(theme.THEMES.values()))
def test_the_active_tab_is_the_big_gold_and_the_others_a_dark_gold(tokens):
    c = theme.tab_colors(tokens)
    assert c["active_fill"] == tokens["accent"]
    assert c["inactive_fill"] != c["active_fill"] and theme.contrast(c["active_fill"], c["inactive_fill"]) >= 1.5
    assert c["active_line"] != c["active_fill"] and c["inactive_line"] != c["inactive_fill"]   # an outline you can see


def test_a_scrollbar_is_roda_wide_with_no_arrow_buttons():
    from PyQt6.QtCore import QRect, Qt
    from PyQt6.QtWidgets import QStyle, QStyleOptionSlider
    style = theme.FusionEdges("Fusion")
    S, C = QStyle.SubControl, QStyle.ComplexControl
    assert style.pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent) == 18
    option = QStyleOptionSlider()
    option.orientation, option.rect = Qt.Orientation.Vertical, QRect(0, 0, 18, 200)
    option.minimum, option.maximum, option.pageStep, option.sliderPosition = 0, 100, 100, 0
    assert style.subControlRect(C.CC_ScrollBar, option, S.SC_ScrollBarAddLine).isEmpty()
    assert style.subControlRect(C.CC_ScrollBar, option, S.SC_ScrollBarSubLine).isEmpty()
    assert style.subControlRect(C.CC_ScrollBar, option, S.SC_ScrollBarSlider) == QRect(0, 0, 18, 100)
    option.sliderPosition = 100
    assert style.subControlRect(C.CC_ScrollBar, option, S.SC_ScrollBarSlider) == QRect(0, 100, 18, 100)


def test_a_chamfered_box_has_its_corners_cut_off():
    from PyQt6.QtCore import QPointF, QRectF
    box = theme.chamfer(QRectF(0, 0, 20, 10), 5)
    assert box.boundingRect() == QRectF(0, 0, 20, 10)
    assert not box.contains(QPointF(0.5, 0.5)) and box.contains(QPointF(10, 5))


def test_mix_blends_between_two_colours():
    assert theme.mix("#000000", "#ffffff", 0.0) == "#ffffff"
    assert theme.mix("#000000", "#ffffff", 1.0) == "#000000"
    assert theme.mix("#ff0000", "#0000ff", 0.5) == "#800080"


@pytest.mark.parametrize("t", [theme.LIGHT, theme.DARK])
def test_blue_tabs_gold_and_dark_gold_are_three_different_things(t):
    c = theme.tab_colors(t)
    fills = {c["blue_fill"], c["active_fill"], c["dim_fill"]}
    assert len(fills) == 3
    assert theme.contrast(c["blue_fill"], c["dim_fill"]) >= 1.1 and theme.contrast(c["blue_fill"], c["active_fill"]) >= 1.1
    blue = QColor(c["blue_fill"])
    assert blue.blue() > blue.red() and blue.blue() > blue.green() * 0.95          # it is blue


# --- the Metal pair (106A-109A, 2026-12-07) --------------------------------------------------------------------------

def test_metal_light_is_light_and_metal_dark_is_dark():
    assert not theme.is_dark(theme.METAL_LIGHT) and theme.is_dark(theme.METAL_DARK)
    assert set(theme.LIGHT_ONES) | set(theme.DARK_ONES) == set(theme.THEMES)
    assert all(not theme.is_dark(theme.THEMES[k]) for k in theme.LIGHT_ONES)
    assert all(theme.is_dark(theme.THEMES[k]) for k in theme.DARK_ONES)


@pytest.mark.parametrize("key", ["metal-light", "metal-dark"])
def test_metal_tabs_are_steel_and_grey_metal(key):
    """108A: the current tab is the steel highlight, the other tabs are shaded grey metal, nothing is gold or blue."""
    t = theme.THEMES[key]
    c = theme.tab_colors(t)
    assert c["active_fill"] == t["accent"]
    assert c["other_grad"] == t["brush"]["raised"] and c["other_hover_grad"] == t["brush"]["raised_hover"]
    for top, bottom in (c["other_grad"], c["other_hover_grad"]):
        assert theme.contrast(c["blue_text"], top) >= 4.5 and theme.contrast(c["blue_text"], bottom) >= 4.5
    grey = QColor(c["blue_fill"])
    assert max(grey.red(), grey.green(), grey.blue()) - min(grey.red(), grey.green(), grey.blue()) <= 16   # grey, not blue


@pytest.mark.parametrize("key", ["metal-light", "metal-dark"])
def test_metal_text_reads_on_every_shade_of_its_bars(key):
    t = theme.THEMES[key]
    b = t["brush"]
    for stops in (b["bar"], b["raised"], b["raised_hover"], b["pressed"]):
        for colour in stops:
            assert theme.contrast(t["fg"], colour) >= 4.5, f"{key}: text on {colour}"


def test_only_the_metal_themes_are_brushed():
    assert theme.brush(theme.LIGHT) is None and theme.brush(theme.DARK) is None
    assert theme.brush(theme.METAL_LIGHT) and theme.brush(theme.METAL_DARK)


def test_bar_backgrounds(monkeypatch):
    assert theme.bar_background(theme.LIGHT) == theme.LIGHT["card"]
    shading = theme.bar_background(theme.METAL_DARK)
    assert shading.startswith("qlineargradient(") and all(c in shading for c in theme.METAL_DARK["brush"]["bar"])
    assert theme.shaded(theme.DARK, "bar", "flat") == "flat"
    monkeypatch.setattr(theme.frost, "active", lambda: True)        # frosted: the bars are clear, the tab row flat
    assert theme.bar_background(theme.METAL_DARK) == "transparent"
    assert theme.shaded(theme.METAL_DARK, "bar", "flat") == "flat"


def test_css_gradient_runs_from_top_to_bottom():
    assert theme.css_gradient(("#111111", "#222222")) == \
        "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0.00 #111111, stop:1.00 #222222)"
    assert "stop:0.50 #222222" in theme.css_gradient(("#111111", "#222222", "#333333"))


def test_follow_system_takes_only_a_theme_of_the_right_kind(app, monkeypatch):
    """107B: the light submenu holds light themes and the dark one dark themes; anything else falls back to Light or Dark."""
    monkeypatch.setattr(theme, "system_is_dark", lambda _app: True)
    mgr = theme.ThemeManager(app, "auto", when_light="metal-dark", when_dark="nonsense")
    assert mgr.when_light == "light" and mgr.when_dark == "dark"
    mgr.set_follow(when_dark="metal-dark")
    assert theme.current_name() == "metal-dark" and theme.current()["bg"] == theme.METAL_DARK["bg"]
    mgr.set_scheme("light")                                       # a theme picked by name stays, whatever the system does
    assert theme.current_name() == "light"
    mgr.set_scheme("metal-light")
    assert theme.current()["accent"] == theme.METAL_LIGHT["accent"]


def test_the_brushed_style_draws_headers_and_buttons(app):
    """109A: in a Metal theme the column header and a push button are shaded from top to bottom."""
    from PyQt6.QtWidgets import QPushButton, QTableWidget
    theme.ThemeManager(app, "metal-dark")
    table = QTableWidget(2, 2)
    table.resize(240, 100)
    button = QPushButton("Copy")
    button.resize(90, 30)
    try:
        header = table.horizontalHeader().grab().toImage()
        top, bottom = QColor(header.pixel(30, 2)), QColor(header.pixel(30, header.height() - 3))
        assert top.lightness() > bottom.lightness()
        picture = button.grab().toImage()
        top, bottom = QColor(picture.pixel(10, 4)), QColor(picture.pixel(10, picture.height() - 5))
        assert top.lightness() > bottom.lightness()
    finally:
        theme.ThemeManager(app, "light")
        table.deleteLater()
        button.deleteLater()
