# Use an AI assistant with Dossier

An AI assistant, such as Claude, can look at your files through Dossier and propose changes. The assistant's program talks to Dossier through a local MCP server (Model Context Protocol). MCP is a standard way to give an assistant tools.

This is off until you switch it on.

> [!WARNING]
> Add only folders that you are willing to share with the assistant. It can read the names and the text of every file in them. The assistant's program can send that to the company that runs the assistant.

## What the assistant can and cannot do

| | You allow nothing more | You allow changes | You also let it work without asking |
| --- | --- | --- | --- |
| See names, sizes, dates and tags in your listed folders | Yes | Yes | Yes |
| Read text and tags inside files on this computer | Yes | Yes | Yes |
| Mark files in the Dossier window | Yes | Yes | Yes |
| Write reports in Dossier's own folder | Yes | Yes | Yes |
| Copy, move and rename files | No | After you press **Run** | **Yes, without asking** |
| Move files to the Recycle Bin | No | After you press **Run** | **Yes, without asking** |
| Replace files | No | After you press **Run** | No |
| Delete files for good | No | After you press **Run** | After you press **Run** |

The assistant can never:

- use a folder that you did not list
- look inside archives
- change the tags inside files, or write folder notes
- run programs
- connect to a server that you did not save and list
- change files on a server that is read-only

On Windows, deleted files go to the Recycle Bin (the Trash on Linux and macOS). Servers, network drives and USB sticks on Windows have none. Read [What happens to your files](files-and-undo.md).

## Set it up

1. In Dossier, open **Settings > Assistant Access...**.
2. Tick **Let an assistant use Dossier**.
3. Press **Add a Folder...** and choose a folder. Do this for each folder it can look into.
4. Press **Copy the Setting**, then press **Save**.
5. Put the copied setting into the settings of the assistant's program.
6. Ask the assistant to call `list_roots`. It then tells you which folders it can see.

- **Claude Desktop:** the setting goes into the `mcpServers` part of its configuration file.
- **Claude Code:** use `claude mcp add`.

The setting starts `dossier.exe mcp`, or `python -m dossier mcp` from source. When you change something in Dossier later, it works from the next call of the assistant.

**Add the Panels' Folders** adds the folders that the two panels show now. This also works for a folder on an SFTP or SCP server. You can list up to 50 folders.

**The most of a file it can read in one call** is 256 KB if you do not change it. You can choose from 4 KB to 1 MB.

## Let it propose changes

> [!WARNING]
> Read every change before you press **Run**. A proposed change can replace files, and it can delete files for good. Dossier cannot bring these files back.

1. Open **Settings > Assistant Access...**.
2. Tick **Let it propose changes to files (copy, move, rename, delete). Each one still needs your OK.**
3. Press **Save**.

The assistant then sends each change to the Dossier window. The window makes the plan again itself, checks your folders again and shows the change in words. If something is different now, it tells you.

- **Run** starts the change. **Cancel** stops it.
- If you do not answer in three minutes, nothing changes. If you press **Run** later, nothing happens.
- If the window is not open, nothing changes.

## Let it work without asking

> [!WARNING]
> Leave this off unless you have a backup of the folders you listed. The assistant can then move, rename and copy files without asking you. It can also move whole folders to the Recycle Bin. **Ctrl+Z** does not undo these changes.

1. Open **Settings > Assistant Access...**.
2. Tick **Let it carry out its own plans without asking (for when you are away from this computer)**. This works only when changes are allowed.
3. Press **Save**.

The assistant can then change files also when the Dossier window is closed. These limits still hold:

- It stays inside the folders you listed.
- It never replaces a file. It leaves that step out and reports it.
- It never deletes for good. That change waits in the window until you press **Run**. If the window is closed, nothing is deleted.
- A read-only server stays read-only.

The next time you use the window, Dossier shows a list: **Done by the assistant while you were away**.

To bring files back, open the Recycle Bin on the Home page and choose **Put Back**. To reverse a move or a rename, use the list and move the files back yourself.

## How your files are protected

- **Folders:** Dossier follows every path to its real place first, also through links. The place must be inside a folder you listed.
- **Servers:** only SFTP and SCP servers that you saved. You must have approved the host key of the server before.
- **Passwords:** the assistant's settings hold no password. Dossier logs in with a key file, an SSH agent or a password that you stored in the password store of your system.
- **Text inside files:** a file can hold false instructions for an assistant. Dossier marks such text as `untrusted_content` and tells the assistant not to follow it. The assistant can still make mistakes, so read what it proposes.
- **Log:** Dossier writes down each call: the tool, the file names, and if it worked. It never writes the content of files. The log holds at most about one megabyte.
- **Network:** Dossier opens no network port for the assistant. The assistant's program starts `dossier mcp` and talks to it directly.

You can switch the log off with **Keep a log of every call it makes (file names, never contents)**. **Open the Log** and **Clear the Log** are in the same window.

Dossier and the server share a few small files in one folder. On Windows it is `%LOCALAPPDATA%\Dossier\assistant`.

### Names of the settings

The settings are in the file `config.json` in that folder. Change them in the window.

| Name in the file | Setting in the window | Default |
| --- | --- | --- |
| `enabled` | **Let an assistant use Dossier** | off |
| `roots` | The list of folders | empty |
| `allow_file_changes` | **Let it propose changes to files...** | off |
| `act_unattended` | **Let it carry out its own plans without asking...** | off |
| `log_calls` | **Keep a log of every call it makes...** | on |
| `max_read_kb` | **The most of a file it can read in one call** | 256 |
| `servers` | The saved servers of the folders you listed, without passwords. Dossier fills this in | empty |
| `ssh_folder` | The folder with the host keys you approved. Dossier fills this in | empty |

## Tools

This part is a reference. The names are the ones that the assistant uses.

### Look at files

- `list_roots`: the folders you listed, and whether changes are allowed.
- `list_folder`: the files and folders in a folder.
- `stat`: size, times and tags of one item.
- `read_text`: the text of a file, from the start or from a given place. Only for files on this computer.
- `read_metadata`: the tags and facts inside audio, comics, video and photos. Only for files on this computer.
- `read_notes`: the notes of a folder (`about.md`, `README.md` and others).
- `search`: finds files by name, text, size, date and tag.
- `find_duplicates`: files with exactly the same content.
- `compare_folders`: what is different between two folders.
- `list_windows`: the folder of each panel, its tabs and the item under the cursor. Empty when the window is not open.
- `get_selection`: the files you marked, but only those in your listed folders.

Long answers of `list_folder` and `search` come in pages (`offset`).

`compare_folders` treats times within 2 seconds as the same (`tolerance_seconds`). It also ignores a difference of exactly one hour, because of summer time (`ignore_hour`). Long answers come in pages (`offset`, `limit`, `status`). `report` writes every row to a CSV file.

### Mark files

`set_selection`, `add_to_selection`, `remove_from_selection` and `clear_selection` change which files are marked in the window. You see it at once.

> [!WARNING]
> Look at the marked files before you press a key such as **F6** or **F8**. The assistant can change the marks without asking you.

### Reports

These tools read your files. They write only into the `reports` folder of Dossier, next to the log.

- `write_manifest`: a CSV list of every file in a folder, with size, time and SHA-256 checksum. Use it to compare two computers that have no connection, or to check a copy.
- `compare_with_manifest`: compares such a list with a folder or with a second list, by path and checksum. It does not compare times.

`compare_with_manifest` also finds files that were renamed or moved. It can read a CSV file from another program, with the columns `RelPath`, `Length`, `LastWriteUtc` and `SHA256`.

### Long jobs

A long call waits up to 20 seconds (`wait_seconds`). Then it returns a `job_id` and continues in the background.

- `get_job`: how far the job is, and the result when it is ready.
- `cancel_job`: stops a job.
- `list_jobs`: the jobs that run now, and the last ones that ended. The list is gone when the assistant's program closes the server.

> [!NOTE]
> After you press **Run**, `cancel_job` does not stop the change. Stop it in the Dossier window. When the assistant works without asking, `cancel_job` stops the change itself.

### Propose changes

These tools exist only while changes are allowed. A `plan_...` tool shows a preview and changes nothing.

- `plan_copy`, `plan_move`: files and folders into a folder. A name that is taken is skipped, unless `on_conflict` says something else.
- `plan_copy_paths`: copies files to the same places below another folder, and makes the folders that are missing. The paths come from the call or from a report (`from_report`, `statuses`).
- `plan_delete`: to the Recycle Bin, or for good with `permanent`.
- `plan_rename`: a new name for one item.
- `plan_sync`: makes one folder like another (`update_right`, `update_left`, `both`, `mirror_right`, `mirror_left`). The mirror modes also delete files. See [compare](cli.md#compare).
- `discard_plan`: forgets a plan.
- `commit_plan`: asks you to carry out the plan. When the assistant works without asking, it carries out the plan itself.

`commit_plan` returns `done`, `rejected`, `failed` or `timeout`. After `timeout`, nothing was changed. `left_out` lists steps that were not done. The assistant can follow a long change with `get_job`.
