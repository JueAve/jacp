#!/bin/sh
# Build the wheel, the sdist and the .deb into dist/.
# Needs: python3 with the 'build' module, dpkg-deb, gzip.
# Usage: sh packaging/build.sh
set -eu
umask 022
cd "$(dirname "$0")/.."

version=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' jacp.py)
[ -n "$version" ] || { echo "no version found in jacp.py" >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p dist

# --- PyPI: built from a clean copy, so no build/ or *.egg-info stays behind
mkdir "$work/src"
cp jacp.py pyproject.toml README.md LICENSE "$work/src/"
python3 -m build --outdir dist "$work/src"

# --- Debian/Ubuntu
root=$work/deb
doc=$root/usr/share/doc/jacp
man=$root/usr/share/man/man1
install -d "$root/DEBIAN" "$root/usr/bin" "$doc" "$man"
sed '1s|.*|#!/usr/bin/python3|' jacp.py > "$root/usr/bin/jacp"
chmod 755 "$root/usr/bin/jacp"
sed "s/@VERSION@/$version/" packaging/jacp.1 | gzip -9n > "$man/jacp.1.gz"
{
    echo "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/"
    echo
    echo "Files: *"
    sed -n 's/^Copyright (c) /Copyright: /p' LICENSE
    echo "License: MIT-0"
    sed '1,/^Copyright/d' LICENSE | sed '1d; s/^$/./; s/^/ /'
} > "$doc/copyright"
sed -n '/H I S T O R Y/,/-- Recursive copy/p' jacp.py | sed '1,2d; $d' | sed '$d; s/^# \{0,1\}//' \
    | gzip -9n > "$doc/HISTORY.gz"
released=$(sed -n "s/^# $version  \([0-9-]*\)  .*/\1/p" jacp.py)
maintainer="JueAve <83069199+JueAve@users.noreply.github.com>"
gzip -9n > "$doc/changelog.gz" <<CHANGELOG
jacp ($version) unstable; urgency=medium

  * Release $version, see HISTORY.gz for all changes.

 -- $maintainer  $(LC_ALL=C date -u -d "$released" -R)
CHANGELOG
cat > "$root/DEBIAN/control" <<CONTROL
Package: jacp
Version: $version
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.9)
Recommends: python3-xxhash
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Maintainer: $maintainer
Homepage: https://github.com/JueAve/jacp
Description: recursive copy with configurable conflict resolution
 jacp copies directory trees and skips existing files or overwrites them by
 size, modification time or hash. It supports parallel copying, exclude
 patterns, verification and deleting orphaned files, and is made for syncing
 large media trees to FAT32/exFAT drives and from FUSE mounts.
CONTROL
dpkg-deb --root-owner-group -Zxz --build "$root" "dist/jacp_${version}_all.deb"
