#!/bin/sh
# Run from the mounted boot partition as the normal Pi operator.
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" -eq 0 ]; then
    echo "Run this as your normal Pi user, without sudo." >&2
    exit 1
fi
case "${1:-}" in
    ""|--copy-only) ;;
    *) echo "Usage: sh from-card.sh [--copy-only]" >&2; exit 1 ;;
esac
target="$HOME/unter-druck"
if [ -e "$target" ] || [ -L "$target" ]; then
    echo "$target already exists. It has not been changed." >&2
    exit 1
fi
sha256sum -c --quiet SHA256SUMS
mkdir -m 700 "$target"
cp -R . "$target/"
cd "$target"
sha256sum -c --quiet SHA256SUMS
echo "Verified the game in $target"
echo "Offline test: python3 $target/app.py demo"
if [ "${1:-}" = --copy-only ]; then
    exit 0
fi
echo "Installing Raspberry Pi OS dependencies for audio and serial input."
sudo apt-get update
sudo apt-get install python3-venv python3-numpy python3-cffi python3-serial libportaudio2 espeak-ng
sh deploy/setup-pi.sh
