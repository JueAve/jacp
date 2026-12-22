# jacp

Recursive copy with configurable conflict resolution: skip existing files, or overwrite them
by size, modification time or hash. Made for syncing large photo and media trees to
FAT32/exFAT drives and from FUSE mounts such as pCloud.

- Safe by default: existing files are never overwritten unless you ask for it.
- Every copy is atomic, so an interrupted run leaves no half-written destination files.
- Optional parallel copying, exclude patterns, verification, log file and orphan deletion.
- A single Python file without required dependencies (Python 3.9 or newer).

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

## Use

    jacp -n -v ~/Photos /media/usb/Photos       # dry run: show what would happen
    jacp ~/Photos /media/usb/Photos             # copy new files, skip existing ones
    jacp -T -P ~/Music /media/usb/Music         # overwrite if newer, in parallel
    jacp -n --delete ~/Photos /media/usb/Photos # preview deleting orphaned files

With a single source directory, its *contents* are copied into the destination.
Symlinks and special files are reported but not copied. `--delete` removes files from the
destination that are not in the source, so preview it with `-n` first.
See `jacp --help` for all options.

The automated tests run on Linux, Windows and macOS.

## License

[MIT](https://github.com/JueAve/jacp/blob/main/LICENSE). Provided without any warranty.
