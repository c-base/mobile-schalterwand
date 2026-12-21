"""Commission and consume complete periodic SW1..SW12 reports, without writes."""
import json
from pathlib import Path
import time

from hardware.uno import Decoder, POSITIONS, find_uno, open_port

ROLES = ("start", "reserve_bus", "drive_isolate", "thermal_trim", "verify")
PROFILE = Path(__file__).resolve().parents[1] / "config/panel_profile.json"


class Reports:
    def __init__(self):
        self.decoder = Decoder()
        self.pending = {}
        self.errors = 0

    def feed(self, data):
        for number, position in self.decoder.feed(data):
            if self.decoder.bad_lines != self.errors:
                self.pending.clear()
                self.errors = self.decoder.bad_lines
            if number != len(self.pending) + 1:
                self.pending.clear()
                if number != 1:
                    continue
            self.pending[number] = position
            if number == 12:
                yield self.pending
                self.pending = {}


class Stream:
    """One connection generation. A timeout ends play; never auto-reconnect."""

    def __init__(self, link):
        self.link = link
        self.reports = Reports()
        self.last = time.monotonic()
        self.timeout = 9.0  # Initial cold start and two partial slow scans.
        self.period = None
        self.previous = None

    def poll(self):
        now = time.monotonic()
        if now - self.last > self.timeout:
            raise ConnectionError("Missing complete SW1..SW12 report. Check panel and restart.")
        frames = list(self.reports.feed(self.link.read(4096)))
        if not frames:
            return None
        # A backlog could replay a START/VERIFY after the host was suspended.
        if len(frames) > 1:
            raise ConnectionError("Serial backlog. Restart with a fresh snapshot.")
        if self.previous is not None and self.period is None:
            self.period = now - self.last
            self.timeout = min(5.0, max(0.5, self.period * 1.55))
        self.last = now
        self.previous = frames[0]
        return frames[0]

    def stable(self, duration=40):
        deadline = time.monotonic() + duration
        previous = None
        while time.monotonic() < deadline:
            current = self.poll()
            if current is not None:
                if current == previous:
                    return current
                previous = current
            time.sleep(.005)
        raise TimeoutError("Switches not stable.")


def levels(role):
    return [20, 60, 90] if role == "thermal_trim" else [False, True]


class Profile:
    def __init__(self, data):
        self.serial = data["serial_number"]
        self.inputs = data["inputs"]
        if not self.serial or data["protocol"] != "uno-sw12-v1" or data["confirmed"] is not True:
            raise ValueError("This controller has not been commissioned.")
        self.reduced = set(self.inputs) == set(ROLES[:3])
        if not self.reduced and set(self.inputs) != set(ROLES):
            raise ValueError("Need either three or five roles.")
        used = set()
        for role, binding in self.inputs.items():
            n, raw = binding["id"], binding["positions"]
            if type(n) is not int or n not in range(1, 13) or n in used:
                raise ValueError("Invalid or duplicate switch number.")
            used.add(n)
            if len(set(raw)) != len(raw) or len(raw) != len(levels(role)) or not set(raw) <= POSITIONS:
                raise ValueError(f"Bad positions for {role}")
            if not binding["location"].strip():
                raise ValueError("Missing physical switch location.")

    def map(self, report):
        result = {}
        for role, binding in self.inputs.items():
            raw = report[binding["id"]]
            if raw not in binding["positions"]:
                raise ConnectionError(f"Unverified position for {role}: {raw}. Stop and inspect.")
            result[role] = levels(role)[binding["positions"].index(raw)]
        return result

    @classmethod
    def load(cls):
        return cls(json.loads(PROFILE.read_text(encoding="utf-8")))


def learn(neutral, moved, used, expected=None):
    changes = [n for n in neutral if neutral[n] != moved[n]]
    if len(changes) != 1 or changes[0] in used:
        raise ValueError("Move exactly one unused switch. Check for noisy inputs.")
    number = changes[0]
    if expected is not None and expected != number:
        raise ValueError("Use the same control for all positions.")
    if {neutral[number], moved[number]} - POSITIONS:
        raise ValueError("Invalid contact reading.")
    return number


def commission(port, reduced):
    device = find_uno(port)
    if not device.serial_number:
        raise ValueError("Cannot identify this controller uniquely.")
    data = {"protocol": "uno-sw12-v1", "serial_number": device.serial_number,
            "confirmed": True, "inputs": {}, "allowed_output_ids": []}
    if PROFILE.exists():
        raise ValueError(f"Preserve or rename the existing {PROFILE} before recommissioning.")
    input("Set all selected latches OFF and trim LOW. Press Enter when ready. ")
    used = set()
    with open_port(device) as link:
        stream = Stream(link)
        neutral = stream.stable()
        print("Initial positions", neutral)
        for role in ROLES[:3 if reduced else 5]:
            label = role.upper().replace("_", " ")
            location = input(f"Enter physical location/label for {label}: ").strip()
            raw = []
            number = None
            for state in (["BAND", "HIGH"] if role == "thermal_trim" else ["ON"]):
                print(f"Move only {label} to {state} now. Hold it until prompted.", flush=True)
                # Discard data accumulated while typing the physical label.
                link.reset_input_buffer()
                stream = Stream(link)
                until = time.monotonic() + 60
                moved = neutral
                while moved == neutral and time.monotonic() < until:
                    moved = stream.stable()
                number = learn(neutral, moved, used, number)
                raw.append(moved[number])
                print(f"SW{number} = {raw[-1]}. Return it to its original position.", flush=True)
                until = time.monotonic() + 60
                while stream.stable() != neutral:
                    if time.monotonic() >= until:
                        raise TimeoutError("Neutral not restored.")
            used.add(number)
            data["inputs"][role] = {"id": number, "location": location,
                                    "positions": [neutral[number], *raw]}
    Profile(data)
    print(json.dumps(data["inputs"], indent=2))
    if input("Type SAVE to confirm these observed latching positions: ") == "SAVE":
        with PROFILE.open("x", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        print(f"Saved {PROFILE}. Transfer it privately to the Pi with the game.")
