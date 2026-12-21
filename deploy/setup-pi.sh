#!/bin/sh
# Run as the normal operator after installing the OS packages in docs/INSTALL.md.
set -eu
cd "$(dirname "$0")/.."
if [ "$(id -u)" -eq 0 ]; then
    echo "Run setup as your normal operator user." >&2
    exit 1
fi
command -v espeak-ng >/dev/null || { echo "Install espeak-ng first." >&2; exit 1; }
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py prepare
.venv/bin/python app.py prepare --reduced
.venv/bin/python -m unittest discover
.venv/bin/python app.py demo
.venv/bin/python app.py devices
echo "Setup finished. Follow docs/INSTALL.md for soundcheck and commissioning."
