# -*- coding: utf-8 -*-
"""Tell her once when a movie on My List becomes ready to watch (Kozie Helper 2.7.0).

The Home row "Now Ready to Watch" (homerows.just_ready_query) lists them; this says so with one
message per film, the first time it shows up there. Never during a video: it waits for the next
check. The films already mentioned are kept in the helper's profile (ready_seen.json, newest
MAX_SEEN)."""
import json
import os
import re

import xbmcaddon
import xbmcvfs

from . import homerows, kodi, traktlists
from .text import t

SEEN = "ready_seen.json"
MAX_SEEN = 300
_KEY = re.compile(r"tmdb_id=(\d+)")


def _seen_path():
    folder = xbmcvfs.translatePath(xbmcaddon.Addon("script.streamline.helper").getAddonInfo("profile"))
    return os.path.join(folder, SEEN)


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [str(x) for x in data][-MAX_SEEN:] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _save(path, seen):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(seen[-MAX_SEEN:], f)
    os.replace(tmp, path)


def films(files):
    """(key, title) for the movies in a GetDirectory answer. The key is TMDb's id when the
    address carries one, else the title."""
    out = []
    for f in files or []:
        if f.get("type") not in ("movie", None) or f.get("filetype") == "directory":
            continue
        title = traktlists._clean_label(str(f.get("title") or f.get("label") or ""))
        if not title:
            continue
        m = _KEY.search(str(f.get("file", "")))
        out.append((m.group(1) if m else title, title))
    return out


def message(new_titles):
    if len(new_titles) == 1:
        return t("ready_one") % new_titles[0]
    return t("ready_many") % len(new_titles)


def check():
    """Look once. True when a message was shown."""
    if not homerows.ready_on() or not homerows._signed_in():
        return False
    if kodi.cond("Player.HasVideo"):
        return False
    path = traktlists.TMDBH + "?" + homerows.just_ready_query(homerows.cutoff()) + "&widget=true"
    try:
        files = kodi.jsonrpc("Files.GetDirectory", {"directory": path, "media": "video",
                                                     "properties": ["title"]}).get("files")
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return False
    found = films(files)
    if not found:
        return False
    where = _seen_path()
    seen = _load(where)
    new = [(k, title) for k, title in found if k not in seen]
    if not new:
        return False
    kodi.notify(message([title for _, title in new]), t("ready_heading"), ms=8000)
    try:
        _save(where, seen + [k for k, _ in new])
    except OSError:
        pass
    return True
