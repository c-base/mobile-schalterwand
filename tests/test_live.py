"""Exercise source changes with an in-memory Uno and no browser or USB."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
import queue
import time
import unittest
from unittest.mock import Mock, patch

from app import main
from hardware.panel import Profile
from simulator.board import Board
from simulator.live import PanelSession
from tests.test_panel import bindings, report, wire


class PanelSessionTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.session = PanelSession(Board(lambda: self.now), allowed=True)
        self.input = queue.Queue()
        self.link = Mock(read=self.read)
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.load = stack.enter_context(patch.object(Profile, "load", return_value=Profile(bindings())))
        self.find = stack.enter_context(patch("simulator.live.find_uno"))
        self.open = stack.enter_context(patch("simulator.live.open_port", return_value=self.link))
        self.addCleanup(self.link.write.assert_not_called)
        self.addCleanup(self.session.close)

    def read(self, size):
        try:
            data = self.input.get_nowait()
        except queue.Empty:
            return b""
        if isinstance(data, Exception):
            raise data
        return data

    def wait(self, key, expected):
        until = time.monotonic() + 2
        while time.monotonic() < until:
            state = self.session.state()
            if state[key] == expected:
                return state
            time.sleep(.005)
        self.fail(f"{key} = {state[key]}, expected {expected}. {state['panelError']}")

    def connect(self, values):
        self.session.control("source", "physical")
        self.assertFalse(self.session.state()["connected"])
        self.input.put(wire(values))
        self.input.put(wire(values))
        return self.wait("connected", True)

    def test_cli_requires_explicit_opt_in(self):
        with patch("simulator.server.launch") as launch, redirect_stdout(StringIO()), \
                redirect_stderr(StringIO()):
            with patch("sys.argv", ["app.py", "simulator"]):
                main()
                launch.assert_called_once_with(0, True, allow_panel=False)
            launch.reset_mock()
            with patch("sys.argv", ["app.py", "simulator", "--allow-panel"]):
                with self.assertRaises(SystemExit):
                    main()
                launch.assert_not_called()
            with patch("sys.argv", ["app.py", "simulator", "--allow-panel", "--confirm-isolated"]):
                main()
                launch.assert_called_once_with(0, True, allow_panel=True)
        self.open.assert_not_called()

    def test_no_hardware_without_permission_and_profile(self):
        locked = PanelSession(Board())
        self.assertFalse(locked.state()["liveAllowed"])
        with self.assertRaises(ValueError):
            locked.control("source", "physical")
        self.load.assert_not_called()
        self.load.side_effect = FileNotFoundError()
        self.session.control("source", "physical")
        failed = self.session.state()
        self.assertEqual(failed["phase"], "OFFLINE")
        self.assertIn("profile", failed["panelError"])
        self.find.assert_not_called()
        self.open.assert_not_called()

    def test_handshake_held_start_and_reversed_contacts(self):
        profile = bindings(True)
        profile["inputs"]["start"].update(id=11, positions=["Up", "Down"])
        self.load.return_value = Profile(profile)
        self.session.control("detents", "R11", 9)
        state = self.connect(report())
        self.find.assert_called_once_with(serial_number="mock")
        self.open.assert_called_once_with(self.find.return_value)
        self.assertTrue(state["reduced"])
        self.assertEqual(state["rotaries"][10]["role"], "start")
        self.assertEqual(state["rotaries"][10]["value"], 1)
        self.assertEqual(state["active"], 11)
        self.assertIn("SW11: Down\r\n", state["frame"])
        self.assertEqual(state["phase"], "RESET")
        self.input.put(wire(report([11])))
        self.wait("phase", "IDLE")
        self.input.put(wire(report()))
        self.wait("phase", "ORIENTATION")
        self.session.control("source", "virtual")
        self.link.close.assert_called_once()
        state = self.session.state()
        self.assertEqual(state["source"], "virtual")
        self.assertEqual(state["phase"], "IDLE")
        self.assertEqual(state["rotaries"][10]["detents"], 9)
        self.assertEqual(state["active"], 1)
        self.assertFalse(state["reduced"])

    def test_atomic_frames_and_read_only_controls(self):
        self.connect(report())
        for action in ("mode", "bind", "switch", "rotate", "pause", "link", "reset", "speed"):
            with self.assertRaises(ValueError):
                self.session.control(action, 1)
        self.session.control("lamp", "L04", {"mode": "blink"})
        self.session.control("meter", "M03", {"source": "trim"})
        self.input.put(wire(report([1, 2])))
        state = self.wait("phase", "RESET")  # two changes can't trigger START
        self.assertEqual(state["meters"][2]["value"], 20)
        self.assertTrue(state["lamps"][3]["blinking"])
        self.input.put(wire({**report(), 4: "Left or Right"}))
        self.wait("trim", 60)
        self.input.put(wire({**report(), 2: "Invalid"}))
        state = self.wait("phase", "OFFLINE")
        self.assertIn("Unverified position", state["panelError"])
        self.assertEqual(state["frame"], "")
        self.assertFalse(state["events"])
        self.link.close.assert_called_once()

    def test_complete_run_from_live_snapshots(self):
        state = self.connect(report())
        phases = []
        values = report()
        for beat in range(60):
            # SW12 is unassigned. Alternate it to identify when each scan arrived.
            self.session.control("poll")
            self.now = 2 * beat
            if state["phase"] == "RESET":
                values = report()
            elif state["active"]:
                values[state["active"]] = "Left or Right" if state["active"] == 4 else "Up"
            values[12] = "Up" if beat % 2 == 0 else "Down"
            frame = wire(values)
            self.input.put(frame)
            state = self.wait("frame", frame.decode())
            if not phases or phases[-1] != state["phase"]:
                phases.append(state["phase"])
            if state["phase"] == "IDLE":
                break
        self.assertEqual(phases, ["ORIENTATION", "TRANSFER", "ISOLATE", "REGULATE",
                                  "VERIFY", "CHECK", "WIN", "RESET", "IDLE"])

    def test_unplug_no_auto_reconnect_and_fresh_start(self):
        state = self.connect(report())
        self.input.put(OSError("unplug"))
        failed = self.wait("connected", False)
        self.assertGreater(failed["generation"], state["generation"])
        self.assertEqual(failed["panelError"], "unplug")
        self.session.control("poll")
        self.open.assert_called_once()
        reconnected = self.connect(report([1]))
        self.assertEqual(reconnected["phase"], "RESET")
        self.assertEqual(reconnected["panelError"], "")
        self.assertEqual(self.open.call_count, 2)

    def test_loss_of_browser_ends_live_reading(self):
        self.connect(report())
        self.now += 4
        state = self.wait("connected", False)
        self.assertIn("Browser", state["panelError"])
        self.link.close.assert_called_once()

    def watch(self):
        self.session.allowed = False  # No permission for commissioned play.
        self.session.control("source", "watch", "confirm-isolated")
        self.load.assert_not_called()
        self.find.assert_called_with()

    def test_watch_is_explicit_and_never_plays(self):
        with self.assertRaises(ValueError):
            self.session.control("source", "watch")
        self.open.assert_not_called()
        self.watch()
        self.input.put(b"SW1: Up\r\nSW1: Up\r\nSW1")
        self.input.put(b": Down\r\nSW12: Invalid\r\nSW13: Up\nSW12: Left or Right\n")
        s = self.wait("records", 5)
        self.assertEqual(s["positions"], ["Down"] + [None] * 10 + ["Left or Right"])
        self.assertEqual(s["badLines"], 1)
        self.assertEqual([e["channel"] for e in s["recent"]], [12, 1])
        self.assertTrue(s["rotaries"][0]["changed"])
        self.assertEqual(s["phase"], "WATCH")
        self.assertFalse(s["events"] or any(l["lit"] for l in s["lamps"]))
        for action in ("lamp", "meter", "rotate", "switch", "link", "reset"):
            with self.assertRaises(ValueError):
                self.session.control(action)
        self.session.control("source", "virtual")
        self.link.close.assert_called_once()
        self.assertEqual(self.session.state()["phase"], "IDLE")

    def test_watch_disconnect_retry_and_expiry(self):
        self.watch()
        self.input.put(b"SW2: Up\n")
        self.wait("records", 1)
        for t in (2, 4, 6, 8):
            self.now = t
            self.session.control("poll")
        self.input.put(b"SW3: Down\n")
        s = self.wait("records", 2)
        self.assertEqual(s["positions"][:3], [None, None, "Down"])
        self.input.put(OSError("gone"))
        self.assertFalse(self.wait("panelError", "gone")["connected"])
        self.watch()
        self.assertEqual(self.session.state()["records"], 0)
        self.input.put(b"SW3: Up\n")
        self.assertFalse(self.wait("connected", True)["recent"])
        self.now += 4
        self.assertIn("Browser", self.wait("connected", False)["panelError"])

    def test_watch_lamp_reports_and_contact_history(self):
        self.watch()
        self.input.put(b"Loop: 31\r\nL01: Off\nL08: Bl")
        self.input.put(b"ink\r\nL03: On\nL09: On\nLED1: On\nSW1: Up\nSW1: Down\nSW1: Invalid\n")
        s = self.wait("records", 3)
        self.assertEqual(s["lastLoop"], 31)
        self.assertEqual(s["badLines"], 2)
        self.assertEqual(s["rotaries"][0]["observed"], ["Down", "Up"])
        self.assertEqual(s["rotaries"][0]["detents"], 4)
        self.assertEqual(s["lampCoverage"], 3)
        self.assertEqual(s["lamps"][0]["report"], "Off")
        self.assertIsNone(s["lamps"][1]["report"])
        self.assertTrue(s["lamps"][2]["lit"])
        self.assertTrue(s["lamps"][7]["blinking"])
        for self.now in (2, 4, 6, 7):
            self.session.control("poll")
        self.assertEqual(self.session.state()["lampCoverage"], 0)
        self.assertFalse(self.session.state()["connected"])
        self.input.put(b"L05: On\n")
        s = self.wait("lampCoverage", 1)
        self.assertTrue(s["connected"])
        self.assertFalse(any(s["positions"]))
        self.input.put(OSError("gone"))
        self.assertEqual(self.wait("panelError", "gone")["lampCoverage"], 0)

    def test_watch_silent_uno_is_not_a_snapshot(self):
        self.watch()
        for t in range(1, 13):
            self.now = t
            self.session.control("poll")
        s = self.session.state()
        self.assertTrue(s["usbOpen"])
        self.assertFalse(s["connected"] or s["bytesRead"])
        self.assertEqual(s["positions"], [None]*12)
        self.link.close.assert_not_called()
        self.input.put(b"garbage\n")
        self.assertEqual(self.wait("bytesRead", 8)["badLines"], 1)
        self.input.put(b"SW4: Up\n")
        self.assertEqual(self.wait("records", 1)["positions"][3], "Up")
        self.assertEqual(self.open.call_count, 1)


if __name__ == "__main__":
    unittest.main()
