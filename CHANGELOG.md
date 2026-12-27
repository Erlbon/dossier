# Changelog

Build numbers have the form `YYYY-MM-DD#NN`, as in the Redactor apps. Each check-in that changes real code runs `python bump_version.py` and adds a section here.

## 2026-12-27#02 -- Markdown files that froze Dossier

- **Markdown:** a file of under 256 KB with thousands of table rows, list items or pictures, or a very long word, could freeze Dossier for up
  to minutes while it was drawn. The viewer and folder notes now show such a file as plain text, and the preview in the notepad says that
  there is too much to show. The same goes for documents.
- **Folder notes** with many headings are drawn much faster. Before, 16,000 headings froze the folder for two minutes.
- **Links in angle brackets:** a number between two such links could come out garbled.

## 2026-12-27#01 -- More documents that froze Dossier

- **Specially made documents:** several Word, Excel, PowerPoint, OpenDocument and RTF files still got past the limits of the last build, some
  of them only a few KB. They kept the viewer busy for over a minute or froze the whole program. They now open within seconds, or Dossier
  says that they are too big to show.
- **Long tables:** a Word form with thousands of rows froze Dossier for several seconds. A document whose tables have thousands of cells is
  now shown as plain text.
- **Very long texts:** the viewer shows the first 8 million characters or 300,000 lines of a document, and says so when there is more. A word
  of over 2,000 characters, or a line of over 50,000, is broken into several lines. In a spreadsheet, a cell shows at most 32,767 characters,
  which is Excel's own limit.
- **Text boxes and tables inside a table cell** are no longer shown an extra time. A text box that Word saved in two versions still shows
  twice, as it does outside a table.
- **Still slow:** a specially made document can still freeze Dossier for a few seconds and use several hundred MB.

## 2026-12-26#01 -- Small documents that froze Dossier or filled the memory

- **RTF:** a small, specially made RTF file could freeze the whole program for minutes. It now opens at once.
- **Word, Excel, PowerPoint, OpenDocument and EPUB:** a tiny, specially made file could use gigabytes of memory or take minutes. Dossier now
  says that such a document is too big to show, nested too deep or damaged, or shows the first part of it.
- **Still slow:** a specially made Word file or book just under the new limits can take up to a minute and up to 1.6 GB, and the
  whole program can freeze while the text is drawn.

## 2026-12-25#01 -- Roda knows which folder you are in

- **Dossier** writes the folder you are in to its settings file each time you go to another folder or panel. Before, it did so only when it
  closed. Roda reads it, to offer that folder beside the Open and Save boxes of other programs.

## 2026-12-24#03 -- Pause holds new operations too

- **Pause:** an operation that you add while the queue is paused does nothing until you resume. Before, it began first and was paused a moment
  later, so a small file could already be copied, moved or deleted.
- **Pause** also stops before each step, whatever the step does. Before, some steps did not look at it.
- **A server that refuses the login** always leads to the question for a password. Before, Dossier sometimes said "no answer from the server"
  and did not ask.

## 2026-12-24#02 -- Release 0.18

- The release text is in `docs/releases/v0.18.md`. Apart from the fix below, the program works as in build 2026-12-24#01.
- **Ctrl+J and Ctrl+Shift+J** put the name or path in the command line also when typing in a panel jumps to a name, which is the default
  on the Mac and Linux. Before, Dossier searched the panel for that name.

## 2026-12-24#01 -- Clearer words about deleted and replaced files

- **`check --fix --delete-junk`** no longer deletes for good where there is no recycle bin. It stops and changes nothing, unless you add
  the new option `--permanent`, as with `dups --delete`.
- **`check --fix`** stopped with an error when a new name was taken. Now it leaves that file alone, says so, and fixes the rest.
- **Tags:** Dossier looks at the drive of each file to see where the old version goes. Before, Save Metadata looked only at the first
  file, and `tag` always used the recycle bin, also where there is none. `tag` now says when an old version is deleted for good.
- **Command line help** says what `--permanent`, `--on-conflict`, `--sync`, `--delete-junk` and `tag` do to files, also on drives
  without a recycle bin. The old text said that everything goes to the recycle bin.
- **The questions** for names that are taken, for Synchronize and for Save Metadata say where the old file goes.
- **Assistant Access:** the tooltip says that the assistant can move files and send them to the recycle bin without asking, and that
  Ctrl+Z does not undo it.
- **The README is short and for users.** New pages: `docs/files-and-undo.md`, `docs/features.md` and `docs/DEVELOPING.md`. The pages for
  the command line and the assistant are rewritten, with warnings before each step that can lose files.

## 2026-12-23#03 -- The rest of the review of 2026-12-22

- **Going on after a restart (Remember Unfinished Operations):** a folder that was on its way to another drive now loses its originals once
  every copy is proved the same by content; it used to stay behind. A copy someone edited since is asked about, never written over. A copy
  made with a filter, options or a new name is remembered with them (up to the journal's size limit).
- **Planned operations:** one item planned into a folder that is gone when it runs makes the folder again, not a file of that name. An
  operation stopped at an error stays on the list. A list that cannot be read is never written over, and Dossier says so.
- **Closing Dossier** while operations run or wait asks first ("Stop and Close"); `dossier quit` and the end of the Windows session do not.
- **A copy is planned at once** while a long search or checksum runs; it used to wait for it.
- **Copies:** a folder moved to another drive keeps its date; a copy that replaces a file, resumes or rescues keeps the extra NTFS streams
  (where a download came from); a read-only copy is flushed to a stick too.
- **Archives:** entries stored as `./name` or with an old code page can be renamed and deleted; a change that finds nothing is an error, not a
  success. Entries whose name leads outside the folder are named when an archive is unpacked.
- **Servers:** a WebDAV delete or move done only in part is an error; a cancelled or failed copy to WebDAV, Google Drive or a cloud service
  no longer uploads the half file; a cloud file with `\` in its name works; a cloud service's passwords are never on a command line.
- **The assistant** deletes, moves and renames a link itself, not what it leads to, and is told "failed" for a damaged, stopped or
  half-done change.
- **Manifests and What Changed Since:** a folder that could not be read is named; its files are no longer reported as deleted.
- **Touch** (dates of a whole folder) does not follow junctions. **Trash:** read-only items can be deleted for good.
- **Space map:** Mark All, the pattern marks and Batch Rename do nothing while the map hides the list.
- **Tools that are batch files:** a file name with `&` or the like is passed as a name, never run; one with `%NAME%` is refused.
- **`dossier checksum`** no longer reports success when it checked nothing. The Cancelled message offers Ctrl+Z only when there is something to undo.
- Not tried on a real server, cloud account, network drive, USB stick or recycle bin, nor on macOS and Linux.

## 2026-12-23#02 -- The rclone download works

- **Downloading rclone from Dossier** failed with "403 Forbidden": rclone.org refuses the name Python programs give by default. Dossier now
  gives its own name when it downloads rclone or gdu. Tried for real: both downloads arrive and match their checksums.
- The cloud fixes of build 2026-12-23#01 were tried with a real rclone 1.76.1 on local folders and a local web server: a file of unknown
  size, closing, a failed and a cancelled start. Still not tried: a real cloud account, and a transfer of more than 10 minutes.

## 2026-12-23#01 -- Sixteen fixes against losing files

- **Synchronize:** an item whose other side is a link or could not be read is "Not compared" and left alone. A mirror used to delete
  everything opposite a folder that could not be opened. The same holds for `dossier compare --sync` and the assistant.
- **Permanent is always said first:** Synchronize names what is deleted for good; a copy, move, paste or drop that replaces files where
  there is no recycle bin asks "Replace Permanently" (a planned copy that asks no questions still does not). `dossier delete`,
  `dups --delete` and `compare --sync mirror_*` refuse there without `--permanent`. Items a copy leaves out (links, impossible names) are
  named when it ends.
- **Editing a file on a server (F4):** on SFTP and SCP the new version is written beside the old one, with its owner and permissions,
  and takes its place when complete. Where that is not possible, and on FTP, the file is still written over. An edit that could not be
  written back stays on this computer after Dossier closes, and a closing window waits for a write that is under way.
- **Copy and move:** two items of one batch with the same name never overwrite each other; names from a server or an archive that lead
  out of the chosen folder are left out; a name that ends in a dot or a space is no longer taken for its neighbour; a folder moved to
  another drive keeps its originals when one was changed meanwhile; a damaged rescue copy goes beside an older file as
  "name (damaged).ext" instead of replacing it.
- **Move into a zip** deletes only what went in whole and has not changed since, says what cannot go in, and refuses to put a zip into itself.
- **Duplicates:** one file reached by two routes (a junction, a mapped drive, a hard link) is no longer a duplicate of itself.
- **Notepad:** saving keeps the file's tags, rating, label and note.
- **Cloud services and WebDAV:** a file whose size the service does not say is fetched whole (rclone) or its size is asked for (WebDAV; a
  file it still does not tell is refused), never copied as an empty file. A key that cannot be read from the password store is never
  replaced. Uploads and moves have no 10-minute limit. rclone ends when the connection closes, fails or is cancelled.
- **Helper programs** (git, 7-Zip, gdu, tailscale, ssh, rclone, the terminals) are never taken from the current folder.
- Not tried on a real server, cloud service, network drive, USB stick or recycle bin.

## 2026-12-22#01 -- Cloud services through rclone

- **New type "Cloud service through rclone"** in Add a Server: OneDrive, Dropbox, S3, Backblaze B2 and about 60 more, as folders
  (`rclone://...`). Browse, copy both ways, move, rename and delete use the same copy engine as the other servers. The service and
  its settings are asked from rclone's own list; services that sign in through the browser open it. Read-only until you switch it off.
- **rclone is the free program** (MIT) from rclone.org. Dossier uses one on the PATH, or offers to download the pinned 1.76.1 (31 MB,
  checksum checked) into its settings folder; it is never bundled. Dossier keeps the connections in its own encrypted rclone file in
  the settings folder (your own `rclone.conf` is never touched); the key is in the system's password store.
- **Delete:** on OneDrive, Dropbox and Box the confirmation says the service keeps the file in its own bin for a while; on every
  other service the delete is permanent.
- Tested with a real rclone 1.76.1 on a folder of the disk (the tests skip where rclone is not installed): listing, range reads,
  copy up and down, a replace of a file of the same size and time, a rename that would overwrite, a delete of a non-empty folder,
  a read-only connection, a copy cancelled half-way, a connection whose rclone died. Not tried against a real cloud service
  (browser sign-in, token refresh, S3 and B2 uploads), and not on a flaky network. Drive letters (rclone mount) are not built.
- The download of a checked file is shared with the Space map's gdu (`spacemap.fetch_checked`).

## 2026-12-17#02 -- Release 0.17

- The release name is 0.17 (the owner, 2026-12-17); its notes are `docs/releases/v0.17.md`. It holds the Roda look of build
  2026-12-17#01. No Mac or Linux build by hand.

## 2026-12-17#01 -- The Roda look

- **Roda's two fonts** ship inside Dossier (`gui/fonts`, SIL Open Font License, listed in CREDITS.md): Jost is the program's font and
  Atkinson Hyperlegible Next sets the status line, the sidebar headings and tooltips. A font chosen in Settings still wins.
- **Cut edges** on the folder tabs, the drive button and the push buttons, as Roda draws its boxes (45 degrees, 5 pixels).
- **A double line** on the menu bar, the programs bar and the status line.
- **Roda's scrollbars everywhere:** 18 pixels wide, no arrow buttons, a rounded see-through thumb.
- **The Space map** has an up arrow at the left of its bar, like the list's ".." row, and its buttons at the right. Above the map's
  own top the arrow goes up a folder and the tab turns back into a list (Backspace there still stays).
- **The sidebar shows every section of the Home page,** in its order: drives with their names and free space, Places (your folders
  and the Trash), Pinned, Network, Servers, Tailnet. A Tailnet device opens as it does on the Home page.
- Tried in an offscreen render and the tests of the sidebar, theme, look and Space map; not looked at on a real screen, not at
  175 percent scale, and the installer was not rebuilt. Windows keeps its own title bar.

## 2026-12-16#04 -- Release 0.16

- The release name is 0.16 (the owner, 2026-12-16); its notes are `docs/releases/v0.16.md`. It holds the Space map, Explorer mode,
  `home://` and `trash://` on the command line, and a `SHA256SUMS` file. No Mac or Linux build.

## 2026-12-16#03 -- A release carries a SHA256SUMS file

- The release build writes `dist/SHA256SUMS` (the hashes of `dossier-setup.exe` and `dossier.exe`) and the release tool publishes it
  beside them. Roda's Spokes page downloads only a file its release lists there, so until a release has it Roda cannot add Dossier.
  Nothing else changes for a release.

## 2026-12-16#02 -- This PC and the Trash on the command line

- `dossier --explorer home://` opens the Home page and `dossier --explorer trash://` the Trash, as Roda asks for This PC and the
  Recycle Bin. Before, the command line ignored both and the window opened where it was left.

## 2026-12-16#01 -- Explorer mode

One window, a second way to look: one panel with a folder tree beside it, for people who expect an Explorer, and for Roda's
folders (the owner, 2026-12-13 and 2026-12-16).
- `dossier --explorer "<folder>"` opens a window as Explorer; plain `dossier` opens Commander. View > Window > Commander /
  Explorer switches a running window and is remembered for a plain start. The start option alone is not remembered.
- Explorer mode hides the right panel, the F-key bar and the command line, and shows the sidebar (pinned folders, servers,
  the Trash) and a folder tree from the drives down, with a This PC button above it for the Home page. A click in the tree
  opens the folder; files dragged onto a folder in the tree are copied or moved as a drop onto a folder in the list.
- F5 and F6 (and Ctrl+F5/F6) ask "Copy to where?" / "Move to where?": nothing goes into a panel you cannot see. Ctrl+C, Ctrl+X
  and Ctrl+V work as before.
- View's Full Screen moved into a "Window" submenu with the two modes (View keeps to 16 entries).
- Not in this build: a preview pane, Roda's side.

## 2026-12-10#02 -- The Space map lists the biggest files inside its big boxes

The owner, the same day: "you can right-click there and ask for the files to be listed. Only the biggest boxes have room
for that. Do NOT mix the other pane into this."
- A big box's right-click has List the Biggest Files Here: the box then shows its biggest files, one a line (the name below
  the box's folder and the size), as many as fit, then how many more and what they hold. Show the Folders Again puts the
  blocks back. Only boxes with room for a list offer it.
- The Biggest Files button and the block menu's Show in the Other Panel are gone: the map never touches the other panel.

## 2026-12-10#01 -- The Space map

A map of what fills a folder or a drive, as blocks as big as what they hold, in a tab of the panel (the owner, 2026-12-10:
the first choice asked for a window of its own, then "I wanted to open in one of the panes, like a tab", and "B, tab only shows the
map").
- Opened by a new button beside Flatten and Σ in the panel's address bar, by View > Space Map, and by Space Map on the
  right-click of a folder, a drive on the Home page, or a list's empty space. The tab is called "Map: <folder>".
- Every folder is a block with its name and size; the biggest blocks show their own folders inside them, and a chain of
  folders that each hold only one folder is one block. Small files and folders are summed in a grey Small files block.
- A click on a folder's block (or on anything drawn inside it) goes into that folder, and the tab's folder follows: the
  address bar, Back and the history work as for any tab. Backspace goes back up and stops at the top of the map. Going to
  a folder outside the map turns the tab back into a list.
- Colour: Folders / Kinds of File switches the blocks between one colour per folder and the kind of file that fills each
  block (videos, pictures, programs, AI models...), with a legend under the map.
- Biggest Files lists the biggest files below the folder in a new tab of the other panel, biggest first. It is an ordinary
  result list: the files can be viewed, marked, copied or deleted there.
- A block's right-click: Go Into, Show in the Other Panel.
- While the map shows, the panel has no cursor item and nothing to act on, so no file command can reach the hidden list.
- gdu reads the disk on a thread of its own (gdu only). Without gdu, Windows offers to download the pinned
  Erlbon/gdu build (release ianitor-2026-12-09) into the `tools` folder of Dossier's settings; it is kept only when its
  sha256 matches. On Linux and the Mac Dossier says how to install gdu with the package manager. Stock gdu is read too,
  more slowly.
- Without administrator rights gdu walks the folders; the line under the map says how it was read, how long it took and
  when. Read Faster (asks for administrator) reads the drive again from its NTFS file table, several times faster.
  Read Again reads it once more; it becomes Stop while gdu works. Closing the tab or Dossier ends a gdu still at work.
- A map tab comes back after a restart as its folder, so no gdu runs at start-up.

## 2026-12-07#03 -- Release 0.15

- `RELEASE` is 0.15, with its notes in `docs/releases/v0.15.md` (everything since 0.14, builds 2026-11-23#05 to 2026-12-07#02:
  the Metal themes and Follow Roda, rescue copy, Dossier's own file types, word wrap in the viewer, the Windows PE fixes, and
  the Mac and Linux builds on the release page). The owner asked for "0.12"; that number was already out (20 Nov), so he
  chose 0.15.

## 2026-12-07#02 -- Follow Roda

Settings > Appearance > Colour Scheme > Follow Roda: Dossier wears the theme Roda wears and changes as soon as Roda does,
without a restart (the owner, 2026-12-07). Dossier reads the `Theme` in Roda's `%LOCALAPPDATA%\Roda\settings.json` and
watches that file; it never writes it. Roda's Metal Light and Metal Dark, Light and Dark map to Dossier's themes of the
same names, Roda's Glass to Dark (the frosted background stays Dossier's own switch), and Roda's old names ("Default",
"Ianitor Light") to Dark and Light. When Roda gives nothing to follow (not on the computer, or a theme of the user's own),
Follow Roda behaves as Follow System. The entry is greyed out, with a tooltip saying why, where Roda has never run.
The notepad and the picture viewer follow it too (`dossier view --scheme roda`).

## 2026-12-07#01 -- Metal Light and Metal Dark, the themes from Roda

Two new colour themes, made from Roda's themes of the same names (the owner's choice): Metal Light (brushed aluminium,
dark text, blued-steel highlight #3C5F86) and Metal Dark (graphite, light text, light steel #8FB4DE).
- Settings > Appearance > Colour Scheme lists Follow System, Light, Dark, Metal Light and Metal Dark. Two submenus,
  "When the System Is Light" and "When the System Is Dark", choose which theme Follow System uses in each mode, as in
  Roda. Unset, they are Light and Dark, so nothing changes for anyone who does not choose.
- In the Metal themes the current tab and its address field are steel, and the other tabs are raised grey metal.
- The Metal themes are shaded, not flat: the menu bar, the tools bar, the tab row, the column headers, the
  buttons, the command row, the function keys and the status line run from light to dark as Roda's bars do. The file
  lists stay flat. With the frosted background on, the bars go see-through as before.
- Every text colour in the new themes passes the same contrast test as Light and Dark, on each shade of every bar.
- The notepad and the picture viewer follow the chosen theme too (`dossier view --scheme metal-dark`).

## 2026-12-05#01 -- Names with hyphens show in full in the details list

The details list (a `QTableView`) wrapped its text, which is Qt's default for tables. A name like
`ianitor-bootfix-20261204-223552.txt` broke after its first hyphen, the rest went onto a hidden second line, and only
`ianitor-...` showed, even in a wide Name column (the owner, Ianitor PE screenshot, 2026-12-05). Word wrap is now off in
the table, so a name is cut only where the column really ends. Not PE-only: it hit every system.

## 2026-12-03#02 -- Windows PE: drawn arrows in the viewer bar, and a maximised window clear of the bars

Two fixes found on the Ianitor rescue stick (merged from the `ianitor-dossier-winpe` branch):
- The viewer bar's previous/next and turn buttons are drawn from the icon set, not taken from a font. In Windows PE the
  glyphs fell back to other fonts: previous/next came out as blue colour-emoji boxes, the turn arrows as arches with
  down hooks (the owner, 2026-12-03). New icons in the Tabler set's style: `chevron-left`, `chevron-right`, `rotate`,
  `rotate-clockwise`; a set without them keeps the glyph.
- A maximised window stays inside the work area in Windows PE (`WinpeMaximizeMixin`, WM_GETMINMAXINFO, with
  `platform.is_winpe()` and `work_area()`), so it no longer goes under Ianitor's top bar and dock. No effect on normal
  Windows, Linux or macOS. The program icon's smaller sizes are now 32-bit bitmaps (the 256 px one stays a PNG): WinPE's
  shells draw no PNG icon images. (Checked in on 2026-11-30 without a build number of its own; this build carries it.)

## 2026-12-03#01 -- Dossier registers its own file types

The owner's decisions of 2026-12-03. In Ianitor's rescue PE a .txt opened in Microsoft Notepad, and the build had to write
the registry keys by hand. Dossier now writes them itself:
- `dossier view` takes any file: a picture opens the glass viewer, as before; a document, a spreadsheet, a PDF or any other
  file opens the F3 viewer window on its own (F4 there starts the notepad on its own). `dossier open` sends documents, spreadsheets
  and PDFs there too, instead of to the file manager.
- Three new groups in Open with, each a switch in Settings > Opening Files and an installer tick (off by default):
  documents (`Dossier.Document`: docx, doc, odt, rtf, epub), spreadsheets (`Dossier.Sheet`: xlsx, xls, ods, csv, tsv, sqlite,
  sqlite3) and PDF (`Dossier.PDF`). The notepad group gains .ps1 and .inf.
- `dossier register [group...]` and `dossier unregister`: per user by default, `--machine` for every user, `--default` to
  make Dossier what a double-click opens where nobody chose (each type's own default, the old one kept as
  `Dossier.Previous` and put back by `unregister`; a user's own `UserChoice` is never written and wins, and the command names those
  types). A .csv defaults to the notepad. `--reg-file FILE --root KEY` writes a .reg file for a build to import into an
  image's loaded SOFTWARE hive; `--exe` names where dossier.exe will sit.
- Not built, as decided: no registration of its own when Dossier starts in Windows PE, and no "make it the default" switch
  in Settings or the installer.
- Turning one group off no longer drops a type another group still offers (.csv) from the program's supported types.

## 2026-12-02#01 -- Rescue copy: a bad sector no longer loses the whole file

The owner's decisions of 2026-12-02. Until now one unreadable sector anywhere in a file made the copy
of that whole file fail. A copy can now go on as a rescue copy, in the manner of ddrescue (`core/rescue.py`):
- A block of 1 MiB that the disk cannot read is read again in pieces of 64 KiB, and a failing piece in pieces of 4 KiB. A 4 KiB
  piece that still fails is written as zeros and its place is kept. After a 64 KiB piece where nothing could be read, the rest
  of that block is left for later, so a bad area is not hammered. After the file, one second pass tries every hole once more.
- Two time limits keep a dying disk from being worked to death: 30 s for one bad area, 5 minutes for the bad areas of one file.
  Healthy blocks are always read; only failing reads count.
- The source is read past the system's cache (Windows: `FILE_FLAG_NO_BUFFERING` with 4 KiB-aligned reads; elsewhere `pread`,
  with the failing place dropped from the cache before it is tried again), so a second try really asks the disk.
- No system copy, no resume and no Verify for a file in rescue mode. Only local sources; a move to another drive is never
  rescued, and a folder moved to another drive keeps its originals when one of its copies has damage.
- The file keeps its own name. The report says "copied with damage" and where: "4.0 KB of 4.1 GB could not be read
  and was written as zeros, at offsets ...". The window shows a "Copied with damage" box, writes the list to the error log, the
  status line says "Done; 2 copied with damage", the Export Log always offers itself after such a job and lists every place,
  the planned list's last result says "1 copied with damage", and `dossier copy` prints it and exits with the "partly done" code.
- Switched on by itself: a normal copy that meets a bad sector (Windows errors 23, 27, 30, 1117; EIO) asks once per job
  "This disk has unreadable areas. Go on as a rescue copy?". Yes copies that file again as a rescue copy, and the rest of the job
  too; No keeps the old behaviour without asking again. The question is asked when Settings > Ask When a File Cannot Be
  Copied is on. When it is off (the default: nobody may be there to answer) the job goes on as a rescue copy by itself
  (`ExecOptions.rescue_unasked`; the owner kept this default the same day).
- Python's own read on Windows calls a bad sector "invalid argument"; such a failure on a local disk is read once more through
  the system's call to learn whether it was the disk (`rescue.explain_read_error`).

## 2026-11-28#01 -- Enter on an archive never fails without a word

Found in a Windows PE (the Ianitor rescue stick, 2026-11-28): Enter or a double-click on an `.iso` did nothing at all, while
Ctrl+PageDown opened it. Enter's path had two ends that said nothing; both now speak in the status line:
- The check whether a file named like an archive opens as a folder runs on a thread. Only a read error was caught; any other
  error ended the thread unseen. It now says "<name> could not be read as an archive: <why>".
- A file handed to the system that has no program for it (a PE has none for most types) failed silently. Now the status line
  says "No program is set to open <name>.", with "F3 views it", or for an archive name "Ctrl+PageDown opens it as an archive
  if it is one". This covers the panel's own hand-overs and the window's.
The cause in the PE itself is not proven yet: the same Enter path opens such an `.iso` on a normal PC, also with the PE's
missing user folders. The next PE run shows in the status line which of the two it is.

## 2026-11-23#06 -- Word wrap in the F3 viewer, and easier to find in the notepad

The owner's option A (2026-11-23), for both windows:
- F3 viewer, text page: Word Wrap is new. It is on by default, W switches it, the gear's menu has it between Encoding and
  Follow, and the choice is remembered (`viewer/word_wrap`). Long lines break at the window's edge after a space; the scroll bar
  still counts file lines, while the arrow keys, Page Up/Down and the wheel move one screen row at a time, so a line taller
  than the window can be read to its end. Selection, vertical selection, clicks, find and Follow work on wrapped rows. Hex mode
  is unchanged.
- The text page now uses the exact (fractional) character width. A rounded width made the find highlight and the selection
  drift from the text along a long line at 175%.
- F4 notepad (Subject): Word Wrap is also on the View menu now, Alt+Z switches it, it is on by default and remembered
  (`editor/word_wrap`). Before, it was only in the gear's menu and was off in every new window.

## 2026-11-23#05 -- Mac and Linux builds go on the release page

- The owner's option B (2026-11-23): a colleague downloads the Mac build from the GitHub release page. The Build workflow
  now also runs when a release is published (redactor_common's release tool creates it as a pre-release from the owner's PC)
  and adds `dossier-mac-arm64-<build>.zip` and `dossier-linux-x86_64-<build>.tar.gz` to that release. Windows files and the
  update manifest are unchanged; the Mac and Linux builds still do not update themselves.
- By hand for a release already out: `gh workflow run build.yml -f tag=<tag>`. With no tag it builds main for the run page
  only, as before.

## 2026-11-23#04 -- Release 0.14

- `RELEASE` is 0.14, with its notes in `docs/releases/v0.14.md` (everything since 0.13, builds 2026-11-21#04 to 2026-11-23#03:
  the column widths, colour labels, "for example:" hints, the code-review fixes and the menu check's answers).

## 2026-11-23#03 -- The menu check: clearer names, Enter not Return, one Bars submenu

The owner's answers to the menu check of 2026-11-23:
- Settings > "Quarantine..." is now "Quarantine Settings...", apart from Tools > Quarantine.
- The menus say "Enter" where Qt said "Return" (Properties Alt+Enter, Folder Sizes Alt+Shift+Enter, Open Folder in
  New Tab Ctrl+Enter), in the menu bar, the right-click hints and the command palette. The keys themselves are unchanged. The
  right-click keeps its shorter names ("Pin to the Home Page"), as the card said. The palette (redactor_common) also showed a
  key hint inside a name ("Parent Folder" and its Backspace, before this too); Dossier now tidies its list each time it
  opens. The real fix is in redactor_common's `plain_label` (cut at the tab), at its next release.
- "Colour Scheme", so the app spells Colour one way.
- Short menu names, the detail in the tooltip: Settings > Opening Files ("Viewer for Pictures and Text, Windows for
  the Rest", "Always in the Windows Program", "Everything in the Viewer") and Help > Error Log > "Record Errors". Help >
  Slowness Log > "Record Slow Moments" went the same way, as the like entry beside it (similar things behave alike).
- "Thumbnail Settings..." and "Copy and Move Settings..." in Settings, apart from View > Thumbnails and File > Copy...
- Compress, Extract Here, Pack to Zip... and Unpack... keep their names; a tooltip says which is one click and which
  asks first, in Tools > Archives and on the right-click (a right-click entry now carries its menu-bar command's tooltip).
- View > "Bar Positions" is merged into View > "Bars": the switches first, then each bar's positions. View has a
  free place again (15 entries).
- Later: "Add/Remove Columns…" (one-character ellipsis) comes from redactor_common; three dots at its next release.
- Later: a hint in Network while sharing is switched off.
- No change: Open With and Client for NFS stay as they are.
- Tests: `test_no_menu_says_return_for_the_enter_key`, `test_bars_holds_the_switches_and_the_positions`,
  `test_the_archive_entries_say_how_they_differ_in_both_menus`; the menu lists in the older tests follow the new names.
  Checked at 175% in a real window.

## 2026-11-23#02 -- Name's edge trades room even when Name is the last column

- With Fit Columns to Panel on and Name moved to the end, its edge did not move at all: there was no column to its right
  to trade with. Now the columns to its left trade instead, the nearest first, each only up to its cap (a date passes the
  room on). The owner's option A, 2026-11-23.
- Test: `test_name_s_edge_still_trades_room_when_name_is_the_last_column` (fails on the old code).

## 2026-11-23#01 -- Two column-width fixes from a code review

- With Fit Columns to Panel on, narrowing Name by its edge did nothing when Type stood next to it at its maximum width:
  Type took the room, snapped back to its cap, and the fit gave the room to Name again. Now each column to Name's right
  takes room only up to its own cap, the neighbour first, and the rest goes to the next one.
- On the Home page the third column is Details, but it stands where a folder's Date does, so the new date rules held it to
  a date's width and cut the drive details short. The width rules now leave the Home page's Type and Details alone.
- The fit's proportional narrowing could take a pixel or two more than needed; the last column now gives exactly the rest.
- Tests: `test_narrowing_name_next_to_a_type_at_its_cap_gives_the_room_to_the_next_column`,
  `test_the_home_page_s_details_column_is_not_held_to_a_date_s_width` (both fail on the old code).

## 2026-11-22#01 -- Show Colour Labels moves to Settings > Appearance and the column header's right-click menu

- In View it made 17 entries, one more than the menu rule allows, and #06 went in with that test failing. The owner's option
  B (2026-11-22): it is a switch set once, so it sits in Settings > Appearance (after File Colours...) and, beside Fit
  Columns to Panel, in the right-click menu on the column headers. View is back to its 16 entries, as before #06.
- Tests: `test_show_colour_labels_sits_in_appearance_and_the_header_menu_not_in_view`; the Appearance list in
  `test_menus_view_has_modes_and_notes_while_settings_has_the_choices`.

## 2026-11-21#06 -- Colour labels before the names (opt-in), and Colour Label for many items at once

- Colour labels were only seen in the Label column, which is off by default, so they did nothing one could see (the owner,
  2026-11-21: "why colours?"). Show Colour Labels (in View here; moved by 2026-11-22#01) puts a dot in the label's colour before each name in the list.
  Off unless chosen (a label is set by hand, so most folders have none); kept in the settings (`view/label_dots`). Every
  row moves right by the dot's room, labelled or not, so the names stay in one line; with it off nothing is read.
- Right-click > Colour Label > No Label, Red, Orange, Yellow, Green, Blue, Purple, Grey sets one label on every marked item
  (or the one under the cursor) in one go, as Properties > Tags writes it: the tags, rating and note are left alone. Only
  on this computer's drives, like the other tag commands.
- Not in the thumbnail view yet.
- Tests: `test_the_colour_dots_are_off_until_chosen_and_the_choice_is_kept`,
  `test_a_dot_in_the_label_s_colour_is_drawn_before_the_name`,
  `test_colour_label_in_the_right_click_menu_sets_every_marked_item_at_once`. Checked at 175% with a copy of the owner's
  settings.

## 2026-11-21#05 -- Grey examples in empty fields say "for example:"

- The grey text in an empty field could be taken for a value already there (the owner, 2026-11-21, about the Tags field's
  "holiday, 2019, family"). Every example now starts with "for example:": the Tags field and the search's tags, name and
  skip fields, Mark and the copy dialog's patterns, Find Duplicates, folder rules (patterns and destination), Change Dates
  (set and shift), Mount and Add network drive addresses, server name, host and client ID, and the sharing dialog's user.
  Hints that only explain ("empty: the folder of the active panel", "Find") are as they were.

## 2026-11-21#04 -- Fit Columns to Panel gives Name real room; dates and Type have a maximum width; header texts on the left

- With Fit Columns to Panel on, only Name used to change width (the owner's screenshot, 2026-11-21): Date and Size had kept old,
  far too wide widths, so Name sat at its 120 px minimum and Created still ran off the panel. Now, when Name has less room than
  it wants (the widest name on screen, at most 45 percent of the panel), the other columns first give up what they have beyond
  their contents, each in proportion; only then does Name shrink. The column the owner widened last is never narrowed.
- Name's edge can be dragged with Fit on (it was fixed): the columns to its right give the room, the neighbour first and each
  down to its contents, or the neighbour takes it back. Everything still fits the panel.
- Date, Created and Last opened have one width with Fit on, as wide as a date is ("2026-11-21 14:05"): a date is always as
  long (the owner). A saved wider width no longer sticks.
- With Fit off, a date column can be dragged narrower but never wider than a date (the owner), and when a date column is the
  last one it no longer stretches: the room after it stays empty. Any other last column stretches as before.
- Type has a maximum too, Fit on or off: as wide as "WEBMANIFEST file" (Windows sets no limit to an extension, but the long ones
  met in practice are about 11 letters, .webmanifest and .properties); a longer type is cut with "...". It can be narrower.
- The date width and the Type maximum are measured in the panel's font, in bold as a marked row shows it, each time, so they
  follow Settings > Fonts and Bold (the owner): a bigger font makes them wider, a smaller one narrower.
- Every header text sits on the left, also over the right-aligned Size and number columns (the owner: on the right it "looks
  weird"); the values stay on the right.
- Tests: `test_fit_narrows_over_wide_columns_before_name`,
  `test_dragging_name_s_edge_with_fit_on_trades_room_with_the_columns_to_its_right`,
  `test_every_header_text_is_on_the_left_even_over_right_aligned_numbers`,
  `test_with_fit_off_a_date_column_can_be_narrowed_but_never_widened_past_a_date`,
  `test_type_is_never_wider_than_its_longest_text`, `test_the_caps_follow_the_font_size`. Checked with a copy of the owner's settings at 175%.

## 2026-11-21#03 -- Built with redactor_common 2026-11-21-02

- Moved to the family's newest shared code (from 2026-11-18-01), so Dossier is on the same pin as the Redactor apps. What it brings: the shared notes and folder-cover code also reads and writes folders whose names end in a dot. No other change to Dossier; all its tests pass on the new pin.

## 2026-11-21#02 -- The notepad's last lines come clear of the glass bar too

- The notepad gets the same room after its last line as the viewer (the owner, 2026-11-21): an empty strip under the last line, as
  high as the bar and its gap, shaded in the line-number column's colour. It is not part of the text (never saved, copied or
  counted), moves down when lines are added, and grows with zoom.
- Release 0.13: `RELEASE` and `docs/releases/v0.13.md`.

## 2026-11-21#01 -- The end of a text comes clear of the glass bar

- In the viewer (F3), the last lines of a text file sat under the floating bar (the owner, 2026-11-21). The text now scrolls on past its
  last line by the height of the bar and its gap, so the end can be read above it.
- That empty room is shaded in the line-number column's colour, so it is plain that the file ends there (the owner's idea).

## 2026-11-20#09 -- dossier quit also closes an older Dossier

- `dossier quit` did not close the installed 0.12, which does not listen for it (the owner, 2026-11-20). Now, on Windows, a running
  `dossier.exe` that did not answer gets Windows' ordinary close request on its windows, as from their own close button, so it
  closes as it always does: it saves its panels, and asks about unsaved notepad text as usual (the command then says it may be
  asking). Tried on the real 0.12 program in a scratch profile: closed in 0.2 s, exit code 0, settings saved.
- Only for the usual profile: never when `REDACTOR_CONFIG_DIR` is set (a test's or the release check's scratch profile) or a
  settings file is given, and the tests turn it off altogether, so nothing run from them reaches the owner's own Dossier
  (`platform.ask_windows_to_close`, `platform.process_running`).

## 2026-11-20#08 -- dossier quit: close a running Dossier from the command line, and before an update

- **`dossier quit`** (also `dossier exit` and `dossier --quit`) closes every running Dossier of yours: the window with its viewers and
  notepads, the stand-alone notepad (`dossier edit`) and the stand-alone picture viewer (`dossier view`). Each closes as File > Quit
  (Ctrl+Q) does, keeping its panels and tabs, but without a question. A Dossier with unsaved notepad text stays open; the command names
  the files and ends with exit code 1. Each running Dossier listens on a local server of its own and leaves a small file in `running`
  beside its settings file; a file left by a Dossier that died is removed (`gui/quit_command.py`, `docs/cli.md`).
- **The installer asks a running Dossier to quit before an update** (the update contract's `UpdateQuitArgs`), so it saves itself and
  closes instead of being closed by Windows after 30 seconds. Only copies from this build on are asked (`InstalledKnowsQuit`): an
  older one would open a window on `--quit`. This is what made the 0.12 release gate fail on the owner's own running Dossier.
- `CLAUDE.md`: the owner's Dossier on his PC is never uninstalled; the gate updates it in place.

## 2026-11-20#07 -- The glass bar can be seen over a pale picture

- The floating bar over a picture (View as Glass, `dossier view`, F3, the notepad) had no backdrop of its own: only a faint tint
  of the text colour. In the dark scheme a pale picture shone through it, so the light buttons vanished and nobody could tell
  where to click. The bar, the slider track above it, the caption and the short messages now sit on a nearly solid backdrop in
  the scheme's card colour (dark in the dark scheme, pale in the light one), with a faint edge, so they read on any picture.

## 2026-11-20#06 -- Release 0.12

- `RELEASE` is 0.12, with its notes in `docs/releases/v0.12.md` (everything since 0.11, builds 2026-11-19#28 to 2026-11-20#05:
  the picture viewer's answers, the glass bar's menus, the notepad's tabs).

## 2026-11-20#05 -- No scroll bars on the glass

- A zoomed picture in View as Glass and `dossier view` no longer shows scroll bars at the right and bottom edges: they broke the
  glass look. Dragging, the arrows and the wheel still move the picture. F3 keeps its scroll bars.

## 2026-11-20#04 -- The picture viewer after the Picasa comparison: Delete, kept turns, facts, read-ahead, glide, moving GIFs, Open With

In View as Glass, `dossier view` and pictures in F3 alike, except where it says otherwise. No slideshow and no rating anywhere.
- **Delete** sends the picture to the Recycle Bin (the Trash) with no question, says so in the caption ("IMG_4412.jpg is in
  the Recycle Bin") and shows the next one; the last one closes the viewer. On a drive with no bin (a network or removable drive)
  it asks first and says it is for good. Put Back in the Recycle Bin place brings it back; Dossier's undo does not cover it.
  A panel showing the folder is read again.
- **A turn of a JPEG is kept** in its EXIF Orientation at once (`core/exif.py` `write_orientation`). The picture data is never
  encoded again and the file keeps its modified date: an Orientation already there is changed in place; EXIF without one gets it
  added; a JPEG without EXIF gets a small EXIF block with only the Orientation, after its JFIF header. Other kinds turn for
  looking only, and the caption says so the first time. A mirrored photo stays mirrored. The panel's thumbnail is made again.
- **The facts card.** I or the bar's new ⓘ button shows a small glass card at the top right of the glass viewer: name,
  dimensions and size, date taken, camera and lens, exposure. It stays while stepping until I again, and is remembered
  (`viewer/facts`). F3 keeps its full I panel.
- **Read ahead.** The next and the previous picture are read on a thread of their own while you look, and the last ones are
  kept in memory (at most 300 MB), so stepping is instant. Not while the slider is dragged.
- **Zoom, fit and 1:1 glide** there in about a sixth of a second, toward the point under the mouse. A new picture is fitted
  at once.
- **Animated GIF and WebP play**, round and round (also a GIF that says to play once); Space pauses and plays, and steps on
  only past a still picture. Zoom, fit and turning work on them. The right-click menu has Pause / Play.
- **Open With** in the gear menu (the glass bar has a gear now; F3's gear has it for pictures): the same programs as the
  panel's Open With for this kind of file, started on the picture; the viewer stays open. **E** opens the picture at once in the
  program set in Settings > Opening Files > Edit Pictures With. The right-click menu lists E and Delete too.
- Shared code in `gui/picture_tools.py`; the panel's Open With and the viewer's share `_fill_open_with`.

## 2026-11-20#03 -- The picture viewer: no hidden clicks, a click keeps the bar, a slider

- **The glass bar takes clicks only once it is fully shown.** The bar could be clicked while it was still fading in, almost
  invisible, so a click near the bottom of a picture turned it on a rotate button nobody could see. A click on a bar that is not
  fully there now only brings it in.
- **A click on the picture shows the bar and keeps it** until the next click on the picture, which hides it. Moving the mouse
  still shows it for a moment, as before. A drag (panning a zoomed picture) and a double click (fit) are not clicks.
- **A slider for long folders.** A thin glass strip above the bar, nearly the window's width, shown with the bar when there
  is more than one picture. Dragging shows "331 / 870 · name" above the handle and reads nothing until you let go; a click on
  the strip jumps there. In View as Glass, `dossier view` and pictures in F3. The bar's menus open above the strip.
- All three live in the shared `FloatingBar`, so every window with the glass bar has them.

## 2026-11-20#02 -- The bar's menus open just above the bar

- A menu of the floating bar now opens just above the bar, with a small gap, its left edge lined up with its button, instead of
  sitting on the bar and covering its top edge (the owner's option A). Notepad and viewer alike (`FloatingBar.menu_position`).

## 2026-11-20#01 -- The floating bar's menus look like the bar

- The menus that open from the floating bar (the notepad's File, Edit, View and gear menus, and the viewer's gear menu) are now
  in the bar's own look: a rounded box with a faint edge in the bar's colours, more room around each entry, and the same rounded
  highlight as the bar's buttons. Their submenus (Language, Encoding, Line Break, View As) match. One shared function
  (`floating_bar.glass_menu`, through `FloatingBar.popup_menu`) does it for both windows.

## 2026-11-19#28 -- The notepad's tabs look like the main window's

- The notepad's tabs are now the panels' own tabs: rounded tops, the current tab gold and the others blue, and the same small
  cross to close one, quiet until the pointer is on it, instead of Windows' square close boxes. A middle-click closes a tab too.

## 2026-11-19#27 -- Release 0.11

- `RELEASE` is 0.11, with its notes in `docs/releases/v0.11.md` (everything since 0.10, build 2026-11-18#09).

## 2026-11-19#26 -- A trusted Linux launcher that changes is asked about again

- When you trust a `.desktop` launcher, Dossier now keeps its checksum with the path. If the file has changed since (edited, or
  replaced by a download), Dossier asks again and shows the command it now runs. Launchers trusted before this build are asked
  about once more, since no checksum was kept for them.
- Not run on a real Linux desktop.

## 2026-11-19#25 -- Edit the Names as Text shows the whole plan before renaming

- After you edit the names, the short box with up to ten "old -> new" lines is gone. In its place comes the plan window folder
  rules use: every rename listed, with Run and Close. Nothing is renamed until you press Run; Close leaves every name as it was.

## 2026-11-19#24 -- Open With > Dossier opens the file; a moved dossier.exe keeps its switches

- **The general "Dossier" entry in Windows' Open With** now runs `dossier open`, which opens a picture in the picture viewer and
  a text or Markdown file in the notepad, as F3 would choose; a folder or any other file still opens the file manager with the
  cursor on it. The installer writes the same command.
- **A one-file dossier.exe that was moved** takes the Open With switches over a few seconds after it starts, without asking, when
  they were on for a copy whose place no longer exists. A copy that still exists elsewhere keeps its switches. An older general
  entry of this copy is brought up to date the same way.
- Not run against a real Explorer; the installer was not rebuilt.

## 2026-11-19#23 -- Open Folders with Dossier also wins over the desktop's own file

- GNOME and KDE read `gnome-mimeapps.list` / `kde-mimeapps.list` before `mimeapps.list`, so a folder program named there
  used to win and the switch did nothing. Where that file already names a folder program, Dossier is now put first there too;
  switching off puts back exactly what was there. A desktop file that names nothing for folders is not created or touched.
- Not run on a real Linux desktop.

## 2026-11-19#22 -- "Fetch files sent to you..." on the Home page

- The Tailnet row that takes Taildrop files is now called **Fetch files sent to you...** instead of "Files waiting for you...":
  Tailscale cannot tell whether files wait without taking them, so the row says what it does, not what it cannot know.

## 2026-11-19#21 -- Rules per folder that propose a plan

- **Tools > Rules > Folder Rules...** gives a folder its own rules: name patterns, older than N days, larger than a size; move,
  copy or delete (to the recycle bin), with `<year>` and `<month>` of the file's date allowed in the destination. The first
  matching rule wins. Rules are kept in Dossier's settings beside the folder layouts, never as a file in your folder.
- **Rules never act alone.** When you open a folder whose rules match something, the status line says "Rules for this folder
  would move 3 items. Show the Plan"; the link, or Tools > Rules > Run Rules, shows the plan, and nothing changes until you
  press Run. No box pops up on entering a folder.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#20 -- Earlier Versions from snapshot folders

- **Earlier Versions...** (right-click a file or folder, or Tools > Compare) lists the moments in the snapshot folders above it
  that still hold it: NAS (`#snapshot`, `.snapshot`, `~snapshot`), ZFS (`.zfs/snapshot`) and btrfs with snapper
  (`.snapshots`), newest first, searched in the background. The one you choose opens in the other panel with the cursor on the
  item, to compare or copy back with the normal commands.
- **A snapshot folder is read-only everywhere in Dossier:** nothing can be copied, moved, renamed or deleted into or inside it.
  The rule goes by the folder's name, so a folder of your own called `.snapshot` is read-only too.
- Windows' Previous Versions and Time Machine are not included (option B). Not run on a real Mac or Linux desktop, nor on a real
  NAS, ZFS or btrfs volume.

## 2026-11-19#19 -- What changed here since...

- **Tools > Compare > Remember This Folder's State** keeps every file below the folder with its size, time and checksum, in
  Dossier's own folder (`folder-states` in the settings folder), never in yours. In the background, with Cancel.
- **Tools > Compare > What Changed Since...** picks one of this folder's remembered states (newest first; "Forget This State"
  deletes one) and lists the files added, changed, moved (same content, new place) and removed since then. Files that still
  exist can be checked and marked in the panel, shown in a tab, or deleted with the usual plan. A file whose time changed but
  whose content did not is only counted, not listed.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#18 -- Copy Path

- **Copy Paths as Text is now called Copy Path**, on the right-click menu and in the Edit menu alike, the same word the address
  bar's right-click uses. It does the same as before, for files and folders: the full path (folder and name) of the item under
  the cursor, or of each marked item, one per line.

## 2026-11-19#17 -- Send to a tailnet device, and files waiting for you

- **Send to Device** (right-click on files): sends them to one of your own tailnet devices with Taildrop (`tailscale file cp`),
  in the background with Cancel; an error shows Tailscale's own words. Offline devices are greyed; other users' devices are not
  offered.
- **Home page, Tailnet: "Files waiting for you..."** fetches what other devices sent (`tailscale file get`) into a folder you
  choose (Downloads by default), shown as a move first, so a file already there is asked about, never replaced silently.
- The row shows whenever Tailscale answers: the CLI cannot tell whether files wait without taking them, so with nothing waiting
  it says so. Not run on a real Mac or Linux desktop, and not tried against a real Tailscale.
- Tests: the Open With switch test waits for the tick as well as the registry (it failed once under a slow run).

## 2026-11-19#16 -- Dossier's viewer and notepad in Windows' Open With

- **Settings > Opening Files > Offer Dossier's Picture Viewer in Open With / Offer Dossier's Notepad in Open With** put Dossier
  in Windows' Open With list for pictures (jpg, png, gif, webp, bmp, tiff, heic, svg) and text files (txt, md, log, ini, cfg,
  json, xml, yaml, csv). The installer has the same two ticks, on by default; they are one setting, read back from Windows.
  Windows still wants your own "Always" click, so **Open Default Apps...** opens Windows' page for it.
- Per user only (HKCU, no administrator). Switching off, or uninstalling, removes exactly what was added and never touches your
  own choice or other programs. The one-file exe has the switches too; it registers the place it runs from.
- Windows only. Not tried against a real Explorer Open With list; the installer was compiled, not run.

## 2026-11-19#15 -- Tabs in the notepad

- **F4 on several marked files** opens them as tabs in one notepad window, each tab with its own text and its own question on
  closing (Ctrl+W closes a tab, Ctrl+Tab switches). F4 on one file still opens one window.
- **`dossier edit` is one notepad with tabs:** a second `dossier edit x` (or another Open With from Explorer) hands the file to the
  running notepad as a new tab and brings it to the front.
- **Both notepads notice when the open file was changed by another program** (a file watcher, and a check when the window or
  tab comes forward, read on a thread) and ask whether to reload it or keep yours.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#14 -- `dossier edit` opens the notepad on its own

- **`dossier edit file...`** opens Dossier's notepad without the commander window, as `dossier view` does for the viewer: the
  same editor as F4 (encoding, line endings, saving), one window per file for now (tabs follow later); closing the
  last one ends the program. A file that does not exist opens empty and is made when you save. `dossier edit --help` says how.
- Not run on a real Mac or Linux desktop, or from the built exe.

## 2026-11-19#13 -- Duplicates replaced with clones

- **Find Duplicate Files > Replace with Clones...** replaces the checked copies with clones: each copy keeps its name, place
  and dates but shares the space of the copy that stays, and a later change to one copy changes only that copy. Shown as a
  plan first (how many files, how much space comes back), run with progress and Cancel; a file that changed since the search
  is left alone. Nothing is deleted, and there are no hard links.
- Works on APFS (Mac), btrfs and XFS with reflink (Linux) and ReFS (Windows); on NTFS and other volumes the button is greyed
  and its tooltip says why.
- Not run on a real Mac or Linux desktop, and the ReFS call is untested on a ReFS volume (only an injected copy was tested).

## 2026-11-19#12 -- Rename by editing the names as text

- **Tools > Batch Rename > Edit the Names as Text** (also in the right-click Batch Rename submenu): the marked names open one
  per line in the F4 editor (Dossier's notepad, or your program with a "Done editing" box). Save and close, and Dossier lists the
  renames, then runs them as a plan, so one Ctrl+Z puts them all back.
- Lines are matched to files by position. Nothing is renamed if the number of lines changed, a line was emptied, a name is not
  allowed, or the folder changed while you edited. Swaps and rings (a to b, b to a) work, through temporary names.
- The rules at the top of the list can be switched off in Settings > Opening Files.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#11 -- A sidebar of places, hidden by default

- **View > Bars > Sidebar** shows a narrow list at the left of both panels: pinned folders, drives (with an eject mark where
  Eject works), servers and the Trash. A click opens the place in the active panel, as Enter on the Home page would; the
  right-click menu has Open, Open in the Other Panel and Eject. Hidden until switched on; its width is remembered.
- The sidebar takes its entries from the Home page and reads them on a thread; it refreshes when shown, when pins or servers
  change and after an eject (a stick plugged in shows at the next of these).
- View > Tools Bar moves into View > Bars beside it, so View stays at 16 entries.
- Tests: the zip edit test no longer fails now and then (it read the zip while the save was swapping it in, and left it open).
- Not run on a real Mac or Linux desktop.

## 2026-11-19#10 -- Folders that spring open while dragging

- **Holding dragged files over a folder, a tab or a drive on the Home page for about a second opens it**, so a drop can go
  deeper. On by default; Settings > Open Folders While Dragging Over Them switches it off. The ".." row, a locked tab, a Mac
  package and the item being dragged do not spring.
- **If nothing is dropped there** (Esc, a drop outside the panel or the window), the panel goes back to the folder and tab it
  showed before; a drop in the panel keeps the folder it opened to. For a drag from another program, which sends no end
  signal, the panel goes back about half a second after the pointer leaves it for good.
- Not run on a real Mac or Linux desktop, nor with a real mouse drag (the tests send simulated drag events).

## 2026-11-19#09 -- Compress and Extract Here in one click

- **Compress** (right-click, and Tools > Archives) packs the marked items into a zip beside them with no box: `report.txt.zip`
  for one item, the folder's name for several (`Archive.zip` at a drive's top); a taken name becomes "name 2.zip".
- **Extract Here** unpacks each archive into the folder it stands in, into a folder of the archive's name when it holds more
  than one item at its top, so nothing spills loose. A name that is taken is asked about, as in every plan.
- Pack to Zip... and Unpack... keep their boxes. Neither entry is shown inside archives or on servers.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#08 -- Typing in a panel jumps to a name on the Mac and Linux; Ctrl+E

- **Settings > Typing in a Panel:** a letter typed in a file list either jumps to the first name that starts with what was
  typed (a pause of a second starts over; Backspace takes a letter off, Space joins a name) or goes to the command line as
  before. The Mac and Linux jump by default; Windows keeps the command line.
- **Tools > Command Line > Go to Command Line** (Ctrl+E, Cmd+E on the Mac) puts the cursor in the command line in either mode.
- The test that kept `main_window.py` under 1300 lines is gone (the owner, 2026-11-19: the number had no technical reason);
  the check that the window is made of its parts stays.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#07 -- Rename and New Folder in the row

- **F2 renames in the list:** the name becomes a text field with the part before the extension selected; Enter keeps it, Esc
  cancels. The same plan, checks, conflict message and undo as the Rename box. Keys typed there stay in the field.
- **New Folder** (F7, Ctrl+Shift+N) makes "New Folder" (or "New Folder 2"...) at once and leaves its name open for typing, as
  Finder and Files do; typing `a/b/c` there still makes nested folders. Ctrl+Z first undoes the rename, then the empty folder.
- The thumbnails view and folders inside archives keep the boxes.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#06 -- Quick Look on the Mac and Linux; File > Preview

- **File > Quick Look** (Ctrl+Y, Cmd+Y on the Mac) opens the system's own preview of the item under the cursor: `qlmanage -p`
  on the Mac, the GNOME previewer (sushi) on Linux when it is installed (called over D-Bus as its published interface says).
  Also in the right-click menu. Not on Windows, and not shown where no previewer is installed. Space still marks.
- **File > Preview** holds View, View as Glass and Quick Look, so File stays within 16 entries (the owner's option A); F3 and
  the other keys are unchanged, and the right-click menu keeps its own View, Edit and Quick Look entries.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#05 -- Finder's and the Linux desktops' keys as second keys

- **On the Mac**, Finder's keys work as second keys: Cmd+Backspace moves to the Trash, Cmd+Up goes to the parent folder,
  Cmd+Down opens, Cmd+[ and Cmd+] go back and forward, Cmd+Shift+G edits the path, Cmd+Shift+. shows hidden files, Cmd+I opens
  Properties, Cmd+Shift+N makes a new folder. Root of the Drive moves to Cmd+Shift+Up on the Mac.
- **On Linux**: Alt+Up goes to the parent folder and Ctrl+Shift+N makes a new folder (Alt+Left and Alt+Right were already Back
  and Forward). The F-keys and today's keys stay first everywhere; Windows is unchanged.
- **Go > Parent Folder** is new; to keep Go at 16 entries, Drives of Left Panel and Drives of Right Panel share a "Drives"
  submenu (the owner's option A; Alt+F1 and Alt+F2 are unchanged).
- A text field with the focus keeps these keys for itself, so Cmd+Backspace in the command line edits the text.
- Not run on a real Mac or Linux desktop (Cmd+Shift+. in particular may need a check on a real Mac keyboard).

## 2026-11-19#04 -- Ctrl+F is Search; Mark by Pattern on + and -

- **Ctrl+F (Cmd+F on the Mac) opens Search in this folder** on every system; Alt+F7 still does. Ctrl+F was Mark by Pattern.
- **Mark by Pattern is `+` and Unmark by Pattern is `-`** in a panel (the keypad's too), the classic commander keys; both are
  still in the Mark menu. In the command line and other text fields `+` and `-` type themselves. Ctrl+Shift+F is free.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#03 -- A launcher for the Linux tarball, and Dossier as the folder program

- **The Linux tarball offers, once, to add Dossier to the application menu** on its first start: a launcher and its icon in
  your own folders (`~/.local/share/applications`, `~/.local/share/icons`), nothing system-wide. A "no" is remembered;
  Settings > Linux Desktop > Add Dossier to the Application Menu offers it again.
- **Settings > Linux Desktop > Open Folders with Dossier** (off by default) makes Dossier the program that opens folders, so a
  browser's or an editor's "Show in folder" opens it. Only the one line in your own `~/.config/mimeapps.list` changes; switching
  it off puts back the program that was set before (unless you have chosen another one since).
- **`dossier <folder>`** (and a launcher's list of files) opens that folder in the left panel, a second one in the right; a file
  opens its folder.
- Not run on a real Linux desktop.

## 2026-11-19#02 -- Permissions in Properties on the Mac and Linux

- **Properties has a Permissions tab** on the Mac and Linux: the owner and group, and read, write and run for owner, group and
  others as ticks (a filled square where the items differ; only the ticks you change are applied). "Also for everything inside"
  for folders, where the folders inside keep their run bits so they stay openable. The group can be set to one of your own
  groups; the owner is shown but not changed (that needs the administrator, and Dossier never uses sudo).
- The change is planned on a thread and shown before anything is written (how many items change, old and new modes), then
  written on a thread with progress and Cancel; items that fail are listed. Special bits (set-user-id, sticky) are never
  touched. There is no undo, and the question says so. Windows is unchanged.
- Not run on a real Mac or Linux desktop.

## 2026-11-19#01 -- Mac apps and packages as one file, Linux launchers and runnable files

- **Mac apps and packages** (Mail.app, a Keynote file, a Photos library) show as one file, "App" or "Package" in the Type
  column: Enter starts or opens them through the system; Ctrl+Enter and the right-click **Show Package Contents** open them as
  a folder. Copy, move and delete still treat them as the folders they are.
- **Linux launchers** (`.desktop`) show their own name ("Firefox") and the type "Launcher". Enter starts one after asking once
  per launcher (Start, View as Text), showing the command it runs; the answer is remembered.
- **A runnable file of no known type** (the run bit set, a name that says nothing: `install`, `App.AppImage`) asks on Enter:
  Run, Run in a Terminal or View. Known types keep their rule, so a stick where every file has the run bit asks nothing more.
  Ctrl+Enter does what it did before.
- Not run on a real Mac or Linux desktop: tested with the platform switched on in the tests and recorders for the programs.

## 2026-11-18#14 -- Open With lists the system's programs on the Mac and Linux

- **Open With on Linux** lists the programs the desktop names for the file's type, read straight from the XDG standard (the
  `.desktop` launchers, `mimeapps.list` and the shared MIME table, parent types included), the default first and marked
  "(default)". The desktop's data is read once on a thread when Dossier starts; until it is in, the menu shows the tools bar
  only. A launcher is started by its own command, in a terminal when it asks for one.
- **Open With on the Mac** asks Launch Services (through the system library) for the apps that open the file, the default
  first, and starts the chosen one with `open -a`.
- Then the tools bar's programs, then **Other Program...** on the Mac and Linux: the Add a Program list (the apps, or the
  desktop's launchers) to open the file with any program. Windows keeps Choose Another Program....
- Not run on a real Mac or Linux desktop.

## 2026-11-18#13 -- Eject on all three systems and the Trash as a place

- **Eject.** Removable drives, discs and shares can be ejected from the drive menu (Alt+F1/F2, an Eject submenu), the Home
  page's right-click menu and Go > Eject This Drive. The Mac uses `diskutil eject` (`unmount` for a share), Linux the desktop's
  `gio mount --eject`/`--unmount` (`umount` without gio), Windows locks and ejects the volume itself (the documented
  `DeviceIoControl` steps) or lets go of a mapped drive (`net use X: /delete`). Dossier's own copies to the drive finish first
  (it says so and ejects when they are done), and a panel showing the drive goes to the Home page so Dossier holds nothing
  open there. When another program has a file open, the system's reason is shown.
- **The Trash (the Recycle Bin on Windows) is a place on the Home page.** On Windows and Linux it opens as a read-only folder:
  each item by its original name, the folder it came from in the Location column and the deletion time as its date, read from
  the bins' own records (the freedesktop `.trashinfo` files, home and per drive; Windows' `$I` records in the user's own
  `$Recycle.Bin` folder). Right-click: Put Back (a plan of moves, so a place that is taken now is asked about, and a missing
  folder is made again), Delete for Good, and Empty the Trash (one question with the count and size; permanent). F8 inside it
  deletes for good. On the Mac the place opens Finder's Trash, where Put Back works for everything (option B).
- Not run on a real Mac or Linux desktop; Eject on Windows not tried on a real USB stick yet.

## 2026-11-18#12 -- The desktop's shares and phones, and Add a Program on the Mac and Linux

- **Shares, phones and cameras mounted by the Linux desktop now appear** on the Home page and in the drive menu. GVfs
  puts them under `/run/user/<id>/gvfs`, which Dossier skipped; each is now listed by a readable name ("media on nas", the
  phone's name): shares as network drives, so a delete there says it is permanent, phones and cameras as removable. KDE's
  network folders appear when KDE mounts them through `kio-fuse`.
- **Network > Mount... works on the Mac and Linux.** The Mac mounts `smb://` and `nfs://` addresses with its own `open`, asking
  for a login itself (Keychain); Linux hands them to the desktop with `gio mount`. A Linux share that wants a login and has none
  in the desktop's keyring is offered in a terminal, where gio itself asks. No password passes through Dossier. The box takes
  `smb://server/share` as well as the Windows form, and has no drive letter off Windows.
- **Add a Program offers the Mac's apps and the Linux desktop's programs** (review section 5), as the Start menu on Windows:
  Applications and its folders on the Mac, the application menu's launchers grouped as the menu groups them on Linux, with
  their icons.
- **A Mac app on the tools bar starts.** An app is a folder, so it is started through the system's `open -a` (with the files, or
  `--args`); a Linux launcher (`.desktop`) is started by its own command, in a terminal when it asks for one.
- New `core/desktop_entries.py` reads the freedesktop standards directly (launchers, `mimeapps.list`, the shared MIME types);
  Open With and the launchers build on it.
- Not run on a real Mac or Linux desktop yet.

## 2026-11-18#11 -- The desktop's own folders, the Mac's hidden flag, AppleDouble files, attributes kept on a copy

The fixes without a card of the Mac and Linux review (`docs/comparison-review-mac-linux-2026-11-18.md`, section 1.9).
- **The Home page finds the desktop's own folders on Linux.** Their names come from `~/.config/user-dirs.dirs` (a Norwegian
  Ubuntu's `Skrivebord`, `Nedlastinger`) and are shown by those names; English names remain the fallback
  (`platform.user_folders`).
- **iCloud Drive and Applications on the Mac's Home page**, beside OneDrive, Dropbox and Google Drive.
- **The Mac's hidden flag counts as hidden.** Finder hides `~/Library` by a file flag, not a dot; View > Show Hidden and
  System Files off now hides those too (`platform.mode_and_flags`, read from `st_flags`).
- **AppleDouble `._name` files** count as hidden on all three systems and as junk in Health, beside `.DS_Store`.
- **A copy on the Mac or Linux keeps every extended attribute** (Finder's tags with their colours, "where from", the desktop's
  tags): neither copy path carried them before, so Finder tags made outside Dossier lost their colour. The system's own
  attributes (access lists, SELinux labels) are left to the system. Not yet run on a real Mac.

## 2026-11-18#10 -- The modern 7-Zip is preferred off Windows

- **Dossier now looks for `7zz` before `7z`.** Off Windows, `7z` is often the old p7zip 16.02, which shows a tar's PAX headers
  as files and loses its non-ASCII names ("ræd" as "r?d"); the modern 7-Zip installs as `7zz`. The macOS test runner has only
  p7zip, so the tar test says so and skips there instead of failing.

## 2026-11-18#09 -- Release 0.10 prepared; the last Mac test findings fixed

- **Release 0.10** (the owner, 2026-11-18): `RELEASE = "0.10"`, notes in `docs/releases/v0.10.md`.
- **A respelled accent renames on the Mac too.** The Health window's fix that turns a decomposed "café" (an "e" and a
  combining accent) into the composed one hit the same wall as the case renames: the Mac's disk treats both spellings as one
  file. `platform.is_case_only_change` now also covers a change of Unicode normalization off Windows (NTFS keeps the two
  spellings apart, so Windows is unchanged).
- **7-Zip gets a UTF-8 locale** off Windows when the environment names none (an app started from the Mac's Finder): it reads a
  tar's names by the locale, and "ræd" came out as "r?d".
- `terminals.detect` looks up the Mac app finder at call time, so a test (or a caller) can replace it.
- Tests made Mac-aware: the default glass look is dim there, and the administrator terminal on the Mac types `sudo -s` into
  Terminal rather than taking it as arguments.

## 2026-11-18#08 -- Ready for a first Mac build, and a Build workflow for the Mac and Linux

The owner's Mac decisions of 2026-11-18, and what the macOS and Ubuntu test jobs found.
- **A change of case only renames on the Mac too.** `Beach.JPG` to `Beach.jpg`, batch rename to capitals, `dossier check --fix`
  and the Health window's rename fixes failed on a Mac: its disk ignores case, as Windows does, but Dossier only knew that on
  Windows. The system itself is now asked whether both spellings reach the same file (`platform.is_case_only_change`), so it
  also holds for a FAT or NTFS stick on Linux, and a case-sensitive volume still treats `a` and `A` as two files.
- **A tar opened through 7-Zip no longer shows `@PaxHeader` entries** (the Mac's 7-Zip lists a tar's extra headers as files).
- **The drive list on a Mac** comes from the Mac's own mount list (`getmntinfo`, the call behind `mount`): the start-up
  disk as /, disks under /Volumes as removable, shares (smbfs, nfs, afpfs, webdav) as network drives, so a delete on a share
  still says it is permanent. The system's hidden volumes are left out.
- **Tags on a Mac** are kept as on Linux and mirrored into Finder's own tags, so they show in Finder; a file tagged in
  Finder alone shows Finder's tags. A Finder colour (Red, Blue...) given as the colour label becomes Finder's colour tag.
- **Terminal and iTerm** are terminal profiles on the Mac (iTerm only when installed). The administrator terminal and an
  SSH session type their command into a new window (the Mac asks once whether Dossier may control the app).
- **Keys:** completing a name in the command line is Option+Space on the Mac (Cmd+Space is Spotlight). The first start on
  a Mac shows a short note about the F-keys and Fn. The notepad's block selection now uses a font that is really fixed width
  (a proportional one made the block ragged) and handles Alt+Shift (Option+Shift) with the arrows itself.
- **Frosted glass:** the picture viewer starts with dim glass on the Mac, and both glass settings say why macOS will
  ask for the Screen Recording permission before it does.
- **Small gaps:** the creation date stays greyed on the Mac, with a tooltip that says so; no command-line link is offered.
- **Build workflow** (`.github/workflows/build.yml`, started by hand): a zip of an unsigned Dossier.app for Apple Silicon with a
  note on Open Anyway, and a Linux tarball built on Ubuntu 22.04. Neither updates itself: Check for Updates
  links to the newer build. `tools/make_icons.py --icns` makes the Mac icon from the master SVG at build time.
- Tests: no longer assume a terminal program on Linux runners, that a small copy reports progress per chunk where the
  system's own copy reports per 16 MB (Linux), or that a tab bar at 175 percent always has a half row.

## 2026-11-18#07 -- Fit Columns to Panel works on Linux and macOS too

- **Name now gets its width from Dossier, not from Qt's Stretch mode.** Stretch re-spreads the columns only on some events:
  on Windows something always set it off, but on Linux and macOS widening another column left Name as wide as before, and
  the columns ran off the panel (found by the Tests workflow). Name now gets exactly the room the other columns leave
  (never less than 120 pixels), again whenever a column or the panel changes size, including when a vertical scrollbar
  appears. Name's own edge can no longer be dragged while the switch is on: it is the column that takes the slack.

## 2026-11-18#06 -- PyQt6 held below 6.12; the tests run on Python 3.10 and on GitHub's machines again

The first run of the Tests workflow on Windows, Ubuntu and macOS found these.
- **PyQt6 is held below 6.12** (`requirements.txt`, `pyproject.toml`). PyQt6 6.12 comes without the QtPdf module, so a new
  install had no PDF viewer and no PDF thumbnails. Builds made on this PC had 6.11 and were not affected.
- **Python 3.10:** a test file used a backslash inside an f-string, which only Python 3.12 allows; every 3.10 job stopped at
  the syntax check (`tests/test_officesheet.py`).
- **Windows Server has no Windows Security app**, so the test of the Windows parts' icons skips that one part on a server
  (GitHub's runners).
- **The workflow** gives each test at most 180 seconds (`pytest-timeout`) and lists every failure by name: on Ubuntu one
  test hung until the job's 25-minute limit, with no summary of what had failed.

## 2026-11-18#05 -- View > Fit Columns to Panel

- **The columns can share the panel's width (on by default).** The right-most columns were hard to resize: the last one
  always filled the panel and had no edge to grab, and columns wider than the panel sat behind a scrollbar. With View > Fit
  Columns to Panel on, Name takes the slack: widening another column takes the room from Name, so every edge stays on
  screen. Name never gets narrower than 120 pixels; when the other columns leave less than that, the scrollbar comes back
  until there is room again. Off: as before. One choice for both panels, kept in the settings (`view/fit_columns`). The
  switch is also at the top of the column header's right-click menu, with its tick mark (the owner's option A,
  2026-11-18; plan in `docs/fit-columns-plan.md`).
- Built with redactor_common 2026-11-18-01, whose header menu can now hold an on/off entry.
- Tests: `test_fit_columns_is_on_by_default_and_every_edge_stays_on_screen`,
  `test_widening_a_column_narrows_name_and_name_keeps_a_minimum`,
  `test_switching_fit_off_restores_stretch_last_and_is_remembered`, `test_the_header_menu_offers_the_switch_with_its_tick`.

## 2026-11-18#04 -- The frosted background shows the screen in the light scheme too

- **Light-scheme glass keeps the colours behind it.** To keep dark patches from showing under the text, the light scheme lifted each colour
  channel of the screen picture to a grey floor. Every colour has a low channel, so the whole picture came out flat grey and
  the glass looked like a plain background. Now a veil of the scheme's card colour lifts the picture evenly: black still
  comes out no darker than the same floor, and a blue wallpaper stays blue. The dark scheme is unchanged. Test:
  `test_the_light_scheme_keeps_the_colour_of_a_dark_wallpaper_and_no_dark_patch`.

## 2026-11-18#03 -- Dragging a file onto a folder in the same panel works

- **A drag within one panel can land on a folder row again.** A drag starts over the item being dragged, where it cannot
  land; the panel refused it there, and Qt then sent that panel nothing more of the drag, so a folder further down the same
  list never lit up or took it. The panel now takes the drag on entering and decides at each spot under the pointer. Drops
  on the other panel were not affected. The old test called the drop directly and skipped the enter step. New test:
  `test_a_drag_that_starts_on_its_own_item_can_still_land_on_a_folder_in_the_same_list`.

## 2026-11-18#02 -- Settings > Keep Cursor Position After Moving or Deleting

- **The new cursor behaviour can be switched off** (the owner's option A, 2026-11-18). On (the default): after a move or a
  delete the cursor goes to the next item. Off: back to the top of the folder, as before #01. Kept in the settings file as
  `panels/keep_place`. Test: `test_keep_cursor_position_switched_off_goes_to_the_top_and_is_remembered`.

## 2026-11-18#01 -- After a move the cursor stays where you were

- **Moving or deleting files no longer throws the cursor back to the top of the folder.** When the item under the cursor is
  gone after a reload of the same folder, the cursor goes to the next item still there, or to the one before when the last
  items went. This covers F6, F8, cut and paste, and the automatic refresh. Test: `test_after_a_move_the_cursor_stays_in_place_on_the_next_item`.

## 2026-11-11#11 -- Built with redactor_common 2026-11-11-01: releasing no longer needs Dossier uninstalled

- **The release gate uses the Dossier installed on this PC** (the owner's option D, 2026-11-11). Before, it refused to run
  while Dossier was installed and wanted it uninstalled for every release. Now the installed copy updates itself to the new
  release with its own settings, and stays installed. The one-file exe is still tried in a scratch folder.
- Also from redactor_common since 2026-11-07-06: the gate asks a one-file exe for the update channel it carries inside (0.9's
  gate failed on that and was run again by hand), Help > Check for Updates falls back to GitHub's API when a release download
  fails, and a failed gate stops the programs it started.

## 2026-11-11#10 -- Release 0.9 prepared

- `RELEASE` is 0.9 (the owner's number, 2026-11-11) and its notes are in `docs/releases/v0.9.md`: the F3 readers, system-file
  listings, F5/F6 at once, planned operations and kept copies, git awareness, and the fixes for the blinking top bar and the
  blank taskbar icon.

## 2026-11-11#09 -- Planned operations: Shift+F5/F6 to plan, Ctrl+F3 to review and run, kept copies to reuse

The owner's decisions of 2026-11-11 (CLAUDE.md, "Planned operations").

- **Shift+F5 / Shift+F6** put a copy or move of the marked items (into the other panel's folder) on the planned list, with a
  short message and no box. Collect from as many folders as you like; nothing is copied yet.
- **Ctrl+F3** (and Tools > Operations > Planned Operations...) opens the list: what, from, to, the items, kept, the rerun rule,
  the last run. Selecting an entry counts what it would copy now. **Run Selected**, **Run All** (top to bottom, each planned
  when the one before it has finished, through the normal queue), **Edit...** (the Ctrl+F5 box with the entry's choices),
  **Keep / Don't Keep** (asks a name), Up, Down, Remove, Clear the List.
- An entry remembers the intention, not a file list: it is planned again when it runs, from what is on disk then. A one-off
  leaves the list when it ran without failures; one that failed or could not run stays, with a note.
- **Kept copies** stay to be run again. By default a rerun copies only what is missing or changed, with no questions (changed
  files are replaced; files deleted from the source stay in the destination). Edit... can make it "newer only" or "ask".
- The list is kept in the settings folder (`planned.json`) until entries are run or removed; Clear the List empties it.

## 2026-11-11#08 -- F5/F6 copy and move at once; Ctrl+F5/F6 show the box; function keys grouped by kind

The owner's layout A (2026-11-11), grouped by kind, not by Total Commander's history.

- **F5 and F6 copy and move at once** into the other panel. Collisions are still asked about, and the progress box shows the
  plan as it runs. **Ctrl+F5 and Ctrl+F6 show the box first**: another destination, only some files, flatten, skip what is
  there, newer only, verify. The File menu has both: "Copy to the Other Panel" and "Copy...", the same for Move.
- **Ctrl row:** F5/F6 copy and move with the box, F7/F8 compare files and folders, F9-F12 sort by name, type, date, size.
  **Shift+F5/F6** (was compare) and **Ctrl+F3** (was sort by name) are left free for planned copies and moves, which come next.
  Every key can still be changed in Settings; a changed table is kept.
- **File > New** is a submenu (New Folder, New File, New Link), to keep File at 16 entries with the two new commands.

## 2026-11-11#07 -- Enter presses a dialog's main button, not Cancel

- **The first Enter in the F5/F6 box cancelled the copy**, so copying took two presses of F5. The Copy button was made the
  default before the buttons were placed in the box; Qt dropped that and made the first button, Cancel, the default. The same
  happened in the other dialogs whose Cancel button comes first (Pack, Search, Compare, Find duplicates, the settings boxes...).
- Fixed once for every dialog in the filter that styles the main button: the main button is the default and the other buttons
  stop being candidates. The two server-trust questions keep Enter on Cancel on purpose, as before.

## 2026-11-11#06 -- Old archives named and listed; old DOS zips unpack through 7-Zip

The owner's choice A for old compressed files (2026-11-11): name them all, list the simple ones, unpack none.

- **Listed from their headers** in the grid (Files and Info tabs): ARC and PAK (DOS, subfolders of ARC 7 too), ZOO (long
  names, folders, and entries marked deleted but still in the file), ACE (1 and 2, password flag), HA, and CP/M LBR libraries
  (deleted entries too). Name, size, packed size, method, date, CRC.
- **Named by their first bytes**, with the program that would open them: StuffIt, Amiga DMS and LZX, SQZ, CP/M squeezed,
  crunched and LZH-crunched files, Unix pack and compact. Weak two-byte signatures count only with the usual name.
- **Old DOS zips** (PKZIP 1.x: Shrink, Reduce, Implode) listed fine but a member could not be opened. Such a member now goes
  to 7-Zip or NanaZip when one is installed, and the message says so when neither is.
- Unpacking the old formats is left to `unar` (later, if wanted). 7-Zip still opens ARJ, LZH, CAB and `.Z` as folders.

## 2026-11-11#05 -- Forensic listings: shortcuts, Recycle Bin records, plists, and document properties

Cards 14, 15, 17 and 18 of `docs/reader-review-2026-11-11.md`. Read only, standard library only, times in UTC.

- **Windows shortcuts (.lnk)** in the grid: target (from the link info, and from the shell item list when that says
  otherwise or there is no link info), arguments, working folder, description, icon, the target's created/modified/accessed
  times, size and attributes when the link was made, the drive's type, serial number and label, the network share, and from
  the tracker block the NetBIOS name of the machine it was made on and the MAC address and time inside the object ids.
  Enter still runs the target; F3 shows the listing.
- **Recycle Bin records ($I files)**, both versions: the original path and name, size, deletion time, and whether the $R copy
  is still beside the record.
- **Property lists (.plist)**, XML and binary (binary ones under any name): Key path / Type / Value rows, dates in UTC, data as
  its length and first bytes. An XML plist stays in the viewer on Enter.
- **Document properties** in an Info panel (I, or the ⓘ button) beside documents, tables and PDFs: author, last saved by,
  created/modified/printed, revision, total editing time, company, template, program, page and word counts. From docProps
  (.docx, .xlsx, .pptx), meta.xml (OpenDocument), the SummaryInformation property sets (Office 97), RTF's info group, an
  EPUB's package metadata, and the PDF's own fields. Read before the text, so a locked document still shows who wrote it.
  One switch for pictures and documents: it stays on while you step through files.

## 2026-11-11#04 -- F3 reads PDF, OpenDocument, RTF, PowerPoint, EPUB, CSV, SQLite and torrents

The Yes cards of `docs/reader-review-2026-11-11.md`, and torrent listings asked for the same day. All read only, all standard
library or Qt modules already in the build, so they work the same on Linux.

- **PDF**: a new viewer mode with the pages one after another (Qt's PDF module, already used for thumbnails), fit width,
  zoom, 100%, find with next and previous, and the page in the pill. The status line gives the PDF's own facts: the program
  that made it and its dates. A locked or damaged PDF says so.
- **Document page**: OpenDocument text (.odt), RTF (each font's code page followed, so Greek and Cyrillic come out right;
  fields show their result), PowerPoint (.pptx: slide by slide with title, bullets, tables and speaker notes, hidden slides
  marked), and **EPUB** books: text only, one chapter at a time in reading order, titles from the book's table of contents,
  previous/next chapter in the pill (Alt+Page Up/Down) and the chapter list in Settings. A DRM-locked book says so.
- **Spreadsheet grid**: OpenDocument spreadsheets (.ods, hidden sheets and date/time styles kept), CSV/TSV (delimiter sniffed,
  UTF-16 "Unicode text" too), SQLite databases (known by their first bytes under any name; opened read-only, a tab per table
  and view, a query over 5 seconds is stopped), and **torrent files**: a Files tab (path, size, bytes, padding) and an Info tab
  (name, the info-hash computed from the file's own bytes, v2 hash, magnet link, trackers, web seeds, creator, date, comment,
  piece size and count, private).
- Enter keeps a text file in the viewer (CSV, RTF), and hands binary formats (Office, PDF, databases, torrents) to their
  program as before; F3 and Ctrl+Enter show them.
- The grid's columns fit their text (paths, URLs). A long floating message wraps instead of being cut at both ends.
- XML that defines its own entities is refused everywhere; a plain DOCTYPE line (as an epub's table of contents has) is fine.

## 2026-11-11#03 -- F3 shows the values of an Excel workbook

- **A new viewer mode, Spreadsheet**, for `.xls`/`.xlt` (Excel 97 and later) and `.xlsx`/`.xlsm`/`.xltx`/`.xltm`: the
  values in a read-only grid with column letters and row numbers, and a tab per sheet under it (a hidden sheet says so).
  Numbers, dates and times by their format, percentages, TRUE/FALSE, error codes and a formula's last result; no
  formulas, formatting, charts or pictures. Find goes cell by cell; select cells and Ctrl+C (or Copy) gives tab-separated
  text that pastes into a spreadsheet as cells. The pill shows the cell (`C2`) and the sheet's size.
- A sheet stops at 20,000 rows and 256 columns, the whole workbook at a million cells, and says where it was cut.
  An Excel 5/95 workbook, a locked one or a damaged one says why and points to Hex.
- Enter still opens a workbook in Excel (or the system's program for it); F3 and Ctrl+Enter show the values.
- The viewer's pill grows when its readout gets longer (the line, offset or cell readout was cut short).
- Standard library only, as for Word: `core/officesheet.py` uses the same Office 97 container reader.

## 2026-11-11#02 -- F3 shows the text of a Word document

- **A new viewer mode, Document**, for `.doc`/`.dot` (Word 97 and later, and simple Word 6/95 files) and
  `.docx`/`.docm`/`.dotx`/`.dotm`. A `.docx` is shown with its headings, bold, italic, lists and tables; a `.doc` as plain
  text (a field shows its result, a table row its cells by tabs). Pictures, layout, headers, footnotes and comments are
  left out. Find and Copy work; View as: Hex is one choice away. A locked or damaged file says why and points to Hex.
- Enter still opens a Word document in Word (or whatever program the system has for it); F3 and Ctrl+Enter show the text.
- Only the standard library, so it works the same on Linux: Dossier reads the Office 97 container itself
  (`core/officedoc.py`), and an Excel 97 reader can use the same code. Nothing new in the build.

## 2026-11-11#01 -- Word .doc files open in Word, not as hex

- **Enter on an old Word `.doc` opens it in Word again.** Word 97 keeps a document's text as UTF-16, and when that text sat
  near the start of the file its zero bytes looked like wide text, so Dossier sent the file to its viewer, which showed hex.
  The file's signature now decides first: Office 97 files (`.doc`, `.xls`, `.ppt`, `.msg`), zip-based files (`.docx`,
  `.epub`, `.cbz`...), PDF, RAR, 7z, gzip, SQLite and Matroska are always binary. Ctrl+Enter still shows them in the viewer.

## 2026-11-10#01 -- Dossier's own icon on the taskbar again

- **The installer's shortcuts carry Dossier's taskbar id** (`Erlbon.Dossier`, the id its windows set). Without it Windows
  could not tie the taskbar button to the shortcut and showed a blank program icon for an installed copy. Takes effect with
  the next installer.

## 2026-11-08#03 -- A right-click menu on the picture

- **Right-click on a picture** in the F3 viewer or the glass viewer: Copy Picture (the picture as it is shown, and its file, as
  Ctrl+C), Fit to Window, Actual Size, Turn Left and Turn Right, each with its key beside it. Greyed while no picture is shown.

## 2026-11-08#02 -- An error log (opt-in)

- **Help > Error Log > Record Errors** (off by default, remembered) writes what went wrong to `errors.log` beside dossier.ini:
  each item of a copy, move or delete that failed (from, to and the error), each try again after the network went away, an
  operation that failed as a whole (with its traceback), Dossier's own warnings and errors, errors nobody caught and crashes
  inside Qt (faulthandler). Unlike the slowness log it holds file names and folders. Capped at 2 MB, oldest entries first out.
- **While it is on, an error nobody caught no longer ends Dossier**: it is written down and the status line says so. While it is
  off nothing changes.
- **Open the Error Log** and **Delete the Error Log** beside it, like the slowness log (whose items are now called Open the
  Slowness Log and Delete the Slowness Log: every command has one name in one place). Both logs share one way of opening and
  deleting (`gui/log_files.py`).

## 2026-11-08#01 -- The panel's top bar no longer blinks at some window widths

- **Fix: the count beside the free space ("3 folders, 12 files, 4 MB") could come and go for ever**: at one band of widths it was
  shown, the address got narrower by the count and the bar's gap, which left too little room, so it was hidden, which made room
  again. The top bar blinked and Dossier used a whole CPU core (the owner saw it on a Tailscale share, 2026-11-08). The room is now
  worked out the same way whether the count is shown or not, so it settles. A test sweeps the window width and fails on any flip.

## 2026-11-07#07 -- Git awareness: the branch and what changed, read-only

The parts of `docs/git-awareness-plan-2026-11-07.md` the owner said yes to. Dossier never writes to a
repository: no init, commit, sync or restore.

- **In a folder that is in a git repository, the panel's bar shows the branch and what changed**: "⎇ main · 3 changed, 1 new · 2
  ahead". The tooltip says where the repository is and which remote branch it follows. Outside a repository nothing is shown.
- **A Git column** (off until switched on, like the other extra columns): Changed, Staged, New, Conflict or Ignored for each item,
  and for a folder the strongest state of anything below it. Sorting by it puts what changed first.
- **Looking never changes the repository.** It runs the git that is installed (Git for Windows) with commands that only read, and
  without git's optional locks, so not even git's index file is touched (a test checks it byte for byte). With no git installed
  nothing is shown and nothing asks for it; a repository git does not trust (a share owned by another user) says so in its tooltip.
- Read on a thread, kept a few seconds per repository, asked again on a refresh and by auto refresh. **Network drives only when
  switched on** (Settings > Git Status on Network Drives), as with thumbnails; never on servers or inside archives.
- **Git tools on the tools bar**: Add a Program suggests what is installed of TortoiseGit (log or commit of this folder), VS Code on
  this folder, GitHub Desktop and Git GUI. Committing and syncing belong there.

## 2026-11-07#06 -- Follow a log, like tail -f, from the viewer's bar

- **Follow is a button on the F3 viewer's bar** for text files, and the **F** key, where before it was only in Settings ("Follow
  the End of the File", still there and in step). The viewer stays open and the new lines of a growing file come in as they are
  written, the end kept in view.
- **Reading further up is not yanked away**: while following, a view scrolled up stays where it is, and the status says how many new
  lines are waiting below; End (Ctrl+End) goes there and follows again, as `less` does with `tail -f`. A file that a logger cuts
  short and starts again is read afresh, as before.

## 2026-11-07#05 -- Parts of Windows on the tools bar

- **Add a Program has a "Windows" group** at the top, for the parts of Windows that are not in the Start menu and whose program names
  nobody remembers: System, Settings, Windows Update, Installed Apps, Network and Internet, Network Connections, Windows Security,
  Firewall, Device Manager, Services, Event Viewer, Disk Management, Computer Management, Task Scheduler, Task Manager, Environment
  Variables, Advanced System Settings, Power Options, Sound, Control Panel and Registry Editor. Pick one and it becomes a button,
  with its arguments filled in (Environment Variables is `rundll32.exe sysdm.cpl,EditEnvironmentVariables`). The search box finds
  them too. A part whose program is not on this computer is left out.
- **Each has its own icon** on the button, also for a Settings page or a console, which Qt would show as a blank page: the icon is
  read from the Windows file that holds it (`devmgr.dll,5` for Device Manager), and the tool keeps it in the settings. Editing a
  tool keeps its icon until its program is changed.

## 2026-11-07#04 -- %APPDATA% and files in the address

- **The address takes Windows variables**: `%APPDATA%\Accipio`, `%LOCALAPPDATA%`, `%USERPROFILE%\Downloads` and the rest go
  where they say (a variable that is not set stays as typed, and a server's address is left alone). Quotes around a pasted path, as
  Explorer's "Copy as path" adds them, are taken off.
- **A file in the address opens it**: `%APPDATA%\Accipio\rules.json` shows the folder with the cursor on `rules.json` and opens
  it in the viewer (F3). Whether it is a file is found out on the listing's thread, so a slow drive still cannot freeze the window.

## 2026-11-07#03 -- Release 0.8 prepared

- `RELEASE` is 0.8 (the owner's number, 2026-11-07) and its notes are in `docs/releases/v0.8.md`: covers for comics, films and
  PDFs, SVG in the viewer, the update framework, the clickable About address, and why the exe is bigger (no UPX).

## 2026-11-07#02 -- No UPX

- **The exe and the installer's program are no longer packed with UPX**, as in the Redactor apps since 2026-10-30: Microsoft
  Defender flags UPX-packed, unsigned programs as malware. 0.7 was still packed (the old release workflow installed UPX), so the next
  release's `dossier.exe` is about 64 MB instead of 54 MB for that reason alone. A test keeps UPX off.

## 2026-11-07#01 -- Updates through the family's update framework

- **Dossier updates the way every Erlbon app now does** (redactor_common 2026-11-07-06, `docs/update-framework.md`). Each release
  carries an `update-manifest.json` naming the exact file, size and checksum for each kind of copy, and each copy says how it was put
  on the PC in an `update-channel` file: the portable `dossier.exe` carries "windows-exe" inside and swaps itself; the installer
  writes "windows-installer" and updates by running the new `dossier-setup.exe`. No file name is guessed any more, and when a copy
  cannot update, Check for Updates says why (with Copy Details) instead of only offering the download page.
- The installer includes the family's shared installer contract: it starts Dossier again after a silent update (`/relaunch=yes`, and
  0.7's `/RESTARTAPP=1`), and waits until a running Dossier has let go of its exe before files are replaced. Dossier's own restart
  entry is gone.
- `dossier --check-update` and `--update` (with `--result-file`) say or do what this copy would with a release, without a window;
  `REDACTOR_CONFIG_DIR` puts `dossier.ini` in another folder. A plain `dossier --version` is unchanged.
- **Releases are made on this PC with `python -m redactor_common.release publish`**, which builds both files (`build_release.bat`),
  publishes a pre-release, checks every file, installs the previous release in a scratch folder and has it update itself to the new
  one, uninstalls it, and only then makes the release the latest. The GitHub release workflow is gone (a tag push would have
  published a second build over the checked one). The release keeps its title ("Dossier 0.8 (build ...)") and its notes file, and a
  RELEASE number already released is still refused (`tools/release_check.py`).
- The file names stay `dossier.exe` and `dossier-setup.exe`, the ones 0.7's updater looks for, so 0.7 copies update to the next
  release as before and are on the framework from then on.

## 2026-11-06#09 -- SVG in the viewer

- **F3 shows an SVG as a picture**, drawn from the vector (`QGraphicsSvgItem`) so it stays sharp at any zoom, and Fit enlarges a
  small one (an icon) to the window, where a photo is still never shown bigger than it is. Turning works as for any picture. "View
  as" offers Text and Hex for its XML. The same view is the glass viewer's.
- An SVG is told by its first element (after an XML declaration, comments or a DOCTYPE) together with an .svg or .svgz name, so an
  .svg that is no drawing opens as text and an XML file holding a drawing stays XML.
- SVGs are among the pictures the wheel steps through, and a small one fills its thumbnail instead of staying icon-sized.

## 2026-11-06#08 -- More covers in the thumbnail view

- **Comics in RAR, 7z and tar** (.cbr, .cb7, .cbt) show their cover, as .cbz did; a .cbr that is really a zip or 7z is read by its
  content. RAR goes through 7-Zip or NanaZip; 7z and tar need nothing. The archive readers are the ones that open archives as folders.
- **The ComicInfo cover:** the page ComicInfo.xml marks `FrontCover` is the thumbnail; without one, the first page by name, as before.
- **Video covers:** the cover attached to an MKV (`cover.*`, `cover_land.*`, `small_cover.*`, else the first attached picture; found
  through the SeekHead, only that picture is read) or stored in an MP4 is the thumbnail, without ffmpeg; a frame through ffmpeg only
  when there is none and ffmpeg is switched on.
- **PDF:** the first page, drawn by Qt's PDF module on white.
- Tests with real files where the tools are there: MKV and MP4 made by ffmpeg, a .cbr made by 7-Zip, a PDF made by Qt.

## 2026-11-06#07 -- The address in Help > About is a link

- The project's GitHub address in Help > About Dossier opens in your browser when clicked, instead of being plain text
  (owner, 6 Nov: every URL in Help/About and such is a clickable link). The text is rich text now, so the message box
  renders the link.

## 2026-11-06#06 -- The copy box: a bar for the file, a bar for the whole job, and Pause (option R, after TeraCopy)

- **This file:** while a big file (over 8 MB) is copied, the box shows a bar for it with its own bytes, speed and time left. Big
  files go one at a time, so it is one file; small files go several at once and get no file bar. A new file measures its speed
  afresh. `ExecOptions.on_file_bytes` reports a big file's own bytes.
- **Whole job:** the bar and line as before, now labelled "Whole job".
- **Pause / Resume** in the box: the same as Tools > Operations > Pause or Resume Operations (Ctrl+Shift+P), and the box follows
  either way. While paused it says "Paused" and shows no speed or time left that is not there.
- `ProgressBox` is now an `OwnedDialog` of its own instead of a `QProgressDialog` (which has room for one bar and one button);
  it still appears only when the work takes a moment, and Esc or the close button cancel as before. Closing it because the work
  is over is not a cancel.

## 2026-11-06#05 -- Big copies to and from SFTP, SCP and FTP servers go on where they stopped

- A big file (64 MB and up) copied to or from an SFTP, SCP or FTP server keeps its part file and note when the connection breaks,
  and the next try (the copy waiting for the network, Continue Unfinished Operations, or simply copying it again) goes on from there,
  as between local disks since 0.6. Before, a server copy always started over.
- A server cannot cut a file, so an upload goes on from the end of the part on the server, after the last 1 MB before it is
  compared with the original; a download into a local part steps back 4 MB and checks, as before. Anything that does not match
  starts over. A cancel still removes the part.
- New file-system calls `can_append` / `open_append` (SFTP: the APPEND open flag; FTP: `APPE`; SCP: the shell appends). WebDAV and
  Google Drive, which share the server class, say no. A copy within one server is left to the server or starts over.
- One resumable routine for every pair (`transfer._copy_resumable`) through the file systems' own calls; the local one was folded in.
  Tests against OpenSSH's sftp-server, a POSIX shell and the test FTP server (which now knows `APPE`).

## 2026-11-06#04 -- A copy cut off halfway is never taken for done when the job continues

- **Found by killing Windows' copy halfway** through a 2 GB file: it reserves the full size at once, so what is left has the right
  size (the end all zeros), but the time it was made, not the source's (a finished copy gets the source's time).
- **Continue Unfinished Operations** now copies such a leftover again without a question: a file at the destination with the
  source's size and a time after the job started (`queue_journal.is_leftover`). Before, size and time within two seconds or exactly
  one hour (the summer-time allowance) counted as done, so a leftover of a file saved just before the copy, or an hour before, would
  have been skipped. `skip_identical` is now `settle_leftovers`; plan entries (`remaining_plan`) do the same.
- Applies when Settings > Copy and Move remembers unfinished operations (opt-in, off by default).

## 2026-11-06#03 -- Each file system says itself whether the system may copy for it

- `FileSystem.system_copy_path(path)`: the real path under which the operating system's own copy may copy a file for this file
  system, or None. Only the local disk says yes, and not when a subclass reads or writes its own way (checked in the local disk's own
  class, so a new subclass is covered without anyone remembering to say so). The window's router asks the file system that holds the
  path. The copy code (`transfer._system_paths`) only asks; it no longer looks for a router or compares functions itself.
- Same behaviour and speed as #02 (timed again: 1,599 files a second; robocopy /MT:8 1,727 in the same round).

## 2026-11-06#02 -- Small files copy twice as fast (the system's copy, straight to the name)

- **Why it was slow** (timed against robocopy, 10,000 files of 2 KB, this laptop's disk): each small file was read and written by
  Python into a `.dossier-part` file, its time set separately, then renamed; the part file and its rename alone cost about a
  quarter of a small file's time.
- **Now** a small new file (under 8 MB) on a local disk is copied by Windows' own copy (`CopyFileExW`, as Explorer uses), straight to
  its name: one call that also keeps the time, the attributes and the tags. Measured: 820 to 1,708 files a second (robocopy: 1,022
  one at a time, 2,094 with /MT:8).
- **Still safe:** the system refuses a name that was taken meanwhile (nothing is ever replaced this way), and a failure, a cancel
  or a Verify that fails removes the file it made. A file that replaces another, a big file, and anything on a server or in an
  archive still go through the part file. Only a power cut in the middle of a small file can leave it short under its name.
- The system copy (small and big files) is used only for a file system that reads and writes the plain local way, looked up
  through the window's router; one that does it its own way keeps its own calls.

## 2026-11-06#01 -- 7z with nothing installed, and NanaZip found

- **The exe opens 7z archives by itself:** py7zr is now built in (it was left out of the exe, so a 7z needed 7-Zip on the computer, and
  the message asked the owner to install a Python package). It is in `requirements.txt`, so the release workflow bundles it.
- **NanaZip is found** (the 7-Zip fork from the Microsoft Store): by its own command names `NanaZipC` and `K7C`, and in the Store's
  alias folder (`%LOCALAPPDATA%\Microsoft\WindowsApps`) when that is not on the PATH. Before, only 7-Zip's names were tried, so
  NanaZip with its `7z` alias switched off was never seen. RAR, ISO, tar and the rest work through it as through 7-Zip.
- The message for an archive nothing can open names 7-Zip and NanaZip; the README says zip and 7z are built in.
- Tests: the two paste-a-picture tests wait for the picture to be written, not only for the file to appear (they failed now and then).
  Measured: py7zr adds 1.9 MB to the one-file exe (+3.1 %, 61.6 to 63.5 MB in the same local build).

## 2026-11-05#20 -- Release 0.7

- `RELEASE = "0.7"`, notes in `docs/releases/v0.7.md`: finish the job (skip what is there and the same), reconnect for SFTP, SCP and FTP, Export Log, Folder Tree, the Share column, and the code review fixes. The first update of an installed copy through its installer.

## 2026-11-05#19 -- Code review fixes before the release

- Reconnect (SFTP, SCP, FTP): a saved login the server refuses is tried once, not once per file, so a server that bans after a few
  refused logins never bans this computer. A server disconnected while a job is reconnecting stays disconnected.
- A reconnect ends the old connection's ssh processes and its shell for commands; nothing is left running. The window and the
  assistant now share one reconnect (`sshlink.reconnect_saved`).
- Skip what is already there and the same: Cancel now stops it, also while it compares contents with Verify on. A file whose time is
  unknown is never taken as the same. The conflict box and this option now agree on what "identical" is (the summer-time hour included).
- Export Log: a move on the same drive is no longer a "big job" by its size (it is a rename).

## 2026-11-05#18 -- Folder tree popup is an owned dialog; test fixes

- Go > Folder Tree... now uses the shared OwnedDialog base like every other window dialog.
- A drive probe that finishes after its window closed is now dropped quietly instead of raising in its thread.
- Tests: the Share column is counted among the later columns; the FTP reconnect test closes its connections.

## 2026-11-05#17 -- Finish the job, Export Log, reconnect, folder tree, Share column (the owner's afternoon decisions)

- **Skip what is already there and the same** (copy plan step 5, "finish the job"): an F5 option that leaves out every file already at the destination with the same size and time (Compare's rule, with the summer-time hour), or with Verify on the same content. A second run after a failed night copy copies only what is missing or changed, with no questions.
- **Tools > Operations > Export Log...** (copy plan step 4, as the owner changed it): after a big job (500 steps, 1 GB or a minute), a Markdown table of every step (path, size, result, retries, seconds) saved where you choose. Nothing is written unless you ask.
- **Reconnect** for SFTP, SCP and FTP: a connection that dies in the middle of a copy is made again from the saved login (a key file, the agent, or a stored password; never a question) and the copy goes on. A lost connection now counts as a network error, so the copy waits and tries the file again; a login that would need a question stops as before.
- **Go > Folder Tree...** (Alt+F10, the popup only): the drive's folders as a tree, opened down to where you are; Enter goes there.
- **The Share column**: each row's part of the folder in percent, filled once Folder Sizes has added up every folder (right-click a column header to show it).
- The owner's decisions on the remaining Later points are in the review documents: saved searches and the Linux package stay Later; Quick View, synchronized browsing, search inside archives, saving the listing, Everything, every key changeable, single or stacked panels, and backup mode are not planned.
- New tests: `tests/test_reconnect.py`, `tests/test_job_log.py`, `tests/test_folder_tree.py`, and Share and finish-the-job tests.

## 2026-11-05#16 -- Network paths work the same on Python 3.10

- **On Python 3.10, going up from another computer's list of shares led to `\` instead of stopping**, so the address bar showed `\ > server > share` and the list of shares had a `..` row. Python before 3.12 reads `\\server` as `\server`. `LocalFileSystem` now treats a computer as the top itself. Found by GitHub's Tests run on 3.10, the oldest Python the README promises.
- **Python 3.10 did not count a share root (`\\nas\Media`) as a full path**, so it could be turned away as "not a full path" by the assistant's settings, saved layouts, the address bar's completion, the Windows right-click menu and drag and drop. One helper, `platform.is_full_path`, now answers the same on every Python, and all 13 places use it.

## 2026-11-05#15 -- Release 0.6

- `RELEASE = "0.6"`, notes in `docs/releases/v0.6.md`; the first release with the installer (`dossier-setup.exe`, one-folder build) beside the one-file `dossier.exe`.
- The README opens with what only Dossier has together (a plan before every change, servers and the tailnet as folders, folder notes, an assistant that only proposes) and "everything built in, no plugins", and describes both downloads.

## 2026-11-05#14 -- The installed Dossier starts in under a second, and updates through its installer

- **The installer ships the one-folder build:** an installed Dossier starts in 0.87 s (median of five, measured with `tools/time_startup.py`); the one-file `dossier.exe` takes 3.38 s, because it unpacks itself into a temporary folder at every start. The one-file exe stays the portable download. `dossier.spec` builds the folder with `DOSSIER_BUILD=folder`; `build_installer.bat` and the release workflow do that before making `dossier-setup.exe`.
- **Check for Updates in an installed copy** (redactor_common 2026-11-05#03): it recognises the install by the uninstaller beside the program, downloads the new `dossier-setup.exe` (checked against GitHub's SHA-256 like every update), closes Dossier and runs the installer silently; the installer replaces the folder and starts Dossier again. A bare copy updates as before, by swapping `dossier.exe`. Tested for real: an installed copy updated itself through the installer and was started again by it.
- Known small leftover: the downloaded `dossier-setup.exe` stays in the temporary folder after an update.

## 2026-11-05#13 -- File names coloured by type; timing tools

- **Names are coloured by type**, as in Just Manager, in four groups: pictures, video and music (teal), archives (coral), documents and code (blue), programs (muted red), each with its own shade for the light and the dark scheme. Hidden and system files are dimmed; a marked file keeps the gold of marks over its type. The extensions are the ones the icons use, so a name's colour and its icon always agree.
- **Settings > Appearance > File Colours...** switches it off, or changes a group's extensions and colours (Back to the Defaults puts them back).
- **Two timing tools** for the comparison review: `tools/time_startup.py` (start of the process to a window you can type in, from the source and for an exe; it runs offscreen with its own settings file) and `tools/time_big_folders.py` (listing, sorting, marking and copying 10,000 and 100,000 files, locally or on the NAS). The window prints `dossier-ready` when `DOSSIER_STARTUP_PROBE` names a folder for its settings.
- New test `tests/test_file_colors.py`.

## 2026-11-05#12 -- Commands on the server: checksums and copies run there when you allow it

- **"Allow commands on this server"** in the server's settings (SFTP and SCP only, off by default). With it on, a checksum of a file on that server is worked out there (`sha256sum`), and a copy from one folder of the server to another runs there (`cp -p`), instead of every byte coming to this computer and, for a copy, going back. Checksums, manifests (also the assistant's `write_manifest` and `compare_with_manifest`) and copies, in the window and in the assistant, all use it.
- **Only Dossier's own commands:** fixed command lines built in `core/remote_commands.py`, every name quoted, never a command line from the assistant or anyone else. The copy goes to a part file that takes its name at the end, as every copy does, so nothing is overwritten that the plan did not say.
- **It can only make things faster:** with the switch off, no shell for the account, or the command missing or failing, the work goes the ordinary way over SFTP. For an SFTP server Dossier opens a second ssh with a shell for the commands; it closes with the server.
- New test `tests/test_remote_commands.py` (a real shell, including a file name made to try to run a command).

## 2026-11-05#11 -- The assistant can carry out its own plans when you allow it; decisions of the comparison review

- **Settings > Assistant Access > Let it carry out its own plans without asking** (off by default, only with file changes allowed): `commit_plan` then runs the plan in the assistant's server itself, so a job started from a phone works with the Dossier window closed. The guard rails are in the core (`assistant/planning.py`): the plan is made again at that moment and every path checked against the listed folders again; a file in the way is never overwritten (that step is left out and reported); a delete that cannot go to a recycle bin (a server, network drive, USB stick, or asked as permanent) still goes to the window for your Run; a read-only server stays read-only.
- **Done by the assistant while you were away:** the next time the window runs it lists what the assistant did on its own (from `done-unattended.jsonl` beside the call log), once.
- The window and the server make an assistant's plans with the same code now (`assistant/planning.build_plans`).
- Spec X3 and `docs/assistant.md` say so. Tested with the owner's job: a folder copied to an SFTP folder with no window, then checked with a manifest (every file there, the same checksum).
- **Recorded from the comparison review** (`docs/comparison-review-2026-11-05.md`): no plugin system ever (spec A7 dropped, V9 keeps mapping a type to a program), no translation (C10 not planned), core before new areas, and the README to lead with what is unique at the next release. CLAUDE.md "Decided (2026-11-05)".
- The F5 / F6 code moved out of the main window into `gui/transfer.py` (the window stays under its size limit).
- New test `tests/test_assistant_unattended.py`.

## 2026-11-05#10 -- F4 on files on servers and inside zips

- **F4 on a file on a server, or inside a zip, edits a private copy and writes it back on every save**. The copy is in Dossier's temporary folder; a save uploads it to the server, or puts it into the zip with one rewrite (the old zip to the recycle bin, as for every zip change). The editor program of Settings > Opening Files works too: its saves are noticed and written back.
- **Nothing is overwritten that changed meanwhile:** before writing, the original is looked at again; when its size or time differ from when it was copied, nothing is written and the window says where your version is kept.
- **Only where changes are allowed:** a server whose read-only switch is on is never written to (F4 says so), and only zip and zip-based archives can be changed; a 7z or RAR says why not.
- **Mark by Pattern** with an empty name and no other test does nothing, as before (an empty name with a size, date or attribute test marks every name that passes it).
- New test `tests/test_review_remote_edit.py`; the tests of the zip view, the Help menu and the pattern box follow.

## 2026-11-05#09 -- F5 and F6 to any folder, copy as a new name, and copy options

- **The F5 / F6 box has an editable destination**, the other panel's folder to start with, with folder completion. A name like `backup` (or `backup\`) is a folder inside the other panel's folder and is made when it is missing; a full path works too. For one item, a path that is not a folder is its new name: F5 with `report-old.pdf` copies as, F6 moves as. Several items into a path that is a file are refused. A copy into the folder it comes from is a duplicate beside it (`a (2).txt`).
- **Copy options** in the same box: Only files named (`*.jpg;*.png !thumb*`, as Mark by Pattern; folders only when something in them is copied), Put every file straight into the destination (flatten), and Replace only with a newer file (an existing newer file is left, an older one replaced). Verify is in the box as before.
- The box now comes before the conflict question, so a changed destination is planned once and its conflicts asked about once. A drop with Settings > Copy and Move > ask on drop gets the same box.
- New test `tests/test_review_transfer.py`.

## 2026-11-05#08 -- Many archives at once, tags in batch rename, text diff, nested folders, hidden files, tabs, sort keys, Ctrl+K

- **Unpack and Convert work on all marked archives**. Alt+F9 with several marked asks once: each into a folder of its own name beside it (no `x\x` when the archive already holds that one folder), or all into this panel's folder; one plan, so conflicts are asked about once. Convert Archive to Zip converts each, and names the ones it left out (zips, other files).
- **Batch rename can use tags**: `%artist%`, `%album%`, `%title%`, `%track%`, `%tagyear%`, `%series%`, `%number%` and `%taken%` (a photo's EXIF date). They are read on a thread before the dialog opens, only when music, comic, video or photo files are marked; a file without the tag leaves it empty, and a `/` in a tag never makes a folder.
- **Compare Two Files shows text side by side**: two text files that differ (up to 4 MB) open in a window with the changed lines tinted and a Next Difference button. Binary files keep the byte answer.
- **F7 makes nested folders**: `a\b\c` makes the missing ones, one Ctrl+Z takes them away again (innermost first). The same inside a zip.
- **View > Show Hidden and System Files** (Ctrl+H): on by default; off leaves them out of both panels (dot names on Linux), and the panel's count says how many are not shown.
- **Tabs**: right-click a tab for Duplicate Tab, Open in the Other Panel, Lock Tab (a folder opened in a locked tab opens in a new tab; the tab shows a lock), Close Tab, Close Other Tabs, Close Tabs to the Right and Reopen Closed Tab. Go > Tabs > Reopen Closed Tab brings back the last closed tab of the panel, on the item it stood on (the last 20, this session).
- **Ctrl+F3 to Ctrl+F6 sort** by name, type, date and size, as in Total Commander and Far; again reverses. They are in the function-key table and can be changed in Settings > Function Keys. **The bar shows the Ctrl row only when Ctrl is held alone for 0.4 s**, so a quick Ctrl+C or Ctrl+V never makes it flicker (it used to stay put because the Ctrl row was empty).
- **Command palette**: Help > Command Palette... (Ctrl+K), the redactor_common one: type a few letters of any command and press Enter.
- New test `tests/test_review_medium.py`.

## 2026-11-05#07 -- An editor of your choice, Open With, marking by size and date, Search skips folders

- **F4 can open another editor**: Settings > Opening Files > Edit (F4) in Another Program... picks a program (VS Code, Notepad++); F4 then starts it with the file, as a tools-bar tool is started. Edit (F4) in Dossier's Notepad goes back. A file too large for the notepad now says where to choose a program.
- **Open With** in the right-click menu: the tools bar's programs (its folders as submenus), run on what was clicked, then Choose Another Program... (the Windows chooser, for one file on this computer).
- **Mark by Pattern can test size, date and attributes**: the Ctrl+F box has the Search dialog's At least / At most, changed on or after / before, and Hidden, Read-only, System, Archive. An empty name marks every name that passes the rest ("everything over 1 GB"). It reads only the listing the panel holds.
- **Search skips folders**: a Skip folders field (`node_modules;.git;build*`; a plain name must be the whole name, `*` and `?` make a pattern), kept between sessions, with a Programmer's List button. Skipped folders are neither searched nor listed. The Search dialog can also ask for attributes. `dossier find --skip` and the assistant's `search` (`skip_folders`) have it too.
- One test for both: `core.search.fits` (size, date, attributes) is used by Search and by Mark; `core.search.skip_test` by Search, the command line and the assistant.
- New test `tests/test_review_medium_pairs.py`.

## 2026-11-05#06 -- The small gaps from the functionality review

From `docs/functionality-review-2026-11-05.md`, the owner's Yes list.
- **F4 says the right reason**: a file on a server is "on a server" (copy it to this computer, edit it, copy it back), not "inside an archive".
- **New File opens the new file in the editor**, as Total Commander and Far do. A file made by Paste as New File does not.
- **Rename selects the name without its extension**: F2 on `report.pdf` selects `report`, so typing keeps `.pdf`. A folder's whole name is selected; so is `.gitignore`. The same box inside a zip.
- **The panel says what it holds**: "3 folders, 12 files, 45 MB" beside the free space, with "(12 of 40 shown)" while filtered. Folder sizes count once they are added up.
- **Name and path to the command line**: Ctrl+J puts the name under the cursor into the command line, Ctrl+Shift+J its full path, quoted when it holds a space. Tools > Command Line holds them and the history.
- **Show in Explorer**: File > Show in Explorer selects the item in Explorer (the folder itself on empty space: right-click > Open This Folder in Explorer). Inside an archive it shows the archive. Finder on a Mac, the file manager on Linux.
- **Root of the Drive**: Ctrl+Backspace goes to the top of the drive, share or server (out of an archive too), standing on the folder the way down starts with. Go menu.
- **Space on a folder adds up its size**, so the marked total in the status line is true. Only once per folder and listing.
- **Copy Names as Text and Copy This Folder's Path** beside Copy Paths as Text in the Edit menu.
- The menu rules allow 16 entries a menu (File has 16 now).
- New test `tests/test_review_small.py`.

## 2026-11-05#05 -- A Windows installer

- **`dossier-setup.exe`** (Inno Setup 6, `installer/dossier.iss`) installs Dossier for the current user in `%LOCALAPPDATA%\Programs\Dossier`, with no administrator rights, a Start menu entry, an optional desktop shortcut, optional `dossier` on PATH for the command line, and an uninstaller. It installs per user only, because Help > Check for Updates swaps `dossier.exe` in place and could not do that under Program Files. Settings stay in AppData, so uninstalling keeps them.
- **Silent install:** `dossier-setup.exe /VERYSILENT /SUPPRESSMSGBOXES` (add `/TASKS="desktopicon,addtopath"` for the extras); silent uninstall with `unins000.exe /VERYSILENT`.
- **Releases** publish the installer beside `dossier.exe`. The updater still downloads only `dossier.exe`, so an installed copy and a bare copy update the same way. Local build: `build_exe.bat`, then `build_installer.bat`.
- New test `tests/test_installer.py`: per user, the AppId kept, the installer never named like the update asset, both files published.

## 2026-11-05#04 -- The assistant: copy what is missing to the same places, SFTP and SCP folders as allowed folders, pages, and a tool list that follows the switch

- **`plan_copy_paths`** (`core/ops.plan_copy_paths`): copies files named by their paths below one folder to the same places below another, making only the folders that are missing, for what a comparison found on one side only, scattered over many folders. The paths come from the call or from a report (`from_report`, with `statuses`). The window checks every path again (no `..`, no drive, nothing absolute) and asks first, as for every change.
- **Server folders as allowed folders:** Settings > Assistant Access has *Add the Panels' Folders*, which also adds a folder a panel shows on an SFTP or SCP server. Saving gives the assistant's server that saved connection (no secrets) and the window's SSH folder. The server connects by itself and never asks: the host key must already be approved in the window, and the login is a key file, an SSH agent or a password kept in the system's password store. The read-only switch of the connection is kept. Server paths are checked by their text (`..` refused); `read_text` and `read_metadata` stay on this computer's files.
- **Pages:** `list_folder` and `search` take an `offset`.
- **The tool list follows the changes switch:** with file changes off, the `plan_*` tools and `commit_plan` are not offered at all; when the switch changes, the server tells the assistant's program (`notifications/tools/list_changed`).
- **The window says when its plan differs from the preview:** the request carries the steps and bytes the assistant was shown, and the question says so when the folders changed in between.

## 2026-11-05#03 -- The assistant: manifests, comparisons in pages, long calls as jobs, and a long approved copy no longer reported as "nothing was changed"

- **Manifests** (`core/manifest.py`, tools `write_manifest` and `compare_with_manifest`): every file below a folder with its size, time and SHA-256, as a CSV in Dossier's own `reports` folder (never in the owner's folders, so no permission to change files is needed). Compared with a folder or a second manifest by path and checksum: only on one side, different, and one-sided files whose content is on the other side under another name (renamed or moved). Times are not trusted. A CSV with the columns RelPath, Length, LastWriteUtc and SHA256 made another way (backslashes and `ERROR:` rows included) is read too. For copies on two computers with no network between them.
- **`compare_folders` for big trees:** pages (`offset`, `limit`, `status`) instead of the first 500 rows only, counts by status, `report` writes every row to a CSV, and `tolerance_seconds` and `ignore_hour` (summer time on copied files, on by default as in the window) are now the assistant's to set.
- **Long calls are jobs** (`assistant/jobs.py`, tools `get_job`, `cancel_job`, `list_jobs`): comparing, hashing and committing wait up to `wait_seconds` (20) and then return a `job_id` with progress, so the server keeps answering while one runs, and a cancel stops it.
- **Fix: an approved change that runs longer than three minutes** was answered "the owner did not answer in time; nothing was changed" while it was still running, and the window's later answer was lost. The window now claims the request when the owner presses Run (`bridge.claim`, one rename, so the window and a server that gives up at the same moment cannot both win); the server then follows the change for as long as it takes. Pressing Run after the server gave up does nothing and says so.

## 2026-11-05#02 -- Copies wait for the network, continue a big file where it stopped, and give folders their times (docs/copy-robustness-plan.md, steps 1 to 3)

- **Waiting for the network** (`ops.is_network_error`, `ExecOptions.network_retries` and `network_wait`): a dropped SMB session, a timeout, an unreachable host or a reset connection is no longer a failed file at once. The copy waits 5, 10, 20, then 30 seconds between tries, 20 tries by default (about nine minutes, robocopy's /R and /W), and the progress box says it is waiting. Locked files keep their own short retries. When the network stays away through every try, the files after it fail at once instead of each waiting nine minutes again; the next file that works ends that. A pause or cancel still stops a wait at once. Settings > Copy and Move has the two numbers.
- **A big file continues where it stopped** (`transfer.copy_file`, 64 MB and up, between two paths of this computer, network drives included): a copy that breaks off keeps its `name.dossier-part` and a small note beside it (`.dossier-part.json`: the original's path, size and time). The next try, a retry, a restart or a second run, goes back 4 MB, checks the 1 MB before that against the original, and goes on from there. A changed original, a missing note or a part that does not match starts over. A cancel still removes everything.
- **Folder times** (`ExecOptions.folder_times`, on by default, robocopy's /DCOPY:T): the folders a copy makes get the modified times of the folders they copy, set at the end, deepest first.

## 2026-11-05#01 -- The menus restructured after the menu review of 2026-11-05

The menus had drifted since the layout of 2026-10-21: Tools grew from 12 to 23 entries, quarantine was in four menus, the right-click menu spelled commands differently and showed some keys wrong. Every key stays as it was.
- **File** (was Files) starts with Open (Enter), and has Change Dates and Attributes and New Link (from Tools), in groups.
- **Edit:** Copy, Cut, Paste, Paste as New File..., Copy Paths as Text, the same words as the right-click menu.
- **Mark** says mark throughout: Mark All, Unmark All, Invert Marks, Saved Marks (Save Marks As...).
- **View:** Columns... (from Settings > Appearance > Columns; Back to the Default Columns is a button in the dialog), All Files Below This Folder (from Go), Folder Notes as a submenu with Edit Folder Note (from Tools), Sort By (was Arrange By). Thumbnail Size is greyed while the panel shows Details. Bar Positions names each bar in its entries and lost its stray separator and grey hint (now a tooltip).
- **Go:** Open Cursor Folder in the Other Panel and Same Folder in the Other Panel (clearer names), Tabs (from View), and Drives of Left Panel / Drives of Right Panel (Alt+F1, Alt+F2; they were in no menu).
- **Tools** has 13 entries instead of 23: Compare, Batch Rename, Archives, Checksums and Quarantine are submenus. Quarantine holds Move to Quarantine, Put Back and Show the Quarantine Folder (from Go).
- **Network:** Add Server..., Disconnect This Panel's Server, Client for NFS (was Network Drives), and, while sharing is allowed, Share This Folder... and Shared Folders of a Computer... (asks a name and lists its shares).
- **Settings:** Drives and Sharing holds Remember Drives, Forget Remembered Drives and Allow Sharing Folders (were two thin submenus); Quarantine... sits with Assistant Access. Explanations are tooltips, not greyed lines.
- **The right-click menu takes label and keys from the menu bar,** so its hints are right: Change Dates (Shift+F2), New Link (Shift+F3), Move to Quarantine (Shift+F7) and Terminal Here (F12) showed none or too few, and a key changed in Settings > Function Keys now shows there too.
- **The update dialog** of the daily check says the switch is in the Help menu (it said Preferences). redactor_common 2026-11-05#02.
- New test `tests/test_menu_rules.py` keeps the menus from drifting again; CLAUDE.md "Menus" says which question each menu answers.

## 2026-11-04#10 -- Tags, ComicInfo and zips are written by the writer the Redactor apps use (review section 6)

Shared part: redactor_common 2026-11-04#02 (`core/zip_rewrite.py`, `core/comicinfo_write.py`, `core/audio_write.py`). Dossier, cbzredactor and mp3redactor now write the same file the same way; the build 2026-11-04#08 fixes (control characters refused, the new ComicInfo.xml checked before the swap, legacy entry names kept, values stripped, ID3 v2.3 kept) are part of the shared writer.
- **ComicInfo.xml is written as cbzredactor writes it:** the xsi and xsd namespaces declared (its other root attributes kept), every element in the schema's order, empty elements dropped, PageCount set to the number of pages in the archive, and a ComicInfo.xml found in a subfolder moved to the top of the archive (readers look for it there). It stays deflated.
- **Changing a zip keeps more:** each entry's extra fields and internal attributes are kept (they were dropped), and names that differ only in letter case (`Page.jpg`, `page.jpg`, found in real cbz files) are allowed. An entry name an old packer stored as UTF-8 without saying so is now read and written back as the UTF-8 name it is; any other old encoding is still kept byte for byte.
- **Audio tags:** a field that holds several values (artist, album artist, genre, composer) is shown joined with "; " and written back as separate values. The new copy reads back before it replaces the file, as before; a symlinked file stays a link (the file it points to is changed).
- New test `tests/test_shared_writers.py`: fails if anything in Dossier writes a zip, ComicInfo.xml or mutagen tags outside the shared writer.

## 2026-11-04#09 -- Clean-up and docs from the code review of 2026-11-04 (K1, K2, K5, K6, docs)

Nothing changes in what the program does.
- The core asks `core/platform.py` whether it runs on Windows, Linux or a Mac, as the project rule says. Sixteen modules tested `sys.platform` or `os.name` themselves. Starting a program without a console window is one function, `platform.no_window_flags()`, instead of eight copies.
- **Removed:** twelve functions nothing called, and the command line's own copy of the folders-first sort. The cover reader's own natural sort is replaced by the one in `core/vfs.py`.
- **The README now mentions** Google Drive, sharing (experimental), Health checks, tag writing and the glass viewer, and says how a release is tagged now.
- **CLAUDE.md "State"** says what is built, not "no GUI yet".
- **Brought up to date:** the spec, the tags and checkers plans, `docs/cli.md` (`dossier mcp`, and `--delete-junk` deletes junk only) and the review of 2026-10-20.

## 2026-11-04#08 -- Tag writer fixes from the code review of 2026-11-04 (D6, D7, C1 to C4)

- **A value with a control character can no longer break a comic.** A character such as a vertical tab went into ComicInfo.xml as it was. XML cannot hold it, so the comic was replaced by one whose ComicInfo nobody could read, and the check that noticed came after the old comic was already in the recycle bin. Such a value is now refused in the plan; Summary may still hold line breaks and tabs. The new ComicInfo.xml is also checked before the archive is rewritten, so a failure leaves the comic as it was.
- **Rewriting a zip keeps the names old packers wrote.** Some store UTF-8 or Shift-JIS names without saying so. Writing them back garbled them for good (`Märchen.jpg` became `M├ñrchen.jpg`), in every zip edit: tags, Pack, Move into Zip, epub and docx. The name's bytes are now copied exactly.
- **Values are taken as they will read back:** without spaces around them, and with plain line breaks. `dossier tag --set "Series= X"` used to write the file and then report that it did not read back.
- **A superscript digit in Year, Month or Day** is refused as "must be a whole number"; it used to crash the plan.
- **An error from the tag library fails only that file;** the rest of the batch goes on, and the file is as it was.
- **An mp3 with ID3 version 2.3 stays 2.3,** as in mp3redactor. Before, it was always saved as 2.4, which some car stereos and older players do not read.

## 2026-11-04#07 -- Security and Health fixes from the code review of 2026-11-04

Security (S2, S6, S8, S9, S10):
- **The assistant can no longer make Windows log in to a host it names.** Resolving a path such as `\\host\share`, even one that is then refused, logged in to that host with your Windows sign-in, which sends an NTLM hash there. A path outside your listed folders is now refused by its name, before anything is opened.
- **A saved server's user name can no longer run a program through ssh.** A user name like `-oProxyCommand=...` was read by ssh as one of its options. A user or host name starting with a dash is refused when it is saved and when it is used, and every ssh command line now ends its options before the server's name.
- **The Subsonic login no longer shows in error messages.** A failed download named the whole request, token and salt included, and those can be replayed to log in.
- **FTPS with an approved certificate checks it on every connection.** A file transfer that made a fresh TLS handshake accepted any certificate.
- **Deleting marks that an assistant set says so in the question** ("An assistant marked these, not you"), until you change the marks yourself. An assistant may change the selection without the file-changes switch, so a later F8 could delete what it chose.

Health (C5, C6, D17):
- **`dossier check --deep` no longer stops at a zip it cannot unpack.** That covers Deflate64 (Windows makes it for big files) and zips with a password. Such a zip is now a note, "could not be checked", with no fix offered.
- **`--fix --delete-junk` deletes junk files only.** Before, it also deleted empty folders and dead links.
- **A link to a drive or share that is not there now** (an unplugged disk, a NAS that is off) is a note, not a dead link offered for deletion.
- **Empty marker files are not reported:** `py.typed`, `.nojekyll`, `_SUCCESS`, `*.lock`, `.npmignore` and `.dockerignore`.

## 2026-11-04#06 -- More freeze fixes from the code review of 2026-11-04 (F3, F7, part of F11)

- **Disconnecting from a server that stopped answering no longer freezes the window.** This covers Home > Disconnect, removing a server and closing the window. A request stuck on a dead server held its connection for up to a minute, and disconnecting waited for it. Now the connection is forgotten at once and closed on a thread of its own. When the window closes, the ssh processes are ended straight away. An SFTP or SCP connection is also closed in a better order: ssh gets three seconds after its input ends, then it is stopped.
- **F3, F4 and Enter read the file on a thread**, then open it:
  - F3: whether each marked item is a file, and, for a picture, the list of the pictures in its folder (which on a big share folder took seconds);
  - F4: the file itself, up to 10 MB;
  - Enter: the first bytes, which decide between the viewer and the Windows program;
  - opening a file from a server or an archive: its size.
- **Dragging a picture over a panel** no longer decodes it on every mouse move; it is decoded once, at the drop.
- **Still on the window's thread:** the viewer reading its first page and a Markdown file; saving in the notepad; a drag from a server or an archive out to Explorer, which copies the file (up to 64 MB) when Explorer asks for it at the drop.

## 2026-11-04#05 -- Steadier tests (code review 2026-11-04)

- **The first look for Tailnet devices** is started by a timer that belongs to the window, so it can never fire after the window is gone. This is the only change to the program itself.
- **Tests read a panel only once its folder has been listed.** In a test the panel now waits up to 10 seconds for a folder before it goes "pending"; in the program it is 0.15 seconds. On a busy machine a listing took longer than 0.15 seconds now and then, the test read the old rows, and about one full run in four failed. The tests of slow folders keep the real 0.15 seconds (`short_nav_budget`).
- **An exception in a Qt callback fails the test it happened in.** Before, PyQt ended the whole run without a trace (exit 0xC0000409).
- **Tests that answer a real dialog** wait for it with a timer owned by the window (`tests/helpers.when_modal`). If the dialog never opens, the timer goes with the window, instead of firing in some later test.
- **Fixed waits replaced by waiting for what is awaited:** the picture viewer's picture and fade, and the Markdown preview. Clock limits now allow for a slow machine: the burst of auto refreshes, the parallel copy speed, the length of the measured stall, and the slow folder.
- Every test runs offscreen, also a single file run alone (before, it depended on which test was collected first). `wait_planned` fails at its own timeout instead of returning quietly.
- The shell-menu test sends Escape only to a menu of its own process, never to a menu you have open in another program.

## 2026-11-04#04 -- Freeze fixes from the code review of 2026-11-04

Fixes for the freeze findings F1, F2, F4, F5, F6, F8 and F10 in `docs/code-review-2026-11-04.md`.

- **Choosing Overwrite for many conflicts no longer freezes the window.** Each choice in the conflict dialog used to look up the drive of every file to be replaced, so 250 conflicts took 20 seconds and 500 took a minute. The count of files that will be gone for good is now made once, one lookup per folder. That warning now comes first in the list, so it can no longer be cut off below other warnings.
- **Closing the window never hangs on a stuck copy.** It waits at most 5 seconds for a cancelled copy to stop. With Ask When a File Cannot Be Copied on, a copy that failed while the window was closing used to ask the closing window and wait for an answer, while the window waited for the copy: neither ended. Now the copy just stops.
- **These no longer look at the disk on the window's thread:** the plans for Delete, Delete Permanently, Rename, Batch Rename and Synchronize; Undo; and New Folder. On a slow NAS or a hung server each could freeze the window for seconds, or a minute.
- **Enter on an archive** (and Ctrl+PageDown) reads the file on a thread to see whether it opens as a folder.
- Tests: `tests/test_window_thread_io.py` checks that each of these runs off the window's thread. A test that guessed a job had started after 0.1 seconds now waits for it.

## 2026-11-04#03 -- Sharing folders is experimental and off by default

- **Settings > Network Sharing > Allow Sharing Folders (Experimental)**, off by default. Making, changing and stopping a share changes Windows' settings as administrator and can open a disk to the network, and the real elevated flow has not been tried end to end yet. So until you switch it on:
  - the right-click menu has no Share... or Share This Folder...;
  - in Properties > Sharing the shares are listed, but Add..., Change... and Stop Sharing are greyed out, with a line saying where the switch is.
- **Everything that only reads keeps working with the switch off:** the share mark on icons, the Shared as column, Shared as X... (opens the list), Copy Share Address, and another computer's shared folders (`\\machine`, Show Shared Folders on tailnet devices).
- Shares that already exist are never touched by the switch.

## 2026-11-04#02 -- Sharing fixes from the code review of 2026-11-04

Fixes for the sharing findings S1, S3, S4, S5, S7 and S11 in `docs/code-review-2026-11-04.md`.

- **A folder name can no longer add a command to the administrator PowerShell.** PowerShell ends a quoted text at curly quotes (’ ‘ ‚ ‛) as well as at the straight one, and only the straight one was escaped. So a folder from a download or a stick, named with a curly quote and a command after it, would have run that command with administrator rights once you approved the prompt for Share... All four quote characters are now doubled, as PowerShell's own escaping does. The same fix applies to Enter on a `.ps1` script. A test parses the script with PowerShell's own parser and checks that no extra command appears.
- **Renaming a share keeps its deny entries.** Windows cannot rename a share, so a new one is made and the old one removed. The new one had only the allow entries, so someone denied the old share could use the new one. The new share is now made with the deny entries in the same step.
- **The administrator PowerShell is started by its full path** (`%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe`), never by name, so a `powershell.exe` lying in the folder Dossier was started from is never run.
- **A change that takes Windows more than two minutes is no longer reported as failed.** It is reported as not finished yet, with a word to look at Properties > Sharing before trying again.
- **Sharing a whole drive says who it is shared with:** Everyone on the network, read only, until you change it. For the drive Windows runs from, it says that others could read your user folders and settings. Giving Everyone change or full rights on a whole drive asks once more.
- **Linux: Everyone no longer means anyone without a password.** Shares were made with Samba's `guest_ok=y` whenever Everyone was chosen, which lets anyone in without signing in. Now it is always `guest_ok=n`: Everyone means anyone with a Samba login, as on Windows, and the dialog says so.

## 2026-11-04#01 -- Data-loss fixes from the code review of 2026-11-04

Fixes for the data-loss findings D1, D2, D3, D4, D5, D8, D9, D10 and D15 in `docs/code-review-2026-11-04.md`, each with a test that fails on the old code.

- **A link moved to another drive no longer empties what it points at.** Moving a junction or a folder symlink to another drive copied the target's files and then deleted them, leaving the target folder empty. It is now refused ("make a new link there instead"); on the same drive a link is still moved by renaming it. On Linux, a link counts as being on its own drive, not on its target's.
- **A folder or file reached by two names is never copied onto itself and then deleted.** Example: a folder on a mapped drive letter and the network path behind it, a subst drive, or a junction on the way. Moving such a folder "to another drive" (the same place by another name) and choosing Overwrite used to remove the only copy. Now the item counts as the same item and cannot be overwritten with itself, and the last step of a move never removes a file that is its own copy.
- **Verify checks the new copy before it replaces anything.** When the read-back failed, the older file had already been sent to the recycle bin (or deleted, on a network drive) and the bad copy was then removed too, leaving nothing. Now the copy is read back while it is still the `.dossier-part` file; a bad one is removed and the older file stays where it was.
- **A move to another drive keeps the original until the copy is safe.** With Verify on, a moved file is read back before its original goes (before, only copies were verified). On a USB stick or a network drive, each moved file, and every file of a moved folder, is written through to the device before any original is removed. Before, the originals went while the copies could still be in the cache, so a pulled stick or a power cut lost both.
- **USB sticks have no recycle bin, and the confirmation now says so.** On Windows, deleting on a removable drive, or overwriting there, is permanent, as on a network drive: the plan, the delete confirmation ("Delete from a Network Drive or USB Stick"), zip editing and tag writing all say so and delete knowingly. Before, they said "recycle bin" and Windows deleted the items for good without a word.
- **The recycle bin uses Windows' modern interface** (pywin32 is now a requirement on Windows). The old one deletes for good, silently, any item it cannot recycle (too big, the bin switched off); the modern one refuses such an item, and the delete reports a failure instead.
- **Move into Zip says when the originals are deleted for good** (from a network drive or a USB stick), not "go to the recycle bin".
- **Health no longer offers to delete `desktop.ini`**, or a folder that holds only `desktop.ini`. That file gives Music, Videos, Startup and other shell folders their names and icons. Empty folders inside `.git`, `.svn`, `.hg` and `.bzr` are no longer reported: git needs `refs/heads` even when it is empty.
- **Health's Fix always shows the plan first when it deletes** (junk, empty folders, dead links), so the warning that a network drive has no recycle bin is seen before anything goes. Rename and quarantine fixes still run straight away.
- **New Folder, New File, Paste as New File and New Link wait for the panel's folder.** While a panel was still opening its first folder (a remembered folder on a dead share at startup), or when that folder never answered, these made the new item in the program's own working folder. Now they say the panel is still opening, or has no folder yet.

## 2026-11-03#04 -- Enter runs scripts

- **Enter (or a double-click) on a script runs it**: `.bat`, `.cmd`, `.ps1` and `.py` on Windows (`.sh` and `.py` elsewhere). Before, a script counted as text and opened in the viewer. Ctrl+Enter now shows it in the viewer; F3 views and F4 edits as before.
- A script runs in its own console window with **its own folder as the working folder**, so a batch file with relative paths works as when it is double-clicked in Explorer, also in a folder called something like `a & b (1)`. A PowerShell script starts the way Explorer's Run with PowerShell does it (execution policy Bypass for that one process unless the machine demands AllSigned; no setting is changed). A `.py` goes to the program Windows has for it.
- **Settings > Opening Files > Run Scripts on Enter** (on by default) switches it off for those who would rather look first: then Enter shows a script and Ctrl+Enter runs it. With "Everything in the viewer" chosen, scripts are shown too.

## 2026-11-03#03 -- Copy and move progress on the taskbar button

- **Dossier's taskbar button shows the operation queue** (Windows): the bar under the button fills as a copy or move runs, moves back and forth while a plan is being worked out, turns yellow while the queue is paused, and turns red while Dossier asks about a file it could not copy and while the report of a failed operation is open. It clears when the queue is empty. Windows 11 draws the fill in the accent colour, Windows 10 in green. Each window shows its own queue.
- Linux shows nothing on the launcher yet (the Unity launcher's progress needs a desktop entry, which the Linux build does not have).

## 2026-11-03#02 -- Another computer's shared folders, also over the tailnet

- **A computer opens as the list of its shared folders:** type `\\machine` or `\\100.x.y.z` in the address bar (or go up from one of its shares) and its shares are listed as folders, as in Explorer. Hidden shares (ending in $) are left out. The address bar now shows the computer above the share (`\\nas` > `Media` > ...), and each part can be clicked.
- **Tailnet devices on the Home page** have **Show Shared Folders** (and in a New Tab) on their right-click menu: the device's shares by its Tailscale address.
- **A share in such a list** has its own short right-click menu: Open, Open in a New Tab, Open in the Other Panel, **Save on the Home Page** (under Network drives), **Mount on a Drive Letter**, Copy the Path as Text. Empty space has Refresh and **Save This Computer on the Home Page**. A share itself cannot be deleted, moved or renamed from the list; the files inside it can, as in any network folder.
- When the computer wants a login before it shows its shares, Windows' own sign-in box is shown (for its IPC$), as for a share. When it does not answer, the message says so and why that often is: Windows marks a Tailscale or new network as Public and blocks file sharing there, which is set on that computer (Dossier never changes it).
- Listing a computer's shares is built for Windows; elsewhere a share opens by its full path as before.

## 2026-11-03#01 -- Share folders and drives on the network

- **Right-click > Share...** on a folder, a drive on the Home page (or a place or pin there), or empty space (Share This Folder...) shares it over SMB. The Share dialog asks for the share name (the folder's name, or the drive's label; a name in use is refused), and who may use it: one line per person or group, each with Read only, Read and change or Full control. The Who list offers Everyone on the network, Only me, the user accounts of this computer, and any user or group you type. A mistyped name is refused before anything is asked of Windows.
- **Sharing a whole drive** first says that everything on it is shared, and needs a confirm.
- **The addresses** others type are shown with a Copy button each: by the computer's name, by its Tailscale address when it is on a tailnet, and by each local network address (only adapters with a gateway, so the virtual ones of Hyper-V and WSL are left out).
- **Properties > Sharing** (new tab, for one folder or drive) lists every share of it with who may use it, and has Add..., Change... and Stop Sharing (after a confirm). On a shared folder the right-click menu says **Shared as Comics...** and opens that tab, and has **Copy Share Address** with every address of every share of it.
- **Shared folders and drives get a small share mark** on their icon, and the new **Shared as** column (off until you switch it on in the column chooser) names their shares and sorts the shared ones first.
- Each change is one administrator prompt (UAC) on Windows; Dossier itself still never runs as administrator. A refused prompt changes nothing and says so. "Everyone" is written and read by its SID, so it works on a Windows in any language. Deny entries made elsewhere are kept. The folder's own file permissions still apply, as with Explorer's Advanced Sharing. On Linux, Samba's usershares are used (no root needed when the system allows them).
- **Properties of a whole drive** shows used and free space instead of adding up every folder on the drive.

## 2026-11-02#04 -- The arrow keys step through pictures in F3 too

- **The F3 viewer steps through pictures with the keys**, as the glass viewer already did: Right, Page Down and Space go to the next picture, Left, Page Up and Backspace to the previous. A zoomed picture that is bigger than the window scrolls with them first; `0` fits it again. Before, only the wheel, Ctrl+Page Down/Up and the buttons stepped, and the arrows did nothing on a fitted picture.
- The keys live in the picture view both viewers share, and the pictures of a folder are found by one function (`viewmodes.pictures_around`) for F3, the glass viewer and `dossier view`, with a test that keeps it that way.

## 2026-11-02#03 -- Dossier updates itself

- **Help > Check for Updates...** asks GitHub for the newest release, shows its notes, and offers Update Now: the new `dossier.exe` is downloaded, checked against the size and SHA-256 checksum GitHub lists for it (an unverified file is never used), and put in place of the running one, which is kept as `dossier.exe.old` until the next start deletes it. Restart Now closes the window the normal way and starts the new version; Later starts it next time. Skip This Version stops the offer for that release. From source (or on Linux) the check works and links to the download page instead.
- **Help > Check for Updates Once a Day** is off unless you switch it on (the switch is kept in `dossier_updates.json` beside `dossier.ini`). Nothing is sent except the request itself.
- **Release tags are now the build's tag** (`v2026-11-02-01`), as in the Redactor apps, because the updater compares that tag with the running build. The release keeps its name ("Dossier 0.5") and its notes file (`docs/releases/v0.5.md`). The 0.5 release was moved from `v0.5` to `v2026-11-02-01`; the release workflow refuses a tag that is not the build's and a release number that is already out.
- The shared `redactor_common` package is pinned to `2026-10-25-01`, which has the updater.

## 2026-11-02#02 -- Copy in the viewers

- **The picture viewers copy:** Ctrl+C or the new Copy button in the F3 viewer and in the glass viewer puts the picture on the clipboard as it is shown (turned too) together with its file, so Paint, Word or a chat pastes the picture and a folder (in Dossier or Explorer) pastes the file. The viewer says what was copied; the glass viewer says it in the caption for a moment.
- **The text viewer:** Ctrl+A selects the whole text, and the floating bar has a Copy button in every mode: the selected text, the selected hex bytes (as hex; Ctrl+Shift+C still copies them as text) or the selected Markdown. With nothing selected it says how to select.

## 2026-11-02#01 -- Release 0.5

- **Dossier 0.5** is released from this build: `RELEASE` is `0.5` and the notes are in `docs/releases/v0.5.md` (the glass look, Google Drive, the Health window, metadata writing for mp3 and cbz, and everything else since 0.4).

## 2026-10-29#05 -- Google Drive

- **Google Drive opens like a folder:** add it on the Home page (Type: Google Drive), open it, and your browser shows Google's own sign-in page. Dossier never sees your Google password. It keeps only a sign-in token in the system's password store (switch off "Stay signed in" to be asked every time), so nothing runs in the background and nothing needs to be running to open the drive again: the next time it opens in a moment, with no browser.
- **What you see:** My Drive, plus the folders *Shared with me* and *Shared drives*. Google Docs, Sheets, Slides and Drawings show as .docx, .xlsx, .pptx and .pdf (opening or copying one downloads that export); shortcuts show as what they point to; two files with the same name get (2). Forms and Sites are left out.
- **Reading and writing:** view, copy, move, rename, make folders, upload. Like every server it is read-only until you switch that off for it. Delete goes to Google Drive's bin, never for good.
- **One-time setup:** Google wants the program registered by you. The dialog explains it: a Google Cloud project, the Drive API switched on, an OAuth client ID of type Desktop app, then paste the client ID and secret (the secret goes to the password store, not to the settings).
- **Under the hood:** a general OAuth sign-in (browser, one-time code, PKCE, refresh token) that other drives such as Dropbox can reuse.

## 2026-10-29#04 -- A share that wants a login asks for one

- **A network folder that refuses you (wrong or missing user name and password) now prompts:** Dossier shows Windows' own sign-in dialog for that share, with its "remember my credentials" box, and opens the folder when the login is accepted. Dossier never sees or stores the password. If the login is cancelled the status line says so; if the share still refuses after a login you get the normal "Cannot open" message, not another prompt.

## 2026-10-29#03 -- One floating bar in the notepad and the viewer

- **The notepad (F4) and the viewer (F3) have one bar each, the floating one, and nothing else around the text:** no menu bar, no toolbar, no status line. The bar fades in when the mouse moves and out when it rests.
- **Icons in clusters:** File, Edit, View | Save, Find and replace, Go to line | cursor position and a settings button | Close. In the viewer: the files (previous, next) | Edit in the notepad, Find, Go to | the picture tools (zoom, fit, turn, info) | position and settings | Close. Only the buttons that fit the kind of file are shown.
- **Settings are one menu (the gear):** the notepad has word wrap, spaces and tabs, colouring and language, encoding and line break; the viewer has View as and, for text, the encoding and following a growing file.
- **Menu check:** the notepad's Edit menu now has Cut, Copy, Paste and Select All; View keeps only actions (preview, fold, zoom); the settings left it. Find and replace is one button (the replace field opens in the find bar).
- **Find in the viewer is a strip under the page** that shows when you press Find or Ctrl+F and hides on Esc.
- **Messages float over the text for a few seconds** instead of sitting in a status line. Encoding and size of a file are in the position readout's tooltip.
- The frost now shows in the title bar of these windows (and the find strip); the text itself stays solid.

## 2026-10-29#02 -- One bar in the notepad, and the frost keeps to the colour scheme

- **The notepad has one bar, not two:** the menu bar is gone and **File**, **Edit** and **View** are buttons in the floating bar (their menus open upwards, with the same keys as before).
- **The frosted frame no longer shows a bright patch in the dark scheme** (or a dark one in the light scheme): the picture is held within reach of the scheme's colours, so the menu, bars and status line read the same all round, and the text in the status line stays readable. This applies to the file manager, the notepad and the viewer.

## 2026-10-29#01 -- The notepad and the viewer are frosted, and the notepad has the floating bar

- **The frosted background now covers the notepad (F4) and the text viewer (F3)** as well as the file manager: same setting (Settings > Appearance > Frosted Background...), same picture and strength. Only the frame is frosted (menu bar, bars, status line, title bar); the text itself stays solid, like the file lists.
- **The notepad has the picture viewer's floating bar** over the text, fading in when the mouse moves and out when it rests: Save, Find, Replace, Go to, Wrap and Colour (syntax highlighting) as switches, and Close. The menus keep everything else.
- The F3 viewer keeps its toolbar for text, hex and Markdown (it holds the find box and the encoding choice).

## 2026-10-28#15 -- The notepad (F4) can colour code and fold blocks

- **View > Syntax Highlighting** (off by default, remembered once you turn it on) colours the text by the language of the file and lets blocks fold, with fold arrows in a margin beside the line numbers. 22 languages: Python, JavaScript and TypeScript, JSON, HTML, XML, CSS, YAML, SQL, shell and batch scripts, C and C++, C#, Java, Ruby, Perl, Lua, Markdown, settings files (ini, toml, properties), diff, Makefile, CMake and TeX.
- **The language comes from the file name**; **View > Language** picks another one by hand (or Plain Text) for this window. A file name with no language says so in the status line. Save As to another kind of file changes the language.
- **The colours come from the colour scheme** (light or dark): comments dim and italic, strings, numbers and keywords in the scheme's own colours, on the scheme's paper, so a dark scheme has no white patches.
- **View > Fold All Blocks** and **Unfold All Blocks** (no shortcuts) work when highlighting is on. A text over 1 MB is not coloured, and the status line says so.
- The F3 viewer is unchanged: it stays plain.

## 2026-10-28#14 -- The floating picture bar is 50 % bigger

- **The bar over a picture (glass viewer and F3) has bigger buttons**: glyphs, padding and margins are 50 % larger, in both viewers.

## 2026-10-28#13 -- Frosted background: the slider goes to 95 %

- **The Frosted Background slider now goes up to 95 %** (it stopped at 85 %): more of the screen shows through the frame. Near the top the menus and bars get harder to read, which is the owner's call to make.

## 2026-10-28#12 -- Frosted background: more of the screen shows through by default

- **The default strength is 65 % (was 50 %) and the slider goes to 85 % (was 80 %)**: on a dark screen the frame looked grey, because half of it was the window's own dark colour laid over a dark blur. The title bar's own tint is Windows' and cannot be changed from Dossier.

## 2026-10-28#11 -- Frosted background: the title bar too

- **The title bar is frosted while the frame is frosted** (Windows 11): Dossier asks Windows for its own frosted material on the title bar and the border. It is Windows' look, not our blurred picture, so the two are close but not identical. On Windows 10 the title bar stays plain. The Frosted Background note no longer claims the "title row" was part of the picture.

## 2026-10-28#10 -- Frosted background: an Apply button, and the menu bar is frosted too

- **The Frosted Background dialog has an Apply button**: the effect shows at once with the dialog still open, so the strength can be judged while moving the slider. Cancel after Apply puts it back as it was; OK keeps it.
- **The menu bar now shows the frost.** It painted its own opaque background and hid the frost across the whole top row. The default strength is 50 % (was 40 %).

## 2026-10-28#09 -- A frosted background for the file manager (Settings > Appearance > Frosted Background...)

- **The frame of the window can show a blurred picture of your screen**, so the file manager stands out against it: the menu bar, tools bar, command line, function-key bar, status line and the gaps around the panels. **The file lists, tabs and address bars stay solid**, so names are always easy to read. A slider sets how much of the screen shows through (40 % by default).
- The picture is taken when Dossier opens, or when you turn the setting on (the window hides for a moment so it is not in the picture). It is not live: it is the screen as it was, and it moves with the window like glass over a still desktop. A remote desktop session gets no frost.
- The blur code is now shared with the picture viewer (`frost.py`).

## 2026-10-28#08 -- No old toolbar over a picture; frosted is the default again

- **The F3 viewer shows no top toolbar over a picture.** Its two remaining jobs moved into the floating bar as buttons: **ⓘ** (the file's facts and EXIF, also the I key) and **⋯** (View this file as...: the picture as hex, and so on). Text, hex and Markdown files keep their toolbar, and a picture shown as hex has it back so you can return.
- **Frosted is the default look again** now that its blur is Dossier's own (it worked on your screen); dim and solid are still chosen in Settings > Appearance > Picture Viewer Glass.

## 2026-10-28#07 -- The floating picture bar in the normal viewer, and frosted glass done by Dossier itself

- **F3 on a picture now has the floating bar** from the glass viewer: previous and next (only with several pictures), zoom out and in, fit, 1:1 (every pixel), turn left and right, close. It fades in when the mouse moves over the picture and out when it rests. The old Fit, 100% and Turn buttons are gone from the toolbar (the keys 0, 1, L and R are as before); Info stays. One shared piece of code (`floating_bar.py`) draws it in both viewers, and 1:1 is in the glass viewer's bar too.
- **Frosted glass works on every computer.** Windows' own blur (acrylic) could not be set to a strength and gave a flat grey cloud. Frosted now takes a picture of the screen just before the viewer opens, blurs it itself and lays the dark layer over it. `--blur acrylic` and `--blur plain` still ask Windows for its blur. If the screen cannot be captured, frosted falls back to dim.

## 2026-10-28#06 -- Glass viewer: the sharp "dim" look is now the default

- **`dossier view` now starts in the dim look**, half open (50 % of the desktop shows through, sharp), because Windows' acrylic blur turned the desktop into a flat grey cloud. Frosted is still there with `--glass frosted`; `--glass dim:30` is darker and `dim:70` lets more through.

## 2026-10-28#05 -- Glass viewer: a lighter frosted look, and two ways to try other blurs

- **The frosted look is lighter by default:** more of the desktop shows through (65 % instead of 50 %), and the tint Windows lays over the blur is a nearly clear white instead of grey. Windows' acrylic blur is strong and its radius cannot be set, so the desktop is a soft cloud of colour; the **dim** look (`--glass dim`) is the sharp one.
- **Experimental parameters** for `dossier view`: `--blur plain` (Windows' older, lighter blur-behind instead of acrylic) and `--tint RRGGBB` (the colour over the blur). They are for finding the look that suits; the settings page does not have them yet.

## 2026-10-28#04 -- Fix: the frosted glass viewer was all black

- **The frosted look showed a plain black window.** Windows' blur effect lays a tint colour over the blurred desktop, and with no tint it uses black, which hid the picture's see-through layer completely. The viewer now gives it a nearly clear neutral grey, measured on Windows 11 over a white-and-coloured backdrop: the desktop shows through blurred and darkened, as in the mockup. The dim look was right already. A computer where Windows refuses the blur falls back to dim, as before.

## 2026-10-28#03 -- A stand-alone picture viewer with a see-through glass look

- **`dossier view picture.jpg`** opens only the picture viewer, with no file manager behind it: a frameless window over the screen, the desktop showing through, the picture on top. The other pictures of the folder follow (Right, Page Down, Space and the wheel for the next, Left, Page Up and Backspace for the previous, Home and End, Esc to close); several pictures open just those; a folder opens its first picture. Zoom, fit, turn and every-pixel are the same as in F3. A floating bar (previous, next, zoom, fit, turn, close) fades in when the mouse moves and out when it rests.
- **Three looks, with a fallback:** **frosted** (the default: the desktop blurred under a dark layer, with Windows' own blur effect), **dim** (the dark layer, the desktop sharp) and **solid** (no transparency). A look the computer cannot do falls back one step, frosted to dim to solid; a remote desktop session gets solid.
- **Parameters:** `--glass frosted|dim|solid|0-100|frosted:60` (a number is how much of the desktop shows through; 0 is solid) and `--scheme auto|light|dark` for this run. Without them the saved look is used.
- **In the window:** **Files > View as Glass** opens the picture under the cursor (or the marked pictures) in the same viewer, and **Settings > Appearance > Picture Viewer Glass...** sets the look and how much shows through. "Glass view" can be given a function key in Settings > Function Keys.
- The F3 viewer is unchanged. This is a first version to try the look; the same effect for the whole file manager is planned after it.

## 2026-10-28#02 -- Unpack beside the archive; moved files are not left marked

- **Unpack (Alt+F9) now suggests a folder beside the archive**, named like it, in the folder the archive stands in. It used to suggest the other panel's folder. The question can still be edited to any folder. Pack (Alt+F5) still suggests the other panel.
- **After a cut and paste, or a Move (F6, drag and drop), the moved files are no longer marked.** The marks follow a moved file to its new place (that is what keeps a renamed file marked), so after a move all the files stayed marked in the other folder. They are now unmarked once the move is done; a file that failed to move stays marked for a retry. A rename keeps its marks, as before.

## 2026-10-28#01 -- The Help menu is filled out, with About last

- **Help** now reads: Keyboard Shortcuts (F1), Documentation (Online), What's New (Online), the Slowness Log submenu, and About Dossier last, as in other programs. The two online items open the project page and its changelog in the browser. The Slowness Log, a debugging tool, moved below the help items.

## 2026-10-27#01 -- SSH sessions from the terminal button

- **A terminal on a server's folder is now an SSH session.** With an SFTP or SCP server in the panel, the Terminal button, Ctrl+Shift+T and F12 open a terminal window running `ssh` on that server, in the folder shown (`cd` to it, then the server's own shell for your user as a login shell). Before, they said a terminal only opens on this computer. The same is in **Tools > SSH Terminal Here** (any function key can be given to it in Settings > Function Keys) and in the Terminal button's right-click menu as **Open an SSH Session to This Server**.
- **Same safety as a file connection.** The session uses the system's own `ssh` and Dossier's own known-hosts file only, so a server whose host key you have not approved (connect to it in a panel once and check its key) is refused with a reason, and a changed key stops it. A password is typed by you in the terminal window (ssh asks for it itself) and never passes through Dossier; key files and the ssh-agent log in without one. The key file and port of the saved server are used.
- A folder name cannot become a command: it is passed to the server as one quoted word, and a name with a line break is refused. The administrator terminal stays for this computer only; WebDAV, FTP and the other servers have no shell and still say so.

## 2026-10-26#02 -- Address bar: double-click a folder name to edit, right-click to copy the path

- **Double-click on a part of the path** (a folder name in the address bar) now switches the bar to typing, starting from the path up to that part. Before, only a click in the empty end of the bar did that, so a double-click on the path itself did nothing. The first click still goes to that folder; the release after the double-click is not counted as a second click.
- **Right-click on the address bar** has **Copy Path** (the whole path), **Copy Path up to ...** (when the mouse is over a part other than the last) and **Edit Path**. While you are typing, the text field keeps its own menu (Copy, Paste, Select All).

## 2026-10-26#01 -- Choose your function keys: plain, Shift and Ctrl rows

- **Settings > Function Keys...** lets you choose the command of every key in three rows: plain `F1`..`F12`, `Shift+F1`.. and `Ctrl+F1`... Each key has a drop-down of commands (about 40: copy, move, search, health check, dates, links, compare, quarantine, checksums, terminals, pack and unpack and more), or "(none)". "Restore This Tab" and "Restore All" go back to the built-in choices.
- **The bar follows the keys you hold.** Hold Shift or Ctrl and the buttons change to that row; let go and they change back. A row with no keys in it is never shown, so holding Ctrl for Ctrl+C does not blank the bar.
- **The Shift row has defaults:** F1 Health, F2 Dates, F3 Link, F4 New file, F5 Compare files, F6 Compare folders, F7 Quarantine, F8 Erase (delete permanently), F9 Checksums, F10 Duplicates, F11 Sizes, F12 Admin terminal. The Ctrl row is empty.
- **One key, one command.** Every function key is set on the menu action of its command from this one table, so the menu, the bar and the keyboard cannot disagree; the Keyboard Shortcuts list (F1) shows what is set now. The fixed keys (Alt+F5, Alt+Enter, Delete, Ctrl+Shift+T and so on) are not changed. Only your changes are saved, so a later build can improve a built-in choice you never touched.
- New: **Files > New File...** (Shift+F4) makes an empty text file in the folder of the active panel.

## 2026-10-25#01 -- All twelve function keys do something

- **F1 to F12 are all in use.** The bar had F2 to F8. New: **F1 Keys** (a list of every keyboard shortcut, read from the menus so it is never out of date, with a filter box and sortable columns), **F9 Properties**, **F10 Search**, **F11 Full screen** (F11 again puts the window back, maximized or not) and **F12 Terminal**. The old shortcuts (Alt+Enter, Alt+F7, Ctrl+Shift+T) still work. Pack and Unpack stay on Alt+F5 and Alt+F9.
- **The bar shrinks.** The twelve buttons may be narrower than their names; a button that is too narrow shows only `F5` (its tooltip has the full name), so the window can still be made narrow.
- **Ready for more rows.** The keys are a table per layer (`gui/fkeys.py`); a Shift or Ctrl row is one more entry plus `set_fkey_layer(...)`, and the same buttons show it and run its commands. Nothing but the plain row exists yet.
- New painted icons for help, info and full screen, for icon sets that lack them.

## 2026-10-24#17 -- Fix: dialogs freed the right way (build #16 broke reading a dialog after it closed)

- **Build #16 had a bug.** It freed dialogs with Qt's "delete on close" flag, but `exec()` then deletes the dialog the moment it returns, before the caller can read what the user typed. Dialogs such as Connection, Properties, Dates, Link, Quarantine and Copy Settings, and the message boxes, could fail with "wrapped C/C++ object has been deleted" when OK was pressed. Its tests replaced `exec()` with a stand-in and did not see it.
- **The fix.** `OwnedDialog.exec()` now runs the dialog and then calls `deleteLater()`, which waits until control is back in the caller's own event loop, so the answer can be read and a follow-up dialog (a nested loop) does not delete it early. A dialog shown without `exec()` is deleted when closed. The window's message boxes get the same `deleteLater()`.
- **Tests now use the real `exec()`**, closed by a timer from inside it, and read the answer afterwards; the test fails with the old design and passes with the new one. Six dialog kinds opened 10 times leave no widgets behind.

## 2026-10-24#16 -- Dialogs no longer stay in memory after they are closed

- **A leak is fixed.** Every dialog is made with the window as its parent, and Qt keeps a child alive for as long as its parent lives, so each dialog that had been opened stayed in memory, with all its fields, until the program closed: about 12 to 60 widgets each time, and about half a megabyte for Properties. Opening Properties 30 times left 1,830 widgets and 14 MB behind. A window left open for weeks, with dozens of dialogs a day, would have grown by tens of megabytes. (The soak test did not catch it, since it never opened these dialogs; a check of the Redactor apps did.)
- **One shared base, `OwnedDialog`, deletes a dialog as soon as it is closed** (accepted, rejected or closed), once control is back in the event loop, so what the caller reads from it right after it closes is still there. All 27 dialogs use it, and so do the window's own message and question boxes and the output viewer. A test fails when a new dialog class is made straight from QDialog, and another checks that opening six kinds of dialog again and again leaves no widgets behind; both fail without the fix.
- `tools/soak.py` now opens six dialogs every tenth round: over 1,000 rounds the object count stayed flat (63,620 at the end) and memory moved by 1.2 MB.

## 2026-10-24#15 -- The three small buttons sit closer together

- **The sum, flatten and refresh buttons are one tight group** in the panel's bar: no gap between them and less padding at their sides, so each takes about 23 pixels instead of 34 (the three together about 70 pixels instead of 100). The room goes to the address bar, so a long path collapses into "..." later.

## 2026-10-24#14 -- Auto refresh, with its own switch for network drives, and a Refresh button

- **Settings > Auto Refresh** has two switches. **Drives of This Computer** (on by default): a panel shows a file saved, a download that finished or a folder made by another program without you refreshing. **Network Drives (can be slow)** (off by default): watching a share can be slow and unreliable, so it is separate, and a network folder is never watched unless you turn that on. Both are remembered.
- **Gentle by design.** Only the folder each panel shows is watched (two watches at most, nothing for the Home page, archives, search results or servers). A burst of changes (a download growing, a big copy by another program) is waited out, a panel is refreshed at most every 1.5 seconds, and nothing is refreshed while the panel is loading, an operation is running, a name is being edited, the address is being typed or the quick filter is open: the change is looked at again a moment later, never forgotten. It is the ordinary refresh, so the cursor, the marks and the scroll position stay where they were.
- **A Refresh button** (a circular arrow) sits next to the sum and flatten buttons in each panel's bar and reads that panel's folder again (Ctrl+R refreshes both panels; F5 is still copy).

## 2026-10-24#13 -- Built to stay open for weeks: a soak test and two limits

- **A soak test, `tools/soak.py`,** uses the window hard and watches memory, handles, threads and the number of objects: each round changes both panels' folders and does one more thing (a tab opened and closed, select all, a sort, the view mode, a copy that overwrites and a delete, a Health window opened and closed, a command, an undo, a refresh). Over 2,000 rounds (4,000 folder changes) the object count stayed flat (62,326 from start to end) and memory moved by under 2 MB, with no growth in handles or threads. A window can stay open for weeks.
- **The thumbnail memory is limited in bytes now,** to 96 MB, as well as to 800 pictures. By count alone, 800 huge (256 pixel) thumbnails would have taken about 200 MB; the least recently used pictures go first, and one picture over the limit is still kept.
- **The command line keeps the newest 500 commands** in memory (the history list and Up); before, the list had no limit.
- Already limited, and checked: the undo list (20 actions), the folder-size memory (reset at 200,000 entries), the zip index cache, the saved-in-the-window lists (viewers and editors leave their list when closed), and temporary copies for drags (removed on closing and, after a crash, a day later). The only timers that run all the time do nothing when idle (0.0% CPU measured on the running window).

## 2026-10-24#12 -- The Metadata tab of Properties can be edited (mp3 and cbz)

- **Alt+Enter on an mp3, flac, ogg, opus or m4a file, or a cbz, now shows its tags as a form** in the Audio tags (or ComicInfo) tab, with **Save Metadata** for that tab and Save Tags for the Tags tab. A field that was changed is shown in bold; the little x takes a field away. Under the form, the rest of what the file carries (length, bitrate, cover art, lyrics) is listed read only as "Also in the file", so nothing is hidden and nothing is touched.
- **Several files of one kind at once:** a field they all share shows its value; one that differs shows "(different)" and is left alone unless you type something in it (then every file gets it). The line under the form says "2 fields changed on 3 files", and files that cannot be changed (read-only, damaged) are counted and left out.
- **Saving asks once** (which fields, how many files, who is left out and why), then writes on a thread with progress and Cancel. Each file is made beside the old one, read back and checked, then put in place; the old file goes to the recycle bin; a failure leaves it as it was. The panels refresh afterwards.
- For large batches (numbering by pattern, whole libraries) the Redactor apps remain the tool; this is for one file or a few. A separate window with a preview table is kept for importing metadata from elsewhere.

## 2026-10-24#11 -- Writing metadata, first step: mp3 tags and cbz ComicInfo (engine and command line)

- **`dossier tag`** shows or changes the tags inside files. It writes mp3, flac, ogg, opus and m4a tags (title, artist, album, album artist, track, disc, year or date, genre, composer) and the ComicInfo of a cbz (series, number, count, volume, title, summary, year, month, day, the credits, publisher, genre, tags, language, age rating, manga, web). `--set FIELD=VALUE`, `--clear FIELD`, `--dry-run` for old and new values, `--fields` to list the fields. Several files of one kind at once.
- **Only what you name is touched.** Cover art, lyrics, custom frames and ComicInfo elements Dossier does not know stay exactly as they are; a value that is already there is not written; an empty value takes the field away. A new ComicInfo element goes where the schema puts it, a comic without ComicInfo.xml gets one, and one inside a folder is changed in place.
- **A file is never changed in place.** The new version is made beside it (an mp3 as a copy with the new tags, a cbz as a rewritten zip), read back and checked against what was asked for, and only then put in the old one's place; the old file goes to the recycle bin (deleted at once on a drive that has none). A failure, a locked file or a cancel leaves the original as it was, with no leftover files. Values are checked first (a month is 1 to 12, a year a whole number), and a read-only, damaged or other kind of file is named with the reason while the rest goes on. The rating and label Dossier keeps on a file follow it.
- The window for it (Tools > Edit Tags...) comes next. No new libraries: `mutagen` was already in for reading, the cbz uses the standard library and the zip rewrite that was already there.

## 2026-10-24#10 -- The Health window

- **Tools > Check Folder Health...** opens a window that runs the file health checks (`dossier check`) on the active panel's folder and everything below it. Findings are **grouped by rule on the left**, worst first, each with its count and a coloured dot (red error, amber warning, grey note); **All findings** is on top for the flat view. The files of the chosen group are on the right with severity, item, folder, what is wrong and the fix on offer. Every header resizes and sorts (severity sorts by how bad it is, not alphabetically).
- **The check runs on a thread** with progress ("12,000 files looked at, 31 findings so far") and a **Stop** button; a stopped check keeps what it found. **Deep** also reads whole zip-based files. Closing the window stops the check. A folder that cannot be read is said, not hidden.
- **Fixes are plans, previewed first.** **Preview fix...** lists the steps of the plan (renames, deletes to the recycle bin, moves to the quarantine folder) and changes nothing; **Fix selected (n)** or **Fix all n** (when no row is selected the whole group) runs them through the ordinary queue: a name that is taken is asked about and never replaced, a delete goes to the recycle bin, renames and same-drive moves can be undone with Ctrl+Z. Fixes of different kinds are separate plans, one after the other. What was fixed leaves the list.
- **Mark in the panel** puts the checked files into the shared selection (and shows their folder when it is just one), so every command works on them. **Ignore this rule here** hides a rule below the checked folder until the next check; **Show ignored** brings it back (nothing about it is written to disk). **Copy list** puts the group on the clipboard as tab-separated lines.
- Underneath: findings are grouped and ignored by `core/health.py` (`group_by_rule`, `IgnoreList`), a run can end early and keep its findings (`partial_on_cancel`), and the one-line description of a planned step is now shared by the command line and the preview (`ops.describe_op`).

## 2026-10-24#09 -- A quarantine folder, with settings

- **Settings > Quarantine...** chooses where quarantined files go. The default is **on each drive, in `<drive>:\Temp\Quarantine`** (for example `D:\Temp\Quarantine`): moving a file there stays on its drive, so it is instant and can be undone with Ctrl+Z. Or choose **one folder for everything**; each drive then gets a folder of its own inside it (`C`, `D`...). The dialog shows where the file under the cursor would go. "Back to the default" is there too.
- **Tools > Move to Quarantine...** (also in the right-click menu) moves the marked items there after one confirmation that names the folder. A file **keeps its place in the folder tree** (`D:\Photos\2019\a.jpg` becomes `D:\Temp\Quarantine\Photos\2019\a.jpg`). **Tools > Put Back from Quarantine** moves it back to where it came from, making its folders again if they are gone. A name that is already taken, in the quarantine or where a file belongs, is asked about with the usual conflict dialog and never replaced. Nothing is ever deleted, and the quarantine is never emptied for you. **Go > Quarantine Folder** opens it.
- **Planning changes nothing:** the folders the quarantine needs are made when the plan runs, so a dry run, a cancel or a declined confirmation leaves the disk alone (a move plan can now begin with steps that make its destination).
- **File health fixes use it:** empty files and damaged zips (`bad-zip`, `bad-crc`) now offer "Move to the quarantine folder". `dossier check --fix --quarantine` applies it (`--quarantine-folder FOLDER` for one folder instead of the drive default); it cannot be combined with `--delete-junk` in one run.

## 2026-10-24#08 -- A Nextcloud preset under Remote sources

- **"Nextcloud or ownCloud" is a new type in the Add a Server dialog.** Give the server (`cloud.example.com`) and your user name, or paste the address of its web page (`https://cloud.example.com/nextcloud/index.php/apps/files/` is cut down to the server and the folder it lives in); the address of your files, `.../remote.php/dav/files/<user>`, is worked out for you, so the Start in box is not shown. A user name with a space or a slash is encoded safely. It is still a WebDAV connection underneath (same client, certificate question, read-only by default), saved with `preset = nextcloud`, listed on the Home page as "Nextcloud".
- **The login asks for an app password,** not your main password, and says how to make one (Settings > Security > Devices and sessions in Nextcloud). An app password works with two-factor accounts and can be revoked there. It is kept in the system's password store only if you ask, like any other password.
- Not built yet (docs/home-and-servers-review.md section 10): Nextcloud's trash as a recycle bin, chunked upload, share links, versions.

## 2026-10-24#07 -- One outline around the current tab and its box

- **The current tab now has a 1 px outline like the blue tabs, and it runs on around the whole box below it.** One line goes up the side of the tab, over its rounded top, down the other side, along the box's top edge beside the tab (where the other tabs rest on it), and down and around the sides and bottom of the box. The tab and the box read as a single shape. In the active panel the line is a darker gold, on the panel's very edge, with the gold frame inside it; in the other panel it is a lighter dim gold, where that panel's box starts.
- Colours are new theme entries (`frame_line`, `inactive_frame_line`), worked out from the accent for dark and light schemes. The line lies over the panel and lets every click through. Only the outline is new: the fills, the blue tabs and the bars are as before, and the first tab still lines up with the box.
- Tests check the outline's path (box edges, where the tab is), its two colours, that it follows the current tab, and the pixels on the panel edge.

## 2026-10-24#06 -- The first tab lines up with the box below it

- **The step under the first tab is gone.** In the panel that is not active, the first tab stuck out about 2 pixels (a frame's width) to the left of the address bar and list below it, because only the active panel has a gold frame to fill that margin. The first tab of a panel that is not active now starts where the box below starts; in the active panel it still runs on into the gold frame as before. Only the first tab moves, and only by that width, when the active panel changes. Tests check the two edges in both states for both panels.

## 2026-10-24#05 -- Pictures, text and web links become files; drag items out of archives and servers

- **Ctrl+V with no files on the clipboard makes a file of what is there:** a picture becomes a PNG, text becomes a UTF-8 `.txt`. You are asked for the name first (suggested from the time, for example `Pasted image 2026-10-24 10.30.12.png`); the extension the kind needs is added if you leave it out, and typing `.jpg`, `.bmp`, `.tif` or `.webp` saves the picture in that format. **Edit > Paste Picture or Text as New File...** (Ctrl+Shift+V) does the same on purpose. A name that is taken becomes `name (2).ext`: nothing is ever overwritten, and the file is made exclusively on a thread.
- **Dropping a picture or text on a panel does the same,** in the panel's folder, or inside the folder row it was dropped on (the row lights up). A **web link dragged from a browser** becomes an Internet Shortcut (`.url`) named after the site. Files dropped from Explorer, and what Dossier itself drags, are handled as files, as before. A read-only place (an open archive, a catalogue, the Home page) says why nothing was made.
- **Dragging items that are inside an archive or on a server to another program now works.** The other program is offered file URLs, and the items are copied to a temporary folder only when it asks, at the drop; a drag that ends inside Dossier copies nothing. The limit is 64 MB (files that are listed are counted up front, and a folder that turns out bigger stops the copy); a bigger drag says so in the status line and still works between the panels. The temporary copies are removed when the window closes, and old ones a crash left (more than a day) when the program starts.
- Drag-in from other programs (files from Explorer or a file manager) was already there; it is now joined by pictures, text and links.

## 2026-10-24#04 -- Saved tab sets

- **View > Tabs > Save Tab Set As...** keeps the folders of the active panel's tabs, and which tab was in front, under a name. **Open Tab Set** replaces the panel's tabs with them (as the saved session does when the program starts); **Add Tab Set** opens its folders as more tabs after the ones there; **Forget Tab Set** removes one. A set is not tied to a panel: open it in either. The lists of names are filled each time the menu opens, like the saved selections of the Mark menu.
- Only sets you save by name are kept (in the settings, with the folder layouts); a folder that is gone when a set is opened falls back to the nearest folder above it. A search result tab is saved as the folder the search started in.
- Tests now pin that the sort order follows the same scope as the folder layout: a rule for a folder and its subfolders gives the subfolders its sort, a sort change there changes the rule, and nothing outside it is written.

## 2026-10-24#03 -- The command line completes names and lists its history

- **Ctrl+Space completes the word at the cursor.** In the first word it offers the programs of `PATH` (read once on a thread and kept for five minutes), the files of the folder and what you typed before; elsewhere it offers the files and folders of the panel's folder, or of the folder you typed (`sub\in`, `C:\Users\`, `~/`). One match is put in; several put in what they have in common and drop a list under the line (Up and Down, Enter or Tab or a click chooses, typing closes it and goes on). A name with a space gets quotes, a folder ends in the separator and keeps the quote open so the next press goes one level in. Hidden names show only when you start with a dot. It never runs or changes anything, and it works on a thread so a slow share cannot freeze the window.
- **Ctrl+Down (or Tools > Command Line History...) lists what was typed this session**, newest first, each command once; with something already typed only the commands that contain it. The history is still kept in memory only.
- Ctrl+Space and Ctrl+Down are used because Tab stays "back to the panel" and no shortcut uses Ctrl+Alt.

## 2026-10-24#02 -- Change Dates and Attributes, and New Link, in the window

- **Tools > Change Dates and Attributes...** (also in the right-click menu) works on everything marked, or the item under the cursor. Choose which dates (modified, last opened, created on Windows) and how: set a moment, shift by a difference (`+2h`, `-1d`), copy one date of the item into another (created from modified), take the date of a file, or take a photo's date taken. Attributes are three-state boxes: leave as it is, switch on, switch off (hidden, system and archive on Windows). Folders can be included with what is inside them, and their own dates can be left alone.
- **The table shows old and new for every item before anything is written.** It is made on a thread a moment after you stop typing, lists items that cannot be changed with the reason (a photo without a date taken, a file in an archive), and every header resizes and sorts. Nothing is written until **Apply**; then the change runs on a thread with progress and Cancel, and says how many items changed and which failed.
- **Tools > New Link...** (also in the right-click menu) makes a symbolic link, a junction (folders, Windows) or a hard link (files, same drive) to the item under the cursor, by default in the other panel's folder. Options that cannot work for the item are greyed out with the reason in their tooltip; a hard link keeps the extension in the suggested name; a symbolic link can store a relative path. If the link is refused (the name is taken, no right to make symlinks) the dialog opens again with the reason and what you typed.
- Date and time parsing is shared by the window and `dossier touch`, and one function plans dates and attributes together for both.

## 2026-10-24#01 -- Links and dates: the engine and the command line

- **`dossier link target link [--kind symlink|junction|hardlink]`** makes a symbolic link, a junction (Windows, folders) or a hard link (same drive, files). Nothing is ever replaced, and each refusal says why (a hard link cannot be made for a folder, a junction only shows a folder, Windows needs Developer Mode for a symlink and says so). `--relative` makes a symlink that survives moving both ends.
- **`dossier info` shows what a link is:** where a symlink or junction points, whether it is broken, and for a hard-linked file how many names it has (on Windows also the other names).
- **`dossier touch`** changes dates and attributes of many items at once: set a moment, shift by a difference (`+2h`, `-1d`), take the date of another file, take the date a photo was taken, or copy one date of the item into another (creation date into modified date). Modified, accessed and created (Windows) dates; read-only, hidden, system and archive attributes (Windows; read-only elsewhere). It goes into folders with `-r`, works on read-only files, and `--dry-run` lists old and new values first.
- Built as Qt-free cores (`core/links.py`, `core/filetimes.py`) with a plan-then-apply split and a restore plan; the window for them comes next.

## 2026-10-23#02 -- Resume after a restart: the gaps closed

- **Every job that moves or deletes files is remembered, not only Copy, Move, Paste, drag and drop and Delete.** Unpack, Synchronize, Convert, copy with Flatten and what the assistant asks for are kept as their steps while they wait or run (still only when Settings > Copy and Move > remember is on). Plans that only rename or make folders are not kept.
- **Your conflict choices survive.** A kept plan has the overwrite, skip and keep-both choices already in it, so after a restart nobody is asked again; only the steps that are not done run (a step whose source is gone, or whose copy is already there with the same size and time, is dropped).
- **A job that ended with failed steps stays on the list** (for example a full disk or a locked file) and says so ("3 failed last time"); the next start offers it again, and only what failed is left to do. A job you cancelled or stopped yourself still goes off the list.
- **Not now is not forgotten:** the status line says how many unfinished operations are remembered, and **Tools > Operations > Unfinished Operations...** asks about them again at any time (it also says when nothing is remembered, or when remembering is off).
- Long plans are written to the list on a thread, in order, so the window never waits for the disk; the list is one object per window now (before, each use made a new one).

## 2026-10-23#01 -- File health checks (first wave): `dossier check`

- **`dossier check folder...`** looks through a folder tree for files that are not healthy and reports each with a severity (error, warning, note) and the evidence. It finds empty files, junk (`Thumbs.db`, `~$` files, half-downloaded files), names that break on Windows (trailing space or dot, reserved or illegal characters, accents stored in the wrong form, text read in the wrong encoding, paths over 259 characters), names that differ only in case, dead links, dates in the future or before 1980, a file whose extension and content disagree (a `.cbz` that is really a rar), subtitle files without a video, and empty folders (the folder you check is never called empty).
- **`--deep`** also reads every zip, cbz, epub and Office file completely: a damaged entry, an archive that cannot be read, a name stored twice, and entries that would unpack outside their folder.
- **Reports only.** Nothing is changed unless `--fix` is given: it applies the renames (a plan, so the same conflict rules apply); `--fix --delete-junk` instead moves junk and empty folders to the recycle bin. `--dry-run` shows the steps. `--list` names the checkers, `--only` runs some of them. Exit code 1 when there are errors or warnings.
- Built as a Qt-free core (`core/health.py` the framework, `core/health_rules.py` the rules) so the window, the command line and the assistant can use the same checks later. No window for it yet.

## 2026-10-21#22 -- A Markdown preview in the editor

- **The F4 editor can show the text as Markdown beside the source** (View > Markdown Preview, Ctrl+Shift+M). It is on when you open a Markdown file (`.md`, `.markdown`) and off for any other file, and you can switch it on for a text file too. It is drawn again a moment after you stop typing, from the text as it is now (nothing is saved for it), keeps its place on the page while you type, and follows the source when you scroll (the same fraction of the page is in view).
- **Safe like the viewer's Markdown:** raw HTML in the text is shown as text and never run, a link opens only to the web, mail or a file on this computer (a refused link is said in the status line), and a text over 256 KB is not rendered (the source stays editable).
- **Remembered for Markdown files:** if you switch the preview off (or on) in a Markdown file, the next Markdown file you open does the same. What you do in other files is not remembered.

## 2026-10-21#21 -- The release build's tests pass on the GitHub runner

- The first run of the release workflow stopped at the tests: four tests of SFTP connections failed on the GitHub runner, because there the Windows OpenSSH `sftp-server` comes first on the path and the tests spell their paths for the one in Git for Windows. The test helper now looks for Git's build first. (Test code only; the program is unchanged.)

## 2026-10-21#20 -- Version 0.4, the first release

- **Dossier has a release version: 0.4.** It is `RELEASE` in `dossier/core/version.py`, shown in Help > About and in `dossier --version` (`Dossier 0.4 (build 2026-10-21#20)`); the build number is still there to say which check-in a program is made from. A release is made by pushing the tag `v0.4`.
- **The release build:** `dossier.spec` (PyInstaller, one exe with the window and the command line), `build_exe.bat`, and `.github/workflows/release.yml`, which checks the tag against `RELEASE`, runs the tests, builds `dist/dossier.exe` with UPX, starts it once (`--version`, `ls`, `--check`) and publishes it with the notes in `docs/releases/v0.4.md`.
- **Tailnet list lines up:** the address is alone in the Details column, and the system and state ("Windows, online") are in the Type column, so each column starts at the same place.
- **The README is rewritten** to say what the program does today (it described things that were never built), with a download section; CLAUDE.md has the release rules.

## 2026-10-21#19 -- Tailnet devices on the Home page

- **A Tailnet section on the Home page lists the devices of your Tailscale network** (name, address, system, online or offline, and "this computer"), read from the Tailscale program already on the computer. If Tailscale is not installed or not running there is no section. Dossier only reads the list: it never logs in or out, changes a setting or scans the network.
- **Enter on a device adds it as a server:** the Add a Server dialog opens with the device's name and address filled in (SFTP first; change the type there). The right-click menu offers SFTP, WebDAV, OPDS and Subsonic directly, **Copy the Address** and **Read the Tailnet Again**.
- The list is read on a thread when Dossier starts and when you show the Home page (not more than every half minute), so the page never waits for it. **Network > Show Tailnet Devices on the Home Page** switches the section off.
- Not built: Taildrop (send files to a device) and Tailscale SSH checks.

## 2026-10-21#18 -- OPDS book catalogues and Subsonic music servers

- **Two new kinds of server (Add a Server... > Type):** **OPDS** (a book catalogue: Calibre, Calibre-Web, Kavita, Komga, COPS) and **Subsonic** (a music server: Navidrome, Airsonic, Gonic). They show as folders and files on the Home page and in the panels, like the other servers, and are **always read-only**: nothing in a catalogue can be changed from Dossier.
- **OPDS:** the catalogue's folders are folders, and every book is a file for each format it comes in (`The Sea Wolf.epub`, `The Sea Wolf.pdf`). Both OPDS 1.x (Atom) and OPDS 2.0 (JSON) are read, long feeds are followed page by page, and links to another computer are left out. Put the catalogue's address on the server in *Start in* (for example `/opds`). Login is the web's (Basic or Digest).
- **Subsonic:** `Artists / artist / album / tracks` and `Playlists`. The login sends a salted token, never the password. A track is the server's original file.
- **Copy a book or a track out** with F5 or drag it to the other panel; **Enter** downloads it and opens it in the program Windows has for it (a book reader, a music player). Nothing plays before the download is complete: this is not streaming.
- Tested against test servers of my own, not against the real programs; try it on yours and tell me what a real catalogue does differently. Search in a catalogue, covers and the Kavita kind of entry that is both a folder and a book are not built.
- A web address pasted into Host keeps the kind you chose.

## 2026-10-21#17 -- The function key bar and the command line can be moved too

- **The function key bar (F2 Rename ... F8 Delete) and the command line can go above the panels.** Each has the same six dots at its left end: drag them into the upper half of the panels to put the bar above them, into the lower half to put it back under them. A gold strip shows where it will land. The programs bar keeps its three places (menu bar row, under the menu bar, bottom).
- **View > Bar Positions** sets all three without the mouse, in one submenu with a group for each bar. Every bar's place is remembered. Above the panels the order is: programs bar, command line, function key bar.
- The view menu has one entry for this instead of one per bar.

## 2026-10-21#16 -- The programs bar can be moved

- **The tools bar (your programs and folders of programs) can sit in the menu bar's row**, after the menus, which gives a whole row of the screen back to the panels. **Drag the six dots at its left end** to move it: a gold strip shows where it will land (the menu bar's row, the row under the menu bar, or the bottom, above the command line), and letting go puts it there. **View > Tools Bar Position** does the same without the mouse. The place is remembered, and View > Tools Bar still shows or hides the bar wherever it is.
- The bar draws the edge that fits its place: a line under it below the menu bar, above it at the bottom, and none in the menu bar's row.

## 2026-10-21#15 -- Settings > Mouse Wheel

- **Settings > Mouse Wheel...** chooses what the wheel does in the picture viewer, separately for the wheel, Ctrl+wheel and Shift+wheel: *scroll the picture, then the next or previous one*, *next or previous picture*, *zoom*, *scroll up and down*, *scroll left and right* or *nothing*. A viewer that is open follows at once. In the file lists the wheel always scrolls.
- **The default wheel scrolls a zoomed picture and goes on to the next (or previous) picture when it reaches the end**, or at once when the whole picture fits the window. A spin that is still scrolling when it reaches the end does not jump on to the next picture; the next, separate turn does. Ctrl+wheel zooms and Shift+wheel scrolls, as before.

## 2026-10-21#14 -- The wheel changes pictures

- **In the viewer, the mouse wheel steps to the next or previous picture** (down is next, up is previous), through the pictures of the folder, like the arrow keys. **Ctrl+wheel still zooms** and **Shift+wheel moves** a zoomed picture. A touchpad's many small steps are added up, so one notch of movement is one picture.

## 2026-10-21#13 -- Tidier details

- **Folder tabs are shorter:** the height now follows the text (a few pixels above and below the letters) instead of Fusion's roomy default.
- **Column headers line up with their values:** Size is right-aligned over its numbers, the others are left-aligned (they were all centred).
- **The headings in a folder note are smaller** (a first-level heading is about one and a third times the text, not twice).
- **The main button of every dialog is gold and is the one Enter presses** (Save, Find, Add, Run...). One filter on the application does it, so a dialog added later gets it too.
- **Check boxes line up** at the left edge in the Copy and Move, Assistant Access and Fonts dialogs (they were indented under empty labels), and the "Forget the remembered list" button keeps its own width.
- The cursor colours of the two panels are unchanged on purpose: the active panel must be told from the other one.

## 2026-10-21#12 -- Quieter folder rows

- **No more "UP" and "DIR" in the lists.** The ".." row is just "..", and a folder's Size cell is empty until its size has been calculated (Alt+Shift+Return); the Type column already says Folder. Sorting is unchanged.

## 2026-10-21#11 -- Saving a text file waits for a program that holds it

- **A save of a text file no longer fails when a virus scanner or indexer has the new file open for a moment.** Putting the new file in place is tried again for a second or two (a Windows sharing violation) before giving up; if it still fails, the original file is untouched and the error is shown as before.
- One shared rule (`core/fsretry.py`) for the text editor and the archive writer, which had its own copy.

## 2026-10-21#10 -- A new menu layout, and two visual fixes

- **The menus are sorted by what they are for.** *Files* (what can I do to the files), *Edit* (new: Undo and the clipboard), *Mark*, *View* (how a folder is shown), *Go* (where am I and where to next), *Tools* (replaces *Commands*: search, duplicates, compare, batch rename, archives, checksums, the operation queue, terminals), *Network* (new: servers, shares, network drives), *Settings* and *Help*. Every command keeps its shortcut and is in exactly one place; a test checks that.
- Moved: *Home Page*, *Edit the Path* and *Pin Folder to Home Page* to **Go**; *Swap Panels* to **Go**; *Open as Archive*, *Pack*, *Unpack* and *Convert* to **Tools > Archives**; *Pause or Resume* and *Cancel Waiting Operations* to **Tools > Operations**; *Copy Marked Paths as Text* to **Edit**; the three saved-selection submenus into one **Mark > Saved Selections**; *Add a Server*, *Disconnect* and *Add Network Share* and *Network Drives* to **Network**; the slowness log to **Help > Slowness Log**.
- **Settings** now holds only settings: **Appearance** (Color Scheme, Icon Set, Fonts and Bold, Thumbnails, Columns, Drive Selector), Copy and Move, Opening Files (renamed from "Opening Files (Enter and Double-Click)"), Drive Memory and Assistant Access.
- **Fixed: an unchecked check box could not be seen in the light scheme** (white on a pale card, no edge); check boxes and radio buttons now have an outline in both schemes.
- **Fixed: the Home page showed one or two tall, half-empty rows** after a folder with a note (README) was shown in the same panel: the row that had held the note kept its height and span. It is reset now.
- The menu code moved out of the window file into `gui/menus.py`.

## 2026-10-21#09 -- Enter opens pictures and text in the viewer

- **Enter and double-click on a file now show it in Dossier's own viewer** when it is a picture, text or Markdown (a binary file, such as a Word document or a program, still goes to the program Windows has for it, so it is not shown as hex by accident). **Ctrl+Enter does the other thing**: the Windows program for a picture or text file, the viewer for a binary one. Marking is unchanged (Ctrl+click and Ctrl+Space still mark).
- **Settings > Opening Files** changes what Enter and double-click do: *pictures, text and Markdown in the viewer* (the default), *always in the Windows program* (the old behaviour) or *everything in the viewer*. Ctrl+Enter always does the opposite of the setting.
- A file inside an archive is judged by its name (it is not unpacked just to decide).

## 2026-10-21#08 -- An assistant can use Dossier (MCP)

- **`dossier mcp` is a local MCP server**, so an AI assistant such as Claude can look at your files and propose changes. It is **off until you switch it on** in Settings > Assistant Access, and it only sees the folders you list there (paths are resolved first, so `..` and links cannot get out). [docs/assistant.md](docs/assistant.md) lists every tool and setting.
- **Looking is read-only:** list a folder, stat, read text, read tags and EXIF, read folder notes, search, find duplicates, compare folders, see what the panels show and which files you have marked. The assistant can also mark files for you in the window.
- **Changing needs two keys.** `allow_file_changes` must be on, and every change (copy, move, delete, rename, sync) is only a *plan* until the assistant asks to commit it: then the Dossier window shows the change in words and **you press Run or Reject**. The window makes the plan again itself and checks the folders again. With no window open, nothing happens.
- File names, text and tags are marked as untrusted content, every call is logged (opt-out, never file contents, one megabyte at most), and the settings dialog opens and clears the log.
- Removed the "Tab switches panel, Space marks" hint from the status line.
- Tests now give every test its own assistant folder, so a test window never touches the real settings.

## 2026-10-21#07 -- The command line

- **`dossier <command>` runs without the window**, in the same program (the same exe once it is built): the first argument decides, a command name runs the command and anything else starts the window as before. The commands: **`ls`** (a folder, or what is inside an archive), **`info`** (size, times, tags and what is inside audio, comics, video and photos), **`find`** (by name, size, date, text and tag), **`checksum`** (in the format of `sha256sum`, and `--check` against such a list), **`copy`**, **`move`**, **`delete`**, **`dups`** (files with exactly the same content, and delete the extras) and **`compare`** (two folders, and `--sync` to make them alike). `dossier help` and `dossier <command> --help` list the options; [docs/cli.md](docs/cli.md) has them all with examples.
- **The same rules as the window, made for scripts:** everything that changes files has **`--dry-run`** (the plan, and nothing else); **nothing is overwritten** unless `--on-conflict overwrite` says so; what is deleted or replaced goes to the **recycle bin** (`delete --permanent` is the only way for good); one copy of every duplicate group always stays. Wildcards are expanded by Dossier, since the Windows command prompt does not.
- **Output a script can read:** text on stdout, or with **`--json`** one JSON document and nothing else there; progress and warnings on stderr (`-q` silences them); **`--output FILE`** writes the result to a file that is complete when the program ends. Exit codes: 0 all went well, 1 some items failed, 2 a mistake in the command or a path that does not exist, 70 a bug, 130 Ctrl+C.
- It uses the Redactor apps' shared command-line skeleton, so it behaves like theirs. Servers (SFTP, SCP, WebDAV, FTP) are not reachable from the command line: they need a login and a key or certificate question that only the window asks.
- Also: `dossier --askpass` (the built exe answering ssh's request for a password, with no window), which the SFTP and SCP connections need once Dossier is built as an exe.

## 2026-10-21#06 -- FTP and FTPS servers

- **A fourth kind of server: FTP and FTPS.** Choose *FTP or FTPS* as the type, or paste an `ftp://` or `ftps://` address into Host. **Encrypted (FTPS) is ticked by default**; plain FTP sends the password and every file as readable text, which the dialog and the server's description (*not encrypted*) say plainly. Folders are `ftp://user@host/path` and work like any other, **read-only until you switch it off**. A server with no user name is logged into as anonymous.
- **FTPS is checked like the web:** the system's certificates decide; a server with a certificate of its own shows its SHA-256 fingerprint and asks once, and a changed certificate stops the connection (Cancel is the default). The data connections resume the control connection's TLS session, which many servers (vsftpd) demand.
- **Exact listings:** the machine-readable `MLSD` is used when the server has it. A server without it is read from its text listing (Unix and DOS/IIS styles) and **you are told once that sizes and times may be wrong**.
- **Several connections, a few at a time:** a transfer keeps an FTP connection busy, so every open file gets a connection of its own (kept and reused), at most two for reading and two for writing at once, because servers limit them. Listing a folder while a big file is copied therefore works. A straight read of a file is one transfer, a jump in a file asks the server to start there (`REST`).
- Modified times are set on uploaded files where the server has `MFMT`, and kept as the server dates them where it has not. A replaced file is deleted before the new one takes its name (FTP has no replace). Deleting is permanent and says so: there is no recycle bin on a server. Names are UTF-8 (negotiated); a server that cannot be read that way is read as Latin-1.
- Not in this build: implicit FTPS on port 990 (explicit TLS on the usual port only), resuming a failed upload.

## 2026-10-21#05 -- WebDAV servers

- **A third kind of server: WebDAV** (a web folder over HTTPS or HTTP): Nextcloud and ownCloud (`https://host/remote.php/dav/files/you`), a NAS, Apache, nginx, Pluteus. Choose *WebDAV* as the type when you add a server, or **paste the whole web address into Host**: the encryption, port, user and base folder are filled in for you. The base folder is the top of the connection, so a Nextcloud account shows your files and not the server's internals. Folders are `webdav://user@host/path`; everything that works on a folder works there (copy in both directions, move, rename, delete, F3, search, compare, duplicates), **read-only until you switch it off** for that server.
- **The certificate is checked.** HTTPS is verified against the certificates this computer trusts. A server with a certificate of its own (a NAS, a home server) shows you its **SHA-256 fingerprint** and asks once; from then on the connection is made only to a server that shows exactly that certificate, and a changed certificate stops the connection with a warning (Cancel is the default). There is no "ignore certificate errors" switch.
- **Login:** none (a public folder), Basic or Digest, as the server asks. The password is asked for only when the server wants one, can be kept in the system's password store, and on a connection that is **not encrypted** (plain HTTP) the dialogs and the server's description say that the password and every file travel as plain text.
- **Safe reading of the server's answers:** a reply with a document type declaration (the "billion laughs" attack) is refused and a reply is capped in size. A folder is deleted only when it is empty (a DELETE on a collection would remove everything in it on the server), so deleting a tree is planned and confirmed by Dossier like on any other server, and it is permanent: a web folder has no recycle bin.
- **Files:** read in ranges (any size, any starting point); written in one go when the file is closed, as WebDAV works. A server dates a file when it is uploaded: the modified time of a copy to a web folder is the time of the copy (compare and sync by time keep that in mind).
- **Fixed:** closing the window while a panel was on a server could end the program with an error (the panel asked to reconnect after the connections had been closed on purpose).

## 2026-10-21#04 -- SCP: servers that have a shell but no SFTP

- **A second kind of server, SCP,** for servers that offer only a command line over SSH (old routers and NAS boxes, restricted accounts). Choose *SCP* as the type when you add the server. Its folders are `scp://user@host/path` and work like any other: list, copy in both directions, move, rename, delete, new folder, F3, compare and sync, with the same host-key question, login (keys, ssh-agent, then a password) and **read-only until you switch it off**.
- **How it works:** Dossier keeps one `sh` running over the connection and sends it ordinary POSIX commands (`ls -la`, `mkdir`, `mv`, `rm`...), each followed by a marker that carries its exit status, so the end of every answer is known exactly. File contents are read with `dd` (any size, any starting point) and written as base64 text that the server decodes. It needs only the tools such servers have (`sh`, `ls`, `dd`, `mkdir`, `mv`, `rm`, `rmdir`, `touch`, `base64`). Every name goes through the shell quoted, so nothing a file is called can run as a command.
- **Slower than SFTP** (a command is a round trip and base64 is a third larger): use SFTP when the server has it. A server that allows only `scp -t` and no shell at all cannot be browsed. Times shown by `ls` are to the minute (to the day for files older than half a year), converted from the server's own time zone.
- The type box in the server dialog says so. SFTP and SCP entries for the same address are kept apart.

## 2026-10-21#03 -- SFTP servers

- **Servers on the Home page.** A new *Servers* section lists your saved servers and ends with *Add a server...* (also Commands > Add a Server...). A server has a name, host, port, user, an optional key file and start folder, and two choices: **read-only** (the default: nothing on the server can be changed from Dossier until you switch it off for that server) and *keep the password in the system's password store*. Right-click a server for Connect/Open, Open in a New Tab, Disconnect, Edit and Remove. **Nothing is contacted until you open a server**: the list never pings, scans or connects on its own.
- **Opening a server** shows its folders like any other (`sftp://user@host/path`, also typed in the address bar). Copy, move, delete, rename, new folder, search, find duplicates, compare and F3 all work there, in either direction between a server and your disks, with the usual conflict dialog, progress, queue and cancel.
- **The server's key is never trusted silently.** The first time you are shown its fingerprint and asked; the key you approve is remembered. If it later differs you get a plain warning (a server that was reinstalled, or somebody in the middle) and the connection is stopped; replacing the key is a separate, deliberate button and Cancel is the default.
- **Login:** your keys and the ssh-agent are tried first. Only if the server refuses them are you asked for a password (or the passphrase of your key), with a box to keep it in the Windows credential manager (or the macOS keychain or the Linux secret service). The password never appears on a command line, in a file or in a log.
- **A server has no recycle bin:** deleting there is permanent, and the confirmation says so. Replacing a file on a server overwrites it for good, which the plan warns about.
- **No extra program or library is installed:** Dossier uses the OpenSSH that comes with Windows 10/11, macOS and Linux (`ssh -s host sftp`) and speaks the SFTP protocol itself, so the program does not grow. If OpenSSH is missing the connect says so and where to get it (Windows: Settings > System > Optional features > OpenSSH Client).
- **Disconnect** (Commands, or the server's menu) ends the connection; closing Dossier ends every connection. A connection that drops says so and can be opened again.
- Not in this build: SCP (next), WebDAV and FTP.

## 2026-10-21#02 -- Viewer modes: pictures, hex and Markdown

- **F3 now looks at what a file is, not only its name.** The viewer has four modes and opens the one that fits; the **View as** box in its toolbar switches a file to any other sensible mode (Markdown as its source, any file as hex, a binary file as text).
- **Pictures:** PNG, JPEG, GIF, BMP, WebP, TIFF and icons (recognised by their first bytes, so a photo called `.dat` is still a photo). The picture is fitted to the window and never enlarged; `+` and `-` or Ctrl+wheel zoom, `0` fits, `1` shows every pixel, double-click toggles, `L` and `R` turn it a quarter (the file is never changed), dragging moves a zoomed picture. A photo taken with the camera turned is shown upright by its EXIF orientation. **Info (I)** opens a panel with the file's facts and, for a photo, its **EXIF**: camera, lens, exposure, aperture, ISO, focal length, date taken and GPS position. The EXIF is read by Dossier itself (no extra program). Opening **one picture steps through all the pictures of its folder** with Ctrl+Page Down and Ctrl+Page Up, in natural order.
- **Hex:** a binary file opens as offsets, bytes and text side by side, for a file of any size (only the visible rows are read; a growing file is followed). Click or use the arrow keys, Home, End, Page Up and Down; Shift extends a selection; Ctrl+C copies it as hex, Ctrl+Shift+C as text; Ctrl+G goes to an offset (decimal or `0x` hex). **Find** looks for text (case optional) or for bytes (`DE AD BE EF`) forward and back and around the file, on a thread. The status line reads the bytes at the cursor as 8, 16 and 32-bit numbers. Hex is read-only.
- **Markdown:** `.md` files are shown **rendered**, with the source one choice away. Safe by design: raw HTML (`<script>`, `<form>`, `<img>`...) is shown as text and never run, nothing is fetched from the network, a file over 256 KB is shown as its source, and a link opens only if it is `http`, `https`, `mailto` or a file on this computer (a link to another `.md` opens it in the same viewer; `javascript:`, `data:` and the rest are refused).
- Binary files used to open as unreadable text with a warning; they now open as hex, and the text view still warns.

## 2026-10-21#01 -- Compare Folders and Synchronize

- **Commands > Compare Folders and Synchronize... (Alt+Shift+F8)**, also in the right-click menu of empty space (*Compare with the Other Panel...*): the folder of the left panel against the folder of the right. Choose whether to look in the subfolders, how two files are told apart (**size and time**, **size only** or **content**, which reads the files and stops at the first different byte), how close two times must be to be the same time (two seconds by default, as a FAT drive keeps them) and whether to ignore a difference of exactly one hour (summer time on FAT drives).
- **The differences are listed**, nothing else: only on the left, only on the right, newer on the left, newer on the right, different at the same time, and a file against a folder. A folder that exists on both sides is entered, a folder on one side only is one row for everything in it. Filter the list by kind.
- **Synchronize** in five directions: *update the right* or *the left* (copy what is new or newer, never replace a newer file, never delete), *both ways* (the newer version wins; what cannot be decided is left alone), and *make the right the same as the left* or the other way (replaces files that differ and moves the extras to the recycle bin). Each row shows what will happen to it and has a check box to leave it out; the line below says what the checked rows add up to. A confirmation lists it all before anything runs.
- **It uses the ordinary copy and delete plans**: progress, the queue, pause and cancel, verify, the recycle bin and Ctrl+Z work as they do for every copy. **Mark the Differences in the Panels** marks each side's differing files instead, so you can use any command on them.
- **Commands > Compare the Two Current Files:** the file under the cursor in each panel, byte by byte: identical, or the byte where they first differ, with sizes and dates.

## 2026-10-20#37 -- Find Duplicate Files

- **Commands > Find Duplicate Files... (Alt+Shift+F7)**, and in the right-click menu on a folder and on empty space. Choose where to look (this panel's folder and everything below it, and optionally the other panel's folder too, which finds the files that are in both places), the smallest file to bother with and, if you like, which file names. Files are duplicates when they hold **exactly the same bytes**, whatever they are called or where they are.
- **Fast on a big library:** three steps, each throwing away what cannot be a duplicate. Files of different sizes are different (most files are done here and never opened); of the files that share a size only the first and last 64 KB are compared; only the files that still look identical are read completely (SHA-256). A reported group is therefore really identical, and a file that cannot be read is counted and left out, never reported. It runs on a thread with a Cancel; empty files are ignored.
- **A box lists the groups**, biggest waste first: each group shows its copies with folder and date, and the summary says how much space the extra copies take. *In every group keep* the oldest, the newest or the one with the shortest path, then **Check the Others**; or check copies by hand. **Delete Checked...** goes through the ordinary Delete command (its confirmation, the recycle bin, the queue and Ctrl+Z are unchanged), **Mark Checked in the Panels** only marks them, and **Show All in a Tab** lists every copy as a normal file list.
- **At least one copy of every group always stays:** the delete button is greyed out while all copies of a group are checked, and the command refuses it as well.

## 2026-10-20#36 -- Metadata columns

- **Sixteen new columns that show what is inside the files** (Settings > Columns..., or right-click a column header): *Title (tag), Artist, Album, Track, Year, Genre, Length, Bitrate* (audio tags: mp3, flac, m4a, ogg and more), *Series, Issue, Writer, Publisher, Pages* (the ComicInfo of a CBZ) and *Resolution, Video codec, Audio languages* (video: mkv, mp4, avi and more, read through ffprobe). Length, Title, Year, Bitrate and Publisher come from whichever kind of file has them. They are **read-only** for now.
- **Off everywhere until you switch them on, and a folder layout can switch them on for one folder only** (View > Folder Layout > Keep This Layout for This Folder...): a column that opens every file is only paid for where you work with that kind of file. An old column choice or folder layout made before these columns existed does not show them.
- **Read on the side:** the files are opened by a few background threads, only the kinds of file the visible columns need (an Artist column never opens a comic or a video), and the cells fill in a batch at a time while the list stays usable. Each answer is kept in memory by path, size and time, so a file is read again only when it has changed. Nothing is written to disk. The columns sort (numbers in their natural order) once the values have arrived.
- A file that cannot be read (damaged, no ffprobe, no mutagen) has empty cells, never an error.

## 2026-10-20#35 -- Folder layouts

- **View > Folder Layout** lets a folder keep its own **columns, view (details or thumbnails), thumbnail size and sort order**: *Keep This Layout for This Folder Only*, *Keep This Layout for This Folder and Its Subfolders*, *Back to the Default for This Folder* and *Forget All Folder Layouts...*. A photo folder can be thumbnails sorted by date, newest first, while everything else stays as it was; a music folder can show columns the other folders do not.
- **Which layout applies:** the rule of exactly that folder, else the nearest parent folder whose rule covers its subfolders, else the ordinary choice. Leaving the folder puts the panel back to the ordinary columns, view and sort; the ordinary choices are never overwritten by a folder's layout.
- **While a folder has a layout, changing it changes that layout:** switching a column on or off, dragging columns, Details/Thumbnails, thumbnail size, a click on a column header or Arrange By. A small **Folder layout** note appears in the status line (with a tooltip saying which folder it comes from), so a column that "disappeared" is explained. The other panel is not affected unless it shows a folder under the same rule.
- Only the folders you set are stored (in the settings file, at most 500); nothing is recorded about the folders you merely visit. The Home page, archives and search results have no layout of their own. This is also the base the metadata columns will be built on, so an expensive column can be on only where you work with that kind of file.

## 2026-10-20#34 -- The Windows menu at the bottom of the right-click menu

- **More Options (Windows Menu)...** is the last entry of our right-click menu, on an item and on empty space (Windows only, for real files and folders; not for items inside an archive, search results or the Home page). It opens the **full Windows menu** the shell builds for the same items: 7-Zip, Git, Defender, Open with, Send to, Share, PowerToys (File Locksmith, PowerRename) and everything else installed programs have added. **Hold Shift** when choosing it for the extended entries.
- **Our own commands win:** if you pick Cut, Copy, Paste, Delete or Rename in the Windows menu, Windows is *not* asked to do it. Dossier runs its own command on the same items, with its own conflict dialog, progress, undo and tags. Everything else is run by Windows, and the lists refresh afterwards.
- **A slow or stuck shell extension cannot freeze Dossier:** the menu is built and shown on a thread of its own, with its own hidden window, and the status line says "Opening the Windows menu..." while it works. The shell is called directly (no extra package is installed).

## 2026-10-20#33 -- Continue unfinished copies, moves and deletes after a restart

- **Settings > Copy and Move > After a restart:** switch on *Remember copies, moves and deletes that were not finished*. It is **off by default**: the list names the folders and files you worked on, so nothing is written unless you ask for it.
- While it is on, every copy, move (also by drag, Ctrl+X/Ctrl+V and the batch of marked items) and delete is written to `queue.json` next to the settings file when it is queued, and taken off the moment it ends: done, cancelled or failed. If the program is closed or killed (or the computer loses power) while it runs or waits, the entry stays.
- **At the next start-up** a box lists what was not finished and offers *Continue*, *Discard the list* or *Not now* (the list stays for next time). Continue makes the plan again from what is still on the disk: a move whose source is gone drops out, **a file that was copied completely is recognised (same size and time) and skipped**, a half-written file never carried its final name, and a name that is really in conflict is asked about as usual. Nothing is done twice.
- **Forget the remembered list now** in the same dialog, and switching the setting off, empty the file.

## 2026-10-20#32 -- The test suite runs in 2 minutes instead of 48

- **Tests only, nothing changes in the program.** The tests never deleted the windows they opened, so hundreds of closed windows and thousands of menus kept receiving events and every later test got slower (a window that opened in 1 second took 15 at the end of a run). A shared test fixture now deletes them after each test: the full suite (1036 tests) runs in about 2 minutes, and the check before each push no longer takes most of an hour.
- The in-memory test file system (`memfs`) no longer trips when worker threads add files while another thread lists or renames; the faster run made that race show.

## 2026-10-20#31 -- Tools bar folders follow the colour scheme; Add Program fixed

- **Folders on the tools bar** (and their drop-down menus) are now skinned by the dark/light scheme: the folder icon is drawn in the scheme's accent colour like the folders in the file lists, the drop-downs get the bar's background, border, selection colour and separators, and everything is redrawn when the scheme changes. Before, the folders were the plain system icon and the drop-downs had the default look.
- **Fixed: Add Program failed** with "'CancelToken' object is not callable" when it looked at the Start menu. A test now runs the real flow on its thread.

## 2026-10-20#30 -- Add a Program starts in the Start menu

- **Add Program** (the + on the tools bar, or right-click > Add Program) now **opens the Windows Start menu as a tree**, with its groups (PowerToys, 7-Zip...) and a search box. Double-click a program, or select it and press Add; its name and shortcut are filled in and you can still change the arguments, the start folder and where it goes. The shortcut is started the way the Start menu starts it, with its own settings.
- **Other program...** goes on to the plain dialog (browse for a file, or start from the short list of suggestions). A computer without a Start menu goes straight to it. Uninstallers are left out of the list. The Start menu folders are read on a background thread.

## 2026-10-20#29 -- The tools bar can be seen

- An **empty tools bar was almost invisible** (a greyed-out line of text on the menu bar's own colour), so it looked as if there was no bar. It now has its own background and a line under it, a plain hint ("Your programs go here: press + or right-click this bar to add one") and a **+ button** that is always at the end of the bar, like the + of a browser's bookmarks bar; it opens the same menu as a right-click (Add Program, Add Folder, Add Separator, Manage Tools, Hide the Tools Bar). View > Tools Bar shows or hides the bar.

## 2026-10-20#28 -- Thumbnails

- **View > Thumbnails (Ctrl+2)** shows the list as a grid of pictures with the names under them; **View > Details (Ctrl+1)** goes back. The choice belongs to each panel and is remembered, so the left panel can show photos while the right shows details. The Home page always shows details.
- **What gets a picture:** image files (JPEG, PNG, GIF, BMP, WebP, TIFF, icons; photos turn upright), the **first page of a comic archive** (cbz), the **cover of an epub**, the **cover art inside audio files** (mp3, flac, m4a, ogg...), and a **folder gets the picture lying in it** (cover.jpg, folder.jpg, front.jpg, poster...). Everything else, and anything whose picture cannot be read, keeps its type icon, drawn smaller in the middle of its tile.
- **View > Thumbnail Size** has five sizes (Small 64 to Huge 256); **Ctrl+mouse wheel** changes the size in the thumbnail view. **View > Arrange By** sorts the list by name, size, date, type, created or last opened, ascending or descending, in either view (the thumbnail view has no column headers to click).
- **Made on the side, kept in memory:** the pictures are made by a few background threads, only for what is on screen, and appear one by one; the window never waits for a picture. They are kept in memory while the program runs (up to 800) and **nothing is written to disk**. A big folder costs what you can see.
- **Settings > Thumbnails...:** pictures on **network drives** are off by default (each one has to be read over the network); a **frame from videos** is off by default and needs ffmpeg; a button forgets the pictures made so far.
- The keyboard, marking, dragging, dropping and the right-click menu work in the thumbnail view exactly as in the table. The folder note is not shown in the thumbnail view.
- Under the hood the details table and the thumbnail view share one list, one cursor and one set of marks.

## 2026-10-20#27 -- The tools bar

- **A row of your own programs between the menu bar and the panels**, like the bookmarks bar in a browser. One click starts a program on the marked items (or the item under the cursor); the program's own icon is shown. **Folders** hold more programs, and more folders inside them, as a drop-down. View > Tools Bar shows or hides it.
- **Add a program:** right-click the bar > Add Program (a list of the ones found on this computer starts you off: 7-Zip, File Locksmith and PowerRename from PowerToys, Notepad, Calculator), or **drop a program file on the bar**. Name, program, arguments and the folder to start in; choose the bar itself or a folder to put it in.
- **Arguments** can use `{files}` (every marked item, or the one under the cursor, each as its own argument), `{file}` (the first), `{name}` (its name), `{dir}` (this panel's folder) and `{other}` (the other panel's folder). The line is cut into words first and the values put in afterwards, so a file name with spaces or quotes can never become a second argument or a command, and no shell is started. A mistake (an unknown placeholder, `{files}` stuck to other text) is explained in the dialog.
- **Edit, remove, move left or right** from the right-click menu of a button; **Manage Tools** shows the whole bar as a tree where you drag items into folders and into order. The list is kept in the settings file only.
- On Windows the system starts the program, so a shortcut, a script or a program that asks for administrator rights works as it does from Explorer.

## 2026-10-20#26 -- Batch Rename, Terminal Here and Pin in the right-click menu

- **Batch Rename** submenu on every item (By Pattern, Search and Replace in Names, Change Case, Number the Files), in place of PowerRename in the Windows menu. It works on the item you right-clicked, or on all the marked items when you click a marked one; before, batch rename only used marks.
- **Terminal Here** and **Pin to the Home Page** on a folder item: the terminal opens in that folder (not the one the panel shows), and the folder is pinned.

## 2026-10-20#25 -- The right-click menu

- **Right-click (or the Menu key, or Shift+F10) opens a menu** in the file lists. On a **file**: Open, View, Edit, Copy to and Move to the other panel, Copy, Cut, Paste, Copy the Path as Text, Rename, Delete, Pack to Zip, Properties. On a **folder**: Open, Open in a New Tab, Open in the Other Panel instead of View and Edit. On an **archive** also Unpack, and Convert Archive to Zip for 7z, RAR, tar and the like. On **empty space**: New Folder, Paste, Select All, Terminal Here, Search, All Files Below This Folder, Refresh, Properties of This Folder. On the **Home page**: Open and Open in a New Tab for a drive, place, pin or network location, Remove from the Home Page for a pin or saved location, and Add a Network Share on empty space.
- **Which items it works on:** right-click a marked item and the menu works on all the marked items; right-click an unmarked item and it works on that item alone, while the marks stay as they are. The same rule as dragging. Entries that need one item (Rename, View, Edit, Unpack) are greyed out when several are marked.
- Every entry runs the command the program already has, the same one as its menu entry and key, so the conflict dialog, progress, undo, tags and the zip edits all behave as usual. Nothing in the menu reads the disk: whether an entry shows is judged from the name.

## 2026-10-20#24 -- Drag and drop

- **Drag files with the mouse.** Press on an item and drag: the item goes along, or all the marked items when you drag a marked one. Drop it on a folder row (that folder gets it), on the empty part of the other panel (that panel's folder gets it), on an open zip (the file is added to the zip), or on another program such as Explorer. The folder under the pointer is highlighted. Files dragged in from Explorer are taken too.
- **Move or copy:** with no key, a drop moves on the same drive and copies to another drive; **Ctrl** always copies, **Shift** always moves. Something dragged out of an archive can only be copied out.
- **It is the normal copy engine:** a name that is already taken opens the per-file conflict dialog, progress and Cancel work, a same-drive move can be undone, tags follow. A drop makes no confirmation box unless you ask for one (Settings > Copy and Move > Dragging with the mouse). Dropping on itself, into its own subfolder, on the Home page, or into a place that cannot take files is refused, and the pointer shows it.
- **A plain drag no longer marks; Ctrl+click and drag does.** Before, dragging down the list marked every item the mouse passed. That was a misreading of the specification, which meant Ctrl+click and drag, and it would have fought with dragging files. Now Ctrl+click an item and keep the button down: every item from there to the pointer is marked (dragging back takes the far end off again; starting on a marked item unmarks instead). Space, Insert, Ctrl+click, Shift+click, Shift+arrows and Ctrl+F work as before.
- Not tried against Explorer by hand: the drag to and from other programs uses the standard file-list format and is covered by tests only up to the point where the operating system takes over.

## 2026-10-20#23 -- Starting from source tells you what is missing

- **A clear message instead of a traceback.** If PyQt6, send2trash or the shared Redactor package (redactor_common, tag 2026-10-20-02 or newer) is missing or too old in the Python you start with, Dossier now says which one and what to run (`python -m pip install -r requirements.txt`), in a box on Windows and on the console. A computer can have several Pythons; the message belongs to the one that was started.
- `python -m dossier --check` only checks and says what is missing. `python dossier/__main__.py` and `python path/to/dossier` start the program too, not only `python -m dossier`.
- The package metadata (pyproject.toml) now lists everything the program imports (PyQt6, QScintilla and redactor_common were missing), so `pip install .` brings them. The README has the steps to run it from a checkout.

## 2026-10-20#22 -- Fonts and Bold

- **Settings > Fonts and Bold...** has two bold switches and a font. **Bold in the lists** covers folder names, marked items and the names and section titles on the Home page. **Bold in the bars** covers the address bar, the tabs and the buttons. Both are on by default, as before.
- **Font:** one family and size for the whole program, or the system's own (the default). A sample line shows the choice before you save, and "Back to the defaults" undoes everything. The choice is kept in the settings file and applied at start-up.

## 2026-10-20#21 -- The Home page says why it ignores the column choice

- Adding or removing columns (Settings > Columns, or a right-click on a column header) seemed to do nothing in a panel that was showing the Home page, because that page always has its own three columns (Name, Type, Details). The choice was kept all the time and applied to the folders you open, but nothing said so. Now the status line explains it whenever you change columns while the active panel shows the Home page. In a panel with a folder open the columns change at once.
- New columns are added to the right of the ones already there. In a narrow panel they can sit past the right edge: scroll right, or make the panel wider with the divider.

## 2026-10-20#20 -- A zip that is open elsewhere for a moment is waited for

- Changing a zip (delete, rename, copy in) swaps the new file in for the old one. If another program has the old one open at that moment (the panel's own listing, a virus scanner, a preview), Windows refuses the swap. Dossier now waits for up to a few seconds and tries again; only if the file stays in use does it stop, say "the archive is in use by another program" and leave everything as it was. Found by a full test run in which three tests failed this way.
- The old test that expected Delete and New Folder inside an open zip to be refused now expects the confirmation instead.

## 2026-10-20#19 -- Change a zip from the file lists

- **Copy and move into an open zip:** open a zip or zip-based file (zip, cbz, epub, docx and the like) in one panel, mark files in the other and press F5 or F6. All of them are added in one go. The confirmation says how many files and bytes go in, how many existing entries are replaced, and what happens to the old zip. A move trashes the originals after the zip is written.
- **Delete, rename and New Folder inside an open zip** work with F8, F2 and F7. Each one writes the zip again as a new file that replaces the old one; the old one goes to the recycle bin (a network drive has none, and the confirmation says the old file is deleted there).
- **Safe by construction:** the new zip is written beside the old one under a temporary name and read back before it replaces anything; a failure or a Cancel leaves the original untouched. Entries that stay keep their dates, their method (an epub's `mimetype` stays first and stored), their order and the archive comment. A name that would clash is refused before anything is written.
- Archives Dossier can only read (7z, RAR, tar) say so and point to Convert Archive to Zip. Encrypted zips are not rewritten.

## 2026-10-20#18 -- "Home" means the Home page only

- Your own folder (`C:\Users\<you>`) is now called **`<you> (your folder)`** in the Drive list and under Places on the Home page (with a tooltip, "Your user folder"). Before, three different things were all called Home: the Home page (the house button and the Home tab), the user folder in the Drive list, and the user folder under Places.

## 2026-10-20#17 -- Pack to zip, unpack, and convert other archives to zip

- **Commands > Pack to Zip... (Alt+F5):** packs the marked items (or the one under the cursor) into a new zip, by default in the other panel's folder. Pick the name, the compression (normal, fast, maximum, store only), and whether files that are already compressed (pictures, music, video) are stored as they are. It never overwrites an existing zip, shows progress with Cancel, keeps each file's date, and writes under a temporary name that becomes the zip only when it is complete.
- **Commands > Unpack... (Alt+F9):** unpacks the archive under the cursor (zip, 7z, RAR and the others Dossier can open) into a folder named like it, in the other panel by default; you can change the folder. It goes through the normal copy engine, so the conflict dialog, progress, Cancel and undo behave as for any copy.
- **Commands > Convert Archive to Zip:** writes a zip with the contents of a 7z, RAR, tar or other archive beside it. The original stays where it is.
- **Writing is zip only** (zip, cbz, epub, docx and the other zip-based files; 7z and RAR stay read only). The engine that changes a zip safely is in place: it takes members out, renames them or adds files by writing a new archive beside the old one and swapping it in, so a failure leaves the original untouched; an epub's `mimetype` stays first and stored, comments and dates are kept. Using it from the file lists (copy into an open zip, delete and rename inside one) is the next step.

## 2026-10-20#16 -- The tag colour label in the list

- **Label column** (Settings > Columns, off by default): a filled dot in the label's colour and its name (red, orange, yellow, green, blue, purple, grey). The name is there so the label can be told and sorted without telling colours apart. It is read in the background with the Tags and Rating columns, and any one of the three is enough to switch the reading on.

## 2026-10-20#15 -- One way to add a network share

- **"Add a network share..."** replaces the two Home page entries "Add a network location" and "Mount a network share". One dialog: pick SMB or NFS, type the address, and tick **Also mount it on a drive letter** (drive letter or the next free one). Without the tick an SMB address is only saved on the Home page and opened like a folder, nothing is contacted. With it, Windows mounts the share and it shows up under Network with a light. NFS is always mounted, because Windows cannot open an NFS share by its address; the tick is set and cannot be removed.
- Commands > Add Network Share... and F7 on the Home page open the same dialog. The separate Go > Mount Network Share entry is gone.
- Share names with spaces (`\\nas\my media`) now work for mounting.

## 2026-10-20#14 -- Tags in the lists, tag search, and a Flatten button

- **Flatten button** (the three bars, right next to the sigma button in every panel's address row): every file below the folder as one list in a new tab. Same as Go > All Files Below This Folder (Ctrl+Shift+B).
- **Tags and Rating columns** (Settings > Columns, off by default): the tags and stars of the items in the list, read in the background and only while a tags column is on. They sort like the others and follow a save in Properties.
- **Mark > Mark by Tag...**: marks the items of this list that carry every tag you type (several separated by commas). **Unmark by Tag...** takes the marks off again. The tags are read on a thread with a box.
- **Search by tag:** the Search dialog has Tagged with, Rating (1 to 5 stars or more) and Label. The tag test runs after the cheap name, size and date tests, so only files that already fit are opened.

## 2026-10-20#13 -- Copy and move keep the tags

- **Tags follow the file.** Dossier's copy, move to another drive and paste now put the tags of a file (and of a folder) on its copy. Before this, large files kept them (the system's own copy) but small files lost them, because Python's copy leaves the NTFS stream behind. Copying over an existing file gives it the new file's tags. A move on the same drive never lost them.
- **A drive that cannot hold tags** (FAT, exFAT, memory sticks) does not stop the copy: the files are copied and the status line says once how many were copied without tags.
- Files without tags cost one quick look at their stream and nothing else.

## 2026-10-20#12 -- Tags on files (the Properties Tags tab)

- **Properties > Tags:** put tags, a rating (1-5 stars), a colour label and a note on a file or a folder. Several items at once: add tags to all of them, take tags off all of them, set the rating or label; a field you leave alone is not touched. A "tags you used before" list (this session only) helps you reuse spellings.
- **No database and no extra files.** The tags are kept on the file itself: in an NTFS alternate data stream named `dossier` (on Linux in the extended attribute `user.dossier`, with `user.xdg.tags` and `user.baloo.rating` for other Linux programs). Saving tags does not change the file's content, size or modified time, also not on read-only files.
- **Drives that cannot hold tags** (FAT, exFAT, memory sticks) and archives get a read-only Tags tab that says why.
- Tags are lost when a file is copied by a program that ignores them, or sent by mail or to most cloud services. Carrying tags along in Dossier's own copy and move is the next step (the part that does it, `copy_tags`, is written and tested).

## 2026-10-20#11 -- Copy and move settings in one place

- **Settings > Copy and Move...** is one dialog for everything that changes how files are copied or moved. It replaces three separate Settings entries (Copy Speed Limit, Verify Copies After Copying, Ask When a File Cannot Be Copied) and adds the options that had no way in: how many small files at the same time (or automatic), whether the system copies large local files, when to push the data to the drive (removable and network only, always, never), how many extra tries for a file another program holds, and how long to wait before the first retry.
- The "verify" checkbox in the copy confirmation box still works and stays in step with the dialog. Nothing changes for you until you change a value: the defaults are the old behaviour.

## 2026-10-20#10 -- Choose the columns of the folder lists

- **Settings > Columns > Add or Remove Columns...** and a **right-click on any column header** show or hide columns and set their order. Both are the shared dialog and menu of redactor_common, so Dossier and the Redactor apps work the same way. Drag a header to move a column; the other panel follows.
- **Name and Type always show.** The others can be switched on and off: Size, Date, **Created**, **Last opened**, **Attributes** (R read-only, H hidden, S system, A archive, C compressed, E encrypted; on Linux the permissions, rwxr-xr-x) and **Location** (the folder an item is in: useful in search results and the all-files list). By default you see Name, Type, Size and Date.
- The new columns sort like the others. The choice is stored by name (both panels share it), so a column added later never changes what you hid. The Home page keeps its own three columns. Settings > Columns > Back to the Default Columns undoes it.
- Still to come as columns: owner, size on disk, and values from inside files (artist, album, series, resolution), read in the background.

## 2026-10-20#09 -- Properties, with the tags inside audio, comic and video files (read only)

- **Files > Properties (Alt+Return)** for the marked items or the one under the cursor. General tab: name, place, type, size (a folder's size is everything below it), modified, created, last opened, attributes, link target. Several items give totals.
- **A second tab with what is inside the file:** audio (title, artist, album, track, date, genre, comment, lyrics, cover art, length, bitrate, sample rate, channels), CBZ comics (ComicInfo: series, number, title, date, credits, genre, summary, page counts) and video (container, tags, every video, audio and subtitle track with codec, size, frame rate, language and flags, chapters). Copy All puts the text on the clipboard.
- **Read only.** Nothing can be changed from this dialog yet; editing is a later step. The readers are new shared code in redactor_common (pinned at 2026-10-20-02), so the Redactor apps can use the same ones.
- Video details need ffprobe; without it the tab says so.

## 2026-10-20#08 -- The Search dialog

- **Commands > Search... (Alt+F7).** Where to look (the folder you are in; from a search result or a flat list it is the real folder behind it), the name (wildcards, `;` for alternatives, a plain word matches anywhere in the name, `!` in front leaves matches out), match case, files / folders / both, include subfolders, size at least / at most (KB, MB, GB or bytes), changed on or after / on or before, and text inside the files (plain or regular expression, with match case).
- The search runs on a background thread with a box showing how many were looked at and found, and a Cancel. The result opens in a **new tab**; its rows work like any folder (copy, move, delete, open). The next Search dialog starts from your last answers (this session only; nothing is stored).
- A bad entry (a size that is not a number, the smallest larger than the largest, a broken regular expression) is explained in the dialog, which stays open.

## 2026-10-20#07 -- Mount a network share, and the Client for NFS check

- **Mount a Network Share** (Home page entry, and Go menu): pick SMB or NFS, type the address (`\\server\share`, or `server:/export` for NFS), pick a drive letter or the next free one. Windows mounts it and the share appears under Network on the Home page with a light. A password is never typed into Dossier or put on a command line: a share that needs a login works when Windows already has it (Credential Manager); otherwise the mount fails and says why.
- **Client for NFS check:** View > Network Drives shows whether Windows' Client for NFS is switched on (looked up without administrator rights). When it is off, Mount says so and shows how to switch it on (Windows Features, or an administrator PowerShell line). Dossier never changes that system setting itself.
- The mount runs on a background thread with a progress box; the system's own answer is shown afterwards.

## 2026-10-20#06 -- Indicator lights on the Home page

- **Lights on drives and network places.** A small light on the icon: green filled dot (answered), grey hollow dot (not checked yet), red cross (not available or the last attempt failed), amber diamond (a different drive than last time under this letter). The shapes differ as well as the colours; the tooltip says what it means. Nothing is pinged: a drive's light follows its free-space check, a network location's light follows the last time you opened it.
- **Drives are told apart by volume ID, not letter.** A drive that comes back under another letter is recognised ("seen before as E:") and not flagged; another stick under the same letter turns amber.
- **View > Drive Memory:** "Remember Drives Between Sessions" is off by default (until you switch it on, drives are only compared within one session); "Forget Remembered Drives" deletes what was kept.
- Still to come: the Mount button for NFS and SMB, the Client for NFS check, and updating pins when a drive letter changes.

## 2026-10-20#05 -- A choice for every file that already exists

- **The conflict dialog is a table now.** When a copy, move or paste meets files that already exist, every one gets a row: name, what is being copied (size, time, newer or older), what is already there, and its own choice (Overwrite, Skip, Keep both). The row starts as Skip for files that look identical, Overwrite for a newer copy, Keep both otherwise. Buttons set many rows at once: All overwrite, All skip, All keep both, Newer only, Skip identical.
- The table is never taller than ten rows; more rows scroll, so a thousand conflicts do not make a box taller than the screen.
- A folder in the way (or the item itself) cannot be overwritten, so those rows do not offer Overwrite.
- Under the hood: `Plan.resolve_each`, `conflict_rows`, `looks_identical`, and the plan now records the size of what is in the way.
- Plans for metadata (read only first), Nextcloud, SCP, network drives with indicator lights and the NFS check are in docs/.

## 2026-10-20#04 -- Batch rename, search, all files below a folder, saved selections, checksums

- **Batch rename** (Commands > Batch Rename): by pattern (Ctrl+M), search and replace in names, change case, number the files. These are the shared dialogs of redactor_common (pinned in requirements.txt), so the Redactor apps and Dossier rename the same way. A rename is one undo; names that would collide get a number.
- **All Files Below This Folder** (Ctrl+Shift+B) lists every file below the folder in a new tab; the `..` row goes back to the real folder. Copy, move and delete work from the list.
- **Search engine** (name with wildcards and `;` alternatives, size, dates, text or regex inside files); results open in a new tab. The search dialog itself follows.
- **Marks:** Save Selection As..., Restore, Add to Marks and Forget (this session only), and Copy Marked Paths as Text.
- **Edit Folder Note** (Ctrl+Shift+E, or double-click the note): edits the folder's note, or creates a README.md.
- **Checksums:** Commands > Checksums of Marked Files (SHA-256, shown and copied as `hash *name` lines) and Verify Checksum... (paste a value, MD5/SHA-1/SHA-256/SHA-512 told by length). Nothing is ever written next to the files.
- Plans for metadata (Properties dialog), remote sources and the Home page lights are in docs/.

## 2026-10-20#03 -- The rest of the review, and a much smaller undo

- **Undo is small now.** Ctrl+Z puts back a rename, a move on the same drive and a new empty folder, and nothing else. A copy is never undone by deleting the files it made; an overwrite, a delete and a move to another drive have no undo (the older file is in the recycle bin).
- **Network drives have no recycle bin, and the program says so.** Deleting there is permanent, and an overwrite deletes the older file; the delete confirmation names how many items are affected, and the overwrite plan carries a warning.
- **The window's thread no longer touches the disk** for: a folder's note (read with the listing, not listed a second time), the sizes in the status line, unpacking a file from an archive (now on a thread with progress and Cancel, a question above 200 MB, and a guard against zip bombs), and checking pasted files (done while the plan is made).
- **Closing:** a big permanent delete stops between items when you cancel or close, and the program ends within two seconds even if a thread is stuck on a dead share.
- **Names over 242 characters** can be copied and overwritten (the temporary names are short then).
- **Linux and terminals:** a file copied by hand keeps its exec bit; a folder with `;` in its name works with Windows Terminal; a custom terminal template quotes the folder.
- **Inside:** the window is split into five parts (queue, slowness log, going places, folder sizes, unpacking) and one background-job helper; one size formatter and one stat helper; the tests that depended on timing now wait for events.

## 2026-10-20#02 -- Quick filter, folder history, hotlist, the other panel

- **Quick filter (Ctrl+S, View > Quick Filter):** a field under the list narrows it as you type: a part of a name, or a pattern with `*`, `?` and `[ ]`. Enter goes back to the list and keeps the filter; Esc clears it (a second Esc clears the marks). Marks stay on hidden items, but commands work only on what is shown. A refresh keeps the filter, going to another folder drops it.
- **Folder history, per tab (new Go menu):** Back (Alt+Left or the mouse's back button), Forward (Alt+Right or the forward button), and Folder History... (Alt+Down), a list of the last 100 folders with the current one ticked. A new place cuts off what was forward; switching tabs adds nothing.
- **Hotlist (Ctrl+B):** your pinned folders, numbered, so a digit goes there, and Pin This Folder.
- **The other panel:** Ctrl+Right or Ctrl+Left opens the folder under the cursor in the other panel (the current folder when the cursor is on a file); Ctrl+Shift+O makes it show this folder.
- Fixed on the way: folder sizes arriving while a sort was set no longer lose the cursor's place.

## 2026-10-20#01 -- Safer overwrites and other fixes from the code review

- **Overwrite is safe now.** The older file is moved aside only when the new one is complete and goes to the recycle bin only when the new one is in place, so a copy or move that fails leaves the old file exactly where it was (before, it was already in the bin and you had neither). In the bin it is called `name.dossier-old`.
- **Undo of an overwrite** removes the new file as before, and now tells you where the older file is (in the bin, under that name) so you can restore it.
- **A file that got shorter while it was copied** is an error, not a "done" copy.
- **Copy, move, paste and `%o` are refused while the panel they go to is still opening a slow folder** (they used to go to the folder it showed before).
- **Enter opens only archives by name** (`.zip .7z .rar .tar ...`) as folders; Word, Excel, epub, jar and cbz files open with their program. **Ctrl+PageDown (View > Open as Archive)** looks inside any file whose content is an archive.
- **Read-only files can be deleted permanently** (the attribute is cleared, as Explorer does).
- **A drive root or an empty path can no longer be copied, moved or deleted as one item**, and a source written with a trailing slash is copied as the folder it names instead of pouring its contents into the destination.

## 2026-10-19#04 -- Copying many folders no longer freezes the window

- Copy, move and paste first read every folder you chose to make the plan. That ran on the window's own thread, so a big selection froze it (58,000 items took 3.5 s here; a slower disk or a network share took far longer). The plan is now made in the background: the window stays alive, a box with the number of items found and a Cancel appears when it takes a moment, and the confirmation comes when the plan is ready.
- Cancelling stops the planning and changes nothing. Closing the window cancels it too.

## 2026-10-19#03 -- Folder sizes on request

- A sigma button (**Σ**) at the right of the address field, View > Folder Sizes, and Alt+Shift+Enter add up whole folder trees: the marked folders of the panel, or every folder in the list when none is marked. The Size column then shows each folder's size instead of DIR, sorts by it, and the marked total in the status line counts it.
- It runs in the background with a box that shows the folder, how many are done and the total so far, with Cancel. Links are not followed, a folder that cannot be read is counted and skipped, and the status line says how many files and folders were added up.
- The sizes belong to that listing: a refresh shows DIR again, and pressing the button adds them up afresh.

## 2026-10-19#02 -- Click the parts of the address

- The address field shows the path as parts: `C:` > `Temp` > `Export`. A click on a part goes to that folder and stands on the folder you came out of; a middle click opens it in a background tab. A long path folds its left parts into a `...` button with a menu.
- A click on the empty end of the field, a double click, or Ctrl+L (View > Edit the Path) turns it into text to type into; Enter goes there, Esc or leaving the field brings the parts back.
- Works inside archives (the way up leaves the archive) and on the Home page.

## 2026-10-19#01 -- The first build number

Dossier is a dual-pane file manager for Windows (primary) and Linux. This is the first numbered build; what it holds so far:

- **Two panels** with a shared selection, folder tabs, a Home page (drives, places, pins, network), a drive selector, the F-key bar, a command line with terminals, and Markdown folder notes as the last row of a list.
- **Viewer (F3) and editor (F4):** any size, encodings, find, vertical selection; regex find and replace, column editing.
- **Copying and moving:** plans with conflict choices, undo, a parallel copy engine for small files, the operating system's own copy for big ones, retries of locked files, a speed limit, speed and time left in the progress box, an operation queue with pause and resume, an optional verify after copy (a checkbox in the confirmation), a flush to the device for removable and network targets, and folders that move across drives.
- **Marking:** Space, Insert, Shift+arrows, Ctrl+Space, Ctrl+click, Shift+click, drag, Ctrl+F by wildcard pattern. Commands use only the marks of the panel they start from.
- **Archives as folders (read-only):** zip, 7z (py7zr), RAR, CAB, ISO, TAR and more (7-Zip).
- **Clipboard:** Ctrl+C, Ctrl+X and Ctrl+V on files, also with Explorer.
- **Looks:** dark and light schemes, two icon sets, the program icon, gold current tab with blue other tabs.
- **A slowness log** (off by default) that records moments the window stalls.
- **New:** this build number, shown in the status line and in Help > About.
