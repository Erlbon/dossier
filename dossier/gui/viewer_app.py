"""``dossier view``: the picture viewer on its own, with no file manager window behind it; any other file in the F3 viewer on its own.

    dossier view [--glass frosted|dim|solid|0-100] [--scheme auto|light|dark] file...

A document, a spreadsheet, a PDF or any file that is not a picture opens the F3 viewer window alone, with every file named (question
98A; F4 there starts the notepad on its own). One picture opens the glass viewer with the other pictures of its folder following (the arrow keys and the wheel step through them); several pictures
open just those; a folder opens its first picture. The look is what was chosen in Settings, unless a parameter says otherwise for this
run: ``--glass`` is a mode (``frosted``, the default, then ``dim`` or ``solid``), how much shows through (0 is solid, 100 almost clear), or
both as ``frosted:60``; ``--scheme`` is the colour scheme of the layer and the bar.
"""
from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from ..core import glass, viewmodes

USAGE = "dossier view [--glass frosted|dim|solid|0-100] [--scheme auto|light|dark] file..."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dossier view", description="Show pictures in the see-through glass viewer, and any other "
                                     "file (a document, a spreadsheet, a PDF) in the F3 viewer on its own.")
    parser.add_argument("paths", nargs="*", metavar="file", help="a picture (its folder's pictures follow), several pictures, a folder, "
                                                                "or any other files")
    parser.add_argument("--glass", metavar="LOOK", help="frosted (default), dim, solid, a number 0-100 for how much shows through, or frosted:60")
    parser.add_argument("--scheme", choices=("auto", "roda", "light", "dark", "metal-light", "metal-dark"),
                        help="the colour scheme of the glass and the bar (roda: the theme Roda wears)")
    parser.add_argument("--blur", choices=("snapshot", "acrylic", "plain"), default="snapshot",
                        help="frosted only: snapshot (a blurred picture of the screen, default) or Windows' own blur, acrylic or plain; experimental")
    parser.add_argument("--tint", metavar="RRGGBB", help="frosted only: the colour laid over the blur (default ffffff); experimental")
    return parser


def pictures_for(paths: list) -> tuple:
    """``(pictures, first index)`` for what was named on the command line; ``([], 0)`` when there is no picture in it."""
    named = [os.path.abspath(p) for p in paths]
    if len(named) == 1:
        path = named[0]
        if os.path.isdir(path):
            try:
                found = viewmodes.image_siblings(os.listdir(path))
            except OSError:
                return [], 0
            return [os.path.join(path, n) for n in found], 0
        return viewmodes.pictures_around(path) if os.path.isfile(path) and viewmodes.is_image_name(path) else ([], 0)
    return [p for p in named if os.path.isfile(p) and viewmodes.is_image_name(p)], 0


def files_for(paths: list) -> list:
    """The files for the F3 viewer on its own: every named file, when at least one of them is not a picture (pictures alone, or a
    folder, go to the glass viewer). Empty otherwise."""
    named = [os.path.abspath(p) for p in paths if os.path.isfile(p)]
    return named if any(not viewmodes.is_image_name(p) for p in named) else []


def self_command() -> list:
    """How to start this Dossier again: the exe of a build, or ``python -m dossier`` from source."""
    return [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "dossier"]


def start_notepad(path: str, replace: bool = False, popen=None) -> None:
    """F4 in the viewer on its own: the notepad on its own, as ``dossier edit`` (there is no file manager here to host it)."""
    import subprocess
    (popen or subprocess.Popen)(self_command() + ["edit", path])


def view_files(app, files: list, manager, settings, show: bool = True):
    """The F3 viewer window with ``files``, alone; the window when ``show`` is False (for tests), else the exit code."""
    from .quit_command import QuitListener
    from .viewer import TextViewerWindow
    window = TextViewerWindow(files, 0)
    window._theme = manager
    window.edit_requested.connect(lambda p, replace: start_notepad(p, replace))
    window.quit_listener = QuitListener(window, settings.fileName(), "viewer", lambda: "", window.close)   # dossier quit
    window.show()
    if not show:
        return window
    from .app import leave
    return leave(app.exec())


def main(args: list, *, settings_path: Optional[str] = None, show: bool = True) -> int:
    parser = build_parser()
    ns = parser.parse_args(args)
    try:
        asked_mode, asked_level = glass.parse(ns.glass) if ns.glass else (None, None)
    except ValueError as e:
        parser.error(str(e))
    tint = None
    if ns.tint:
        digits = ns.tint.lstrip("#")
        if len(digits) != 6 or any(c not in "0123456789abcdefABCDEF" for c in digits):
            parser.error("--tint is six hex digits, such as ffffff or 202020")
        rgb = int(digits, 16)
        tint = 0x01000000 | ((rgb & 0xFF) << 16) | (rgb & 0xFF00) | (rgb >> 16)           # 0xAABBGGRR with a nearly clear alpha
    from PyQt6.QtWidgets import QApplication, QMessageBox

    from ..core.platform import set_app_id
    from .app_settings import open_settings
    from .appicon import app_icon
    from .glass_viewer import GlassViewer, saved_look
    from .theme import ThemeManager

    set_app_id("Erlbon.Dossier.Viewer")
    app = QApplication.instance() or QApplication(["dossier"])
    app.setApplicationName("Dossier")
    app.setOrganizationName("Erlbon")
    app.setWindowIcon(app_icon())
    settings = open_settings(settings_path)
    manager = ThemeManager.from_settings(app, settings, ns.scheme)
    others = files_for(ns.paths)
    if others:                                       # a document, a spreadsheet, a PDF...: the F3 viewer on its own (question 98A)
        return view_files(app, others, manager, settings, show)
    pictures, first = pictures_for(ns.paths)
    if not pictures:
        QMessageBox.information(None, "Dossier picture viewer", ("There is no picture in " + ", ".join(ns.paths) + ".") if ns.paths
                                else "Name a picture to show:\n\n" + USAGE)
        return 2
    saved_mode, saved_level = saved_look(settings)
    mode = asked_mode or saved_mode
    level = asked_level if asked_level is not None else (None if asked_mode else saved_level)
    window = GlassViewer(pictures, first, mode, level, blur_kind=ns.blur, tint=tint, settings=settings)
    window._theme = manager                                              # kept alive as long as the window
    from .quit_command import QuitListener
    window.quit_listener = QuitListener(window, settings.fileName(), "viewer", lambda: "", window.close)    # dossier quit
    window.show()
    if not show:
        return 0
    from .app import leave
    return leave(app.exec())


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
