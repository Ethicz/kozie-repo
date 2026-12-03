# -*- coding: utf-8 -*-
"""TMDb Helper settings Kozie fills in, only where they are still empty, so nothing Jimmy set
himself is ever changed. Kozie never reads or writes any account details or tokens."""
import xbmcaddon

from . import kodi

TMDB_HELPER = "plugin.video.themoviedb.helper"
TRAKT_MODULE = "script.module.tmdbhelper.sync.trakt"
CAPABILITIES = ("watched", "watchlist", "collection", "scrobbling")
# Without Trakt: Kodi's own sync covers watched, collection and scrobbling; there is no
# watchlist, so that one is switched off ("never") instead of asking her on every start.
LOCAL = {"watched": "kodi", "collection": "kodi", "scrobbling": "kodi", "watchlist": "never"}


def _tmdbh():
    try:
        return xbmcaddon.Addon(TMDB_HELPER)
    except RuntimeError:
        return None


def set_local_defaults():
    """First start: sync providers for the built-in rows (only settings that are still empty)."""
    a = _tmdbh()
    if a is None:
        return False
    changed = False
    for cap, value in LOCAL.items():
        key = "sync_provider_%s" % cap
        if not a.getSettingString(key):
            a.setSettingString(key, value)
            changed = True
    return changed


def use_trakt():
    """After Trakt is connected: use it for everything Kozie set up (never overrides other choices)."""
    a = _tmdbh()
    if a is None:
        return
    for cap in CAPABILITIES:
        key = "sync_provider_%s" % cap
        if a.getSettingString(key) in ("", "kodi", "never"):
            a.setSettingString(key, "trakt")


def always_choose_source():
    """Show TMDb Helper's source picker every time (she likes to pick the source herself):
    no automatic provider pick and no default player for movies or episodes."""
    a = _tmdbh()
    if a is None:
        return False
    a.setSettingBool("default_player_provider", False)
    a.setSettingString("default_player_movies", "")
    a.setSettingString("default_player_episodes", "")
    return True


def update_players():
    """TMDb Helper's own 'Update players from URL' (asks for the address of a players pack)."""
    kodi.builtin("RunScript(%s,update_players)" % TMDB_HELPER, wait=True)
