"""Run python -m simulator.build_windows with PyInstaller and eSpeak NG installed."""
from pathlib import Path
import subprocess
import sys
import tempfile

from audio.player import prepare
from simulator.board import simulator_lines


def build():
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="unter-druck-build-") as work:
        assets = [f"{root / 'simulator/static'}:simulator/static",
                  f"{root / 'audio/dialogue_en.csv'}:audio",
                  f"{root / 'scenarios/01_blackout.json'}:scenarios"]
        clips = set()
        for reduced in (True, False):
            clips.update(prepare(script=simulator_lines(reduced)).values())
        assets.extend(f"{clip}:audio/.cache" for clip in sorted(clips))
        args = [sys.executable, "-m", "PyInstaller", "--onefile", "--noupx",
                "--name", "Unter Druck - Board Simulator", "--log-level", "WARN",
                "--paths", str(root), "--specpath", work, "--workpath", work,
                "--distpath", str(root / "dist")]
        for module in ("numpy", "sounddevice", "serial"):
            args.extend(["--exclude-module", module])
        for item in assets:
            args.extend(["--add-data", item])
        subprocess.run([*args, str(root / "simulator/desktop.py")], check=True)


if __name__ == "__main__":
    build()
