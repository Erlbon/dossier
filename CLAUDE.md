# Dossier: working notes for Claude

The README says what this is; `docs/spec.md` says what it must do (requirement ids such as S3, F4, V5). This file holds the decisions behind them so a new session does not reopen what is settled. Keep it current when a decision changes.

## Decided (the user, 2026-10-19)
- **Program icon (the user, 2026-10-19): option C, a gold folder with a bold D cut out, on a dark tile.** Master `dossier/gui/appicon/dossier.svg`; after editing it run `python tools/make_icons.py` to regenerate the committed `dossier.ico` (seven sizes) and `dossier-256.png` (a test fails if they are out of date). Use the .ico for the PyInstaller exe.
- **Name:** Dossier. PyPI and domain checks are still to do.
- **Stack:** Python 3.10+ and PyQt6. Shared code comes from the user's `redactor_common` package, pinned to a git tag in `requirements.txt` (never `@main`). If something reusable is written here, promote it to `redactor_common` first, then bump the pin.
- **Licence:** GPL-3.0-or-later. Free and open source, never commercial.
- **Selection:** ONE selection shared by all windows (spec section 3). It is stored by path in `dossier/core/selection.py`, not in any window.
- **Platforms:** Windows primary, Linux (Debian 12+/Ubuntu 22.04+) a tested second, macOS a third (no promise yet). The pre-push hook runs the tests on Windows; the Tests workflow (started by hand, `gh workflow run tests.yml`) runs them on Windows, Ubuntu and macOS. All OS-specific behaviour lives in `dossier/core/platform.py`; the rest of the core never tests `sys.platform`. Names are never assumed case-insensitive; undecodable file names are shown with a replacement mark and never crash a listing.
- **Architecture:** Qt-free core (`dossier/core`), the GUI and a later MCP server are thin front ends over it. Nothing in `core` imports Qt.
- **Looks:** no blue Norton Commander look; native chrome following the system theme. The visual target is the Design mockup the user approved (workspace board and viewers board); its palette borrows from pluteus's warm night theme (bg #0d0d0f, text #cfc8bd, accent #d9a05b).

## Decided (the user, 2026-10-19, after the review in `docs/review-and-plan.md`)
- **Windows:** separate top-level windows with native chrome, not an MDI workspace.
- **CORRECTION 2026-10-19 (the user): Dossier IS a dual-pane, orthodox (Norton Commander style) file commander.** Two panels side by side, F-key bar, command line, copy/move to the other panel, Tab switches panel, one shared selection. Commander mode (W4) is the CORE of 0.1, not a later extra. My first window mockups (single Explorer-style tree+list window) missed this and are void. Arrange modes (W3) and virtual desktops (W5) stay later. No Ctrl+Alt shortcuts.
- **Folder note behaves like a git repository's README (the user, 2026-10-19):** it sits BELOW the file listing inside the same panel scroll, as the last item of the list. You scroll down past the files to read it; it is NOT a pinned pane at the bottom of the window. No note, no row.
- **Faux Explorer view mode:** the user is open to adding one later as an extra mode; the dual-pane commander is what the app is for.
- **Version 0.1 scope:** as in section 5 of `docs/review-and-plan.md` (tree+list windows, shared selection, copy/move/delete/rename with plan and undo, folder note, text viewer, session restore). Everything else waits for a week of real use.
- **pluteus reuse:** pluteus will be made public soon, so its MIT code may be reused with the notice kept; promote shared pieces to `redactor_common` where sensible.
- **Name:** keep Dossier; ship via GitHub releases (exe, tarball), not PyPI. Domain and trademark check still to do.
- **Ebdac permission:** not blocking; the clean-room rule stands.

## Clean-room rule (important)
The function list follows The Next Tool (Ebdac Software GmbH, discontinued 2007). Why the rule exists (the owner, 2026-11-11): Dossier is not a clone of TNT; TNT was an inspiration. We reimplement FUNCTIONS only, written in our own words. Never copy its code, help text, graphics or name, never decompile or disassemble its binaries, never translate its documentation, and never put its files in this repo. Whether to ask Ebdac for permission is an open question in the spec.

## Conventions (as in the Redactor apps)
- Sync (`git pull`) before editing or pushing.
- Slow operations show progress (`redactor_common` `run_with_progress()` / `run_busy()`); labels word-wrap.
- Secrets only through the system keyring (`redactor_common.core.secret_store`), never in config files.
- Guard Windows-only code with the platform module; keep the Linux build working.
- **Version bump at check-in (the user, 2026-10-19):** the build number is `YYYY-MM-DD#NN`, as in the Redactor apps (`dossier/core/version.py`, shown in the status line and Help > About). Any commit that changes real code runs `.venv/Scripts/python bump_version.py` and adds a matching `CHANGELOG.md` section in the same check-in, before pushing, without being asked. Never edit `APP_VERSION` by hand. A test fails when the CHANGELOG has no section for the current build.
- Edit code with the Edit/Write tools; tests are plain `pytest`, run in this repo's own venv: `.venv/Scripts/python -m pytest -q`, as the pre-push hook does. `python ../redactor-build-tools/devenv/venv_sync.py .` makes the venv at the redactor_common pin; never `pip install -r requirements.txt` into the shared Python (one repo's pin then breaks the others, 2026-11-04).

## Decided (the owner, 2026-10-20)
- **Undo is small on purpose.** Only renames, same-drive moves and new empty folders can be undone (`core/undo_log.py`). Never undo a copy by deleting what it made; an overwrite or a delete has no undo (older file in the recycle bin, or gone on a network drive). Do not grow it again without asking.
- **Network drives have no recycle bin.** Delete there is permanent and an overwrite deletes the older file; both say so in the confirmation (`drives.is_network_path`).
- **The window is split into mixins** (no line limit on `main_window.py`: the old 1300-line cap was a Claude guard with no technical reason, dropped by the owner 2026-11-19; new window features still go in their own mixin, e.g. `gui/rename_in_place.py`) (`gui/ops_queue.py`, `stall_log.py`, `going_places.py`, `folder_sizes.py`, `unpack.py`) and the one background-job helper `gui/background.py`. New background work uses `run_in_background`; do not hand-roll another holder/box/finished pattern. Sizes are formatted by `core/sizefmt.py`, a missing file is `vfs.stat_or_none`.
- **Closing during operations asks first** (review of 2026-12-22, finding 31); `dossier quit` and the end of the Windows session do not.
  Planning has a runner of its own (`plan_runner`), so it never waits behind a long search on `cmd_runner`.
- **The window's thread never touches the disk.** Listing, notes, sizes, planning, unpacking and the status line's sizes all run on threads.

## Function keys (the owner, 2026-11-11, layout A)
Grouped by kind; Total Commander's history does not count ("TC is unwieldy for new users"). F5/F6 copy and move at once into the other panel; Ctrl+F5/F6 show the box first; Shift+F5/F6 plan a copy or a move for later; Ctrl+F3 opens the planned list; Ctrl+F7/F8 compare files and folders; Ctrl+F9-F12 sort by name, type, date, size. Defaults in `core/fkey_config.py`.

## Planned operations (the owner, 2026-11-11; built in build 2026-11-11#09: `core/planned.py`, `gui/planned_ops.py`)
Shift+F5/F6 put a copy or move on a list to review and launch later, together with planned operations from other folders.
- A planned operation remembers the **intention** (which items, from which folder, to which folder), not a frozen file list: the plan is made again at launch from what is on disk then (option A, as the resume list in `core/queue_journal.py` does).
- The list is **kept on disk** (the settings folder) until an operation is run or removed; not opt-in, because the owner builds it on purpose (option A). A "Clear the list" button is the privacy switch.
- Since the review of 2026-12-22 an entry's destination is a folder unless the owner typed a new name in Edit... (`PlannedEntry.named`,
  settled then, not when it runs): a folder that is away when it runs is made again, never a file of that name.
- **Reusable copies** (raised by the owner the same day), option A: one list. A planned operation can be marked "keep after running"; it stays on the list, shows when it last ran and how it went, and runs again on request (re-planned, as every planned operation is). Kept entries have a name, so a command-line run (`dossier run <name>`) can come later without a second list.
- A rerun of a kept copy by default **copies only what is missing or changed, without questions** (the copy box's "skip what is already there and the same"; by content with Verify); "newer only" and "ask each time" are choices per entry (option A). Files deleted from the source stay in the destination: that is Compare and Synchronize's job.
- The list is **its own window** (Ctrl+F3), like the Health window (option A): What, From, To, Items, Kept, Last run; Run Selected, Run All (top to bottom through the queue), Keep / Don't Keep, Remove, Clear the List; the selected entry's files and size counted from disk when selected. Entries not kept leave the list once run. No strip under the panels; the status line may show "3 planned" as a link to the window (not built).
- **The table is not sortable** (option A): its row order is the running order (Run All top to bottom, Up/Down), so a header click must never show another order. The one exception to "every header resizable and sortable"; its columns can still be resized.
- **Shift+F5/F6 add straight to the list** (the marked items, into the other panel's folder) with a short message; no box (option A). The window's **Edit...** opens the Ctrl+F5 box for the selected entry: destination, options, and for a kept copy its rerun rule.

## Rescue copy (the owner, 2026-12-02, Ianitor decisions 350A, 351A, 352B; built in 2026-12-02#01)
- **350A:** Dossier has a file-level rescue copy (`core/rescue.py`, ddrescue style: 1 MiB, 64 KiB, 4 KiB pieces, zeros for what cannot
  be read, one second pass, time limits per bad area and per file). A disk whose file system is gone is left to a disk imager.
- **351A:** a damaged file keeps its own name, zeros in the holes; the holes are in the job's report and the queue says "copied with
  damage", never "copied" (`OpResult.damage`, `Result.damaged`). A move never removes an original whose copy has damage.
  Since the review of 2026-12-22: when it would replace an older file, the damaged copy goes beside it as "name (damaged).ext" and
  the older file, which may be the good backup, stays.
- **352B:** no command of its own: a copy that meets a bad sector asks once per job "This disk has unreadable areas. Go on as a rescue
  copy?". With Ask on Error off nobody is asked and the job goes on as a rescue copy (`ExecOptions.rescue_unasked`); the owner kept
  that default on 2026-12-02 ("Keep as is": on a dying disk a second run may never come).

## File types in Windows (the owner, 2026-12-03, questions 98-105 all A; built in 2026-12-03#01)
`core/file_associations.py` is the one list of what Dossier registers; the installer's ticks and Settings > Opening Files follow it (a
test keeps the installer equal). Five groups: pictures, text (incl. .ps1 .inf), documents, spreadsheets, PDF; the last three open with
`dossier view`, which takes any file (98A). The switches and ticks only offer. `dossier register [--machine] [--default] [--exe]
[--reg-file --root]` is the way to make Dossier the default where nobody chose (a rescue PE build, a company image): it sets each
type's own default, keeps the old one for `unregister`, and never writes `UserChoice` (104A). A .csv defaults to the notepad (101A).
No self-registration at start in Windows PE (103A) and no "make default" switch in Settings or the installer (105A): do not add them
without asking.

## Themes from Roda (the owner, 2026-12-07, questions 106A, 107B, 108A, 109A; built in 2026-12-07#01)
- **106A:** Dossier gets Roda's Metal Light and Metal Dark (Roda's colours, its card 1886C). Roda's Light and Glass were made
  from Dossier's own colours, so they are not new here; Roda's Dark (slate and amber) is NOT added: too close to Dossier's Dark.
- **107B:** Settings > Appearance > Colour Scheme has Follow System, two submenus "When the System Is Light / Dark" (which
  theme Follow System uses; Light and Dark unless chosen; settings `view/scheme_when_light`, `view/scheme_when_dark`), then
  the four themes by name. The owner asked with it: "Can we make it Roda-aware?"
- **Follow Roda (the owner, 2026-12-07, "Yes, build Follow Roda"; built in 2026-12-07#02):** a Colour Scheme entry
  (scheme `roda`) that wears the theme in Roda's `%LOCALAPPDATA%\Roda\settings.json` (`Theme`) and watches the file, so
  Dossier changes when Roda does. Read only (`core/roda.py`). Glass maps to Dark (frost stays Dossier's switch); no Roda or a
  theme of the user's own falls back to Follow System. Greyed out where Roda has never run.
- **The folder you are in, for Roda (Roda's card 4254A; built in 2026-12-25#01):** the active panel's folder goes into `dossier.ini`
  as `panel/current` whenever it changes, not only at closing. Roda reads it and offers the folder beside other programs' Open and
  Save boxes. Do not rename the key without changing Roda (`DialogFolders.cs`).
- **108A:** in the Metal pair the current tab and its address field are the steel highlight; the other tabs are raised grey
  metal, not blue. Light and Dark keep gold and blue.
- **109A:** in the Metal pair the menu bar, tools bar, tab row, column headers, push buttons, command row, function keys and
  status line are shaded as in Roda (`theme.brush`, `FusionEdges`); file lists stay flat; under the frost the bars go clear.

## Space map and fast search (the owner, 2026-12-10, questions 110-116; page C:\Temp\Claude\dossier-mft-spacemap\index.html)
Follows Ianitor's 2482A (a treemap "Space map" in Dossier, own task). The Space map is built (2026-12-10#01,
`core/spacemap.py`, `gui/space_map.py`); the fast search is not.
- **110A:** the Space map first, then the fast search.
- **111A, CORRECTED the same day (the owner):** ~~its own window~~ "I wanted to open in one of the panes, like a tab", then
  "B, tab only shows the map. Leave the list, but have a button ... for listing the biggest files." So the map is a panel tab
  ("Map: <folder>") whose list is replaced by the map: no lists beside it, no window of its own. Opened by the new button
  beside Flatten and Σ (the owner's note: "Give me a new button next to flatten and summarize. I want to be able to traverse
  the folders by clicking."), View > Space Map, and the right-click on a folder, a drive or a list's empty space. Clicking a
  folder's block goes into it, and the tab's folder follows (the address bar, Back and the history work as for any tab);
  Backspace goes up and stops at the top of the map; a folder outside the map turns the tab back into a list. A Colour
  switch (folders / kinds of file, with a legend). The biggest files are listed INSIDE a big box, never in the other
  panel (the owner, same day: "you can right-click there and ask for the files to be listed. Only the biggest boxes have
  room for that. Do NOT mix the other pane into this"): right-click > List the Biggest Files Here / Show the Folders
  Again, offered only on boxes big enough to hold a list (`LIST_ROOM`). No command of the map touches the other panel. While the map
  shows, the panel has no cursor item and no targets: no command can act on the hidden list. A map tab comes back after a
  restart as its folder (no gdu runs at start-up).
- **112B:** gdu only. Without gdu there is no map, and the command offers the download (Erlbon/gdu release; outside tools
  are offered for download, never bundled, 2026-11-11).
  The engine is pinned in `core/spacemap.py` (release, URL, sha256); the download goes to `tools` in the settings folder and
  is kept only when its checksum matches. Off Windows the user is told to install gdu with the package manager (`gdu`,
  `gdu-go` are both found on the PATH).
- **113C:** not administrator: gdu walks by default, and the map tab has a button "Read Faster (asks for administrator)" that
  reads the drive again from the $MFT (ShellExecute runas, no window; an elevated gdu cannot be stopped from Dossier and
  ends on its own).
- **114C:** the fast search uses Roda's RodaSearchHost over its pipe when it runs, Dossier's own read-only $MFT read (ported
  from Roda's MftReader) when Dossier already runs as administrator (the PE), and the walk otherwise.
- **115A:** inside the Search window: when "Look in" is on an NTFS drive and a fast source is there, names, sizes and dates
  come from the file table, and the window says so. Same result list.
- **116A:** no deleted files in Dossier's search (RodaFind covers them in the PE).

## Cloud services through rclone (the owner, 2026-12-22, cards 130-135, all as recommended; page C:\Temp\Claude\dossier-rclone\index.html)
Phase H7 of `docs/home-and-servers-review.md`, section 18. `core/rcloneclient.py` runs `rclone rcd` per connection behind `SftpFileSystem("rclone")`.
- **130A:** rclone is found on the PATH, else in `tools`; on Windows the pinned 1.76.1 zip is offered for download (sha256 checked). Never bundled.
- **131A:** Dossier's own encrypted `rclone.conf` in the settings folder (never the owner's); its key is in the system password store.
- **132A:** the add dialog is made from `rclone config providers`. **133B:** OneDrive, Dropbox and Box say "the service's own bin"; every other service says permanent.
- **134A:** every copy goes through `core/transfer.py`; no rclone-side copy yet. **135A:** one `rcd` per connected remote, 127.0.0.1 only, a fresh password in its environment.
- Drive letters (rclone mount plus WinFsp, with the WinFsp notice and link) are the second step and wait for the owner's word. Not tested against a real cloud service.

## Explorer mode (the owner, 2026-12-16, questions 117-123, all as recommended; page C:\Temp\Claude\dossier-explorer-mode\index.html)
Follows the 2026-12-13 spec line (the single-pane Explorer view is a goal) and the owner's pick that Roda starts Dossier as a
separate program (not embedded, not rebuilt in WPF). Dossier's side built in 2026-12-16#01 (`gui/explorer_mode.py`); Roda's
side (121B, 122A) not built. Commander stays the core.
- **117C:** both ways in. `dossier --explorer "<folder>"` opens a window as Explorer; plain `dossier` opens Commander; View > Window >
  Commander / Explorer switches a running window and is remembered for plain `dossier`. Roda always passes the option.
- **118A:** Explorer mode is one panel with a folder tree beside it (new docked tree: today's tree is only a pop-up) and the list.
  The tree starts at This PC and shows the sidebar's places (pinned, servers, Trash). No preview pane in this build.
- **119A:** no other panel. Ctrl+C/X/V, drag onto a folder in the tree or list, and F5/F6 ask "Copy to where?" with a folder
  box. Tabs stay. Nothing is copied to a panel you cannot see.
- **120A:** the F-key bar and the command line are hidden in Explorer mode and come back through a View switch; the F-keys keep
  working as keys.
- **121B (Roda side):** Explorer stays Roda's default file manager. Dossier is a pick in Roda's Settings (`FileManager`), shown
  when Dossier is found; Roda adds `--explorer` only for Dossier. The default changes later, on the owner's word.
- **122A (Roda side):** on a normal PC, Dossier is a part on Roda's Spokes page (Add, Update, Remove, from Dossier's GitHub release).
- **123A:** Dossier handles This PC (its Home page, with the drives) and the Recycle Bin (its Trash); Roda keeps handing Control
  Panel and the other Windows-only folders to Explorer.
- Open, not asked: whether a second launch opens a new window or reuses the running one (Dossier's present behaviour unchecked).

## The Roda look (the owner, 2026-12-17, questions 124-129; page C:\Temp\Claude\dossier-roda-look\index.html; built in 2026-12-17#01)
The owner: "more tightly Roda-like. Use the same fonts, cut edges and feel like embedded". Colours stay as they are (2026-10-20).
- **124B:** the whole of Dossier (both modes, viewer, notepad, dialogs), not Explorer mode only.
- **125A:** Jost and Atkinson Hyperlegible Next ship in `gui/fonts` (SIL OFL, listed in CREDITS.md). Jost is the program's font (the
  chosen font in Settings still wins); Atkinson sets the status line, the sidebar headings and tooltips (Roda: 11 px and below).
- **126B:** cut edges (45 degrees, `theme.CUT` = 5 px) on the tabs, the drive button and the push buttons; the address row, list,
  tree and sidebar stay square. Qt cannot cut a corner in a style sheet, so these are painted (`theme.chamfer`).
- **127A:** Roda's double line (`gui/bar_rule.py`) on the menu bar, the programs bar and the status line.
- **128A:** Windows' own title bar and frame stay.
- **129A:** the sidebar shows every section of the Home page in Home's order (Drives with name and free space, Places, Pinned,
  Network, Servers, Tailnet, the Trash).
- Scrollbars (the owner's words, no card): Roda's (`Themes\Default.xaml`): 18 px wide, no arrow buttons, no track colour, a rounded
  grey thumb 3 px in. Space map: an up arrow at the left of its bar like the list's ".." row, the buttons at the right.

## Menus (the owner, 2026-11-05, after the menu review)
Each menu answers one question; a new command goes in the menu whose question it answers, at the end of the group it belongs to, never just at the bottom of Tools.
- **File**: what can I do to the files under the cursor (open, view, edit, rename, copy, move, new, dates, links, delete, properties).
- **Edit**: undo and the clipboard.
- **Mark**: which files are marked. The word is *mark*, never *select*.
- **View**: how a folder is shown (mode, sort, columns, layout, filter, notes, bars).
- **Go**: where am I and where to next (history, Home, the other panel, tabs, drives).
- **Tools**: the bigger jobs on many files, in submenus (Compare, Batch Rename, Archives, Checksums, Quarantine, Operations), and the terminals.
- **Network**: servers, shares, network drives, sharing.
- **Settings**: how Dossier looks (Appearance) and behaves. Explanations are tooltips, never greyed lines.
- **Help**: shortcuts, documentation, updates, About.
**Two full menus (the owner, 2026-11-19, both option A):** File > Quick Look (card 45, the Mac and Linux) made File 17, so View, View as Glass and Quick Look share a submenu, named "Preview" (the owner kept that name); Go > Parent Folder (card 51's Cmd+Up / Alt+Up) made Go 17, so Drives of Left Panel and Drives of Right Panel share a "Drives" submenu (Alt+F1/F2 unchanged).
The right-click menu takes the label and the key hint of a menu-bar command from its action (`MenusMixin.bar_command`); give it its own text only when the clicked thing makes a better label ("Properties of This Folder"). `tests/test_menu_rules.py` holds the rules (headings, at most 16 entries a menu, no one-entry submenu, separators only between groups, no grey sentences, every shortcut in a menu, right-click = menu bar). The Redactor family lint (`redactor_common` `lint_menu_bar`) is not used: Dossier keeps Ctrl+S (Quick Filter), Ctrl+Shift+A (Unmark All), Ctrl+Shift+E and Ctrl+Shift+O.

## Decided (the owner, 2026-11-05, after the comparison review in `docs/comparison-review-2026-11-05.md`)
- **The yardstick is usability, not Total Commander:** can an ordinary user do the job without learning a system. FreeCommander XE and Just Manager are the owner's daily references; TC is "technically strong, but the usability is low".
- **No plugin system, ever** (neither Dossier's own nor TC's): plugins are "complicated and often outdated". A format or a source of files worth having is built in (`core/vfs.py`), with tests, in the normal menus. Spec A7 is dropped; V9 keeps only mapping a type to a program.
- ~~**Core before new areas**~~ **Ended (the owner, 2026-11-18):** "I think that rule went a little bit over board. I have been using dossier steadily since 5th Nov, and I feel the core is solid. We want some new functionality to attract mac/linux users." Its condition was met anyway: every Yes card of the functionality review is built (24 was dropped), and releases 0.7-0.10 followed. New areas are open again; the next ones are the Mac and Linux cards 45-68 in `docs/comparison-review-mac-linux-2026-11-18.md`.
- **No translation** (spec C10 not planned).
- **The README leads with what is unique** (a plan before every change, servers and the tailnet as folders, folder notes, the assistant that only proposes), then "everything built in, no plugins". Done at the next release, not before.

## Lanes between sessions
- A **local** session (the user's PC) owns everything that must be seen running: the GUI, the exe build, anything touching real folders, the Windows behaviour.
- A **cloud** session may own the Qt-free core and its tests, specs and CI files.
- Before building something not clearly in your lane, `git pull` and read the top of this file; if it is shared or unclear, add a line `Taking: <task> (local|cloud)` under "Open items" and push it first.

## Reuse map (where code already exists)
- `redactor_common` (github.com/Erlbon/redactor_common): `core/move_plan`, `undo`, `trash`, `rename_log`, `rename_pattern`, `case_conversion`, `field_order`, `secret_store`, `pipeline.commit_in_place`; `gui/sortable_table`, `table_columns`, `remembered_layout`, `command_palette`, `progress`, `media_preview`, `theme`.
- `pluteus` (github.com/Erlbon/pluteus, MIT): `ziputil.py` (zip listing with a bomb guard), `fs.py` (`natural_key`, `longpath`, `check_segment`), `markdown.py` (front matter parser), the notes format in `docs/notes-format.md`, `meta.py`/`mediainfo.py` for fast read-only tags.
- Veritas scanner `gui/csv_viewer_tab.py` (private repo): the CSV viewer to promote into `redactor_common` (generic table model, sort key, TSV copy, encoding fallback, row-checker hook), with delimiter sniffing and lazy loading added.
- Metadata cores: `epubredactor`, `cbzredactor`, `mp3redactor`, `videoredactor` (read the cores, do not copy).

## Releases (the owner, 2026-10-21)
- **0.4 is the first release.** A release has its own name, `RELEASE` in `dossier/core/version.py`; the owner decides the main numbers. **Since 2026-11-02 the tag is the build's tag** (`v2026-11-02-01`, as in the Redactor apps; 0.4 kept its old tag `v0.4`), because Help > Check for Updates (`redactor_common` `selfupdate`, the owner's choice) compares the newest release's tag with `APP_VERSION`. The tag is always this build's (the release tool makes it), and `tools/release_check.py` refuses a RELEASE number already released under another tag. The build number still says which check-in a program is made from (`Build 2026-10-21#20` in About, `--version` and the status line).
- **To release (the family's update framework since 2026-11-07, redactor_common `docs/update-framework.md`):** change `RELEASE` (when the owner says so), write `docs/releases/v<RELEASE>.md` (the notes, by hand: what is new since the last release and what to know), bump, check in and push as usual (the pre-push runs the tests), then on this PC: `.venv\Scripts\python.exe -m redactor_common.release --repo C:\Dev\dossier publish`. It runs `build_release.bat` (both builds, then `tools/release_check.py` tries them), writes `update-manifest.json`, tags, publishes a **pre-release** titled "Dossier <RELEASE> (build ...)" with the notes file, checks every asset, runs the **gate** (the previous release, installed for real in a scratch folder, updates itself to the new one and uninstalls cleanly; the same for the exe), and only then makes it Latest. **Never uninstall, delete or overwrite the owner's own Dossier on his PC** (the owner, 2026-11-20: "You do NOT get to delete it from this machine"). When Dossier is installed there, the gate updates that copy in place (redactor_common's option D) and it stays installed; before the gate, check whether Dossier is running and tell the owner, never close it yourself. The installer asks a running Dossier to close with `dossier --quit` (build 2026-11-20#08 on; older copies are not asked, `InstalledKnowsQuit` in `installer/dossier.iss`), so it saves itself instead of being closed by force; one with unsaved notepad text stays open and the gate then fails on the forced close. The first framework release (after 0.7) needs `--first-framework-release`. GitHub Actions no longer releases (`release.yml` is gone: a pushed tag would have published a second, different build). Only the owner asks for a release.
- **Not in 0.4:** a Linux tarball (the sibling workflow's Linux job needs the Docker toolchain and its first run on Dossier is untried), code signing.
- **The installer (the owner, 2026-11-05):** `installer/dossier.iss` (Inno Setup 6), per user only (`%LOCALAPPDATA%\Programs\Dossier`, no administrator rights, no "for all users" choice). It ships the **one-folder build** (`DOSSIER_BUILD=folder`, starts in 0.9 s against 3.4 s for the one-file exe; option A of 2026-11-05). The release publishes `dossier-setup.exe` beside the one-file `dossier.exe`, and `update-manifest.json` names both. Each copy declares how it updates in an `update-channel` file: the one-file exe carries `windows-exe` inside (it swaps itself), the folder build gets `windows-zip` beside it, and the installer's copy of redactor_common's contract (`#include UpdateContract` at the end of the `.iss`, path passed by `build_installer.bat`) overwrites that with `windows-installer` and starts Dossier again after a silent update (`/relaunch=yes`, and 0.7's `/RESTARTAPP=1`). Keep both asset names: 0.7 copies still look for exactly those, which is how they reach the framework without a hand update. Silent: `/VERYSILENT /SUPPRESSMSGBOXES`, optional `/TASKS="desktopicon,addtopath"`. Local build: `build_exe.bat`, then `build_installer.bat` (or `build_release.bat` for both). `dossier --check-update` / `--update` (with `--result-file`) and `REDACTOR_CONFIG_DIR` are the framework's command line and scratch profile; a plain `dossier --version` stays the command line's. Keep the AppId (a test checks it against `pyproject.toml`).
- **No UPX** (the owner, 2026-11-07, as in the Redactor apps since 2026-10-30): Defender flags UPX-packed, unsigned exes as malware, so `dossier.spec` has `upx=False` and a test keeps it so. 0.7 (built by the old Actions workflow) was still packed: 54.4 MB; the first release without UPX is about 64 MB for that reason alone. Tell the owner when a release exe is 5 percent bigger than the one before for any other reason.

## Mac and Linux builds (the owner, 2026-11-18, cards 35-44 all A, then Linux option A)
A colleague of the owner's with a Mac tries a first Mac build. Order (35A): fix what the macOS test jobs break and the cards
below, build, hand it over, fix the rest from his report.
- **Drives (36A):** read the Mac's own mount list (the call behind `mount`) for each mount's kind: network (smbfs, nfs, afpfs,
  webdav), removable, system. The "delete is permanent" warning on network drives must hold on the Mac.
- **Tags (37A):** Finder's own tags (`com.apple.metadata:_kMDItemUserTags`), so they show in Finder, through the system library
  (Python on macOS has no `os.getxattr`).
- **Terminal (38A):** Terminal.app always, iTerm when installed, as profiles; the administrator terminal types `sudo -s`.
- **Keys (39A):** follow the Mac (Qt's Ctrl becomes Cmd). Name completion moves to Option+Space on the Mac only (Cmd+Space is
  Spotlight). F-keys stay; the first start on a Mac shows a short note about Fn and the "standard function keys" setting.
- **Frosted background (40A):** off by default on the Mac; switching it on explains the Screen Recording permission first.
- **Package (41A):** a zip of Dossier.app for Apple Silicon, built by a hand-started GitHub Actions macOS job (Intel/universal
  only if the colleague's Mac needs it). **Unsigned (42A)**, with three lines on Open Anyway. **No self-update on the Mac (43A)**:
  Check for Updates says there is a newer build and links to it.
- **Small gaps (44A):** no creation-date setting (greyed, with a tooltip) and no command-line link in the first build.
- **Linux at the same time (the owner, option A):** a Linux tarball built in the same hand-started workflow, on Ubuntu 22.04
  (glibc old enough for Debian 12+/Ubuntu 22.04+), no self-update at first. The Windows release tool is unchanged.
- **Built in 2026-11-18#08:** `gh workflow run build.yml` makes both archives (run page, Artifacts); `dossier.spec` builds
  Dossier.app on the Mac and a folder with a `linux-tarball` channel on Linux. The Mac app has no update channel the framework
  knows, so Check for Updates says it cannot tell how it was installed and links to the release page (a `macos-app` channel in
  redactor_common would word it better). Case-insensitive volumes are asked of the system (`platform.is_case_only_change`).

## Open items
- Icon sets are swappable (Settings > Appearance > Icon Set, user sets in the settings folder `icon-sets`). Tabler and Lucide draw the ebook and comic glyphs the other way round (Tabler `book` is open, Lucide `book` is closed): a set's manifest `map` fixes that per set; a Preferences page for per-file-type icon overrides is a possible later step (user, 2026-10-19).
- Later idea (user, 2026-10-19): a mix-and-match icon set, "developer's choice": each icon picked from whichever set draws it best (e.g. Tabler files, Lucide drives). Fits the manifest format if a `map` value may name another set (`lucide:hard-drive.svg`); not built, mind the rule that a set can never point outside its own folder when doing it (only built-in set ids).
- Push access to `redactor_common` for promoting shared modules.
- Generic hygiene rules (junk, unsafe names, empty folders) shared with the Ⅎolder Redactor through one Qt-free module (code review 2026-11-04, section 7).
- One shared tag writer (ComicInfo, ID3, zip rewrite) in `redactor_common`, used by Dossier, cbzredactor and mp3redactor (review 2026-11-04, section 6).
- Later (the owner, 2026-11-11): **outside tools offered for download, never bundled.** When a tool is not found, the installed Dossier may offer to download it, on the user's say-so; it is not shipped in the exe or the installer as standard. First candidates: `unar` (unpacks the old archives that are only named and listed today: ARC, ZOO, ACE, HA, StuffIt, Amiga DMS/LZX; option B of the old-archives choice, see `docs/reader-review-2026-11-11.md`) and `ffmpeg` (video frames for thumbnails, decode checks; used today only when found and switched on). Same idea as 7-Zip/NanaZip, which Dossier finds but does not ship. Not built. For unar the owner's **preferred route is to port its source** (MacPaw/XADMaster, LGPL, which may go into GPL Dossier with a credit) for the formats that matter, ARC and ZOO first, rather than rely on a binary: "to keep better control over integrated parts. If we do not trust compilated versions, building from source is better" (2026-11-11). The official Windows unar is a stale Cocotron cross-build (Chocolatey 1.8.1, 2019; upstream 1.10.8, 2023). Its source is published, so no decompiling is needed; the owner sees decompiling as the last resort when no source exists ("making the best out of a bad situation"). The clean-room rule above is about not cloning The Next Tool, not about decompiling in general.

## State
2026-11-04: releases 0.4 and 0.5 are out; the build is `dossier/core/version.py`. Built: the dual-pane window, operations with plan, progress, resume and small undo, viewers and the notepad, folder notes, archives (zip written), search, duplicates, compare and sync, batch rename, checksums, metadata read (and written for mp3 and cbz), tags on files, servers (SFTP, SCP, WebDAV, FTP, Google Drive, OPDS, Subsonic), the Tailnet list, network sharing (experimental, off by default), the Health window and `dossier check`, the command line and the MCP server. `CHANGELOG.md` has every build. Open work is in `docs/code-review-2026-11-04.md` (its Status section says what is fixed). Remote sources: each server has a read-only switch, on by default. Metadata order: mp3, cbz, then video (`docs/metadata-plan.md`).
