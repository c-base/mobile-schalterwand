"""Run a temporary simulator next to the Uno, with only SSH exposed to the LAN."""
import argparse
import io
from pathlib import Path
import socket
import subprocess
import tarfile
import webbrowser


ROOT = Path(__file__).resolve().parents[1]
REMOTE = """set -eu
umask 077
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
tar -xzf -
py="$HOME/unter-druck/.venv/bin/python"
if [ ! -x "$py" ]; then py=python3; fi
echo "Connected to $(hostname). Checking USB devices without opening a port."
"$py" -c 'from hardware.uno import find_uno
import os
try:
    d = find_uno()
    print("Uno detected on", d.device, "serial access:", os.access(d.device, os.R_OK | os.W_OK))
except ValueError as exc:
    print(exc)'
"$py" -u -m simulator.desktop --no-browser --pi-jack --port PORT
"""


def bundle():
    # Never send local profiles, development files, SSH material or card images.
    paths = ["audio/__init__.py", "audio/player.py", "audio/dialogue_en.csv",
             "scenarios/01_blackout.json", "core/__init__.py", "core/mission.py",
             "hardware/__init__.py", "hardware/uno.py", "hardware/panel.py",
             "simulator/static/panel-map.json"]
    paths.extend(f"simulator/{name}.py" for name in
                 ("__init__", "desktop", "live", "board", "panel", "activity", "server", "jack"))
    paths.extend(p.relative_to(ROOT).as_posix() for p in (ROOT / "simulator/static").iterdir()
                 if p.suffix in {".js", ".css", ".svg", ".html"})
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        for path in paths:
            source = ROOT / path
            if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected simulator file: {path}")
            archive.add(source, arcname=path, recursive=False)
    return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="SSH user@host for the Pi connected to the Uno")
    parser.add_argument("--known-hosts", type=Path)
    parser.add_argument("--alias")
    parser.add_argument("--key", type=Path)
    args = parser.parse_args()
    data = bundle()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    endpoint = f"127.0.0.1:{port}"
    options = ["ssh", "-T", "-o", "ExitOnForwardFailure=yes", "-o", "ForwardAgent=no",
               "-o", "ConnectTimeout=8", "-L", f"{endpoint}:{endpoint}"]
    if args.known_hosts:
        pin = args.known_hosts.resolve(strict=True).as_posix()
        options += ["-F", "none", "-o", f'UserKnownHostsFile="{pin}"',
                    "-o", "GlobalKnownHostsFile=none", "-o", "StrictHostKeyChecking=yes"]
    if args.alias:
        options += ["-o", "HostKeyAlias=" + args.alias]
    if args.key:
        options += ["-i", str(args.key), "-o", "IdentitiesOnly=yes"]
    url = f"http://{endpoint}/"
    print("Sign in to the Pi here. Confirm Watch board in the new browser tab.", flush=True)
    with subprocess.Popen([*options, "--", args.host, REMOTE.replace("PORT", str(port))],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as ssh:
        try:
            ssh.stdin.write(data)
            ssh.stdin.close()
            for line in ssh.stdout:
                print(line.decode(errors="replace").strip(), flush=True)
                if line.startswith(f"Virtual panel at {url}".encode()):
                    webbrowser.open(url + "#watch")
            return ssh.wait()
        except (KeyboardInterrupt, BrokenPipeError):
            ssh.terminate()
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
