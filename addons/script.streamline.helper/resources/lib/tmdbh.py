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
                     r"|default_player_(provider|movies|episodes)|max_threads|genre_fanart|artwork_quality"
                     r"|artwork_quality_poster|use_online_ratings)$")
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


# Kozie 1.7: TMDb Helper's default picture quality is "Highest" (0): original files, often 4K, for
# backgrounds, landscape cards and logos. Kodi decodes each one and keeps it in memory while it is on
# screen. "Medium" (2) is made for a 1080p TV: backgrounds 1280 wide, cards 780, posters 500, logos 500.
ARTWORK_DEFAULT = 0
ARTWORK_MEDIUM = 2


def artwork_medium():
    """Once: Highest -> Medium picture quality, only if it is still on TMDb Helper's default."""
    a = _tmdbh()
    if a is None:
        return False
    try:
        current = a.getSettingInt("artwork_quality")
    except (RuntimeError, TypeError, ValueError):
        current = ARTWORK_DEFAULT
    if current == ARTWORK_DEFAULT:
        _set(a, "Int", "artwork_quality", ARTWORK_MEDIUM)
    return True


# Kozie 1.7: posters show 217 x 310 on a 1080p screen, so "Low" (342 wide) is still sharp and about half
# the memory of "Medium" (500). -1 is TMDb Helper's "same as the default quality".
POSTER_FOLLOW_DEFAULT = -1
POSTER_LOW = 3


def fewer_lookups():
    """Once, each only if still at TMDb Helper's default: posters Low, and no online ratings lookups
    (OMDb, MDbList, Trakt ratings fetched for every highlighted title; TMDb's own rating stays)."""
    a = _tmdbh()
    if a is None:
        return False
    try:
        poster = a.getSettingInt("artwork_quality_poster")
    except (RuntimeError, TypeError, ValueError):
        poster = POSTER_FOLLOW_DEFAULT
    if poster == POSTER_FOLLOW_DEFAULT:
        _set(a, "Int", "artwork_quality_poster", POSTER_LOW)
    try:
        online = a.getSettingBool("use_online_ratings")
    except (RuntimeError, TypeError, ValueError):
        online = True
    if online:
        _set(a, "Bool", "use_online_ratings", False)
    return True


def restore_default_player():
    """Kozie 1.1-1.2.0 turned TMDb Helper's "Auto-select provider" off so the source list showed
    every time. Jimmy now wants TMDb Helper's default player used when one is set, so turn it
    back on, once, but only if it is still off (Kozie never touches the chosen players)."""
    a = _tmdbh()
    if a is None:
        return False
    if not a.getSettingBool("default_player_provider"):
        _set(a, "Bool", "default_player_provider", True)
    return True


def genre_pictures_off():
    """Kozie draws its own genre tiles, so TMDb Helper's "genre fanart" stays off. (1.3.0 turned it
    on: it looks up films for every genre to pick pictures, which showed a looping 2% progress
    bar.) Turns it off when on; never turns it on."""
    a = _tmdbh()
    if a is None:
        return False
    if a.getSettingBool("genre_fanart"):
        _set(a, "Bool", "genre_fanart", False)
    return True


def has_default_player(kind):
    """True when a default player is chosen for movies ("movie") or shows ("tv")."""
    a = _tmdbh()
    key = {"movie": "default_player_movies", "tv": "default_player_episodes"}.get(kind)
    return bool(a is not None and key and a.getSettingString(key))


PLAYER_FILE = re.compile(r"^[\w.\-]{1,120}\.json$")
PLAYERS = "special://profile/addon_data/%s/players/" % TMDB_HELPER
KODI_TAGS = re.compile(r"\[/?(?:COLOR[^\]]*|B|I|UPPERCASE|LOWERCASE|CAPITALIZE|LIGHT)\]", re.I)


def player_name(value):
    """The name to show for TMDb Helper's stored player ("<file>.json <mode>"): the "name" in
    that player file, or the file's name tidied up. Empty when nothing is stored. Only a plain
    file name inside TMDb Helper's own players folder is ever opened."""
    filename = (value or "").split(" ", 1)[0].strip()
    if not filename:
        return ""
    name = ""
    if PLAYER_FILE.fullmatch(filename):
        try:
            import json
            import xbmcvfs
            with xbmcvfs.File(PLAYERS + filename) as f:
                data = json.loads(f.read() or "{}")
            name = str(data.get("name", "")) if isinstance(data, dict) else ""
        except (ImportError, OSError, ValueError, RuntimeError, TypeError, AttributeError):
            name = ""
    if not name:
        base = filename[:-5] if filename.endswith(".json") else filename
        base = base.split(".")[-1] if base.startswith(("direct.", "play.")) else base
        name = base.replace("_", " ").replace("-", " ").replace(".", " ").strip().title()
    return KODI_TAGS.sub("", name).strip()[:40]


def default_player_name(kind):
    """The default player's name for "movie" or "tv", or "" when she is asked every time."""
    a = _tmdbh()
    key = {"movie": "default_player_movies", "tv": "default_player_episodes"}.get(kind)
    if a is None or not key:
        return ""
    try:
        return player_name(a.getSettingString(key))
    except (RuntimeError, TypeError):
        return ""


def player_count():
    """How many players TMDb Helper has to choose from (its players folder)."""
    try:
        import xbmcvfs
        _dirs, files = xbmcvfs.listdir(PLAYERS)
    except (ImportError, OSError, RuntimeError, TypeError, ValueError):
        return 0
    return len([f for f in files if PLAYER_FILE.fullmatch(f)])


def clear_default_players_using(filenames):
    """Clear TMDb Helper's default movie/episode player when it points at one of these player files
    (TMDb Helper stores "<file>.json <mode>"). Used when Kozie retires files it once installed."""
    a = _tmdbh()
    if a is None:
        return 0
    names = set(filenames)
    cleared = 0
    for key in ("default_player_movies", "default_player_episodes"):
        try:
            value = a.getSettingString(key)
        except (RuntimeError, TypeError):
            continue
        if value and value.split(" ", 1)[0] in names:
            _set(a, "String", key, "")
            cleared += 1
    return cleared


def choose_default_player(kind):
    """Open TMDb Helper's own default-player picker for movies or TV (fixed strings only)."""
    if kind not in ("movie", "tv"):
        return False
    # TMDb Helper's picker runs in the background: wait for it, so nothing opens on top of it.
    kodi.run_and_wait("RunScript(%s,set_defaultplayer=%s)" % (TMDB_HELPER, kind))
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

