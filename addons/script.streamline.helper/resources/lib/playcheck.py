# -*- coding: utf-8 -*-
"""Can anything on this box play a TMDb Helper movie or show? (Kozie Helper 2.7.0)

When nothing can, Play on a title page explains that in plain words instead of starting TMDb
Helper, which would only say "TMDb error". Something can play when TMDb Helper has a player file
whose add-ons are installed and enabled (its own players folder, customized ones, and its built-in
ones when that setting is on), or when Kodi's own library has movies or shows. Player files are
only read, never changed. Sets Window(Home).Property(Kozie.NoPlayers) to 1 when nothing can."""
import json
import re

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from . import kodi, tmdbh
from .text import t

PROP = "Kozie.NoPlayers"
BASE = "special://profile/addon_data/%s/" % tmdbh.TMDB_HELPER
USER = BASE + "players/"
SAVED = BASE + "reconfigured_players/"
BUNDLED = "special://home/addons/%s/resources/players/" % tmdbh.TMDB_HELPER
_NAME = re.compile(r"^[\w.\-]{1,120}\.json$")
_ADDON = re.compile(r"^[\w.\-]{1,100}$")
# Players that are always "there" but never find her movie: TMDb Helper's built-in UPnP one (it
# only needs Kodi itself), trailers and YouTube. They don't count.
NOT_A_SOURCE = ("xbmc.core", "plugin.video.imdb.trailers", "plugin.video.youtube")
MAX_FILES = 400
MAX_SIZE = 262144


def _bundled_on():
    try:
        return xbmcaddon.Addon(tmdbh.TMDB_HELPER).getSettingBool("bundled_players")
    except (RuntimeError, TypeError):
        return True


def _folders():
    return [USER, SAVED] + ([BUNDLED] if _bundled_on() else [])


def plugins_of(data):
    """The add-ons a player file needs, or None when it can't be used (disabled or no add-on)."""
    if not isinstance(data, dict) or str(data.get("disabled", "")).lower() in ("true", "1"):
        return None
    plugins = data.get("plugin")
    plugins = plugins if isinstance(plugins, list) else [plugins]
    plugins = [str(p) for p in plugins if p]
    if not plugins or not all(_ADDON.fullmatch(p) for p in plugins):
        return None
    if any(p in NOT_A_SOURCE for p in plugins):
        return None
    return plugins


def _player_files():
    for folder in _folders():
        try:
            _, files = xbmcvfs.listdir(folder)
        except (OSError, RuntimeError):
            continue
        for name in files[:MAX_FILES]:
            if _NAME.fullmatch(name):
                yield folder + name


def usable():
    """True when something can play. Stops at the first player that works."""
    if kodi.cond("Library.HasContent(Movies) | Library.HasContent(TVShows)"):
        return True
    for path in _player_files():
        try:
            with xbmcvfs.File(path) as f:
                if f.size() > MAX_SIZE:
                    continue
                data = json.loads(f.read() or "{}")
        except (OSError, ValueError, RuntimeError, TypeError):
            continue
        plugins = plugins_of(data)
        if plugins and all(xbmc.getCondVisibility("System.AddonIsEnabled(%s)" % p) for p in plugins):
            return True
    return False


def publish():
    """Set or clear the Home property. Nothing is flagged when TMDb Helper isn't installed."""
    none = kodi.has_addon(tmdbh.TMDB_HELPER) and not usable()
    if none:
        xbmcgui.Window(10000).setProperty(PROP, "1")
    else:
        xbmcgui.Window(10000).clearProperty(PROP)
    return none


def explain():
    """Play was pressed while nothing can play: say so, then look again."""
    if publish():
        xbmcgui.Dialog().ok(t("noplay_title"), t("noplay_body"))
