# Dossier

Dossier is a file manager with two panels, for Windows, Linux and macOS. It shows your drives, servers, cloud services and archives as ordinary folders. Everything is built in, so there are no plug-ins to find or update.

Screenshots: [erlbon.github.io/dossier](https://erlbon.github.io/dossier/)

## Download

Get the newest version from the [release page](https://github.com/Erlbon/dossier/releases/latest).

| System | File | What it is |
| --- | --- | --- |
| Windows | `dossier-setup.exe` | The installer. It installs Dossier for you alone and needs no administrator. |
| Windows | `dossier.exe` | The whole program in one file, with nothing to install. It takes about three seconds to start. |
| macOS | `dossier-mac-arm64-....zip` | For Macs with Apple silicon (M1 or newer). |
| Linux | `dossier-linux-x86_64-....tar.gz` | Unpack it, then start `./dossier/dossier`. |

- **Windows:** Dossier is not signed, so Windows can show a "Windows protected your PC" message. Press **More info**, then **Run anyway**.
- **macOS:** Dossier is not signed by Apple. The file `how-to-open.txt` in the zip shows how to open it the first time.
- **Linux:** if Dossier does not start, install one package: `sudo apt install libxcb-cursor0`.

## What it can do

- **Careful changes:** Dossier works out every change before it starts. It asks about each name that is taken, and never replaces a file you did not choose.
- **Servers as folders:** SFTP, SCP, WebDAV, FTP, Google Drive, and OneDrive, Dropbox, S3 and others through the free program rclone.
- **Tailscale:** the devices in your private Tailscale network are on the Home page.
- **Folder notes:** the `README.md` of a folder is shown below its files.
- **AI assistant:** an assistant can look at folders you choose and propose changes. This is off until you switch it on.
- **Files:** copy, move, rename, delete, search, find duplicates, compare folders and make two folders alike.
- **Archives as folders:** open zip, 7z, RAR, ISO and tar files, and change zip files.
- **Viewer and editor:** text, pictures, PDF, documents, spreadsheets and Markdown.
- **Tags:** read the tags of music, comics, video and photos, and change those of music and comics.
- **Health check:** find damaged zips, empty files, bad names and junk files.
- **Command line:** the same work in a terminal or a script.

The full list is in [What Dossier can do](https://github.com/Erlbon/dossier/blob/main/docs/features.md).

## What you need

- Windows 10 or 11, a Mac with Apple silicon, or 64-bit Linux (Debian 12, Ubuntu 22.04 or newer).
- For RAR, ISO, tar and most other archives: 7-Zip or NanaZip. Dossier opens zip and 7z files itself.

## Before you delete or replace files

> [!WARNING]
> Make a backup of important files before you use Dossier on them.
>
> - **Delete** moves files to the Recycle Bin (the Trash on Linux and macOS). A replaced file goes there too.
> - **Servers, network drives and USB sticks on Windows have no Recycle Bin.** There, deleted and replaced files are gone for good.
> - **Undo (Ctrl+Z) covers only renames, moves on the same drive and new empty folders.** It does not bring back deleted or replaced files.

Read [What happens to your files](https://github.com/Erlbon/dossier/blob/main/docs/files-and-undo.md) before you work on a server or a network drive.

## First steps

1. Start Dossier. The left panel and the right panel each show one folder.
2. Press **Tab** to go to the other panel.
3. Open the folder to copy from in one panel, and the folder to copy to in the other.
4. Press **Space** on each file you want. This marks the file.
5. Press **F5** to copy the marked files to the other panel.

> [!WARNING]
> Look at both panels before you press **F6** (move) or **F5** (copy). They start at once, and Dossier asks only when a name is taken or a file will be replaced for good. Dragging files with the mouse also starts at once. Press **Ctrl+F6** or **Ctrl+F5** to see a box with the destination first.

These are the most important keys. On a Mac, press Cmd where this page says Ctrl.

| Key | What it does |
| --- | --- |
| **F1** | Shows all keys |
| **F2** | Renames |
| **F3** | Views the file |
| **F4** | Edits the file |
| **F5** / **F6** | Copies / moves to the other panel |
| **F7** | Makes a new folder |
| **F8** or **Delete** | Deletes, after a question |
| **Ctrl+Z** | Undoes a rename, a move on the same drive or a new empty folder |
| **Ctrl+K** | Finds any command by name |

To add a server, open **Network > Add Server...**. A new server is read-only until you change that in its settings.

## Updates

- **Windows:** choose **Help > Check for Updates...**. Dossier downloads the new version, checks it, installs it and starts again.
- **Linux and macOS:** the same menu item tells you about a new version and gives you the link. Download and unpack it yourself.

Dossier looks for updates by itself only if you switch on **Help > Check for Updates Once a Day**.

## More pages

- [What happens to your files](https://github.com/Erlbon/dossier/blob/main/docs/files-and-undo.md): delete, replace, Undo and drives without a Recycle Bin.
- [What Dossier can do](https://github.com/Erlbon/dossier/blob/main/docs/features.md): the full list of functions.
- [Dossier on the command line](https://github.com/Erlbon/dossier/blob/main/docs/cli.md): all commands and options.
- [Use an AI assistant with Dossier](https://github.com/Erlbon/dossier/blob/main/docs/assistant.md): what it can do, and how to set it up.
- [What changed](https://github.com/Erlbon/dossier/blob/main/CHANGELOG.md): every version, with dates.
- [For developers](https://github.com/Erlbon/dossier/blob/main/docs/DEVELOPING.md): run from source, build and test.

## Help and contact

Questions, bugs and ideas: [open an issue](https://github.com/Erlbon/dossier/issues).

For a security problem, do not open an issue. Follow the [security page](https://github.com/Erlbon/.github/blob/main/SECURITY.md).

## Licence

Dossier is free software under the [GPL-3.0-or-later](https://github.com/Erlbon/dossier/blob/main/LICENSE) licence. It is not sold. The icons and fonts it uses are listed in the [credits](https://github.com/Erlbon/dossier/blob/main/CREDITS.md).
