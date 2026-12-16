"""Explorer mode (the owner, 2026-12-16, questions 117-123): one panel with a folder tree beside it, for people who expect an Explorer.

The window is the same window: the right panel, the F-key bar and the command line are hidden, the sidebar (the places: pinned
folders, servers, the Trash) and a folder tree (from This PC down) stand beside the one list. ``dossier --explorer <folder>`` starts
a window in this mode; View > Window switches a running one and remembers the choice for a plain ``dossier``. Copy and move ask
"to where?" because there is no other panel to point at.
"""
from __future__ import annotations

import os

from PyQt6.QtCore import QDir, QModelIndex, Qt, pyqtSignal
from PyQt6.QtGui import QFileSystemModel
from PyQt6.QtWidgets import QAbstractItemView, QPushButton, QTreeView, QVBoxLayout, QWidget

from ..core.home import HOME_URL
from ..core.ops import Plan, plan_copy, plan_move
from ..core.platform import has_scheme
from .zip_edit import zip_parts

COMMANDER, EXPLORER = "commander", "explorer"
TREE_WIDTH = 240


class ExplorerTree(QTreeView):
    """The folders of this computer: the drives at the top on Windows, ``/`` elsewhere. A click goes there; files dropped on a
    folder are copied or moved into it by the window."""
    folder_chosen = pyqtSignal(str)
    dropped = pyqtSignal(list, str, int, object)         # paths, folder, modifiers, source

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.model_ = QFileSystemModel(self)
        self.model_.setFilter(QDir.Filter.AllDirs | QDir.Filter.NoDotAndDotDot | QDir.Filter.Drives)
        self.model_.setRootPath("")
        self.setModel(self.model_)
        for column in range(1, self.model_.columnCount()):
            self.hideColumn(column)
        self.setHeaderHidden(True)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.clicked.connect(self._chosen)
        self.activated.connect(self._chosen)

    def _chosen(self, index: QModelIndex) -> None:
        if index.isValid():
            self.folder_chosen.emit(os.path.normpath(self.model_.filePath(index)))

    def show_folder(self, path: str) -> None:
        """Select the folder the list shows and open the tree down to it (nothing is emitted: the list is already there)."""
        index = self.model_.index(path) if path and not has_scheme(path) else QModelIndex()
        self.blockSignals(True)
        try:
            if index.isValid():
                self.setCurrentIndex(index)
                self.scrollTo(index)
            else:
                self.clearSelection()
                self.setCurrentIndex(QModelIndex())
        finally:
            self.blockSignals(False)

    def _folder_at(self, event) -> str:
        index = self.indexAt(event.position().toPoint())
        return os.path.normpath(self.model_.filePath(index)) if index.isValid() else ""

    def dragEnterEvent(self, event) -> None:
        self.dragMoveEvent(event)

    def dragMoveEvent(self, event) -> None:
        from .dragdrop import read_paths
        paths, _source = read_paths(event.mimeData())
        if paths and self._folder_at(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        from .dragdrop import read_paths
        paths, source = read_paths(event.mimeData())
        folder = self._folder_at(event)
        if not paths or not folder:
            event.ignore()
            return
        event.acceptProposedAction()
        self.dropped.emit(paths, folder, int(event.modifiers().value), source)


class ExplorerModeMixin:
    """Part of ``MainWindow``."""

    explorer = False

    def build_explorer(self) -> None:
        """The tree column, between the sidebar and the panel; hidden until Explorer mode shows it."""
        self.explorer_column = QWidget()
        box = QVBoxLayout(self.explorer_column)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        self.this_pc_button = QPushButton("This PC")
        self.this_pc_button.setFlat(True)
        self.this_pc_button.setStyleSheet("text-align: left; padding: 4px 8px;")
        self.this_pc_button.clicked.connect(lambda: self.left.set_folder(HOME_URL))
        self.explorer_tree = ExplorerTree()
        self.explorer_tree.folder_chosen.connect(self._explorer_go)
        self.explorer_tree.dropped.connect(lambda paths, folder, mods, source: self._files_dropped(paths, folder, mods, source))
        box.addWidget(self.this_pc_button)
        box.addWidget(self.explorer_tree, 1)
        self.explorer_column.setMinimumWidth(120)
        self.split.insertWidget(1, self.explorer_column)
        self.split.setStretchFactor(1, 0)
        self.split.setStretchFactor(2, 1)
        self.explorer_column.setVisible(False)
        self.left.folder_changed.connect(lambda _p: self._explorer_follow())

    def _explorer_go(self, path: str) -> None:
        self.left.set_folder(path)
        self.left.view.setFocus()

    def _explorer_follow(self) -> None:
        if self.explorer:
            self.explorer_tree.show_folder(self.left.real_folder() if not self.left.is_home else "")

    def start_mode(self) -> str:
        return EXPLORER if str(self.settings.value("view/mode", COMMANDER)) == EXPLORER else COMMANDER

    def set_mode(self, mode: str, save: bool = True) -> None:
        """Commander (two panels, F-key bar, command line) or Explorer (one panel, tree, no bars). ``save`` remembers it for a plain start."""
        explorer = mode == EXPLORER
        if save:
            self.settings.setValue("view/mode", mode)
        self.act_mode_commander.setChecked(not explorer)
        self.act_mode_explorer.setChecked(explorer)
        if explorer == self.explorer:
            return
        self.explorer = explorer
        if explorer:
            self._set_active(self.left)
        self.right.setVisible(not explorer)
        self.fkeys.setVisible(not explorer)
        self.command_row.setVisible(not explorer)
        self.explorer_column.setVisible(explorer)
        self.sidebar.setVisible(explorer or self.sidebar_wanted())
        if self.sidebar.isVisibleTo(self):
            width = self.sidebar_width()
            self.split.setSizes([width, TREE_WIDTH if explorer else 0, max(1, self.split.width() - width - (TREE_WIDTH if explorer else 0))])
            self.refresh_sidebar()
        self.act_sidebar.setEnabled(not explorer)
        if explorer:
            self._explorer_follow()
        self._update_title()
        self._update_status()

    def _explorer_transfer(self, move: bool, sources: list) -> None:
        """F5 / F6 with one panel: ask where to, then plan and run as for a drop (conflicts are still asked about)."""
        verb = "Move" if move else "Copy"
        origin = self.active.real_folder()
        typed = self.dialogs.ask_text(f"{verb} to where?", "Folder (made when it does not exist):", origin)
        if typed is None:
            return

        def build(watch):
            folder, new_name, make, problem = self._transfer_target(typed, origin, sources)
            if problem:
                return Plan(verb, blocking=(problem,)), folder
            if zip_parts(folder) is not None:
                return Plan(verb, blocking=("to copy into an archive, open it in the list first",)), folder
            make_plan = plan_move if move else plan_copy
            return make_plan(self.fs, sources, folder, watch=watch, make_dest=make, new_name=new_name), folder

        self._plan_in_background(f"Preparing the {verb.lower()}", build,
                                 lambda found: self._settle_and_run(found[0], self._plain_answer(found[1]), sources, found[1], origin, move))


def mode_menu_entries(window) -> list:
    """The two mode actions, built for View > Window and checked as the window is."""
    from PyQt6.QtGui import QAction, QActionGroup
    group = QActionGroup(window)
    group.setExclusive(True)
    entries = []
    for text, mode in (("Commander", COMMANDER), ("Explorer", EXPLORER)):
        action = QAction(text, window)
        action.setCheckable(True)
        action.setActionGroup(group)
        action.triggered.connect(lambda _checked=False, m=mode: window.set_mode(m))
        entries.append(action)
    window.act_mode_commander, window.act_mode_explorer = entries
    return entries
