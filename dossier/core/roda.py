"""Roda's theme, for the colour scheme "Follow Roda" (the owner, 2026-12-07).

Roda (the owner's desktop shell, a fork of Cairo) keeps its settings in ``%LOCALAPPDATA%\\Roda\\settings.json``; the key
``Theme`` names the theme it wears. Roda writes that key itself when it follows Windows' light and dark mode, so reading
it is enough to follow Roda in every case. Old names stay in Roda's file until Ianitor pins a newer Roda: "Default",
"Ianitor" and Cairo's old themes mean Dark, "Ianitor Light" means Light. Roda's Glass is a see-through Dark; it is Dark
here (the frosted background stays Dossier's own switch). Read only: Dossier never writes Roda's settings.
"""
from __future__ import annotations

import json
import os
from typing import Optional

# Roda's theme name (lower case) -> Dossier's theme key
_THEMES = {
    "dark": "dark", "default": "dark", "cairo": "dark", "ianitor": "dark", "glass": "dark",
    "fade": "dark", "flat": "dark", "flat accent": "dark", "white": "dark", "minimeow": "dark",
    "light": "light", "ianitor light": "light",
    "metal light": "metal-light", "metal dark": "metal-dark",
}


def settings_path() -> Optional[str]:
    """Where Roda keeps its settings on this computer, or None where there is no such place (no LOCALAPPDATA: not
    Windows). The file need not exist."""
    base = os.environ.get("LOCALAPPDATA")
    return os.path.join(base, "Roda", "settings.json") if base else None


def installed(path: Optional[str] = None) -> bool:
    """True when Roda's settings file is there (Roda has run on this computer for this user)."""
    path = path if path is not None else settings_path()
    return bool(path) and os.path.isfile(path)


def roda_theme(path: Optional[str] = None) -> Optional[str]:
    """The theme name in Roda's settings ("Metal Light", "Default", ...), or None when there is no file, no Theme in it,
    or the file cannot be read (Roda may be writing it just now)."""
    path = path if path is not None else settings_path()
    if not path:
        return None
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    name = data.get("Theme") if isinstance(data, dict) else None
    return name.strip() if isinstance(name, str) and name.strip() else None


def dossier_theme(roda_name: Optional[str]) -> Optional[str]:
    """Dossier's theme key for a Roda theme name, or None for no name or a theme Dossier has nothing for (a theme
    file of the user's own): then Follow Roda falls back to Follow System."""
    if not roda_name:
        return None
    name = roda_name.strip()
    if name.lower().endswith(".xaml"):
        name = name[:-5]
    return _THEMES.get(name.lower())


def current(path: Optional[str] = None) -> Optional[str]:
    """Dossier's theme key for the theme Roda wears now, or None when Roda gives nothing to follow."""
    return dossier_theme(roda_theme(path))
