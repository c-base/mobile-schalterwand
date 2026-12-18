import unittest

from core.mission import Mission


REST = dict(start=False, reserve_bus=False, drive_isolate=False, thermal_trim=20, verify=False)
RESTORED = dict(REST, reserve_bus=True, drive_isolate=True, thermal_trim=60)


def press(game, role):
    game.action(role, True)
    game.action(role, False)


def crisis(**options):
    game = Mission(**options)
    press(game, "start")
    game.advance(20)
    return game


def restored(**options):
    game = crisis(**options)
    game.snapshot(RESTORED)
    game.advance(40)
    return game


class BlackoutTest(unittest.TestCase):
    def test_explicit_start_and_no_penalty_during_orientation(self):
        game = Mission()
        game.action("reserve_bus", True)
        press(game, "start")
        game.advance(300)
        self.assertEqual(game.phase, "RESET")
        self.assertIn("reset_reserve", game.drain())
        game.action("reserve_bus", False)
        self.assertEqual(game.phase, "IDLE")
        press(game, "start")
        game.action("drive_isolate", True)
        game.advance(19.99)
        self.assertEqual(game.phase, "ORIENTATION")
        game.advance(.01)
        self.assertEqual((game.power, game.strain, game.capacity, game.remaining),
                         (45, 62, 100, 180))
        self.assertEqual(game.phase, "TRANSFER")
        self.assertIn("D123", game.drain())
        game.advance(3)
        self.assertEqual(game.power, 18)
        self.assertAlmostEqual(game.strain, 62.6)

    def test_held_start_at_connect_and_after_debrief(self):
        game = Mission(snapshot=dict(REST, start=True, thermal_trim=90))
        self.assertEqual(game.phase, "RESET")
        events = game.drain()
        self.assertIn("reset_start", events)
        self.assertIn("reset_trim", events)
        self.assertNotIn("D003", events)
        game.action("thermal_trim", 20)
        game.action("start", True)
        self.assertEqual(game.phase, "RESET")
        game.action("start", False)
        self.assertEqual(game.phase, "IDLE")
        game.action("start", True)
        game.advance(200)
        game.action("start", True)
        self.assertEqual(game.phase, "RESET")
        game.action("start", False)
        self.assertEqual(game.phase, "IDLE")

    def test_simultaneous_start_never_counts(self):
        game = Mission(snapshot=REST)
        game.snapshot(dict(REST, start=True, reserve_bus=True))
        self.assertEqual(game.phase, "RESET")
        game.snapshot(dict(REST, reserve_bus=True))
        game.snapshot(dict(REST, start=True))
        self.assertEqual(game.phase, "RESET")
        game.snapshot(REST)
        game.snapshot(dict(REST, start=True))
        self.assertEqual(game.phase, "ORIENTATION")

    def test_simultaneous_verify_is_not_a_valid_edge(self):
        game = restored()
        self.assertEqual(game.phase, "VERIFY")
        game.snapshot(dict(RESTORED, thermal_trim=55, verify=True))
        self.assertEqual(game.phase, "VERIFY")
        self.assertIn("verify_held", game.drain())
        game.snapshot(RESTORED)
        game.snapshot(dict(RESTORED, verify=True, reserve_bus=False))
        self.assertEqual(game.phase, "TRANSFER")
        game.snapshot(dict(RESTORED, verify=True))
        game.advance(10)
        self.assertEqual(game.phase, "VERIFY")
        game.snapshot(RESTORED)
        game.snapshot(dict(RESTORED, verify=True))
        self.assertEqual(game.phase, "CHECK")

    def test_fixed_step_and_causal_penalties(self):
        a = crisis()
        b = crisis()
        for game in (a, b):
            game.action("reserve_bus", True)
            game.action("thermal_trim", 90)
        a.advance(10)
        for _ in range(1000):
            b.advance(.01)
        self.assertEqual(a.remaining, 170)
        self.assertEqual(a.power, 78)
        self.assertAlmostEqual(a.strain, 62 + 10 * (.22 + .15) + 1.2 * .10)
        self.assertAlmostEqual(a.capacity, 100 - 10 * (.12 + .14 + .08))
        self.assertEqual((a.strain, a.capacity, a.phase, a.remaining, a.drain()),
                         (b.strain, b.capacity, b.phase, b.remaining, b.drain()))

    def test_dwell_early_action_and_boundary_trim(self):
        game = crisis()
        game.action("reserve_bus", True)
        game.advance(3.5)
        self.assertEqual(game.phase, "TRANSFER")
        game.advance(.2)
        self.assertEqual(game.phase, "ISOLATE")
        game.action("drive_isolate", True)
        game.advance(1.9)
        self.assertEqual(game.phase, "ISOLATE")
        game.advance(.1)
        self.assertEqual(game.phase, "REGULATE")
        game.action("thermal_trim", 76)
        self.assertIn("D132", game.drain())
        before = game.strain
        game.advance(1)
        self.assertAlmostEqual(game.strain, before + .19)
        game.action("thermal_trim", 75)
        game.action("verify", True)
        self.assertIn("D143", game.drain())
        game.advance(45)
        self.assertEqual(game.phase, "VERIFY")
        self.assertIn("verify_held", game.drain())
        game.action("thermal_trim", 45)
        game.action("verify", True)
        self.assertEqual(game.phase, "VERIFY")
        game.action("verify", False)
        self.assertIn("D141", game.drain())
        press(game, "verify")
        self.assertEqual(game.phase, "CHECK")
        game.advance(4.9)
        self.assertEqual(game.phase, "CHECK")
        game.advance(.1)
        self.assertEqual(game.phase, "WIN")
        self.assertIn("D200", game.drain())

    def test_regression_cancels_verification_between_ticks(self):
        game = restored()
        press(game, "verify")
        game.advance(4.9)
        game.action("thermal_trim", 44)
        self.assertEqual(game.phase, "REGULATE")
        self.assertIn("D144", game.drain())
        game.action("thermal_trim", 60)
        game.advance(2.9)
        self.assertEqual(game.phase, "REGULATE")
        game.advance(.1)
        self.assertEqual(game.phase, "VERIFY")
        press(game, "verify")
        game.action("drive_isolate", False)
        self.assertEqual(game.phase, "ISOLATE")
        self.assertIn("D124", game.drain())
        game.action("reserve_bus", False)
        self.assertEqual(game.phase, "TRANSFER")
        self.assertIn("D113", game.drain())

    def test_timeout_beats_same_tick_win(self):
        game = restored()
        game.advance(game.remaining - 5)
        self.assertEqual(game.phase, "VERIFY")
        press(game, "verify")
        game.advance(5)
        self.assertEqual((game.phase, game.remaining), ("FAIL", 0))
        self.assertNotIn("D200", game.drain())

    def test_repeat_acknowledgement_and_duplicate_input(self):
        game = crisis()
        game.drain()
        game.advance(10)
        self.assertIn("D110", game.drain())
        game.action("ack_repeat", True)
        for _ in range(100):
            game.action("ack_repeat", True)
        self.assertEqual(game.drain(), ["relay_click", "D160"])
        game.advance(15)
        self.assertNotIn("D110", game.drain())
        game.action("ack_repeat", False)
        press(game, "ack_repeat")
        self.assertIn("D110", game.drain())
        self.assertFalse(game.reserve)

    def test_three_successive_rounds(self):
        game = Mission()
        for result in ("WIN", "FAIL", "WIN"):
            self.assertEqual((game.phase, game.power, game.strain, game.capacity),
                             ("IDLE", 45, 62, 100))
            press(game, "start")
            if result == "WIN":
                game.snapshot(RESTORED)
                game.advance(60)
                self.assertIn("D141", game.drain())
                press(game, "verify")
                game.advance(5)
            else:
                game.advance(139)
                self.assertIn("D210", game.drain())
                self.assertGreater(game.remaining, 0)
            self.assertEqual(game.phase, result)
            game.advance(15)
            if result == "WIN":
                self.assertEqual(game.phase, "RESET")
                game.snapshot(REST)
            self.assertEqual(game.phase, "IDLE")
            self.assertEqual(game.drain()[-1], "D221")

    def test_three_control_fallback(self):
        game = crisis(reduced=True)
        game.action("reserve_bus", True)
        game.action("drive_isolate", True)
        game.advance(5)
        self.assertEqual(game.trim, 60)
        game.advance(40)
        self.assertEqual(game.phase, "WIN")
        events = game.drain()
        self.assertIn("D145", events)
        self.assertNotIn("D140", events)
        self.assertNotIn("D141", events)
        game.advance(15)
        self.assertNotIn("reset_trim", game.drain())

    def test_strain_reports_only_when_falling(self):
        game = crisis()
        game.snapshot(RESTORED)
        game.advance(5)
        self.assertIn("D133", game.drain())
        game.advance(10)
        self.assertIn("D134", game.drain())
        game.advance(12)
        self.assertIn("D133", game.drain())
        game.action("thermal_trim", 90)
        game.advance(12)
        self.assertNotIn("D134", game.drain())

    def test_invalid_frame_is_rejected_atomically(self):
        game = Mission()
        for role, value in (("start", 1), ("start", None), ("drive_isolate", "off"),
                            ("thermal_trim", float("nan")), ("thermal_trim", 101),
                            ("bad", True)):
            with self.assertRaises(ValueError):
                game.snapshot({"reserve_bus": True, role: value})
        self.assertEqual(game.phase, "IDLE")
        self.assertFalse(game.reserve)
