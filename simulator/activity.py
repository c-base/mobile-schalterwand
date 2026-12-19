"""Passive channel inspection. These samples never become mission inputs."""
from collections import deque
import json
from pathlib import Path
import re

from hardware.uno import Decoder, POSITION, POSITIONS, STATE


# Optional front-position reports from a telemetry source. Never infer lamp
# state from a switch event or from the game's desired virtual outputs.
LAMP = re.compile(rb"L0([1-8]): (On|Off|Blink)")
LOOP = re.compile(rb"Loop: ([0-9]{1,10})")
PANEL = json.loads((Path(__file__).with_name("static") / "panel-map.json").read_text(encoding="utf-8"))
CHANNELS = {v["channel"]: int(k[1:]) for k, v in PANEL["lamps"].items() if v["channel"]}
CONTACTS = {v["sw"]: PANEL["contactPatterns"][v["pattern"]] for v in PANEL["rotaries"].values()}
MODES = {"0": "Off", "1": "On", "P": "Pulse", "B": "Blink"}


class Activity:
    def __init__(self, started):
        self.started = started
        self.bytes_read = 0
        self.decoder = Decoder()
        self.samples = {}
        self.observed = {n: set() for n in range(1, 13)}
        self.lamps = {}
        self.loop = None
        self.ud_seen = None
        self.scanning = False
        self.history = deque(maxlen=32)
        self.count = self.changes = 0
        self.port = ""

    def feed(self, chunk, now):
        self.bytes_read += len(chunk)
        for line in self.decoder.lines(chunk):
            if match := STATE.fullmatch(line):
                self.ud_seen = now
                self.scanning = match[2] == b"1"
                self.lamps.clear()
                for channel, mode in enumerate(match[1].decode(), 1):
                    if mode in MODES and channel in CHANNELS:
                        self.lamps[CHANNELS[channel]] = (MODES[mode], now)
                continue
            if match := LOOP.fullmatch(line):
                self.loop = int(match[1])
                continue
            if match := LAMP.fullmatch(line):
                self.lamps[int(match[1])] = (match[2].decode("ascii"), now)
                continue
            match = POSITION.fullmatch(line)
            if not match:
                self.decoder.bad_lines += 1
                continue
            channel, pos = int(match[1]), match[2].decode("ascii")
            if pos in POSITIONS:
                self.observed[channel].add(pos)
            self.count += 1
            previous, _, changed = self.samples.get(channel, (None, None, None))
            if previous is not None and previous != pos:
                self.changes += 1
                changed = now
                self.history.appendleft(dict(channel=channel, before=previous, after=pos))
            self.samples[channel] = (pos, now, changed)

    def display(self, state, now, error):
        # The old scanner can take about three seconds per pass. Expire each
        # channel separately so a noisy switch cannot keep stale neighbours lit.
        positions = [None] * 12
        ud_live = self.ud_seen is not None and not error and now - self.ud_seen < 1.6
        for n, rotary in enumerate(state["rotaries"], 1):
            pos, seen, changed = self.samples.get(n, (None, None, None))
            if not error and seen is not None and now - seen < 7:
                positions[n-1] = pos
            rotary.update(role="unused", detents=4, observed=sorted(self.observed[n]),
                          clockPosition=CONTACTS[n].get(positions[n-1]),
                          changed=bool(positions[n-1] and changed is not None and now - changed < 1.4))
        for n, lamp in enumerate(state["lamps"], 1):
            report, seen = self.lamps.get(n, (None, None))
            if error or seen is None or now - seen >= (1.6 if self.ud_seen is not None else 7):
                report = None
            lamp.update(report=report, lit=report in ("On", "Blink", "Pulse"),
                        blinking=report == "Blink", brightness=100)
        coverage = sum(lamp["report"] is not None for lamp in state["lamps"])
        state.update(source="watch", connected=bool(ud_live or any(positions) or coverage), positions=positions,
                     channelOrder=[PANEL["rotaries"][f"R{n:02}"]["sw"] for n in range(1, 13)],
                     udLive=ud_live, scanning=self.scanning and ud_live,
                     lampCoverage=coverage, lastLoop=self.loop,
                     phase="WATCH", active=0, frame="", events=[], history=[],
                     panelError=error, port=self.port, records=self.count,
                     usbOpen=bool(self.port and not error), bytesRead=self.bytes_read,
                     watchSeconds=int(now - self.started),
                     badLines=self.decoder.bad_lines, changes=self.changes,
                     recent=list(self.history))
        return state
