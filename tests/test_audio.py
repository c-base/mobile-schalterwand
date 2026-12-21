import shutil
import unittest
from unittest.mock import patch

from audio.player import Player, build_mixer, lines

try:
    import numpy as np
    from audio.mixer import Mixer
except ImportError:
    np = None


class ScriptTests(unittest.TestCase):
    def test_audio_only_latching(self):
        self.assertIn("verify on", lines()["D141"])
        self.assertIn("automatic", lines(True)["D011"])
        self.assertIn("band", lines()["D131"])
        self.assertFalse(any("{" in text for text in lines().values()))


@unittest.skipUnless(np is not None, "Install numpy to exercise the audio mixer")
class MixerTests(unittest.TestCase):
    def setUp(self):
        clips = {name: np.ones(2048) * 2 for name in ("urgent", "hint", "old")}
        self.mix = Mixer(44100, clips, {"urgent": 0}, 0.12)

    def test_clear_priority_and_mute(self):
        self.mix.events.extend(["hint", "urgent", "hint"])
        self.assertLessEqual(abs(self.mix.mix(512)).max(), 0.120001)
        self.assertEqual(self.mix.voice, "urgent")
        self.assertEqual(self.mix.pending, ["hint"])
        self.mix.events.extend(["clear", "old"])
        self.mix.mix(512)
        self.assertEqual(self.mix.voice, "old")
        self.assertFalse(self.mix.pending)
        self.mix.muted = True
        self.assertFalse(self.mix.mix(512).any())

    def test_repeated_cues_and_loop_wrap(self):
        self.mix.update(78, 70, True, 60)
        self.mix.events.extend(["relay_click"] * 500)
        self.mix.position = 2 * self.mix.rate - 128
        self.assertTrue(self.mix.mix(512).any())
        self.assertEqual(self.mix.position, 384)
        self.assertEqual(list(self.mix.playing), ["relay_click"])

    def test_no_physical_output(self):
        # Replace the entire PortAudio module so the test cannot open a device.
        with patch.dict("sys.modules", sounddevice=unittest.mock.Mock()) as modules:
            sd = modules["sounddevice"]
            sd.query_devices.return_value = {"default_samplerate": 44100, "max_output_channels": 2}
            with patch("audio.player.build_mixer", return_value=self.mix):
                player = Player(7)
            self.assertEqual(sd.OutputStream.call_args.kwargs["device"], 7)
            player.emit("hint")
            self.assertTrue(player.busy())
            output = np.empty((512, 2))
            player._fill(output, 512, None, None)
            self.assertTrue(output.any())
            player.mute(True)
            player._fill(output, 512, None, None)
            self.assertFalse(output.any())
            player.close()
            sd.OutputStream.return_value.close.assert_called_once()

    @unittest.skipUnless(shutil.which("espeak-ng") or shutil.which("espeak"), "Needs eSpeak")
    def test_offline_render(self):
        mixer = build_mixer(48000)
        mixer.events.append("audio_test")
        output = np.concatenate([mixer.mix(512) for _ in range(500)])
        self.assertGreater(abs(output).max(), 0.05)
        self.assertFalse(mixer.playing)
        self.assertFalse(output[-512:].any())
        self.assertLess(sum(len(mixer.speech[k]) for k in ("D010", "D011")), 20 * mixer.rate)
