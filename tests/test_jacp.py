"""Tests for jacp (run with: python -m pytest -q)."""
import subprocess
import tempfile
import time
import sys
from pathlib import Path

import pytest

JACP = str(Path(__file__).resolve().parent.parent / "jacp.py")


def _fs_is_case_insensitive():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "Probe").touch()
        return (Path(d) / "pROBE").exists()


CASE_INSENSITIVE_FS = _fs_is_case_insensitive()
# These tests need source names that the file system itself cannot store.
needs_case_sensitive_fs = pytest.mark.skipif(
    CASE_INSENSITIVE_FS, reason="Foto.jpg and foto.jpg cannot both exist here")
needs_trailing_spaces = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows strips trailing spaces from names")


def run(*args):
    return subprocess.run([sys.executable, JACP, *map(str, args)],
                          capture_output=True, text=True)


def make_tree(root: Path):
    (root / "sub").mkdir(parents=True)
    for n in ("a", "b"):
        (root / f"{n}.AppImage").write_text(n)
    (root / "x.txt").write_text("x")
    (root / "sub" / "s.txt").write_text("s")


def test_quoted_wildcard_is_expanded(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("-H", f"{src}/*.AppImage", f"{dst}/")
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in dst.iterdir()) == ["a.AppImage", "b.AppImage"]


def test_multiple_sources_files_and_dirs(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run(src / "x.txt", src / "sub", dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "x.txt").read_text() == "x"
    assert (dst / "sub" / "s.txt").read_text() == "s"


def test_unmatched_wildcard_is_error_but_rest_copied(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run(src / "x.txt", f"{src}/nope*", dst)
    assert r.returncode == 1
    assert "Source not found" in r.stderr
    assert (dst / "x.txt").exists()


def test_delete_refused_with_multiple_sources(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "keep.txt").write_text("k")
    r = run("--delete", f"{src}/*", dst)
    assert r.returncode == 1
    assert (dst / "keep.txt").exists()


def test_single_dir_copies_contents(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "x.txt").exists() and (dst / "sub" / "s.txt").exists()


def test_literal_bracket_path_not_globbed(tmp_path):
    src = tmp_path / "dir[1]"
    src.mkdir()
    (src / "f.txt").write_text("f")
    r = run("-q", src, tmp_path / "dst")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "dst" / "f.txt").exists()


def test_missing_single_source(tmp_path):
    r = run(tmp_path / "nothing", tmp_path / "dst")
    assert r.returncode == 1
    assert "Source not found" in r.stderr


# --- 1.5.1 / 2.0.0: option safety, --delete safety ---------------------------------------

def test_short_d_and_D_are_rejected(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "keep.txt").write_text("k")
    for flag in ("-d", "-D", "-qd", "-qD"):
        r = run(flag, "sub", src, dst)
        assert r.returncode == 2, (flag, r.stderr)
        assert "removed" in r.stderr
        assert (dst / "keep.txt").exists() and not (dst / "x.txt").exists()


def test_long_options_cannot_be_abbreviated(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "keep.txt").write_text("k")
    r = run("--del", src, dst)
    assert r.returncode == 2
    assert (dst / "keep.txt").exists()


def test_exclude_dir_combined_and_comma_list(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    (src / "build_1").mkdir()
    (src / "build_1" / "o.txt").write_text("o")
    dst.mkdir()
    (dst / "keep.txt").write_text("k")
    r = run("-q", "--exclude-dir", "'sub,build_*'", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "keep.txt").exists() and (dst / "x.txt").exists()
    assert not (dst / "sub").exists() and not (dst / "build_1").exists()


def test_exclude_dir_long_option_any_case(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("--EXCLUDE-DIR", "sub", "-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert not (dst / "sub").exists()


def test_delete_removes_orphans(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "orphan.txt").write_text("o")
    r = run("-q", "--delete", src, dst)
    assert r.returncode == 0, r.stderr
    assert not (dst / "orphan.txt").exists()
    assert (dst / "x.txt").exists()


@needs_trailing_spaces
def test_delete_keeps_files_copied_under_sanitised_name(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / "Album ").mkdir(parents=True)
    (src / "Album " / "p.jpg").write_text("p")
    (src / " f.txt").write_text("f")
    r = run("-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "Album" / "p.jpg").exists() and (dst / "f.txt").exists()
    for _ in range(2):  # second run must not delete what the first one copied
        r = run("-q", "--delete", src, dst)
        assert r.returncode == 0, r.stderr
        assert (dst / "Album" / "p.jpg").exists() and (dst / "f.txt").exists()
        assert "Deleted" not in r.stdout


def test_delete_dry_run_shows_same_and_modifies_nothing(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "orphan.txt").write_text("o")
    r = run("-n", "--delete", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Deleting: orphan.txt" in r.stdout
    assert (dst / "orphan.txt").exists() and not (dst / "x.txt").exists()


def test_delete_refused_with_empty_source(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (dst / "keep.txt").write_text("k")
    r = run("--delete", src, dst)
    assert r.returncode == 1
    assert "--delete skipped" in r.stderr
    assert (dst / "keep.txt").exists()


def test_delete_refused_after_incomplete_source_scan(tmp_path, monkeypatch, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("jacp", JACP)
    jacp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jacp)

    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "sub").mkdir()
    (dst / "sub" / "s.txt").write_text("s")   # would look orphaned if 'sub' is unreadable
    (dst / "orphan.txt").write_text("o")

    real_scandir = jacp.os.scandir
    bad = str(src / "sub")

    def fake_scandir(path):
        if str(path) == bad:
            raise PermissionError(13, "Permission denied", bad)
        return real_scandir(path)

    monkeypatch.setattr(jacp.os, "scandir", fake_scandir)
    monkeypatch.setattr(sys, "argv", ["jacp", "-q", "--delete", str(src), str(dst)])
    try:
        jacp.main()
    except SystemExit as exc:
        code = exc.code
    assert code == 1
    assert "--delete skipped" in capsys.readouterr().err
    assert (dst / "sub" / "s.txt").exists() and (dst / "orphan.txt").exists()


def test_unreadable_source_dir_counts_as_error_without_delete(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("jacp", JACP)
    jacp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jacp)
    src = tmp_path / "src"
    make_tree(src)
    real_scandir = jacp.os.scandir

    def fake_scandir(path):
        if str(path) == str(src / "sub"):
            raise OSError(5, "Input/output error")
        return real_scandir(path)

    monkeypatch.setattr(jacp.os, "scandir", fake_scandir)
    meta, errors = jacp._scan_dir_meta(src)
    assert errors == 1 and "x.txt" in meta


# --- 2.0.0: per-file robustness, atomic copy ---------------------------------

def _load_jacp():
    import importlib.util
    spec = importlib.util.spec_from_file_location("jacp", JACP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_mkdir_error_is_counted_and_run_continues(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "sub").write_text("i am a file, not a dir")   # mkdir dst/sub fails
    r = run("-q", src, dst)
    assert r.returncode == 1
    assert "sub/s.txt" in r.stderr
    assert (dst / "x.txt").exists() and (dst / "a.AppImage").exists()


def test_entry_stat_error_counted_and_blocks_delete(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "x.txt").write_text("old")
    (dst / "orphan.txt").write_text("o")
    real_scandir = jacp.os.scandir

    class BadEntry:
        def __init__(self, e): self._e = e; self.path = e.path; self.name = e.name
        def is_dir(self, **kw): return self._e.is_dir(**kw)
        def is_file(self, **kw): return self._e.is_file(**kw)
        def stat(self, **kw): raise OSError(5, "Input/output error")

    class Wrap:
        def __init__(self, it): self._it = it
        def __enter__(self): self._it.__enter__(); return self
        def __exit__(self, *a): return self._it.__exit__(*a)
        def __iter__(self):
            for e in self._it:
                yield BadEntry(e) if e.name == "x.txt" and str(src) in e.path else e

    monkeypatch.setattr(jacp.os, "scandir", lambda p: Wrap(real_scandir(p)))
    monkeypatch.setattr(sys, "argv", ["jacp", "-q", "--delete", str(src), str(dst)])
    try:
        jacp.main()
    except SystemExit as exc:
        code = exc.code
    err = capsys.readouterr().err
    assert code == 1
    assert "x.txt" in err and "--delete skipped" in err
    assert (dst / "orphan.txt").exists()            # delete blocked
    assert (dst / "sub" / "s.txt").exists()         # rest still copied


def test_copy_is_atomic_on_failure(tmp_path, monkeypatch):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "big.bin").write_bytes(b"x" * 1000)

    def broken_copy2(s, d):
        Path(d).write_bytes(b"x" * 10)              # partial data, then failure
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(jacp.shutil, "copy2", broken_copy2)
    monkeypatch.setattr(sys, "argv", ["jacp", "-q", str(src), str(dst)])
    try:
        jacp.main()
    except SystemExit as exc:
        assert exc.code == 1
    assert list(dst.iterdir()) == []                # no truncated file, no temp file


def test_successful_copy_leaves_no_temp_and_keeps_mtime(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    os_mtime = 1_600_000_000
    import os
    os.utime(src / "x.txt", (os_mtime, os_mtime))
    r = run("-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert not list(dst.rglob("*.rcopy.tmp"))
    assert int((dst / "x.txt").stat().st_mtime) == os_mtime


# --- 2.1.0: partial hash (first + middle + last MB) --------------------------

def test_partial_hash_detects_change_in_middle(tmp_path):
    jacp = _load_jacp()
    size = 12 * 1024 * 1024
    a, b = tmp_path / "a.bin", tmp_path / "b.bin"
    data = bytearray(size)
    a.write_bytes(bytes(data))
    data[size // 2] = 1                        # change only in the middle MB
    b.write_bytes(bytes(data))
    assert jacp.partial_hash(a) != jacp.partial_hash(b)


def test_partial_hash_ignores_unsampled_region_but_full_hash_does_not(tmp_path):
    jacp = _load_jacp()
    size = 12 * 1024 * 1024
    a, b = tmp_path / "a.bin", tmp_path / "b.bin"
    data = bytearray(size)
    a.write_bytes(bytes(data))
    data[2 * 1024 * 1024] = 1                  # outside first/middle/last MB
    b.write_bytes(bytes(data))
    assert jacp.partial_hash(a) == jacp.partial_hash(b)
    assert jacp.partial_hash(a, full=True) != jacp.partial_hash(b, full=True)


def test_files_up_to_10mb_are_fully_hashed(tmp_path):
    jacp = _load_jacp()
    size = 10 * 1024 * 1024
    a, b = tmp_path / "a.bin", tmp_path / "b.bin"
    data = bytearray(size)
    a.write_bytes(bytes(data))
    data[2 * 1024 * 1024] = 1
    b.write_bytes(bytes(data))
    assert jacp.partial_hash(a) != jacp.partial_hash(b)


# --- jacp must stay directly executable ---------------------------------

def test_shebang_and_lf_line_endings():
    raw = Path(JACP).read_bytes()
    assert raw.startswith(b"#!/usr/bin/env python3\n")
    assert b"\r" not in raw


def test_help_shows_examples():
    r = run("--help")
    assert r.returncode == 0
    assert "Examples" in r.stdout and "--dry-run --verbose" in r.stdout and "--delete" in r.stdout and "-n -v" in r.stdout


# --- 2.2.0: case conflicts, --verify, --log, safe output, speed --------------

def _run_inproc(jacp, monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["jacp", *map(str, args)])
    try:
        jacp.main()
    except SystemExit as exc:
        return exc.code
    return 0


def test_case_probe_matches_real_fs(tmp_path):
    jacp = _load_jacp()
    dst = tmp_path / "dst"
    dst.mkdir()
    # the probe file is removed again
    assert jacp._dst_is_case_insensitive(dst, {}, dry_run=False) is CASE_INSENSITIVE_FS
    assert list(dst.iterdir()) == []
    (dst / "Foto.jpg").write_text("x")
    assert jacp._dst_is_case_insensitive(dst, {"Foto.jpg": (1, 0.0)}, False) is CASE_INSENSITIVE_FS
    # dry run into an empty destination: assume the worst
    assert jacp._dst_is_case_insensitive(tmp_path / "new", {}, dry_run=True) is True
    assert not (tmp_path / "new").exists()


@needs_case_sensitive_fs
def test_case_conflict_on_case_insensitive_dst(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    monkeypatch.setattr(jacp, "_dst_is_case_insensitive", lambda *a: True)
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    (src / "Foto.jpg").write_text("upper")
    (src / "foto.jpg").write_text("lower")
    (src / "other.txt").write_text("o")
    code = _run_inproc(jacp, monkeypatch, "-q", src, dst)
    err = capsys.readouterr().err
    assert code == 1
    assert "Case conflict" in err
    copied = sorted(p.name for p in dst.iterdir())
    assert "other.txt" in copied and len(copied) == 2   # only one of the two


@needs_case_sensitive_fs
def test_case_variants_copied_on_case_sensitive_dst(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    (src / "Foto.jpg").write_text("upper")
    (src / "foto.jpg").write_text("lower")
    r = run("-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Case conflict" not in r.stderr
    assert (dst / "Foto.jpg").read_text() == "upper"
    assert (dst / "foto.jpg").read_text() == "lower"


def test_case_differs_not_deleted_on_case_insensitive_dst(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    monkeypatch.setattr(jacp, "_dst_is_case_insensitive", lambda *a: True)
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "Foto.jpg").write_text("same")
    (dst / "foto.jpg").write_text("same")      # same file on FAT/NTFS
    (dst / "orphan.txt").write_text("o")
    code = _run_inproc(jacp, monkeypatch, "--delete", src, dst)
    out, err = capsys.readouterr()
    assert code == 0, err
    assert "Case differs" in err
    # foto.jpg is neither deleted as orphan nor copied again as Foto.jpg;
    # the real orphan is still deleted
    assert [p.name for p in dst.iterdir()] == ["foto.jpg"]


def test_verify_counts_verified_files(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("--verify", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Verified" in r.stdout
    assert (dst / "sub" / "s.txt").read_text() == "s"


def test_verify_mismatch_keeps_old_file(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "f.bin").write_bytes(b"new content")
    (dst / "f.bin").write_bytes(b"old")
    real_copy2 = jacp.shutil.copy2

    def corrupting_copy2(s, d):
        real_copy2(s, d)
        Path(d).write_bytes(b"new c0ntent")    # bit flip on the way

    monkeypatch.setattr(jacp.shutil, "copy2", corrupting_copy2)
    code = _run_inproc(jacp, monkeypatch, "-q", "-S", "--verify", src, dst)
    err = capsys.readouterr().err
    assert code == 1
    assert "verification failed" in err and "f.bin" in err
    assert (dst / "f.bin").read_bytes() == b"old"
    assert [p.name for p in dst.iterdir()] == ["f.bin"]   # no temp file left


def test_verify_not_done_in_dry_run(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("-n", "--verify", src, dst)
    assert r.returncode == 0, r.stderr
    assert not dst.exists()
    assert "Verified" not in r.stdout


def test_log_file_written_without_colours_and_appended(tmp_path):
    src, dst, log = tmp_path / "src", tmp_path / "dst", tmp_path / "run.log"
    make_tree(src)
    r = run("--log", log, src, dst)
    assert r.returncode == 0, r.stderr
    text = log.read_text(encoding="utf-8")
    assert "\x1b[" not in text
    assert "jacp" in text and "started" in text
    assert "New: x.txt" in text and "Copied       : 4" in text
    assert "exit code 0" in text
    run("-q", "--log", log, src, dst)
    text2 = log.read_text(encoding="utf-8")
    assert text2.startswith(text) and text2.count("started") == 2


def test_log_file_cannot_be_opened(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("--log", tmp_path / "nodir" / "x.log", src, dst)
    assert r.returncode == 2
    assert "Cannot open log file" in r.stderr
    assert not dst.exists()


def test_output_never_crashes_on_unencodable_names(tmp_path):
    import os
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    (src / "Grüße.txt").write_text("u")
    if sys.platform.startswith("linux"):
        (src / os.fsdecode(b"bad\xff.txt")).write_text("b")   # undecodable name
    env = dict(os.environ, PYTHONIOENCODING="ascii")
    r = subprocess.run([sys.executable, JACP, src, dst], capture_output=True,
                       env=env)
    assert r.returncode == 0, r.stderr
    assert (dst / "Grüße.txt").exists()
    # Windows output is always switched to UTF-8, elsewhere names are escaped
    expected = "Grüße.txt".encode() if sys.platform == "win32" else b"Gr\\xfc\\xdfe.txt"
    assert expected in r.stdout


def test_summary_shows_speed(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run(src, dst)
    assert r.returncode == 0, r.stderr
    assert "Speed" in r.stdout and "/s" in r.stdout
    r = run("-n", src, tmp_path / "dst2")
    assert "Speed" not in r.stdout


# --- 2.2.1: review fixes ------------------------------------------------------

def test_root_destination_is_not_turned_into_cwd(tmp_path, monkeypatch):
    jacp = _load_jacp()
    seen = []
    monkeypatch.setattr(jacp, "copy_tree", lambda s, d, o, c: seen.append(d))
    src = tmp_path / "src"
    make_tree(src)
    _run_inproc(jacp, monkeypatch, "-q", "-n", src, "/")
    assert seen == [Path("/")]
    seen.clear()
    _run_inproc(jacp, monkeypatch, "-q", "-n", src, str(tmp_path / "dst") + "/")
    assert seen == [tmp_path / "dst"]


def test_sanitised_name_conflict_copies_only_one(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    (src / "foto.jpg").write_text("a")
    (src / " foto.jpg").write_text("b")
    for args in (("-q",), ("-q", "-P")):
        r = run(*args, src, dst)
        assert r.returncode == 1
        assert "Name conflict" in r.stderr
        assert [p.name for p in dst.iterdir()] == ["foto.jpg"]


@needs_trailing_spaces
def test_sanitised_name_conflict_dry_run(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    (src / "foto.jpg").write_text("a")
    (src / "foto.jpg ").write_text("b")
    r = run("-n", src, dst)
    assert r.returncode == 1 and "Name conflict" in r.stderr
    assert not dst.exists()


def test_long_names_get_distinct_temp_files():
    jacp = _load_jacp()
    a, b = "x" * 210 + "a.jpg", "x" * 210 + "b.jpg"
    ta, tb = jacp._tmp_name(a), jacp._tmp_name(b)
    assert ta != tb
    assert len(ta) <= 255 and ta.endswith(jacp.TMP_SUFFIX)
    import os
    assert jacp._tmp_name("short.jpg") == f"short.jpg.{os.getpid()}" + jacp.TMP_SUFFIX


def test_long_names_with_same_prefix_both_copied(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    a, b = "x" * 200 + "a.jpg", "x" * 200 + "b.jpg"
    (src / a).write_text("a")
    (src / b).write_text("b")
    r = run("-q", "-P", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / a).read_text() == "a" and (dst / b).read_text() == "b"
    assert sorted(p.name for p in dst.iterdir()) == sorted([a, b])


def test_delete_refused_when_everything_excluded(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "junk.tmp").write_text("t")
    (dst / "photo.jpg").write_text("p")
    r = run("-q", "-e", "*.tmp", "--delete", src, dst)
    assert r.returncode == 1
    assert "--delete skipped" in r.stderr
    assert (dst / "photo.jpg").exists()


def test_delete_with_exclude_still_deletes_real_orphans(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "keep.jpg").write_text("k")
    (src / "junk.tmp").write_text("t")
    (dst / "orphan.jpg").write_text("o")
    (dst / "old.tmp").write_text("t")          # excluded: never deleted
    r = run("-q", "-e", "*.tmp", "--delete", src, dst)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in dst.iterdir()) == ["keep.jpg", "old.tmp"]


# --- 2.3.0: multi-source name conflicts, hash size shortcut, Ctrl+C -----------

def test_multi_source_same_file_name_is_conflict(tmp_path):
    a, b, dst = tmp_path / "a", tmp_path / "b", tmp_path / "dst"
    a.mkdir(); b.mkdir()
    (a / "x.txt").write_text("from a")
    (b / "x.txt").write_text("from b, longer")
    r = run("-q", "-S", a / "x.txt", b / "x.txt", dst)
    assert r.returncode == 1
    assert "Name conflict" in r.stderr
    assert (dst / "x.txt").read_text() == "from a"


def test_multi_source_same_dir_name_is_conflict(tmp_path):
    dst = tmp_path / "dst"
    for p in ("p1", "p2"):
        (tmp_path / p / "docs").mkdir(parents=True)
        (tmp_path / p / "docs" / "readme.txt").write_text(p)
    r = run("-q", "-T", f"{tmp_path}/p*/docs", dst)
    assert r.returncode == 1 and "Name conflict" in r.stderr
    assert (dst / "docs" / "readme.txt").read_text() == "p1"


def test_multi_source_distinct_names_still_fine(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("-q", f"{src}/*", dst)
    assert r.returncode == 0, r.stderr
    assert "Name conflict" not in r.stderr


def test_hash_mode_overwrites_without_hashing_when_size_differs(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "f.txt").write_text("new longer content")
    (dst / "f.txt").write_text("old")

    def no_hash(*a, **kw):
        raise AssertionError("must not hash files of different size")

    monkeypatch.setattr(jacp, "partial_hash", no_hash)
    assert _run_inproc(jacp, monkeypatch, "-q", "-H", src, dst) == 0
    assert (dst / "f.txt").read_text() == "new longer content"
    # single-file mode behaves the same
    (src / "f.txt").write_text("even longer new content")
    assert _run_inproc(jacp, monkeypatch, "-q", "--full-hash", src / "f.txt", dst) == 0
    assert (dst / "f.txt").read_text() == "even longer new content"


def test_hash_mode_same_size_still_hashes(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "f.txt").write_text("aaa")
    (dst / "f.txt").write_text("bbb")
    r = run("-v", "-H", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Hash SRC=" in r.stdout
    assert (dst / "f.txt").read_text() == "aaa"


def _tree_of(root: Path, n: int):
    root.mkdir()
    for i in range(n):
        (root / f"f{i:03d}.txt").write_text(str(i))


def test_ctrl_c_sequential_stops_cleanly(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    _tree_of(src, 10)
    real_copy2, calls = jacp.shutil.copy2, []

    def copy2(s, d):
        calls.append(s)
        if len(calls) == 3:
            Path(d).write_text("partial")
            raise KeyboardInterrupt
        return real_copy2(s, d)

    monkeypatch.setattr(jacp.shutil, "copy2", copy2)
    code = _run_inproc(jacp, monkeypatch, src, dst)
    out, err = capsys.readouterr()
    assert code == 130
    assert "Interrupted" in err and "Interrupted" in out     # message + summary
    files = sorted(p.name for p in dst.iterdir())
    assert len(files) == 2 and not any(f.endswith(jacp.TMP_SUFFIX) for f in files)


def test_ctrl_c_parallel_cancels_pending_files(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    _tree_of(src, 200)
    real_process = jacp.process_work_item

    def slow_process(*a, **kw):
        time.sleep(0.05)
        return real_process(*a, **kw)

    def interrupted_wait(*a, **kw):
        raise KeyboardInterrupt

    monkeypatch.setattr(jacp, "process_work_item", slow_process)
    monkeypatch.setattr(jacp, "wait", interrupted_wait)
    code = _run_inproc(jacp, monkeypatch, "-P", src, dst)
    out, err = capsys.readouterr()
    assert code == 130
    assert "Interrupted" in out
    files = [p.name for p in dst.iterdir()] if dst.exists() else []
    assert len(files) < 200                                   # rest was cancelled
    assert not any(f.endswith(jacp.TMP_SUFFIX) for f in files)


def test_ctrl_c_is_written_to_log(tmp_path, monkeypatch):
    jacp = _load_jacp()
    src, dst, log = tmp_path / "src", tmp_path / "dst", tmp_path / "run.log"
    _tree_of(src, 3)
    monkeypatch.setattr(jacp.shutil, "copy2",
                        lambda s, d: (_ for _ in ()).throw(KeyboardInterrupt))
    try:
        code = _run_inproc(jacp, monkeypatch, "-q", "--log", log, src, dst)
    finally:
        jacp.close_log()
    assert code == 130
    assert "exit code 130" in log.read_text(encoding="utf-8")


# --- 2.3.1: overlapping source and destination --------------------------------

def test_delete_refused_when_destination_contains_source(tmp_path):
    data = tmp_path / "data"
    (data / "src").mkdir(parents=True)
    (data / "src" / "foto.jpg").write_text("original")
    (data / "other.txt").write_text("o")
    for args in (("--delete",), ("-n", "--delete"), ("-P", "--delete")):
        r = run(*args, data / "src", data)
        assert r.returncode == 1
        assert "source lies inside the destination" in r.stderr
        assert (data / "src" / "foto.jpg").read_text() == "original"
        assert (data / "other.txt").exists()
        assert not (data / "foto.jpg").exists()   # refused before copying


def test_copy_into_parent_without_delete_still_works(tmp_path):
    data = tmp_path / "data"
    (data / "src").mkdir(parents=True)
    (data / "src" / "foto.jpg").write_text("f")
    r = run("-q", data / "src", data)
    assert r.returncode == 0, r.stderr
    assert (data / "foto.jpg").exists() and (data / "src" / "foto.jpg").exists()


def test_same_directory_refused(tmp_path):
    src = tmp_path / "src"
    make_tree(src)
    for dst in (src, f"{src}/", src / "sub" / ".."):
        r = run("--delete", src, dst)
        assert r.returncode == 1 and "same directory" in r.stderr
    assert (src / "x.txt").exists()


def test_same_directory_via_symlink_refused(tmp_path):
    import os
    src = tmp_path / "src"
    make_tree(src)
    link = tmp_path / "link"
    os.symlink(src, link)
    r = run("--delete", src, link)
    assert r.returncode == 1 and "same directory" in r.stderr


def test_destination_inside_source_refused_unless_excluded(tmp_path):
    src = tmp_path / "src"
    make_tree(src)
    r = run("-q", src, src / "backup")
    assert r.returncode == 1 and "inside the source" in r.stderr
    assert not (src / "backup").exists()
    r = run("-q", "--exclude-dir", "backup", src, src / "backup")
    assert r.returncode == 0, r.stderr
    assert (src / "backup" / "x.txt").exists()
    assert not (src / "backup" / "backup").exists()
    r = run("-q", "--exclude-dir", "backup", src, src / "backup")   # second run: stable
    assert r.returncode == 0 and not (src / "backup" / "backup").exists()


def test_single_file_onto_itself_is_error(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("keep")
    r = run("-S", f, tmp_path)
    assert r.returncode == 1 and "same file" in r.stderr
    assert f.read_text() == "keep"


def test_multi_source_dir_overlapping_destination_is_error(tmp_path):
    a = tmp_path / "a"
    make_tree(a)
    r = run("-q", f"{a}/*", a)          # a/sub -> a/sub (same), files onto themselves
    assert r.returncode == 1
    assert "same directory" in r.stderr and "same file" in r.stderr
    assert (a / "sub" / "s.txt").read_text() == "s"


# --- 2.4.0: Perplexity review --------------------------------------------------

def test_tilde_in_destination_is_expanded(tmp_path):
    import os
    src = tmp_path / "src"
    make_tree(src)
    home = tmp_path / "home"
    home.mkdir()
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    r = subprocess.run([sys.executable, JACP, "-q", str(src), "~/ziel"],
                       capture_output=True, text=True, cwd=tmp_path, env=env)
    assert r.returncode == 0, r.stderr
    assert (home / "ziel" / "x.txt").exists()
    assert not (tmp_path / "~").exists()


def test_symlinks_and_special_files_are_reported(tmp_path):
    import os
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    os.symlink("x.txt", src / "link.txt")
    os.symlink("sub", src / "linkdir")
    if hasattr(os, "mkfifo"):
        os.mkfifo(src / "fifo")
    r = run(src, dst)
    assert r.returncode == 0, r.stderr
    assert "Not copied (symlink): link.txt" in r.stderr
    assert "Not copied (symlink): linkdir" in r.stderr
    assert "Not copied" in r.stdout                        # summary line
    assert not (dst / "link.txt").exists() and not (dst / "linkdir").exists()
    r = run("-q", src, tmp_path / "dst2")
    assert "Not copied (symlink)" not in r.stderr          # -q: only summary
    assert "Not copied" in r.stdout


def test_empty_directories_are_created(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    (src / "empty" / "deeper").mkdir(parents=True)
    (src / "only_tmp").mkdir()
    (src / "only_tmp" / "a.tmp").write_text("t")
    r = run("-n", "-e", "*.tmp", src, dst)
    assert "New dir: empty/deeper/" in r.stdout and not dst.exists()
    r = run("-e", "*.tmp", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "empty" / "deeper").is_dir() and (dst / "only_tmp").is_dir()
    assert "New dir: sub/" not in r.stdout                 # created by its file
    r = run(src, dst)                                      # second run: nothing new
    assert "New dir" not in r.stdout


def test_delete_keeps_directories_that_exist_in_source(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / "keep").mkdir(parents=True)
    (src / "f.txt").write_text("f")
    (dst / "keep").mkdir(parents=True)
    (dst / "keep" / "orphan.txt").write_text("o")
    (dst / "gone").mkdir()
    (dst / "gone" / "orphan.txt").write_text("o")
    r = run("-q", "--delete", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "keep").is_dir() and not (dst / "keep" / "orphan.txt").exists()
    assert not (dst / "gone").exists()


@needs_trailing_spaces
def test_path_sanitised_is_warning_not_error(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / "dir ").mkdir(parents=True)
    (src / "dir " / "f.txt").write_text("f")
    r = run(src, dst)
    assert r.returncode == 0
    assert "[WARN]" in r.stderr and "[ERR]" not in r.stderr
    r = run("-q", src, tmp_path / "dst2")
    assert "Path sanitised" not in r.stderr


def test_concurrent_runs_use_different_temp_files(tmp_path, monkeypatch):
    jacp = _load_jacp()
    monkeypatch.setattr(jacp.os, "getpid", lambda: 111)
    a = jacp._tmp_name("f.jpg")
    monkeypatch.setattr(jacp.os, "getpid", lambda: 222)
    assert jacp._tmp_name("f.jpg") != a


def test_temp_files_ignored_and_only_stale_ones_deleted(tmp_path):
    import os
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "f.txt").write_text("f")
    fresh = dst / "g.txt.999.rcopy.tmp"          # maybe a concurrent run
    stale = dst / "h.txt.998.rcopy.tmp"          # crashed run, 2 days old
    fresh.write_text("x"); stale.write_text("x")
    old = time.time() - 2 * 86400
    os.utime(stale, (old, old))
    r = run("-q", "--delete", src, dst)
    assert r.returncode == 0, r.stderr
    assert fresh.exists() and not stale.exists()
    assert "Deleted      :\x1b[0m 1" in r.stdout


def test_incomplete_destination_scan_copies_nothing(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "x.txt").write_text("precious")
    real_scandir = jacp.os.scandir

    def fake_scandir(path):
        if str(path) == str(dst):
            raise PermissionError(13, "Permission denied", str(dst))
        return real_scandir(path)

    monkeypatch.setattr(jacp.os, "scandir", fake_scandir)
    code = _run_inproc(jacp, monkeypatch, "-q", "-P", src, dst)
    err = capsys.readouterr().err
    assert code == 1
    assert "Destination scan incomplete" in err
    monkeypatch.setattr(jacp.os, "scandir", real_scandir)
    assert (dst / "x.txt").read_text() == "precious"
    assert sorted(p.name for p in dst.iterdir()) == ["x.txt"]


def test_full_hash_option_display(tmp_path):
    src = tmp_path / "src"
    make_tree(src)
    r = run("-n", "--full-hash", src, tmp_path / "dst")
    assert "Full-Hash(" in r.stdout and " Hash(" not in r.stdout


# --- 3.0.0: wildcard semantics, trailing slash, -h ------------------------------

def test_wildcard_with_one_file_match_goes_into_directory(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "one.AppImage").write_text("1")
    apps = tmp_path / "Apps"                     # does not exist yet
    r = run("-q", f"{src}/*.AppImage", apps)
    assert r.returncode == 0, r.stderr
    assert apps.is_dir() and (apps / "one.AppImage").read_text() == "1"


def test_wildcard_with_one_dir_match_keeps_dir_name(tmp_path):
    (tmp_path / "w" / "docs").mkdir(parents=True)
    (tmp_path / "w" / "docs" / "d.txt").write_text("d")
    dst = tmp_path / "dst"
    r = run("-q", f"{tmp_path}/w/doc*", dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "docs" / "d.txt").exists() and not (dst / "d.txt").exists()


def test_delete_refused_with_wildcard_even_with_one_match(tmp_path):
    (tmp_path / "w" / "docs").mkdir(parents=True)
    (tmp_path / "w" / "docs" / "d.txt").write_text("d")
    dst = tmp_path / "dst"
    dst.mkdir()
    (dst / "keep.txt").write_text("k")
    r = run("--delete", f"{tmp_path}/w/doc*", dst)
    assert r.returncode == 1 and "wildcards" in r.stderr
    assert (dst / "keep.txt").exists()


def test_literal_path_without_wildcard_is_still_classic(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    r = run("-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "x.txt").exists() and not (dst / "src").exists()


def test_trailing_slash_destination_is_directory_for_single_file(tmp_path):
    f = tmp_path / "one.AppImage"
    f.write_text("1")
    r = run("-q", f, f"{tmp_path / 'Apps'}/")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "Apps" / "one.AppImage").read_text() == "1"
    r = run("-q", f, tmp_path / "renamed.AppImage")     # without slash: target file name
    assert r.returncode == 0 and (tmp_path / "renamed.AppImage").is_file()


def test_lowercase_h_without_paths_shows_help(tmp_path):
    for args in (("-h",), ("-H",), ("-hv",)):
        r = run(*args)
        assert r.returncode == 0, r.stderr
        assert "usage:" in r.stdout and "--hash" in r.stdout


def test_h_with_paths_still_means_hash(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "f.txt").write_text("aaa")
    (dst / "f.txt").write_text("bbb")
    r = run("-h", src, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "f.txt").read_text() == "aaa"


# --- 3.1.0: renamed counter, --strict, error count, dst symlinks ----------------

def test_renamed_paths_counted_in_summary_also_quiet(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / " lead").mkdir(parents=True)
    (src / " lead" / "f.txt").write_text("f")
    (src / "ok.txt").write_text("o")
    r = run("-q", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Renamed" in r.stdout and "Path sanitised" not in r.stderr
    assert (dst / "lead" / "f.txt").exists()
    r = run("-q", src, tmp_path / "plain_dst2")
    assert "Renamed      :\x1b[0m 1" in r.stdout


def test_renamed_in_single_file_and_multi_source_mode(tmp_path):
    f = tmp_path / " trail.txt"
    f.write_text("t")
    dst = tmp_path / "dst"
    dst.mkdir()
    r = run(f, dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "trail.txt").exists() and "Renamed" in r.stdout
    dst2 = tmp_path / "dst2"
    other = tmp_path / "other.txt"
    other.write_text("o")
    r = run(f, other, dst2)
    assert r.returncode == 0, r.stderr
    assert (dst2 / "trail.txt").exists() and "Renamed" in r.stdout


def test_strict_makes_not_copied_an_error(tmp_path):
    import os
    src = tmp_path / "src"
    make_tree(src)
    os.symlink("x.txt", src / "link.txt")
    r = run("-q", src, tmp_path / "d1")
    assert r.returncode == 0, r.stderr                  # default unchanged
    r = run("-q", "--strict", src, tmp_path / "d2")
    assert r.returncode == 1
    assert (tmp_path / "d2" / "x.txt").exists()         # everything else copied
    r = run("-q", "--STRICT", src / "sub", tmp_path / "d3")
    assert r.returncode == 0, r.stderr                  # no symlink there: strict passes


def test_incomplete_destination_scan_with_delete_counts_one_error(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    real_scandir = jacp.os.scandir

    def fake_scandir(path):
        if str(path) == str(dst):
            raise PermissionError(13, "Permission denied", str(dst))
        return real_scandir(path)

    monkeypatch.setattr(jacp.os, "scandir", fake_scandir)
    code = _run_inproc(jacp, monkeypatch, "--delete", src, dst)
    out = capsys.readouterr().out
    assert code == 1
    assert "Errors       : 1" in out


def test_symlink_in_destination_is_never_replaced(tmp_path):
    import os
    src, dst, outside = tmp_path / "src", tmp_path / "dst", tmp_path / "outside.txt"
    src.mkdir(); dst.mkdir()
    outside.write_text("must stay")
    (src / "a.txt").write_text("new")
    (src / "b.txt").write_text("b")
    os.symlink(outside, dst / "a.txt")
    os.symlink(outside, dst / "other_link")
    for args in (("--delete",), ("-T",), ("-H",)):
        r = run(*args, src, dst)
        assert r.returncode == 0, r.stderr
        assert "Not copied (destination is a symlink): a.txt" in r.stderr
        assert outside.read_text() == "must stay"
        assert (dst / "a.txt").is_symlink()                 # left alone
        assert (dst / "other_link").is_symlink()            # never deleted
        assert (dst / "b.txt").read_text() == "b"
    r = run("-q", "--strict", src, dst)
    assert r.returncode == 1


# --- 3.1.1: review hardening -----------------------------------------------------

def test_unexpected_exception_counted_and_run_continues_parallel(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    for i in range(20):
        (src / f"f{i:02d}.txt").write_text(str(i))
    real_copy2 = jacp.shutil.copy2

    def copy2(s, d):
        if Path(s).name == "f05.txt":
            raise ValueError("weird file")
        return real_copy2(s, d)

    monkeypatch.setattr(jacp.shutil, "copy2", copy2)
    for args in (("-q", "-P"), ("-q",)):
        if dst.exists():
            import shutil as _sh; _sh.rmtree(dst)
        code = _run_inproc(jacp, monkeypatch, *args, src, dst)
        err = capsys.readouterr().err
        assert code == 1
        assert "Error copying 'f05.txt': ValueError: weird file" in err
        names = sorted(p.name for p in dst.iterdir())
        assert len(names) == 19 and "f05.txt" not in names   # rest copied, no temp left


def test_partial_hash_uses_size_of_opened_file(tmp_path, monkeypatch):
    jacp = _load_jacp()
    f = tmp_path / "big.bin"
    f.write_bytes(b"a" * (11 * 1024 * 1024))
    h1 = jacp.partial_hash(f)
    # A stale (wrong) stat result must not influence the sampled offsets
    real_stat = Path.stat
    monkeypatch.setattr(Path, "stat", lambda self, **kw: (_ for _ in ()).throw(
        AssertionError("partial_hash must not stat by path")))
    assert jacp.partial_hash(f) == h1
    monkeypatch.setattr(Path, "stat", real_stat)


@needs_case_sensitive_fs
def test_multi_source_case_probe_uses_existing_entries(tmp_path, monkeypatch):
    jacp = _load_jacp()
    dst = tmp_path / "dst"
    dst.mkdir()
    (dst / "Existing.txt").write_text("e")
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    (a / "Foto.jpg").write_text("1")
    (b / "foto.jpg").write_text("2")
    calls = []
    real_mkstemp = jacp.tempfile.mkstemp
    monkeypatch.setattr(jacp.tempfile, "mkstemp",
                        lambda *x, **k: calls.append(1) or real_mkstemp(*x, **k))
    code = _run_inproc(jacp, monkeypatch, "-q", a / "Foto.jpg", b / "foto.jpg", dst)
    assert code == 0                      # case-sensitive test fs: both copied
    assert calls == []                    # no probe file written
    assert (dst / "Foto.jpg").exists() and (dst / "foto.jpg").exists()


# --- 3.2.0: --jobs N ---------------------------------------------------------------

def test_jobs_sets_thread_count_and_implies_parallel(tmp_path, monkeypatch):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    _tree_of(src, 10)
    seen = []
    real_tpe = jacp.ThreadPoolExecutor
    monkeypatch.setattr(jacp, "ThreadPoolExecutor",
                        lambda max_workers: seen.append(max_workers) or real_tpe(max_workers))
    assert _run_inproc(jacp, monkeypatch, "-q", "--jobs", "2", src, dst) == 0
    assert seen == [2] and len(list(dst.iterdir())) == 10


def test_jobs_one_is_sequential_and_p_uses_all_cores(tmp_path, monkeypatch):
    import os
    jacp = _load_jacp()
    src = tmp_path / "src"
    _tree_of(src, 5)
    seen = []
    real_tpe = jacp.ThreadPoolExecutor
    monkeypatch.setattr(jacp, "ThreadPoolExecutor",
                        lambda max_workers: seen.append(max_workers) or real_tpe(max_workers))
    assert _run_inproc(jacp, monkeypatch, "-q", "--jobs", "1", src, tmp_path / "d1") == 0
    assert seen == []
    assert _run_inproc(jacp, monkeypatch, "-q", "-P", src, tmp_path / "d2") == 0
    assert seen == [os.cpu_count()]


def test_jobs_rejects_zero_and_text(tmp_path):
    src = tmp_path / "src"
    make_tree(src)
    for val in ("0", "x"):
        r = run("--jobs", val, src, tmp_path / "dst")
        assert r.returncode == 2
    assert not (tmp_path / "dst").exists()


# --- 3.3.0: symlink handling for sources, wildcards and destination -------------

def test_symlinked_dir_in_destination_is_not_written_through(tmp_path):
    import os
    src, dst, outside = tmp_path / "src", tmp_path / "dst", tmp_path / "outside"
    (src / "sub").mkdir(parents=True)
    (src / "sub" / "new.txt").write_text("n")
    (src / "sub" / "new2.txt").write_text("n")
    (src / "top.txt").write_text("t")
    outside.mkdir(); dst.mkdir()
    os.symlink(outside, dst / "sub")
    r = run(src, dst)
    assert r.returncode == 0, r.stderr
    assert list(outside.iterdir()) == []                   # nothing written through
    assert r.stderr.count("destination directory 'sub' is a symlink") == 1
    assert "Not copied   :\x1b[0m 2" in r.stdout
    assert (dst / "top.txt").exists()


def test_single_file_mode_never_replaces_destination_symlink(tmp_path):
    import os
    outside = tmp_path / "outside.txt"
    outside.write_text("must stay")
    dst = tmp_path / "dst"
    dst.mkdir()
    os.symlink(outside, dst / "o.txt")
    f = tmp_path / "o.txt"
    f.write_text("NEW, larger")
    for args in ((), ("-S",), ("-T",)):
        r = run(*args, f, dst)
        assert r.returncode == 0, r.stderr
        assert "Not copied (destination is a symlink)" in r.stderr
        assert (dst / "o.txt").is_symlink() and outside.read_text() == "must stay"


def test_wildcard_symlink_matches_are_reported_not_copied(tmp_path):
    import os
    src = tmp_path / "src"
    (src / "realdir").mkdir(parents=True)
    (src / "realdir" / "f").write_text("f")
    (src / "real.txt").write_text("r")
    os.symlink("real.txt", src / "link.txt")
    os.symlink("realdir", src / "linkdir")
    os.symlink(tmp_path, src / "outside_link")
    dst = tmp_path / "dst"
    r = run(f"{src}/*", dst)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in dst.iterdir()) == ["real.txt", "realdir"]
    for name in ("link.txt", "linkdir", "outside_link"):
        assert f"Not copied (symlink): {src / name}" in r.stderr
    assert "Not copied   :\x1b[0m 3" in r.stdout
    r = run("-q", "--strict", f"{src}/*", tmp_path / "dst2")
    assert r.returncode == 1


def test_wildcard_matching_only_symlinks(tmp_path):
    import os
    src = tmp_path / "src"
    src.mkdir()
    (src / "real.dat").write_text("r")
    os.symlink("real.dat", src / "l.txt")
    r = run(f"{src}/*.txt", tmp_path / "dst")
    assert r.returncode == 0, r.stderr
    assert "Not copied (symlink)" in r.stderr


def test_direct_symlink_source_is_followed_and_keeps_its_name(tmp_path):
    import os
    src = tmp_path / "src"
    (src / "realdir").mkdir(parents=True)
    (src / "realdir" / "f.txt").write_text("f")
    (src / "real.txt").write_text("r")
    os.symlink("real.txt", src / "link.txt")
    os.symlink("realdir", src / "linkdir")
    dst = tmp_path / "dst"
    dst.mkdir()
    r = run("-q", src / "link.txt", dst)
    assert r.returncode == 0, r.stderr
    assert (dst / "link.txt").read_text() == "r" and not (dst / "link.txt").is_symlink()
    assert not (dst / "real.txt").exists()
    r = run(src / "linkdir", tmp_path / "dst2")                 # classic dir mode
    assert r.returncode == 0, r.stderr
    assert "Source is a symlink" in r.stdout
    assert (tmp_path / "dst2" / "f.txt").exists()
    r = run("-q", src / "linkdir", src / "real.txt", tmp_path / "dst3")   # multi mode
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "dst3" / "linkdir" / "f.txt").exists()


def test_verify_reports_source_changed_during_copy(tmp_path, monkeypatch, capsys):
    jacp = _load_jacp()
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    f = src / "live.log"
    f.write_text("line 1\n")
    real_copy2 = jacp.shutil.copy2

    def copy2_while_appending(s, d):
        real_copy2(s, d)
        with open(s, "a") as fh:                  # writer appends during copy
            fh.write("line 2\n")

    monkeypatch.setattr(jacp.shutil, "copy2", copy2_while_appending)
    code = _run_inproc(jacp, monkeypatch, "-q", "--verify", src, dst)
    err = capsys.readouterr().err
    assert code == 1
    assert "source file changed while it was copied" in err
    assert not (dst / "live.log").exists()


def test_backup_check_example_reports_differences(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (src / "same.txt").write_text("same")
    (dst / "same.txt").write_text("same")
    (src / "diff.txt").write_text("aaaa")
    (dst / "diff.txt").write_text("bbbb")
    (src / "missing.txt").write_text("m")
    (dst / "extra.txt").write_text("e")
    r = run("-n", "--full-hash", "--delete", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Overwriting: diff.txt" in r.stdout
    assert "New: missing.txt" in r.stdout
    assert "Deleting: extra.txt" in r.stdout
    assert "same.txt" not in r.stdout
    assert (dst / "diff.txt").read_text() == "bbbb" and (dst / "extra.txt").exists()


# --- 3.4.0: --delete-only ------------------------------------------------------------

def test_delete_only_deletes_orphans_and_copies_nothing(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    (src / "empty").mkdir()
    dst.mkdir()
    (dst / "x.txt").write_text("old x")                 # exists in source: kept as is
    (dst / "orphan.txt").write_text("o")
    (dst / "gone").mkdir()
    (dst / "gone" / "o2.txt").write_text("o")
    r = run("--delete-only", src, dst)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in dst.iterdir()) == ["x.txt"]
    assert (dst / "x.txt").read_text() == "old x"       # not overwritten
    assert "Delete-only -- nothing was copied" in r.stdout
    assert "Deleted      :\x1b[0m 2" in r.stdout
    assert "Copied       :\x1b[0m 0" in r.stdout


def test_delete_only_dry_run_changes_nothing(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    (dst / "orphan.txt").write_text("o")
    r = run("-n", "--delete-only", src, dst)
    assert r.returncode == 0, r.stderr
    assert "Deleting: orphan.txt" in r.stdout and "New:" not in r.stdout
    assert sorted(p.name for p in dst.iterdir()) == ["orphan.txt"]


def test_delete_only_keeps_all_delete_safety_checks(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir(); dst.mkdir()
    (dst / "keep.txt").write_text("k")
    r = run("--delete-only", src, dst)                  # empty source
    assert r.returncode == 1 and "--delete skipped" in r.stderr
    (src / "junk.tmp").write_text("t")
    r = run("--delete-only", "-e", "*.tmp", src, dst)    # everything excluded
    assert r.returncode == 1
    r = run("--delete-only", f"{src}/*", dst)            # wildcard
    assert r.returncode == 1
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "f.txt").write_text("f")
    r = run("--delete-only", tmp_path / "data", tmp_path)   # source inside destination
    assert r.returncode == 1 and "source lies inside the destination" in r.stderr
    assert (dst / "keep.txt").exists() and (tmp_path / "data" / "f.txt").exists()


def test_delete_only_rejects_copy_options_and_single_file(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    for opt in ("-H", "--full-hash", "-S", "-T", "--verify"):
        r = run("--delete-only", opt, src, dst)
        assert r.returncode == 2 and "--delete-only" in r.stderr
    r = run("--delete-only", src / "x.txt", dst)
    assert r.returncode == 1 and "needs a source directory" in r.stderr
    assert not dst.exists()


def test_delete_only_parallel_and_quiet(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_tree(src)
    dst.mkdir()
    for i in range(5):
        (dst / f"orphan{i}.txt").write_text("o")
    r = run("-q", "-P", "--delete-only", src, dst)
    assert r.returncode == 0, r.stderr
    assert list(dst.iterdir()) == []


def test_man_page_lists_all_long_options():
    import re
    man = Path(JACP).parent / "packaging" / "jacp.1"
    text = man.read_text().replace("\\-", "-")
    options = set(re.findall(r"--[a-z][a-z-]*", run("--help").stdout.split("Examples")[0]))
    assert "--delete-only" in options
    documented = set(re.findall(r"--[a-z][a-z-]*", text))
    assert options <= documented, options - documented
