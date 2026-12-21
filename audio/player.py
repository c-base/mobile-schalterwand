"""Offline speech cache and explicitly selected PortAudio output."""
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave


ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache"
with (ROOT / "dialogue_en.csv").open(encoding="utf-8-sig", newline="") as f:
    SCRIPT = {r["id"]: r for r in csv.DictReader(f) if "{" not in r["line"]}


def lines(reduced=False):
    """Adapt the original script to latching controls without lamp feedback."""
    speech = {key: row["line"] for key, row in SCRIPT.items()}
    speech.update(
        ready="Emergency engineering simulator ready. Switch Start on.",
        audio_test="Kassandra. Engineering audio check.",
        D003="Emergency engineering console ready. Switch Start on.",
        D011="This is a simulation. Use only labeled switches. Follow my voice and ignore the lights.",
        D100="Impact detected.",
        D110="Switch reserve bus on. Main power unstable.",
        D112="Switch reserve bus on.",
        D120="Phase drive unstable. Switch drive isolate on.",
        D122="Switch drive isolate on.",
        D130="Set thermal trim to band.",
        D131="Trim low. Set thermal trim to band.",
        D132="Trim high. Set thermal trim to band.",
        D135="Core strain critical.",
        D140="Core stable.",
        D141="Switch verify on. Hold the settings during the stability check.",
        D150="Sixty seconds remaining.",
        D203="Simulation complete. Reset the console.",
        D220="Return controls to their starting positions.",
        D221="Console ready. Switch Start on.",
        reset_start="Switch Start off.",
        reset_reserve="Switch reserve bus off.",
        reset_isolate="Switch drive isolate off.",
        reset_trim="Return thermal trim to low.",
        reset_verify="Switch verify off.",
        reset_ack="Switch repeat off.",
        verify_held="Return verify to off. Then switch verify on to start the stability check.",
    )
    if reduced:
        speech["D011"] = (
            "Simulation. Use labeled switches. Ignore the lights. "
            "Trim and verification are automatic. Cycle Start to acknowledge, and again to repeat."
        )
        speech["D141"] = speech["D145"]
    return speech


def prepare(reduced=False, *, script=None):
    """Render missing lines to local WAVs without opening an audio device."""
    CACHE.mkdir(exist_ok=True)
    engine = shutil.which("espeak-ng") or shutil.which("espeak")
    paths = {}
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        for key, text in (script if script is not None else lines(reduced)).items():
            voice = "en-us+m3" if key == "D202" else "en-gb+f3"
            args = ["-v", voice, "-s", "150", "-a", "90", text]
            digest = hashlib.sha256(repr(args).encode()).hexdigest()[:12]
            target = paths[key] = CACHE / f"{key}-{digest}.wav"
            if target.is_file():
                continue
            if not engine:
                raise RuntimeError("Install espeak-ng to generate the offline voice cache.")
            path = Path(temp) / target.name
            result = subprocess.run([engine, "-w", str(path), *args], capture_output=True, timeout=15)
            if result.returncode or not path.is_file():
                raise RuntimeError(f"Speech render failed for {key}: {result.stderr!r}")
            with wave.open(str(path)) as clip:
                if not clip.getnframes() or clip.getsampwidth() != 2 or clip.getnchannels() != 1:
                    raise RuntimeError(f"Expected nonempty mono PCM16 speech for {key}")
            path.replace(target)
    return paths


def devices():
    import sounddevice as sd
    apis = sd.query_hostapis()
    return "\n".join(
        f"{i:3}  {dev['name']}  ({apis[dev['hostapi']]['name']})"
        for i, dev in enumerate(sd.query_devices()) if dev["max_output_channels"]
    )


def build_mixer(rate, reduced=False, gain=0.12):
    from .mixer import Mixer, speech_clip
    order = {"critical": 0, "instruction": 1, "confirmation": 2, "flavor": 3}
    priorities = {k: order[r["priority"]] for k, r in SCRIPT.items()}
    # Keep paired confirmations and prompts, boot and debrief in script order.
    priorities.update(D001=1, D111=1, D121=1, D140=1, D200=1, D202=1, D201=1, D203=1)
    speech = {k: speech_clip(p, rate) for k, p in prepare(reduced).items()}
    speech["rescue_radio"] = speech["D202"]
    return Mixer(rate, speech, priorities, gain)


class Player:
    """Open one output. No automatic fallback or rerouting during play."""
    def __init__(self, device, reduced=False, gain=0.12):
        import sounddevice as sd
        if device is not None and (not isinstance(device, int) or device < 0):
            raise ValueError("Select an output device by its numeric index")
        info = sd.query_devices(device, "output")
        rate = round(info["default_samplerate"])
        self.mixer = build_mixer(rate, reduced, gain)
        self.stream = sd.OutputStream(
            device=device, samplerate=rate, channels=min(2, info["max_output_channels"]),
            dtype="float32", blocksize=512, latency="low", callback=self._fill,
        )
        try:
            self.stream.start()
        except Exception:
            self.stream.close()
            raise

    def _fill(self, outdata, frames, time_info, status):
        outdata[:] = self.mixer.mix(frames)[:, None]

    def emit(self, event):
        self.mixer.events.append(event)

    def update(self, power, strain, isolated, trim):
        self.mixer.update(power, strain, isolated, trim)

    def healthy(self):
        return self.stream.active

    def busy(self):
        return bool(self.mixer.events or self.mixer.pending or self.mixer.playing)

    def mute(self, value):
        self.mixer.muted = value

    def close(self):
        self.mute(True)
        self.stream.close()
