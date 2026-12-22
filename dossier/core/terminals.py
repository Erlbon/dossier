"""Interpreter profiles and terminal sessions (docs/terminals-plan.md).

A profile says how to run one command (for the command line under the panels) and how to open an
interactive session in a folder (the "Terminal here" buttons). Nothing here starts a process: it
builds a ``Launch`` that a launcher runs, so every case can be tested without opening a window.

Rights: Dossier never raises its own. ``admin=True`` asks the system for an elevated *terminal*
(the UAC prompt on Windows, ``sudo -s`` typed inside the terminal elsewhere); the password never
passes through Dossier.
"""
from __future__ import annotations

import base64
import os
import shlex
import subprocess
from dataclasses import dataclass, field
from typing import Callable, Optional

from .platform import IS_MACOS, IS_WINDOWS, find_program, windows_program

Which = Callable[[str], Optional[str]]


class UnsafeArgument(ValueError):
    """A name that cannot be passed to the chosen interpreter without risking a second command."""


@dataclass(frozen=True)
class Profile:
    id: str
    title: str
    kind: str                    # cmd | powershell | posix | wsl | custom
    program: str                 # the executable looked up on the path
    session_args: tuple = ()     # arguments that make it interactive and keep it open
    template: str = ""           # custom profiles only: a command with {dir} (session) or {command} (run)


@dataclass(frozen=True)
class Launch:
    """What a launcher must do: ``argv`` (a list, or one string on Windows), the folder, and whether
    the system should ask for administrator rights first."""
    argv: object
    cwd: str
    elevate: bool = False
    program: str = ""            # the executable for the elevated path


# profiles ------------------------------------------------------------------------------------------
WINDOWS_PROFILES = (
    Profile("powershell", "Windows PowerShell", "powershell", "powershell.exe", ("-NoLogo", "-NoExit")),
    Profile("pwsh", "PowerShell 7", "powershell", "pwsh.exe", ("-NoLogo", "-NoExit")),
    Profile("cmd", "Command Prompt", "cmd", "cmd.exe", ("/k",)),
    Profile("gitbash", "Git Bash", "posix", "bash.exe", ("--login", "-i")),
    Profile("wsl", "WSL", "wsl", "wsl.exe", ()),
)
POSIX_PROFILES = (
    Profile("login-shell", "Login shell", "posix", os.environ.get("SHELL", "sh") or "sh", ("-i",)),
    Profile("pwsh", "PowerShell 7", "powershell", "pwsh", ("-NoLogo", "-NoExit")),
)
EMULATORS = ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "kitty", "alacritty", "xterm")
# The Mac's terminal programs are apps, each a profile (card 38): the session is the user's own login shell inside it.
MAC_PROFILES = (
    Profile("terminal-app", "Terminal", "macapp", "Terminal"),
    Profile("iterm", "iTerm", "macapp", "iTerm"),
    Profile("login-shell", "Login shell (in Terminal)", "posix", os.environ.get("SHELL", "/bin/zsh") or "/bin/zsh", ("-i",)),
    Profile("pwsh", "PowerShell 7 (in Terminal)", "powershell", "pwsh", ("-NoLogo", "-NoExit")),
)
MAC_APP_FOLDERS = ("/System/Applications/Utilities", "/Applications/Utilities", "/Applications", "~/Applications")


def builtin_profiles() -> list:
    return list(WINDOWS_PROFILES if IS_WINDOWS else MAC_PROFILES if IS_MACOS else POSIX_PROFILES)


def custom_profile(template: str, title: str = "Custom") -> Profile:
    return Profile("custom", title, "custom", "", (), template)


def find_mac_app(name: str) -> Optional[str]:
    """The ``.app`` bundle of a Mac program (``Terminal``, ``iTerm``) in the usual folders, or None."""
    for folder in MAC_APP_FOLDERS:
        path = os.path.join(os.path.expanduser(folder), name + ".app")
        if os.path.isdir(path):
            return path
    return None


def detect(profiles: list, which: Which = find_program, find_app: Optional[Callable[[str], Optional[str]]] = None) -> list:
    """``[(profile, found_path_or_None)]``. A profile whose program is missing is listed, not hidden,
    so the settings can say why it is unavailable."""
    find_app = find_app or find_mac_app
    return [(p, (find_app(p.program) if p.kind == "macapp" else which(p.program)) if p.program else "custom") for p in profiles]


def default_profile(found: list) -> Optional[Profile]:
    """The first profile that is available."""
    return next((p for p, path in found if path), None)


# quoting -----------------------------------------------------------------------------------------------
_PS_QUOTES = "'\u2018\u2019\u201a\u201b"      # PowerShell treats all of these as a single quote


def quote_for(profile: Profile, arg: str) -> str:
    """``arg`` as one literal word for ``profile``'s interpreter. Refuses what it cannot make safe
    rather than guessing: a file called ``a&b`` must stay a name, never become a command."""
    if "\x00" in arg or "\n" in arg or "\r" in arg:
        raise UnsafeArgument("a name with a line break or a zero byte cannot be used in a command")
    if profile.kind == "cmd":
        if any(c in arg for c in '"%'):
            raise UnsafeArgument('Command Prompt cannot take a name with " or % safely; use PowerShell')
        return '"' + arg + '"'
    if profile.kind == "powershell":
        return "'" + "".join(c + c if c in _PS_QUOTES else c for c in arg) + "'"
    if profile.kind == "wsl":
        return shlex.quote(to_wsl_path(arg))
    return shlex.quote(arg)


def to_wsl_path(path: str) -> str:
    """``C:\\Users\\x`` to ``/mnt/c/Users/x`` for WSL. Anything else (a UNC path, a relative one) is
    refused: WSL cannot see it under a predictable name."""
    if len(path) >= 3 and path[1] == ":" and path[2] in "\\/" and path[0].isalpha():
        return "/mnt/" + path[0].lower() + "/" + path[3:].replace("\\", "/")
    if path.startswith("/"):
        return path
    raise UnsafeArgument(f"WSL cannot reach {path}")


def _dir_in_template(template: str, cwd: str) -> str:
    """The folder as it goes into a custom template: quoted, unless the template already puts quotes round {dir}
    (a folder with a space or an ampersand would otherwise break the command)."""
    if '"{dir}"' in template or "'{dir}'" in template:
        return cwd
    return '"' + cwd + '"' if IS_WINDOWS else shlex.quote(cwd)


def _program(profile: Profile, which: Which) -> str:
    """The profile's program: found, else by the place Windows keeps its own, never a bare name (that finds one in the current folder)."""
    if not profile.program:
        return ""
    return which(profile.program) or (windows_program(profile.program) if IS_WINDOWS else profile.program)


# running one command (the command line) ------------------------------------------------------------------
def run_launch(profile: Profile, command: str, cwd: str, which: Which = find_program) -> Launch:
    """How to run ``command`` once, with output captured and no console window."""
    if profile.kind == "macapp":                     # a terminal app runs the user's own shell: so does the command line
        return Launch([os.environ.get("SHELL") or "/bin/zsh", "-c", command], cwd)
    exe = _program(profile, which)
    if profile.kind == "cmd":
        return Launch(f'{exe} /d /s /c "{command}"', cwd)
    if profile.kind == "powershell":
        # Encoded, so no quoting can break it. No progress records and plain text output: otherwise a
        # redirected -EncodedCommand run prints XML ("#< CLIXML") into the output.
        script = "$ProgressPreference='SilentlyContinue'; " + command
        encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
        return Launch([exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-OutputFormat", "Text",
                       "-EncodedCommand", encoded], cwd)
    if profile.kind == "wsl":
        return Launch([exe, "--cd", cwd, "--", "bash", "-c", command], cwd)
    if profile.kind == "custom":
        if "{command}" not in profile.template:
            raise UnsafeArgument("the custom profile has no {command} in its template")
        return Launch(profile.template.replace("{command}", command).replace("{dir}", _dir_in_template(profile.template, cwd)), cwd)
    return Launch([exe, "-c", command], cwd)


# opening a session in a folder ------------------------------------------------------------------------------
def session_launch(profile: Profile, cwd: str, *, admin: bool = False, windows_terminal: Optional[str] = None,
                   emulator: Optional[str] = None, which: Which = find_program) -> Launch:
    """How to open an interactive session of ``profile`` in ``cwd``.

    ``windows_terminal`` is the path of ``wt.exe`` if it should host the session; ``emulator`` names the
    Linux terminal program (default: the first of EMULATORS found). ``admin`` asks for an elevated
    terminal: ``runas`` on Windows, ``sudo -s`` as the terminal's first command elsewhere."""
    exe = _program(profile, which)
    if profile.kind == "custom":
        if "{dir}" not in profile.template:
            raise UnsafeArgument("the custom profile has no {dir} in its template")
        return Launch(profile.template.replace("{dir}", _dir_in_template(profile.template, cwd)), cwd, admin, "")
    if profile.kind == "macapp":
        if not admin:                                # the app opens a window with the login shell in that folder
            return Launch(["open", "-a", profile.program, cwd], cwd)
        return mac_terminal_launch(profile.program, cwd, ["sudo", "-s"])
    inner = [exe, *profile.session_args]
    if profile.kind == "wsl":
        inner = [exe, "--cd", to_wsl_path(cwd)]
    return _hosted(inner, cwd, admin, windows_terminal, emulator, which, exe)


def ssh_launch(argv: list, cwd: str, *, windows_terminal: Optional[str] = None, emulator: Optional[str] = None,
               which: Which = find_program) -> Launch:
    """How to open the ssh command ``argv`` (an interactive session on a server) in a terminal window of its own: the same hosts as a
    local session (Windows Terminal, a console, or the Linux terminal program). ``cwd`` is a local folder the window starts in."""
    return _hosted(list(argv), cwd, False, windows_terminal, emulator, which, argv[0])


def _hosted(inner: list, cwd: str, admin: bool, windows_terminal: Optional[str], emulator: Optional[str], which: Which, exe: str) -> Launch:
    """``inner`` (a program and its arguments) in a terminal window that starts in ``cwd``."""
    if IS_WINDOWS:
        if windows_terminal:
            # Windows Terminal reads a semicolon on its command line as the end of a command: a folder with one in
            # its name has to be written with a backslash in front of it
            escaped = [a.replace(";", chr(92) + ";") for a in inner]
            return Launch([windows_terminal, "-d", cwd.replace(";", chr(92) + ";"), *escaped], cwd, admin, windows_terminal)
        return Launch(inner, cwd, admin, exe)
    if IS_MACOS:
        return mac_terminal_launch(emulator or "Terminal", cwd, ["sudo", "-s"] if admin else inner)
    name = emulator or next((e for e in EMULATORS if which(e)), "")
    if not name:
        raise UnsafeArgument("no terminal program was found; choose one in the settings")
    root = ["sudo", "-s"] if admin else []
    flags = {
        "gnome-terminal": [name, f"--working-directory={cwd}", "--", *(root or inner)],
        "konsole": [name, "--workdir", cwd, "-e", *(root or inner)],
        "xfce4-terminal": [name, f"--working-directory={cwd}", "-x", *(root or inner)],
        "kitty": [name, "-d", cwd, *(root or inner)],
        "alacritty": [name, "--working-directory", cwd, "-e", *(root or inner)],
    }
    argv = flags.get(os.path.basename(name), [name, "-e", *(root or inner)])   # xterm and the generic wrapper
    return Launch(argv, cwd, False)


_MAC_SCRIPTS = {
    # The command line comes in as the script's argument, never inside its text, so no name can break the AppleScript.
    "Terminal": ("on run argv", 'tell application "Terminal"', "activate", "do script (item 1 of argv)", "end tell", "end run"),
    "iTerm": ("on run argv", 'tell application "iTerm"', "activate", "set w to (create window with default profile)",
              "tell current session of w to write text (item 1 of argv)", "end tell", "end run"),
}


def mac_terminal_launch(app: str, cwd: str, inner: list) -> Launch:
    """``inner`` typed into a new window of a Mac terminal app (``Terminal`` or ``iTerm``) that first goes to ``cwd``. The Mac asks
    once whether Dossier may control the app."""
    lines = _MAC_SCRIPTS.get(app, _MAC_SCRIPTS["Terminal"])
    argv = ["osascript"]
    for line in lines:
        argv += ["-e", line]
    return Launch(argv + ["cd " + shlex.quote(cwd) + " && " + shlex.join(inner)], cwd)


def default_launcher(launch: Launch) -> None:
    """Start it. The elevated path asks Windows to show its own prompt; Dossier never sees a password."""
    if launch.elevate and IS_WINDOWS:
        import ctypes
        argv = launch.argv if isinstance(launch.argv, list) else [launch.argv]
        params = subprocess.list2cmdline(argv[1:]) if len(argv) > 1 else ""
        result = ctypes.windll.shell32.ShellExecuteW(None, "runas", launch.program or argv[0], params, launch.cwd, 1)
        if result <= 32:      # 5 = the user declined the prompt
            raise OSError("the administrator terminal was not started" + (" (declined)" if result == 5 else ""))
        return
    flags = subprocess.CREATE_NEW_CONSOLE if IS_WINDOWS and not str(launch.argv[0]).endswith("wt.exe") else 0
    subprocess.Popen(launch.argv, cwd=launch.cwd, creationflags=flags, close_fds=True)
