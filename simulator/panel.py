"""Virtual faceplate. These configurable defaults never control electrical outputs."""
from collections import deque
from dataclasses import dataclass
import math

from core.mission import HZ, T
from hardware.panel import Profile, ROLES

DOWN = "Down"
SIDE = "Left or Right"
UP = "Up"
BINARY = (DOWN, UP)
SELECTOR = (DOWN, SIDE, UP)
UNUSED = "unused"
METER_SOURCES = ("power", "strain", "capacity", "trim", "time", "off", "manual")


def _level(value, limit):
    if type(value) not in (int, float) or not 0 <= value <= limit:
        raise ValueError(f"Expected a number from 0 to {limit}")
    return value


def _nearest(value, count):
    return math.floor(value * (count - 1) + .5)


@dataclass
class Rotary:
    id: str
    binding: str
    role: str = UNUSED
    value: float = 0
    custom_detents: int | None = None

    @property
    def detents(self):
        if self.custom_detents is not None:
            return self.custom_detents
        return 3 if self.role in ("thermal_trim", UNUSED) else 2

    @property
    def contacts(self):
        # A two-position trim still needs a reachable target band.
        if self.role == "thermal_trim" and self.detents == 2:
            return (DOWN, SIDE)
        if self.detents == 2 or self.role not in ("thermal_trim", UNUSED):
            return BINARY
        return SELECTOR

    @property
    def position(self):
        return self.contacts[_nearest(self.value, len(self.contacts))]

    def rotate(self, value):
        value = _level(value, 1)
        n = self.detents
        self.value = _nearest(value, n) / (n - 1) if n else value

    def switch(self, position):
        """Support legacy SW commands alongside the normalized rotary input."""
        if position is None:
            n = self.detents or len(self.contacts)
            self.rotate(((_nearest(self.value, n) + 1) % n) / (n - 1))
        else:
            self.rotate(self.contacts.index(position) / (len(self.contacts) - 1))

    def state(self):
        return dict(id=self.id, role=self.role, detents=self.detents, value=self.value)


class VirtualPanel:
    def __init__(self):
        bindings = (*ROLES, *([UNUSED] * (12 - len(ROLES))))
        self.rotaries = [Rotary(f"R{i:02}", role) for i, role in enumerate(bindings, 1)]
        self.lamps = {f"L{i:02}": dict(mode="auto", brightness=100) for i in range(1, 9)}
        # All four physical windows are unwired. Gauges are optional overlays.
        defaults = ("off",) * 4
        self.meters = {f"M{i:02}": dict(source=source, manual=0)
                       for i, source in enumerate(defaults, 1)}
        self.history = deque(maxlen=24)
        self.last_lamps = {}

    def log(self, component, text):
        self.history.append(dict(id=component, text=text))

    def profile(self, reduced, preserve=False):
        """Keep calibration local, and pass synthetic contacts through the real mapper."""
        inputs = {}
        self.roles = ROLES[:3] if reduced else ROLES
        for n, rotary in enumerate(self.rotaries, 1):
            if not preserve:
                rotary.value = 0
            rotary.role = rotary.binding if rotary.binding in self.roles else UNUSED
            if rotary.role != UNUSED:
                inputs[rotary.role] = dict(id=n, location=f"Virtual {rotary.id}",
                                           positions=SELECTOR if rotary.role == "thermal_trim" else BINARY)
        return Profile({"confirmed": True, "protocol": "uno-sw12-v1",
                        "serial_number": "SIMULATOR", "inputs": inputs})

    def rotary(self, component):
        for rotary in self.rotaries:
            if component == rotary.id:
                return rotary
        raise ValueError("Unknown selector")

    def bind(self, rotary, role):
        if role not in (*self.roles, UNUSED):
            raise ValueError("Unknown role for this mission mode")
        if role == rotary.role:
            return False
        # Even reduced mode retains the two dormant assignments for the next full game.
        other = next(r for r in self.rotaries if r.binding == role)
        rotary.binding, other.binding = other.binding, rotary.binding
        for r in (rotary, other):
            self.log(r.id, r.binding if r.binding in self.roles else UNUSED)
        return True

    def configure(self, kind, component, changes):
        if kind == "lamp":
            controls, key, choices, level = self.lamps, "mode", ("auto", "on", "off", "blink"), "brightness"
        else:
            controls, key, choices, level = self.meters, "source", METER_SOURCES, "manual"
        if (not isinstance(component, str) or component not in controls
                or not isinstance(changes, dict) or not changes
                or changes.keys() - {key, level}):
            raise ValueError("Invalid virtual output parameters")
        config = {**controls[component], **changes}
        if config[key] not in choices:
            raise ValueError("Unknown output setting")
        _level(config[level], 100)
        if config != controls[component]:
            controls[component] = config
            self.log(component, f"{config[key]} · {config[level]:g}%"
                     if kind == "lamp" or "manual" in changes else config[key])
            self.last_lamps.pop(component, None)

    def lights(self, game, mapped, active, connected):
        # Fixed annunciator order, independent of the rotary assigned to each role.
        confirmed = (mapped["start"], game.reserve, game.isolated, game.trim == 60,
                     game.phase in ("CHECK", "WIN"), game.phase in ("VERIFY", "CHECK", "WIN"),
                     game.phase == "FAIL" or (game.strain >= 90 and game.phase != "WIN"), True)
        lamps = []
        for i, (component, config) in enumerate(self.lamps.items(), 1):
            mode = config["mode"]
            if not connected:
                mode = "on" if i == 7 else "off"
            elif mode == "auto":
                mode = "blink" if active == i else ("on" if confirmed[i - 1] else "off")
            lit = mode != "off" and config["brightness"] > 0
            if self.last_lamps.get(component, mode) != mode:
                self.log(component, mode)
            self.last_lamps[component] = mode
            lamps.append(dict(id=component, **config, lit=lit, blinking=lit and mode == "blink"))
        return lamps

    def state(self, game, mapped, active, connected):
        readings = dict(power=game.power, strain=game.strain, capacity=game.capacity,
                        trim=game.trim, time=100 * game.remaining * HZ / T["deadline"], off=0)
        meters = []
        for component, config in self.meters.items():
            reading = readings.get(config["source"], config["manual"])
            meters.append(dict(id=component, **config, value=round(reading, 1) if connected else 0))
        return dict(rotaries=[r.state() for r in self.rotaries],
                    lamps=self.lights(game, mapped, active, connected), meters=meters,
                    speakers=["SPK_L", "SPK_R"], history=list(self.history))
