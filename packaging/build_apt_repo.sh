#!/bin/sh
# Build a signed flat apt repository from a directory of .deb files.
# Needs: apt-ftparchive (package apt-utils), gpg with exactly one secret key.
# Usage: sh packaging/build_apt_repo.sh DEB_DIR OUT_DIR
set -eu
umask 022

url=https://jueave.github.io/jacp
[ $# -eq 2 ] || { echo "usage: $0 DEB_DIR OUT_DIR" >&2; exit 2; }
debs=$1
out=$2

key=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1 == "fpr" { print $10; exit }')
[ -n "$key" ] || { echo "no secret signing key found" >&2; exit 1; }

mkdir "$out"          # fails if it exists, so old files never get published
cp "$debs"/*.deb "$out/"
cd "$out"
apt-ftparchive packages . > Packages
gzip -9nk Packages
apt-ftparchive \
    -o APT::FTPArchive::Release::Origin=jacp \
    -o APT::FTPArchive::Release::Label=jacp \
    -o APT::FTPArchive::Release::Suite=stable \
    release . > ../Release.tmp
mv ../Release.tmp Release
gpg --batch --yes --local-user "$key" --clearsign --output InRelease Release
gpg --batch --yes --local-user "$key" --armor --detach-sign --output Release.gpg Release
gpg --batch --armor --export "$key" > jacp.asc

cat > index.html <<HTML
<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>jacp apt repository</title>
<style>body{font:16px/1.5 sans-serif;max-width:50rem;margin:2rem auto;padding:0 1rem}pre{overflow-x:auto;padding:1rem;border:1px solid #8888}</style>
<h1>jacp apt repository</h1>
<p>For Debian and Ubuntu. Set it up once:</p>
<pre>sudo install -d /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/jacp.asc $url/jacp.asc
echo "deb [signed-by=/etc/apt/keyrings/jacp.asc] $url ./" | sudo tee /etc/apt/sources.list.d/jacp.list
sudo apt update
sudo apt install jacp</pre>
<p>New versions then arrive with <code>sudo apt upgrade</code>.</p>
<p>Signing key fingerprint: <code>$key</code></p>
<p><a href="https://github.com/JueAve/jacp">jacp on GitHub</a></p>
</html>
HTML
