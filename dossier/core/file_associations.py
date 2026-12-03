"""Dossier in Windows' "Open with" for its file types (card 69C), and as the default where nobody chose (questions 98-105).

Windows lets no program make itself the user's default for a type: the user clicks "Always" himself (Settings > Default apps), and
Windows keeps that pick as ``UserChoice``, guarded by a hash. What a program can do is offer itself: a ProgID (a named way to open
files) listed under each extension's ``OpenWithProgids``. That is what the switches in Settings > Opening Files and the installer's
ticks do, per user, under ``HKEY_CURRENT_USER\\Software\\Classes`` (no administrator rights). Taking it away deletes exactly what was
written.

Five groups, each a switch: pictures (``dossier view``, the glass viewer), text files (``dossier edit``, the notepad), and documents,
spreadsheets and PDF (``dossier view``, the F3 viewer on its own; question 98A). The installer's ticks write the same keys
(``installer/dossier.iss``; a test keeps the lists equal).

``dossier register`` (question 102A) writes the same keys from the command line: per user, or with ``--machine`` for every user
(``HKEY_LOCAL_MACHINE``), or into a .reg file for a build to import into an image's SOFTWARE hive. With ``--default`` it also sets each
extension's own default (question 104A), keeping the old value beside it so taking it away puts it back. That is what a double-click
opens where nobody chose (a rescue PE, a fresh image); a user's own ``UserChoice`` still wins and is never touched. Where one
extension is in two groups (.csv: notepad and spreadsheet), the first group in ``GROUPS`` is its default (question 101A).

Nothing here imports Qt, and the registry is reached through a writer object (``WinRegistry`` for real, ``RegFile`` for a .reg file,
a fake in the tests).
"""
from __future__ import annotations

import codecs
import os
import sys
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol

BS = chr(92)
CLASSES = BS.join(("Software", "Classes"))
APP_KEY = BS.join((CLASSES, "Applications", "dossier.exe"))
FILE_EXTS = BS.join(("Software", "Microsoft", "Windows", "CurrentVersion", "Explorer", "FileExts"))
EXE_NAME = "dossier.exe"
PREVIOUS = "Dossier.Previous"      # beside an extension's default: what it was before ``--default`` (empty: there was none)


def key_path(*parts: str) -> str:
    return BS.join(parts)


@dataclass(frozen=True)
class Group:
    key: str               # "picture", "text", "document", "sheet" or "pdf"
    progid: str
    friendly: str          # the name Windows shows in Open with
    verb: str              # the command word: "view" or "edit"
    extensions: tuple
    label: str             # the switch in Settings


PICTURES = Group("picture", "Dossier.Picture", "Dossier Picture Viewer", "view",
                 (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".svg"),
                 "Offer Dossier's Picture Viewer in Open With")
TEXTS = Group("text", "Dossier.Text", "Dossier Notepad", "edit",
              (".txt", ".md", ".log", ".ini", ".cfg", ".json", ".xml", ".yaml", ".yml", ".csv", ".ps1", ".inf"),
              "Offer Dossier's Notepad in Open With")
DOCUMENTS = Group("document", "Dossier.Document", "Dossier Document Viewer", "view",
                  (".docx", ".doc", ".odt", ".rtf", ".epub"),
                  "Offer Dossier's Document Viewer in Open With")
SHEETS = Group("sheet", "Dossier.Sheet", "Dossier Spreadsheet Viewer", "view",
               (".xlsx", ".xls", ".ods", ".csv", ".tsv", ".sqlite", ".sqlite3"),
               "Offer Dossier's Spreadsheet Viewer in Open With")
PDFS = Group("pdf", "Dossier.PDF", "Dossier PDF Viewer", "view", (".pdf",), "Offer Dossier's PDF Viewer in Open With")
GROUPS = (PICTURES, TEXTS, DOCUMENTS, SHEETS, PDFS)       # the order decides the default of an extension in two groups (101A)
BY_KEY = {g.key: g for g in GROUPS}


class Registry(Protocol):
    """What this module needs of the registry, under one root (HKEY_CURRENT_USER or HKEY_LOCAL_MACHINE). A value of None is written as
    REG_NONE (an empty marker, as Windows itself writes OpenWithProgids). ``get_value`` returns None for a missing value, and "" for an
    empty one."""

    def set_value(self, path: str, name: str, value: Optional[str]) -> None: ...
    def get_value(self, path: str, name: str) -> Optional[str]: ...
    def delete_value(self, path: str, name: str) -> None: ...
    def delete_tree(self, path: str) -> None: ...
    def list_values(self, path: str) -> list: ...
    def notify_changed(self) -> None: ...


def exe_path(frozen: Optional[bool] = None, executable: Optional[str] = None) -> Optional[str]:
    """The program Windows should start: the running exe of the installed or one-file build. None when run from source, where there
    is no exe of Dossier's own to name (``python.exe -m dossier`` is not something to register)."""
    frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    return (executable or sys.executable) if frozen else None


def groups_named(names) -> list:
    """The groups for the words ``picture``, ``text``, ``document``, ``sheet``, ``pdf`` (plurals and ``all`` too); all of them when
    none are named. A word that is no group raises ValueError."""
    if not names or "all" in names:
        return list(GROUPS)
    found = []
    for name in names:
        word = name.lower()
        group = BY_KEY.get(word) or BY_KEY.get(word[:-1] if word.endswith("s") else word)
        if group is None:
            raise ValueError(f"no such group: {name} (picture, text, document, sheet, pdf or all)")
        if group not in found:
            found.append(group)
    return found


def default_group(extension: str) -> Optional[Group]:
    """The group whose program a double-click opens for ``extension`` when Dossier is the default: the first group that has it."""
    for group in GROUPS:
        if extension in group.extensions:
            return group
    return None


def open_command(group: Group, exe: str) -> str:
    """The command Windows runs: the exe in quotes (a path with spaces), the verb, and the file in quotes."""
    return f'"{exe}" {group.verb} "%1"'


def general_command(exe: str) -> str:
    """The general ``Applications\\dossier.exe`` entry Windows always keeps: ``dossier open`` opens the file by its kind, a picture in
    the viewer and text in the notepad (question 75A), instead of only showing its folder."""
    return f'"{exe}" open "%1"'


def _progid_key(group: Group) -> str:
    return key_path(CLASSES, group.progid)


def _command_key(group: Group) -> str:
    return key_path(_progid_key(group), "shell", "open", "command")


def _extension_key(extension: str) -> str:
    return key_path(CLASSES, extension)


def _with_progids_key(extension: str) -> str:
    return key_path(CLASSES, extension, "OpenWithProgids")


def _supported_key() -> str:
    return key_path(APP_KEY, "SupportedTypes")


def enable(reg: Registry, group: Group, exe: str) -> None:
    """Offer Dossier for the group's extensions. Safe to run again (it rewrites the same values, so a moved exe is corrected)."""
    reg.set_value(_progid_key(group), "", group.friendly)
    reg.set_value(_progid_key(group), "FriendlyTypeName", group.friendly)
    reg.set_value(key_path(_progid_key(group), "DefaultIcon"), "", f'"{exe}",0')
    reg.set_value(_command_key(group), "", open_command(group, exe))
    reg.set_value(APP_KEY, "FriendlyAppName", "Dossier")
    reg.set_value(key_path(APP_KEY, "DefaultIcon"), "", f'"{exe}",0')
    reg.set_value(key_path(APP_KEY, "shell", "open", "command"), "", general_command(exe))
    for extension in group.extensions:
        reg.set_value(_with_progids_key(extension), group.progid, None)
        reg.set_value(_supported_key(), extension, None)
    reg.notify_changed()


def disable(reg: Registry, group: Group) -> None:
    """Take away exactly what ``enable`` (and ``set_default``) wrote for the group: its ProgID, its entries in each extension's list,
    its supported types (an extension another group that is still on also has stays), and a default it set. The program's own key goes
    when no group is left. Another program's entries and the user's own choice are never touched."""
    clear_default(reg, group, notify=False)
    others = [g for g in GROUPS if g is not group and reg.get_value(_command_key(g), "") is not None]
    for extension in group.extensions:
        reg.delete_value(_with_progids_key(extension), group.progid)
        if not any(extension in g.extensions for g in others):
            reg.delete_value(_supported_key(), extension)
    reg.delete_tree(_progid_key(group))
    if not reg.list_values(_supported_key()):
        reg.delete_tree(APP_KEY)
    reg.notify_changed()


def set_default(reg: Registry, group: Group, user_choice: Optional[Callable] = None, keep_previous: bool = True) -> list:
    """Make the group's ProgID each extension's own default (``Software\\Classes\\.txt`` = ``Dossier.Text``), for the extensions whose
    default group this is (question 101A). The old value is kept beside it as ``Dossier.Previous`` (``keep_previous``; a .reg file for
    an image cannot know it), so ``clear_default`` puts it back. ``UserChoice`` is never written: ``user_choice(extension)`` reads it,
    and the extensions where the user chose another program himself are returned as ``(extension, his ProgID)``; those stay his."""
    theirs = []
    for extension in group.extensions:
        if default_group(extension) is not group:
            continue
        key = _extension_key(extension)
        current = reg.get_value(key, "")
        if current != group.progid:
            if keep_previous and reg.get_value(key, PREVIOUS) is None:
                reg.set_value(key, PREVIOUS, current or "")
            reg.set_value(key, "", group.progid)
        chosen = user_choice(extension) if user_choice else None
        if chosen and chosen != group.progid:
            theirs.append((extension, chosen))
    reg.notify_changed()
    return theirs


def clear_default(reg: Registry, group: Group, notify: bool = True) -> None:
    """Undo ``set_default``: where the extension's default is still the group's ProgID, put back the value kept beside it (or remove the
    default when there was none). A default someone else set since is left as it is."""
    for extension in group.extensions:
        key = _extension_key(extension)
        previous = reg.get_value(key, PREVIOUS)
        if reg.get_value(key, "") == group.progid:
            if previous:
                reg.set_value(key, "", previous)
            else:
                reg.delete_value(key, "")
        if previous is not None and reg.get_value(key, "") != group.progid:
            reg.delete_value(key, PREVIOUS)
    if notify:
        reg.notify_changed()


def is_default(reg: Registry, group: Group) -> bool:
    """Whether every extension whose default group this is has the group's ProgID as its own default."""
    mine = [e for e in group.extensions if default_group(e) is group]
    return bool(mine) and all(reg.get_value(_extension_key(e), "") == group.progid for e in mine)


def is_enabled(reg: Registry, group: Group, exe: Optional[str] = None) -> bool:
    """Whether the group is on: its command is written, and (when ``exe`` is given) names this program, so a copy elsewhere shows as
    off here (a copy whose old place is gone takes the switches over at start, ``take_over_on_start``). This reads the registry, so
    call it on a thread."""
    command = reg.get_value(_command_key(group), "")
    if command is None:
        return False
    return exe is None or command == open_command(group, exe)


def registered_exe(reg: Registry, group: Group) -> Optional[str]:
    """The program the group's command names (the text between the first pair of quotes), or None when the group is off."""
    command = reg.get_value(_command_key(group), "")
    if not command or not command.startswith('"'):
        return None
    end = command.find('"', 1)
    return command[1:end] if end > 1 else None


def take_over_on_start(reg: Registry, exe: str, exists: Callable = os.path.exists) -> list:
    """Question 76A, run when Dossier starts: a group that is on for a copy at a place that no longer exists (the one-file exe was
    moved) is pointed at this copy, without asking; a group on for another copy that still exists is left alone. A group on for this
    copy whose general entry is older (before ``dossier open``, question 75A) is rewritten too. Returns the groups rewritten."""
    done = []
    for group in GROUPS:
        old = registered_exe(reg, group)
        if old is None:
            continue
        stale_general = old == exe and reg.get_value(key_path(APP_KEY, "shell", "open", "command"), "") != general_command(exe)
        if (old != exe and not exists(old)) or stale_general:
            enable(reg, group, exe)
            done.append(group)
    return done


@dataclass
class Registered:
    """What ``register`` did, for the command line to report."""
    groups: list
    exe: str
    default: bool
    theirs: list = field(default_factory=list)       # (extension, ProgID) the user chose himself; Dossier is only offered there


def register(reg: Registry, groups: list, exe: str, default: bool = False, user_choice: Optional[Callable] = None,
             keep_previous: bool = True) -> Registered:
    """``dossier register``: offer each group (``enable``), and with ``default`` also make it the default where nobody chose."""
    done = Registered(list(groups), exe, default)
    for group in groups:
        enable(reg, group, exe)
    if default:
        for group in groups:
            done.theirs += set_default(reg, group, user_choice, keep_previous)
    return done


def unregister(reg: Registry, groups: list) -> None:
    """``dossier unregister``: take each group away, its default too."""
    for group in groups:
        disable(reg, group)


class WinRegistry:
    """The real registry (Windows only), under HKEY_CURRENT_USER, or HKEY_LOCAL_MACHINE with ``machine`` (administrator rights)."""

    def __init__(self, machine: bool = False) -> None:
        import winreg
        self._w = winreg
        self._root = winreg.HKEY_LOCAL_MACHINE if machine else winreg.HKEY_CURRENT_USER

    def set_value(self, path: str, name: str, value: Optional[str]) -> None:
        w = self._w
        with w.CreateKeyEx(self._root, path, 0, w.KEY_WRITE) as key:
            if value is None:
                w.SetValueEx(key, name, 0, w.REG_NONE, b"")
            else:
                w.SetValueEx(key, name, 0, w.REG_SZ, value)

    def get_value(self, path: str, name: str) -> Optional[str]:
        w = self._w
        try:
            with w.OpenKey(self._root, path, 0, w.KEY_READ) as key:
                value, kind = w.QueryValueEx(key, name)
        except OSError:
            return None
        return value if isinstance(value, str) else ""

    def delete_value(self, path: str, name: str) -> None:
        w = self._w
        try:
            with w.OpenKey(self._root, path, 0, w.KEY_SET_VALUE) as key:
                w.DeleteValue(key, name)
        except OSError:
            pass                                       # it was not there

    def delete_tree(self, path: str) -> None:
        w = self._w
        try:
            with w.OpenKey(self._root, path, 0, w.KEY_READ | w.KEY_WRITE) as key:
                while True:
                    try:
                        child = w.EnumKey(key, 0)
                    except OSError:
                        break
                    self.delete_tree(path + BS + child)
            w.DeleteKey(self._root, path)
        except OSError:
            pass

    def list_values(self, path: str) -> list:
        w = self._w
        names = []
        try:
            with w.OpenKey(self._root, path, 0, w.KEY_READ) as key:
                index = 0
                while True:
                    try:
                        names.append(w.EnumValue(key, index)[0])
                    except OSError:
                        break
                    index += 1
        except OSError:
            pass
        return names

    def notify_changed(self) -> None:
        """Tell Explorer that file associations changed (SHCNE_ASSOCCHANGED), so Open with shows the change at once."""
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)


def user_choice_reader(reg: Optional[Registry] = None) -> Callable:
    """``user_choice(extension)``: the ProgID the user picked with "Always" for an extension (always under HKEY_CURRENT_USER, also when
    writing for the machine), or None. Read only: Dossier never writes it."""
    reg = reg or WinRegistry()

    def user_choice(extension: str) -> Optional[str]:
        return reg.get_value(key_path(FILE_EXTS, extension, "UserChoice"), "ProgId") or None

    return user_choice


class RegFile:
    """A registry writer that writes nothing: it collects the keys and gives them as a .reg file (``text``, ``write``), for a build to
    import into a loaded hive. ``root`` stands for ``Software``: ``HKEY_LOCAL_MACHINE\\SOFTWARE`` for every user,
    ``HKEY_CURRENT_USER\\Software`` for one, or the key an image's SOFTWARE hive is loaded under (``HKEY_LOCAL_MACHINE\\IANITOR_ASSOC``).
    It only knows what it was given, so it is for writing, not for taking keys away."""

    MACHINE = BS.join(("HKEY_LOCAL_MACHINE", "SOFTWARE"))
    USER = BS.join(("HKEY_CURRENT_USER", "Software"))

    def __init__(self, root: str) -> None:
        self.root = root.rstrip(BS)
        self.keys: dict = {}                            # path -> {name: value}, in the order written

    def full_key(self, path: str) -> str:
        parts = path.split(BS)
        if parts and parts[0].lower() == "software":
            parts = parts[1:]
        return BS.join([self.root] + parts)

    def set_value(self, path: str, name: str, value: Optional[str]) -> None:
        self.keys.setdefault(path, {})[name] = value

    def get_value(self, path: str, name: str) -> Optional[str]:
        return self.keys.get(path, {}).get(name)

    def delete_value(self, path: str, name: str) -> None:
        self.keys.get(path, {}).pop(name, None)

    def delete_tree(self, path: str) -> None:
        for key in [k for k in self.keys if k == path or k.startswith(path + BS)]:
            del self.keys[key]

    def list_values(self, path: str) -> list:
        return list(self.keys.get(path, {}))

    def notify_changed(self) -> None:
        pass

    @staticmethod
    def _quoted(text: str) -> str:
        return '"' + text.replace(BS, BS + BS).replace('"', BS + '"') + '"'

    def text(self) -> str:
        """The .reg file: Windows Registry Editor 5, one block per key, CRLF line ends."""
        lines = ["Windows Registry Editor Version 5.00", ""]
        for path, values in self.keys.items():
            lines.append("[" + self.full_key(path) + "]")
            for name, value in values.items():
                lines.append(("@" if name == "" else self._quoted(name)) + "=" + ("hex(0):" if value is None else self._quoted(value)))
            lines.append("")
        crlf = chr(13) + chr(10)
        return crlf.join(lines) + crlf

    def write(self, path: str) -> None:
        """Write the file as reg.exe and regedit expect it: UTF-16 little-endian with its byte-order mark."""
        with open(path, "wb") as f:
            f.write(codecs.BOM_UTF16_LE + self.text().encode("utf-16-le"))
