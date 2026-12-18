import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

import app
from audio import route


class BootTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "audio_output.json"
        for item in (patch.object(route, "ROUTE", path),
                     patch.object(route, "outputs", return_value={1: ("ALSA", "Headphones")})):
            self.addCleanup(item.stop)
            item.start()

    def test_device_numbers_may_change(self):
        route.remember(1, .06)
        route.outputs.return_value = {1: ("ALSA", "HDMI"), 3: ("ALSA", "Headphones")}
        self.assertEqual(route.resolve(), (3, .06))

    def test_no_fallback_to_default_or_ambiguous_device(self):
        with self.assertRaises(ValueError):
            route.resolve()
        route.remember(1, .06)
        for devices in ({}, {1: ("Other", "Headphones")}, {1: ("ALSA", "HDMI")},
                        {1: ("ALSA", "Headphones"), 3: ("ALSA", "Headphones")}):
            route.outputs.return_value = devices
            with self.assertRaises(ValueError):
                route.resolve()
        route.outputs.return_value = {1: ("ALSA", "default")}
        with self.assertRaises(ValueError):
            route.remember(1, .06)

    def test_check_does_not_open_ports_or_play_sounds(self):
        route.remember(1, .06)
        with patch.object(sys, "argv", ["app.py", "check"]), \
                patch.object(app, "PROFILE", route.ROUTE), \
                patch.object(app.Profile, "load", return_value=Mock(serial="verified")), \
                patch.object(app, "find_uno") as find, patch.object(app, "open_port") as port, \
                patch.object(app.player, "Player") as player, contextlib.redirect_stdout(io.StringIO()):
            app.main()
            find.assert_called_once_with(None, "verified")
            port.assert_not_called()
            player.assert_not_called()
