# Developing Dossier

This page is for people who run Dossier from source, build it or change it. The user pages start at the [README](../README.md).

## Run from source

You need Windows 10 or 11, macOS, or Debian or Ubuntu, with Python 3.10 or newer.

```
git clone https://github.com/Erlbon/dossier
cd dossier
python -m pip install -r requirements.txt
python -m dossier
```

- `python -m dossier --check` starts nothing. It checks that everything is installed and says what is missing.
- `pip install .` installs the same packages, and then `dossier` starts the program.
- To update, run `git pull` and the pip line again. The shared Redactor package is pinned to a tag that moves.
- RAR and the formats besides zip and 7z need 7-Zip or NanaZip.

## Tests

```
python -m pip install pytest pytest-timeout
python -m pytest -q
```

On a computer without a screen, set `QT_QPA_PLATFORM=offscreen` first. The whole suite runs before every push (`.githooks/pre-push`). The hook needs [redactor-build-tools](https://github.com/Erlbon/redactor-build-tools) next to this repository.

The workflow `Tests` runs the suite on Windows, Ubuntu and macOS. It starts by hand.

## Build

- `build_exe.bat` (or `python -m PyInstaller dossier.spec`) builds the one-file `dist\dossier.exe`.
- `build_installer.bat` builds the installer `dist\dossier-setup.exe`. It needs [Inno Setup 6](https://jrsoftware.org/isdl.php).
- The workflow `Build` builds the macOS zip and the Linux tarball.

The installed program starts in under a second. The one-file exe takes about three seconds, because Windows unpacks it first.

`README.md` is part of the exe and of the installer; the pages in `docs/` are not. For that reason the README links to `docs/` with full web addresses.

## Versions and releases

`python bump_version.py` gives a check-in with code changes its build number. Add a section for that build to [CHANGELOG.md](../CHANGELOG.md); a test fails without it.

A release is made with the release tool of the Redactor family: `python -m redactor_common.release publish`. `RELEASE` in `dossier/core/version.py` names the release and its notes in `docs/releases/`. The tool does this:

1. It builds the exe and the installer with `build_release.bat`.
2. It publishes a pre-release with an `update-manifest.json`.
3. It checks that the previous release really updates itself to the new one.
4. Only then it makes the new release the latest.

The first release was on 2026-10-21.

## How updates work

- The Windows program downloads the new version and checks it against the checksum that GitHub lists.
- A single `dossier.exe` replaces its own file. An installed copy runs the new installer silently and starts again.
- The macOS and Linux builds do not update themselves. They show a link to the new version.

## Design rules

- The core (`dossier/core`) does not use Qt. The window, the command line and the MCP server call the same functions.
- Every change to files is a plan (`dossier/core/ops.py`) that is made first and then carried out.
- There is no plug-in system. What is worth having is built in.
- rclone (MIT licence) is downloaded when the user asks for it and is never bundled.
- The function list follows an older file manager, The Next Tool. No code, text, graphics or name of that program is used.

## More to read

- [Feature specification](spec.md)
- [Servers, the Home page and the reviews behind them](home-and-servers-review.md)
- [Working notes and decisions](../CLAUDE.md)
- [What changed, build by build](../CHANGELOG.md)
- [Credits](../CREDITS.md)
