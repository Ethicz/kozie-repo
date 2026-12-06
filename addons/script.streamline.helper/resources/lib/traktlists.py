# -*- coding: utf-8 -*-
"""Choose your Trakt lists: the one setup step Kozie leaves to her.

She ticks the Trakt lists she wants; each becomes a row on Home, right after Continue Watching.
Rows are written into Kozie's home row file (the same JSON Kozie 1.x kept), and homerows.py hands
them to the skin; they can be moved or removed later in Kozie Settings > Home rows. Only list names and TMDb Helper
list addresses are used; Kozie never sees Trakt account details.
"""
import hashlib
import json
import os
import re

import xbmcgui
import xbmcvfs

from . import kodi
from .text import t

TMDBH = "plugin://plugin.video.themoviedb.helper/"
RELOAD = "&reload=$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]&widget=true"
NODES = "special://profile/addon_data/script.skinvariables/nodes/skin.streamline/"
HOME_FILE = "skinvariables-shortcut-homewidgets.json"
# Kozie 1.2 puts its new preset rows on existing installs once (skinvariables-startup.json). Just
# before, the skin copies the old row files here so her Trakt rows can be put back afterwards.
BACKUP = "special://profile/addon_data/script.skinvariables/nodes/skin.streamline.kozie11/"
GUID = "guid-kozie"            # rows made here: guid-kozie<hash>
_SAFE = re.compile(r"^plugin://plugin\.video\.themoviedb\.helper/\?[A-Za-z0-9_\-.=&%+]*$")

BUILT_IN = [  # (string key, TMDb Helper query, widget style, ticked the first time)
    ("l_continue", "info=sync_currentlywatching&tmdb_type=both", "Landscape", True),
    ("l_mylist", "info=sync_watchlist&tmdb_type=both", "Poster", True),
    ("l_because", "info=sync_becauseyouwatched&tmdb_type=movie", "Landscape", True),
    ("l_next", "info=sync_nextepisodes&tmdb_type=tv", "Landscape", False),
    ("l_watch_movies", "info=sync_watchlist&tmdb_type=movie", "Poster", False),
    ("l_watch_tv", "info=sync_watchlist&tmdb_type=tv", "Poster", False),
    ("l_history", "info=sync_history&tmdb_type=both", "Landscape", False),
]
# tmdb_type=both: TMDb Helper's Trakt module (1.3.x) needs it for these folders, as its own menus
# send it; without it the folder fails ("get_items() missing ... 'tmdb_type'") and no list shows.
MY_LISTS = "info=trakt_mylists&tmdb_type=both"
LIKED_LISTS = "info=trakt_likedlists&tmdb_type=both"
LIST_FOLDERS = [MY_LISTS, LIKED_LISTS]


def safe_path(path):
    return bool(path) and len(path) <= 600 and _SAFE.fullmatch(path) is not None


def _base(path):
    """The list address without Kozie's reload/widget suffix (used for matching)."""
    return path.split("&reload=")[0].replace("&widget=true", "")


def _guid(base):
    return GUID + hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]


_TAGS = re.compile(r"\[/?[A-Za-z]+[^\]]*\]")          # Kodi formatting such as [B] or [COLOR red]
_INFOLABEL = re.compile(r"\$[A-Za-z]+\[[^\]]*\]?")      # $INFO[...], $VAR[...], $LOCALIZE[...]
_UNSAFE = re.compile(r"[\x00-\x1f\x7f<>{}\[\]$]")         # XML/template breakers, plus any leftover $ [ ]


def _clean_label(label):
    """Plain text for a row title. The title ends up in skin XML that script.skinvariables
    generates; it escapes only "&", so "<" or ">" in a Trakt list name would break every row
    (all rows show "No Results"). "{" and "}" are template markers there. "&" stays (escaped)."""
    label = label or ""
    for _ in range(20):  # repeat: removing one code can join the pieces of another
        before = label
        label = _TAGS.sub("", _INFOLABEL.sub("", label))
        if label == before:
            break
    label = _UNSAFE.sub("", label)  # whatever is left can't form $INFO[...] or [B] any more
    return " ".join(label.split())[:80]


def _folder(query):
    try:
        files = kodi.jsonrpc("Files.GetDirectory", {"directory": TMDBH + "?" + query, "media": "files"}).get("files") or []
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return []
    out = []
    for f in files:
        path, label = f.get("file", ""), _clean_label(f.get("label"))
        if label and safe_path(path) and "info=trakt_userlist" in path:
            out.append((label, _base(path), "Poster"))
    return out


def available():
    lists = [(t(key), TMDBH + "?" + q, style) for key, q, style, _ in BUILT_IN]
    for q in LIST_FOLDERS:
        lists += _folder(q)
    seen, out = set(), []
    for label, path, style in lists:
        if path not in seen:
            seen.add(path)
            out.append((label, path, style))
    return out


def page_path(filename):
    """Row file for one page (homewidgets, 1101widgets, 1102widgets) in the skin's nodes folder."""
    return os.path.join(xbmcvfs.translatePath(NODES), filename)


def _home_path():
    return page_path(HOME_FILE)


def _load_rows(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # rows that aren't objects are broken entries: drop them rather than crash later
        return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else None
    except (OSError, ValueError, RecursionError):
        return None


def load_home():
    return _load_rows(_home_path())


def _backup_path():
    return os.path.join(xbmcvfs.translatePath(BACKUP), HOME_FILE)


def load_backup():
    """Home rows as they were before Kozie 1.2 put its new preset on (None if there is no copy).

    The skin's one-time migration copies the old row files here, puts the 1.2 preset on, then runs
    RunScript(script.streamline.helper,action=traktlists_reapply). The helper service's
    remember_once() can run after the preset copy and find no Trakt rows, so reapply() should use
    rowcopy.remembered() or, failing that, rowcopy.from_home(load_backup()). Only Kozie's own Trakt
    rows in it are ever used (rowcopy.from_home checks every one)."""
    return _load_rows(_backup_path())


def save_home(rows):
    save_rows(_home_path(), rows)


def save_rows(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=4, ensure_ascii=False)
    os.replace(tmp, path)


def apply(rows, chosen):
    """Return Home rows with Kozie's Trakt rows replaced by the chosen lists (label, path, style).
    Continue Watching goes first, the rest after the first preset row. Every other row is kept as
    it was; a chosen list that is already a preset row is not added twice."""
    keep = [r for r in rows if not str(r.get("guid", "")).startswith(GUID)]
    # A list Home already has as a preset row (Continue Watching) isn't added a second time.
    have = {_base(str(r.get("path", ""))) for r in keep}
    new = [{"label": _clean_label(label), "icon": "", "path": path + RELOAD, "target": "videos",
            "widget_style": style, "guid": _guid(path)}
           for label, path, style in chosen if safe_path(path) and path not in have and _clean_label(label)]
    first = [r for r in new if "info=sync_currentlywatching" in r["path"]]
    rest = [r for r in new if r not in first]
    at = 1 if keep else 0
    return first + keep[:at] + rest + keep[at:]


def rebuild():
    """Hand the edited rows to the skin (Kozie 2: skin strings, homerows.py)."""
    from . import homerows
    homerows.publish_all()


def choose():
    rows = load_home()
    if rows is None:
        xbmcgui.Dialog().ok(t("lists_title"), t("lists_none"))
        return False
    lists = available()
    current = {_base(r.get("path", "")) for r in rows if str(r.get("guid", "")).startswith(GUID)}
    if not current:  # first time: Continue Watching, My List and Because You Watched ticked
        current = {TMDBH + "?" + q for _, q, _, first in BUILT_IN if first}
    pre = [i for i, (_, path, _) in enumerate(lists) if path in current]
    picked = xbmcgui.Dialog().multiselect(t("lists_title"), [label for label, _, _ in lists], preselect=pre)
    if picked is None:
        return False
    save_home(apply(rows, [lists[i] for i in picked]))
    rebuild()
    kodi.notify(t("lists_saved"))
    return True
