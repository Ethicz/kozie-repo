# -*- coding: utf-8 -*-
"""Kozie bundles no TMDb Helper players. Older Kozie versions wrote kozie.*.json players;
cleanup() removes only those files and never touches any other player."""
import os

import xbmcvfs

FOLDER = "special://profile/addon_data/plugin.video.themoviedb.helper/players/"
PREFIX = "kozie."


def cleanup():
    folder = xbmcvfs.translatePath(FOLDER)
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    removed = 0
    for name in names:
        path = os.path.join(folder, name)
        if name.startswith(PREFIX) and name.endswith(".json") and os.path.isfile(path) and not os.path.islink(path):
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
    return removed
