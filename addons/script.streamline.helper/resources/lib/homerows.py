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
import datetime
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
        ("New to Watch at Home", "NEW_AT_HOME", "Poster"),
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


# Movies she can watch now (Jimmy, 6 Dec 2026: she adds films that are still in theaters or not
# out yet, then forgets they aren't available). Kozie Settings > Home rows > Only movies you can
# watch now, on by default. Row files are never changed; the rows are swapped as they're published.
#   - Browse rows ask TMDb for films whose US digital, disc or TV release has happened (TMDb
#     Helper's discover adds her region itself; sending region=US as well empties the list).
#     This also keeps films made for streaming, which a premiere date rule would hide.
#   - "In Cinemas" becomes "New to Watch at Home"; "Coming Soon" is left out.
#   - A Trakt list can't be asked that, so the My List movies row keeps films that premiered more
#     than READY_DAYS ago (most reach rental and streaming 17 to 45 days after theaters), and the
#     rest wait in "Coming Soon on My List". The date is written in, not TMDb Helper's $DAYS[]
#     (its Trakt lists compare that as text), so the service publishes again when the day changes.
READY_SETTING = "movies_ready_only"
READY_DAYS = 45
_AT_HOME = "info=discover&tmdb_type=movie&with_release_type=4+%2F+5+%2F+6&release_date.lte=t"
READY_SWAPS = {  # TMDb Helper query -> the same idea, limited to films out at home
    "info=trending_week&tmdb_type=movie": _AT_HOME + "&release_date.gte=t-365&sort_by=popularity.desc",
    "info=trending_day&tmdb_type=movie": _AT_HOME + "&release_date.gte=t-90&sort_by=popularity.desc",
    "info=popular&tmdb_type=movie": _AT_HOME + "&sort_by=popularity.desc&vote_count.gte=200",
}
WATCHLIST_MOVIES = "info=sync_watchlist&tmdb_type=movie"
NEW_AT_HOME = ("info=discover&tmdb_type=movie&with_release_type=4+%2F+5"
               "&release_date.gte=t-60&release_date.lte=t&sort_by=popularity.desc")
COMING_LABEL = "Coming Soon on My List"
# Home: movies from My List that became ready in the last JUST_READY_DAYS (signed in to Trakt),
# after Continue Watching (and On now). readynotice.py also says so once per film.
JUST_READY_DAYS = 14
JUST_READY_LABEL = "Now Ready to Watch"


def ready_on():
    try:
        import xbmcaddon
        return xbmcaddon.Addon("script.streamline.helper").getSettingBool(READY_SETTING)
    except (RuntimeError, TypeError):
        return True


def cutoff(today=None):
    today = today or datetime.date.today()
    return (today - datetime.timedelta(days=READY_DAYS)).isoformat()


def just_ready_query(day):
    """My List movies that premiered between JUST_READY_DAYS before the cutoff and the cutoff."""
    early = (datetime.date.fromisoformat(day) - datetime.timedelta(days=JUST_READY_DAYS)).isoformat()
    return (WATCHLIST_MOVIES + "&filter_key=premiered&filter_value=%s&filter_operator=lt"
            "&exclude_key=premiered&exclude_value=%s&exclude_operator=lt" % (day, early))


def _signed_in():
    try:
        from . import trakt
        return trakt.connected()
    except (ImportError, RuntimeError, ValueError, TypeError):
        return False


def _query(row):
    base = traktlists._base(str(row.get("path", "")))
    return base.split("?", 1)[1] if base.startswith(traktlists.TMDBH + "?") else ""


def _with(row, path, label=None):
    out = dict(row)
    out["path"] = path + traktlists.RELOAD
    if label:
        out["label"] = label
    return out


def ready_only(rows, page, day, signed_in=False):
    """The rows as they reach the skin while "Only movies you can watch now" is on (day: the
    cutoff date, cutoff()). Row files are never changed, so turning it off brings back what was
    there."""
    out, coming = [], None
    for row in rows or []:
        q = _query(row)
        if q == "info=now_playing&tmdb_type=movie":
            out.append(_with(row, traktlists.TMDBH + "?" + NEW_AT_HOME, "New to Watch at Home"))
        elif q == "info=upcoming&tmdb_type=movie":
            continue
        elif q in READY_SWAPS:
            out.append(_with(row, traktlists.TMDBH + "?" + READY_SWAPS[q]))
        elif q == WATCHLIST_MOVIES:
            out.append(_with(row, traktlists.TMDBH + "?" + q +
                             "&filter_key=premiered&filter_value=%s&filter_operator=lt" % day))
            if page == "MyList" and coming is None:
                coming = _with(row, traktlists.TMDBH + "?" + q +
                               "&exclude_key=premiered&exclude_value=%s&exclude_operator=lt" % day,
                               COMING_LABEL)
        else:
            out.append(row)
    if coming is not None:
        out.append(coming)
    if page == "Home" and signed_in and out:
        at = 2 if len(out) > 1 and _base_of(out[1]) == LIVE_PATH else 1
        out.insert(at, {"label": JUST_READY_LABEL, "widget_style": "Poster",
                        "path": traktlists.TMDBH + "?" + just_ready_query(day) + traktlists.RELOAD})
    return out


def _base_of(row):
    return traktlists._base(str(row.get("path", "")))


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


# Rows that change when something is watched (Continue Watching, My List, Next Up, lists, other
# add-ons and Kodi's library) take TMDb Helper's reload signal; these don't, so they keep what
# they loaded instead of fetching again on every page after each video (service.py, make_slots).
PUBLIC_INFOS = frozenset((
    "trending_day", "trending_week", "popular", "top_rated", "upcoming", "now_playing",
    "airing_today", "on_the_air", "discover", "genres", "collection", "revenue_movies",
    "most_voted", "trakt_trending", "trakt_popular", "trakt_anticipated", "trakt_boxoffice",
    "trakt_mostplayed", "trakt_mostwatched",
))


def personal(base):
    """True for an address whose content follows what's been watched (see PUBLIC_INFOS)."""
    if base == LIVE_PATH:
        return False
    if not base.startswith(traktlists.TMDBH + "?"):
        return True
    from urllib.parse import parse_qsl
    return dict(parse_qsl(base.split("?", 1)[1])).get("info", "") not in PUBLIC_INFOS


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
        out.append(("%d.Personal" % n, "true" if personal(base) else ""))
    for m in range(n + 1, SLOTS + 1):
        out.append(("%d.Label" % m, ""))
        out.extend(("%d.%s" % (m, s), "") for s in SHAPES)
        out.append(("%d.Plays" % m, ""))
        out.append(("%d.Personal" % m, ""))
    return out


PAGE_NAMES = ("Home", "Movies", "TV", "MyList")
FIRST_ROW_ID = 5101   # each page's row n, shape k is list 5101 + 3(n-1) + k (Includes_Slots.xml)


def pass_reload(value):
    """TMDb Helper's reload signal changed (after a video): hand it to the personal rows only
    (Window(Home).Property(Kozie.Reload.<page>.<n>), read by Includes_Slots.xml)."""
    import xbmcgui
    home = xbmcgui.Window(10000)
    for page in PAGE_NAMES:
        for n in range(1, SLOTS + 1):
            if kodi.get_skin_string("Kozie.%s.%d.Personal" % (page, n)) == "true":
                home.setProperty("Kozie.Reload.%s.%d" % (page, n), value or "")


_WINDOW_PAGE = (("home", "Home"), ("1101", "Movies"), ("1102", "TV"), ("1104", "MyList"))


def _open_page():
    for window, page in _WINDOW_PAGE:
        if kodi.cond("Window.IsActive(%s)" % window):
            return page
    return ""


def empty_rows(updating_counts=True):
    """The open page's public rows (not personal) that have an address but nothing in them
    (ids of their lists). updating_counts=False leaves out lists still loading."""
    page = _open_page()
    out = []
    if not page:
        return out
    for n in range(1, SLOTS + 1):
        for k, shape in enumerate(SHAPES):
            if not kodi.get_skin_string("Kozie.%s.%d.%s" % (page, n, shape)):
                continue
            if kodi.get_skin_string("Kozie.%s.%d.%s" % (page, n, shape)) == LIVE_PATH:
                continue
            # A personal row can be empty for real (nothing in Continue Watching, nothing newly
            # ready); only a public row (Trending...) being empty means something failed.
            if kodi.get_skin_string("Kozie.%s.%d.Personal" % (page, n)) == "true":
                continue
            cid = FIRST_ROW_ID + (n - 1) * len(SHAPES) + k
            if kodi.cond("Integer.IsEqual(Container(%d).NumItems,0)" % cid) and \
                    (updating_counts or not kodi.cond("Container(%d).IsUpdating" % cid)):
                out.append(cid)
    return out


def retry_empty():
    """A few seconds after settle found an empty row: if one is still empty and done loading,
    every row asks once more (Kozie.Rows.Retry), kept on screen long enough to load (Wake)."""
    if not empty_rows(updating_counts=False):
        return False
    kodi.builtin("SetProperty(Kozie.Rows.Retry,%s,Home)" % datetime.datetime.now().strftime("%H%M%S"))
    kodi.builtin("SetProperty(Kozie.Rows.Wake,1,Home)")
    kodi.builtin("AlarmClock(KozieRowsWake,ClearProperty(Kozie.Rows.Wake,home),00:15,silent)")
    return True


def default_rows(page):
    from . import rows as rowtools  # rows.py imports traktlists; keep this module light
    made = [rowtools.make_row(label, NEW_AT_HOME if query == "NEW_AT_HOME" else query, style)
            for label, query, style in DEFAULTS[page]]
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


def without_own_lists(rows):
    """Rows minus anyone's own Trakt lists (they belong to whoever made them)."""
    return [r for r in rows or [] if "info=trakt_userlist" not in str(r.get("path", ""))]


def new_person():
    """A new profile set up from the main one (Kozie Backup): the main profile's own Trakt lists
    leave every page, and My List fills in this person's own lists after they sign in."""
    folder = xbmcvfs.translatePath(traktlists.NODES)
    for _, filename in PAGES:
        path = os.path.join(folder, filename)
        rows = traktlists._load_rows(path)
        kept = without_own_lists(rows)
        if len(kept) != len(rows):
            try:
                traktlists.save_rows(path, kept)
            except OSError:
                pass
    try:
        import xbmcaddon
        me = xbmcaddon.Addon("script.streamline.helper")
        me.setSettingBool("mylist_seeded", False)
        me.setSettingBool("mylist_chosen", False)
    except RuntimeError:
        pass
    publish_all(force=True)
    return True


NEW_PERSON_NOTE = "special://profile/addon_data/script.streamline.helper/kozie-new-person"


def new_person_once():
    note = xbmcvfs.translatePath(NEW_PERSON_NOTE)
    if not os.path.exists(note):
        return False
    try:
        os.remove(note)
    except OSError:
        return False
    return new_person()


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
    ready, day = ready_on(), cutoff()
    signed_in = ready and _signed_in()
    for page, filename in PAGES:
        rows = _load(filename)
        if ready:
            rows = ready_only(rows, page, day, signed_in)
        for suffix, value in slots(rows):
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
    if empty_rows() and not kodi.cond("String.IsEqual(Window(Home).Property(Kozie.Rows.RetryAsked),%s)" % _open_page()):
        kodi.builtin("SetProperty(Kozie.Rows.RetryAsked,%s,Home)" % _open_page())
        kodi.builtin("AlarmClock(KozieRowsRetry,RunScript(script.streamline.helper,action=retryempty),00:07,silent)")
    if kodi.cond("ControlGroup(5000).HasFocus") or (kodi.cond("Control.HasFocus(9000)") and kodi.cond("System.IdleTime(2)")):
        kodi.builtin("SetFocus(5000)")
        return True
    return False
