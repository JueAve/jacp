# jacp

Recursive copy with configurable conflict resolution: skip existing files, or overwrite them
by size, modification time or hash. Made for syncing large photo and media trees to
FAT32/exFAT drives and to or from FUSE mounts such as pCloud or Cryptomator.

- **Safe by default:** existing files are never overwritten unless you ask for it.
- **Cheap comparison by content:** `--hash` reads at most 3 MB of each large file, which matters
  when every byte comes from a cloud mount.
- **Careful deletion:** `--delete` and `--delete-only` refuse to run if the source is empty or
  could not be read completely.
- **Atomic copies:** an interrupted run leaves no half-written files under their real names.
- **One Python file:** no required dependencies, Python 3.9 or newer, tested on Linux, Windows
  and macOS.

**Contents:** [Why not rsync?](#why-not-rsync) · [Install](#install) · [Quick start](#quick-start) ·
[Example](#example-back-up-photos-to-a-cloud-mount) · [jacp and rsync on FUSE mounts](#jacp-and-rsync-on-fuse-mounts) ·
[Options](#options) · [Good to know](#good-to-know) · [Exit codes](#exit-codes) ·
[Third-party software](#third-party-software)

## Why not rsync?

If rsync already does what you need, keep using it. It is mature, fast and far more versatile than
jacp, and jacp is not meant to replace it.

jacp was written for a narrower job: keeping large photo, music and video collections in sync
between a computer, FAT32/exFAT drives and cloud mounts such as pCloud. rsync can do most of this
too, but you have to know which options each of these targets needs. jacp makes the cautious choice
the default and covers the special cases of these targets itself.

What sets it apart:

- **Partial hash comparison.** `--hash` compares contents, but reads only the first, middle and last
  MB of files larger than 10 MB. rsync has no such middle way: it compares size and time, size
  only, or the complete contents with `--checksum`.
- **Deleting as a separate step.** `--delete-only` cleans up a backup without copying or overwriting
  anything, so you can preview and run it on its own.
- **Cautious behaviour on FUSE mounts.** Deletion is refused if the source is empty, for example
  because it is not mounted, or could not be read completely. If the destination cannot be read
  completely, nothing is copied, so no existing file is overwritten by mistake. `--hash` does not
  depend on modification times, which some mounts do not keep.
- **Deliberately small.** One Python file, no required dependencies and a short list of options.
  Existing files are never overwritten unless you ask for it, and options that delete have no short
  form.
- **Platform independent, including Windows.** The same file with the same options runs on Linux,
  macOS and Windows 11. On Windows it only needs Python, while rsync usually needs WSL or Cygwin
  there. The automated tests run on all three systems.

It also takes care of FAT32/exFAT: file names with leading or trailing spaces are adjusted and
reported, and names that differ only in upper/lower case do not overwrite each other.

For copies over SSH, partial transfers of large files, or exact copies with symlinks, hard links and
owners, [rsync is the better choice](#when-rsync-is-the-better-choice). The details and measurements
are in [jacp and rsync on FUSE mounts](#jacp-and-rsync-on-fuse-mounts).

## Install

Debian/Ubuntu, with automatic updates through `apt` (set up once):

    sudo install -d /etc/apt/keyrings
    sudo wget -O /etc/apt/keyrings/jacp.asc https://jueave.github.io/jacp/jacp.asc
    echo "deb [signed-by=/etc/apt/keyrings/jacp.asc] https://jueave.github.io/jacp ./" | sudo tee /etc/apt/sources.list.d/jacp.list
    sudo apt update
    sudo apt install jacp

Or install a single version with the `.deb` from the
[latest release](https://github.com/JueAve/jacp/releases/latest):

    sudo apt install ./jacp_VERSION_all.deb

Any system with [pipx](https://pipx.pypa.io/):

    pipx install jacp          # or: pipx install 'jacp[fast]' for faster hashing (xxhash)

Or download `jacp.py` and run it directly: `python3 jacp.py --help`.

## Quick start

    jacp -n -v ~/Photos /media/usb/Photos        # dry run: show what would happen
    jacp ~/Photos /media/usb/Photos              # copy new files, skip existing ones
    jacp -T -P ~/Music /media/usb/Music          # also overwrite if newer, in parallel
    jacp --hash ~/Photos ~/pCloud/Photos         # also overwrite if the content differs
    jacp '~/Downloads/*.AppImage' ~/Apps/        # wildcards work, even when quoted

With a single source directory, its *contents* are copied into the destination. With several
sources or a wildcard, files go into the destination and directories into `DESTINATION/<name>`.

What happens to a file that already exists in the destination is your choice. Pick at most one:

| Option | Overwrites an existing file if | Reads file contents |
|---|---|---|
| *(none)* | never | no |
| `-S`, `--size` | the source is larger | no |
| `-T`, `--time` | the source is more than 5 seconds newer | no |
| `-H`, `--hash` | size or hash differs | up to 10 MB: all, larger: 3 MB |
| `--full-hash` | size or hash differs | all |

## Example: back up photos to a cloud mount

`~/Photos` is the original and `~/pCloud/Photos` is the backup on a FUSE mount. Since the last
backup, you edited `2024/a.jpg`, added `2024/new.jpg`, and deleted `2024/deleted.jpg` and
`old/x.jpg`.

**1. Copy what is new or changed.** Add `-n` first if you want a preview.

```console
$ jacp --hash ~/Photos ~/pCloud/Photos
[INFO]  Source      : /home/me/Photos
[INFO]  Destination : /home/me/pCloud/Photos
[INFO]  Options     : Hash(xxh3_64)

[OVER]  Overwriting: 2024/a.jpg
[COPY]  New: 2024/new.jpg
```

**2. Preview the cleanup.** The backup still holds the two files you deleted.

```console
$ jacp -n --delete-only ~/Photos ~/pCloud/Photos
[INFO]  DRY-RUN -- no files will be modified.
[INFO]  Source      : /home/me/Photos
[INFO]  Destination : /home/me/pCloud/Photos
[INFO]  Options     : Delete-Only

[DEL]   Deleting: 2024/deleted.jpg
[DEL]   Deleting: old/x.jpg
```

**3. Delete them** by running the same command without `-n`:

    jacp --delete-only ~/Photos ~/pCloud/Photos

Every run ends with a summary of copied, overwritten, skipped and deleted files, errors, duration
and speed. To do both steps in one run, use `jacp --hash --delete ~/Photos ~/pCloud/Photos`.

## jacp and rsync on FUSE mounts

A FUSE mount that is backed by a cloud service looks like a local disk, but does not behave like one:

- **Reading can mean downloading.** Comparing file contents is expensive.
- **Modification times may not survive.** Some mounts set the upload time instead of the time
  that the copying program asked for.
- **The mount can be missing.** The mount point is then usually an ordinary empty directory.

### Comparing files: `--hash`

By default, rsync compares size and modification time. If the mount does not keep modification
times, every file looks changed, and rsync transfers all of it again on every run. There are two
usual ways out:

- `--size-only` is fast, but misses every change that keeps the size the same.
- `--checksum` compares contents, but reads every file of matching size completely, on both sides.

`jacp --hash` sits between the two. It ignores modification times and works like this:

1. If the sizes differ, the file is overwritten. Nothing is read for the comparison.
2. Files up to 10 MB are hashed completely.
3. For larger files, only the first, middle and last MB are hashed.

A test with 10 files of 100 MB and 100 files of 1 MB (1.1 GB), on a FUSE file system that does not
keep modification times. The destination was already complete, so there was nothing to do:

| Command | Read from the mount | Written again |
|---|---|---|
| `rsync -rt` | 0 | **1.1 GB** |
| `rsync -r --checksum` | **1.1 GB** | 0 |
| `rsync -rt --size-only` | 0 | 0, but blind to same-size changes |
| `jacp --hash` | **0.14 GB** | 0 |

Measured with jacp 4.0.0 and rsync 3.2.8 on a small local test file system, not on a real cloud
service. The larger your files are, the larger the difference. If they are all below 10 MB,
`--hash` reads as much as `--checksum`. The saving also needs a mount that can fetch parts of a
file. If yours always downloads whole files, only the comparison by size saves traffic.

**The trade-off:** the hash of a large file is a sample. A change that keeps the size *and* lies
outside the three sampled MB is not noticed. This is unlikely for photos and videos, but possible
for disk images, databases or encrypted containers. Use `--full-hash` for those.

If names are enough because your files never change, plain `jacp SOURCE DESTINATION` reads no file
contents at all. (`rsync -r --ignore-existing` does the same.)

### Deleting files: `--delete-only`

`--delete-only` removes files from the destination that are no longer in the source, and does
nothing else. It copies and overwrites nothing, and it compares names only, so it reads no file
contents from the mount.

This lets you split a backup into two steps: copy often and automatically, and delete rarely, after
looking at the preview. rsync can do this too, but it takes a combination of options:

    rsync -r --delete --existing --ignore-existing ~/Photos/ ~/pCloud/Photos/
    jacp --delete-only ~/Photos ~/pCloud/Photos

The more important difference is what happens when the *source* is a mount that is not there.
Suppose `~/pCloud` is not mounted and `~/pCloud/Photos` is an empty directory:

| Situation | `rsync --delete` | `jacp --delete` / `--delete-only` |
|---|---|---|
| Source is empty | **deletes everything in the destination**, exit code 0 | refuses, exit code 1 |
| Source has read errors | does not delete (unless `--ignore-errors`) | does not delete, exit code 1 |
| `--exclude` leaves no source file | not checked | refuses, exit code 1 |

```console
$ jacp --delete-only ~/pCloud/Photos /media/usb/Photos
[ERR]   --delete skipped: source contains no files
```

These checks cannot recognise a source that is readable but incomplete, for example because the
cloud client is still loading its file list. Always preview with `-n`.

`--delete-only` needs exactly one source directory, without wildcards. It cannot be combined with
`--hash`, `--full-hash`, `--size`, `--time` or `--verify`, because those only affect copying. Use
two commands as in the example above, or `--hash --delete` in one run.

### Other differences that help on mounts

- **`--jobs N`** copies several files at once, which can help when each file has a high latency.
  Start low, for example with `--jobs 2`.
- **Errors stay local.** An I/O error on one file is reported and counted, and the run continues.
- **Names that FAT/exFAT cannot store** are handled: leading and trailing spaces are removed and
  reported, and names that differ only in upper/lower case are detected instead of silently
  overwriting each other.

### When rsync is the better choice

- Copying over the network with SSH or an rsync server. jacp only works on mounted paths.
- Transferring only the changed parts of large files. jacp always copies whole files.
- Preserving symlinks, hard links or owners. jacp does not copy symlinks and special files, and
  does not preserve hard links or owners.
- Complex include/exclude rules.

## Options

| Option | Meaning |
|---|---|
| `-H`, `--hash` | Overwrite if hashes differ (sampled for files larger than 10 MB) |
| `--full-hash` | Overwrite if hashes differ, always hashing the entire file |
| `-S`, `--size` | Overwrite if the source is larger |
| `-T`, `--time` | Overwrite if the source is more than 5 seconds newer |
| `-P`, `--parallel` | Copy in parallel, with one thread per CPU core |
| `--jobs N` | Copy with exactly N parallel threads |
| `-n`, `--dry-run` | Only show what would happen |
| `-v`, `--verbose` | Also show skipped files and hashes |
| `-q`, `--quiet` | Show only errors and the summary |
| `-e`, `--exclude PATTERN` | Exclude file names, e.g. `"*.tmp,*.log"` (repeatable) |
| `--exclude-dir PATTERN` | Exclude directories by name or relative path (repeatable) |
| `--delete` | After copying, delete destination files that are not in the source |
| `--delete-only` | Like `--delete`, but copy nothing |
| `--verify` | Compare full hashes of source and copy, and discard a copy that differs |
| `--strict` | Exit with 1 also if symlinks or special files were not copied |
| `--log FILE` | Also append the run to a file |
| `--version`, `-?`, `--help` | Show the version or the help |

Short options work in upper and lower case, so `-h` with paths means `--hash`. Options that delete
have no short form on purpose.

More examples:

    # Cron job: copy newer files, verify each copy, keep a log
    jacp -T -q --verify --log ~/jacp.log ~/Photos ~/pCloud/Photos

    # Skip temporary files and some directories
    jacp --hash -e "*.tmp,*.log" --exclude-dir ".git,node_modules" ~/src /backup/src

    # Check a finished backup completely, without changing anything
    jacp -n --full-hash --delete ~/Photos /media/usb/Photos

## Good to know

- **Check that the destination is mounted.** If it is not, any copy tool fills the empty mount
  point on your local disk. In scripts: `mountpoint -q ~/pCloud && jacp ~/Photos ~/pCloud/Photos`.
- **`--verify` on a cloud mount** reads the copy back through the mount. This may come from the
  local cache, so it does not prove that the upload has finished.
- **Excluded files are never deleted** from the destination.
- **Symlinks** and special files are reported as "Not copied". Symlinks in the destination are
  never replaced, written through or deleted.
- **Overlapping paths** are refused if they could copy a directory into itself or delete the source.
- **Hashing** uses xxh3_64 if the `xxhash` package is installed, otherwise SHA-1.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | At least one error, or a refused deletion (with `--strict`, also files not copied) |
| 2 | Invalid command line |
| 130 | Interrupted with Ctrl+C |

## Third-party software

jacp contains no third-party code and none is bundled with the packages. It uses the following
software, which is installed separately under its own license.

**To run jacp**

| Software | Used for | License |
|---|---|---|
| [Python](https://www.python.org/) 3.9 or newer, with its standard library | Required | PSF-2.0 |
| [xxhash](https://github.com/ifduyue/python-xxhash) for Python, which includes the [xxHash](https://github.com/Cyan4973/xxHash) library | Optional, faster hashing | BSD-2-Clause (both) |

**Only to develop, test and publish jacp**

| Software | Used for | License |
|---|---|---|
| [pytest](https://github.com/pytest-dev/pytest) | Tests | MIT |
| [setuptools](https://github.com/pypa/setuptools), [build](https://github.com/pypa/build) | Python packages | MIT |
| [dpkg-deb](https://wiki.debian.org/Teams/Dpkg) | `.deb` package | GPL-2.0-or-later |
| [apt-ftparchive](https://salsa.debian.org/apt-team/apt) | apt repository | GPL-2.0-or-later |
| [gzip](https://www.gnu.org/software/gzip/), [GnuPG](https://gnupg.org/) | Compressing and signing | GPL-3.0-or-later |
| GitHub Actions [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python), [upload-artifact](https://github.com/actions/upload-artifact), [download-artifact](https://github.com/actions/download-artifact), [upload-pages-artifact](https://github.com/actions/upload-pages-artifact), [deploy-pages](https://github.com/actions/deploy-pages) | Automated tests and releases | MIT |
| [gh-action-pypi-publish](https://github.com/pypa/gh-action-pypi-publish) | Upload to PyPI | BSD-3-Clause |

## License

[MIT-0](https://github.com/JueAve/jacp/blob/main/LICENSE) (MIT No Attribution): use, change and share it freely,
no credit required. Provided without any warranty.
