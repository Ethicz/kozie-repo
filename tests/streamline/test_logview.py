# -*- coding: utf-8 -*-
"""Recent errors (logview.py): what reaches the screen from Kodi's log."""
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

from resources.lib import logview  # noqa: E402

LOG = """2026-12-06 10:40:00.100 T:11   info <general>: Starting Kodi
2026-12-06 10:41:07.123 T:12   error <general>: [plugin.video.themoviedb.helper] TMDb error 401
2026-12-06 10:41:07.124 T:12   error <general>: Traceback (most recent call last):
                                                 File "player.py", line 9
2026-12-06 10:41:08.000 T:12   warning <general>: https://example.com/list.m3u?token=abc123
2026-12-06 10:41:09.000 T:12   error <general>: http://user:secret@host/x
2026-12-06 10:41:09.500 T:12   error <general>: http://user:secret@host/x
2026-12-06 10:41:09.700 T:12   warning <general>: https://example.com/list.m3u?token=abc123
2026-12-06 10:41:10.000 T:12   debug <general>: quiet
""".splitlines()


class Problems(unittest.TestCase):
    def test_newest_first_without_secrets(self):
        out = logview.problems(LOG)
        self.assertEqual(len(out), 4)                  # the repeat is shown once, debug never
        self.assertEqual(out[0][0], "10:41:09")
        self.assertEqual(out[0][1], "warning")   # newest copy, shown once
        joined = " ".join(m for _, _, m in out)
        for secret in ("secret", "abc123", "token=abc"):
            self.assertNotIn(secret, joined)
        self.assertIn("TMDb error 401", joined)
        self.assertIn('File "player.py", line 9', out[2][2])   # a traceback keeps its next lines

    def test_nothing(self):
        self.assertIn("No errors", logview.text([]))


if __name__ == "__main__":
    unittest.main()
