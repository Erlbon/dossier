"""The commander window: two panels, one shared selection, F-key bar, status line.

Every command works on the marked items, or the item under the cursor when nothing is marked
(S4), and goes through the core's plans: planned, confirmed, run in the background with progress
and cancel, undoable with Ctrl+Z.
"""
from __future__ import annotations

import os
import threading
from typing import Optional

from PyQt6.QtCore import QSettings, QSize, Qt
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMainWindow, QMenu, QPushButton, QSplitter,
                             QToolButton, QVBoxLayout, QWidget)

from ..core.open_with import SystemPrograms
from ..core.quicklook import QuickLook
from ..core.ops import (Plan, conflict_rows, plan_copy, plan_delete, plan_move)
from ..core.home import ADD_NETWORK, TAILDROP_RECEIVE, HomeFileSystem, HomeProvider, RouterFileSystem, removable_from_home
from ..core.commandline import Placeholders, expand, run_command
from ..core import patterns, search, stage, viewmodes
from ..core.platform import IS_WINDOWS, find_program, has_scheme, is_elevated, machine_name, path_key, set_window_border
from ..core.selection import SelectionStore
from redactor_common.gui.update_controller import UpdateController

from ..core.version import APP_NAME, APP_REPO_URL, APP_VERSION, RELEASE
from ..core.textedit import BinaryFile, EncodingProblem, FileTooLarge, load_document
from ..core.terminals import (UnsafeArgument, builtin_profiles, default_launcher, default_profile, detect,
                              session_launch)
from ..core.undo_log import UndoLog
from ..core.vfs import FileSystem, LocalFileSystem
from ..core.worker import Job, JobRunner, JobState
from .appicon import app_icon
from .background import run_in_background
from .command_line import CommandLine
from .second_key_guard import SecondKeyGuard
from .winpe_maximize import WinpeMaximizeMixin
from .batch_rename import BatchRenameMixin
from .command_completion import CommandCompletionMixin
from .tab_sets import TabSetsMixin
from .new_from_content import NewFromContentMixin
from .quarantine_ui import QuarantineMixin
from .health_window import HealthMixin
from .space_map import SpaceMapMixin
from .metadata_edit import MetadataEditMixin
from .auto_refresh import AutoRefreshMixin
from .git_awareness import GitAwarenessMixin
from .dates_links import DatesLinksMixin
from .checksums import ChecksumMixin
from .mounting import MountMixin
from .sharing import SharingMixin
from .properties import PropertiesMixin
from .columns import ColumnsMixin
from .archive_commands import ArchiveCommandsMixin
from .look_settings import LookMixin
from .context_menu import ContextMenuMixin
from .tools_bar import ToolsBarMixin
from .view_modes import ViewModesMixin
from .drop_handler import DragDropMixin
from .file_colors import FileColorsMixin
from .explorer_mode import ExplorerModeMixin
from .folder_tree import FolderTreeMixin
from .remote_edit import RemoteEditMixin
from .transfer import TransferMixin
from .rename_in_place import RenameInPlaceMixin
from .zip_edit import ZipEditMixin, zip_parts
from .assistant import AssistantMixin
from .open_files import OpenFilesMixin
from .menus import MenusMixin
from .typing_mode import TypingModeMixin
from .wheel_settings import WheelMixin
from .tools_bar_place import ToolsBarPlaceMixin
from .bar_grip import BarGrip
from .bar_rule import BarRule
from . import fkeys
from .app_settings import open_settings
from ..core import fkey_config
from .keys_help import KeysMixin
from .glass_viewer import GlassViewMixin
from .frost_window import FrostMixin
from .tailnet import TailnetMixin
from .taildrop import TaildropMixin
from .compare_folders import CompareFoldersMixin
from .servers import ServersMixin
from .cloud_services import CloudServicesMixin
from .copy_settings import CopySettingsMixin
from .duplicates import DuplicatesMixin
from .earlier_versions import EarlierVersionsMixin
from .folder_states import FolderStatesMixin
from .eject_trash import EjectTrashMixin
from .sidebar_window import SidebarMixin
from .file_associations import FileAssociationsMixin
from .linux_desktop import LinuxDesktopMixin
from .folder_layouts import FolderLayoutsMixin
from .folder_rules import FolderRulesMixin
from .planned_ops import PlannedMixin
from .queue_resume import QueueResumeMixin
from .dialogs import Dialogs
from .marks_and_notes import MarksAndNotesMixin
from .search_command import SearchCommandMixin
from .folder_sizes import FolderSizesMixin
from .going_places import GoingPlacesMixin
from .ops_queue import OperationQueueMixin
from .error_log import ErrorLogMixin
from .stall_log import StallLogMixin
from ..core.drive_identity import DriveMemory
from .unpack import UnpackMixin
from . import file_clipboard, frost, icon_set, theme
from .models import human_size
from .panel import Panel
from .qt_bridge import QtDispatcher
from .theme import ThemeManager
from .viewer import TextViewerWindow

BIN = "recycle bin" if IS_WINDOWS else "trash"
EXTRACT_CONFIRM = 200 * 1024 * 1024     # a file unpacked from an archive: ask first above this size
STAT_LIMIT = 200      # at most this many sizes are read from the disk for one status line
SIZE_LIMIT = 1000    # the status line sizes at most this many marked items
CLOSE_WAIT = 5.0     # seconds a closing window waits for a cancelled copy to stop
class MultiEdit:
    """What F4's reading step hands over for several marked files: their paths, the documents read (on the thread), what could not be
    read, and whether an editor program chosen in Settings takes them instead of the notepad."""

    def __init__(self, paths: list, read: tuple) -> None:
        self.paths = paths
        self.docs, self.problems, self.program = read


def load_many(files: list, open_now: list, program: bool) -> tuple:
    """``(docs, problems, program)`` for F4 on several files; reads the disk, so it runs on a thread. A file open in the notepad
    already is not read again; a file on a server or in a zip is edited one at a time."""
    if program:
        return [], [], True
    opened = {os.path.normcase(o) for o in open_now}
    docs: list = []
    problems: list = []
    for p in files:
        if has_scheme(p):
            problems.append(f"{p}: a file on a server or in an archive is edited on its own (select just that file)")
        elif os.path.normcase(p) in opened:
            continue
        else:
            try:
                docs.append((p, load_document(p)))
            except FileTooLarge as e:
                problems.append(f"{p}: {e}. Use View (F3) to read it.")
            except BinaryFile:
                problems.append(f"{p}: this looks like a binary file, not text.")
            except (OSError, EncodingProblem) as e:
                problems.append(f"{p}: could not be opened: {getattr(e, 'strerror', None) or e}")
    return docs, problems, False


EXTERNAL = "external"  # what F4's reading step hands over when the chosen editor program is to open the file


def about_html() -> str:
    """The About box text. Rich text, so the project address is a link the message box opens in the browser."""
    return (f"<p>{APP_NAME} {RELEASE}, a dual-pane file manager<br>Build {APP_VERSION}</p>"
            f'<p><a href="{APP_REPO_URL}">{APP_REPO_URL}</a></p>'
            "<p>Free software under the GPL, version 3 or later.<br>"
            "Made with Python and Qt (PyQt6), the QScintilla editor component, and the Tabler and Lucide icon sets.<br>"
            "The full credits are in CREDITS.md.</p>")


class MainWindow(WinpeMaximizeMixin, FileAssociationsMixin, SidebarMixin,TypingModeMixin, RenameInPlaceMixin, LinuxDesktopMixin, EjectTrashMixin,FolderTreeMixin, ExplorerModeMixin, FileColorsMixin, TransferMixin, RemoteEditMixin, FrostMixin, GlassViewMixin, KeysMixin, AutoRefreshMixin, GitAwarenessMixin, MetadataEditMixin, HealthMixin, SpaceMapMixin, QuarantineMixin, NewFromContentMixin, TabSetsMixin, CommandCompletionMixin, DatesLinksMixin, ViewModesMixin, ToolsBarMixin, ContextMenuMixin, DragDropMixin, LookMixin, ZipEditMixin, ArchiveCommandsMixin, CopySettingsMixin, AssistantMixin, OpenFilesMixin, MenusMixin, WheelMixin, ToolsBarPlaceMixin, TailnetMixin, TaildropMixin, CompareFoldersMixin, ServersMixin, CloudServicesMixin, DuplicatesMixin, EarlierVersionsMixin, FolderStatesMixin, FolderLayoutsMixin, FolderRulesMixin, QueueResumeMixin, PlannedMixin, ColumnsMixin, PropertiesMixin, SharingMixin, MountMixin, ChecksumMixin, MarksAndNotesMixin, SearchCommandMixin, BatchRenameMixin, OperationQueueMixin, StallLogMixin, ErrorLogMixin,GoingPlacesMixin, FolderSizesMixin, UnpackMixin, QMainWindow):
    def __init__(self, fs: Optional[FileSystem] = None, *, settings_path: Optional[str] = None, start=(None, None),
                 dialogs=None, trasher=None, terminal_launcher=None, which=None, mode: Optional[str] = None) -> None:
        super().__init__()
        self.elevated = is_elevated()
        self.setWindowTitle("Dossier")
        QApplication.setWindowIcon(app_icon())
        self.setWindowIcon(app_icon())
        self.fs = fs or LocalFileSystem()
        self.trasher = trasher
        self.launch_terminal = terminal_launcher or default_launcher      # tests pass a recorder: no windows, no UAC
        self._which = which or find_program
        self.dialogs = dialogs or Dialogs(self)
        self.settings = self._open_settings(settings_path)
        self.init_frost()
        self._fkey_table = fkey_config.resolve(fkey_config.load(str(self.settings.value("fkeys/config", ""))), known=fkeys.COMMANDS)
        self.home_provider = HomeProvider(pins=lambda: self._saved_list("home/pins"),
                                          network=lambda: self._saved_list("home/network"),
                                          servers=lambda: self.server_items(),
                                          tailnet=lambda: self.tailnet_items(), trash=True,
                                          memory=DriveMemory(load=self._load_seen_drives, save=self._save_seen_drives,
                                                             persist=lambda: self._remember_drives()))
        self.fs = RouterFileSystem(self.fs, HomeFileSystem(self.home_provider))     # home:// and the disk as one
        icon_set.set_user_dir(os.path.join(os.path.dirname(self.settings.fileName()), "icon-sets"))
        icon_set.use(str(self.settings.value("view/icon_set", icon_set.DEFAULT_SET)))
        self.theme = ThemeManager.from_settings(QApplication.instance(), self.settings)
        # Help > Check for Updates (redactor_common): the daily check's switch lives in its own small file beside dossier.ini, off by default
        self.updates = UpdateController(self, APP_NAME, APP_VERSION, APP_REPO_URL,
                                        os.path.join(os.path.dirname(self.settings.fileName()), "dossier_updates.json"),
                                        switch_place="the Help menu")
        self._update_check_started = False

        self.dispatcher = QtDispatcher(self)
        self.selection = SelectionStore(dispatch=self.dispatcher)
        self.undo_log = UndoLog()
        self.runner = JobRunner(self.dispatcher)
        self.cmd_runner = JobRunner(self.dispatcher)      # commands wait on their own thread, never behind a copy
        self.plan_runner = JobRunner(self.dispatcher)     # nor does the planning of a copy wait behind a long search
        self.profiles = detect(builtin_profiles(), self._which)
        self.profile = self._chosen_profile()
        self.windows_terminal = self._which("wt.exe") if IS_WINDOWS else None
        self._plans: list = []                     # plans being worked out in the background
        self.paused = False
        self._closing = False                      # the program is being closed: unfinished jobs stay in the journal
        threading.Thread(target=stage.clean_up, daemon=True, name="dossier-stage-clean").start()   # temporary copies a crash left behind
        self.system_programs = SystemPrograms()    # Open With's programs from the system (read on a thread on Linux)
        self.system_programs.start()
        self.quick_look_info = QuickLook()         # the Mac's or the GNOME previewer (sushi, looked for once on a thread on Linux)
        self.quick_look_info.start()
        self._jobs: list = []                      # running first, then the ones waiting
        self._init_taskbar()                       # the queue's progress on the taskbar button
        self._links: dict = {}                     # the ssh process of each connected server
        for ssh_fs in (self.fs.sftp, self.fs.scp):   # a server that went away mid-job is connected again from its saved login
            ssh_fs.reconnect = lambda authority, f=ssh_fs: self.reconnect_server(f.scheme, authority)
        self._size_jobs: list = []                 # folder size walks in the background
        self._size_thread = None                   # the thread that looks up sizes for the status line
        self._job: Optional[Job] = None
        self.viewers: list = []
        self.editors: list = []
        from .quit_command import QuitListener
        self.quit_listener = QuitListener(self, self.settings.fileName(), "window", self._quit_busy, self._quit_unasked)   # dossier quit

        self.left = Panel(self.fs, self.selection, dispatch=self.dispatcher)
        self.right = Panel(self.fs, self.selection, dispatch=self.dispatcher)
        self.active = self.left
        self.panel_split = QSplitter(Qt.Orientation.Horizontal)      # the two panels; self.split is this plus the sidebar
        self.panel_split.addWidget(self.left)
        self.panel_split.addWidget(self.right)
        self.panel_split.setChildrenCollapsible(False)

        self.fkeys = self._build_fkey_bar()
        self.status = QLabel()
        status_row = QHBoxLayout()
        status_row.setContentsMargins(8, 2, 8, 2)
        self.queue_label = QLabel()
        self.queue_label.hide()
        status_row.addWidget(self.status, 1)
        status_row.addWidget(self.queue_label)
        self.rules_label = self.make_rules_label()               # "Rules for this folder would move 3 items. Show the Plan"
        status_row.addWidget(self.rules_label)
        self.layout_label = QLabel("Folder layout")
        self.layout_label.hide()
        status_row.addWidget(self.layout_label)
        self.build_label = QLabel(f"build {APP_VERSION}")
        self.build_label.setEnabled(False)
        self.build_label.setToolTip(f"{APP_NAME} build {APP_VERSION}")
        status_row.addWidget(self.build_label)

        central = QWidget()
        box = QVBoxLayout(central)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        self.tools_bar = self.build_tools_bar()                  # between the menu bar and the panels' tabs
        self.tools_bar.setVisible(str(self.settings.value("view/tools_bar", "true")).lower() == "true")
        box.addWidget(self.tools_bar)
        box.addWidget(self.build_sidebar(), 1)                 # the two panels, with the sidebar (hidden unless View > Bars > Sidebar) beside them
        self.command_row = self._build_command_row()
        box.addWidget(self.command_row)
        box.addWidget(self.fkeys)
        self.status_row = QWidget()                              # a widget, so a Metal theme can shade it as a bar (109A)
        self.status_row.setLayout(status_row)
        box.addWidget(self.status_row)
        BarRule(self.status_row, at_top=False)                   # Roda's double line, 127A
        self._shade_bottom_bars()
        self.setCentralWidget(central)
        self.build_explorer()
        self._build_menus()
        BarRule(self.menuBar())
        self.apply_file_colors()
        self.apply_fkey_shortcuts()
        self.second_key_guard = SecondKeyGuard(self)
        self.install_layer_watcher()
        for name in ("command", "fkeys", "tools"):                        # menus exist now: each bar goes where it was left
            self.set_bar_place(name, self.bar_place(name), save=False)

        for panel in (self.left, self.right):
            panel.activated.connect(self._set_active)
            for view in (panel.table, panel.icons):          # the details table and the thumbnail view act the same
                view.switch_panel.connect(self.switch_panel)
                view.mark_toggle.connect(self.toggle_mark)
                view.space.connect(self._space_pressed)
                view.type_text.connect(self._type_to_command)
            panel.enter_hook = self._enter_runs_command
            panel.file_hook = self._open_file
            panel.package_hook = lambda path: self._open_with_system(path)      # looked up when used: a test swaps the seam
            panel.backspace_hook = self._backspace_edits_command
            panel.folder_changed.connect(lambda _p: self._update_prompt())
            panel.folder_changed.connect(lambda _p: self._note_folder())
            panel.folder_changed.connect(lambda _p: self._update_title())
            panel.folder_changed.connect(self._remember_sizes)
            panel.message.connect(self._say)
            panel.home_action.connect(self._home_action)
            panel.drive_bar.eject_requested.connect(lambda d: self.eject_drive(d.path, d.kind, d.title))
            panel.server_requested.connect(lambda path, new_tab, p=panel: self.open_server(path, new_tab, p))
            panel.file_entered.connect(lambda path: self.view_file([path]))      # a file typed into the address: F3 on it
            panel.connect_needed.connect(lambda path, p=panel: self._connect_needed(path, p))
            panel.login_needed.connect(lambda path, p=panel: self.ask_share_login(path, p))
            panel.note_edit_requested.connect(self.edit_folder_note)
            panel.sizes_requested.connect(lambda p=panel: self.calculate_folder_sizes(p))
            panel.flatten_requested.connect(lambda p=panel: self.show_all_files_below(p))
            panel.space_map_requested.connect(lambda p=panel: self.space_map(p))
            panel.map_pane.host = self                                           # the map tab reads through the window
            panel.context_requested.connect(lambda pos, row, p=panel: self.show_context_menu(p, pos, row))
            panel.tab_menu_requested.connect(lambda index, pos, p=panel: self.show_tab_menu(p, index, pos))
            panel.files_dropped.connect(lambda paths, dest, mods, source: self._files_dropped(paths, dest, mods, source))
            panel.content_dropped.connect(self._new_file_from_content)
            panel.column_menu_requested.connect(lambda pos, p=panel: self.show_column_menu(p, pos))
            panel.columns_reordered.connect(lambda p=panel: self._columns_dragged(p))
            panel.open_archived.connect(lambda path: self._unpack_then([path], lambda local: self._open_with_system(local[0])))
        self._sizes: dict = {}                       # path -> size (0 for a folder), from the listings on screen
        self.selection.subscribe(lambda _s: self._update_status())
        self.theme.changed.connect(self._on_theme_changed)
        self.apply_columns_everywhere()              # the columns the user chose (Name and Type always)
        self.apply_look()                            # the font and the bold the user chose
        self.build_thumbnails()                      # the thumbnail maker, and each panel's remembered view
        self.build_auto_refresh()                    # a change made by another program shows without a manual refresh (the two switches are in Settings)
        self.build_git_awareness()                   # the branch and the Git column: network drives only when switched on
        self.build_layouts()                         # folder layouts: applied when a folder is shown
        self.build_folder_rules()                    # folder rules: a hint in the status line when a folder's rules match something
        self.build_assistant()                       # the assistant feature (off until the owner switches it on)
        self.build_sharing()                         # which folders are shared (read on a thread), for their mark and column
        self.build_tailnet()                         # the Tailnet section of the Home page (read from the local Tailscale, on a thread)

        self._restore(start)
        if self.act_stall_log.isChecked():
            self.set_stall_log(True)
        if self.act_error_log.isChecked():
            self.set_error_log(True)
        self.set_drive_style(str(self.settings.value("view/drive_selector", "menu")))
        self.set_notes_visible(self.act_notes.isChecked())
        self.act_sidebar.setChecked(self.sidebar_wanted())
        self._set_active(self.left)
        self.left.view.setFocus()
        self.set_mode(mode or self.start_mode(), save=False)
        self._update_status()

    # setup ---------------------------------------------------------------------------
    @staticmethod
    def _open_settings(path: Optional[str]) -> QSettings:
        return open_settings(path)                           # a plain file, never the registry

    def _build_fkey_bar(self) -> QWidget:
        bar = fkeys.ShrinkingKeys()
        row = QHBoxLayout(bar)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        grip = BarGrip(bar)
        grip.dragging.connect(lambda pos: self._bar_dragging("fkeys", pos))
        grip.dropped.connect(lambda pos: self._bar_dropped("fkeys", pos))
        row.addWidget(grip)
        self._fkey_buttons = []
        self._fkey_icons = []
        self._fkey_layer = fkey_config.PLAIN
        for number in range(1, 13):
            b = QPushButton()
            b.setFlat(True)
            b.setIconSize(QSize(16, 16))
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.clicked.connect(lambda _c=False, n=number: self.run_fkey(n))      # looks the key up in the layer shown NOW
            row.addWidget(b, 1)
            self._fkey_buttons.append(b)
            self._fkey_icons.append("")
        self._fkey_bar = bar
        self.set_fkey_layer(fkey_config.PLAIN)
        return bar

    def set_fkey_layer(self, layer: str) -> None:
        """Show the keys of one row on the bar (plain, Shift or Ctrl). A number with no command in that row leaves its button empty and
        disabled."""
        self._fkey_layer = layer
        by_number = {k.number: k for k in fkeys.keys_of(layer, self._fkey_table)}
        for number, b in enumerate(self._fkey_buttons, 1):
            key = by_number.get(number)
            self._fkey_bar.set_button(b, fkeys.button_text(key) if key else "")
            b.setEnabled(key is not None)
            self._fkey_icons[number - 1] = key.icon if key else ""
        self._apply_fkey_icons()
        self._fkey_bar.relabel()

    def run_fkey(self, number: int) -> None:
        """What a click on a bar button does: the command of that number in the layer shown on the bar."""
        for key in fkeys.keys_of(self._fkey_layer, self._fkey_table):
            if key.number == number:
                getattr(self, key.command)()
                return

    def _apply_fkey_icons(self) -> None:
        color = theme.current()["fg"]
        for b, name in zip(self._fkey_buttons, self._fkey_icons):
            b.setIcon(icon_set.icon(name, color))

    def _tint_window_border(self) -> None:
        """Windows 11 draws a thin grey border round every window; it shows as a line beside the gold panel
        frame, so this window asks for none."""
        if self.isVisible():
            set_window_border(int(self.winId()), None)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._tint_window_border()
        self.schedule_resume_offer()
        if not self._update_check_started:                    # once a day at most, and only when switched on
            self._update_check_started = True
            self.updates.start_auto_check()

    def _on_theme_changed(self) -> None:
        self._tint_window_border()
        icon_set.clear_cache()
        self._apply_fkey_icons()
        self._style_terminal_button()
        self._shade_bottom_bars()
        self.tools_bar.restyle()
        self.sidebar.restyle()
        for p in (self.left, self.right):
            p.restyle()

    # panels ----------------------------------------------------------------------------
    @property
    def other(self) -> Panel:
        return self.right if self.active is self.left else self.left

    def _set_active(self, panel: Panel) -> None:
        changed = getattr(self, "active", None) is not panel
        self.active = panel
        self.left.set_active(panel is self.left)
        self.right.set_active(panel is self.right)
        if hasattr(self, "prompt"):
            self._update_prompt()
        self._note_folder()
        self._update_title()
        self.update_layout_label()
        self.update_rules_label()
        if changed:                                  # the other panel's marks are what the line is about now
            self._update_status()

    def switch_panel(self) -> None:
        if self.explorer:
            return
        target = self.other          # taken once: focusing it already makes it the active panel
        target.view.setFocus()
        self._set_active(target)

    def swap_panels(self) -> None:
        if self.explorer:
            return
        a, b = self.left.path, self.right.path
        self.left.set_folder(b)
        self.right.set_folder(a)

    def refresh(self) -> None:
        self.left.refresh()
        self.right.refresh()
        self.refresh_shares()

    def _rebuild_icon_menu(self) -> None:
        for act in list(self.icon_set_actions.values()):
            self.icon_group.removeAction(act)
            self.icon_menu.removeAction(act)
            act.deleteLater()
        self.icon_set_actions = {}
        for s in icon_set.available_sets():
            act = QAction(s.title + ("" if s.builtin else " (yours)"), self)
            act.setCheckable(True)
            act.setChecked(s.id == icon_set.active())
            act.setToolTip(s.licence)
            act.triggered.connect(lambda _c=False, sid=s.id: self.set_icon_set(sid))
            self.icon_group.addAction(act)
            self.icon_menu.addAction(act)
            self.icon_set_actions[s.id] = act

    def set_profile(self, profile_id: str) -> None:
        for p, path in self.profiles:
            if p.id == profile_id and path:
                self.profile = p
                self.settings.setValue("terminal/profile", profile_id)
                return

    def set_icon_set(self, set_id: str) -> None:
        if icon_set.use(set_id):
            self.settings.setValue("view/icon_set", set_id)
            self._on_theme_changed()          # clears the cache and repaints every icon
            if set_id in self.icon_set_actions:
                self.icon_set_actions[set_id].setChecked(True)

    def set_show_hidden(self, on: bool) -> None:
        """View > Show Hidden and System Files (Ctrl+H): both panels; the panel's count says how many are left out."""
        for panel in (self.left, self.right):
            panel.model.set_show_hidden(on)
        self.settings.setValue("view/show_hidden", "true" if on else "false")
        self._say("Hidden and system files are shown" if on else "Hidden and system files are left out")

    def set_notes_visible(self, on: bool) -> None:
        for panel in (self.left, self.right):
            panel.set_notes_enabled(on)
        self.settings.setValue("view/notes", "true" if on else "false")

    def view_file(self, paths=None) -> None:
        """F3: view the marked files (or the one under the cursor), stepping through them in one window."""
        if self._home_blocked("View"):
            return
        targets = list(paths if paths else self.active.targets())

        def prepare(progress, cancel):                          # every look at the disk is here, on a thread
            ordered, problems = [], []
            for p in targets:
                try:
                    if not self.fs.stat(p).is_dir:
                        ordered.append(p)
                except OSError as e:
                    problems.append(f"Cannot read {self.fs.basename(p)}: {e.strerror or e}")
            around = None
            if len(ordered) == 1 and not has_scheme(ordered[0]) and viewmodes.mode_for(ordered[0]) == "image":
                # a picture: its folder's pictures follow (a big folder on a share takes a while to list)
                around = viewmodes.pictures_around(ordered[0], lambda folder: [e.name for e in self.fs.list(folder) if not e.is_dir])
            return ordered, problems, around
        run_in_background(self, self.cmd_runner, "Opening", prepare, on_result=lambda found: self._view_prepared(*found),
                          tracked=self._size_jobs, indeterminate=True, failed_title="View")

    def _view_prepared(self, ordered: list, problems: list, around) -> None:
        if problems:
            self.dialogs.info("View", chr(10).join(problems[:10]))
        if not ordered:
            self.dialogs.info("View", "Select a file to view.")
            return
        archived = [p for p in ordered if has_scheme(p)]       # the viewer reads real files: these are unpacked first

        def open_viewer(unpacked: dict) -> None:
            shown, first = [unpacked.get(p, p) for p in ordered], 0
            if around is not None:
                shown, first = around
            win = TextViewerWindow(shown, first, dispatch=self.dispatcher)
            win.set_wheel_map(self.wheel_map())
            win.set_picture_services(**self.picture_viewer_services())
            self.viewers.append(win)
            win.edit_requested.connect(lambda p, replace: self.edit_file(p, replace))
            win.destroyed.connect(lambda _o=None, w=win: self.viewers.remove(w) if w in self.viewers else None)
            win.show()

        if archived:
            self._unpack_then(archived, lambda local: open_viewer(dict(zip(archived, local))))
        else:
            open_viewer({})

    def edit_file(self, path: Optional[str] = None, show_replace: bool = False) -> None:
        """F4: open one file in the notepad (or the editor program chosen in Settings > Opening Files). A file that is already open in
        the notepad is brought forward, not opened twice."""
        if path is None and self._home_blocked("Edit"):
            return
        if path is not None and self._bring_editor_forward(path, show_replace):
            return
        targets = list(self.active.targets()) if path is None else []
        open_now = [w.doc.path for w in self.editors]
        program = self.editor_program()
        remote: dict = {}                                       # a server or zip file: the copy that is edited (remote_edit.py)

        def prepare(progress, cancel):                          # which file, and reading it: on a thread
            chosen = path
            if chosen is None:
                files = []
                for p in targets:
                    try:
                        if not self.fs.stat(p).is_dir:
                            files.append(p)
                    except OSError:
                        pass
                if not files:
                    return None, None, "Select one file to edit."
                if len(files) > 1:                              # several marked files: tabs in one window (card 70)
                    return files[0], MultiEdit(files, load_many(files, open_now, bool(program))), ""
                chosen = files[0]
            if has_scheme(chosen):                              # a server or a zip: edit a copy, written back on save
                known = self.local_copy_of(chosen)
                if known:
                    chosen = known
                else:
                    edit, problem = self.prepare_remote_edit(chosen)
                    if problem:
                        return chosen, None, problem
                    remote["edit"] = edit
                    chosen = edit.local
            if program:
                return chosen, EXTERNAL, ""                     # the chosen editor program reads it itself
            if any(os.path.normcase(o) == os.path.normcase(chosen) for o in open_now):
                return chosen, None, ""                         # open already: brought forward, not read again
            try:
                return chosen, load_document(chosen), ""
            except FileTooLarge as e:
                return chosen, None, (f"{e}. Use View (F3) to read it, or choose an editor program for F4 in Settings > "
                                      "Opening Files to change it.")
            except BinaryFile:
                return chosen, None, "This looks like a binary file, not text. Use View (F3)."
            except (OSError, EncodingProblem) as e:
                return chosen, None, f"The file could not be opened: {getattr(e, 'strerror', None) or e}"
        def opened(found) -> None:
            if "edit" in remote:
                self.register_remote_edit(remote["edit"])
            self._edit_prepared(*found, show_replace=show_replace)
        run_in_background(self, self.cmd_runner, "Opening", prepare, on_result=opened,
                          tracked=self._size_jobs, indeterminate=True, failed_title="Edit")

    def _bring_editor_forward(self, path: str, show_replace: bool) -> bool:
        for w in self.editors:
            if os.path.normcase(w.doc.path) == os.path.normcase(path):
                w.bring_forward()                               # (a tab is chosen, and its window comes forward)
                if show_replace:
                    w.bar.show_replace()
                return True
        return False

    def _edit_prepared(self, path, doc, problem: str, show_replace: bool = False) -> None:
        if problem:
            self.dialogs.info("Edit", problem)
            return
        if doc is EXTERNAL:
            self.edit_in_program(path)
            edit = self.remote_edit_of(path)
            if edit is not None:
                self.watch_remote_edit(edit)                    # the program saves when it likes: watch the copy
            return
        if isinstance(doc, MultiEdit):
            self._edit_many(doc)
            return
        if path is None or self._bring_editor_forward(path, show_replace) or doc is None:
            return
        try:
            from .notepad import new_page
        except ImportError:
            self.dialogs.info("Edit", "The editor needs the PyQt6-QScintilla package: pip install PyQt6-QScintilla")
            return
        win = new_page(doc, self.dialogs, self.settings, show_replace=show_replace)
        self.editors.append(win)
        win.closed.connect(lambda w: self.editors.remove(w) if w in self.editors else None)
        waiting = self._text_waits().get(os.path.normcase(path))
        if waiting is not None:                                 # a list of names to rename (batch_rename.py): read it back on close
            win.closed.connect(lambda _w, go=waiting: go())
        win.saved.connect(lambda _p: self.refresh())
        edit = self.remote_edit_of(path)
        if edit is not None:                                    # a copy of a server or zip file: each save writes it back
            win.saved.connect(self.write_back)
            self._say(f"Editing a copy of {edit.origin}: each save writes it back")
        win.show()

    def _edit_many(self, many) -> None:
        """F4 on several marked files: one notepad window with a tab for each. The files already open are brought forward; the ones that
        could not be read are named in one message. With an editor program chosen in Settings, it gets every file."""
        if many.program:
            for p in many.paths:
                self.edit_in_program(p)
            return
        try:
            from .notepad import NotepadTabs, new_page
        except ImportError:
            self.dialogs.info("Edit", "The editor needs the PyQt6-QScintilla package: pip install PyQt6-QScintilla")
            return
        host = None
        for p in many.paths:
            if self._bring_editor_forward(p, False):
                continue
        for p, doc in many.docs:
            if any(os.path.normcase(w.doc.path) == os.path.normcase(p) for w in self.editors):
                continue                                         # opened since the files were read
            if host is None:
                host = NotepadTabs()
            win = new_page(doc, self.dialogs, self.settings)
            host.add_page(win)
            self.editors.append(win)
            win.closed.connect(lambda w: self.editors.remove(w) if w in self.editors else None)
            win.saved.connect(lambda _p: self.refresh())
        if host is not None:
            host.show()
        if many.problems:
            self.dialogs.info("Edit", "Not opened:\n" + "\n".join(many.problems))

    def set_drive_style(self, style: str) -> None:
        if style not in self.drive_style_actions:
            return
        for panel in (self.left, self.right):
            panel.drive_bar.set_style(style)
        self.settings.setValue("view/drive_selector", style)
        self.drive_style_actions[style].setChecked(True)

    def set_scheme(self, scheme: str) -> None:
        self.theme.set_scheme(scheme)
        self.settings.setValue("view/scheme", self.theme.scheme)
        self.scheme_actions[self.theme.scheme].setChecked(True)

    def set_follow_theme(self, mode: str, key: str) -> None:
        """107B: the theme Follow System uses while the system is light (``mode`` "light") or dark ("dark")."""
        if mode == "light":
            self.theme.set_follow(when_light=key)
            chosen = self.theme.when_light
        else:
            self.theme.set_follow(when_dark=key)
            chosen = self.theme.when_dark
        self.settings.setValue(f"view/scheme_when_{mode}", chosen)
        self.follow_actions[(mode, chosen)].setChecked(True)

    def _say(self, text: str) -> None:
        self.status.setText(text)

    # command line and terminals --------------------------------------------------------------------
    def _chosen_profile(self):
        wanted = str(self.settings.value("terminal/profile", ""))
        for p, path in self.profiles:
            if p.id == wanted and path:
                return p
        return default_profile(self.profiles)

    def _build_command_row(self) -> QWidget:
        """One line under the panels: the prompt, the command line, and one Terminal button. The button opens a
        terminal in this folder; a right-click on it offers the administrator terminal and the interpreter."""
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(6, 3, 6, 3)
        lay.setSpacing(6)
        self.prompt = QLabel(">")
        self.cmdline = CommandLine()
        self.cmdline.returnPressed.connect(self.run_command_line)
        self.cmdline.complete_requested.connect(self.complete_command_line)
        self.cmdline.escape_pressed.connect(lambda: self.active.view.setFocus())
        self.cmdline.tab_pressed.connect(lambda: self.active.view.setFocus())
        self.term_button = QToolButton()
        self.term_button.setAutoRaise(True)
        self.term_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.term_button.setIconSize(QSize(18, 18))
        self.term_button.setToolTip("Open a terminal in this folder (Ctrl+Shift+T); on a server's folder, an SSH session there. "
                                    "Right-click: administrator, SSH, interpreter.")
        self.term_button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.term_button.clicked.connect(lambda: self.open_terminal())
        self.term_button.customContextMenuRequested.connect(
            lambda pos: self.build_terminal_menu().popup(self.term_button.mapToGlobal(pos)))
        self._style_terminal_button()
        grip = BarGrip(row)
        grip.dragging.connect(lambda pos: self._bar_dragging("command", pos))
        grip.dropped.connect(lambda pos: self._bar_dropped("command", pos))
        lay.addWidget(grip)
        lay.addWidget(self.prompt)
        lay.addWidget(self.cmdline, 1)
        lay.addWidget(self.term_button)
        return row

    def _shade_bottom_bars(self) -> None:
        """109A: in a Metal theme the command line's row, the function keys and the status line are brushed bars and the
        function keys raised buttons, as in Roda; in Light and Dark they keep the plain window colour and flat keys."""
        shaded = theme.brush() is not None and not frost.active()
        for name, bar in (("commandrow", self.command_row), ("fkeybar", self.fkeys), ("statusrow", self.status_row)):
            bar.setObjectName(name)
            bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, shaded)
            bar.setStyleSheet(f"#{name}{{background:{theme.bar_background()};}}" if shaded else "")
        for b in self._fkey_buttons:
            b.setProperty("brushed", shaded)
            b.update()

    def _style_terminal_button(self) -> None:
        self.term_button.setIcon(icon_set.icon("terminal-2", theme.current()["fg"]))

    def build_terminal_menu(self) -> QMenu:
        """The right-click menu of the Terminal button."""
        menu = QMenu(self)
        menu.addAction("Open as Administrator").triggered.connect(lambda _c=False: self.open_terminal(admin=True))
        ssh = menu.addAction("Open an SSH Session to This Server")
        ssh.setEnabled(self.active.path.startswith(("sftp://", "scp://")))
        ssh.triggered.connect(lambda _c=False: self.open_ssh_terminal())
        sub = menu.addMenu("Interpreter")
        group = QActionGroup(menu)
        group.setExclusive(True)
        for p, path in self.profiles:
            act = sub.addAction(p.title if path else f"{p.title} (not found)")
            act.setCheckable(True)
            act.setEnabled(bool(path))
            act.setChecked(self.profile is not None and p.id == self.profile.id)
            group.addAction(act)
            act.triggered.connect(lambda _c=False, prof=p: self.set_profile(prof.id))
        return menu

    def _update_title(self) -> None:
        """The file manager is titled 'Dossier <machine name>', so several computers' windows are told apart.
        (Viewer and notepad windows are titled 'Dossier, Subject - <file name>'.)"""
        self.setWindowTitle(f"Dossier {machine_name()}" + (" (Administrator)" if self.elevated else ""))

    def _update_prompt(self) -> None:
        text = self.active.path
        metrics = self.prompt.fontMetrics()
        self.prompt.setText(metrics.elidedText(text, Qt.TextElideMode.ElideMiddle, 360) + ">")

    def _note_folder(self) -> None:
        """The folder you are in goes into the settings file at once, not only at closing: Roda offers it beside other programs' Open
        and Save boxes (Roda's card 4254A)."""
        self.settings.setValue("panel/current", self.active.path)

    def _space_pressed(self) -> None:
        if self._jumping():                            # a space inside a name being typed
            self._type_ahead(" ")
            return
        if self.cmdline.text():
            self.cmdline.insert(" ")
            self.cmdline.setFocus()
            return
        entry = None if self.active.is_home else self.active.current_entry()
        self.toggle_mark()
        if (entry is not None and entry.is_dir and entry.name != ".." and entry.path in self.selection
                and not self.active.model.has_tree_size(entry.path)):
            self.calculate_folder_sizes(paths=[entry.path])      # Space on a folder adds up its size, so the marked total is true

    def _enter_runs_command(self) -> bool:
        if self.cmdline.text().strip():
            self.run_command_line()
            return True
        return False

    def _backspace_edits_command(self) -> bool:
        if self._jump_backspace():
            return True
        if self.cmdline.text():
            self.cmdline.setFocus()
            self.cmdline.backspace()
            return True
        return False

    def run_command_line(self) -> None:
        """Run what is typed under the panels in the active panel's folder, as the normal user."""
        text = self.cmdline.text().strip()
        if not text:
            return
        if self._home_blocked("Command"):
            return
        if self.profile is None:
            self.dialogs.info("Command", "No command interpreter was found.")
            return
        if "%o" in text and self.other.loading:
            self.dialogs.info("Command", f"The other panel is still opening {self.other.pending_path}: %o would be the "
                                         "folder it showed before. Wait for it and try again.")
            return
        entry = self.active.current_entry()
        ph = Placeholders(current_name=self.fs.basename(entry.path) if entry else "",
                          current_path=entry.path if entry else "",
                          marked=tuple(self.active.marked_here()), folder=self.active.real_folder(), other=self.other.real_folder())
        try:
            command = expand(text, ph, self.profile)
        except (UnsafeArgument, ValueError) as e:
            self.dialogs.info("Command", str(e))
            return                                             # the text stays so it can be corrected
        self.cmdline.remember(text)
        self.cmdline.clear()
        cwd, profile = self.active.real_folder(), self.profile
        self._say(f"Running: {command}")

        def finished(job: Job) -> None:
            if job.state is JobState.FAILED:
                self.dialogs.info("Command", f"The command could not be run: {job.error}")
                return
            res = job.result
            if res.finished:
                if res.output.strip():
                    self.dialogs.show_output(command, res.output + ("\n[output cut]" if res.truncated else ""))
                self._say(f"Done (exit code {res.exit_code}): {command}")
            else:
                self._say(f"Still running (process {res.pid}): {command}")
            self.refresh()                                      # a command may have changed the files

        def ended_later(res) -> None:                           # from the watcher thread: hop to the GUI thread
            def show() -> None:
                if res.output.strip():
                    self.dialogs.show_output(command, res.output + ("\n[output cut]" if res.truncated else ""))
                self._say(f"Finished (exit code {res.exit_code}): {command}")
                self.refresh()
            self.dispatcher(show)

        self.cmd_runner.submit("Command",
                               lambda progress, cancel: run_command(profile, command, cwd, on_finish=ended_later),
                               on_done=finished)

    def open_terminal(self, admin: bool = False, profile=None, folder: str = "") -> None:
        """Open an interactive session in the panel's folder. Administrator (the right-click menu of the
        Terminal button) means the system's own permission prompt (Windows) or ``sudo -s`` typed inside the
        terminal: Dossier never sees a password and never raises its own rights."""
        profile = profile or self.profile
        panel = self.active                          # for the other panel's folder: switch to it (Tab), then open
        if profile is None:
            self.dialogs.info("Terminal", "No command interpreter was found.")
            return
        folder = folder or panel.real_folder()
        if folder.startswith(("sftp://", "scp://")):         # a server's folder: a session on that server, not on this computer
            if admin:
                self.dialogs.info("Terminal", "The administrator terminal is for this computer. For a server, open an SSH session.")
                return
            self.open_ssh_terminal(folder)
            return
        if "://" in folder:
            self.dialogs.info("Terminal", "A terminal can only open in a folder on this computer, or an SSH session in a folder on an SFTP server.")
            return
        try:
            launch = session_launch(profile, folder, admin=admin, windows_terminal=self.windows_terminal,
                                    which=self._which)
            self.launch_terminal(launch)
        except (OSError, UnsafeArgument) as e:
            self.dialogs.info("Terminal", str(e))
            return
        self._say(("Administrator terminal" if admin else "Terminal") + f" opened in {folder}")

    # the Home page -------------------------------------------------------------------------------------
    def _saved_list(self, key: str) -> list:
        value = self.settings.value(key, [])
        return [str(v) for v in (value if isinstance(value, list) else [value]) if v]

    def _save_list(self, key: str, items: list) -> None:
        self.settings.setValue(key, items)
        for panel in (self.left, self.right):
            if panel.is_home:
                panel.refresh()
        self.refresh_sidebar()

    def _home_blocked(self, what: str) -> bool:
        """True (after saying why) when the active panel shows the Home page: its entries are shortcuts, not files."""
        if self.active.is_home:
            self.dialogs.info(what, "The Home page lists shortcuts, not files. Open a folder first.")
            return True
        return False

    def _no_folder_yet(self, what: str) -> bool:
        """True (after saying why) while the active panel is still opening a folder, or has none (its first folder never
        answered): a new item would otherwise land in the previous folder, or in the program's own working folder."""
        if self.active.loading:
            self.dialogs.info(what, f"This panel is still opening {self.active.pending_path}. Wait for it, or press Esc, and try again.")
            return True
        if not self.active.path:
            self.dialogs.info(what, "This panel has no folder open yet. Open one first.")
            return True
        return False

    def _home_action(self, path: str) -> None:
        if path.startswith("trash:"):
            self.open_trash()
        elif path == ADD_NETWORK:
            self.add_network_share()
        elif path == TAILDROP_RECEIVE:
            self.receive_taildrop()
        elif self._home_server_action(path):
            return

    def pin_folder(self, folder: str = "") -> None:
        """Pin a folder (the active panel's, or the one given) to the Home page."""
        if not folder and (self.active.is_home or not self.active.path):
            self.dialogs.info("Pin", "Open the folder you want to pin first.")
            return
        path = folder or self.active.path
        if has_scheme(path):
            self.dialogs.info("Pin", "This is a list or an archive, not a folder. Open the folder itself to pin it.")
            return
        pins = self._saved_list("home/pins")
        if any(path_key(p) == path_key(path) for p in pins):
            self._say(f"{path} is already on the Home page")
            return
        self._save_list("home/pins", pins + [path])
        self._say(f"Pinned {path} to the Home page")

    def save_network_location(self, text: str) -> bool:
        """Save the address of a network folder on the Home page. Nothing is contacted: the address is only
        stored, and opened when the user opens it. Returns whether it was saved."""
        if not text or not text.strip():
            return False
        address = text.strip()
        if IS_WINDOWS and address.startswith("//"):
            address = address.replace("/", "\\")
        if "://" in address:
            self.dialogs.info("Add Network Location", "Only addresses that open as a folder can be saved for now, "
                              "such as \\\\server\\share. Servers (SFTP, WebDAV, FTP) are planned.")
            return False
        saved = self._saved_list("home/network")
        if any(path_key(a) == path_key(address) for a in saved):
            self._say(f"{address} is already on the Home page")
            return False
        self._save_list("home/network", saved + [address])
        self._say(f"Saved {address} on the Home page")
        return True

    def remove_from_home(self) -> None:
        """Take a pinned folder or a saved network location off the Home page. The folder itself is not touched."""
        row = self.active.table.currentIndex().row()
        entry = self.active.model.entry_at(row)
        if entry is None or not removable_from_home(entry.kind):
            self.dialogs.info("Remove", "Only pinned folders and saved network locations can be removed "
                              "from the Home page.")
            return
        if not self.dialogs.confirm("Remove from the Home page",
                                    f"Remove {entry.name} from the Home page?\n\nThe folder itself is not touched.",
                                    "Remove"):
            return
        key = "home/pins" if entry.kind == "pin" else "home/network"
        self._save_list(key, [p for p in self._saved_list(key) if path_key(p) != path_key(entry.path)])
        self._say(f"Removed {entry.name} from the Home page")

    # marks -------------------------------------------------------------------------------
    def toggle_mark(self) -> None:
        if self.active.is_home or self.active.is_map:
            return                                   # entries of the Home page are shortcuts: nothing to mark
        entry = self.active.current_entry()
        if entry is None:
            return
        self.selection.toggle(entry.path)
        table = self.active.table
        nxt = table.currentIndex().row() + 1
        if nxt < self.active.model.entry_count():
            table.setCurrentIndex(self.active.model.index(nxt, 0))

    def _entry_paths(self) -> list:
        m = self.active.model
        return [m.entry_at(r).path for r in range(m.entry_count()) if not m.is_up_row(r)]

    def mark_by_pattern(self, mark: bool = True) -> None:
        """``+``: ask for wildcard patterns, and optionally size, date and attributes, and mark (or, with ``-``, unmark)
        the matching items of the active panel. Files by default; a pattern ending in / is for folders. Size, date and attributes
        are tested as Search tests them (``core.search.fits``), on the listing the panel already holds."""
        if self.active.is_home or self.active.is_map:
            return
        title = "Mark by Pattern" if mark else "Unmark by Pattern"
        last = str(self.settings.value("mark/pattern", "*.*") or "*.*")
        answer = self.dialogs.ask_mark(title, last)
        if answer is None:
            return
        text, criteria = answer
        if not text.strip() and criteria.describe() == "everything":
            return                                       # an empty box: nothing asked for, nothing changes
        text = text.strip() or "*"                       # no name but a size, date or attribute: every name that passes it
        why = patterns.describe(text)
        if why:
            self.dialogs.info(title, why)
            return
        self.settings.setValue("mark/pattern", text)
        wanted = patterns.parse(text, case_sensitive=self.fs.case_sensitive)
        model = self.active.model
        hits = []
        for r in range(model.entry_count()):
            e = model.entry_at(r)
            if e is not None and not model.is_up_row(r) and e.kind not in ("header", "action") \
                    and wanted.matches(self.fs.basename(e.path), e.is_dir) and search.fits(e, criteria):
                hits.append(e.path)
        if mark:
            self.selection.add(hits)
        else:
            self.selection.remove(hits)
        n = len(hits)
        what = text if criteria.describe() == "everything" else f"{text} {criteria.describe()}"
        self._say(f"{'Marked' if mark else 'Unmarked'} {n} item{'s' if n != 1 else ''} matching {what}" if n
                  else f"Nothing matches {what}")

    def select_all(self) -> None:
        if self.active.is_home or self.active.is_map:
            return
        self.selection.add(self._entry_paths())

    def invert_selection(self) -> None:
        if self.active.is_home or self.active.is_map:
            return
        self.selection.invert(self._entry_paths())

    def _remember_sizes(self, panel) -> None:
        """Keep the sizes of the items just listed, so the status line never has to ask the disk for them."""
        model = panel.model
        if model.is_home:
            return
        for r in range(model.entry_count()):
            e = model.entry_at(r)
            if e is not None and not model.is_up_row(r):
                self._sizes[e.path] = 0 if e.is_dir else e.size
        if len(self._sizes) > 200_000:               # a long session: start again from what is on screen
            self._sizes.clear()

    def _update_status(self) -> None:
        here = self.active.marked_here()
        elsewhere = len(self.selection) - len(here)
        note = f"; {elsewhere} more in the other panel (not used here)" if elsewhere > 0 else ""
        if not here:
            self.status.setText("No items marked here" + note)
            return
        total, missing = 0, []
        for p in here[:SIZE_LIMIT]:
            size = self._sizes.get(p)
            if size is None:                         # marked somewhere that is not listed now: found out on a thread
                missing.append(p)
            else:
                total += size
        if missing:
            self._fetch_sizes(missing[:STAT_LIMIT])
        more = "" if len(here) <= SIZE_LIMIT and not missing else "+"
        self.status.setText(f"{len(here)} marked, {human_size(total)}{more}, in this panel{note}")

    def _fetch_sizes(self, paths: list) -> None:
        """Ask the disk for sizes on a thread (a dead share must not freeze the window), then redo the status line."""
        if self._size_thread is not None and self._size_thread.is_alive():
            return
        fs = self.fs

        def work() -> None:
            found = {}
            for p in paths:
                try:
                    e = fs.stat(p)
                    found[p] = 0 if e.is_dir else e.size
                except OSError:
                    found[p] = 0

            def deliver() -> None:
                self._sizes.update(found)
                self._update_status()
            self.dispatcher(deliver)

        self._size_thread = threading.Thread(target=work, daemon=True, name="dossier-sizes")
        self._size_thread.start()

    # commands -------------------------------------------------------------------------------
    def _settle(self, plan: Plan, *, permanent_told: bool = False) -> Optional[Plan]:
        """Show blocking problems, ask about conflicts, and about older files that are lost for good where there is no recycle bin
        (``permanent_told``: the caller's own question said so, or this run asks nothing). Returns a plan ready to run, or None."""
        if plan.blocking:
            self.dialogs.info(plan.title, "\n".join(plan.blocking))
            return None
        if not plan.ops:
            self.dialogs.info(plan.title, "Nothing to do.\n" + "\n".join(plan.warnings[:8]))
            return None
        if plan.conflicts:
            choice = self.dialogs.ask_conflicts(conflict_rows(plan, self.fs),
                                                self.fs.dirname(plan.ops[plan.conflicts[0]].dst))
            if choice is None:
                return None
            plan = plan.resolve_each(choice, self.fs)
            if plan.conflicts:
                self.dialogs.info(plan.title, "Some items cannot be overwritten (folders, or the item itself). "
                                              "Choose Skip or Keep Both.")
                return None
            if not plan.ops:
                return None
        if plan.permanent_note and not permanent_told and not self.dialogs.confirm(
                "Replace Permanently", plan.permanent_note + ".", "Replace permanently"):
            return None
        return plan

    # the system clipboard: Ctrl+C / Ctrl+X / Ctrl+V, also with Explorer and other file managers ----------
    def _to_clipboard(self, cut: bool) -> None:
        if self.active.is_home:
            return
        sources = self.active.targets()
        if not sources:
            return
        file_clipboard.put(sources, cut)
        n = len(sources)
        self._say(f"{'Cut' if cut else 'Copied'} {n} item{'s' if n != 1 else ''} to the clipboard")

    def clip_copy(self) -> None:
        self._to_clipboard(False)

    def clip_cut(self) -> None:
        self._to_clipboard(True)

    def clip_paste(self) -> None:
        if self._home_blocked("Paste"):
            return
        sources, cut = file_clipboard.get()
        if not sources:
            if not self.paste_content():                      # a picture or text on the clipboard becomes a new file
                self._say("The clipboard holds no files, picture or text")
            return
        if self.active.loading:
            self.dialogs.info("Paste", f"This panel is still opening {self.active.pending_path}. Wait for it, or press "
                                       "Esc, and try again.")
            return
        dest = self.active.path

        def build(watch):
            return (plan_move if cut else plan_copy)(self.fs, sources, dest, watch=watch)

        def go(plan: Plan) -> None:
            plan = self._settle(plan)
            if plan is None:
                return
            self._run(plan, unmark=sources, remember=self.intent_for(plan, sources, dest))
            if cut:
                file_clipboard.clear_if_ours(sources)

        self._plan_in_background("Preparing the paste", build, go)

    def delete(self, permanent: bool = False) -> None:
        if self.active.path.startswith("trash:"):
            self.delete_in_trash()                   # what is in the Trash can only go for good
            return
        if self.active.is_home:
            self.remove_from_home()                  # only shortcuts can go, and only from the page, never the folder
            return
        sources = self.active.targets()
        if not sources:
            return
        if zip_parts(self.active.path) is not None:     # inside an open zip: the zip is written again without them
            self._delete_in_zip(sources)
            return
        self._plan_in_background("Preparing the delete", lambda watch: plan_delete(self.fs, sources, to_trash=not permanent),
                                 lambda plan: self._confirm_delete(plan, sources, permanent))

    def _marked_by_assistant(self, sources: list) -> bool:
        """Whether ``sources`` are marks an assistant set and the owner has not touched since (the marks the assistant left are kept by
        ``_assistant_selection``; any change to the selection after that makes them the owner's)."""
        left = getattr(self, "_assistant_marks", None)
        if not left or frozenset(self.selection.paths()) != left:
            return False
        return any(path_key(s) in {path_key(p) for p in left} for s in sources)

    def _confirm_delete(self, plan: Plan, sources: list, permanent: bool) -> None:
        if plan.blocking or not plan.ops:
            self._settle(plan)
            return
        names = "\n".join(self.fs.basename(op.src) for op in plan.ops[:6])
        more = "" if len(plan.ops) <= 6 else f"\nand {len(plan.ops) - 6} more"
        if self._marked_by_assistant(sources):
            more += f"{chr(10) * 2}An assistant marked these, not you: look at the list before you go on."
        if permanent:
            ok = self.dialogs.confirm("Delete Permanently", f"Delete {len(plan.ops)} item(s) permanently? "
                                      f"This cannot be undone.\n\n{names}{more}", "Delete permanently")
        elif any(not op.to_trash for op in plan.ops):
            lost = [op for op in plan.ops if not op.to_trash]
            rest = len(plan.ops) - len(lost)
            text = (f"{len(lost)} of {len(plan.ops)} item(s) are on a network drive, server or USB stick, which has no {BIN}: "
                    f"{'they' if len(lost) != 1 else 'it'} will be deleted permanently and cannot be brought back."
                    + (f" The other {rest} go to the {BIN}." if rest else ""))
            ok = self.dialogs.confirm("Delete from a Network Drive or USB Stick", f"{text}{chr(10) * 2}{names}{more}",
                                      "Delete permanently")
        else:
            ok = self.dialogs.confirm("Delete", f"Move {len(plan.ops)} item(s) to the {BIN}?\n\n{names}{more}", "Delete")
        if ok:
            self._run(plan, remember=self.intent_for(plan, sources))

    def undo(self) -> None:
        if self.busy or getattr(self, "_undoing", False):
            return
        self._undoing = True                         # renames put back on a NAS or a server take a while: on a thread, one at a time

        def done(report) -> None:
            self._undo_done(report)

        def end() -> None:
            self._undoing = False
        run_in_background(self, self.cmd_runner, "Undoing", lambda progress, cancel: self.undo_log.undo_last(self.fs),
                          on_result=done, tracked=self._size_jobs, indeterminate=True, failed_title="Undo", on_end=end)

    def _undo_done(self, report) -> None:
        if report is None:
            self._say("Nothing to undo (undo covers renames, moves on the same drive, and new folders)")
            return
        self.selection.remap(report.moved)
        self.selection.remove(report.removed)
        self.refresh()
        if report.problems:
            self.dialogs.info("Undo " + report.label.lower(),
                              "Some steps could not be undone:" + chr(10) + chr(10).join(report.problems[:10]))
        else:
            self._say(f"Undid: {report.label}")

    # session ----------------------------------------------------------------------------------------
    def _restore(self, start) -> None:
        home = os.path.expanduser("~")
        geometry = self.settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        else:
            self.resize(1100, 640)
        for panel, given, key in ((self.left, start[0], "left"), (self.right, start[1], "right")):
            saved = self.settings.value(f"panel/{key}_tabs", [])
            saved = [str(p) for p in (saved if isinstance(saved, list) else [saved]) if p]
            path = given or self.settings.value(f"panel/{key}", home) or home
            if not panel.set_folder(path):
                panel.set_folder(home)
            if saved and not given:                   # the saved tabs, unless the caller asked for a folder
                panel.restore_tabs(saved, int(self.settings.value(f"panel/{key}_tab", 0) or 0))
            state = self.settings.value(f"panel/{key}_header")
            if state is not None:
                panel.restore_header(state)
        sizes = self.settings.value("window/split")
        if sizes:
            self.panel_split.setSizes([int(s) for s in sizes])

    def about(self) -> None:
        self.dialogs.info(f"About {APP_NAME}", about_html())

    def _quit_busy(self) -> str:
        """Why ``dossier quit`` cannot close this window now ("" when it can): unsaved text in a notepad is never thrown away."""
        from .quit_command import unsaved_in
        names = unsaved_in(self.editors)
        return f"the notepad has unsaved changes in {', '.join(names)}" if names else ""

    def _quit_unasked(self) -> None:
        self._close_unasked = True
        self.close()
        self._close_unasked = False                  # it may have stayed open (unsaved text): the next close asks again

    def _may_stop_jobs(self) -> bool:
        """Closing stops the operations that run or wait: asked first, unless ``dossier quit`` or the end of the Windows session closes it."""
        n = len(self._jobs)
        if not n or getattr(self, "_close_unasked", False) or QApplication.instance().isSavingSession():
            return True
        later = "They are offered again at the next start." if self.copy_settings()["remember_queue"] else "What is not done yet stays undone."
        return self.dialogs.confirm("Close Dossier", f"{n} operation{'s are' if n != 1 else ' is'} still running or waiting "
                                    f"({self._jobs[0].label}). Closing Dossier stops {'them' if n != 1 else 'it'}. {later}", "Stop and Close")

    def closeEvent(self, event) -> None:
        if not self._may_stop_jobs():
            event.ignore()
            return
        self.thumbs.shutdown()                      # the thumbnail threads end before the window does
        watch = getattr(self, "_stall_watch", None)
        if watch is not None:
            watch.stop()
        for v in list(self.viewers):
            v.close()
        for ed in list(self.editors):
            if not ed.close():                       # the user cancelled a save question: stay open
                event.ignore()
                return
        if not self.finish_write_backs():
            event.ignore()
            return
        self._closing = True
        self.error_log.stop()                         # the hooks go back to Python's own: they must not outlive the window
        stage.clean_up(everything=True)              # what a drag out of an archive or a server copied for another program
        for job in list(self._jobs) + list(self._size_jobs) + list(self._plans):
            job.cancel()
        self.disconnect_all_servers()                # the ssh processes end with the program
        if self.assistant_config().enabled:
            from ..assistant import bridge as assistant_bridge
            assistant_bridge.clear_state()           # an assistant must not think the window is still there
        self.stop_space_maps()                              # every gdu still reading a map is ended
        for runner in (self.cmd_runner, self.plan_runner):
            runner.shutdown(wait=False, cancel_futures=True)        # a listing stuck on a dead share must not hold us
        self.settings.setValue("window/geometry", self.saveGeometry())
        self.settings.setValue("window/split", self.panel_split.sizes())
        self.settings.setValue("panel/left", self.left.path)
        self.settings.setValue("panel/right", self.right.path)
        for key, panel in (("left", self.left), ("right", self.right)):
            self.settings.setValue(f"panel/{key}_tabs", panel.tab_paths())
            self.settings.setValue(f"panel/{key}_tab", panel.tabs.currentIndex())
        self.settings.setValue("panel/left_header", self.left.table.horizontalHeader().saveState())
        self.settings.setValue("panel/right_header", self.right.table.horizontalHeader().saveState())
        self.settings.sync()
        # The running copy was cancelled above and stops between chunks, removing its part file; one stuck on a dead share cannot
        # stop, so the window waits a few seconds, not for ever (the program then ends after its own short grace, gui/app.leave).
        self.runner.shutdown(wait=True, timeout=CLOSE_WAIT)
        super().closeEvent(event)
