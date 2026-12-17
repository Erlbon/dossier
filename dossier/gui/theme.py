"""The colour themes. Light and Dark are taken from pluteus (``pluteus/static/base.css``): the same tokens, gold
accent and cool grey surfaces. Metal Light and Metal Dark come from Roda's themes of the same names (the owner's 106A,
2026-12-07): brushed aluminium and graphite with a blued-steel highlight, and shaded bars (109A).

One table of tokens per theme; a palette is built from it, so the whole window, the lists and the folder notes share
it. Follow System ("auto") uses one theme while the system is light and another while it is dark: Light and Dark
unless the user picked a Metal one for either (107B). The pairs that matter for reading are checked against the WCAG
contrast formula in ``tests/test_theme.py``. Nothing here dims a panel: the active panel is shown by its address bar
only.
"""
from __future__ import annotations

from typing import Optional

import os

from PyQt6.QtCore import QFileSystemWatcher, QObject, QRect, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import QApplication, QProxyStyle, QStyle, QStyleOptionMenuItem, QStyleOptionSlider

from ..core import roda
from . import frost, look

LIGHT = {
    "bg": "#ffffff", "fg": "#1d2330", "dim": "#636b7d", "line": "#d9dde7", "card": "#f5f6fa",
    "accent": "#8a6410", "accent_fg": "#ffffff", "danger": "#b3382c",
    "cursor_bg": "#ecdfbd", "cursor_fg": "#1d2330", "marked": "#7a5710",
}
DARK = {
    "bg": "#14171f", "fg": "#e6e9f2", "dim": "#9aa3b8", "line": "#2b3140", "card": "#1c212c",
    "accent": "#d4a94f", "accent_fg": "#1a1406", "danger": "#ef7b6f",
    "cursor_bg": "#3b3322", "cursor_fg": "#e6e9f2", "marked": "#d4a94f",
}
# The Metal pair, from Roda's themes of the same names (Roda 1886C). "brush" holds the shading of the bars and the
# raised parts (109A); a theme without it is flat. The marked colour is a deeper blue than the highlight, so marked
# names still read on the steel cursor row.
METAL_LIGHT = {
    "bg": "#f7f8f9", "fg": "#1d2330", "dim": "#5a616c", "line": "#c3c7cd", "card": "#e4e6ea",
    "accent": "#3c5f86", "accent_fg": "#ffffff", "danger": "#b3382c",
    "cursor_bg": "#c9d3df", "cursor_fg": "#1d2330", "marked": "#174f8f",
    "brush": {
        "bar": ("#e4e6ea", "#d3d6db", "#c3c7cd"),        # menu bar, tab row, bottom bars: Roda's top bar
        "raised": ("#f2f3f5", "#d3d6db"),               # buttons, column headers, the tabs that are not current
        "raised_hover": ("#f8f9fa", "#e1e4e8"),
        "pressed": ("#c9cdd3", "#d3d6db"),
        "raised_line": "#9aa0a8", "edge": "#8e949c",
    },
}
METAL_DARK = {
    "bg": "#24282d", "fg": "#e8eaee", "dim": "#a9afb8", "line": "#3a3f46", "card": "#2c3036",
    "accent": "#8fb4de", "accent_fg": "#14202e", "danger": "#ef7b6f",
    "cursor_bg": "#3e4d60", "cursor_fg": "#e8eaee", "marked": "#9cc3f0",
    "brush": {
        "bar": ("#4a4f57", "#2c3036", "#24282d"),
        "raised": ("#545a63", "#3a3f46"),
        "raised_hover": ("#5e646d", "#444a52"),
        "pressed": ("#2a2e34", "#33373e"),
        "raised_line": "#636a74", "edge": "#5d636c",
    },
}
THEMES = {"light": LIGHT, "dark": DARK, "metal-light": METAL_LIGHT, "metal-dark": METAL_DARK}
NAMES = {"light": "Light", "dark": "Dark", "metal-light": "Metal Light", "metal-dark": "Metal Dark"}
LIGHT_ONES = ("light", "metal-light")          # what Follow System may use while the system is light (107B)
DARK_ONES = ("dark", "metal-dark")             # ... and while it is dark
SCHEMES = ("auto", "roda") + tuple(THEMES)       # "roda": Follow Roda, Roda's theme (2026-12-07)
RODA_SETTLE_MS = 250                             # Roda writes its settings file in a few steps: read it once they are done

_current = dict(LIGHT)
_current_name = "light"


def current() -> dict:
    """The tokens of the theme that is on screen now."""
    return _current


def current_name() -> str:
    """The key of the theme on screen now ("light", "metal-dark", ...), never "auto"."""
    return _current_name


def luminance(color: str) -> float:
    c = QColor(color)
    def lin(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c.redF()) + 0.7152 * lin(c.greenF()) + 0.0722 * lin(c.blueF())


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two colours (1 to 21)."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, amount: float) -> str:
    """``a`` blended into ``b``: amount 0 is all ``b``, 1 is all ``a``. Returns '#rrggbb'."""
    ca, cb = QColor(a), QColor(b)
    k = max(0.0, min(1.0, amount))
    return QColor(round(cb.red() + (ca.red() - cb.red()) * k), round(cb.green() + (ca.green() - cb.green()) * k),
                  round(cb.blue() + (ca.blue() - cb.blue()) * k)).name()


def is_dark(t: Optional[dict] = None) -> bool:
    return luminance((t or _current)["bg"]) < 0.3


# --- brushed themes (109A) ---------------------------------------------------------------------------------------------

def brush(t: Optional[dict] = None) -> Optional[dict]:
    """The shading of a brushed theme (the Metal pair), or None for a flat one."""
    return (t or _current).get("brush")


def css_gradient(stops) -> str:
    """A top-to-bottom style-sheet gradient through ``stops`` (two or three colours)."""
    n = len(stops) - 1
    parts = ", ".join(f"stop:{i / n:.2f} {c}" for i, c in enumerate(stops))
    return f"qlineargradient(x1:0, y1:0, x2:0, y2:1, {parts})"


def bar_background(t: Optional[dict] = None) -> str:
    """The style-sheet background of a bar: nothing while the window is frosted (the frost shows through), the
    brushed shading in a Metal theme, the card colour otherwise."""
    t = t or _current
    if frost.active():
        return "transparent"
    b = brush(t)
    return css_gradient(b["bar"]) if b else t["card"]


def shaded(t: Optional[dict], key: str, flat: str) -> str:
    """The style-sheet background ``flat`` of a part, or its brushed shading ``brush[key]`` in a Metal theme while the
    window is not frosted."""
    b = brush(t)
    return css_gradient(b[key]) if b and not frost.active() else flat


def vertical_gradient(top: float, bottom: float, stops) -> QLinearGradient:
    """A QPainter gradient through ``stops`` from y ``top`` to y ``bottom``."""
    g = QLinearGradient(0, top, 0, bottom)
    n = len(stops) - 1
    for i, c in enumerate(stops):
        g.setColorAt(i / n, QColor(c))
    return g


CUT = 5          # Roda's cut corner (126B): a box has its corners cut at 45 degrees, this many pixels along each side


def chamfer(r: QRectF, cut: float = CUT) -> QPainterPath:
    """``r`` with every corner cut at 45 degrees, as Roda draws its boxes (never more than half the shorter side)."""
    c = max(0.0, min(cut, r.width() / 2, r.height() / 2))
    path = QPainterPath()
    path.moveTo(r.left() + c, r.top())
    for x, y in ((r.right() - c, r.top()), (r.right(), r.top() + c), (r.right(), r.bottom() - c), (r.right() - c, r.bottom()),
                 (r.left() + c, r.bottom()), (r.left(), r.bottom() - c), (r.left(), r.top() + c)):
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def tab_colors(t: Optional[dict] = None) -> dict:
    """The folder tabs. The current tab and the address field that belongs to it are solid highlight colour in the
    active panel and a darker shade of it in the other panel. In Light and Dark the highlight is gold and every tab that
    is not the current one is blue; in the Metal pair the highlight is steel and the other tabs are raised grey metal
    (108A, ``other_grad``). Every tab has a thin outline. Text colours are chosen for contrast (tests/test_theme.py)."""
    t = t or _current
    dark = is_dark(t)
    inactive = mix(t["accent"], t["bg"], 0.30)
    amount = 0.50 if dark else 0.34
    dim = mix(t["accent"], t["bg"], amount)
    while contrast(t["fg"], dim) < 4.5 and amount > 0.2:      # a light highlight (Metal Dark's steel) needs a darker shade
        amount -= 0.05
        dim = mix(t["accent"], t["bg"], amount)
    b = brush(t)
    if b:
        raised, hover = b["raised"], b["raised_hover"]
        other = {"fill": mix(raised[0], raised[1], 0.5), "line": b["raised_line"], "text": t["fg"],
                 "hover": mix(hover[0], hover[1], 0.5)}
    elif dark:
        other = {"fill": "#2f4d77", "line": "#6b90c2", "text": "#e3ecf8", "hover": "#3b5f93"}
    else:
        other = {"fill": "#cfe0f5", "line": "#4b74a8", "text": "#12294a", "hover": "#bcd3ef"}
    colors = {
        "active_fill": t["accent"], "active_text": t["accent_fg"], "active_line": QColor(t["accent"]).darker(170).name(),
        "dim_fill": dim, "dim_text": t["fg"],
        "inactive_fill": inactive, "inactive_text": t["fg"], "inactive_line": t["accent"],
        "hover_fill": mix(t["accent"], t["bg"], 0.48),
        "frame_line": QColor(t["accent"]).darker(170).name(),
        "inactive_frame_line": mix(t["accent"], t["bg"], 0.72) if dark else QColor(dim).darker(150).name(),
        "blue_fill": other["fill"], "blue_line": other["line"], "blue_text": other["text"], "blue_hover": other["hover"],
    }
    if b:                                   # the painter shades these tabs; the flat fill above stands for them elsewhere
        colors["other_grad"], colors["other_hover_grad"] = b["raised"], b["raised_hover"]
    return colors


def build_palette(t: dict) -> QPalette:
    p = QPalette()
    R = QPalette.ColorRole
    for role, key in ((R.Window, "card"), (R.WindowText, "fg"), (R.Base, "bg"), (R.AlternateBase, "card"),
                      (R.Text, "fg"), (R.Button, "card"), (R.ButtonText, "fg"), (R.ToolTipBase, "card"),
                      (R.ToolTipText, "fg"), (R.Highlight, "cursor_bg"), (R.HighlightedText, "cursor_fg"),
                      (R.PlaceholderText, "dim"), (R.Link, "accent"), (R.LinkVisited, "dim"),
                      (R.BrightText, "danger"), (R.Mid, "line"), (R.Midlight, "line"), (R.Dark, "line"),
                      (R.Light, "bg"), (R.Shadow, "line")):
        p.setColor(role, QColor(t[key]))
    D = QPalette.ColorGroup.Disabled
    for role in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(D, role, QColor(t["dim"]))
    return p


def system_is_dark(app: QApplication) -> bool:
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:   # Qt older than 6.5
        return False


class FusionEdges(QProxyStyle):
    """Fusion, with an outline on check boxes and radio buttons: in the light scheme an unchecked box is white on a pale card and
    Fusion draws no edge there, so it could not be seen at all. In a brushed theme (the Metal pair) it also shades the menu bar,
    the column headers and the push buttons, as Roda's bars and buttons are (109A); while the window is frosted the menu bar is
    left clear instead."""

    def _menu_bar_shading(self, painter, option, widget) -> None:
        b = brush()
        height = widget.height() if widget is not None else option.rect.height()
        painter.fillRect(option.rect, vertical_gradient(0, height, b["bar"]))   # one gradient over the whole bar

    def drawControl(self, element, option, painter, widget=None) -> None:
        E = QStyle.ControlElement
        if element == E.CE_MenuBarEmptyArea and frost.active():
            return                                                      # the frosted window shows through the menu bar
        if element == E.CE_MenuBarEmptyArea and brush():
            self._menu_bar_shading(painter, option, widget)
            return
        if element == E.CE_MenuBarItem and (frost.active() or brush()) and not option.state & QStyle.StateFlag.State_Selected:
            if not frost.active():
                self._menu_bar_shading(painter, option, widget)
            clear = QStyleOptionMenuItem(option)                         # an idle menu bar entry: its text only, no fill of its own
            for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Button, QPalette.ColorRole.Base):
                clear.palette.setBrush(role, QBrush(Qt.GlobalColor.transparent))
            super().drawControl(element, clear, painter, widget)
            return
        if element == E.CE_HeaderSection and brush():
            b = brush()
            r = option.rect
            painter.fillRect(r, vertical_gradient(r.top(), r.bottom() + 1, b["raised"]))
            painter.setPen(QPen(QColor(b["edge"]), 1))
            painter.drawLine(r.right(), r.top() + 3, r.right(), r.bottom() - 3)     # the divider between two columns
            painter.drawLine(r.left(), r.bottom(), r.right(), r.bottom())
            return
        if element == E.CE_PushButtonBevel and self._shaded_button(option, widget):
            if brush():
                self._raised_button(option, painter, widget)
            else:
                self._cut_button(option, painter, widget)
            return
        super().drawControl(element, option, painter, widget)

    def _cut_button(self, option, painter, widget) -> None:
        """A push button of a flat theme (Light, Dark): Fusion's own fill, with the corners cut off and a cut outline (126B)."""
        r = QRectF(option.rect)
        painter.save()
        painter.setClipPath(chamfer(r.adjusted(0.5, 0.5, -0.5, -0.5)))
        super().drawControl(QStyle.ControlElement.CE_PushButtonBevel, option, painter, widget)
        painter.restore()
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(QPen(option.palette.color(QPalette.ColorRole.Mid), 1))
        painter.drawPath(chamfer(r.adjusted(0.5, 0.5, -0.5, -0.5)))
        painter.restore()

    # Roda's scrollbar (Roda's Default.xaml): 18 wide, no arrow buttons, no track colour, a thumb 3 px in from its edges with rounded corners
    # and a see-through grey fill.
    SCROLL_EXTENT = 18
    SCROLL_THUMB_MIN = 24

    def pixelMetric(self, metric, option=None, widget=None) -> int:
        if metric == QStyle.PixelMetric.PM_ScrollBarExtent:
            return self.SCROLL_EXTENT
        return super().pixelMetric(metric, option, widget)

    def subControlRect(self, control, option, subcontrol, widget=None) -> QRect:
        if control != QStyle.ComplexControl.CC_ScrollBar or not isinstance(option, QStyleOptionSlider):
            return super().subControlRect(control, option, subcontrol, widget)
        S = QStyle.SubControl
        r = option.rect
        vertical = option.orientation == Qt.Orientation.Vertical
        length = r.height() if vertical else r.width()
        span = option.maximum - option.minimum
        size = length if span <= 0 else min(length, max(self.SCROLL_THUMB_MIN, round(length * option.pageStep / (span + option.pageStep))))
        start = QStyle.sliderPositionFromValue(option.minimum, option.maximum, option.sliderPosition, length - size, option.upsideDown)

        def part(a: int, b: int) -> QRect:                      # from ``a`` to ``b`` along the bar, across its whole width
            return QRect(r.x(), r.y() + a, r.width(), b - a) if vertical else QRect(r.x() + a, r.y(), b - a, r.height())
        if subcontrol == S.SC_ScrollBarGroove:
            return QRect(r)
        if subcontrol == S.SC_ScrollBarSlider:
            return part(start, start + size)
        if subcontrol == S.SC_ScrollBarSubPage:
            return part(0, start)
        if subcontrol == S.SC_ScrollBarAddPage:
            return part(start + size, length)
        return QRect()                                          # no arrow buttons

    def drawComplexControl(self, control, option, painter, widget=None) -> None:
        if control != QStyle.ComplexControl.CC_ScrollBar or not isinstance(option, QStyleOptionSlider):
            super().drawComplexControl(control, option, painter, widget)
            return
        if option.maximum <= option.minimum:
            return
        S = QStyle.SubControl
        over = bool(option.state & QStyle.StateFlag.State_MouseOver and option.activeSubControls & S.SC_ScrollBarSlider)
        thumb = QRectF(self.subControlRect(control, option, S.SC_ScrollBarSlider, widget)).adjusted(3, 3, -3, -3)
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setBrush(QColor(128, 128, 128, 0x66 if over else 0x44))
        painter.setPen(QPen(QColor(0, 0, 0, 0x44 if over else 0x55), 1))
        painter.drawRoundedRect(thumb.adjusted(0.5, 0.5, -0.5, -0.5), 5, 5)
        painter.restore()

    @staticmethod
    def _shaded_button(option, widget) -> bool:
        """Every push button, except flat ones that did not ask for it (the function keys ask, in a brushed theme)."""
        flat = bool(option.features & option.ButtonFeature.Flat) if hasattr(option, "features") else False
        return not flat or bool(widget is not None and widget.property("brushed"))

    @staticmethod
    def _raised_button(option, painter, widget) -> None:
        b = brush()
        S = QStyle.StateFlag
        state = option.state
        if state & (S.State_Sunken | S.State_On):
            stops = b["pressed"]
        elif state & S.State_MouseOver and state & S.State_Enabled:
            stops = b["raised_hover"]
        else:
            stops = b["raised"]
        r = QRectF(option.rect).adjusted(1.5, 1.5, -1.5, -1.5)
        path = chamfer(r)
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.fillPath(path, vertical_gradient(r.top(), r.bottom(), stops))
        default = hasattr(option, "features") and bool(option.features & option.ButtonFeature.DefaultButton)
        line = _current["accent"] if (default or state & S.State_HasFocus) and state & S.State_Enabled else b["raised_line"]
        painter.setPen(QPen(QColor(line), 1))
        painter.drawPath(path)
        painter.restore()

    def drawPrimitive(self, element, option, painter, widget=None) -> None:
        P = QStyle.PrimitiveElement
        if element == P.PE_PanelMenuBar and (frost.active() or brush()):
            return                                                      # the frost, or the shading, is the menu bar's background
        super().drawPrimitive(element, option, painter, widget)
        if element not in (P.PE_IndicatorCheckBox, P.PE_IndicatorRadioButton):
            return
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(QPen(option.palette.color(QPalette.ColorRole.PlaceholderText), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        rect = option.rect.adjusted(0, 0, -1, -1)
        if element == P.PE_IndicatorRadioButton:
            painter.drawEllipse(rect)
        else:
            painter.drawRoundedRect(rect, 2, 2)
        painter.restore()


def follow_light(name) -> str:
    """The theme Follow System uses while the system is light: a light theme, Light unless set (107B)."""
    return name if name in LIGHT_ONES else "light"


def follow_dark(name) -> str:
    """The theme Follow System uses while the system is dark: a dark theme, Dark unless set (107B)."""
    return name if name in DARK_ONES else "dark"


class ThemeManager(QObject):
    """Owns the chosen scheme ("auto", "roda" or a theme key) and applies it. In auto it follows the system: with
    ``when_light`` while the system is light and ``when_dark`` while it is dark. In "roda" (Follow Roda) it wears the theme
    named in Roda's settings file and watches that file, so it changes as soon as Roda does; when Roda gives nothing to
    follow (not installed, or a theme of the user's own) it behaves as auto."""

    changed = pyqtSignal()

    def __init__(self, app: QApplication, scheme: str = "auto", parent=None, when_light: str = "light",
                 when_dark: str = "dark", roda_path: Optional[str] = None) -> None:
        super().__init__(parent)
        self.app = app
        self.scheme = scheme if scheme in SCHEMES else "auto"
        self.when_light = follow_light(when_light)
        self.when_dark = follow_dark(when_dark)
        self.roda_path = roda_path if roda_path is not None else roda.settings_path()
        self._roda_watch: Optional[QFileSystemWatcher] = None
        self._roda_timer = QTimer(self)
        self._roda_timer.setSingleShot(True)
        self._roda_timer.setInterval(RODA_SETTLE_MS)
        self._roda_timer.timeout.connect(self._roda_changed)
        try:
            app.styleHints().colorSchemeChanged.connect(
                lambda _s: self.apply() if self.scheme in ("auto", "roda") else None)   # Follow Roda falls back to it
        except AttributeError:
            pass
        from .primary_button import PrimaryButtons       # imported here: that module needs this one
        if getattr(app, "_dossier_primary_buttons", None) is None:        # one filter for the application, however many windows
            app._dossier_primary_buttons = PrimaryButtons(app)
            app.installEventFilter(app._dossier_primary_buttons)
        self._watch_roda()
        self.apply()

    @classmethod
    def from_settings(cls, app: QApplication, settings, scheme: Optional[str] = None, parent=None) -> "ThemeManager":
        """A manager with the scheme and the two Follow System themes kept in Dossier's settings (``view/scheme``,
        ``view/scheme_when_light``, ``view/scheme_when_dark``); ``scheme`` overrides the saved one."""
        return cls(app, scheme or str(settings.value("view/scheme", "auto")), parent=parent,
                   when_light=str(settings.value("view/scheme_when_light", "light")),
                   when_dark=str(settings.value("view/scheme_when_dark", "dark")))

    def theme_name(self) -> str:
        """The theme on screen for the chosen scheme: in auto, the one set for the system's mode now; in Follow Roda,
        Roda's theme, or the auto one when Roda gives none."""
        if self.scheme == "roda":
            followed = roda.current(self.roda_path)
            if followed:
                return followed
        elif self.scheme != "auto":
            return self.scheme
        return self.when_dark if system_is_dark(self.app) else self.when_light

    def tokens(self) -> dict:
        return THEMES[self.theme_name()]

    def set_scheme(self, scheme: str) -> None:
        if scheme in SCHEMES and scheme != self.scheme:
            self.scheme = scheme
            self._watch_roda()
            self.apply()

    def roda_available(self) -> bool:
        """True when Roda's settings file is on this computer, so Follow Roda has something to follow."""
        return roda.installed(self.roda_path)

    # Follow Roda: watch Roda's settings file -------------------------------------------------------------------------
    def _watch_roda(self) -> None:
        """Watch Roda's settings file while Follow Roda is chosen, and nothing otherwise. The folder is watched too:
        a file that is replaced rather than written in place drops out of the watch, and a first start of Roda creates it."""
        if self.scheme != "roda" or not self.roda_path:
            if self._roda_watch is not None:
                self._roda_watch.deleteLater()
                self._roda_watch = None
            return
        if self._roda_watch is None:
            self._roda_watch = QFileSystemWatcher(self)
            self._roda_watch.fileChanged.connect(lambda _p: self._roda_timer.start())
            self._roda_watch.directoryChanged.connect(lambda _p: self._roda_timer.start())
        self._rewatch()

    def _rewatch(self) -> None:
        watched = set(self._roda_watch.files()) | set(self._roda_watch.directories())
        folder = os.path.dirname(self.roda_path)
        for path in (self.roda_path, folder):
            if path not in watched and os.path.exists(path):
                self._roda_watch.addPath(path)

    def _roda_changed(self) -> None:
        if self.scheme != "roda" or self._roda_watch is None:
            return
        self._rewatch()                                 # the file may have been replaced: watch the new one
        if self.theme_name() != _current_name:
            self.apply()

    def set_follow(self, when_light: Optional[str] = None, when_dark: Optional[str] = None) -> None:
        """Change the theme Follow System uses for a light or a dark system; redraws when that theme is on screen."""
        before = self.theme_name()
        if when_light is not None:
            self.when_light = follow_light(when_light)
        if when_dark is not None:
            self.when_dark = follow_dark(when_dark)
        if self.theme_name() != before:
            self.apply()

    def apply(self) -> None:
        global _current, _current_name
        _current_name = self.theme_name()
        _current = dict(THEMES[_current_name])
        look.install_roda_fonts(self.app)          # the viewer, the notepad and the main window all come through here
        self.app.setStyle(FusionEdges("Fusion"))   # draws from the palette alone, immune to native dark-mode quirks
        self.app.setPalette(build_palette(_current))
        self.changed.emit()
