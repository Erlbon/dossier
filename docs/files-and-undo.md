# What happens to your files

This page tells you what Dossier does with a file when you delete it, replace it or move it. It also tells you what you can bring back.

On Windows the place for deleted files is the Recycle Bin (the Trash on Linux and macOS). This page says "the Recycle Bin".

## In short

| What you do | Drive with a Recycle Bin | Server, network drive, or USB stick on Windows | Undo (Ctrl+Z) |
| --- | --- | --- | --- |
| Delete | The file goes to the Recycle Bin | Gone for good | No |
| **Delete Permanently** (Shift+F8) | Gone for good | Gone for good | No |
| Replace (overwrite) a file | The old file goes to the Recycle Bin | The old file is gone for good | No |
| Copy | Your files stay where they are | Your files stay where they are | No |
| Move on the same drive | The file only changes its place | The file only changes its place | Yes |
| Move to another drive | Copied, checked, then removed from the old place | Copied, checked, then removed from the old place | No |
| Rename | The file only changes its name | The file only changes its name | Yes |

## Drives without a Recycle Bin

> [!WARNING]
> Make a backup before you delete or replace files on these drives. Deleted and replaced files there are gone for good, and Dossier cannot bring them back.
>
> - servers (SFTP, SCP, WebDAV, FTP and cloud services)
> - network drives and shared folders
> - on Windows: USB sticks and memory cards

An external hard disk normally has a Recycle Bin. On Linux, a USB stick has a Trash of its own.

Some cloud services keep a deleted file for a time in their own bin: Google Drive, OneDrive, Dropbox and Box. Dossier cannot bring the file back from there. Use the website of the service.

In the window, Dossier always asks first and says that the files will be gone for good. On the [command line](cli.md) there is no question.

## Delete

**F8** and the **Delete** key ask you first. The question says whether the files go to the Recycle Bin or are gone for good.

To bring a file back from the Recycle Bin:

1. Open the Home page (**Alt+Home**).
2. Open the Recycle Bin.
3. Right-click the file and choose **Put Back**.

> [!WARNING]
> Check the list before you use **Delete for Good...** or empty the Recycle Bin. After that, the files cannot be brought back.

In the picture viewer, **Delete** sends the picture to the Recycle Bin without a question. On a drive without a Recycle Bin it asks first.

## Copy and move

> [!WARNING]
> Look at both panels before you press **F5**, press **F6** or drop files with the mouse. The work starts at once. Dossier asks only about names that are taken, and before it replaces files for good.

- To see a box with the destination first, press **Ctrl+F5** or **Ctrl+F6**.
- To see a question before each drop, open **Settings > Copy and Move Settings...**. Tick **Show the confirmation box before a drop copies or moves files**.
- To make a list and start it later, press **Shift+F5** or **Shift+F6**. The list is in **Planned Operations** (**Ctrl+F3**).

When you move files to another drive, Dossier copies them first. It removes the originals only after the copies are complete.

## When a name is taken

Dossier shows a list with one row for each file, and you choose:

- **Overwrite:** your file replaces the old one.
- **Skip:** nothing changes.
- **Keep both:** your file gets a new name.

> [!WARNING]
> Check each row before you continue. When your file is newer, the row starts as **Overwrite**.

The old file stays until the new one is complete. If the copy fails, the old file is still there. Then the old file goes to the Recycle Bin, where it is called `<name>.dossier-old`. On a drive without a Recycle Bin it is deleted for good.

If the old file cannot go to the Recycle Bin, it stays in the folder with the ending `.dossier-old`.

## Make two folders alike

**Tools > Compare > Folders and Synchronize...** copies files between two folders until they are alike.

> [!WARNING]
> Check the direction before you press **Synchronize**. The two choices that make one side "the same as" the other do three things on that side:
>
> - They delete everything that is only there.
> - They replace files that are different, also when the file there is newer.
> - If the other folder is empty or wrong, they delete everything.

The other choices never delete, and they never replace a newer file with an older one. The question before the start says how many files will be copied, replaced and deleted.

## Duplicates

**Tools > Find Duplicate Files...** marks the extra copies. Then you delete them with the ordinary Delete, which asks you first.

**Replace with Clones** keeps every file name, but the copies then share the same space on the disk.

## Tags, zip files and text files

- **Tags:** Dossier makes a new file, checks it and puts it in place of the old one. The old file goes to the Recycle Bin.
- **Zip files:** each change writes the whole zip again. The old zip goes to the Recycle Bin.
- **Text files:** when you save in the editor (F4), the new text replaces the old text. The old text is not kept.

> [!WARNING]
> Make a copy before you change tags or zip files on a drive without a Recycle Bin. The old file is deleted for good.

## Dates, attributes and permissions

> [!WARNING]
> Write down the old values first if you need them. Undo does not bring back dates, attributes or permissions.

## Quarantine

**Shift+F7** moves files to a quarantine folder and deletes nothing. The folder is `\Temp\Quarantine` on the same drive. To bring the files back, use **Tools > Quarantine > Put Back**.

## Undo

**Ctrl+Z** undoes only these changes:

- a rename
- a move on the same drive that did not replace a file
- a new folder that is still empty

Dossier remembers the last 20 of these changes. It forgets them when you close the window.

Undo does **not** cover:

- a copy, a delete or a replaced file
- a move to another drive
- changes to tags, dates, attributes and permissions
- anything done on the [command line](cli.md)
- changes that an [AI assistant](assistant.md) made without asking you
