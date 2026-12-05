# -*- coding: utf-8 -*-
"""Kozie Helper 1.5.2: "Connect Trakt" must only say connected after TMDb Helper confirms a
sign-in (TMDbHelper.TraktIsAuth), never just because the Trakt module is installed."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import kodi, tmdbh, trakt  # noqa: E402


class FakeMonitor:
    def __init__(self):
        self.ticks = 0

    def waitForAbort(self, secs):
        self.ticks += 1
        return False


class Rig:
    """Drives TMDb Helper's state over time: a timeline of (dialog_open, signed_in) per tick."""

    def __init__(self, timeline, module=True):
        self.timeline = timeline
        self.module = module
        self.monitor = FakeMonitor()
        self.builtins = []
        self.used = 0
        self.started = False

    def _now(self):
        return self.timeline[min(self.monitor.ticks, len(self.timeline) - 1)]

    def patches(self):
        def info(label):
            return "1767225600" if label == trakt.AUTH_FLAG and self._now()[1] else ""

        def cond(expr):
            return expr == "System.HasModalDialog" and self._now()[0]

        def top():
            # Nothing on top until TMDb Helper is started; then its screens, as the code screen.
            state = self._now()[0] if self.started else False
            if state == "code":
                return trakt.CODE_SCREEN
            return 10100 if state else 9999   # another of TMDb Helper's screens (installing)

        def builtin(cmd, wait=False):
            self.builtins.append(cmd)
            self.started = True

        return [
            mock.patch.object(kodi, "info", side_effect=info),
            mock.patch.object(kodi, "cond", side_effect=cond),
            mock.patch.object(kodi, "has_addon", side_effect=lambda a: self.module),
            mock.patch.object(kodi, "builtin", side_effect=builtin),
            mock.patch.object(kodi, "top_dialog", side_effect=top),
            mock.patch.object(tmdbh, "use_trakt", side_effect=self._use),
            mock.patch.object(trakt.xbmc, "Monitor", return_value=self.monitor),
        ]

    def _use(self):
        self.used += 1

    def run(self, explain=False):
        ps = self.patches()
        for p in ps:
            p.start()
        try:
            return trakt.sign_in(explain=explain)
        finally:
            for p in reversed(ps):
                p.stop()


class TestTraktSignIn(unittest.TestCase):
    def test_code_screen_closed_without_sign_in_is_not_connected(self):
        # Install dialog, then the code screen, then it closes with no sign-in (the reported bug).
        rig = Rig([(True, False)] * 4 + [("code", False)] * 6 + [(False, False)] * 200)
        self.assertFalse(rig.run())
        self.assertEqual(rig.used, 0, "Trakt must not be switched on in TMDb Helper")

    def test_gap_between_install_and_code_screen_does_not_end_the_wait(self):
        # 5 s gap (10 ticks) with no dialog, then the code screen, then a real sign-in.
        timeline = ([(True, False)] * 6 + [(False, False)] * 10 + [("code", False)] * 30
                    + [(False, True)] * 5)
        rig = Rig(timeline)
        self.assertTrue(rig.run())
        self.assertEqual(rig.used, 1)

    def test_code_stays_up_while_she_types(self):
        # Jimmy, 5 Dec 2026: the code vanished before anyone could type it. Five minutes on the
        # code screen, then the sign-in: Kozie must still be waiting, not have moved on.
        rig = Rig([("code", False)] * 600 + [(False, True)] * 5)
        self.assertTrue(rig.run())
        self.assertGreaterEqual(rig.monitor.ticks, 600)

    def test_install_declined_ends_quickly(self):
        rig = Rig([(False, False)] * 400, module=False)
        self.assertFalse(rig.run())
        self.assertLess(rig.monitor.ticks, 60)

    def test_real_sign_in_is_connected(self):
        rig = Rig([(True, False)] * 4 + [(True, True)] * 5)
        self.assertTrue(rig.run())
        self.assertEqual(rig.builtins, ["RunScript(plugin.video.themoviedb.helper,authenticate_trakt)"])

    def test_already_signed_in_skips_the_code_screen(self):
        rig = Rig([(False, True)])
        self.assertTrue(rig.run())
        self.assertEqual(rig.builtins, [])

    def test_module_installed_but_signed_out_is_not_connected(self):
        with mock.patch.object(kodi, "info", return_value=""), \
                mock.patch.object(kodi, "has_addon", return_value=True):
            self.assertFalse(trakt.connected())

    def test_no_token_is_read(self):
        src = open(trakt.__file__, encoding="utf-8").read()
        for word in ("TraktUserToken", "trakt_token", "access_token", "getSetting"):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
