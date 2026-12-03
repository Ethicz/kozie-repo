# -*- coding: utf-8 -*-
"""TMDb Helper settings Kozie fills in, only where they are still empty, so nothing Jimmy set
himself is ever changed. Kozie never reads or writes any account details or tokens: every write
goes through _set(), which only accepts the setting names in ALLOWED."""
import re

import xbmcaddon

from . import kodi

TMDB_HELPER = "plugin.video.themoviedb.helper"
TRAKT_MODULE = "script.module.tmdbhelper.sync.trakt"
CAPABILITIES = ("watched", "watchlist", "collection", "scrobbling")
# Without Trakt: Kodi's own sync covers watched, collection and scrobbling; there is no
# watchlist, so that one is switched off ("never") instead of asking her on every start.
LOCAL = {"watched": "kodi", "collection": "kodi", "scrobbling": "kodi", "watchlist": "never"}

# The only TMDb Helper settings Kozie may change (plan acceptance criterion 6).
ALLOWED = re.compile(r"^(sync_provider_(watched|watchlist|collection|scrobbling)"
                     r"|default_player_(provider|movies|episodes)|max_threads)$")
# Thread limit: TMDb Helper's default 0 means "unlimited". On the Shield, Home starts three
# list calls at once and each one opens a thread per item, which can trip TMDb Helper's
# connection guard and leave every row empty ("No Results"). 10 keeps rows quick and safe.
THREAD_LIMIT = 10


def _tmdbh():
    try:
        return xbmcaddon.Addon(TMDB_HELPER)
    except RuntimeError:
        return None


def _set(a, kind, key, value):
    """The one place Kozie writes a TMDb Helper setting."""
    if not isinstance(key, str) or not ALLOWED.fullmatch(key):
        raise ValueError("Kozie may not change TMDb Helper setting %r" % key)
    getattr(a, "setSetting" + kind)(key, value)


def set_local_defaults():
    """First start: sync providers for the built-in rows (only settings that are still empty)."""
    a = _tmdbh()
    if a is None:
        return False
    changed = False
    for cap, value in LOCAL.items():
        key = "sync_provider_%s" % cap
        if not a.getSettingString(key):
            _set(a, "String", key, value)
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
            _set(a, "String", key, "trakt")


def always_choose_source():
    """Show TMDb Helper's source picker every time (she likes to pick the source herself):
    no automatic provider pick and no default player for movies or episodes."""
    a = _tmdbh()
    if a is None:
        return False
    _set(a, "Bool", "default_player_provider", False)
    _set(a, "String", "default_player_movies", "")
    _set(a, "String", "default_player_episodes", "")
    return True


def set_thread_limit():
    """Once: cap TMDb Helper's thread limit at 10, only while it is still 0 (unlimited) or empty.
    Returns True when the step is finished (changed, or left alone because Jimmy set a value)."""
    a = _tmdbh()
    if a is None:
        return False
    try:
        current = a.getSettingInt("max_threads")
    except (TypeError, ValueError, RuntimeError):
        try:  # an older TMDb Helper, or the value was never written
            raw = a.getSetting("max_threads").strip()
            current = int(raw) if raw else 0
        except (TypeError, ValueError, RuntimeError):
            return False
    if current == 0:
        try:
            _set(a, "Int", "max_threads", THREAD_LIMIT)
        except (TypeError, RuntimeError):
            return False
    return True


def update_players():
    """TMDb Helper's own 'Update players from URL' (asks for the address of a players pack)."""
    kodi.builtin("RunScript(%s,update_players)" % TMDB_HELPER, wait=True)
