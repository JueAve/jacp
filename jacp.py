#!/usr/bin/env python3

__version__ = "4.0.0"

# =============================================================================
#                               H I S T O R Y
# =============================================================================
# 4.0.0  2026-12-22  Changed (incompatible): the tool is now called jacp
#                    (file jacp.py, installed command 'jacp'), because Debian
#                    and Ubuntu already ship another 'rcopy'.  Options and
#                    behaviour are unchanged; scripts and cron jobs only need
#                    the new name.  Temp files keep the suffix '.rcopy.tmp',
#                    so leftovers of older versions are still recognised.
#                    Entries below use the old name rcopy.
# 3.4.0  2026-12-22  Added --delete-only: delete files in the destination
#                    that are not in the source (like --delete) without
#                    copying anything.  Same safety checks as --delete; can be
#                    previewed with -n.  Needs a single source directory and
#                    cannot be combined with -H/-S/-T/--full-hash/--verify.
# 3.3.0  2026-12-20  Fix: a symlinked directory in the destination is no
#                    longer written through: files below it are reported as
#                    "Not copied" (they used to land in the link's target,
#                    possibly outside the destination).
#                    Changed: symlinks at a file position in the destination
#                    are never replaced, in directory and single-file mode
#                    alike; they are reported as "Not copied".  (Before,
#                    directory mode replaced them with the copied file even
#                    without -T/-S/-H, while single-file mode compared against
#                    the link target.)
#                    Fix: symlinks matched by a wildcard are reported as "Not
#                    copied", like symlinks inside a source directory (they
#                    used to be followed, copied under the target's name, or
#                    silently dropped as duplicates).
#                    Fix: a symlink given directly as SOURCE is followed but
#                    keeps its own name in the destination (was copied under
#                    the name of its target).
#                    Changed: with --verify, a source file that changed while
#                    it was copied is reported as such instead of only
#                    "hash mismatch".
#                    Added a --help example for checking a finished backup
#                    (-n --full-hash --delete).
# 3.2.2  2026-12-20  Changed: --help examples now show the description first,
#                    then the short form, then the long form, with a blank
#                    line after each example.
# 3.2.1  2026-12-20  Changed: unexpected (non-OSError) errors while copying a
#                    file are reported like other copy errors ("Error
#                    copying '<path>': <type>: <message>") instead of the
#                    generic "Unexpected error" text.
# 3.2.0  2026-12-20  Added --jobs N: copy with exactly N parallel threads
#                    (implies -P; --jobs 1 copies sequentially), e.g.
#                    --jobs 2 for slow FUSE/NAS targets like pCloud.
#                    -P alone still uses all CPU cores.
# 3.1.1  2026-12-20  Fix: an unexpected (non-OSError) exception while
#                    processing one file is now reported and counted for that
#                    file instead of aborting the whole run (with -P it
#                    cancelled all remaining files).
#                    Changed: partial hashing takes the file size from the
#                    opened file, so a file that changes between stat and
#                    read cannot mix up the sampled offsets.
#                    Changed: with several sources the case-sensitivity probe
#                    first looks at existing destination entries and only
#                    writes a probe file into an empty destination.
# 3.1.0  2026-12-20  Added --strict: files that are not copied (symlinks,
#                    special files) make the exit code 1, for backups that
#                    must not pass as successful.  Default unchanged.
#                    Added: the summary shows how many paths were renamed
#                    (leading/trailing spaces stripped) as "Renamed", also
#                    with -q.  Single-file and multi-source names are now
#                    sanitised and reported the same way.
#                    Fix: an incomplete destination scan together with
#                    --delete counted two errors for one problem.
#                    Documented: symlinks in the destination are ignored (not
#                    scanned, never deleted); a source file with the same
#                    name replaces the link itself, never writes through it.
# 3.0.0  2026-12-20  Changed (incompatible): a SOURCE with wildcards always
#                    works like several sources, however many paths match:
#                    files go into DESTINATION, directories to
#                    DESTINATION/<name>.  Before, exactly one match switched
#                    to single-source mode (a single matching file could even
#                    be written AS a file named DESTINATION).  --delete is
#                    therefore refused with wildcards.
#                    Changed: a DESTINATION ending in '/' (or '\') is always
#                    a directory, also for a single source file, so
#                    'rcopy.py a/one.AppImage ~/Apps/' never creates a file
#                    named 'Apps' (useful when the shell expanded a wildcard).
#                    Added: 'rcopy.py -h' without any path shows the help
#                    instead of an error (-H / --hash keep meaning hash).
# 2.4.0  2026-12-20  Added: empty source directories are created in the
#                    destination (were missing before; --delete no longer
#                    removes directories that exist in the source).
#                    Added: symlinks and special files (FIFOs, sockets,
#                    devices) in the source are reported per file and as
#                    "Not copied" in the summary instead of being silently
#                    left out.  They are still not copied or followed.
#                    Fix: '~' in the destination is expanded (a quoted
#                    '~/dir' created a directory literally named '~').
#                    Fix: if the destination cannot be scanned completely,
#                    nothing is copied into it (exit code 1); before, every
#                    file counted as new and existing files were overwritten.
#                    Fix: temp files now contain the process id, so two rcopy
#                    runs on the same destination never share a temp file.
#                    Temp files are ignored by the destination scan; --delete
#                    only removes leftover temp files older than 24 hours.
#                    Changed: "Path sanitised" is a warning, not an error
#                    (it is suppressed by -q and never affected the exit code).
#                    Changed: --full-hash is shown as "Full-Hash(...)" only.
# 2.3.1  2026-12-20  Fix: source and destination must not overlap.  With the
#                    destination above the source (rcopy --delete /data/src
#                    /data) --delete deleted the source files themselves as
#                    orphans; this is now refused before anything is copied.
#                    The same directory as source and destination, and a
#                    destination inside the source (which copied the
#                    destination into itself on every run) are refused too,
#                    unless the destination is excluded with --exclude-dir.
#                    Copying a file onto itself is reported as an error.
# 2.3.0  2026-12-20  Added: Ctrl+C stops the run cleanly, also with -P: files
#                    not started yet are cancelled, copies already running
#                    are finished (no truncated files), the summary is
#                    printed with "Interrupted" and the exit code is 130.
#                    Before, -P kept copying every remaining file.
#                    Fix: with several sources, two sources with the same
#                    name (a/x.txt b/x.txt, or two directories 'docs') are
#                    no longer copied onto each other; the first one wins,
#                    the others are reported as name conflicts (exit code 1).
#                    Changed: -H / --full-hash overwrite right away when the
#                    sizes differ instead of hashing both files first.
# 2.2.1  2026-12-20  Fix: a destination of "/" (or "C:\") was turned into the
#                    current directory; root paths are now kept as they are.
#                    Fix: two source files whose names only differ by
#                    leading/trailing spaces (' foto.jpg' and 'foto.jpg')
#                    map to the same destination file; only the first one is
#                    copied, the others are reported as errors (they used to
#                    overwrite each other, also in parallel mode).
#                    Fix: temp files of names longer than 200 characters get
#                    a short hash of the full name, so two long names with
#                    the same beginning no longer share one temp file.
#                    Fix: --delete is refused when --exclude leaves no source
#                    file to copy (like an empty source), instead of deleting
#                    everything in the destination.
# 2.2.0  2026-12-20  Added --verify: every copied file is hashed completely
#                    (source and copy) before it replaces the destination
#                    file; on a mismatch the copy is discarded, the old
#                    destination file is kept and an error is counted.
#                    Added --log FILE: the whole run (without colours and
#                    progress bar) is appended to FILE, e.g. for cron jobs.
#                    Added: the summary now also shows the average speed
#                    and, with --verify, the number of verified files.
#                    Added: names that differ only in upper/lower case are
#                    detected on case-insensitive destinations (FAT32,
#                    exFAT, NTFS, APFS).  If two source files would end up
#                    as the same destination file, only the first one is
#                    copied and the others are reported as errors instead
#                    of silently overwriting each other.  A destination file
#                    that differs from its source only in case is treated
#                    as the same file (no needless copy) and --delete no
#                    longer deletes it as an orphan.
#                    Fix: console output can no longer crash on characters
#                    the console cannot encode (umlauts on Windows,
#                    undecodable file names on Linux); they are escaped.
#                    Fix: copy error messages said "newing"/"overwriteing".
# 2.1.2  2026-12-20  Changed: every --help example with short options is now
#                    also shown with the equivalent long options.
# 2.1.1  2026-12-20  Added usage examples to --help (and to this header).
# 2.1.0  2026-12-20  Changed: -H partial hash now applies to files >10 MB
#                    (was >5 MB) and also includes the middle MB
#                    (first + middle + last MB), so changes in the middle of
#                    large files are detected more often.
# 2.0.0  2026-12-20  Changed (incompatible): the short options -d and -D were
#                    removed; use --delete and --exclude-dir.  Passing -d or
#                    -D (also inside combined flags like -qd) now stops with
#                    an error before anything is copied.  Long options can no
#                    longer be abbreviated (e.g. "--del").
#                    Fix: errors from creating destination directories,
#                    stat'ing single files and reading directory entries are
#                    now reported per file and counted (exit code 1) instead
#                    of aborting the run; any such error in the source scan
#                    also blocks --delete.
#                    Fix: copies are atomic: data is written to
#                    '<name>.rcopy.tmp' and then renamed, so an interrupted
#                    copy no longer leaves a truncated file that later runs
#                    would skip forever.
# 1.5.1  2026-12-20  Fix: -D was lowercased to -d and enabled --delete
#                    instead of --exclude-dir; -D now excludes directories
#                    again (--exclude-dir is also accepted in any case).
#                    Fix: --delete no longer removes files that were copied
#                    under a sanitised name (orphans are now detected by
#                    comparing sanitised paths on both sides).
#                    Fix: --delete is refused (exit code 1) when the source
#                    scan was incomplete or the source contains no files;
#                    unreadable directories are now reported and counted as
#                    errors instead of being ignored or crashing the scan.
#                    Fix: runs on Python 3.9 again (no "X | None" annotations).
# 1.5.0  2026-12-19  Added multiple sources and wildcards: SOURCE may be given
#                    several times (last argument is the destination) and
#                    wildcards (* ? [..]) are expanded by rcopy itself, so
#                    quoted patterns like '/path/*.AppImage' work (also on
#                    Windows).  Files go into DESTINATION, directories to
#                    DESTINATION/<name>; --delete is refused in this mode.
#                    A single source behaves exactly as before.
#                    Fix: single-file mode now exits with code 1 when an
#                    error was counted (was always 0).
# 1.4.2  2026-10-24  Fix: OSError (e.g. Errno 5 Input/output error on FUSE
#                    mounts such as pCloud) while hashing a file no longer
#                    aborts the whole run.  The affected file is reported
#                    with its relative path, counted as an error, and
#                    processing continues (exit code 1 at the end).
#                    Fix: progress bar state (_progress_active) was assigned
#                    as a local variable in _update_progress(); now declared
#                    global so log output correctly clears the progress line.
# 1.4.1  2026-06-07  Fix: strip leading/trailing spaces from each path
#                    component when building the destination path.
#                    FAT32/exFAT reject names with trailing spaces (EINVAL);
#                    a warning is printed for each sanitised path component.
# 1.4.0  2026-06-07  Added --quiet (-q): suppress all per-file output; only
#                    the summary is printed.  Improves performance for large
#                    numbers of small files because log I/O is the bottleneck.
# 1.3.1  2026-05-19  Fix: strip stray quotes from --exclude / --exclude-dir
#                    patterns (Windows does not strip shell quotes itself)
# 1.3.0  2026-05-18  Added --exclude-dir (-D): exclude directories by relative
#                    path or name pattern (repeatable, comma-separated)
# 1.2.0  2026-05-18  -S/-T/-H are now mutually exclusive (no more ambiguous
#                    combinations like "larger but older"); simplified conflict
#                    resolution logic; single-file mode aligned with dir mode
# 1.1.0  2026-05-15  Single file copy support
#
# =============================================================================
# jacp -- Recursive copy with configurable conflict resolution
#
# Usage:
#   jacp [OPTIONS] <SOURCE> [SOURCE ...] <DESTINATION>
#
#   SOURCE may contain wildcards (* ? [..]); they are expanded by jacp itself,
#   so quoted patterns work too (and on Windows, where the shell never expands).
#   With a single source directory its *contents* are copied into DESTINATION.
#   With several sources or any quoted wildcard (even with only one match)
#   files are copied into DESTINATION and directories to DESTINATION/<name>.
#   --delete is only allowed with a single source directory (no wildcard).
#   A DESTINATION ending in '/' is always treated as a directory.
#   'jacp -h' without paths shows this help (-H with paths means --hash).
#
# Options:
#   -H, --hash        Overwrite if hashes differ (xxh3_64 or sha1 fallback)
#                     Partial hash for files >10 MB (first MB + middle MB + last MB);
#                     for integrity checks use --full-hash or --verify
#   --full-hash       Like -H but always hashes the entire file (slower, thorough)
#   -S, --size        Overwrite destination if source is larger
#   -T, --time        Overwrite destination if source is newer (>5s tolerance)
#
#   Note: -H, --full-hash, -S, and -T are mutually exclusive.
#         Choose exactly one conflict resolution strategy.
#         Without any of these, existing destination files are always skipped.
#
#   -P, --parallel    Enable parallelization (all CPU cores via ThreadPoolExecutor)
#   --jobs N          Use exactly N parallel threads (implies -P; e.g. 2 for pCloud)
#   -n, --dry-run     Show what would happen without actually copying
#   -v, --verbose     Verbose output
#   -q, --quiet       Suppress all per-file output; only print the final summary
#                     (greatly improves performance with many small files)
#   -e, --exclude     Exclude file patterns, e.g. --exclude "*.tmp" (repeatable)
#                     Comma-separated list supported: --exclude "*.tmp,*.log"
#                     Matches against filename only (not the path)
#   --exclude-dir     Exclude directories by relative path or name pattern
#                     e.g. --exclude-dir ".git" --exclude-dir "node_modules,__pycache__"
#                     Matched against each directory's relative posix path and its name
#                     Supports fnmatch wildcards, e.g. --exclude-dir "build_*"
#   Symlinks and special files are not copied (and not followed); they are
#   reported and counted as "Not copied" (exit code 1 only with --strict).
#   Wildcard matches that are symlinks are reported the same way.  A symlink
#   given directly as SOURCE is followed (it keeps its own name).
#   Symlinks in the destination are never replaced, written through or
#   deleted; source files at their position are reported as "Not copied".
#   Empty directories are created (also when --exclude filtered all files).
#   Leading/trailing spaces are stripped from destination names (FAT/exFAT);
#   such paths are reported and counted as "Renamed".
#
#   --delete          Delete files in destination that are not in source
#                     (refused if the source scan was incomplete or the source is empty)
#   --delete-only     Like --delete, but copy nothing (only delete orphans)
#   --verify          After copying, compare full hashes of source and copy;
#                     on mismatch the copy is discarded and counted as error
#   --log FILE        Also append the run (without colours) to FILE
#   --strict          Exit code 1 also if files were not copied (symlinks etc.)
#   --version         Show version and exit
#   -?, --help        Show this help
#
# Examples (description, then short form, then the same command with long options):
#   Dry run: show what would be copied, change nothing.
#     jacp -n -v ~/Photos /media/usb/Photos
#     jacp --dry-run --verbose ~/Photos /media/usb/Photos
#
#   Copy new files only; existing files are skipped.
#     jacp ~/Photos /media/usb/Photos
#
#   Overwrite older files, copy in parallel, print only the summary.
#     jacp -T -P -q ~/pCloud/Music /media/usb/Music
#     jacp --time --parallel --quiet ~/pCloud/Music /media/usb/Music
#
#   Compare by hash, skip temp/log files and .git / node_modules folders.
#     jacp -H -e "*.tmp,*.log" --exclude-dir ".git,node_modules" ~/src /backup/src
#     jacp --hash --exclude "*.tmp,*.log" --exclude-dir ".git,node_modules" ~/src /backup/src
#
#   Like -H, but hash every file completely (slow, thorough).
#     jacp --full-hash ~/Videos /media/usb/Videos
#
#   Copy all matching files into ~/Apps (quoted wildcard is expanded by jacp).
#     jacp '~/Downloads/*.AppImage' ~/Apps/
#
#   Preview a mirror: also list destination files missing in the source.
#   Run again without -n / --dry-run to really delete them.
#     jacp -n --delete ~/Photos /media/usb/Photos
#     jacp --dry-run --delete ~/Photos /media/usb/Photos
#
#   Only delete destination files that are missing in the source; copy nothing.
#     jacp -n --delete-only ~/Photos /media/usb/Photos
#     jacp --dry-run --delete-only ~/Photos /media/usb/Photos
#
#   Cron-friendly: verify every copy by hash and append the run to a log file.
#     jacp -T -q --verify --log ~/jacp.log ~/Photos ~/pCloud/Photos
#     jacp --time --quiet --verify --log ~/jacp.log ~/Photos ~/pCloud/Photos
#
#   Check a finished backup without changing anything: list files that differ
#   (Overwriting), are missing (New) or exist only in the destination (Deleting).
#     jacp -n --full-hash --delete ~/Photos /media/usb/Photos
#
# Compatible with Windows 11, macOS, and Linux (Python >= 3.9).
#
# SPDX-License-Identifier: MIT
#
# MIT License
#
# Copyright (c) 2026 JueAve
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
# =============================================================================

import argparse
import atexit
import fnmatch
import glob
import hashlib
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from datetime import datetime
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from typing import Dict, List, Optional, Tuple   # Python 3.9: no "X | None" at runtime

try:
    import xxhash
    _HASHER = "xxh3_64"
except ImportError:
    xxhash = None
    _HASHER = "sha1"



# ---------------------------------------------------------------------------
# ANSI colors
# ---------------------------------------------------------------------------
RED = "\033[0;31m"
GRN = "\033[0;32m"
YLW = "\033[1;33m"
BLU = "\033[0;34m"
CYN = "\033[0;36m"
DIM = "\033[2m"
RST = "\033[0m"
CLR = "\r\033[2K"  # move to line start + erase line

# Enable ANSI on Windows (stdout and stderr)
if sys.platform == "win32":
    try:
        import ctypes
        for _h in (-11, -12):   # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
            ctypes.windll.kernel32.SetConsoleMode(
                ctypes.windll.kernel32.GetStdHandle(_h), 7
            )
    except Exception:
        pass   # no console (e.g. redirected): colours are cosmetic only


def _setup_console() -> None:
    """Make stdout/stderr unable to crash on unencodable characters.

    Windows consoles/pipes often use a legacy code page (cp1252, cp850) and
    Linux file names may contain undecodable bytes (surrogates).  Printing
    such names would raise UnicodeEncodeError and abort the run; instead
    they are written as escape sequences.  On Windows the streams are also
    switched to UTF-8 (separator lines, umlauts).
    """
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf is None:
            continue
        try:
            if sys.platform == "win32":
                reconf(encoding="utf-8", errors="backslashreplace")
            else:
                reconf(errors="backslashreplace")
        except (ValueError, OSError):
            pass


# ---------------------------------------------------------------------------
# --log FILE: copy all output (without ANSI codes / progress bar) to a file
# ---------------------------------------------------------------------------
_ANSI_RE   = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_log_file  = None
_log_lock  = threading.Lock()


class _Tee:
    """Wraps stdout/stderr and mirrors every write into the log file."""

    def __init__(self, stream):
        self._stream = stream

    def write(self, s: str) -> int:
        n = self._stream.write(s)
        # Progress bar updates and line clears start with "\r": not logged
        if _log_file is not None and s and not s.startswith("\r"):
            with _log_lock:
                _log_file.write(_ANSI_RE.sub("", s))
        return n

    def flush(self) -> None:
        self._stream.flush()

    def __getattr__(self, name):
        return getattr(self._stream, name)


def open_log(path: str) -> None:
    """Open the --log file (append) and start mirroring stdout/stderr."""
    global _log_file
    try:
        _log_file = open(os.path.expanduser(path), "a", encoding="utf-8",
                         errors="backslashreplace", buffering=1)
    except OSError as exc:
        log_err(f"Cannot open log file '{path}': {exc}")
        sys.exit(2)
    _log_file.write(f"\n===== jacp {__version__}  started "
                    f"{datetime.now():%Y-%m-%d %H:%M:%S} =====\n")
    _log_file.write("Command: " + " ".join(sys.argv) + "\n")
    sys.stdout = _Tee(sys.stdout)
    sys.stderr = _Tee(sys.stderr)
    atexit.register(close_log)


def close_log(exit_code=None) -> None:
    """Write the end marker and close the --log file (idempotent)."""
    global _log_file
    if _log_file is None:
        return
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name)
        if isinstance(stream, _Tee):
            stream.flush()
            setattr(sys, name, stream._stream)
    with _log_lock:
        end = f"finished {datetime.now():%Y-%m-%d %H:%M:%S}"
        if exit_code is not None:
            end += f", exit code {exit_code}"
        _log_file.write(f"===== {end} =====\n")
        _log_file.close()
        _log_file = None

# Progress bar is active while printing to terminal
_progress_active = False
_progress_lock   = threading.Lock()


def _end_progress() -> None:
    """Finish an unfinished progress line (e.g. after Ctrl+C)."""
    global _progress_active
    if _progress_active:
        _progress_active = False
        if sys.stdout.isatty():
            print()


def _clear_progress() -> None:
    if _progress_active and sys.stdout.isatty():
        print(CLR, end="", flush=True)


def log_info(msg: str, quiet: bool = False)  -> None:
    if quiet: return
    _clear_progress(); print(f"{BLU}[INFO]{RST}  {msg}")

def log_ok(msg: str, quiet: bool = False)    -> None:
    if quiet: return
    _clear_progress(); print(f"{GRN}[COPY]{RST}  {msg}")

def log_skip(msg: str, verbose: bool, quiet: bool = False) -> None:
    if quiet or not verbose: return
    _clear_progress(); print(f"{DIM}[SKIP]{RST}  {msg}")

def log_overw(msg: str, quiet: bool = False) -> None:
    if quiet: return
    _clear_progress(); print(f"{YLW}[OVER]{RST}  {msg}")

def log_del(msg: str, quiet: bool = False)   -> None:
    if quiet: return
    _clear_progress(); print(f"{RED}[DEL] {RST}  {msg}")

def log_err(msg: str)   -> None:
    _clear_progress(); print(f"{RED}[ERR] {RST}  {msg}", file=sys.stderr)

def log_warn(msg: str, quiet: bool = False) -> None:
    if quiet: return
    _clear_progress(); print(f"{YLW}[WARN]{RST}  {msg}", file=sys.stderr)

def log_verbose(msg: str, verbose: bool, quiet: bool = False) -> None:
    if quiet or not verbose: return
    _clear_progress(); print(f"{CYN}[DBG] {RST}  {msg}")


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------
HASH_THRESHOLD = 10 * 1024 * 1024  # 10 MB
HASH_CHUNK     = 1024 * 1024       # 1 MB per sampled block


def partial_hash(path: Path, full: bool = False) -> str:
    """Full hash always if full=True; otherwise full for files <= 10 MB,
    first + middle + last MB for larger files.
    Uses xxh3_64 if xxhash is installed, otherwise SHA-1."""
    h = xxhash.xxh3_64() if xxhash else hashlib.sha1(usedforsecurity=False)
    with open(path, "rb") as f:
        size = os.fstat(f.fileno()).st_size   # size of the file actually read
        if full or size <= HASH_THRESHOLD:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        else:
            # Large file: first, middle and last MB only (fast partial hash)
            for offset in (0, (size - HASH_CHUNK) // 2, size - HASH_CHUNK):
                f.seek(offset)
                h.update(f.read(HASH_CHUNK))
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Thread-safe counters
# ---------------------------------------------------------------------------
class Counters:
    def __init__(self):
        self._lock    = threading.Lock()
        self.copied      = 0
        self.overwritten = 0
        self.skipped     = 0
        self.errors      = 0
        self.bytes       = 0
        self.deleted     = 0
        self.verified    = 0
        self.not_copied  = 0
        self.dirs        = 0
        self.renamed     = 0

    def inc(self, name: str) -> None:
        with self._lock:
            setattr(self, name, getattr(self, name) + 1)

    def add(self, name: str, n: int) -> None:
        with self._lock:
            setattr(self, name, getattr(self, name) + n)


# ---------------------------------------------------------------------------
# Work item processing
# ---------------------------------------------------------------------------
TMP_SUFFIX = ".rcopy.tmp"   # temp file for atomic copies (see do_copy)


def _tmp_name(name: str) -> str:
    """Temp file name for an atomic copy of 'name'.

    Stays within the 255-char limit of FAT/exFAT/NTFS.  Long names are cut
    and get a short hash of the full name, so two long names with the same
    first characters never share one temp file (race with -P).  The process
    id keeps concurrent jacp runs on the same destination apart.
    """
    pid = os.getpid()       # two jacp runs never share a temp file
    if len(name) <= 200:
        return f"{name}.{pid}{TMP_SUFFIX}"
    digest = hashlib.sha1(name.encode("utf-8", "surrogateescape")).hexdigest()[:12]
    return f"{name[:180]}~{digest}.{pid}{TMP_SUFFIX}"


def do_copy(src_file: Path, dst_file: Path, rel: str, mode: str,
            opts, counters: Counters) -> None:
    """Copy src_file to dst_file atomically and update counters.

    The data is written to '<name>.rcopy.tmp' next to the target and then
    moved into place with os.replace, so an interrupted copy never leaves a
    truncated file under the real name (which would be skipped forever).
    With --verify the temp file is hashed completely and compared with the
    source before it replaces the target; on a mismatch it is discarded and
    the old target (if any) stays untouched.
    """
    verified = False
    try:
        st_before = src_file.stat()
        size = st_before.st_size
        if not opts.dry_run:
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = dst_file.with_name(_tmp_name(dst_file.name))
            try:
                shutil.copy2(src_file, tmp_file)
                if opts.verify:
                    h_src = partial_hash(src_file, full=True)
                    h_dst = partial_hash(tmp_file, full=True)
                    if h_src != h_dst:
                        st_now = src_file.stat()
                        if (st_now.st_size, st_now.st_mtime_ns) != \
                                (st_before.st_size, st_before.st_mtime_ns):
                            raise OSError("verification failed: the source file changed "
                                          "while it was copied (copy discarded)")
                        raise OSError(f"verification failed, hash mismatch "
                                      f"(source {h_src}, copy {h_dst})")
                    verified = True
                os.replace(tmp_file, dst_file)
            except BaseException:
                try:
                    tmp_file.unlink()
                except OSError:
                    pass
                raise
    except Exception as exc:   # OSError, but also anything unexpected
        verb = "copying" if mode == "new" else "overwriting"
        detail = str(exc) if isinstance(exc, OSError) else f"{type(exc).__name__}: {exc}"
        log_err(f"Error {verb} '{rel}': {detail}")
        counters.inc("errors")
        return
    counters.inc("copied" if mode == "new" else "overwritten")
    counters.add("bytes", size)
    if verified:
        counters.inc("verified")


def process_work_item(action: str, src_file: Path, dst_file: Path,
                      rel: str, opts, counters: Counters) -> None:
    """Execute one work item; never let one file abort the run.

    OSError is handled per step below.  Anything else unexpected is reported
    and counted here, so a single odd file cannot crash a -P worker (which
    would cancel all remaining files).  Ctrl+C (BaseException) still stops.
    """
    try:
        _process_work_item(action, src_file, dst_file, rel, opts, counters)
    except Exception as exc:
        log_err(f"Unexpected error on '{rel}': {type(exc).__name__}: {exc}")
        counters.inc("errors")


def _process_work_item(action: str, src_file: Path, dst_file: Path,
                       rel: str, opts, counters: Counters) -> None:
    q = opts.quiet
    if action == "new":
        log_ok(f"New: {rel}", quiet=q)
        do_copy(src_file, dst_file, rel, "new", opts, counters)

    elif action == "overwrite":
        log_overw(f"Overwriting: {rel}", quiet=q)
        do_copy(src_file, dst_file, rel, "overwrite", opts, counters)

    elif action == "hash":
        try:
            h_src = partial_hash(src_file, full=opts.full_hash)
            h_dst = partial_hash(dst_file, full=opts.full_hash)
        except OSError as exc:
            log_err(f"Cannot read/hash '{rel}': {exc}")
            counters.inc("errors")
            return
        log_verbose(f"Hash SRC={h_src}  DST={h_dst}  ({src_file.name})", opts.verbose, quiet=q)
        if h_src == h_dst:
            log_skip(f"Identical hash, skipped: {src_file.name}", opts.verbose, quiet=q)
            counters.inc("skipped")
        else:
            log_overw(f"Overwriting: {rel}", quiet=q)
            do_copy(src_file, dst_file, rel, "overwrite", opts, counters)

    elif action == "skip":
        log_skip(f"Already exists, skipped: {rel}", opts.verbose, quiet=q)
        counters.inc("skipped")


# ---------------------------------------------------------------------------
# Path sanitisation
# ---------------------------------------------------------------------------
def _note_renamed(rel: str, dst_rel: str, opts, counters) -> None:
    """Report a destination path whose spaces were stripped (see _sanitize_rel)."""
    log_warn(f"Path sanitised (trailing/leading spaces removed): '{rel}' -> '{dst_rel}'",
             opts.quiet)
    counters.inc("renamed")


def _sanitize_rel(rel: str) -> str:
    """Strip leading/trailing whitespace from every path component.

    FAT32/exFAT (and NTFS) reject directory or file names that start or end
    with a space.  Source file systems (ext4, APFS, pCloud FUSE, …) allow
    them, so we normalise the destination path without touching the source.
    Example: 'Albums/2024 Renovierung Terrasse /photo.jpg'
          -> 'Albums/2024 Renovierung Terrasse/photo.jpg'
    """
    return "/".join(part.strip() for part in rel.split("/"))


# ---------------------------------------------------------------------------
# Work list builder  (uses os.scandir for speed instead of rglob)
# ---------------------------------------------------------------------------
def _is_excluded_dir(rel_posix: str, exclude_dirs: List[str]) -> bool:
    """Return True if the relative directory path matches any exclude-dir pattern."""
    name = rel_posix.rsplit("/", 1)[-1]          # bare directory name
    for pat in exclude_dirs:
        pat_posix = pat.replace("\\", "/").strip("/")
        if fnmatch.fnmatch(name, pat_posix) or fnmatch.fnmatch(rel_posix, pat_posix):
            return True
    return False


def _scan_dir_meta(root: Path,
                   exclude_dirs: Optional[List[str]] = None,
                   dirs: Optional[set] = None,
                   special: Optional[List[Tuple[str, str]]] = None
                   ) -> Tuple[Dict[str, Tuple[int, float]], int]:
    """
    Recursively scan root with os.scandir (faster than Path.rglob).
    Returns (meta, errors): meta is rel_posix -> (size, mtime), errors is the
    number of directories that could not be read completely (scan incomplete).
    Directories matching exclude_dirs are pruned entirely (not descended into).
    If given, 'dirs' collects every (not excluded) directory's rel path and
    'special' collects (rel, kind) of entries that are neither regular files
    nor directories (symlinks, FIFOs, sockets, devices) -- they are skipped.
    """
    exclude_dirs = exclude_dirs or []
    meta: Dict[str, Tuple[int, float]] = {}
    errors = 0
    stack = [root]
    root_str = str(root)
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            rel_dir = os.path.relpath(entry.path, root_str).replace(os.sep, "/")
                            if exclude_dirs and _is_excluded_dir(rel_dir, exclude_dirs):
                                continue   # prune: do not descend
                            if dirs is not None:
                                dirs.add(rel_dir)
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            st = entry.stat(follow_symlinks=False)
                            rel = os.path.relpath(entry.path, root_str).replace(os.sep, "/")
                            meta[rel] = (st.st_size, st.st_mtime)
                        elif special is not None:
                            rel = os.path.relpath(entry.path, root_str).replace(os.sep, "/")
                            kind = "symlink" if entry.is_symlink() else "special file"
                            special.append((rel, kind))
                    except OSError as exc:
                        # One unreadable entry: report it, keep scanning the rest
                        rel_e = os.path.relpath(entry.path, root_str).replace(os.sep, "/")
                        log_err(f"Cannot stat '{rel_e}' in {root_str}: {exc}")
                        errors += 1
        except OSError as exc:
            rel_cur = os.path.relpath(str(current), root_str).replace(os.sep, "/")
            log_err(f"Cannot scan '{rel_cur}' in {root_str}: {exc}")
            errors += 1
    return meta, errors


def _ascii_swapcase(s: str) -> str:
    """Swap the case of ASCII letters only (non-ASCII case rules differ per fs)."""
    return "".join(c.swapcase() if c.isascii() else c for c in s)


def _dst_is_case_insensitive(dst: Path, dst_meta: Dict[str, Tuple[int, float]],
                             dry_run: bool) -> bool:
    """Detect whether the destination file system ignores upper/lower case
    (FAT32, exFAT, NTFS, default APFS) or not (ext4, btrfs, ...).

    1. Look up an existing destination file with swapped case.
    2. Otherwise (empty destination, real run only) create and remove a small
       probe file '.rcopy-case-*.rcopy.tmp' in the destination.
    3. If that is not possible (dry run), assume case-insensitive: warning
       about a collision that cannot happen is better than losing a file.
    """
    for rel in dst_meta:
        swapped = _ascii_swapcase(rel)
        if swapped == rel:
            continue
        if swapped in dst_meta:
            return False                   # both spellings exist side by side
        return os.path.exists(os.path.join(str(dst), swapped))
    if not dry_run:
        try:
            dst.mkdir(parents=True, exist_ok=True)
            fd, probe = tempfile.mkstemp(prefix=".rcopy-case-", suffix=TMP_SUFFIX,
                                         dir=str(dst))
            os.close(fd)
            try:
                head, name = os.path.split(probe)
                return os.path.exists(os.path.join(head, _ascii_swapcase(name)))
            finally:
                os.unlink(probe)
        except OSError:
            pass
    return True


def build_work_list(src: Path, dst: Path, opts, counters: "Counters"
                    ) -> Tuple[List[tuple], Optional[List[str]], int, tuple]:
    """
    Scan src and dst with os.scandir, return:
      - work list of (action, src_file, dst_file, rel)
        Actions: 'new' | 'overwrite' | 'hash' | 'skip' | 'conflict'
        ('conflict': not copied because another source file has the same
         destination name or one differing only in case; counted as error)
      - delete list of dst rel paths with no (sanitised) counterpart in src,
        or None if deleting is unsafe (source scan incomplete or source empty)
      - number of scan errors (src + dst)
      - (sanitised source dirs, destination dirs) for empty-dir handling
    """
    excludes = opts.exclude

    # Scan both directories in parallel threads for speed
    dst_meta: Dict[str, Tuple[int, float]] = {}
    src_meta: Dict[str, Tuple[int, float]] = {}
    src_errors = 0
    dst_errors = 0
    src_dirs: set = set()
    dst_dirs: set = set()
    special: List[Tuple[str, str]] = []
    dst_special: List[Tuple[str, str]] = []     # symlinks etc. in the destination

    def _scan_dst():
        nonlocal dst_meta, dst_errors
        try:
            if dst.is_dir():
                dst_meta, dst_errors = _scan_dir_meta(dst, opts.exclude_dirs, dst_dirs,
                                                      dst_special)
        except Exception as exc:   # never let a scan crash silently in a thread
            log_err(f"Destination scan failed: {exc}")
            dst_errors += 1

    def _scan_src():
        nonlocal src_meta, src_errors
        try:
            src_meta, src_errors = _scan_dir_meta(src, opts.exclude_dirs, src_dirs, special)
        except Exception as exc:
            log_err(f"Source scan failed: {exc}")
            src_errors += 1

    t_dst = threading.Thread(target=_scan_dst)
    t_src = threading.Thread(target=_scan_src)
    t_dst.start(); t_src.start()
    t_dst.join();  t_src.join()

    work: List[tuple] = []
    dst_links = {rel for rel, _kind in dst_special}
    reported_links: set = set()
    dirinfo = ({_sanitize_rel(d) for d in src_dirs}, dst_dirs)

    for rel, kind in sorted(special):
        log_warn(f"Not copied ({kind}): {rel}", opts.quiet)
    counters.add("not_copied", len(special))

    # Safety: if the destination could not be read completely we do not know
    # which files exist there -- copying would overwrite them as "new".
    if dst_errors:
        log_err(f"Destination scan incomplete ({dst_errors} error(s)); nothing is "
                f"copied to '{dst}' to avoid overwriting files that could not be checked")
        if opts.delete:
            log_err("--delete skipped: destination scan incomplete")
        return [], None, src_errors + dst_errors, (set(), set())

    # Our own temp files ('*.rcopy.tmp', maybe of a concurrent run) are not
    # destination files: never compare against or delete them as orphans.
    # Leftovers older than 24 h (crashed runs) are removed with --delete.
    tmp_old: List[str] = []
    for k in [k for k in dst_meta if k.endswith(TMP_SUFFIX)]:
        if dst_meta.pop(k)[1] < time.time() - 86400:
            tmp_old.append(k)

    # Case handling: only probe the destination when a name actually differs
    # from another one by case alone (rare), so normal runs pay nothing.
    case_state: List[bool] = []          # cached probe result
    def case_insensitive() -> bool:
        if not case_state:
            case_state.append(_dst_is_case_insensitive(dst, dst_meta, opts.dry_run))
        return case_state[0]

    seen_exact: Dict[str, str] = {}      # dst_rel -> first source rel
    seen_fold: Dict[str, str] = {}       # lower(dst_rel) -> first source rel
    dst_fold: Optional[Dict[str, str]] = None   # lower(dst rel) -> dst rel (lazy)

    for rel, (sz_src, mt_src) in src_meta.items():
        filename = rel.rsplit("/", 1)[-1]

        # Exclude check
        if any(fnmatch.fnmatch(filename, pat) for pat in excludes):
            continue

        src_file = src / rel
        dst_rel  = _sanitize_rel(rel)   # strip spaces from path components for dst fs
        if dst_rel != rel:
            _note_renamed(rel, dst_rel, opts, counters)
        dst_file = dst / dst_rel

        # Two source files with the same sanitised destination path (e.g.
        # ' foto.jpg' and 'foto.jpg') would overwrite each other: copy only
        # the first one.
        first = seen_exact.setdefault(dst_rel, rel)
        if first != rel:
            log_err(f"Name conflict: '{rel}' and '{first}' would both be copied to "
                    f"'{dst_rel}'; '{rel}' is not copied")
            work.append(("conflict", src_file, dst_file, rel))
            continue

        # Same for files that differ only in case on a case-insensitive
        # destination.
        fold  = dst_rel.lower()
        first = seen_fold.setdefault(fold, rel)
        if first != rel and case_insensitive():
            log_err(f"Case conflict: '{rel}' and '{first}' would be the same file "
                    f"on the case-insensitive destination; '{rel}' is not copied")
            work.append(("conflict", src_file, dst_file, rel))
            continue

        # Never replace or write through a symlink/special entry in dst
        if dst_links:
            parts = dst_rel.split("/")
            hit = next(("/".join(parts[:i]) for i in range(1, len(parts) + 1)
                        if "/".join(parts[:i]) in dst_links), None)
            if hit is not None:
                if hit == dst_rel:
                    log_warn(f"Not copied (destination is a symlink): {rel}", opts.quiet)
                elif hit not in reported_links:
                    reported_links.add(hit)
                    log_warn(f"Not copied (destination directory '{hit}' is a symlink): "
                             f"files below it are skipped", opts.quiet)
                counters.inc("not_copied")
                continue

        dst_key = dst_rel if dst_rel in dst_meta else None
        if dst_key is None and dst_meta:
            if dst_fold is None:
                dst_fold = {k.lower(): k for k in dst_meta}
            other = dst_fold.get(fold)
            if other is not None and case_insensitive():
                # Same file on this destination, only spelled differently
                log_warn(f"Case differs: source '{rel}' is '{other}' in the destination",
                         opts.quiet)
                dst_key = other

        if dst_key is not None:
            sz_dst, mt_dst = dst_meta[dst_key]
            if opts.size:
                action = "overwrite" if sz_src > sz_dst else "skip"
            elif opts.time:
                action = "overwrite" if mt_src > mt_dst + 5 else "skip"
            elif opts.hash:
                # Different size -> different content; no need to hash
                action = "overwrite" if sz_src != sz_dst else "hash"
            else:
                action = "skip"
        else:
            action = "new"

        work.append((action, src_file, dst_file, rel))

    # Files in dst that have no counterpart in src → candidates for deletion.
    # Safety: never delete after an incomplete source scan or with an empty source
    # (unreadable mount, wrong path, everything pruned) -- that would wipe dst.
    to_delete: Optional[List[str]] = None
    if src_errors:
        if opts.delete:
            log_err(f"--delete skipped: source scan incomplete ({src_errors} error(s))")
    elif not src_meta:
        if opts.delete:
            log_err("--delete skipped: source contains no files")
    elif not work:
        if opts.delete:
            log_err("--delete skipped: no source file left after --exclude")
    else:
        # Compare sanitised paths on both sides: files are stored in dst under
        # their sanitised name, so they must not count as orphans.
        src_sanitised = {_sanitize_rel(rel) for rel in src_meta}
        to_delete = [
            rel for rel in dst_meta
            if _sanitize_rel(rel) not in src_sanitised
            and not any(fnmatch.fnmatch(rel.rsplit("/", 1)[-1], pat) for pat in excludes)
        ]
        # On a case-insensitive destination 'foto.jpg' IS the source's
        # 'Foto.jpg': it must never be deleted as an orphan.
        if to_delete:
            src_fold = {r.lower() for r in src_sanitised}
            if any(_sanitize_rel(r).lower() in src_fold for r in to_delete) \
                    and case_insensitive():
                to_delete = [r for r in to_delete
                             if _sanitize_rel(r).lower() not in src_fold]
        to_delete += tmp_old

    return work, to_delete, src_errors + dst_errors, dirinfo


# ---------------------------------------------------------------------------
# Progress bar  (terminal width-aware, thread-safe update)
# ---------------------------------------------------------------------------
def _terminal_width() -> int:
    try:
        return os.get_terminal_size().columns
    except OSError:
        return 80


def progress_bar(current: int, total: int) -> str:
    pct      = current / total if total else 1.0
    # Reserve space for "  123/456 (100.0%)" suffix
    suffix   = f"  {current}/{total} ({pct*100:.1f}%)"
    bar_w    = max(10, _terminal_width() - len(suffix) - 4)
    filled   = int(bar_w * pct)
    bar      = "█" * filled + "░" * (bar_w - filled)
    return f"\r[{bar}]{suffix}"


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------
# Short flags removed on purpose: -d/-D differed only by case and one of them
# deletes files.  Only the long forms --delete / --exclude-dir exist.
_REMOVED_SHORT = {"d": "--delete / --exclude-dir"}


_EXAMPLES = """\
Examples (description, then short form, then the same command with long options):
  Dry run: show what would be copied, change nothing.
    jacp -n -v ~/Photos /media/usb/Photos
    jacp --dry-run --verbose ~/Photos /media/usb/Photos

  Copy new files only; existing files are skipped.
    jacp ~/Photos /media/usb/Photos

  Overwrite older files, copy in parallel, print only the summary.
    jacp -T -P -q ~/pCloud/Music /media/usb/Music
    jacp --time --parallel --quiet ~/pCloud/Music /media/usb/Music

  Compare by hash, skip temp/log files and .git / node_modules folders.
    jacp -H -e "*.tmp,*.log" --exclude-dir ".git,node_modules" ~/src /backup/src
    jacp --hash --exclude "*.tmp,*.log" --exclude-dir ".git,node_modules" ~/src /backup/src

  Like -H, but hash every file completely (slow, thorough).
    jacp --full-hash ~/Videos /media/usb/Videos

  Copy all matching files into ~/Apps (quoted wildcard is expanded by jacp).
    jacp '~/Downloads/*.AppImage' ~/Apps/

  Preview a mirror: also list destination files missing in the source.
  Run again without -n / --dry-run to really delete them.
    jacp -n --delete ~/Photos /media/usb/Photos
    jacp --dry-run --delete ~/Photos /media/usb/Photos

  Only delete destination files that are missing in the source; copy nothing.
    jacp -n --delete-only ~/Photos /media/usb/Photos
    jacp --dry-run --delete-only ~/Photos /media/usb/Photos

  Cron-friendly: verify every copy by hash and append the run to a log file.
    jacp -T -q --verify --log ~/jacp.log ~/Photos ~/pCloud/Photos
    jacp --time --quiet --verify --log ~/jacp.log ~/Photos ~/pCloud/Photos

  Check a finished backup without changing anything: list files that differ
  (Overwriting), are missing (New) or exist only in the destination (Deleting).
    jacp -n --full-hash --delete ~/Photos /media/usb/Photos

"""


def parse_args(argv=None):
    # Pre-process: lowercase flags + expand combined short flags (-HST -> -h -s -t).
    processed = []
    args = argv if argv is not None else sys.argv[1:]
    for a in args:
        if a.startswith("--"):
            processed.append(a.lower() if a.lower() in {
                "--hash", "--size", "--time", "--parallel",
                "--dry-run", "--verbose", "--quiet", "--help", "--exclude", "--exclude-dir",
                "--delete", "--version", "--full-hash", "--verify", "--log", "--strict", "--jobs",
                "--delete-only"
            } else a)
        elif a.startswith("-") and len(a) > 1 and not a.startswith("--"):
            for f in a[1:]:
                if f.lower() in _REMOVED_SHORT:
                    log_err(f"Option -{f} was removed (too easy to confuse); "
                            f"use {_REMOVED_SHORT[f.lower()]}")
                    sys.exit(2)
                processed.append("-" + f.lower())
        else:
            processed.append(a)

    # "-h" is --hash (short flags are case-insensitive), but "jacp -h"
    # without any path is almost always a request for help.
    show_help = "-h" in processed and not any(not a.startswith("-") for a in processed)

    parser = argparse.ArgumentParser(
        prog="jacp",
        usage="%(prog)s [OPTIONS] SOURCE [SOURCE ...] DESTINATION",
        description=f"Recursive copy with configurable conflict resolution.  v{__version__}",
        add_help=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=_EXAMPLES,
        allow_abbrev=False,   # no prefix matching (e.g. "--del" must not mean --delete)
    )

    # Conflict-resolution strategy: mutually exclusive
    strategy = parser.add_mutually_exclusive_group()
    strategy.add_argument("-h", "--hash",  dest="hash",      action="store_true",
                        help="Overwrite if hashes differ (xxh3_64 or sha1; partial for files >10 MB)")
    strategy.add_argument("--full-hash",   dest="full_hash", action="store_true",
                        help="Overwrite if hashes differ, always hashing the entire file (slower)")
    strategy.add_argument("-s", "--size",  dest="size",      action="store_true",
                        help="Overwrite destination if source is larger")
    strategy.add_argument("-t", "--time",  dest="time",      action="store_true",
                        help="Overwrite destination if source is newer (>5s)")
    parser.add_argument("-p", "--parallel", dest="parallel", action="store_true",
                        help=f"Copy using {os.cpu_count()} parallel threads (all cores)")
    parser.add_argument("--jobs",           dest="jobs",     type=int, default=None, metavar="N",
                        help="Copy using exactly N parallel threads (implies -P; "
                             "e.g. 2 for slow FUSE/NAS targets)")
    parser.add_argument("-n", "--dry-run",  dest="dry_run",  action="store_true",
                        help="Simulate only, no files are modified")
    parser.add_argument("-v", "--verbose",  dest="verbose",  action="store_true",
                        help="Show skipped files and hash details")
    parser.add_argument("-q", "--quiet",    dest="quiet",    action="store_true",
                        help="Suppress all per-file output; print only the final summary")
    parser.add_argument("--delete-only",    dest="delete_only", action="store_true",
                        help="Like --delete, but copy nothing: only delete files in "
                             "destination that are not in source")
    parser.add_argument("--delete",         dest="delete",   action="store_true",
                        help="Delete files in destination that are not in source "
                             "(refused if the source scan is incomplete or the source is empty)")
    parser.add_argument("-e", "--exclude",  dest="exclude",  action="append",
                        default=[], metavar="PATTERN",
                        help="Exclude filename pattern, e.g. '*.tmp' (repeatable, comma-separated)")
    parser.add_argument("--exclude-dir",    dest="exclude_dirs", action="append",
                        default=[], metavar="PATTERN",
                        help="Exclude directory by name/path, e.g. '.git' (repeatable, comma-separated)")
    parser.add_argument("--verify",         dest="verify",   action="store_true",
                        help="After copying, compare full hashes of source and copy; "
                             "on mismatch the copy is discarded and counted as error")
    parser.add_argument("--strict",         dest="strict",   action="store_true",
                        help="Exit code 1 also if files were not copied "
                             "(symlinks, special files), e.g. for backups")
    parser.add_argument("--log",            dest="log",      metavar="FILE", default=None,
                        help="Also append the whole run (without colours) to FILE")
    parser.add_argument("--version",        action="version", version=f"jacp {__version__}",
                        help="Show version and exit")
    parser.add_argument("-?", "--help",     action="help",   default=argparse.SUPPRESS,
                        help="Show this help message and exit.")
    parser.add_argument("paths", nargs="+", metavar="SOURCE ... DESTINATION",
                        help="One or more sources (wildcards like '*.AppImage' are expanded, "
                             "also when quoted) followed by the destination")

    if show_help:
        parser.print_help()
        sys.exit(0)
    opts = parser.parse_args(processed)
    if opts.jobs is not None:
        if opts.jobs < 1:
            parser.error("--jobs needs a number >= 1")
        opts.parallel = opts.jobs > 1
    opts.workers = opts.jobs if opts.jobs else (os.cpu_count() or 1)
    if len(opts.paths) < 2:
        parser.error("need at least one SOURCE and a DESTINATION")
    opts.sources     = opts.paths[:-1]
    opts.destination = opts.paths[-1]

    # --delete-only: the --delete machinery (and its safety checks), no copying
    if opts.delete_only:
        if opts.hash or opts.full_hash or opts.size or opts.time or opts.verify:
            parser.error("--delete-only copies nothing; it cannot be combined with "
                         "-H/--hash, --full-hash, -S/--size, -T/--time or --verify")
        opts.delete = True

    # --full-hash is hash-based; set opts.hash so the rest of the code uses one flag
    if opts.full_hash:
        opts.hash = True

    def _clean(pat: str) -> str:
        """Strip whitespace and stray shell quotes (Windows doesn't strip them)."""
        return pat.strip().strip("'\"")

    # Flatten comma-separated exclude / exclude-dir patterns
    opts.exclude = [
        _clean(pat)
        for entry in opts.exclude
        for pat in entry.split(",")
        if _clean(pat)
    ]
    opts.exclude_dirs = [
        _clean(pat).replace("\\", "/").strip("/")
        for entry in opts.exclude_dirs
        for pat in entry.split(",")
        if _clean(pat)
    ]
    return opts


# ---------------------------------------------------------------------------
# Elapsed time formatter
# ---------------------------------------------------------------------------
def fmt_elapsed(elapsed: float) -> str:
    if elapsed >= 3600:
        h = int(elapsed // 3600)
        m = int((elapsed % 3600) // 60)
        s = int(elapsed % 60)
        return f"{h}h {m:02d}m {s:02d}s"
    if elapsed >= 60:
        m = int(elapsed // 60)
        s = int(elapsed % 60)
        return f"{m}m {s:02d}s"
    if elapsed >= 1:
        return f"{elapsed:.3f}s"
    return f"{elapsed * 1000:.0f}ms"

def fmt_bytes(n: int) -> str:
    for unit in ("byte", "kB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}" if unit != "byte" else f"{n} {unit}"
        n /= 1024
    return f"{n:.1f} TB"



_GLOB_CHARS = ("*", "?", "[")


def _is_wildcard(pat: str) -> bool:
    """True if SOURCE argument 'pat' is expanded as a wildcard pattern
    (contains * ? [ and does not exist literally) -- see expand_sources."""
    pat_x = os.path.expanduser(pat)
    return any(c in pat_x for c in _GLOB_CHARS) and not os.path.lexists(pat_x)


def expand_sources(patterns: list) -> tuple:
    """Resolve SOURCE arguments into a list of existing paths.

    Patterns with wildcards (* ? [..]) are expanded with glob, so quoted
    patterns (and Windows, where the shell never expands) work like an
    unquoted shell glob.  A path that exists literally is never expanded.
    Returns (sources, missing, links): missing lists unmatched arguments,
    links lists wildcard matches that are symlinks (not copied, like symlinks
    inside a source directory).  Paths are made absolute but symlinks are not
    resolved, so a symlink given directly keeps its own name.
    """
    sources: list = []
    missing: list = []
    links: list = []
    for pat in patterns:
        pat_x = os.path.expanduser(pat)
        if not _is_wildcard(pat):
            if os.path.exists(pat_x):
                sources.append(Path(os.path.abspath(pat_x)))
            else:
                missing.append(pat)
            continue
        matches = sorted(glob.glob(pat_x))
        if matches:
            for m in matches:
                (links if os.path.islink(m) else sources).append(Path(os.path.abspath(m)))
        else:
            missing.append(pat)
    # Drop duplicates (e.g. overlapping patterns), keep order
    seen = set()
    unique = []
    for s in sources:
        if s not in seen:
            seen.add(s); unique.append(s)
    return unique, missing, links


def _single_file_action(src: Path, dst_file: Path, opts) -> str:
    if dst_file.exists():
        if opts.size:
            return "overwrite" if src.stat().st_size > dst_file.stat().st_size else "skip"
        if opts.time:
            return "overwrite" if src.stat().st_mtime > dst_file.stat().st_mtime + 5 else "skip"
        if opts.hash:
            return "overwrite" if src.stat().st_size != dst_file.stat().st_size else "hash"
        return "skip"
    return "new"


def _overlap(src: Path, dst: Path) -> Optional[str]:
    """How source and destination directories relate on disk.

    Returns 'same', 'dst_in_src' (destination below the source),
    'src_in_dst' (source below the destination) or None.  Symlinks are
    resolved; on Windows the comparison ignores case.
    """
    s = Path(os.path.normcase(str(src.resolve())))
    d = Path(os.path.normcase(str(dst.resolve())))
    if s == d:
        return "same"
    try:
        if dst.exists() and os.path.samefile(src, dst):
            return "same"
    except OSError:
        pass
    if s in d.parents:
        return "dst_in_src"
    if d in s.parents:
        return "src_in_dst"
    return None


def _check_overlap(src: Path, dst: Path, opts) -> Optional[str]:
    """Return an error message if copying src into dst is unsafe, else None.

    - same directory: nothing sensible to do
    - destination inside the source: the destination would be copied into
      itself (again on every run) -- allowed only if --exclude-dir prunes it
    - source inside the destination with --delete: the source files would be
      seen as orphans in the destination and deleted
    """
    kind = _overlap(src, dst)
    if kind == "same":
        return f"Source and destination are the same directory: {src}"
    if kind == "dst_in_src":
        rel = dst.resolve().relative_to(src.resolve()).as_posix()
        parts = rel.split("/")
        if not any(_is_excluded_dir("/".join(parts[:i]), opts.exclude_dirs)
                   for i in range(1, len(parts) + 1)):
            return (f"Destination lies inside the source ('{rel}'); it would be copied "
                    f"into itself.  Exclude it with --exclude-dir \"{rel}\"")
    if kind == "src_in_dst" and opts.delete:
        return ("--delete refused: the source lies inside the destination, so the "
                "source files themselves would be deleted as orphans")
    return None


def copy_file(src: Path, dst_file: Path, opts, counters: Counters) -> None:
    """Copy one source file (single-file mode)."""
    rel = src.name
    try:
        if dst_file.is_symlink():
            log_warn(f"Not copied (destination is a symlink): {dst_file}", opts.quiet)
            counters.inc("not_copied")
            return
        if dst_file.exists() and os.path.samefile(src, dst_file):
            log_err(f"Source and destination are the same file: '{src}'")
            counters.inc("errors")
            return
        action = _single_file_action(src, dst_file, opts)
    except OSError as exc:
        log_err(f"Cannot stat '{rel}': {exc}")
        counters.inc("errors")
        return
    process_work_item(action, src, dst_file, rel, opts, counters)


def _log_options(opts) -> None:
    active_opts = []
    if opts.size:        active_opts.append("Size")
    if opts.time:        active_opts.append("Time")
    if opts.full_hash:   active_opts.append(f"Full-Hash({_HASHER})")
    elif opts.hash:      active_opts.append(f"Hash({_HASHER})")
    if opts.parallel:    active_opts.append(f"Parallel({opts.workers} threads)")
    if opts.delete_only: active_opts.append("Delete-Only")
    elif opts.delete:    active_opts.append("Delete-Orphans")
    if opts.verify:      active_opts.append("Verify")
    if opts.strict:      active_opts.append("Strict")
    if opts.quiet:       active_opts.append("Quiet")
    if active_opts:
        log_info(f"Options     : {' '.join(active_opts)}", opts.quiet)
    if opts.exclude:
        log_info(f"Excludes    : {', '.join(opts.exclude)}", opts.quiet)
    if opts.exclude_dirs:
        log_info(f"Excl. dirs  : {', '.join(opts.exclude_dirs)}", opts.quiet)
    if opts.log:
        log_info(f"Log file    : {opts.log}", opts.quiet)


def copy_tree(src: Path, dst: Path, opts, counters: Counters) -> None:
    """Copy the contents of directory src into dst (directory mode, phases 1-3)."""
    global _progress_active

    # Phase 1: build work list (parallel directory scan)
    log_verbose("Scanning files ...", opts.verbose, quiet=opts.quiet)
    work, to_delete, scan_errors, (src_dirs, dst_dirs) = build_work_list(src, dst, opts, counters)
    counters.add("errors", scan_errors)
    if opts.delete and to_delete is None and not scan_errors:
        counters.inc("errors")   # refused deletion (empty source etc.) -> exit code 1
    total = len(work)
    log_verbose(f"Work list: {total} items", opts.verbose, quiet=opts.quiet)

    # Split into skips / case conflicts (counted in bulk) and actionable items
    actionable = [(a, s, d, r) for a, s, d, r in work if a not in ("skip", "conflict")]
    conflicts  = sum(1 for w in work if w[0] == "conflict")
    if opts.delete_only:
        # Copy nothing: only the deletion phase runs.  Name conflicts do not
        # matter here (nothing is copied), so they are not counted as errors.
        actionable, conflicts = [], 0
        total = sum(1 for w in work if w[0] == "skip")
    skip_count = total - len(actionable)
    counters.add("skipped", skip_count - conflicts)
    counters.add("errors", conflicts)

    # Phase 2: execute actionable items
    show_progress = sys.stdout.isatty() and not opts.verbose and not opts.quiet
    done          = 0

    def _update_progress():
        global _progress_active
        nonlocal done
        done += 1
        if show_progress:
            with _progress_lock:
                _progress_active = True
                print(progress_bar(done + skip_count, total),
                      end="", flush=True)

    if actionable:
        if opts.parallel and len(actionable) > 1:
            log_verbose(
                f"Starting {opts.workers} parallel threads ...", opts.verbose, quiet=opts.quiet)
            executor = ThreadPoolExecutor(max_workers=opts.workers)
            pending: set = set()
            try:
                pending = {
                    executor.submit(process_work_item, a, s, d, r, opts, counters)
                    for a, s, d, r in actionable
                }
                while pending:
                    # Short timeout keeps the main thread responsive to Ctrl+C
                    # (a blocking wait is not interruptible on Windows).
                    finished, pending = wait(pending, timeout=0.5,
                                             return_when=FIRST_COMPLETED)
                    for fut in finished:
                        fut.result()   # re-raise any exception from worker
                        _update_progress()
            except BaseException as exc:
                # Ctrl+C (or a worker crash): cancel everything not started
                # yet; copies already running are finished (they are atomic).
                running = sum(1 for f in pending if not f.cancel())
                _end_progress()
                if isinstance(exc, KeyboardInterrupt) and running:
                    log_err(f"Interrupted: waiting for {running} running "
                            f"cop{'y' if running == 1 else 'ies'} to finish ...")
                executor.shutdown(wait=True, cancel_futures=True)
                raise
            executor.shutdown(wait=True)
        else:
            for a, s, d, r in actionable:
                process_work_item(a, s, d, r, opts, counters)
                _update_progress()

        if show_progress:
            # Ensure bar reaches 100 % then move to new line
            print(progress_bar(total, total), end="", flush=True)
            _progress_active = False
            print()

    # Phase 2b: create empty source directories (directories that receive a
    # file were created by the copy already).  Same output in a dry run.
    missing_dirs = set() if opts.delete_only else src_dirs - dst_dirs
    if missing_dirs:
        implicit: set = set()
        for a, _s, _d, r in actionable:
            parts = _sanitize_rel(r).split("/")[:-1]
            for i in range(1, len(parts) + 1):
                implicit.add("/".join(parts[:i]))
        for d in sorted(missing_dirs - implicit):
            target = dst / d
            if target.is_dir() or target.is_symlink():   # other case on FAT/NTFS, or a link
                continue
            log_ok(f"New dir: {d}/", quiet=opts.quiet)
            if not opts.dry_run:
                try:
                    target.mkdir(parents=True, exist_ok=True)
                except OSError as exc:
                    log_err(f"Cannot create directory '{d}': {exc}")
                    counters.inc("errors")
                    continue
            counters.inc("dirs")

    # Phase 3: delete orphaned destination files (only with --delete)
    if opts.delete and to_delete:
        log_verbose(f"Orphaned files to delete: {len(to_delete)}", opts.verbose, quiet=opts.quiet)
        for rel in sorted(to_delete):
            log_del(f"Deleting: {rel}", quiet=opts.quiet)
            if not opts.dry_run:
                target = dst / rel
                try:
                    target.unlink()
                    # Remove empty parent directories up to dst
                    parent = target.parent
                    while parent != dst:
                        # keep directories that exist in the source
                        if parent.relative_to(dst).as_posix() in src_dirs:
                            break
                        try:
                            parent.rmdir()   # only succeeds if empty
                            parent = parent.parent
                        except OSError:
                            break
                    counters.inc("deleted")
                except OSError as exc:
                    log_err(f"Could not delete '{rel}': {exc}")
                    counters.inc("errors")
            else:
                counters.inc("deleted")


def main() -> None:
    _setup_console()          # never crash on umlauts / odd file names
    opts = parse_args()
    if opts.log:
        open_log(opts.log)
    try:
        _run(opts)
    except SystemExit as exc:
        close_log(exc.code)
        raise
    except BaseException as exc:      # e.g. Ctrl+C: still close the log
        close_log(type(exc).__name__)
        raise


def _run(opts) -> None:
    time_start = time.monotonic()
    counters   = Counters()
    try:
        _run_copy(opts, counters, time_start)
    except KeyboardInterrupt:
        _end_progress()
        log_err("Interrupted by user (Ctrl+C)")
        _print_summary(counters, time_start, opts, interrupted=True)
        sys.exit(130)


def _run_copy(opts, counters: Counters, time_start: float) -> None:

    # Path() already drops trailing separators but keeps roots ("/", "C:\")
    dst = Path(os.path.expanduser(opts.destination))
    sources, missing, wc_links = expand_sources(opts.sources)

    # ── Exactly one source argument resolving to one path: classic mode ─────
    # A wildcard always means "several sources", even with a single match,
    # so the result does not depend on how many paths happen to match.
    if len(opts.sources) == 1 and len(sources) == 1 and not _is_wildcard(opts.sources[0]):
        src = sources[0]
        if src.is_symlink():
            log_info(f"Source is a symlink, following it: {src} -> {os.path.realpath(src)}",
                     opts.quiet)

        if src.is_file() and opts.delete_only:
            log_err("--delete-only needs a source directory, not a single file"); sys.exit(1)
        if src.is_file():
            # dst can be a directory (copy into it) or a target filename
            # A trailing separator ("~/Apps/") always means a directory.
            dst_is_dir = dst.is_dir() or opts.destination.endswith(("/", os.sep))
            if dst_is_dir:
                name = _sanitize_rel(src.name)
                if name != src.name:
                    _note_renamed(src.name, name, opts, counters)
                dst_file = dst / name
            else:
                dst_file = dst
            copy_file(src, dst_file, opts, counters)
            _print_summary(counters, time_start, opts)
            sys.exit(_exit_code(counters, opts))

        if not src.is_dir():
            log_err(f"Source is not a directory: {src}"); sys.exit(1)
        if dst.exists() and not dst.is_dir():
            log_err(f"Destination exists but is not a directory: {dst}"); sys.exit(1)
        problem = _check_overlap(src, dst, opts)
        if problem:
            log_err(problem); sys.exit(1)

        if opts.dry_run:
            log_info("DRY-RUN -- no files will be modified.", opts.quiet)
        log_info(f"Source      : {src}", opts.quiet)
        log_info(f"Destination : {dst}", opts.quiet)
        _log_options(opts)
        if not opts.quiet:
            print()

        copy_tree(src, dst, opts, counters)
        _print_summary(counters, time_start, opts)
        sys.exit(_exit_code(counters, opts))
    # ─────────────────────────────────────────────────────────────────────────

    # ── Multiple sources (several arguments and/or wildcard matches) ────────
    # Files are copied into DESTINATION, directories to DESTINATION/<name>.
    for pat in missing:
        log_err(f"Source not found: {pat}")
    if not sources and not wc_links:
        sys.exit(1)
    if opts.delete:
        log_err("--delete is not supported with multiple sources or wildcards"); sys.exit(1)
    if dst.exists() and not dst.is_dir():
        log_err(f"Destination exists but is not a directory: {dst}"); sys.exit(1)

    if opts.dry_run:
        log_info("DRY-RUN -- no files will be modified.", opts.quiet)
    log_info(f"Sources     : {len(sources)}", opts.quiet)
    for s in sources:
        log_verbose(f"  {s}", opts.verbose, quiet=opts.quiet)
    log_info(f"Destination : {dst}", opts.quiet)
    _log_options(opts)
    if not opts.quiet:
        print()

    counters.add("errors", len(missing))
    for link in wc_links:
        log_warn(f"Not copied (symlink): {link}", opts.quiet)
        counters.inc("not_copied")
    claimed: Dict[str, Path] = {}        # destination name -> first source
    case_state: List[bool] = []

    def _name_taken(name: str, src: Path) -> bool:
        """True (and reported) if another source already uses this destination
        name, exactly or -- on a case-insensitive destination -- by case only."""
        other = claimed.get(name)
        if other is None:
            for n, o in claimed.items():
                if n.lower() == name.lower():
                    if not case_state:
                        try:   # existing top-level entries avoid a probe file
                            top = {e: (0, 0.0) for e in os.listdir(dst)} if dst.is_dir() else {}
                        except OSError:
                            top = {}
                        case_state.append(_dst_is_case_insensitive(dst, top, opts.dry_run))
                    if case_state[0]:
                        other = o
                    break
        if other is None:
            claimed[name] = src
            return False
        log_err(f"Name conflict: '{src}' and '{other}' would both be copied to "
                f"'{dst / name}'; '{src}' is not copied")
        counters.inc("errors")
        return True

    for src in sources:
        name = _sanitize_rel(src.name)
        if name != src.name and (src.is_file() or src.is_dir()):
            _note_renamed(src.name, name, opts, counters)
        if src.is_file():
            if any(fnmatch.fnmatch(src.name, pat) for pat in opts.exclude):
                continue
            if _name_taken(name, src):
                continue
            copy_file(src, dst / name, opts, counters)
        elif src.is_dir():
            if opts.exclude_dirs and _is_excluded_dir(src.name, opts.exclude_dirs):
                continue
            if _name_taken(name, src):
                continue
            if (dst / name).is_symlink():
                log_warn(f"Not copied (destination is a symlink): {dst / name}", opts.quiet)
                counters.inc("not_copied")
                continue
            problem = _check_overlap(src, dst / name, opts)
            if problem:
                log_err(problem)
                counters.inc("errors")
                continue
            log_info(f"Directory   : {src} -> {dst / name}", opts.quiet)
            copy_tree(src, dst / name, opts, counters)
        else:
            log_err(f"Source is neither file nor directory: {src}")
            counters.inc("errors")

    _print_summary(counters, time_start, opts)
    sys.exit(_exit_code(counters, opts))


def _exit_code(counters: Counters, opts) -> int:
    """1 on errors (and with --strict also if files were not copied), else 0."""
    if counters.errors or (opts.strict and counters.not_copied):
        return 1
    return 0


def _print_summary(counters: Counters, time_start: float, opts,
                   interrupted: bool = False) -> None:
    print()
    print("──────────────────────────────────────────")
    print(f" {DIM}jacp {__version__}{RST}")
    print("──────────────────────────────────────────")
    print(f" {GRN}Copied       :{RST} {counters.copied}")
    print(f" {YLW}Overwritten  :{RST} {counters.overwritten}")
    print(f" {DIM}Skipped      :{RST} {counters.skipped}")
    if counters.dirs:
        print(f" {GRN}Dirs created :{RST} {counters.dirs}")
    if counters.deleted:
        print(f" {RED}Deleted      :{RST} {counters.deleted}")
    if counters.not_copied:
        print(f" {YLW}Not copied   :{RST} {counters.not_copied} (symlinks / special files)")
    if counters.renamed:
        print(f" {YLW}Renamed      :{RST} {counters.renamed} (leading/trailing spaces stripped)")
    if counters.verified:
        print(f" {GRN}Verified     :{RST} {counters.verified}")
    print(f" {CYN}Bytes        :{RST} {fmt_bytes(counters.bytes)}")
    if counters.errors:
        print(f" {RED}Errors       : {counters.errors}{RST}")
    elapsed = time.monotonic() - time_start
    print(f" {CYN}Duration     :{RST} {fmt_elapsed(elapsed)}")
    if counters.bytes and not opts.dry_run and elapsed > 0:
        print(f" {CYN}Speed        :{RST} {fmt_bytes(int(counters.bytes / elapsed))}/s")
    print("──────────────────────────────────────────")
    if interrupted:
        print(f" {RED}Interrupted -- the run is incomplete (exit code 130){RST}")
    if opts.dry_run:
        print(f" {YLW}(Dry-run -- nothing was modified){RST}")
    elif getattr(opts, "delete_only", False):
        print(f" {YLW}(Delete-only -- nothing was copied){RST}")


if __name__ == "__main__":
    main()
