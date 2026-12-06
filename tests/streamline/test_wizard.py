# -*- coding: utf-8 -*-
"""Kozie 2's setup wizard (wizard.py): the order of its steps and what each answer does."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import wizard  # noqa: E402


class FakeDialog:
    def __init__(self, answers):
        self.answers, self.seen = list(answers), []

    def _next(self, kind, *args):
        self.seen.append((kind, args[0] if args else ""))
        return self.answers.pop(0)

    def ok(self, *a, **k):
        self.seen.append(("ok", a[1] if len(a) > 1 else ""))
        return True

    def select(self, heading, items, **k):
        return self._next("select", heading)

    def yesno(self, heading, text, **k):
        return self._next("yesno", text)

    def yesnocustom(self, heading, text, custom, **k):
        return self._next("yesnocustom", text)


class Wizard(unittest.TestCase):
    """Setup is at most five steps (UX audit P2-9, 5 Dec 2026): welcome, Trakt, player (only when
    there is a choice), subtitle size, all set. No look checklist, no backup question."""
    def setUp(self):
        self.log = []
        self.saved = {}
        names = {"apply_defaults": lambda: self.log.append("defaults"),
                 "_trakt": lambda d: self.log.append("trakt"),
                 "_players": lambda: self.log.append("players"),
                 "_subtitles": lambda d: self.log.append("subtitles")}
        for name, fn in names.items():
            self.saved[name] = getattr(wizard, name)
            setattr(wizard, name, fn)
        self.saved["has_addon"] = wizard.kodi.has_addon
        self.saved["run_and_wait"] = wizard.kodi.run_and_wait
        wizard.kodi.run_and_wait = lambda cmd, **kw: self.log.append(cmd)
        self.saved["Dialog"] = wizard.xbmcgui.Dialog

    def tearDown(self):
        for name in ("apply_defaults", "_trakt", "_players", "_subtitles"):
            setattr(wizard, name, self.saved[name])
        wizard.kodi.has_addon = self.saved["has_addon"]
        wizard.kodi.run_and_wait = self.saved["run_and_wait"]
        wizard.xbmcgui.Dialog = self.saved["Dialog"]

    def _run(self, answers, backup=True):
        d = FakeDialog(answers)
        wizard.xbmcgui.Dialog = lambda: d
        wizard.kodi.has_addon = lambda a: backup
        return wizard.run(), d

    def test_skip_still_applies_kozie_defaults(self):
        done, _ = self._run([0])          # Skip (the no button)
        self.assertFalse(done)
        self.assertEqual(self.log, ["defaults"])

    def test_back_on_welcome_is_skip(self):
        done, _ = self._run([-1])
        self.assertFalse(done)
        self.assertEqual(self.log, ["defaults"])

    def test_restore_hands_over_to_kozie_backup(self):
        self._run([2])                    # Restore a backup (the custom button)
        self.assertEqual(self.log, ["RunScript(script.kozie.backup,restore)"])

    def test_full_setup_in_order(self):
        done, d = self._run([1])          # Set up
        self.assertTrue(done)
        self.assertEqual(self.log, ["defaults", "trakt", "players", "subtitles"])
        self.assertEqual(d.seen[-1][0], "ok")   # "All set"

    def test_without_kozie_backup_it_is_set_up_or_skip(self):
        done, d = self._run([True], backup=False)
        self.assertTrue(done)
        self.assertEqual(d.seen[0][0], "yesno")
        self.assertEqual(self.log, ["defaults", "trakt", "players", "subtitles"])

    def test_at_most_five_screens_of_kozie_own(self):
        _, d = self._run([1])
        self.assertLessEqual(len(d.seen), 5)


class Players(unittest.TestCase):
    def test_no_picker_without_a_choice(self):
        calls = []
        saved = (wizard.kodi.has_addon, wizard.tmdbh.player_count, wizard.tmdbh.has_default_player,
                 wizard.tmdbh.choose_default_player)
        try:
            wizard.kodi.has_addon = lambda a: True
            wizard.tmdbh.has_default_player = lambda kind: False
            wizard.tmdbh.choose_default_player = lambda kind: calls.append(kind)
            wizard.tmdbh.player_count = lambda: 1
            wizard._players()
            self.assertEqual(calls, [])
            wizard.tmdbh.player_count = lambda: 3
            wizard._players()
            self.assertEqual(calls, ["movie", "tv"])
        finally:
            (wizard.kodi.has_addon, wizard.tmdbh.player_count, wizard.tmdbh.has_default_player,
             wizard.tmdbh.choose_default_player) = saved


if __name__ == "__main__":
    unittest.main()
