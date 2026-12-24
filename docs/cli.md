# Dossier on the command line

You can use Dossier in a terminal or in a script. Write `dossier`, then a command, for example `dossier ls`. From source, write `python -m dossier` instead of `dossier`.

A command does not open the window. With no command, or with a folder, Dossier opens the window. Both use the same functions, so a command does the same work as the window.

> [!WARNING]
> Run each command that changes files with `--dry-run` first. It shows every step and changes nothing. The command line does not ask you before it deletes or replaces files, and it has no undo.

## What happens to your files

On Windows, deleted and replaced files go to the Recycle Bin (the Trash on Linux and macOS). This page says "the Recycle Bin".

> [!WARNING]
> Make a backup before you work on a network drive, or on a USB stick on Windows. They have no Recycle Bin, so deleted and replaced files are gone for good.

| Command | Where there is a Recycle Bin | Where there is none |
| --- | --- | --- |
| `delete` | Goes to the Recycle Bin | Refuses and does nothing |
| `delete --permanent` | **Gone for good** | **Gone for good** |
| `dups --delete` | Extra copies go to the Recycle Bin | Refuses and deletes nothing |
| `dups --delete --permanent` | Extra copies go to the Recycle Bin | **Gone for good** |
| `compare --sync mirror_...` | Deleted and replaced files go to the Recycle Bin | Refuses if it must delete a file |
| `compare --sync mirror_... --permanent` | Deleted and replaced files go to the Recycle Bin | **Gone for good** |
| `copy` or `move` with `--on-conflict overwrite` or `newer` | The old file goes to the Recycle Bin | **The old file is gone for good**, with only a warning |
| `compare --sync` (all modes) | A replaced file goes to the Recycle Bin | **A replaced file is gone for good**, with only a warning |
| `check --fix --delete-junk` | Junk files go to the Recycle Bin | Nothing is deleted, and the command stops |
| `check --fix --delete-junk --permanent` | Junk files go to the Recycle Bin | **Gone for good** |

So `--permanent` does not mean the same everywhere. With `delete` it deletes everything you name for good. With `dups`, `compare` and `check` it only allows deletes where there is no Recycle Bin.

Read [What happens to your files](files-and-undo.md) for the same facts about the window.

## Rules for every command

- **Preview:** each command that changes files has `--dry-run`. The exceptions are `link`, `register` and `unregister`.
- **Taken names:** `copy` and `move` skip a name that is taken, unless you use `--on-conflict`.
- **Output:** results go to standard output. Progress and warnings go to standard error, and `-q` hides them.
- **`--json`:** prints one JSON document and nothing else on standard output, for scripts. It holds `command`, `results`, `warnings`, `errors` and a summary.
- **`-o FILE` or `--output FILE`:** writes the result to a file, which is complete when the program ends. Use it when a script cannot read the output of a windowed program.
- **Wildcards:** Dossier expands names such as `*.jpg` itself. A name that exists is used as it is, so `[` in a real name is not a pattern.
- **Servers:** SFTP, SCP, WebDAV and FTP work only in the window, because they need a login.
- **Help:** `dossier <command> --help` shows every option.

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Everything went well |
| `1` | Some items failed, or a check found problems |
| `2` | A mistake in the command, or a path that does not exist |
| `70` | An error in Dossier. The details are on standard error |
| `130` | You pressed Ctrl+C |

## Look at files

### ls

`dossier ls [path] [-l | --long]` lists a folder or what is inside an archive. Folders come first, and `img2` comes before `img10`. `-l` adds size and date.

### info

`dossier info path... [--bytes]` shows what Dossier knows about each file or folder. That is the size, times, tags and what is inside:

- audio: tags and technical facts
- comics: the ComicInfo
- video: the tracks
- photos: the EXIF details

`--bytes` writes sizes in bytes.

### find

```
dossier find folder [--name N] [--text T] [--regex] [--case] [--kind files|folders|both]
             [--min-size S] [--max-size S] [--newer D] [--older D]
             [--no-subfolders] [--skip NAMES] [--tag X] [--limit N]
```

This searches a folder and its subfolders, and prints one path on each line.

- **Names:** `report`, `*.jpg;*.png`, or `!*.tmp` to leave out.
- **Text:** `--text` finds files that contain a text. `--regex` reads it as a regular expression, and `--case` compares capital letters exactly.
- **Sizes:** `10K`, `1.5M`, `2G`.
- **Dates:** `2024-05-17` or `2024-05-17 10:30`.
- **`--tag`:** you can use it more than once.
- **`--skip "node_modules;.git;build*"`:** does not search or list those folders. A plain name must be the whole name; `*` and `?` make a pattern.
- **`--limit`:** stops after this many results (100000 if you do not set it).

### checksum

`dossier checksum path... [-a | --algorithm md5|sha1|sha256|sha512]` prints one `hash *name` line for each file. The format is that of `sha256sum`, and the default is `sha256`.

`--check LISTFILE` checks the files that such a list names. Names are relative to the list. It prints `ok`, `FAILED` or `missing` for each file, and any problem gives exit code 1. The command writes nothing next to your files.

## Copy, move and delete

### copy, move

> [!WARNING]
> Check the destination with `--dry-run` first. `--on-conflict overwrite` and `newer` replace old files. An old file goes to the Recycle Bin, or is gone for good where there is none.

```
dossier copy path... destination [--on-conflict skip|overwrite|keep-both|newer] [--create] [--verify] [--dry-run]
dossier move path... destination [--on-conflict skip|overwrite|keep-both|newer] [--create] [--dry-run]
```

The last path is the destination folder. `--create` makes it if it does not exist. `--on-conflict` says what to do when a name is taken:

- **`skip`** (the default): leaves the old file and does not copy yours.
- **`overwrite`**: replaces the old file.
- **`newer`**: replaces the old file only if yours is newer.
- **`keep-both`**: gives your file a new name.

`--verify` reads every copy back and compares it with the original.

### delete

> [!WARNING]
> Check the list with `--dry-run` first. `--permanent` deletes everything you name for good, also on drives with a Recycle Bin.

`dossier delete path... [--permanent] [--dry-run]` moves files and folders to the Recycle Bin. If one item is on a drive without a Recycle Bin, the command refuses and deletes nothing. With `--permanent` it deletes them for good.

### dups

> [!WARNING]
> Run `--delete --dry-run` first and read the list. `--delete` deletes every copy but one, without a question.

```
dossier dups folder... [--min-size S] [--name N] [--keep oldest|newest|shortest]
             [--delete] [--permanent] [--dry-run]
```

This finds files with exactly the same content. It compares the size, then the first and last 64 KB, then the whole file. With several folders it also finds what is in more than one of them.

Each group shows the copy that stays (`keep`) and the others (`extra`). `--keep` chooses the copy that stays: the `oldest` (the default), the `newest`, or the one with the `shortest` path. One copy always stays.

`--delete` moves the extra copies to the Recycle Bin. Where there is none, the command refuses unless you add `--permanent`; then those copies are gone for good.

### compare

`dossier compare left right` lists the differences between two folders and changes nothing.

```
dossier compare left right [--by size_time|size|content] [--no-subfolders] [--tolerance SECONDS]
             [--exact-hour] [--same] [--sync MODE] [--permanent] [--dry-run]
```

| Word | Meaning |
| --- | --- |
| `only-left`, `only-right` | The item is only on this side |
| `left-newer`, `right-newer` | The file on this side is newer |
| `different` | Same time, different content |
| `type-differs` | A file on one side, a folder on the other |
| `not-compared` | A link, or an item that could not be read. It is always left alone |

- `--tolerance` says how close two times must be to count as the same (2 seconds if you do not set it).
- A difference of exactly one hour is ignored, because of summer time. `--exact-hour` counts it as a difference.
- `--same` also lists the files that are alike.

> [!WARNING]
> Check the direction with `--dry-run` before you use `--sync`. In `mirror_right`, the left folder decides everything:
>
> - Files that are only on the right are deleted.
> - Files that differ are replaced, also when the right one is newer.
> - If the left folder is empty or wrong, everything on the right is deleted.
>
> `mirror_left` does the same the other way.

`--sync` makes the two folders alike:

| Mode | What it does |
| --- | --- |
| `update_right` | Copies what is new or newer on the left to the right. Deletes nothing |
| `update_left` | The same, from right to left |
| `both` | Copies what is missing, both ways. A newer file replaces an older one. Deletes nothing |
| `mirror_right` | Makes the right side the same as the left. **Deletes and replaces files on the right** |
| `mirror_left` | Makes the left side the same as the right. **Deletes and replaces files on the left** |

If an item was `not-compared`, the exit code of `--sync` is 1.

## Change files

### tag

> [!WARNING]
> Run `--dry-run` first, and make a copy of files on a network drive or a USB stick. The command replaces each file with a new version. The old one goes to the Recycle Bin; where there is none, you cannot count on getting it back.

`dossier tag path... [--set FIELD=VALUE]... [--clear FIELD]... [--dry-run] [--fields]` shows or changes the tags inside files. Give files of one kind:

- **Audio** (mp3, flac, ogg, opus, m4a): title, artist, album, album artist, track, disc, year or date, genre, composer.
- **Comics** (the ComicInfo of a cbz): series, number, count, volume, title, summary, year, month, day, the credits, publisher, genre, tags, language, age rating, manga, web.

Without `--set` or `--clear` it prints the tags.

- `--set title=New` changes a field. `--clear title` (or `--set title=`) removes it.
- Name a field by its key or its label, in small or capital letters: `album-artist`, `Series`, `year`. `--fields` lists them.
- Only the fields you name change. Cover art, lyrics and tags that Dossier does not know stay as they are.
- A value that is already there is not written again.

Dossier makes the new version beside the file, reads it back and checks it, and only then puts it in place. If a file cannot be changed, the command gives the reason and continues with the others.

### touch

> [!WARNING]
> Run `--dry-run` first and keep the list. It shows the old and the new values. This command keeps no copy of the old dates, and you cannot undo it.

```
dossier touch path... (--set DATE | --shift TIME | --from-file PATH | --from-exif | --copy-from FIELD)
             [--modified] [--accessed] [--created] [-r] [--no-folders]
             [--readonly on|off] [--hidden on|off] [--system on|off] [--archive on|off] [--dry-run]
```

This changes dates and attributes of many items at once.

- `--set` gives the date.
- `--shift` moves the dates: `+2h`, `-1d`, `1d2h30m`.
- `--from-file` takes the date of another item.
- `--from-exif` takes the date when a photo was taken.
- `--copy-from created` copies one date of an item into its others, for example the creation date into the modified date.
- `--modified` is the default date to change. `--created` works only on Windows.
- `-r` (`--recursive`) also changes what is in the folders. It does not follow links. `--no-folders` leaves the dates of the folders alone.

Dossier can also change read-only files and folders. The attributes hidden, system and archive exist only on Windows.

### link

`dossier link target link [--kind symlink|junction|hardlink] [--relative]` makes a link. It never replaces anything: if the name is taken, it refuses.

- **symlink:** holds a path to a file or a folder. On Windows it needs Developer Mode or an administrator.
- **junction** (only on Windows): shows another folder of the same computer. It needs no special right.
- **hardlink:** a second name for the same file on the same drive. It does not work for folders.

`--relative` makes a symlink that stores the path from its own folder. It still works when you move both together.

If `link` is a folder that exists, the new link goes into that folder and gets the name of its target. `dossier info` shows where a link points, if it is broken, and how many names a file has.

### check

> [!WARNING]
> Run `check` without `--fix` first, then with `--fix --dry-run`. `--fix` renames, moves or deletes files without a question.

```
dossier check folder... [--deep] [--only RULE] [--list]
             [--fix [--delete-junk [--permanent] | --quarantine [--quarantine-folder FOLDER]]] [--dry-run]
```

This looks for files with problems. It changes nothing unless you add `--fix`. It finds:

- empty files and empty folders
- junk (`Thumbs.db`, `~$` files, files that were only partly downloaded)
- names that cause problems on Windows: a space or a dot at the end, characters that are not allowed, broken accents, paths over 259 characters
- names that differ only in capital letters
- broken links and dates in the future
- a `.cbz` file that is really a rar
- subtitles without a video

Each problem is an error, a warning or a note. With errors or warnings the exit code is 1.

- `--deep` also reads every zip-based file (zip, cbz, epub, docx and others) completely and tests its checksums.
- `--list` names the checks. `--only` runs only the ones you name.

`--fix` does one of these three things:

- **`--fix`** alone renames files with bad names. If the new name is taken, the file is left alone and named in a warning.
- **`--fix --delete-junk`** deletes only the junk files. Where there is no Recycle Bin, it deletes nothing unless you add `--permanent`. Then the files are gone for good. Use the Health window for empty folders and broken links.
- **`--fix --quarantine`** moves empty files and damaged zips into a quarantine folder. That is `<drive>:/Temp/Quarantine` on each drive, or the folder you give with `--quarantine-folder`. Files keep their folder path there, so you can put them back.

## Windows: Open with

### register, unregister

These commands work only on Windows.

`dossier register [group...]` offers Dossier under **Open with** in Windows. It does the same as the switches in **Settings > Opening Files** and the choices in the installer. Without a group it registers all of them:

| Group | File types |
| --- | --- |
| `picture` | jpg, png, gif, webp, bmp, tiff, heic, svg |
| `text` | txt, md, log, ini, cfg, json, xml, yaml, csv, ps1, inf |
| `document` | docx, doc, odt, rtf, epub |
| `sheet` | xlsx, xls, ods, csv, tsv, sqlite |
| `pdf` | pdf |

`dossier unregister [group...]` removes exactly what `register` wrote. It also puts back the default that `--default` replaced.

> [!WARNING]
> Use `--default` and `--machine` only when you want this change. `--default` changes which program a double-click opens. `--machine` changes it for every user of the computer. To go back, run `dossier unregister`, with `--machine` if you used it.

- **`--machine`:** writes for every user (`HKEY_LOCAL_MACHINE`). It needs an administrator.
- **`--default`:** a double-click then opens Dossier. The old default is kept beside it as `Dossier.Previous`.
  - A program that you chose with **Always** in Windows still wins. The command says for which file types.
  - A csv file opens in the notepad, because it is in two groups.
- **`--exe PATH`:** the `dossier.exe` to start (this program if you do not set it). From source you must give it.
- **`--reg-file FILE`:** writes a `.reg` file (UTF-16, for `reg import`) and does not touch the registry. It cannot keep an old default, because it never reads the registry.
- **`--root KEY`:** with `--reg-file`, the key that stands for `SOFTWARE`. The default is `HKEY_CURRENT_USER\Software`, or `HKEY_LOCAL_MACHINE\SOFTWARE` with `--machine`.

An example for people who build a Windows rescue disk, with the SOFTWARE part of its registry loaded as `HKLM\PE_SOFT`:

```
dossier register --machine --default --exe "X:\Program Files\Dossier\dossier.exe" --reg-file dossier-assoc.reg --root HKEY_LOCAL_MACHINE\PE_SOFT
reg import dossier-assoc.reg
```

## Open one part of Dossier

These commands open a window. They print no results.

### edit

`dossier edit file [file...]` opens only the notepad (the editor of **F4**), without the file manager. Each file gets its own tab. If a notepad is already open this way, the files open there.

A file that does not exist opens empty, and Dossier makes it when you save. Its folder must exist.

### view

`dossier view [--glass LOOK] [--scheme SCHEME] file...` opens only the viewer, without the file manager.

- **One picture:** also shows the other pictures of its folder.
- **Several pictures:** shows only those.
- **A folder:** starts with its first picture.
- **Any other file:** opens in the viewer of **F3**, for example `dossier view report.docx`. **F4** there opens the notepad.

For the next picture, press **Right**, **Page Down** or **Space**. For the previous one, press **Left**, **Page Up** or **Backspace**. The mouse wheel works too, and **Esc** closes the viewer. A bar with buttons appears when you move the mouse.

> [!WARNING]
> Do not press **Delete** in the picture viewer unless you want to delete the picture. It goes to the Recycle Bin without a question. On a drive without a Recycle Bin, Dossier asks first.

`--glass` says how much of the desktop shows through:

- `frosted` (the default): a blurred picture of the screen under a dark layer.
- `dim`: the desktop, sharp but darker.
- `solid`: nothing shows through.
- A number from 0 to 100: 0 is solid. You can write both, as in `frosted:60`.

If the computer cannot show a look, Dossier uses the next simpler one. A remote desktop always gets `solid`. Without `--glass`, Dossier uses your choice in **Settings > Appearance > Picture Viewer Glass...**.

`--scheme` is `auto`, `roda`, `light`, `dark`, `metal-light` or `metal-dark`. `--blur snapshot|acrylic|plain` and `--tint RRGGBB` are experiments for the `frosted` look.

You can open the same viewer in the window with **File > Preview > View as Glass**.

### open

`dossier open file` opens one file in the part of Dossier that fits it. Pictures, documents, spreadsheets and PDFs open in the viewer. Text files, csv and tsv open in the notepad. A folder or any other file opens in the file manager.

### quit

> [!WARNING]
> Wait until copies and moves are complete before you use `quit`. It stops them without a question.

`dossier quit` closes every open Dossier window of yours, also the notepad and the viewer. `dossier exit` and `dossier --quit` do the same.

- Panels and tabs are kept for the next start.
- Dossier offers a stopped copy or move again only if you ticked **Remember copies, moves and deletes that were not finished...**. This is in **Settings > Copy and Move Settings...**.
- If a notepad has text that is not saved, that Dossier stays open. The command names the files and ends with exit code 1.
- If nothing is open, the command says so and ends with 0.

Dossier 0.12 and older do not know this command. On Windows they get an ordinary request to close, and ask about unsaved text as usual. This does not happen when `REDACTOR_CONFIG_DIR` points to other settings.

### mcp

`dossier mcp` starts the server for an AI assistant. The program of the assistant starts it for you. It is off until you switch it on in **Settings > Assistant Access...**. See [Use an AI assistant with Dossier](assistant.md).

## Examples

> [!WARNING]
> The examples with `--dry-run` change nothing. Read their result before you run them again without it.

```
dossier find D:\Photos --name "*.jpg" --min-size 5M --newer 2024-01-01 --json -o big.json
dossier dups D:\Photos E:\Backup --keep oldest --delete --dry-run
dossier compare D:\Music E:\Music --by content
dossier compare D:\Music E:\Music --sync update_right --dry-run
dossier copy D:\Music\*.flac E:\Music --on-conflict newer --verify --dry-run
dossier checksum D:\Archive\* > sums.txt
dossier checksum --check sums.txt
```

In a batch file, write `%%` for a normal `%`.
