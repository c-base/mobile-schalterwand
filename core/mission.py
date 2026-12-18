"""Blackout. The caller supplies elapsed monotonic time and normalized positions.

Count game time in tenths of a second. Only numerical parameters are loaded
from the design file. Its condition strings are prose, never evaluated.
"""
import json
import math
from pathlib import Path


SCENARIO = json.loads(
    (Path(__file__).resolve().parents[1] / "scenarios/01_blackout.json").read_text(
        encoding="utf-8"
    )
)
P = SCENARIO["parameters"]
HZ = 10
T = {name: round(HZ * seconds) for name, seconds in SCENARIO["timing_s"].items()}
INITIAL = SCENARIO["initial"]
AUTO_TRIM = SCENARIO["fallbacks"]["reduced"]["auto_trim"]
NEUTRAL = {
    "start": False, "verify": False, "ack_repeat": False,
    "reserve_bus": INITIAL["reserve_bus"], "drive_isolate": INITIAL["drive_isolate"],
    "thermal_trim": INITIAL["thermal_trim"],
}
RESET_LINES = {
    "start": "reset_start", "verify": "reset_verify", "ack_repeat": "reset_ack",
    "reserve_bus": "reset_reserve", "drive_isolate": "reset_isolate",
    "thermal_trim": "reset_trim",
}
ACTIVE = {"TRANSFER", "ISOLATE", "REGULATE", "VERIFY", "CHECK"}
WARNINGS = {60 * HZ: "D150", 30 * HZ: "D151", 10 * HZ: "D152"}


def _validate(role, value):
    if role == "thermal_trim":
        if type(value) not in (int, float) or not 0 <= value <= 100:
            raise ValueError("Expected a calibrated trim percentage")
    elif role not in NEUTRAL or type(value) is not bool:
        raise ValueError(f"Unknown control or invalid position: {role}={value!r}")


class Mission:
    def __init__(self, reduced=False, shared=False, snapshot=None):
        """The hardware adapter checks snapshot completeness before startup.

        Set positions without firing any edges. A held START at power-up
        must be released before a new crew can take control.
        """
        self.reduced = reduced
        self.shared = shared
        self._positions = NEUTRAL.copy()
        for role, value in (snapshot or {}).items():
            _validate(role, value)
            self._positions[role] = value
        self._events = []
        self._fraction = 0.0
        self._reset(boot=True)

    @property
    def reserve(self):
        return self._positions["reserve_bus"]

    @property
    def isolated(self):
        return self._positions["drive_isolate"]

    @property
    def trim(self):
        if self.reduced and self._isolation >= T["isolate_dwell"]:
            return AUTO_TRIM
        return self._positions["thermal_trim"]

    @property
    def remaining(self):
        return (T["deadline"] - self._elapsed) / HZ

    @property
    def _band(self):
        if self.trim < P["thermal_band_min"]:
            return "low"
        if self.trim > P["thermal_band_max"]:
            return "high"
        return "target"

    def drain(self):
        """Consume ordered audio events. 'clear' invalidates obsolete speech."""
        events, self._events = self._events, []
        return events

    def _emit(self, *events):
        self._events.extend(events)

    def _reset(self, boot=False):
        self.power = INITIAL["power"]
        self.strain = INITIAL["core_strain"]
        self.capacity = INITIAL["reserve_capacity"]
        self._elapsed = self._transfer = self._isolation = self._regulation = 0
        self._last_request = -10 * HZ
        self._acknowledged = self._critical = False
        self._last_hint = None
        self._emit("D001" if boot else "clear")
        self._check_neutral(boot)

    def _check_neutral(self, boot=False):
        required = [RESET_LINES[key] for key, neutral in NEUTRAL.items()
                    if self._positions[key] != neutral]
        self.phase = "RESET" if required else "IDLE"
        if required:
            self._emit(*required)
        else:
            self._emit("D003" if boot else "D221")

    def action(self, role, value):
        """One debounced change from a source with no simultaneous inputs."""
        self.snapshot({role: value})

    def snapshot(self, positions):
        """Apply one complete scan or change set atomically, in any key order.

        A START or VERIFY edge must be the only change in its frame. Returning
        to neutral or recovering a milestone cannot also trigger that edge.
        """
        for role, value in positions.items():
            _validate(role, value)
        changed = {key for key, value in positions.items() if self._positions[key] != value}
        if not changed:
            return
        self._positions.update(positions)
        self._emit("relay_click")
        if self.phase == "IDLE" and changed == {"start"} and positions["start"]:
            self.phase = "ORIENTATION"
            self._fraction = 0.0
            self._wait = T["orientation"]
            self._emit("clear", "D010", "D011")
            return
        if self.phase in ("RESET", "IDLE"):
            self._emit("clear")
            self._check_neutral()
            return
        if self.phase not in ACTIVE:
            return
        if len(changed) > 1 or changed & {"reserve_bus", "drive_isolate", "thermal_trim"}:
            self._milestones(0)  # Even sub-tick regressions break a dwell.
            return
        role = changed.pop()
        if not positions[role]:
            if self.phase == "VERIFY":
                self._guide("VERIFY")
            return
        if self.phase == "VERIFY" and (role == "verify" or (role == "start" and self.shared)):
            self._begin_check()
            return
        if self._elapsed - self._last_request < HZ:
            return
        self._last_request = self._elapsed
        if role == "verify":
            self._emit("reject", "D143" if self.phase != "CHECK" else "D142")
        elif role == "ack_repeat" or (role == "start" and (self.shared or self.reduced)):
            self._acknowledged = not self._acknowledged
            self._emit("D160" if self._acknowledged else self._hint())
            self._next_hint = self._elapsed + T["hint_interval"]
        else:
            self._emit("D162")

    def advance(self, seconds):
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("Elapsed time must be finite and non-negative")
        total = seconds * HZ + self._fraction
        ticks = math.floor(total + 1e-9)
        self._fraction = total - ticks
        for _ in range(ticks):
            if self.phase in ("IDLE", "RESET"):
                return
            if self.phase in ACTIVE:
                self._tick()
                continue
            self._wait -= 1
            if self._wait == 0:
                if self.phase == "ORIENTATION":
                    self._emit("clear", "impact_soft", "D100")
                    self._milestones(0)
                else:
                    self._reset()

    def _evolve(self):
        supplying = self.reserve and self.capacity > 0
        target = P["power_target_isolated"] if self.isolated else P["power_target_connected"]
        if supplying:
            target = P["power_target_reserve"]
        step = P["power_slew_per_s"] / HZ
        self.power += max(-step, min(step, target - self.power))
        low_power = self.power < P["power_healthy"]
        if not self.isolated:
            rate = P["strain_rise_connected"]
            if low_power:
                rate += P["strain_extra_low_power_connected"]
            if self._band == "target":
                rate -= P["strain_trim_relief_connected"]
        elif low_power:
            rate = P["strain_rise_isolated_low_power"]
        elif self._band == "target":
            rate = -P["strain_recovery_isolated"]
        else:
            rate = P["strain_rise_isolated_outside_band"]
        if self.reserve and self._band == "high":
            rate += P["strain_extra_high_trim"]
        self.strain = min(100, max(0, self.strain + rate / HZ))
        if supplying:
            drain = P["reserve_drain_base"]
            if not self.isolated:
                drain += P["reserve_drain_extra_connected"]
            if self._band == "high":
                drain += P["reserve_drain_extra_high_trim"]
            self.capacity = max(0, self.capacity - drain / HZ)

    def _tick(self):
        self._elapsed += 1
        last_strain = self.strain
        self._evolve()
        if self.strain >= P["strain_fail"] or self._elapsed >= T["deadline"]:
            self.phase = "FAIL"
            self._wait = 15 * HZ
            self._emit("clear", "fail_decay", "D210", "D211")
            return
        self._milestones(1)
        if self.phase == "CHECK" and self._elapsed >= self._check_end:
            self.phase = "WIN"
            self._wait = 15 * HZ
            self._emit("clear", "verified", "D200", "D202", "D201", "D203")
            return
        remaining = T["deadline"] - self._elapsed
        if self.strain >= 90 and not self._critical:
            self._critical = True
            self._emit("limit_warning", "D135", self._hint())
        elif remaining in WARNINGS and self.phase != "CHECK":
            self._emit("caution", WARNINGS[remaining], self._hint())
        elif self.phase != "CHECK" and self._elapsed >= self._next_hint and not self._acknowledged:
            hint = self._hint()
            if hint == "D133" and self.strain < last_strain:
                self._report_progress = not self._report_progress
                if self._report_progress:
                    hint = "D134"
            self._emit(hint)
        else:
            return
        self._next_hint = self._elapsed + T["hint_interval"]

    def _milestones(self, ticks):
        powered = self.reserve and self.power >= P["power_milestone"]
        isolated = self.reserve and self.isolated and self.power >= P["power_healthy"]
        self._transfer = self._transfer + ticks if powered else 0
        self._isolation = self._isolation + ticks if isolated else 0
        stable = powered and isolated and self._band == "target" and self.strain <= P["strain_goal"]
        self._regulation = self._regulation + ticks if stable else 0
        if self._transfer < T["reserve_dwell"]:
            phase = "TRANSFER"
        elif self._isolation < T["isolate_dwell"]:
            phase = "ISOLATE"
        elif self._regulation < T["regulate_dwell"] or self.capacity < P["reserve_min_verify"]:
            phase = "REGULATE"
        elif self.phase == "CHECK":
            return
        else:
            phase = "VERIFY"
        self._guide(phase)

    def _guide(self, phase):
        previous = self.phase
        self.phase = phase
        hint = self._hint()
        if previous == phase and hint == self._last_hint:
            return
        self._last_hint = hint
        self._acknowledged = False
        self._report_progress = False
        self._next_hint = self._elapsed + T["initial_hint_after"]
        if previous != "ORIENTATION":
            self._emit("clear")
        if previous == "CHECK":
            self._emit("D144")
        if previous == "TRANSFER" and phase != "TRANSFER":
            self._emit("confirm", "D111")
        if previous in ("TRANSFER", "ISOLATE") and phase == "REGULATE":
            self._emit("confirm", "D121")
        if phase == "VERIFY":
            if previous != "VERIFY":
                self._emit("confirm")
                if not self.reduced:
                    self._emit("D140")
            if self.reduced:
                self._begin_check()
            else:
                self._emit(hint)
        elif phase == "TRANSFER" and self.reserve:
            self._emit("aux_spinup")
        elif phase == "ISOLATE" and self.isolated:
            self._emit("drive_spindown")
        elif phase == "TRANSFER" and previous not in ("ORIENTATION", "TRANSFER"):
            self._emit("bus_drop", "D113")
        elif phase == "ISOLATE" and previous not in ("TRANSFER", "ISOLATE"):
            self._emit("D124")
        else:
            self._emit(hint)

    def _hint(self):
        if self.phase == "TRANSFER":
            if self.reserve:
                return "D160"
            return "D123" if self.isolated else "D110"
        if self.phase == "ISOLATE":
            return "D160" if self.isolated else "D120"
        if self.phase == "REGULATE":
            return {"low": "D131", "high": "D132", "target": "D133"}[self._band]
        if self.phase == "CHECK":
            return "D142"
        if self._positions["verify"]:
            return "verify_held"
        return "D141"

    def _begin_check(self):
        self.phase = "CHECK"
        self._check_end = self._elapsed + T["verify_dwell"]
        if self.reduced:
            self._emit("D145")
        else:
            self._emit("clear", "D142")
