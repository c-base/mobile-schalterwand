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
