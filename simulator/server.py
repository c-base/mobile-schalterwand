"""Loopback-only UI for one virtual console. No hardware ports are opened."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import threading
import time
import webbrowser

from audio.player import prepare
from simulator.board import Board, simulator_lines

STATIC = Path(__file__).with_name("static")
FILES = {"/": ("index.html", "text/html"), "/panel.css": ("panel.css", "text/css"),
         "/panel.js": ("panel.js", "text/javascript"), "/sound.js": ("sound.js", "text/javascript")}


class Console(ThreadingHTTPServer):
    def __init__(self, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.board = Board()
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.lock = threading.Lock()
        self.voice_lock = threading.Lock()
        self.voices = {}
        self.last_seen = time.monotonic()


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
        if self.path in FILES:
            path, mime = FILES[self.path]
            return self.send((STATIC / path).read_bytes(), mime + "; charset=utf-8")
        voice = re.fullmatch(r"/voice/([A-Za-z0-9_]+)\.wav", self.path)
        reduced = self.server.board.reduced
        if voice and voice[1] in self.server.board.lines:
            try:
                with self.server.voice_lock:
                    if reduced not in self.server.voices:
                        self.server.voices[reduced] = prepare(script=simulator_lines(reduced))
                    clip = self.server.voices[reduced][voice[1]]
                return self.send(clip.read_bytes(), "audio/wav")
            except (OSError, RuntimeError):
                return self.send_error(503)
        self.send_error(404)

    def do_POST(self):
        if not self.allowed() or self.path != "/board" or self.headers.get_content_type() != "application/json":
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 512:
                raise ValueError()
            command = json.loads(self.rfile.read(size))
            with self.server.lock:
                self.server.last_seen = time.monotonic()
                self.server.board.control(**command)
                state = self.server.board.state()
        except (ValueError, TypeError):
            return self.send_error(400)
        self.send(json.dumps(state).encode(), "application/json")


def launch(port=0, browser=True):
    with Console(port) as server:
        print(f"Virtual panel at {server.origin}/  |  Ctrl+C stops the simulator", flush=True)
        if browser:
            webbrowser.open(server.origin + "/")
        server.timeout = 1
        while not browser or time.monotonic() - server.last_seen < 120:
            server.handle_request()
