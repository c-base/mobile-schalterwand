import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from simulator.board import Board, SIDE, UP, DOWN
from simulator.server import Console


class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.board = Board(lambda: self.now)

    def act(self, *args):
        self.board.control(*args)
        return self.board.state()

    def wait(self, seconds):
        self.now += seconds
        return self.act("poll")

    def test_virtual_wire(self):
        status = self.act("switch", 12)
        self.assertEqual(len(status["frame"].splitlines()), 12)
        self.assertIn("SW12: Left or Right\r\n", status["frame"])
        self.assertEqual(status["phase"], "IDLE")
        self.assertEqual(self.act("switch", 12)["positions"][-1], UP)
        self.assertEqual(self.act("switch", 12)["positions"][-1], DOWN)
        with self.assertRaises(ValueError):
            self.act("switch", 2, SIDE)
        with self.assertRaises(ValueError):
            self.act("switch", 13)

    def test_inventory_and_output_controls(self):
        state = self.act("poll")
        for key, prefix, count in (("rotaries", "R", 12), ("lamps", "L", 8), ("meters", "M", 4)):
            self.assertEqual([x["id"] for x in state[key]], [f"{prefix}{i:02}" for i in range(1, count + 1)])
        self.assertEqual(state["speakers"], ["SPK_L", "SPK_R"])
        self.assertEqual([x["source"] for x in state["meters"]], ["off"] * 4)
        self.assertEqual([x["value"] for x in state["meters"]], [0] * 4)
        self.assertTrue(state["lamps"][0]["blinking"])
        self.assertTrue(state["lamps"][7]["lit"])
        self.act("lamp", "L08", {"mode": "off"})
        self.act("lamp", "L03", {"mode": "on"})
        self.act("lamp", "L05", {"mode": "blink"})
        lamps = self.act("lamp", "L05", {"brightness": 37})["lamps"]
        self.assertFalse(lamps[7]["lit"])
        self.assertTrue(lamps[2]["lit"])
        self.assertFalse(lamps[2]["blinking"])
        self.assertTrue(lamps[4]["blinking"])
        self.assertEqual(lamps[4]["brightness"], 37)
        self.assertFalse(self.act("lamp", "L05", {"brightness": 0})["lamps"][4]["lit"])
        self.assertTrue(self.act("lamp", "L08", {"mode": "auto"})["lamps"][7]["lit"])
        self.act("meter", "M03", {"manual": 81.5})
        self.assertEqual(self.act("meter", "M03", {"source": "manual"})["meters"][2]["value"], 81.5)
        self.act("meter", "M02", {"source": "time"})
        self.act("rotate", "R01", 1)
        self.assertEqual(self.wait(38)["meters"][1]["value"], 90)
        offline = self.act("link")
        self.assertFalse(offline["lamps"][2]["lit"])
        self.assertEqual(offline["meters"][2]["value"], 0)
        self.assertTrue(self.act("link")["lamps"][2]["lit"])
        self.assertEqual(self.act("reset")["meters"][2]["value"], 81.5)

    def test_rotary_settings_and_event_history(self):
        self.act("detents", "R12", 5)
        state = self.act("rotate", "R12", .22)
        self.assertEqual(state["rotaries"][11]["value"], .25)
        self.assertEqual(state["positions"][11], SIDE)
        self.assertEqual(self.act("switch", 12)["rotaries"][11]["value"], .5)
        self.act("detents", "R12", 0)
        state = self.act("rotate", "R12", .871)
        self.assertEqual(state["rotaries"][11]["value"], .871)
        self.assertEqual(state["positions"][11], UP)
        self.assertEqual(state["phase"], "IDLE")
        self.assertEqual(state["history"][-1]["id"], "R12")
        self.assertEqual(self.wait(2)["history"], state["history"])
        for i in range(30):
            self.act("rotate", "R12", i / 30)
        state = self.act("reset")
        self.assertEqual(len(state["history"]), 24)
        self.assertEqual(state["rotaries"][11]["detents"], 0)
        self.assertEqual(state["rotaries"][11]["value"], 0)

    def test_remapped_game_uses_identical_protocol(self):
        self.act("bind", "R12", "start")
        self.act("bind", "R05", "thermal_trim")
        self.act("detents", "R05", 2)
        state = self.act("rotate", "R01", 1)
        self.assertEqual(state["active"], 12)
        self.assertEqual(state["activeRole"], "start")
        self.assertEqual(state["rotaries"][0]["role"], "unused")
        self.assertTrue(state["lamps"][0]["blinking"])
        for number in (12, 2, 3, 5):
            state = self.act("rotate", f"R{number:02}", 1)
        self.assertIn("SW5: Left or Right\r\n", state["frame"])
        self.assertEqual(state["trim"], 60)
        state = self.wait(70)
        self.assertEqual(state["activeRole"], "verify")
        self.assertEqual(state["active"], 4)
        self.assertTrue(state["lamps"][4]["blinking"])
        self.assertTrue(self.act("rotate", "R04", 1)["verify"])
        self.assertEqual(self.wait(5)["phase"], "WIN")
        state = self.act("bind", "R12", "unused")
        self.assertEqual(state["phase"], "IDLE")
        self.assertEqual(state["active"], 1)
        self.assertEqual(self.act("mode", True)["rotaries"][4]["role"], "unused")
        self.act("bind", "R05", "start")
        self.assertEqual(self.act("mode", False)["rotaries"][0]["role"], "thermal_trim")

    def test_editing_a_disconnected_panel_does_not_restore_the_link(self):
        self.act("link")
        self.assertEqual(self.act("bind", "R10", "start")["phase"], "OFFLINE")
        self.act("detents", "R10", 0)
        self.assertEqual(self.act("rotate", "R10", .89)["frame"], "")
        self.assertEqual(self.act("link")["phase"], "RESET")
        self.assertEqual(self.act("rotate", "R10", 0)["phase"], "IDLE")
        self.assertEqual(self.act("rotate", "R10", .9)["phase"], "ORIENTATION")

    def test_no_partial_edits_on_invalid_config(self):
        state = self.act("poll")
        for command in [
                ("detents", "R01", 1), ("detents", "R02", 13), ("detents", "R00", 2),
                ("rotate", "R03", True), ("rotate", "R02", -1), ("rotate", "R01", float("nan")),
                ("bind", "R12", "unknown"), ("lamp", "L08", {"mode": "broken"}),
                ("lamp", "L09", {"brightness": 1}), ("lamp", "L01", {"mode": "on", "brightness": 101}),
                ("meter", "M02", {"source": "broken"}), ("meter", "M01", {"id": "M04"}),
                ("meter", "M04", {"manual": None})]:
            with self.subTest(command=command), self.assertRaises(ValueError):
                self.act(*command)
        after = self.act("poll")
        for key in ("rotaries", "lamps", "meters", "history"):
            self.assertEqual(state[key], after[key])

    def test_complete_run_and_reset(self):
        self.assertEqual(self.act("poll")["active"], 1)
        self.assertEqual(self.act("switch", 1)["countdown"], 20)
        self.assertEqual(self.wait(20)["active"], 2)
        self.act("switch", 2)
        self.assertEqual(self.wait(4)["active"], 3)
        self.act("switch", 3)
        self.assertEqual(self.wait(3)["active"], 4)
        self.assertEqual(self.act("switch", 4, SIDE)["trim"], 60)
        self.assertEqual(self.wait(40)["active"], 5)
        self.act("switch", 5)
        self.assertEqual(self.wait(5)["phase"], "WIN")
        self.assertEqual(self.wait(15)["phase"], "RESET")
        for n in range(1, 6):
            self.act("switch", n, DOWN)
        self.assertEqual(self.wait(1)["phase"], "IDLE")

    def test_speed_pause_and_failure(self):
        self.act("switch", 1)
        self.act("speed", 4)
        self.assertEqual(self.wait(5)["remaining"], 180)
        self.act("pause")
        self.act("switch", 2)
        paused = self.wait(120)
        self.assertFalse(paused["reserve"])
        self.assertEqual(paused["remaining"], 180)
        self.act("pause")
        self.assertEqual(self.wait(30)["phase"], "FAIL")
        self.assertEqual(self.act("reset")["positions"], [DOWN] * 12)

    def test_disconnect_requires_neutral(self):
        self.act("switch", 1)
        self.wait(24)
        self.assertFalse(self.act("link")["connected"])
        self.assertEqual(self.act("switch", 2)["frame"], "")
        self.assertEqual(self.wait(400)["phase"], "OFFLINE")
        self.assertEqual(self.act("link")["phase"], "RESET")
        self.act("switch", 1)
        self.assertEqual(self.act("switch", 2)["phase"], "IDLE")
        self.assertEqual(self.wait(60)["remaining"], 180)

    def test_reduced(self):
        self.act("mode", True)
        for n in range(1, 4):
            self.act("switch", n)
        self.assertEqual(self.wait(66)["phase"], "WIN")

    def test_local_server(self):
        with Console() as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for path in ("/", "/panel.js", "/panel.css", "/sound.js"):
                    with urlopen(server.origin + path, timeout=5) as response:
                        self.assertTrue(response.read())
                req = Request(server.origin + "/board", b'{"action":"switch","value":1}',
                              {"Content-Type": "application/json"})
                with urlopen(req, timeout=5) as response:
                    self.assertEqual(json.load(response)["phase"], "ORIENTATION")
                req.add_header("Origin", "https://example.org")
                with self.assertRaises(HTTPError) as error:
                    urlopen(req, timeout=5)
                self.assertEqual(error.exception.code, 403)
                error.exception.close()
            finally:
                server.shutdown()
                thread.join()
