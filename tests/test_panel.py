"""Exercise the actual host using fabricated switch wiring and a virtual clock."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from app import run
from hardware.panel import Profile, Reports, Stream, commission, learn, ROLES
from hardware.uno import Decoder


def bindings(reduced=False):
    data = {"protocol": "uno-sw12-v1", "confirmed": True, "serial_number": "mock", "inputs": {}}
    for i, role in enumerate(ROLES[:3 if reduced else 5], 1):
        positions = ["Down", "Up"]
        if role == "thermal_trim":
            positions.insert(1, "Left or Right")
        data["inputs"][role] = {"id": i, "location": "mock", "positions": positions}
    return data


def report(on=()):
    return {i: ("Up" if i in on else "Down") for i in range(1, 13)}


def wire(values):
    return "".join(f"SW{i}: {pos}\r\n" for i, pos in values.items()).encode()


class PanelTests(unittest.TestCase):
    def test_fragmentation_and_resync(self):
        reader = Reports()
        complete = wire(report([1, 7]))
        stream = (b"\xffSW3: Up\nSW1: Up\nSW2: Down\nSW4: Up\n" +
                  complete.replace(b"SW5", b"noise\nSW5") + complete)
        result = []
        for byte in stream:
            result.extend(reader.feed(bytes([byte])))
        self.assertEqual(result, [report([1, 7])])
        d = Decoder()
        self.assertFalse(list(d.feed(b"Z" * 8000 + b"\nSW13: Up\nSW1: up\n")))
        self.assertEqual(d.bad_lines, 3)

    def test_unknowns_and_duplicates(self):
        profile = Profile(bindings())
        frame = report([1])
        frame[4] = "Left or Right"
        mapped = profile.map(frame)
        self.assertTrue(mapped["start"])
        self.assertEqual(mapped["thermal_trim"], 60)
        frame[2] = "Invalid"
        with self.assertRaises(ConnectionError):
            profile.map(frame)
        data = bindings()
        data["inputs"]["verify"]["id"] = 1
        with self.assertRaises(ValueError):
            Profile(data)
        with self.assertRaises(ValueError):
            Profile({**bindings(), "confirmed": False})

    def test_commission_requires_one_new_latch(self):
        self.assertEqual(learn(report(), report([12]), {1}), 12)
        for moved in [[], [1], [1, 2], [3, 4]]:
            with self.assertRaises(ValueError):
                learn(report(), report(moved), {1})
        with self.assertRaises(ValueError):
            learn(report(), report([2]), set(), expected=3)

    def test_commission_save_and_reload(self):
        on_band = report()
        on_band[4] = "Left or Right"
        scans = [report()]
        for change in (report([1]), report([2]), report([3]), on_band, report([4]), report([5])):
            scans.extend((change, report()))
        with tempfile.TemporaryDirectory() as folder, \
             patch("hardware.panel.PROFILE", Path(folder) / "panel.json"), \
             patch("hardware.panel.find_uno", return_value=Mock(serial_number="mock")), \
             patch("hardware.panel.open_port") as port, \
             patch.object(Stream, "stable", side_effect=scans), \
             patch("builtins.input", side_effect=["", *ROLES, "SAVE"]), \
             contextlib.redirect_stdout(io.StringIO()):
            commission(None, False)
            profile = Profile.load()
            self.assertEqual(profile.map(on_band)["thermal_trim"], 60)
            self.assertEqual(profile.map(report([4]))["thermal_trim"], 90)
            self.assertTrue(profile.map(report([2]))["reserve_bus"])
            port.return_value.__enter__.return_value.write.assert_not_called()
            with self.assertRaises(ValueError):
                commission(None, False)

    def test_timeout_backlog_and_reconnect(self):
        with patch("hardware.panel.time.monotonic", return_value=0) as clock:
            link = Mock()
            link.read.return_value = wire(report())[:-10]
            stream = Stream(link)
            self.assertIsNone(stream.poll())
            clock.return_value = 10
            with self.assertRaises(ConnectionError):
                stream.poll()
            fresh = Stream(link)
            link.read.return_value = wire(report())[-10:]
            self.assertIsNone(fresh.poll())
            link.read.return_value = wire(report()) * 2
            with self.assertRaises(ConnectionError):
                fresh.poll()
            link.write.assert_not_called()

    def test_host_via_serial_until_unplug(self):
        # 20 Hz reports from a fake read-only transport, no real waiting or sound.
        for reduced in (False, True):
            with self.subTest(reduced=reduced):
                self.simulate(reduced)

    def simulate(self, reduced):
        now = 0
        next_report = 0
        audio = Mock()
        heard = []
        audio.emit.side_effect = heard.append

        def read(size):
            nonlocal next_report
            if now < next_report or now >= 110:
                return b""
            next_report += .05
            changes = [1, 24, 31, 37, 82][:3 if reduced else 5]
            data = report(i for i, t in enumerate(changes, 1) if t <= now < 104)
            if not reduced and 37 <= now < 104:
                data[4] = "Left or Right"
            return wire(data)

        def sleep(seconds):
            nonlocal now
            now += seconds

        with patch("time.monotonic", side_effect=lambda: now), patch("time.sleep", side_effect=sleep), \
             patch("app.keyboard", return_value=contextlib.nullcontext(lambda: "")), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ConnectionError, "Missing complete"):
                run(reduced, audio, Stream(Mock(read=read)), Profile(bindings(reduced)))
        self.assertEqual(heard.count("D010"), 1)
        self.assertEqual(heard.count("D200"), 1)
        self.assertIn("D221", heard)
        self.assertLess(now, 111)
