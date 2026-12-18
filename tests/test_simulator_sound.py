"""Volume and mute belong to the simulator operator, independent of the board port."""
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from simulator.server import Console


@contextmanager
def serving(path):
    with Console(preferences=path) as server:
        thread = threading.Thread(target=server.serve_forever, args=(.02,), daemon=True)
        thread.start()
        try:
            yield server.origin + "/preferences"
        finally:
            server.shutdown()
            thread.join()


def preferences(url, data=None, **headers):
    body = json.dumps(data).encode() if data is not None else None
    request = Request(url, body, {"Content-Type": "application/json", **headers})
    with urlopen(request, timeout=5) as response:
        return json.load(response)


class SimulatorSoundTests(unittest.TestCase):
    def test_persistent_mute_preserves_volume_across_restarts(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "settings" / "sound.json"
            saved = dict(volume=39, muted=True)
            with serving(path) as url:
                self.assertEqual(preferences(url), dict(volume=65, muted=False))
                self.assertFalse(path.exists())
                self.assertEqual(preferences(url, saved), saved)
            with serving(path) as url:
                self.assertEqual(preferences(url), saved)
                for level in (0, 100):
                    changed = dict(volume=level, muted=False)
                    self.assertEqual(preferences(url, changed), changed)
                    self.assertEqual(json.loads(path.read_text()), changed)
                self.assertEqual(list(path.parent.iterdir()), [path])

    def test_invalid_or_cross_origin_writes_leave_settings_alone(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "sound.json"
            path.write_text("{", encoding="utf-8")
            with serving(path) as url:
                self.assertEqual(preferences(url), dict(volume=65, muted=False))
                saved = dict(volume=30, muted=True)
                preferences(url, saved)
                for bad in ([], {}, dict(volume=20), dict(saved, volume=True),
                            dict(saved, muted=0), dict(saved, volume=-1),
                            dict(saved, volume=101), dict(saved, extra="field")):
                    with self.assertRaises(HTTPError) as error:
                        preferences(url, bad)
                    self.assertEqual(error.exception.code, 400)
                    error.exception.close()
                for payload in (None, dict(volume=90, muted=False)):
                    with self.assertRaises(HTTPError) as error:
                        preferences(url, payload, Origin="https://invalid.example")
                    self.assertEqual(error.exception.code, 403)
                    error.exception.close()
                self.assertEqual(preferences(url), saved)
