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

    def multiselect(self, heading, items, **k):
        return self._next("multiselect", heading)


class Wizard(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.saved = {}
        names = {"apply_defaults": lambda: self.log.append("defaults"),
                 "_trakt": lambda d: self.log.append("trakt"),
                 "_players": lambda d: self.log.append("players"),
                 "_subtitles": lambda d: self.log.append("subtitles"),
                 "_apply_look": lambda look: self.log.append(("look", look))}
        for name, fn in names.items():
            self.saved[name] = getattr(wizard, name)
            setattr(wizard, name, fn)
        self.saved["has_addon"] = wizard.kodi.has_addon
        self.saved["builtin"] = wizard.kodi.builtin
        self.saved["run_and_wait"] = wizard.kodi.run_and_wait
        wizard.kodi.run_and_wait = lambda cmd, **kw: self.log.append(cmd)
        self.saved["Dialog"] = wizard.xbmcgui.Dialog
        wizard.kodi.builtin = lambda cmd, wait=False: self.log.append(cmd)
        self.saved["_look"] = wizard._look

    def tearDown(self):
        for name in ("apply_defaults", "_trakt", "_players", "_subtitles", "_apply_look", "_look"):
            setattr(wizard, name, self.saved[name])
        wizard.kodi.has_addon = self.saved["has_addon"]
        wizard.kodi.builtin = self.saved["builtin"]
        wizard.kodi.run_and_wait = self.saved["run_and_wait"]
        wizard.xbmcgui.Dialog = self.saved["Dialog"]

    def _run(self, answers, backup=True, look=None):
        d = FakeDialog(answers)
        wizard.xbmcgui.Dialog = lambda: d
        wizard.kodi.has_addon = lambda a: backup
        wizard._look = lambda dlg: look or {}
        return wizard.run(), d

    def test_skip_still_applies_kozie_defaults(self):
        done, _ = self._run([2])          # Set up / Restore / Skip
        self.assertFalse(done)
        self.assertEqual(self.log, ["defaults"])

    def test_restore_hands_over_to_kozie_backup(self):
        self._run([1])
        self.assertEqual(self.log, ["RunScript(script.kozie.backup,restore)"])

    def test_full_setup_in_order_and_look_last(self):
        look = {"big": True}
        self._run([0, True], look=look)   # Set up; yes to saving a backup
        self.assertEqual(self.log, ["defaults", "trakt", "players", "subtitles",
                                    "RunScript(script.kozie.backup,backup)", ("look", look)])

    def test_without_kozie_backup_there_is_no_restore_or_backup_step(self):
        self._run([0], backup=False)      # Set up / Skip only
        self.assertEqual(self.log, ["defaults", "trakt", "players", "subtitles", ("look", {})])


if __name__ == "__main__":
    unittest.main()
