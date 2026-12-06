# -*- coding: utf-8 -*-
"""Kozie's rows on Home, Movies, TV Shows and My List, handed to the skin.

The rows live in the row files Kozie has always kept (traktlists.NODES: one JSON list per page).
On the update to Kozie 2 every page starts from Kozie 2's own rows once (start_fresh); rows and
Trakt lists are added again in Kozie Settings or the setup wizard. Rows are edited there (rows.py, traktlists.py, rowcopy.py) and after
every change publish_all() hands them to the skin as skin strings, per page and row number:

    Kozie.<Page>.<n>.Label                     the heading
    Kozie.<Page>.<n>.Poster / .Wide / .Tile    the TMDb Helper address, in the one string for the
                                               row's card shape; the others are emptied
    Kozie.<Page>.<n>.Plays                     "true" when OK on a card plays it

The skin (Includes_Slots.xml, next/tools/make_slots.py) has SLOTS rows per page. Only TMDb Helper
addresses that traktlists.safe_path accepts are published; labels go through its cleaner.
A fresh install has no row files yet: ensure_files() writes Kozie's default rows first.
"""
import json
import os

import xbmcvfs

from . import kodi, traktlists

SLOTS = 12
PAGES = (  # (skin name, row file)
    ("Home", "skinvariables-shortcut-homewidgets.json"),
    ("Movies", "skinvariables-shortcut-1101widgets.json"),
    ("TV", "skinvariables-shortcut-1102widgets.json"),
    ("MyList", "skinvariables-shortcut-1104widgets.json"),
)
SHAPES = ("Poster", "Wide", "Tile")
PLAYS = ("sync_currentlywatching", "sync_nextepisodes", "sync_upnext", "trakt_upnext")

# Kozie's rows on a fresh install: (label, TMDb Helper query, widget style).
DEFAULTS = {
    "Home": [
        ("Continue Watching", "info=sync_currentlywatching&tmdb_type=both", "Landscape"),
        ("Top 10 TV Shows Today", "info=trending_day&tmdb_type=tv", "Ranked"),
        ("Trending Now", "info=trending_week&tmdb_type=movie", "Poster"),
        ("Top 10 Movies Today", "info=trending_day&tmdb_type=movie", "Ranked"),
        ("New Episodes", "info=on_the_air&tmdb_type=tv", "Poster"),
        ("K-Dramas", "info=discover&tmdb_type=tv&with_original_language=ko", "Poster"),
        ("Movie Genres", "info=genres&tmdb_type=movie", "Landscape"),
    ],
    "Movies": [
        ("Trending Now", "info=trending_week&tmdb_type=movie", "Poster"),
        ("Popular Movies", "info=popular&tmdb_type=movie", "Poster"),
        ("In Cinemas", "info=now_playing&tmdb_type=movie", "Poster"),
        ("Coming Soon", "info=upcoming&tmdb_type=movie", "Poster"),
        ("Critically Acclaimed", "info=top_rated&tmdb_type=movie", "Poster"),
        ("Genres", "info=genres&tmdb_type=movie", "Landscape"),
    ],
    "TV": [
        ("Trending Now", "info=trending_week&tmdb_type=tv", "Poster"),
        ("Popular on TV", "info=popular&tmdb_type=tv", "Poster"),
        ("Airing Today", "info=airing_today&tmdb_type=tv", "Poster"),
        ("New Episodes", "info=on_the_air&tmdb_type=tv", "Poster"),
        ("Critically Acclaimed TV", "info=top_rated&tmdb_type=tv", "Poster"),
        ("Genres", "info=genres&tmdb_type=tv", "Landscape"),
    ],
    # My List: the Trakt watchlist split in two; her own Trakt lists join on first sign-in
    # (mylists.seed_once).
    "MyList": [
        ("Movies on My List", "info=sync_watchlist&tmdb_type=movie", "Poster"),
        ("Shows on My List", "info=sync_watchlist&tmdb_type=tv", "Poster"),
    ],
}


LIVE_PATH = "pvr://channels/tv/*"   # pvrlive.LIVE_PATH (kept here so this module stays light)


def shape_of(row):
    """Which card a row uses: genre tiles, wide pictures (Landscape rows), or posters."""
    path = str(row.get("path", ""))
    if "info=genres" in path:
        return "Tile"
    return "Wide" if row.get("widget_style") == "Landscape" else "Poster"


def plays(row):
    path = str(row.get("path", ""))
    return any("info=%s" % name in path for name in PLAYS)


def slots(rows):
    """Rows -> the skin strings for one page: [(name suffix, value)], SLOTS rows long, unused
    rows emptied. Rows that aren't TMDb Helper addresses (old Kodi library rows) are skipped."""
    out, n = [], 0
    for row in rows or []:
        base = traktlists._base(str(row.get("path", "")))
        label = traktlists._clean_label(str(row.get("label", "")))
        live = base == LIVE_PATH   # Live TV's "On now" row: Kodi's own address (pvrlive.py)
        if n >= SLOTS or not label or not (live or traktlists.safe_path(base)):
            continue
        n += 1
        shape = shape_of(row)
        out.append(("%d.Label" % n, label))
        for s in SHAPES:
            out.append(("%d.%s" % (n, s), base if s == shape else ""))
        out.append(("%d.Plays" % n, "true" if (plays(row) or live) and shape == "Wide" else ""))
    for m in range(n + 1, SLOTS + 1):
        out.append(("%d.Label" % m, ""))
        out.extend(("%d.%s" % (m, s), "") for s in SHAPES)
        out.append(("%d.Plays" % m, ""))
    return out


def default_rows(page):
    from . import rows as rowtools  # rows.py imports traktlists; keep this module light
    made = [rowtools.make_row(label, query, style) for label, query, style in DEFAULTS[page]]
    return [r for r in made if r]


def ensure_files():
    """Write Kozie's default rows for any page that has no row file yet (a fresh install)."""
    folder = xbmcvfs.translatePath(traktlists.NODES)
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return False
    for page, filename in PAGES:
        path = os.path.join(folder, filename)
        if not os.path.exists(path):
            try:
                traktlists.save_rows(path, default_rows(page))
            except OSError:
                return False
    return True


def load_defaults():
    """Kozie Settings > Home rows > Load default rows: every page back to Kozie's own rows (Live
    TV's "On now" second on Home when there are channels; her own Trakt lists rejoin My List on
    the next fill), every skin string set again. The old files are kept beside them (.before).
    True when done."""
    from . import pvrlive
    folder = xbmcvfs.translatePath(traktlists.NODES)
    try:
        os.makedirs(folder, exist_ok=True)
        for page, filename in PAGES:
            path = os.path.join(folder, filename)
            if os.path.exists(path):
                os.replace(path, path + ".before")
            rows = default_rows(page)
            if page == "Home" and kodi.cond("PVR.HasTVChannels"):
                rows, _ = pvrlive.with_live_row(rows)
            traktlists.save_rows(path, rows)
    except OSError:
        return False
    try:
        import xbmcaddon
        xbmcaddon.Addon("script.streamline.helper").setSettingBool("mylist_seeded", False)
    except RuntimeError:
        pass
    publish_all(force=True)
    return True


def start_fresh():
    """Once, on the update to Kozie 2: every page gets Kozie 2's rows (Jimmy, 4 Dec 2026: custom
    rows are few and get added again by hand). The old files are kept beside them (.kozie1)."""
    folder = xbmcvfs.translatePath(traktlists.NODES)
    try:
        os.makedirs(folder, exist_ok=True)
        for page, filename in PAGES:
            path = os.path.join(folder, filename)
            if os.path.exists(path):
                os.replace(path, path + ".kozie1")
            traktlists.save_rows(path, default_rows(page))
    except OSError:
        return False
    return True


def _load(filename):
    try:
        with open(traktlists.page_path(filename), "r", encoding="utf-8") as f:
            data = json.load(f)
        return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


WAKE = "Kozie.Rows.Wake"  # Home window property; see publish_all
WAKE_FOR = "00:10"


def publish_all(force=False):
    """Hand every page's rows to the skin (only the strings that changed are set, or all of them
    with force). Returns True when anything changed.

    Kodi only re-reads a list's address while the list is on screen, and a row hides itself
    while it has nothing in it, so a row that just got its address would never load. While
    Kozie.Rows.Wake is set, every row with an address shows (Kozie.Slot), loads, and hides again
    if it came back empty; it clears itself after WAKE_FOR."""
    ensure_files()
    changed = False
    for page, filename in PAGES:
        for suffix, value in slots(_load(filename)):
            changed = kodi.set_skin_string("Kozie.%s.%s" % (page, suffix), value, force) or changed
    if changed:
        kodi.builtin("SetProperty(%s,1,home)" % WAKE)
        kodi.builtin("CancelAlarm(KozieRowsWake,true)")
        kodi.builtin("AlarmClock(KozieRowsWake,ClearProperty(%s,home),%s,silent)" % (WAKE, WAKE_FOR))
    return changed


ROW_PAGES = "Window.IsActive(home) | Window.IsActive(1101) | Window.IsActive(1102) | Window.IsActive(1104)"


def settle():
    """Home, Movies and TV Shows, a moment after opening (Kozie.Page.Open) or after Try again:
    put the page's focus where it belongs once the rows have arrived.

    A row above the focused one can still be loading when the page opens and then turn out
    empty and hide, which leaves the column scrolled past the row that has focus; focusing the
    column again brings it back into view. And when no row was ready as the page opened, focus
    stayed on the menu: it moves to the rows, but only if nobody has pressed anything since, so
    it never takes the menu away from someone using it. Returns True when it moved focus."""
    if not kodi.cond(ROW_PAGES) or kodi.cond("System.HasActiveModalDialog | System.HasVisibleModalDialog"):
        return False
    if kodi.cond("ControlGroup(5000).HasFocus") or (kodi.cond("Control.HasFocus(9000)") and kodi.cond("System.IdleTime(2)")):
        kodi.builtin("SetFocus(5000)")
        return True
    return False
