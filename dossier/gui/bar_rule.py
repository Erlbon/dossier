"""Roda's double line on a bar: a second thin line one pixel in from the bar's edge (Roda's ``DecoBorder.Rule``, 2723; the owner's 127A,
2026-12-17). It is a child of the bar that draws over it and lets every click through, so the menu bar, the programs bar and the
status line all use it as they are."""
from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QWidget

from . import frost, theme


class BarRule(QWidget):
    def __init__(self, bar: QWidget, at_top: bool = True) -> None:
        super().__init__(bar)
        self.at_top = at_top
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        bar.installEventFilter(self)
        self._place()

    def set_edge(self, at_top: bool) -> None:
        self.at_top = at_top
        self._place()

    def eventFilter(self, obj, event) -> bool:
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._place()
        elif event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange):
            self.update()
        return False

    def _place(self) -> None:
        bar = self.parentWidget()
        self.setGeometry(0, 1 if self.at_top else max(0, bar.height() - 2), bar.width(), 1)
        self.raise_()

    def paintEvent(self, event) -> None:
        if frost.active():
            return                                              # the frosted window shows through its bars
        t = theme.current()
        b = theme.brush(t)
        QPainter(self).fillRect(self.rect(), QColor(b["raised_line"] if b else t["line"]))
