"""Simulate the documented Uno reports, not a second version of Blackout."""
import math
import time

from audio.player import lines
from core.mission import Mission, NEUTRAL, T, HZ
from hardware.panel import Reports, ROLES
from simulator.panel import DOWN, SIDE, UP, VirtualPanel

NAMES = ("START", "RESERVE BUS", "DRIVE ISOLATE", "THERMAL TRIM", "VERIFY")


def simulator_lines(reduced):
    speech = lines(reduced)
    speech["D011"] = ("This is a simulation. Follow the highlighted controls. "
                      + ("Trim and verification are automatic." if reduced else
                         "Restore reserve power, isolate the drive and cool the core."))
    return speech


class Board:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.generation = 0
        self.speed = 1
        self.reduced = False
        self.panel = VirtualPanel()
        self.reset()

    def reset(self, preserve=False):
        self.generation += 1
        self.connected = True
        self.paused = False
        self.last = self.clock()
        self.profile = self.panel.profile(self.reduced, preserve)
        self.lines = simulator_lines(self.reduced)
        self.reader = Reports()
        self.game = Mission(reduced=self.reduced, snapshot=self.read())
        self.phase_since = self.elapsed = 0
        self.transcript = []

    @property
    def positions(self):
        return [r.position for r in self.panel.rotaries]

    def read(self):
        self.frame = "".join(f"SW{i}: {raw}\r\n" for i, raw in enumerate(self.positions, 1))
        report, = self.reader.feed(self.frame.encode("ascii"))
        self.mapped = self.profile.map(report)
        return self.mapped

    def apply_snapshot(self, mapped):
        previous = self.game.phase
        self.game.snapshot(mapped)
        if self.game.phase != previous:
            self.phase_since = self.elapsed

    def rotary_command(self, action, component, setting):
        rotary = self.panel.rotary(component)
        if action == "bind":
            if self.panel.bind(rotary, setting):
                connected = self.connected
                self.reset()
                if not connected:
                    self.connected = False
                    self.frame = ""
            return
        if action == "detents":
            if type(setting) is not int or (setting != 0 and not 2 <= setting <= 12):
                raise ValueError("Expected 0 for continuous rotation or 2–12 detents")
            if rotary.custom_detents == setting:
                return
            before = rotary.position
            rotary.custom_detents = setting
            rotary.rotate(rotary.value)
            self.panel.log(component, f"{setting} detents" if setting else "continuous")
            if self.connected and before != rotary.position:
                # Changing calibration must never create a START or VERIFY edge.
                self.reset(preserve=True)
            return
        if self.paused:
            return
        previous = rotary.value
        if action == "switch":
            rotary.switch(setting)
        else:
            rotary.rotate(setting)
        if rotary.value != previous:
            self.panel.log(component, f"{rotary.value:.1%} · {rotary.position}")
            if self.connected:
                self.apply_snapshot(self.read())

    def advance(self):
        now = self.clock()
        seconds = max(0, now - self.last) * self.speed
        self.last = now
        if self.paused or not self.connected:
            return
        previous = self.game.phase
        self.game.advance(seconds)
        self.elapsed += seconds
        if self.game.phase != previous:
            self.phase_since = self.elapsed

    def control(self, action, value=None, position=None):
        self.advance()
        if action == "reset":
            self.reset()
        elif action == "mode" and type(value) is bool:
            self.reduced = value
            self.reset()
        elif action == "speed" and type(value) is int and value in (1, 4, 12):
            self.speed = value
        elif action == "pause" and self.connected:
            self.paused = not self.paused
        elif action == "link":
            if self.connected:
                self.connected = False
                self.paused = False
                self.generation += 1
                self.frame = ""
            else:
                self.reset(preserve=True)
        elif action == "switch" and type(value) is int and 1 <= value <= 12:
            self.rotary_command("switch", f"R{value:02}", position)
        elif action in ("rotate", "detents", "bind"):
            self.rotary_command(action, value, position)
        elif action in ("lamp", "meter"):
            self.panel.configure(action, value, position)
        elif action != "poll":
            raise ValueError("Unknown board command")

    def prompt(self):
        """Return the logical role number and visual guidance for the test console."""
        g = self.game
        if not self.connected:
            return 0, "Link lost. Reconnect to begin a fresh round."
        if self.paused:
            return 0, "Simulation paused. Resume to continue."
        if g.phase == "IDLE":
            return 1, "Switch START on to begin."
        if g.phase == "RESET":
            for i, role in enumerate(ROLES, 1):
                if role in self.mapped and self.mapped[role] != NEUTRAL[role]:
                    return i, f"Return {NAMES[i-1]} to {'LOW' if i == 4 else 'OFF'}."
        if g.phase == "ORIENTATION":
            return 0, "Phase drive unstable. Stand by for instructions."
        if g.phase == "TRANSFER":
            if g.reserve:
                return 0, "Reserve bus charging. Hold settings."
            return 2, "Switch RESERVE BUS on to restore power."
        if g.phase == "ISOLATE":
            if g.isolated:
                return 0, "Isolating drive. Hold settings."
            return 3, "Switch DRIVE ISOLATE on."
        if g.phase == "REGULATE":
            if not self.reduced and g.trim != 60:
                return 4, "Set THERMAL TRIM to BAND."
            return 0, "Cooling core. Hold settings until strain falls to 35%."
        if g.phase == "VERIFY":
            if self.mapped["verify"]:
                return 5, "Turn VERIFY off, then on again."
            return 5, "Switch VERIFY on to confirm stability."
        if g.phase == "CHECK":
            return 0, "Checking stability. Hold all settings."
        if g.phase == "WIN":
            return 0, "Emergency operation verified. All crew accounted for."
        if g.phase == "FAIL":
            return 0, "Containment lost. Simulation terminated."
        return 0, "Stand by."

    def state(self):
        g = self.game
        role_number, message = self.prompt()
        role = ROLES[role_number - 1] if role_number else ""
        active = self.profile.inputs[role]["id"] if role else 0
        events = g.drain() if self.connected else []
        self.transcript.extend(self.lines[e] for e in events if e in self.lines)
        self.transcript = self.transcript[-12:]
        age = self.elapsed - self.phase_since
        duration = {"ORIENTATION": T["orientation"] / HZ, "CHECK": T["verify_dwell"] / HZ,
                    "FAIL": 15, "WIN": 15}.get(g.phase)
        return dict(phase=g.phase if self.connected else "OFFLINE", power=round(g.power, 1),
                    strain=round(g.strain, 1), capacity=round(g.capacity, 1), trim=g.trim,
                    isolated=g.isolated, reserve=g.reserve, remaining=math.ceil(g.remaining),
                    countdown=max(0, math.ceil(duration - age)) if duration else None,
                    connected=self.connected, paused=self.paused, generation=self.generation,
                    speed=self.speed, reduced=self.reduced, positions=self.positions,
                    activeRole=role, verify=self.mapped.get("verify", False),
                    frame=self.frame, active=active, message=message, events=events,
                    lines=self.lines, transcript=list(self.transcript),
                    **self.panel.state(g, self.mapped, role_number, self.connected))
