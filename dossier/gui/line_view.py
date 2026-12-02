"""A read-only view of the lines of a TextSource: only the visible lines are decoded and painted, so
a file of any size scrolls at once. Has line numbers, normal selection and vertical (column,
rectangular) selection, copy, and word wrap.

Vertical selection: Alt+drag with the mouse, or Alt+Shift+arrows. Never Ctrl+Alt (AltGr on Norwegian
keyboards).

Word wrap (``set_wrap``): a long line breaks at the window's edge, after a space where there is one. The
scroll bar still counts file lines; the keys and the wheel move one screen row at a time, so a line taller
than the window can be read to its end. A shown line is never longer than the source's MAX_LINE_BYTES, so
a line has a few hundred rows at most."""
from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase, QFontMetricsF, QGuiApplication, QKeyEvent, QKeySequence, QPainter
from PyQt6.QtWidgets import QAbstractScrollArea

from ..core.textview import TextSource
from . import theme

TAB = 8
COPY_LIMIT = 10_000_000       # characters; a bigger selection is cut and the user is told
CACHE_LINES = 4000            # wrapped lines kept between paints


def vcol_of(text: str, col: int) -> int:
    """Visual column of character index ``col`` (tabs expand to the next multiple of TAB)."""
    return len(text[:col].expandtabs(TAB))


def col_of_vcol(text: str, vcol: int) -> int:
    """The character index under visual column ``vcol`` (past the end gives ``len(text)``)."""
    if "\t" not in text:
        return min(vcol, len(text))
    v = 0
    for i, ch in enumerate(text):
        width = TAB - (v % TAB) if ch == "\t" else 1
        if vcol < v + width:
            return i
        v += width
    return len(text)


def wrap_rows(expanded: str, cols: int) -> list:
    """The rows a line (tabs already expanded) breaks into at ``cols`` columns, as ``(start, end)`` visual columns. A row ends
    after the last space that fits (the space may hang one column past the edge); a word longer than a row is cut."""
    cols = max(1, cols)
    n = len(expanded)
    if n <= cols:
        return [(0, n)]
    rows, v = [], 0
    while v < n:
        end = v + cols
        if end >= n:
            rows.append((v, n))
            break
        cut = expanded.rfind(" ", v + 1, end + 1)
        if cut > v:
            end = cut + 1
        rows.append((v, end))
        v = end
    return rows


class LineView(QAbstractScrollArea):
    changed = pyqtSignal()           # position, selection or contents changed (for status text)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.source: Optional[TextSource] = None
        self.top = 0
        self.top_row = 0                         # with word wrap: screen rows of the top line scrolled past
        self._pending_row = 0
        self.wrap = False
        self._wrapped: dict = {}                 # line -> (expanded text, rows) at the current width
        self._wrap_cols = 0
        self._wheel_rest = 0
        self.anchor: Optional[tuple] = None      # (line, col)
        self.head: Optional[tuple] = None
        self.block = False
        self.match: Optional[tuple] = None       # (line, col, length)
        self._max_vcols = 0
        self.bottom_room: Callable[[], int] = lambda: 0   # pixels left empty after the last line (the window's floating bar sits there)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.verticalScrollBar().valueChanged.connect(self._scrolled)
        self.horizontalScrollBar().valueChanged.connect(lambda _v: self.viewport().update())

    # geometry ------------------------------------------------------------------------------
    @property
    def cw(self) -> float:
        """The exact (fractional) width of a character: a rounded one lets the text drift from its marks along a line at 175%."""
        return max(1.0, QFontMetricsF(self.font()).horizontalAdvance("M"))

    @property
    def lh(self) -> int:
        return self.fontMetrics().height() + 2

    @property
    def visible_lines(self) -> int:
        return max(1, self.viewport().height() // self.lh)

    @property
    def total(self) -> int:
        return self.source.line_count if self.source else 0

    def gutter(self) -> int:
        digits = max(3, len(str(max(self.total, 1))))
        return int(digits * self.cw) + 14

    def _room_rows(self) -> int:
        return -(-max(0, self.bottom_room()) // self.lh)          # whole lines, rounded up

    def _budget(self) -> int:
        """Rows of text shown when scrolled to the end (the rest is the room left for the floating bar)."""
        return max(1, self.visible_lines - self._room_rows())

    # word wrap -------------------------------------------------------------------------------
    def set_wrap(self, on: bool) -> None:
        """Word wrap on or off. The top line stays the top line."""
        on = bool(on)
        if on == self.wrap:
            return
        self.wrap = on
        self.top_row = 0
        self._wrapped.clear()
        self._max_vcols = 0
        hbar = self.horizontalScrollBar()
        hbar.setValue(0)
        if on:
            hbar.setRange(0, 0)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff if on else Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.refresh_counts()

    def _cols(self) -> int:
        return max(8, int((self.viewport().width() - self.gutter() - self.cw / 2) // self.cw))

    def _line_rows(self, n: int) -> tuple:
        """``(expanded text, rows)`` of line ``n``: one row of the whole line without wrap."""
        text = self.source.line(n) if self.source else ""
        if not self.wrap:
            expanded = text.expandtabs(TAB)
            return expanded, [(0, len(expanded))]
        cols = self._cols()
        if cols != self._wrap_cols:
            self._wrapped.clear()
            self._wrap_cols = cols
        hit = self._wrapped.get(n)
        if hit is None or hit[2] != text:
            if len(self._wrapped) > CACHE_LINES:
                self._wrapped.clear()
            expanded = text.expandtabs(TAB)
            hit = (expanded, wrap_rows(expanded, cols), text)
            self._wrapped[n] = hit
        return hit[0], hit[1]

    def _count(self, n: int) -> int:
        return len(self._line_rows(n)[1]) if self.wrap else 1

    def _rows_from(self, line: int, row: int, limit: int) -> int:
        """Screen rows from ``row`` of ``line`` to the end of the file, counted up to ``limit``."""
        acc = self._count(line) - row
        n = line + 1
        while acc < limit and n < self.total:
            acc += self._count(n)
            n += 1
        return acc

    def _wrap_max_top(self) -> int:
        """The last top line with word wrap: the first line from which the rest of the file fits the window."""
        budget, t, acc = self._budget(), self.total, 0
        while t > 0 and acc + self._count(t - 1) <= budget:
            t -= 1
            acc += self._count(t)
        return max(0, min(t, self.total - 1))

    def layout(self) -> list:
        """The screen rows from the top, as ``(line, start, end)`` visual columns: a row more than fits, for the cut-off one at
        the bottom. Without wrap a row is a whole line."""
        rows, n, skip = [], self.top, (self.top_row if self.wrap else 0)
        want = self.visible_lines + 1
        while len(rows) < want and n < self.total:
            parts = self._line_rows(n)[1]
            for v0, v1 in parts[skip:]:
                rows.append((n, v0, v1))
                if len(rows) >= want:
                    break
            skip = 0
            n += 1
        return rows

    def _set_top(self, line: int, row: int = 0) -> None:
        bar = self.verticalScrollBar()
        line = max(bar.minimum(), min(line, bar.maximum()))
        row = max(0, min(row, self._count(line) - 1)) if self.wrap and self.source else 0
        if bar.value() == line:
            self.top, self.top_row = line, row
            self.viewport().update()
            self.changed.emit()
        else:
            self._pending_row = row
            bar.setValue(line)

    def step_rows(self, k: int) -> None:
        """With word wrap: scroll ``k`` screen rows down (or up when negative); without it, ``k`` lines."""
        if not self.wrap or self.source is None:
            self.verticalScrollBar().setValue(self.top + k)
            return
        line, row = self.top, self.top_row
        if k > 0:
            budget = self._budget()
            k = min(k, max(0, self._rows_from(line, row, budget + k) - budget))
            for _ in range(k):
                if row + 1 < self._count(line):
                    row += 1
                else:
                    line, row = line + 1, 0
        else:
            for _ in range(-k):
                if row > 0:
                    row -= 1
                elif line > 0:
                    line -= 1
                    row = self._count(line) - 1
                else:
                    break
        self._set_top(line, row)

    # contents ------------------------------------------------------------------------------
    def set_source(self, source: Optional[TextSource]) -> None:
        self.source = source
        self.top = self.top_row = 0
        self._wrapped.clear()
        self.anchor = self.head = self.match = None
        self._max_vcols = 0
        self.refresh_counts()
        self.verticalScrollBar().setValue(0)

    def refresh_counts(self) -> None:
        bar = self.verticalScrollBar()
        if self.wrap:
            bar.setRange(0, self._wrap_max_top())
        else:
            bar.setRange(0, max(0, self.total - self.visible_lines + self._room_rows()))
        bar.setPageStep(self.visible_lines)
        bar.setSingleStep(1)
        self.viewport().update()
        self.changed.emit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.refresh_counts()

    def _scrolled(self, value: int) -> None:
        self.top = value
        self.top_row, self._pending_row = self._pending_row, 0
        self.viewport().update()
        self.changed.emit()

    def _row_of(self, n: int, col: int) -> int:
        """Which screen row of line ``n`` holds character ``col``."""
        if not self.wrap:
            return 0
        v = vcol_of(self.source.line(n), col) if self.source else 0
        rows = self._line_rows(n)[1]
        for i, (_v0, v1) in enumerate(rows):
            if v < v1:
                return i
        return len(rows) - 1

    def is_shown(self, n: int, col: int = 0) -> bool:
        """Whether character ``col`` of line ``n`` is on one of the whole rows in the window."""
        if not self.wrap:
            return self.top <= n < self.top + self.visible_lines
        r = self._row_of(n, col)
        v0 = self._line_rows(n)[1][r][0]
        return any(line == n and start == v0 for line, start, _e in self.layout()[:self.visible_lines])

    def goto_line(self, n: int, center: bool = True, col: int = 0) -> None:
        n = max(0, min(n, max(0, self.total - 1)))
        if not self.wrap:
            target = n - self.visible_lines // 2 if center else n
            self.verticalScrollBar().setValue(max(0, target))
            return
        row = self._row_of(n, col)
        above = self.visible_lines // 2 if center else 0
        if row >= above:                         # deep inside a tall line: start in the line itself
            self._set_top(n, row - above)
            return
        t, acc = n, row
        while t > 0 and acc + self._count(t - 1) <= above:
            t -= 1
            acc += self._count(t)
        self._set_top(t, 0)

    def scroll_to_end(self) -> None:
        bar = self.verticalScrollBar()
        if not self.wrap or self.source is None or self.total == 0:
            bar.setValue(bar.maximum())
            return
        top = bar.maximum()
        budget = self._budget()
        extra = self._rows_from(top, 0, budget + self._count(top)) - budget     # a last line taller than the window
        self._set_top(top, max(0, extra) if top == self.total - 1 else 0)

    def at_end(self) -> bool:
        bar = self.verticalScrollBar()
        if bar.value() < bar.maximum():
            return False
        if not self.wrap or self.source is None or self.total == 0:
            return True
        return self._rows_from(self.top, self.top_row, self._budget() + 1) <= self._budget()

    def show_match(self, line: int, col: int, length: int) -> None:
        self.match = (line, col, length)
        if not self.is_shown(line, col):
            self.goto_line(line, col=col)
        if not self.wrap:
            text = self.source.line(line) if self.source else ""
            x0 = vcol_of(text, col) * self.cw
            view_w = self.viewport().width() - self.gutter()
            h = self.horizontalScrollBar()
            if x0 < h.value() or x0 + length * self.cw > h.value() + view_w:
                h.setValue(int(max(0, x0 - view_w // 3)))
        self.viewport().update()
        self.changed.emit()

    def clear_match(self) -> None:
        self.match = None
        self.viewport().update()

    # selection -------------------------------------------------------------------------------
    def has_selection(self) -> bool:
        return self.anchor is not None and self.head is not None and self.anchor != self.head

    def select_all(self) -> None:
        """Ctrl+A: every line, as a normal (not vertical) selection. A copy of a huge file is still cut at COPY_LIMIT."""
        if self.source is None or self.total == 0:
            return
        last = self.total - 1
        self.block = False
        self.anchor, self.head = (0, 0), (last, len(self.source.line(last)))
        self.viewport().update()
        self.changed.emit()

    def clear_selection(self) -> None:
        self.anchor = self.head = None
        self.viewport().update()
        self.changed.emit()

    def _ordered(self) -> tuple:
        a, h = self.anchor, self.head
        return (a, h) if a <= h else (h, a)

    def line_range(self, n: int) -> Optional[tuple]:
        """The selected character range ``(start, end)`` on line ``n``, or None."""
        if not self.has_selection() or self.source is None:
            return None
        text = self.source.line(n)
        if self.block:
            l0, l1 = sorted((self.anchor[0], self.head[0]))
            if not l0 <= n <= l1:
                return None
            va = vcol_of(self.source.line(self.anchor[0]), self.anchor[1])
            vh = vcol_of(self.source.line(self.head[0]), self.head[1])
            v0, v1 = sorted((va, vh))
            c0, c1 = col_of_vcol(text, v0), col_of_vcol(text, v1)
            return (c0, c1)
        (l0, c0), (l1, c1) = self._ordered()
        if not l0 <= n <= l1:
            return None
        start = c0 if n == l0 else 0
        end = c1 if n == l1 else len(text) + 1       # the +1 paints the line break
        return (start, end)

    def selected_text(self) -> str:
        if not self.has_selection() or self.source is None:
            return ""
        (l0, _), (l1, _) = self._ordered()
        parts, size = [], 0
        for n in range(l0, l1 + 1):
            rng = self.line_range(n)
            text = self.source.line(n)
            piece = text[rng[0]:rng[1]] if rng else ""
            parts.append(piece)
            size += len(piece) + 1
            if size > COPY_LIMIT:
                break
        return "\n".join(parts)

    def copy(self) -> None:
        text = self.selected_text()
        if text:
            QGuiApplication.clipboard().setText(text)

    # mouse -----------------------------------------------------------------------------------
    def _pos_to_cell(self, pos: QPoint) -> tuple:
        if not self.wrap:
            line = min(max(self.top + pos.y() // self.lh, 0), max(0, self.total - 1))
            text = self.source.line(line) if self.source else ""
            vcol = max(0, int((pos.x() - self.gutter() + self.horizontalScrollBar().value() + self.cw / 2) // self.cw))
            return line, col_of_vcol(text, vcol)
        rows = self.layout()
        if not rows:
            return max(0, min(self.top, self.total - 1)), 0
        line, v0, v1 = rows[min(max(pos.y() // self.lh, 0), len(rows) - 1)]
        vcol = v0 + max(0, int((pos.x() - self.gutter() + self.cw / 2) // self.cw))
        text = self.source.line(line)
        return line, col_of_vcol(text, min(vcol, v1))

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self.source is None:
            return
        self.setFocus()
        self.block = bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
        cell = self._pos_to_cell(event.position().toPoint())
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier and self.anchor is not None:
            self.head = cell
        else:
            self.anchor = self.head = cell
        self.viewport().update()
        self.changed.emit()

    def mouseMoveEvent(self, event) -> None:
        if not (event.buttons() & Qt.MouseButton.LeftButton) or self.anchor is None:
            return
        pos = event.position().toPoint()
        if pos.y() < 0:
            self.step_rows(-1)
        elif pos.y() > self.viewport().height():
            self.step_rows(1)
        self.head = self._pos_to_cell(pos)
        self.viewport().update()
        self.changed.emit()

    def wheelEvent(self, event) -> None:
        """With word wrap the wheel moves screen rows (three a notch), so a tall line does not jump past at once."""
        if not self.wrap or event.modifiers() != Qt.KeyboardModifier.NoModifier:
            super().wheelEvent(event)
            return
        self._wheel_rest += event.angleDelta().y()
        notches = int(self._wheel_rest / 120)
        if notches:
            self._wheel_rest -= notches * 120
            self.step_rows(-3 * notches)
        event.accept()

    # keyboard --------------------------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:
        key, mods = event.key(), event.modifiers()
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        alt = bool(mods & Qt.KeyboardModifier.AltModifier)
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        bar = self.verticalScrollBar()
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy()
        elif event.matches(QKeySequence.StandardKey.SelectAll):
            self.select_all()
        elif key == Qt.Key.Key_Escape and self.has_selection():
            self.clear_selection()
        elif shift and key in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Home,
                               Qt.Key.Key_End) and self.source is not None:
            self._extend(key, block=alt)
        elif key == Qt.Key.Key_Down:
            self.step_rows(1)
        elif key == Qt.Key.Key_Up:
            self.step_rows(-1)
        elif key == Qt.Key.Key_PageDown:
            self.step_rows(self.visible_lines - 1)
        elif key == Qt.Key.Key_PageUp:
            self.step_rows(-(self.visible_lines - 1))
        elif key == Qt.Key.Key_Home and ctrl:
            self._set_top(0, 0)
            self.horizontalScrollBar().setValue(0)
        elif key == Qt.Key.Key_End and ctrl:
            self.scroll_to_end()
        elif key == Qt.Key.Key_Home:
            self.horizontalScrollBar().setValue(0)
        elif key == Qt.Key.Key_Left:
            h = self.horizontalScrollBar()
            h.setValue(int(h.value() - 8 * self.cw))
        elif key == Qt.Key.Key_Right:
            h = self.horizontalScrollBar()
            h.setValue(int(h.value() + 8 * self.cw))
        else:
            super().keyPressEvent(event)

    def _extend(self, key, block: bool) -> None:
        """Shift+arrow grows the selection from the caret; with Alt it is a vertical (block) selection."""
        if self.head is None:
            self.anchor = self.head = (self.top, 0)
        self.block = block
        line, col = self.head
        text = self.source.line(line)
        if key == Qt.Key.Key_Left:
            col = max(0, col - 1)
        elif key == Qt.Key.Key_Right:
            col = col + 1 if block else min(len(text), col + 1)
        elif key == Qt.Key.Key_Up:
            line = max(0, line - 1)
            col = col_of_vcol(self.source.line(line), vcol_of(text, col))
        elif key == Qt.Key.Key_Down:
            line = min(self.total - 1, line + 1)
            col = col_of_vcol(self.source.line(line), vcol_of(text, col))
        elif key == Qt.Key.Key_Home:
            col = 0
        elif key == Qt.Key.Key_End:
            col = len(text)
        self.head = (line, col)
        if not self.is_shown(line, col):
            self.goto_line(line, col=col)
        self.viewport().update()
        self.changed.emit()

    # painting --------------------------------------------------------------------------------
    def paintEvent(self, event) -> None:
        p = QPainter(self.viewport())
        t = theme.current()
        p.fillRect(self.viewport().rect(), QColor(t["bg"]))
        if self.source is None:
            return
        cw, lh, gut = self.cw, self.lh, self.gutter()
        hoff = 0 if self.wrap else self.horizontalScrollBar().value()
        p.setFont(self.font())
        ascent = self.fontMetrics().ascent() + 1
        w, h = self.viewport().width(), self.viewport().height()
        p.fillRect(QRect(0, 0, gut - 6, h), QColor(t["card"]))
        longest = self._max_vcols
        rows = self.layout()
        ends = not rows or (rows[-1][0] == self.total - 1 and rows[-1][2] == len(self._line_rows(self.total - 1)[0]))
        end_y = len(rows) * lh if ends else h               # below the last line: the room left for the bar, a shade apart to show the end
        if end_y < h:
            p.fillRect(QRect(0, max(0, end_y), w, h - max(0, end_y)), QColor(t["card"]))
        for i, (n, v0, v1) in enumerate(rows):
            y = i * lh
            text = self.source.line(n)
            expanded = self._line_rows(n)[0]
            last_row = v1 >= len(expanded)
            longest = max(longest, len(expanded))
            x_of = lambda v, _v0=v0: gut + (v - _v0) * cw - hoff          # noqa: E731
            rng = self.line_range(n)
            if rng is not None:
                vs = vcol_of(text, rng[0])
                ve = vcol_of(text, min(rng[1], len(text))) + (1 if rng[1] > len(text) else 0)
                s, e = max(vs, v0), min(ve, v1 + (1 if last_row else 0))
                if e > s or (self.block and v0 <= vs <= v1 and (last_row or vs < v1)):
                    wash = QColor(t["accent"])
                    wash.setAlpha(90)             # a see-through wash keeps the text readable in both schemes
                    p.fillRect(QRectF(x_of(s), y, max((e - s) * cw, cw / 2 if self.block else 0), lh), wash)
            mark = None
            if self.match and self.match[0] == n:
                mv = vcol_of(text, self.match[1])
                ms, me = max(mv, v0), min(mv + self.match[2], v1)
                if me > ms:
                    mark = QRectF(x_of(ms), y, (me - ms) * cw, lh)
                    p.fillRect(mark, QColor(t["accent"]))
            piece = expanded[v0:v1]
            p.setClipRect(QRect(gut, 0, max(0, w - gut), h))
            p.setPen(QColor(t["fg"]))
            p.drawText(QPointF(x_of(v0), y + ascent), piece)
            if mark is not None:
                p.setClipRect(mark.intersected(QRectF(gut, 0, max(0, w - gut), h)))
                p.setPen(QColor(t["accent_fg"]))
                p.drawText(QPointF(x_of(v0), y + ascent), piece)
            p.setClipping(False)
            if v0 == 0:
                p.setPen(QColor(t["dim"]))
                label = str(n + 1)
                p.drawText(QPointF(gut - 10 - len(label) * cw, y + ascent), label)
        if not self.wrap and longest != self._max_vcols:
            self._max_vcols = longest
            hbar = self.horizontalScrollBar()
            hbar.setRange(0, int(max(0, longest * cw - (w - gut) + cw * 2)))
            hbar.setPageStep(max(1, w - gut))
