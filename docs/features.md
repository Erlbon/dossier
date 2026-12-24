# What Dossier can do

This page lists the functions of Dossier. For the first steps, see the [README](../README.md).

All functions are built in. There are no plug-ins to find, install or update.

> [!WARNING]
> Read [What happens to your files](files-and-undo.md) before you delete, replace or move files. On servers, network drives and USB sticks on Windows, deleted and replaced files are gone for good.

## Panels and files

- Two panels, each with tabs. You can mark files in either panel. A command works on the marks of the panel you start it from.
- **View > Window** changes between two layouts: **Commander** (two panels) and **Explorer** (one panel). You can also start with `dossier --explorer "<folder>"`.
- The keys are **F3** view, **F4** edit, **F5** copy, **F6** move, **F7** new folder and **F8** delete. **F1** shows all keys.
- You can also drag and drop files, and use the clipboard (Ctrl+C, Ctrl+X, Ctrl+V), also with other programs.
- Dossier works out every copy, move, rename and delete before it starts. It asks about each name that is taken.
- Dossier can read a copy back and compare it with the original.
- You can undo renames, moves on the same drive and new empty folders. Nothing else has an undo.

## Home page

The Home page (**Alt+Home**) shows:

- your drives, with a light that shows if each drive answers
- your own folders, and the folders you pinned
- network shares and servers
- the devices in your Tailscale network, with their shared folders
- the Recycle Bin (the Trash on Linux and macOS)

## Servers and cloud services

- **Servers:** SFTP, SCP, WebDAV, FTP and FTPS.
- **Google Drive:** you sign in with your browser.
- **Other cloud services:** OneDrive, Dropbox, S3, Backblaze B2 and about 60 more work through the free program rclone. Dossier offers to download rclone when you need it.
- **Read-only:** OPDS book catalogues and Subsonic music servers.
- **Network drives:** you can give a network share a drive letter.

A new server is read-only until you change that in its settings.

## Share a folder on your network

This function is an experiment. It is off until you switch it on.

> [!WARNING]
> Share only a folder that other people are allowed to read. A new share starts as **Everyone on the network**, **Read only**. If you choose **Read and change**, other people can also change and delete your files.

1. Switch on **Settings > Drives and Sharing > Allow Sharing Folders (Experimental)**.
2. Open the folder and choose **Network > Share This Folder...**.
3. Choose who can use the folder, and what they can do.
4. On Windows, answer **Yes** when Windows asks for administrator rights.

To stop, open **Properties** of the folder, go to the **Sharing** tab and press **Stop Sharing**.

## Archives

- Dossier opens zip and 7z files as folders. For RAR, ISO, tar and others, install 7-Zip or NanaZip.
- You can change a zip file directly: add, rename and delete what is inside.
- You can pack files, unpack archives and convert an archive to zip.

## Find and compare

- Search by name, size, date and text.
- Find duplicate files, and compare two files or two folders.
- Make two folders alike.
- Rename many files at once.
- Make and check checksums.
- Save a set of marked files and use it again.

## View and edit

- **Text:** files of any size and any encoding, also with column selection.
- **Pictures:** in the panel, or over the full window with **File > Preview > View as Glass**. Photo details (EXIF) are shown too.
- **Other files:** documents, spreadsheets, PDF, Markdown, and any file as hexadecimal codes.
- **Editor (F4):** for text files.
- **Tags:** columns and **Properties** show the tags in music, comic and video files. You can change them in mp3, flac, ogg, opus, m4a and cbz files.
- **Your own tags:** you can put your own tags on files.

## Health check

**Tools > Check Folder Health...** and the command `dossier check` find:

- junk files, empty files and empty folders
- names that Windows or other systems cannot use
- files with the wrong ending
- damaged zip files

Dossier shows each repair before it does anything. It can move damaged files to a quarantine folder and delete nothing.

## Folder notes and layouts

- A `README.md` or `about.md` in a folder is shown below the list of files.
- Dossier can remember how each folder is shown.

## Command line and AI assistant

- [Dossier on the command line](cli.md) has commands such as `ls`, `find`, `copy`, `dups` and `compare`.
- [Use an AI assistant with Dossier](assistant.md) explains how an assistant can look at your files and propose changes. It is off until you switch it on.

## Looks

- Choose light, dark or the colours of your system.
- Choose one of two icon sets, or use your own icons.
- Choose the fonts, and bold text on or off.
- Drag the bars (programs, function keys, command line) to the place you want.

## Where Dossier keeps its settings

Dossier keeps its settings in your user profile, in a text file with the name `dossier.ini`. It does not keep settings in the Windows registry.

Only one thing goes into the registry: the entries that offer Dossier under **Open with** in Windows. You choose them in the installer or in **Settings > Opening Files**.
