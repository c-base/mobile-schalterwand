#!/bin/sh
# Wait for enumeration only at boot. Never reopen a lost panel during play.
set -eu
cd "$(dirname "$0")/.."
count=0
until .venv/bin/python app.py check; do
    count=$((count + 1))
    if [ "$count" -ge 15 ]; then
        echo "Panel or audio unavailable. Check connections and restart manually." >&2
        exit 1
    fi
    sleep 2
done
exec .venv/bin/python -u app.py play
