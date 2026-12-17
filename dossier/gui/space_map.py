"""View > Space Map: what fills a folder or a drive, as blocks as big as what they hold (the owner, 2026-12-10, 110A-113C).

A tab in the panel (the owner, 2026-12-10, correcting 111A's own window: "I wanted to open in one of the panes, like a tab",
then "B, tab only shows the map"): the map takes the place of the file list. Every folder is a block as big as what it holds,
with its name and size on it and the biggest blocks' own folders drawn inside them. A click on a folder's block goes into it;
Backspace goes back up. The tab keeps its folder, so the address bar, Back and the history follow the map, and a folder
outside the map turns the tab back into a list. A Colour switch shows folders or kinds of file (with a legend). The biggest
boxes, the ones with room, can list their biggest files inside themselves (right-click > List the Biggest Files Here; the
owner, 2026-12-10: "you can right-click there and ask for the files to be listed. Only the biggest boxes have room for
that. Do NOT mix the other pane into this"). While the map shows, the file commands have nothing to act on: no command can
reach the hidden list.

gdu reads the disk on a thread (the window's thread never touches the disk); the core is ``core/spacemap.py``. Nothing in
the map changes the disk. Without gdu there is no map (112B): Windows offers the pinned build for download into the settings
folder, elsewhere the user is told how to install it. Not administrator, gdu walks the folders; Read Faster asks for
administrator rights and reads the drive's file table instead (113C). A map tab comes back after a restart as its folder.
"""
from __future__ import annotations

import os
import time
from typing import Optional

from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMenu, QPushButton, QSizePolicy, QToolTip, QVBoxLayout, QWidget

from ..core import spacemap
from ..core.platform import IS_WINDOWS, has_scheme, is_elevated
from ..core.progress import CancelToken
from ..core.sizefmt import human_size
from ..core.worker import JobRunner
from .background import run_in_background

# the colours of Ianitor's map: amber, blue, lilac, then more of the same lightness; small files grey; the text near black
FOLDER_COLOURS = ("#E8A33D", "#9FB7E0", "#B9A7D6", "#8FC79A", "#E0A3A3", "#D6C27A", "#7FC4C4", "#C9A3C9")
GREY = "#A5ACBA"
INK = "#12171F"
KIND_COLOURS = {"Videos": "#E07B6A", "Pictures": "#E8C35A", "Music": "#C3A6DA", "Documents": "#9FB7E0", "Disk images": "#7FC4C4",
                "Archives": "#D6A57A", "Programs": "#8FC79A", "System": "#B4BCCB", "AI models": "#E8A33D", "Code": "#C9A3C9",
                "Web": "#A3C9E0", "Fonts": "#D8B4A0", "No extension": "#C8BFA8", "Other": "#D9D4C7", spacemap.SMALL: GREY}
SETTING_GDU = "spacemap/gdu"           # a gdu chosen by hand (none by default)
LIST_ROOM = (220, 150)                 # a box this big or bigger can list its biggest files (width, height)


def size_text(n: float) -> str:
    return human_size(n, long=True, whole_from=10)


def tint(colour: str, share: float) -> QColor:
    """The colour mixed with ``share`` of white: the blocks drawn inside a block."""
    c = QColor(colour)
    return QColor(int(c.red() + (255 - c.red()) * share), int(c.green() + (255 - c.green()) * share),
                  int(c.blue() + (255 - c.blue()) * share))


def kind_colour(kind: str) -> str:
    return KIND_COLOURS.get(kind, GREY)


def map_icon(colour: str, size: int = 16) -> QIcon:
    """The Space map's icon, drawn in ``colour``: a frame cut into a big block and smaller ones, as the map is."""
    icon = QIcon()
    for scale in (1, 2):
        pix = QPixmap(size * scale, size * scale)
        pix.setDevicePixelRatio(scale)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        u = size / 16.0
        pen = QPen(QColor(colour), 1.5 * u)
        p.setPen(pen)
        p.drawRoundedRect(QRectF(1.5 * u, 2.5 * u, 13 * u, 11 * u), 1.5 * u, 1.5 * u)
        p.drawLine(QPointF(8.5 * u, 2.5 * u), QPointF(8.5 * u, 13.5 * u))
        p.drawLine(QPointF(8.5 * u, 7.5 * u), QPointF(14.5 * u, 7.5 * u))
        p.drawLine(QPointF(11.5 * u, 7.5 * u), QPointF(11.5 * u, 13.5 * u))
        p.end()
        icon.addPixmap(pix)
    return icon


class MapView(QWidget):
    """The blocks. ``entered(node)``: a folder's block was clicked; ``menu_wanted(node, box, global_pos)``: right-clicked,
    ``box`` the big box the click was in when that box has room to list its files (else None)."""

    entered = pyqtSignal(object)
    menu_wanted = pyqtSignal(object, object, object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.node: Optional[spacemap.Node] = None
        self.by_kind = False
        self.message = ""
        self.listed: set = set()                 # folder paths whose box lists its biggest files (the tab's MapTab.listed)
        self.hits: list = []                     # (QRectF, target node, depth, drawn node, name)
        self.roomy: list = []                    # (QRectF, folder node) of the boxes big enough to list their files
        self._files: dict = {}                   # id(folder node) -> its named files, biggest first
        self.setMouseTracking(True)
        self.setMinimumSize(320, 240)
        self.bold = QFont(self.font())
        self.bold.setBold(True)

    def show_node(self, node: Optional[spacemap.Node], message: str = "") -> None:
        if node is not self.node:
            self._files = {}
        self.node = node
        self.message = message
        self.update()

    def colour_of(self, item: spacemap.Node, index: int) -> str:
        if item.is_lump:
            return GREY
        if self.by_kind:
            return kind_colour(spacemap.main_kind(item))
        return FOLDER_COLOURS[index % len(FOLDER_COLOURS)]

    def paintEvent(self, event) -> None:
        self.hits = []
        self.roomy = []
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        back = self.palette().color(self.backgroundRole())
        p.fillRect(self.rect(), back)
        items = spacemap.items(self.node) if self.node is not None else []
        if not items:
            p.setPen(self.palette().color(self.foregroundRole()))
            text = self.message or ("Nothing was read here." if self.node is not None else "")
            p.drawText(QRectF(self.rect()).adjusted(20, 20, -20, -20), int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), text)
            p.end()
            return
        area = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        rects = spacemap.squarify([i.size for i in items], area.x(), area.y(), area.width(), area.height())
        line = QFontMetrics(self.bold).height()
        for i, (item, r) in enumerate(zip(items, rects)):
            rect = QRectF(*r)
            colour = self.colour_of(item, i)
            end = spacemap.chain_end(item) if item.is_dir else item
            name = spacemap.chain_name(item) if end is not item else spacemap.show_name(item)
            self._block(p, rect, item, QColor(colour), back, 0, name, end)
            if end.is_dir and rect.width() >= LIST_ROOM[0] and rect.height() >= LIST_ROOM[1]:
                self.roomy.append((rect, end))
                if spacemap.node_path(end) in self.listed:          # this box lists its biggest files
                    self._file_list(p, rect.adjusted(6, line * 2 + 8, -6, -6), end, QColor(colour))
                    continue
            # the biggest blocks' own folders inside them
            if end.is_dir and end.children and rect.width() >= 90 and rect.height() >= 70:
                kids = spacemap.items(end)
                inner = rect.adjusted(6, line * 2 + 8, -6, -6)
                if inner.width() > 20 and inner.height() > 20:
                    kr = spacemap.squarify([k.size for k in kids], inner.x(), inner.y(), inner.width(), inner.height())
                    for j, (kid, k) in enumerate(zip(kids, kr)):
                        if kid.is_lump:
                            fill = tint(GREY, 0.3)
                        elif self.by_kind:
                            fill = tint(kind_colour(spacemap.main_kind(kid)), 0.4)
                        else:
                            fill = tint(colour, 0.4)
                        kend = spacemap.chain_end(kid) if kid.is_dir else kid
                        kname = spacemap.chain_name(kid) if kend is not kid else spacemap.show_name(kid)
                        self._block(p, QRectF(*k), kid, fill, QColor(colour), 1, kname, kend)
        p.end()

    def files_of(self, folder: spacemap.Node) -> list:
        """The files gdu named below ``folder``, biggest first (kept while the same folder is shown)."""
        files = self._files.get(id(folder))
        if files is None:
            files = self._files[id(folder)] = spacemap.kind_files(folder, None, top=10 ** 9)
        return files

    def _file_list(self, p: QPainter, area: QRectF, folder: spacemap.Node, colour: QColor) -> None:
        """A big box's biggest files, one a line: the name (below the box's folder) and its size, as many as there is room
        for, then how many more and what they hold."""
        if area.width() < 40 or area.height() < 20:
            return
        path = QPainterPath()
        path.addRoundedRect(area, 4, 4)
        p.fillPath(path, QColor(tint(colour.name(), 0.55)))
        fm = QFontMetrics(self.font())
        row = fm.height() + 3
        files = self.files_of(folder)
        base = spacemap.node_path(folder)
        rows = max(1, int((area.height() - 6) // row))
        shown = files if len(files) <= rows else files[:rows - 1]
        p.setFont(self.font())
        p.setPen(QColor(INK))
        y = area.y() + 3
        left, width = area.x() + 6, area.width() - 12
        flags = int(Qt.TextFlag.TextSingleLine | Qt.AlignmentFlag.AlignVCenter)
        for f in shown:
            name = spacemap.node_path(f)[len(base):].lstrip("\\/") or f.name
            size = size_text(f.size)
            size_w = fm.horizontalAdvance(size) + 10
            line = QRectF(left, y, width, row)
            p.drawText(QRectF(left, y, width - size_w, row), int(Qt.AlignmentFlag.AlignLeft) | flags,
                       fm.elidedText(name, Qt.TextElideMode.ElideMiddle, int(width - size_w)))
            p.drawText(line, int(Qt.AlignmentFlag.AlignRight) | flags, size)
            self.hits.append((line, f, 1, f, name))
            y += row
        rest = files[len(shown):]
        if rest:
            text = f"and {len(rest):,} more files, {size_text(sum(f.size for f in rest))}"
        elif not files:
            text = "No file here is big enough to be named: they are counted in Small files"
        else:
            text = ""
        if text:
            p.drawText(QRectF(left, y, width, row), int(Qt.AlignmentFlag.AlignLeft) | flags,
                       fm.elidedText(text, Qt.TextElideMode.ElideRight, int(width)))

    def box_at(self, pos: QPointF):
        """The big box (a folder node) at ``pos`` that has room to list its files, or None."""
        return next((node for r, node in self.roomy if r.contains(pos)), None)

    def _block(self, p: QPainter, r: QRectF, item, fill: QColor, edge: QColor, depth: int, name: str, target) -> None:
        if r.width() < 2 or r.height() < 2:
            return
        path = QPainterPath()
        path.addRoundedRect(r, 4, 4)
        p.fillPath(path, fill)
        p.setPen(QPen(edge, 2))
        p.drawPath(path)
        self.hits.append((r, target, depth, item, name))
        fm = QFontMetrics(self.bold)
        line = fm.height()
        if r.width() < 34 or r.height() < line + 2:
            return
        p.setPen(QColor(INK))
        text_rect = r.adjusted(6, 3, -5, -2)
        size = size_text(item.size)
        flags = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextSingleLine)
        if r.height() >= line * 2 + 6:
            p.setFont(self.bold)
            p.drawText(text_rect, flags, fm.elidedText(name, Qt.TextElideMode.ElideRight, int(text_rect.width())))
            p.setFont(self.font())
            p.drawText(text_rect.adjusted(0, line, 0, 0), flags, size)
        else:
            p.setFont(self.bold)
            p.drawText(text_rect, flags, fm.elidedText(f"{name}  {size}", Qt.TextElideMode.ElideRight, int(text_rect.width())))
        p.setFont(self.font())

    def hit(self, pos: QPointF):
        """The block under ``pos``: an inner one before the block it sits in."""
        best = None
        for h in self.hits:
            if h[0].contains(pos) and (best is None or h[2] > best[2]):
                best = h
        return best

    def tip(self, h) -> str:
        _r, target, _depth, item, name = h
        if item.is_lump:
            return (f"{size_text(item.size)} in {int(item.count):,} small files and folders in "
                    f"{spacemap.node_path(item.parent)}")
        path = spacemap.node_path(target)
        if not target.is_dir:
            return f"{path}\n{size_text(item.size)}, a file"
        return f"{path}\n{size_text(item.size)} in {int(item.count):,} files. Click to go into it"

    def event(self, e) -> bool:
        if e.type() == QEvent.Type.ToolTip:
            h = self.hit(e.position()) if hasattr(e, "position") else self.hit(QPointF(e.pos()))
            if h is None:
                QToolTip.hideText()
            else:
                QToolTip.showText(e.globalPos(), self.tip(h), self)
            return True
        return super().event(e)

    def folder_at(self, pos: QPointF):
        """The folder a click at ``pos`` goes into: the block's own, or for a file or small files drawn inside a folder's
        block, that folder; None on a file of the folder shown."""
        h = self.hit(pos)
        if h is None:
            return None
        if h[1].is_dir:
            return h[1]
        outer = next((o for o in self.hits if o[2] == 0 and o[0].contains(pos)), None)
        return outer[1] if outer is not None and outer[1].is_dir else None

    def mouseMoveEvent(self, e) -> None:
        on = self.folder_at(e.position()) is not None
        self.setCursor(Qt.CursorShape.PointingHandCursor if on else Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, e) -> None:
        h = self.hit(e.position())
        if h is None:
            return
        folder = self.folder_at(e.position())
        if e.button() == Qt.MouseButton.LeftButton and folder is not None:
            self.entered.emit(folder)
        elif e.button() == Qt.MouseButton.RightButton:
            self.menu_wanted.emit(h[1] if not h[3].is_lump else h[3], self.box_at(e.position()), e.globalPosition().toPoint())


class MapTab:
    """What one map tab knows: the folder it maps, gdu's reading of it, and the reading under way."""

    def __init__(self, root: str) -> None:
        self.root = root
        self.scan: Optional[spacemap.Scan] = None
        self.lean: Optional[bool] = None
        self.job = None
        self.cancel: Optional[CancelToken] = None
        self.elevated = False                 # the reading under way (or the last one) asked for administrator rights
        self.started = 0.0
        self.share: Optional[float] = None    # how far the list gdu wrote has been read, once gdu is done
        self.failed = ""                      # why the last reading failed ("" when it did not)
        self.note = ""                        # a line about the last reading (stopped, prompt answered No)
        self.finished_at = ""
        self.by_kind = False                  # the Colour switch: kinds of file rather than folders
        self.listed: set = set()              # the big boxes (folder paths) that list their biggest files, not their folders

    @property
    def reading(self) -> bool:
        return self.job is not None

    def stop(self) -> None:
        if self.cancel is not None:
            self.cancel.cancel()


class MapPane(QWidget):
    """The map tab's face, in the panel's place of the file list: a bar (Colour, Read Again, Read Faster), the map, the
    legend of the kinds of file, and a line on how it was read. A big box's right-click lists its biggest files inside it. ``go_to(path)``: the panel is to show that folder
    (the map follows the panel's folder, so the address bar, Back and the history work as for any tab)."""

    go_to = pyqtSignal(str)

    def __init__(self, panel=None) -> None:
        super().__init__()
        self.panel = panel
        self.host = None                       # the window: reads and stops gdu
        self.state: Optional[MapTab] = None
        self.path = ""
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        # in the panel's stack beside the list: the map's buttons must never make the panel wider than the list would be
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 2)
        layout.setSpacing(4)
        bar = QHBoxLayout()
        self.up_button = self._button(chr(0x2191) + " ..", "Go up to the folder above", self.up)
        bar.addWidget(self.up_button)
        bar.addStretch(1)                                  # the up arrow stands left, as the list's ".." row does; the buttons stand right
        self.colour_button = self._button("Colour: Folders", "Switch the colours of the blocks between folders and kinds of file",
                                          self.switch_colour)
        self.read_button = self._button("Read Again", "Read the folder again with gdu", self.read_or_stop)
        self.faster_button = self._button("Read Faster (asks for administrator)",
                                          "Read the drive again from its NTFS file table ($MFT), several times faster than walking the "
                                          "folders. Windows asks for administrator rights first; gdu only reads",
                                          lambda: self.host.read_space_map(self.state, elevated=True) if self.host else None)
        for b in (self.colour_button, self.read_button, self.faster_button):
            bar.addWidget(b)
        layout.addLayout(bar)
        self.map = MapView()
        self.map.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.map.entered.connect(self.go_into)
        self.map.menu_wanted.connect(self._block_menu)
        layout.addWidget(self.map, 1)
        self.legend = QLabel()
        self.legend.setTextFormat(Qt.TextFormat.RichText)
        self.legend.setWordWrap(True)
        self.legend.hide()
        layout.addWidget(self.legend)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self._clock = QTimer(self)
        self._clock.setInterval(1000)
        self._clock.timeout.connect(self.refresh)

    def _button(self, text: str, tip: str, slot) -> QPushButton:
        b = QPushButton(text)
        b.setToolTip(tip)
        b.setAutoDefault(False)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.clicked.connect(lambda _c=False: slot())
        return b

    # what the panel asks of the view it shows ---------------------------------------------------------------------------------
    def viewport(self):
        return self

    def scrollToTop(self) -> None:
        pass

    def scrollTo(self, *_args) -> None:
        pass

    def _set_drop_row(self, *_args) -> None:
        pass

    def focusInEvent(self, e) -> None:
        super().focusInEvent(e)
        if self.panel is not None:
            self.panel.activated.emit(self.panel)

    def mousePressEvent(self, e) -> None:
        self.setFocus()
        super().mousePressEvent(e)

    # showing -----------------------------------------------------------------------------------------------------------------
    def show_state(self, state: MapTab, path: str) -> None:
        self.state = state
        self.path = path
        self.map.by_kind = getattr(state, "by_kind", False)
        self.map.listed = state.listed
        self.refresh()

    def node(self) -> Optional[spacemap.Node]:
        if self.state is None or self.state.scan is None:
            return None
        return spacemap.find_node(self.state.scan.root, self.path)

    def refresh(self) -> None:
        s = self.state
        if s is None:
            return
        node = self.node()
        if s.reading:
            self._clock.start()
            text = self.reading_text()
            self.map.show_node(node, "" if node is not None else text)
            self.status.setText(text.replace("\n", " "))
        else:
            self._clock.stop()
            failed = f"gdu could not read {s.root}:\n{s.failed}" if s.failed else ""
            self.map.show_node(node, failed)
            self.status.setText(" ".join(t for t in (s.note, self.status_text()) if t) if not failed or node is not None
                                else failed.replace("\n", " "))
        self.colour_button.setText("Colour: Kinds of File" if self.map.by_kind else "Colour: Folders")
        self._fill_legend(node)
        self.read_button.setText("Stop" if s.reading else "Read Again")
        self.read_button.setToolTip("Stop reading" if s.reading else "Read the folder again with gdu")
        self.colour_button.setEnabled(node is not None)
        # 113C: walking because this Dossier is not administrator; the file table is only read on a drive of this Windows
        scan = s.scan
        self.faster_button.setVisible(IS_WINDOWS and scan is not None and bool(s.lean) and scan.source == "walk" and not is_elevated())
        self.faster_button.setEnabled(not s.reading)

    def reading_text(self) -> str:
        s = self.state
        if s.share is not None:
            return f"Sorting what gdu found in {s.root} ... {int(100 * s.share)}%"
        seconds = int(time.monotonic() - s.started)
        if s.elevated:
            return (f"Reading {s.root} from the drive's file table with gdu ... {seconds} s\n"
                    "Windows asks for administrator rights first. Nothing on the disk is changed.")
        return (f"Reading {s.root} with gdu ... {seconds} s\n"
                "A whole drive can take a minute or more; nothing on it is changed.")

    def status_text(self) -> str:
        s = self.state
        scan = s.scan if s is not None else None
        if scan is None:
            return ""
        took = f"{max(1, round(scan.seconds))} s"
        if scan.source == "mft":
            how = f"Read from the drive's file table ($MFT) in {took}"
        elif scan.source == "walk":
            how = f"Read by walking the folders in {took}"
        else:
            how = f"Read by gdu in {took}"
        root = scan.root
        text = (f"{how}, at {s.finished_at}: {size_text(root.size)} in {int(root.count):,} files. Click a folder to go into it, "
                "Backspace to go back up, right-click a big box to list its biggest files. Nothing here changes the disk.")
        if scan.error:
            text += f" Part of gdu's list could not be read ({scan.error})."
        return text

    def _fill_legend(self, node) -> None:
        if not self.map.by_kind or node is None:
            self.legend.hide()
            return
        kinds = []
        for item in spacemap.items(node):
            k = spacemap.main_kind(item)
            if k not in kinds:
                kinds.append(k)
        self.legend.setText("&nbsp;&nbsp; ".join(f'<span style="color:{kind_colour(k)}">&#9632;</span>&nbsp;{k}' for k in kinds))
        self.legend.show()

    # acting -----------------------------------------------------------------------------------------------------------------
    def go_into(self, node) -> None:
        if node is not None and node.is_dir:
            self.go_to.emit(spacemap.node_path(spacemap.chain_end(node)))

    def up(self) -> None:
        """The arrow in the bar, as the list's ".." row: one folder up inside the map; above the map's own top the panel goes up and the
        tab turns back into a list."""
        if not self.go_up() and self.panel is not None:
            self.panel.go_up()

    def go_up(self) -> bool:
        node = self.node()
        if node is None:
            return False
        target = spacemap.up_target(node, self.state.scan.root)
        if target is None:
            return False
        self.go_to.emit(spacemap.node_path(target))
        return True

    def switch_colour(self) -> None:
        if self.state is not None:
            self.state.by_kind = not self.map.by_kind
            self.map.by_kind = self.state.by_kind
            self.map.update()
            self.refresh()

    def read_or_stop(self) -> None:
        if self.state is None or self.host is None:
            return
        if self.state.reading:
            self.state.stop()
            self.status.setText("Stopping...")
        else:
            self.host.read_space_map(self.state)

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key.Key_Backspace and not e.modifiers():
            self.go_up()
            e.accept()
            return
        super().keyPressEvent(e)

    def list_files(self, box, on: bool = True) -> None:
        """A big box lists its biggest files in place of its folders, or goes back to its folders."""
        if self.state is None:
            return
        key = spacemap.node_path(box)
        if on:
            self.state.listed.add(key)
        else:
            self.state.listed.discard(key)
        self.map.update()

    def _block_menu(self, node, box, pos) -> None:
        """A block's right-click. ``box``: the big box it sits in (or is), if that box has room to list its files."""
        menu = QMenu(self)
        if node.is_dir:
            menu.addAction("Go Into", lambda: self.go_into(node))
        if box is not None and self.state is not None:
            if spacemap.node_path(box) in self.state.listed:
                menu.addAction("Show the Folders Again", lambda: self.list_files(box, False))
            else:
                menu.addAction("List the Biggest Files Here", lambda: self.list_files(box))
        if menu.actions():
            self._popup(menu, pos)

    def _popup(self, menu: QMenu, pos) -> None:                # a seam for tests
        menu.exec(pos)


class SpaceMapMixin:
    """Part of ``MainWindow``."""

    def space_map_work_dir(self) -> str:
        """Where gdu writes its list while it reads (the list is removed once it is read)."""
        import tempfile
        return os.path.join(tempfile.gettempdir(), "dossier-space-map")

    def space_map_tools_dir(self) -> str:
        return spacemap.tools_dir(os.path.dirname(self.settings.fileName()))

    def find_gdu(self) -> str:
        return spacemap.find_gdu(str(self.settings.value(SETTING_GDU, "") or ""), self.space_map_tools_dir())

    def _map_runner(self) -> JobRunner:
        runner = self.__dict__.get("_space_map_runner")
        if runner is None:                     # gdu can take minutes: never in the way of the window's other commands
            runner = self._space_map_runner = JobRunner(self.dispatcher, workers=2)
        return runner

    def space_map(self, panel=None, path: Optional[str] = None) -> None:
        """View > Space Map, the panel's map button, right-click > Space Map: a new tab in the panel with a map of what fills the
        folder."""
        panel = panel or self.active
        if path is None:
            override = getattr(panel, "target_override", None)
            if override and len(override) == 1:
                path = override[0]
            elif panel.is_home:
                self._say("Open a folder or a drive first, or right-click a drive: the Space map shows what fills it")
                return
            else:
                path = panel.real_folder()
        if has_scheme(path) or path.startswith(("zip:", "flat:", "found:")):
            self._say("The Space map reads folders on the drives of this computer, not on a server or in an archive")
            return
        if not self.find_gdu():
            self.offer_gdu(lambda: self.space_map(panel, path))
            return
        state = MapTab(path)
        panel.open_map_tab(path, state)
        self.read_space_map(state)

    def read_space_map(self, state: MapTab, elevated: bool = False) -> None:
        """Read ``state.root`` with gdu on a thread; the panels showing that map follow as it goes."""
        if state is None or state.reading:
            return
        exe = self.find_gdu()
        if not exe:
            self.offer_gdu(lambda: self.read_space_map(state, elevated))
            return
        state.cancel = CancelToken()
        state.elevated, state.started, state.share, state.failed, state.note = elevated, time.monotonic(), None, "", ""
        cancel, root, work_dir, extra = state.cancel, state.root, self.space_map_work_dir(), self._space_map_kwargs()

        def work(progress, _token):
            lean = spacemap.knows_lean(exe)
            return lean, spacemap.scan(exe, root, work_dir, cancel=cancel, elevated=elevated, lean=lean, progress=progress, **extra)

        def on_progress(done: int, total: int) -> None:
            state.share = done / total if total else 1.0
            self._map_changed(state)

        def finished(job) -> None:
            state.job = None
            if job.error is not None or job.result is None:
                if isinstance(job.error, InterruptedError) or cancel.cancelled:
                    state.note = "Stopped: the map is as it was." if state.scan else ""
                    state.failed = "" if state.scan else "stopped before gdu had finished."
                elif isinstance(job.error, spacemap.AdminRefused):
                    state.note = "The administrator prompt was answered No: the map is as it was."
                    state.failed = "" if state.scan else str(job.error)
                else:
                    state.failed = str(job.error)
            else:
                state.lean, state.scan = job.result
                state.finished_at = time.strftime("%H:%M")
            self._map_changed(state)

        state.job = self._map_runner().submit("Reading the space map", work, on_progress=on_progress, on_done=finished)
        self._map_changed(state)

    def _space_map_kwargs(self) -> dict:                 # a seam for tests (a fake gdu)
        return {}

    def _map_changed(self, state: MapTab) -> None:
        for panel in (self.left, self.right):
            if panel.map_state() is state:
                panel.map_pane.refresh()

    def stop_space_maps(self) -> None:
        """The window closes: every reading stops (gdu is ended; an elevated gdu ends on its own)."""
        for panel in (self.left, self.right):
            for state in panel.map_states():
                state.stop()
        runner = self.__dict__.get("_space_map_runner")
        if runner is not None:
            runner.shutdown(wait=False, cancel_futures=True)

    def offer_gdu(self, then) -> None:
        """112B: no gdu, no map. Windows: offer the pinned build for download; elsewhere: how to install it."""
        if not spacemap.can_download():
            self.dialogs.info("Space Map", "The Space map is drawn from what gdu, a free disk usage program, reads. gdu is not on this "
                                           "computer. " + spacemap.INSTALL_HINT)
            return
        text = ("The Space map is drawn from what gdu reads: a free program (MIT licence) that adds up what fills a drive, here "
                "in a build that can also read the NTFS file table. It is not on this computer yet.\n\n"
                f"Download gdu.exe ({human_size(spacemap.GDU_SIZE, long=True, whole_from=10)}) from GitHub "
                f"(Erlbon/gdu, release {spacemap.GDU_RELEASE}) into Dossier's settings folder? Its checksum is checked before it is "
                "kept, and it is only ever started for the Space map.")
        if not self.dialogs.confirm("Space Map", text, "Download"):
            return
        dest = self.space_map_tools_dir()
        jobs = self.__dict__.setdefault("_gdu_downloads", [])
        run_in_background(self, self.cmd_runner, "Downloading gdu",
                          lambda progress, cancel: spacemap.download_gdu(dest, progress, cancel),
                          on_result=lambda _path: then(), tracked=jobs, plan_bytes=spacemap.GDU_SIZE,
                          failed_title="gdu was not downloaded")
