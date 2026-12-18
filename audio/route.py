"""Remember only the output explicitly confirmed by a listening test."""
import json
from pathlib import Path

ROUTE = Path(__file__).resolve().parents[1] / "config/audio_output.json"


def outputs():
    import sounddevice as sd
    apis = sd.query_hostapis()
    return {i: (apis[d["hostapi"]]["name"], d["name"])
            for i, d in enumerate(sd.query_devices()) if d["max_output_channels"]}


def remember(index, gain):
    available = outputs()
    api, name = available[index]
    if list(available.values()).count((api, name)) != 1 or name.lower() in {
        "default", "sysdefault", "pulse", "pipewire", "dmix"
    }:
        raise ValueError("Choose a uniquely named hardware output, not a system default.")
    if not 0 < gain <= .20:
        raise ValueError("Invalid soundcheck level.")
    temp = ROUTE.with_suffix(".tmp")
    temp.write_text(json.dumps({"api": api, "name": name, "gain": gain}, indent=2),
                    encoding="utf-8")
    temp.replace(ROUTE)


def resolve():
    if not ROUTE.is_file():
        raise ValueError("Run soundcheck --device N --remember first.")
    saved = json.loads(ROUTE.read_text(encoding="utf-8"))
    matches = [index for index, key in outputs().items()
               if key == (saved["api"], saved["name"])]
    if len(matches) != 1:
        raise ValueError("Confirmed sound output missing or ambiguous. Repeat the soundcheck.")
    gain = float(saved["gain"])
    if not 0 < gain <= .20:
        raise ValueError("Invalid saved gain.")
    return matches[0], gain
