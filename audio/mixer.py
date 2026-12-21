"""Device-independent mono mixer, driven by audio frames rather than game ticks."""
from collections import deque
import wave

import numpy as np


def speech_clip(path, rate):
    with wave.open(str(path)) as clip:
        pcm = np.frombuffer(clip.readframes(clip.getnframes()), dtype="<i2")
        step = clip.getframerate() / rate
    data = np.interp(np.arange(0, len(pcm), step), np.arange(len(pcm)), pcm)
    return (data * (0.85 / max(1, np.max(np.abs(data))))).astype("float32")


def machinery(rate):
    """Original, restrained transients and seamless two-second ambient layers."""
    rng = np.random.default_rng(2187)
    tau = 2 * np.pi

    def sweep(start, end, seconds, noise=0):
        t = np.arange(round(seconds * rate)) / rate
        phase = tau * t * (start + (end - start) * t / (2 * seconds))
        sound = np.sin(phase) + 0.18 * np.sin(phase * 2)
        if noise:
            rough = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(8) / 8, "same")
            sound += rough * noise
        envelope = np.minimum(t / 0.008, 1) * (1 - t / seconds) ** 2
        return (0.10 * sound * envelope).astype("float32")

    def notes(*frequencies):
        return np.concatenate([sweep(f, f, 0.16) for f in frequencies])

    cues = {
        "relay_click": sweep(610, 245, 0.065, noise=2),
        "confirm": notes(530, 710),
        "reject": notes(315, 237),
        "impact_soft": sweep(130, 55, 1.15, noise=1.5),
        "bus_drop": sweep(230, 83, 0.7),
        "aux_spinup": sweep(105, 345, 1.5, noise=0.3),
        "drive_spindown": sweep(280, 63, 2.2, noise=0.3),
        "caution": notes(410, 352),
        "limit_warning": notes(280, 335, 280),
        "verified": notes(330, 495, 660),
        "fail_decay": sweep(179, 60, 2, noise=1),
    }
    phase = tau * np.arange(rate * 2) / rate
    hum = 0.014 * np.sin(101 * phase) + 0.008 * np.sin(151 * phase)
    bus = 0.026 * np.sin(123 * phase)
    strain = 0.023 * (1 + np.sin(phase / 2)) * np.sin(172 * phase)
    fan = np.convolve(rng.uniform(-1, 1, len(phase)), np.ones(12) / 12, "same")
    layers = np.array([hum, bus, strain, 0.04 * fan], dtype="float32")
    return cues, np.tile(layers, 2)


class Mixer:
    """The callback owns all mixing state. The host posts events via a deque."""
    def __init__(self, rate, speech, priorities, gain):
        if not 0 <= gain <= 0.20:
            raise ValueError("Gain must be between 0 and 0.20")
        self.rate = rate
        self.gain = gain
        self.speech = speech
        self.priorities = priorities
        self.cues, self.layers = machinery(rate)
        self.events = deque()
        self.pending = []
        self.playing = {}
        self.voice = None
        self.tail = None
        self.position = 0
        self.levels = np.zeros(4, dtype="float32")
        self.params = (0, 0, 0, 0)
        self.failed = False
        self.muted = False

    def update(self, power, strain, isolated, trim):
        self.params = (1, power / 100, max(0, (strain - 50) / 50),
                       trim / 100 if isolated else 0)

    def _accept(self, key):
        if key == "clear":
            self.pending.clear()
            if self.voice:
                # De-click interruptions while replacing obsolete instructions.
                old = self.playing.pop(self.voice)[:self.rate // 100]
                self.tail = old * np.linspace(1, 0, len(old))
                self.voice = None
        elif key in self.speech:
            if key != self.voice and key not in self.pending:
                self.pending.append(key)
                self.pending.sort(key=lambda k: self.priorities.get(k, 1))
                del self.pending[6:]
        elif key in self.cues:
            self.playing.setdefault(key, self.cues[key])
        if key == "fail_decay":
            self.failed = True
        elif key in ("D221", "D010", "ready"):
            self.failed = False

    def mix(self, frames):
        for _ in range(len(self.events)):
            self._accept(self.events.popleft())
        if not self.voice and self.pending:
            self.voice = self.pending.pop(0)
            self.playing[self.voice] = self.speech[self.voice]

        # Smooth bus, resonance and cooling changes, ducking under ERIKA.
        target = np.array(self.params, dtype="float32")
        target *= 0 if self.failed else (0.2 if self.voice else 1)
        blend = min(1, frames / (0.08 * self.rate))
        self.levels += blend * (target - self.levels)
        pos = self.position
        data = np.sum(self.layers[:, pos:pos + frames] * self.levels[:, None], axis=0)
        self.position = (pos + frames) % (2 * self.rate)
        if self.tail is not None:
            data[:len(self.tail)] += self.tail[:frames]
            self.tail = self.tail[frames:] if len(self.tail) > frames else None
        for key, clip in list(self.playing.items()):
            data[:len(clip)] += clip[:frames]
            if len(clip) > frames:
                self.playing[key] = clip[frames:]
            else:
                del self.playing[key]
                if key == self.voice:
                    self.voice = None
        if self.muted:
            data.fill(0)
        return np.clip(data, -1, 1) * self.gain
