"""Keep a maximised window inside Ianitor's reserved work area when running in Windows PE.

Windows PE runs no shell, so nothing keeps a maximised window clear of Ianitor's top menu bar and bottom dock, and Qt
sizes a maximised window from the monitor rather than the reserved work area (Ianitor sets that area with SPI_SETWORKAREA,
but without a shell it does not reach the monitor's own work rect, which Qt uses). This mixin handles WM_GETMINMAXINFO and
clamps the maximised size and position to the reserved work area. It does nothing outside Windows PE, so normal Windows,
Linux and macOS behave exactly as before. (Ianitor, 2026-11-29.)
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes

from ..core import platform

WM_GETMINMAXINFO = 0x0024


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _MINMAXINFO(ctypes.Structure):
    _fields_ = [("ptReserved", _POINT), ("ptMaxSize", _POINT), ("ptMaxPosition", _POINT),
                ("ptMinTrackSize", _POINT), ("ptMaxTrackSize", _POINT)]


class WinpeMaximizeMixin:
    """Clamps the maximised window to Ianitor's work area, Windows PE only (see the module docstring)."""

    def _winpe_clamp(self) -> bool:
        on = getattr(self, "_winpe_clamp_on", None)
        if on is None:
            on = platform.is_winpe()
            self._winpe_clamp_on = on
        return on

    def nativeEvent(self, event_type, message):
        # PyQt delivers event_type as bytes (b"windows_generic_MSG"), not str; normalise so the match cannot silently miss
        if self._winpe_clamp() and bytes(event_type) == b"windows_generic_MSG":
            try:
                msg = ctypes.wintypes.MSG.from_address(int(message))
                if msg.message == WM_GETMINMAXINFO:
                    area = platform.work_area()
                    if area:
                        left, top, right, bottom = area
                        info = _MINMAXINFO.from_address(msg.lParam)
                        info.ptMaxPosition.x = left
                        info.ptMaxPosition.y = top
                        info.ptMaxSize.x = right - left
                        info.ptMaxSize.y = bottom - top
                        return (True, 0)                    # handled: Windows keeps our size, Qt does not overwrite it
            except (OSError, ValueError):
                pass
        # Return (False, 0) for everything else, NOT super().nativeEvent(): calling the base QWidget.nativeEvent through
        # super() in PyQt6 6.11 hard-crashes the process on the first native message (the message voidptr mis-marshals
        # through the base call). (False, 0) means "not handled", which is exactly what the base would return anyway, and
        # Qt's platform layer still processes the message. No other class in the window's MRO defines nativeEvent, so the
        # cooperative super() chain is not needed here. (Ianitor, 2026-11-29 - this is what made Dossier not open at all.)
        return (False, 0)
