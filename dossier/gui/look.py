"""How the program looks beyond the colour scheme: bold on or off, and the font.

Two independent bold switches: the lists (folder names, marked items, the names on the Home page) and the bars (address bar, tabs,
buttons). The font is one family and size for the whole program; an empty family and size 0 mean the system's own. The state lives in
this module so the model and the panels can ask without knowing the window; the window sets it from the settings.
"""
from __future__ import annotations

import os
from typing import Optional

from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication

bold_lists = True
bold_bars = True
_default: Optional[QFont] = None
_fonts_installed = False
font_ids: list = []                            # what Qt's font database gave the loaded files (a test removes them again)

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
TEXT_FAMILY = "Jost"
SMALL_FAMILY = "Atkinson Hyperlegible Next"    # Roda sets text of 11 pixels and below in it: Jost's I and l look alike


def install_roda_fonts(app: QApplication) -> None:
    """Load Roda's two fonts (Jost and Atkinson Hyperlegible Next, SIL OFL, in ``gui/fonts``) and make Jost the program's font, with the
    system's own behind it for characters Jost lacks. Once; if a file will not load the system font stays."""
    global _fonts_installed, _default, font_ids
    if _fonts_installed:
        return
    _fonts_installed = True
    font_ids = [QFontDatabase.addApplicationFont(os.path.join(FONTS, n)) for n in sorted(os.listdir(FONTS)) if n.endswith(".ttf")]
    if not font_ids or -1 in font_ids:
        return
    font = QFont(app.font())
    font.setFamilies([TEXT_FAMILY, font.family()])
    app.setFont(font)
    _default = QFont(font)


def small(font: QFont) -> QFont:
    """``font`` in Atkinson Hyperlegible Next, for the text Roda sets that way: the status line, headings and tooltips."""
    small_font = QFont(font)
    small_font.setFamilies([SMALL_FAMILY, *font.families()])
    return small_font


def weight() -> str:
    """The CSS font-weight of the bars."""
    return "bold" if bold_bars else "normal"


def system_font() -> QFont:
    """The font the program started with, before any choice of ours."""
    global _default
    if _default is None:
        _default = QFont(QApplication.font())
    return QFont(_default)


def apply_font(family: str, size: float) -> None:
    """Set the program's font. ``""`` and ``0`` give back the system's."""
    base = system_font()
    font = QFont(base)
    if family:
        font.setFamily(family)
    if size and size > 0:
        font.setPointSizeF(float(size))
    QApplication.setFont(font)


def set_bold(lists: bool, bars: bool) -> None:
    global bold_lists, bold_bars
    bold_lists, bold_bars = bool(lists), bool(bars)
