"""One local console. Physical input requires explicit CLI and UI opt-in."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time
import webbrowser

from audio.player import prepare
from simulator import jack
from simulator.board import Board, simulator_lines
from simulator.live import PanelSession

STATIC = Path(__file__).with_name("static")
FILES = {"/": ("index.html", "text/html")}
FILES["/panel-map.json"] = ("panel-map.json", "application/json")
for mime, names in (
    ("text/javascript", ("panel.js", "sound.js", "instruments.js", "tools.js", "activity.js")),
    ("text/css", ("panel.css", "instruments.css", "tools.css", "activity.css")),
    ("image/svg+xml", ("texture.svg", "wear.svg")),
):
    FILES.update({"/" + name: (name, mime) for name in names})


def audio_path():
    # LocalStorage changes with the ephemeral loopback port on every launch.
    if os.name == "nt":
        root = os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
        return Path(root) / "UnterDruck" / "simulator-audio.json"
    root = os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(root) / "unter-druck" / "simulator-audio.json"


def validate_audio(data):
    if (not isinstance(data, dict) or set(data) != {"volume", "muted"}
            or type(data["volume"]) is not int or not 0 <= data["volume"] <= 100
            or type(data["muted"]) is not bool):
        raise ValueError("Invalid audio preferences")
    return data


def load_audio(path):
    try:
        return validate_audio(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {"volume": 65, "muted": False}


def save_audio(path, data):
    validate_audio(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    # The packaged executable extracts to a temporary directory. Store only
    # these two fields beside the user's settings, with an atomic rename.
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False)
    try:
        with tmp:
            json.dump(data, tmp)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


class Console(ThreadingHTTPServer):
    def __init__(self, port=0, *, preferences=None, allow_panel=False, pi_jack=False):
        super().__init__(("127.0.0.1", port), Handler)
        self.board = PanelSession(Board(), allowed=allow_panel)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.lock = threading.Lock()
        self.preferences = audio_path() if preferences is None else Path(preferences)
        self.voice_lock = threading.Lock()
        self.voices = {}
        self.pi_jack = pi_jack
        self.jack_lock = threading.Lock()
        self.last_seen = time.monotonic()

    def server_close(self):
        super().server_close()
        if hasattr(self, "board"):
            with self.lock:
                self.board.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self):
        return (self.headers.get("Host") == self.server.origin[7:] and
                self.headers.get("Origin", self.server.origin) == self.server.origin)

    def send(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # The crew can interrupt a pending voice request by changing stages.

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path == "/preferences":
            with self.server.lock:
                state = load_audio(self.server.preferences)
            return self.send(json.dumps(state).encode(), "application/json")
        if self.path in FILES:
            path, mime = FILES[self.path]
            try:
                body = (STATIC / path).read_bytes()
            except FileNotFoundError:
                return self.send_error(404)
            return self.send(body, mime + "; charset=utf-8")
        voice = re.fullmatch(r"/voice/([A-Za-z0-9_]+)\.wav", self.path)
        with self.server.lock:
            reduced = self.server.board.reduced
            known_voice = voice and voice[1] in self.server.board.lines
        if known_voice:
            try:
                with self.server.voice_lock:
                    if reduced not in self.server.voices:
                        self.server.voices[reduced] = prepare(script=simulator_lines(reduced))
                    clip = self.server.voices[reduced][voice[1]]
                return self.send(clip.read_bytes(), "audio/wav")
            except (OSError, RuntimeError):
                return self.send_error(503)
        self.send_error(404)

    def test_jack(self, request):
        if not self.server.pi_jack or self.headers.get("Origin") != self.server.origin:
            return self.send_error(403)
        if not isinstance(request, dict):
            raise ValueError()
        channel = request.pop("channel", None)
        validate_audio(request)
        if channel not in ("SPK_L", "SPK_R") or request["muted"] or not request["volume"]:
            raise ValueError()
        with self.server.lock:
            if self.server.board.activity is None:
                raise ValueError()
        if not self.server.jack_lock.acquire(blocking=False):
            return self.send_error(409)
        try:
            print(f"Testing Pi jack {channel} at master {request['volume']}%", flush=True)
            jack.play(channel, request["volume"])
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Pi jack test failed: {exc}", flush=True)
            return self.send_error(503)
        finally:
            self.server.jack_lock.release()
        return self.send(b"{}", "application/json")

    def do_POST(self):
        if (not self.allowed() or self.path not in ("/board", "/preferences", "/jack")
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 512:
                raise ValueError()
            command = json.loads(self.rfile.read(size))
            if self.path == "/jack":
                return self.test_jack(command)
            with self.server.lock:
                self.server.last_seen = time.monotonic()
                if self.path == "/preferences":
                    save_audio(self.server.preferences, command)
                    state = command
                else:
                    self.server.board.control(**command)
                    state = self.server.board.state()
                    state["piJack"] = self.server.pi_jack
        except (ValueError, TypeError):
            return self.send_error(400)
        except OSError:
            return self.send_error(503)
        self.send(json.dumps(state).encode(), "application/json")


def launch(port=0, browser=True, *, allow_panel=False, pi_jack=False):
    with Console(port, allow_panel=allow_panel, pi_jack=pi_jack) as server:
        print(f"Virtual panel at {server.origin}/  |  Ctrl+C stops the simulator", flush=True)
        if browser:
            webbrowser.open(server.origin + "/")
        server.timeout = 1
        while not browser or time.monotonic() - server.last_seen < 120:
            server.handle_request()
