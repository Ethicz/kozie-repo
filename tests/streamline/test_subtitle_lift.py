# -*- coding: utf-8 -*-
"""Subtitles sit above the player controls while they are on screen (Kozie Helper subtitlelift.py)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import kodi, subtitlelift  # noqa: E402
from test_team_e import FakeRPC  # noqa: E402

SETTING = subtitlelift.SETTING


class Screen:
    """What Kodi reports as visible: controls up or not, subtitles on or not."""

    def __init__(self, controls=False, subtitles=True, bar=False):
        self.controls, self.subtitles, self.bar = controls, subtitles, bar
        self.real = kodi.cond

    def __call__(self, expr):
        if expr == subtitlelift.FULL_CONTROLS:
            return self.controls
        if expr == subtitlelift.BAR_ONLY:
            return self.bar or self.controls   # Kodi shows the bar with the full controls too
        if expr == subtitlelift.SUBTITLES_ON:
            return self.subtitles
        return False

    def __enter__(self):
        kodi.cond = self
        return self

    def __exit__(self, *a):
        kodi.cond = self.real


class SubtitleLiftTests(unittest.TestCase):
    def setUp(self):
        subtitlelift.addon().setSettingString(subtitlelift.SAVED, "")

    def test_lifts_while_controls_show_and_puts_it_back(self):
        with FakeRPC({SETTING: 4.95}) as rpc, Screen() as screen:
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], 4.95)          # nothing on screen: untouched
            screen.controls = True
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], subtitlelift.ABOVE_CONTROLS)
            subtitlelift.tick()
            self.assertEqual(len(rpc.sets), 1)                    # no repeat writes while up
            screen.controls = False
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], 4.95)
            self.assertFalse(subtitlelift.is_lifted())

    def test_just_above_whatever_is_showing(self):
        # Bar alone (paused, seeking) is lower than the full controls, so subtitles sit lower too.
        self.assertLess(subtitlelift.ABOVE_BAR, subtitlelift.ABOVE_CONTROLS)
        self.assertLess(subtitlelift.ABOVE_CONTROLS, 22.0)   # 22% put them mid-screen
        with FakeRPC({SETTING: 4.95}) as rpc, Screen(bar=True) as screen:
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], subtitlelift.ABOVE_BAR)
            screen.controls = True
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], subtitlelift.ABOVE_CONTROLS)
            screen.controls = False
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], subtitlelift.ABOVE_BAR)
            screen.bar = False
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], 4.95)       # the viewer's own, not a lift height

    def test_value_is_a_float(self):
        # Kodi rejects 22 for this setting and accepts 22.0
        with FakeRPC({SETTING: 4.95}) as rpc, Screen(controls=True):
            subtitlelift.tick()
            self.assertIsInstance(rpc.sets[0][1], float)

    def test_no_lift_without_subtitles(self):
        with FakeRPC({SETTING: 4.95}) as rpc, Screen(controls=True, subtitles=False):
            subtitlelift.tick()
            self.assertEqual(rpc.sets, [])

    def test_viewer_margin_kept_and_never_lowered(self):
        with FakeRPC({SETTING: 7.5}) as rpc, Screen(controls=True) as screen:
            subtitlelift.tick()
            screen.controls = False
            subtitlelift.tick()
            self.assertEqual(rpc.values[SETTING], 7.5)
        with FakeRPC({SETTING: 30.0}) as rpc, Screen(controls=True):
            subtitlelift.tick()
            self.assertEqual(rpc.sets, [])                        # already higher than the lift

    def test_restores_after_a_crash(self):
        # Kodi died while lifted: the saved margin comes back the next time the service starts.
        with FakeRPC({SETTING: 4.95}) as rpc, Screen(controls=True):
            subtitlelift.tick()
        with FakeRPC({SETTING: subtitlelift.ABOVE_CONTROLS}) as rpc:
            self.assertTrue(subtitlelift.restore())
            self.assertEqual(rpc.values[SETTING], 4.95)
            self.assertFalse(subtitlelift.restore())              # nothing left to do

    def test_restore_when_video_stops(self):
        class Player:
            calls = 0

            def isPlayingVideo(self):
                self.calls += 1
                return self.calls < 3

        class Monitor:
            def abortRequested(self):
                return False

            def waitForAbort(self, s):
                return False

        with FakeRPC({SETTING: 4.95}) as rpc, Screen(controls=True):
            subtitlelift.follow_playback(Player(), Monitor())
            self.assertEqual(rpc.values[SETTING], 4.95)

    def test_service_wires_it_in(self):
        with open(os.path.join(HELPER, "resources", "lib", "service.py"), encoding="utf-8") as f:
            service = f.read()
        self.assertIn("subtitlelift.follow_playback", service)
        self.assertIn("subtitlelift.restore()", service)


if __name__ == "__main__":
    unittest.main()
