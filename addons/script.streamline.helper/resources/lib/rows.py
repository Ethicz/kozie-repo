# -*- coding: utf-8 -*-
"""Edit rows: add, move, rename, restyle and remove the rows on Home, Movies, TV Shows and My List.

Everything here is built from fixed TMDb Helper queries or from list addresses TMDb Helper itself
returns (checked with traktlists.safe_path), so nothing typed in can reach the skin's XML other
than a row title, which goes through traktlists._clean_label.
"""
import hashlib

import xbmcgui

from . import kodi, traktlists
from .text import t

TMDBH = traktlists.TMDBH
ROW_GUID = "guid-kzrow"  # rows added here; not "guid-kozie" (those belong to the Trakt list picker)

PAGES = [  # (string key, row file)
    ("page_home", "skinvariables-shortcut-homewidgets.json"),
    ("page_movies", "skinvariables-shortcut-1101widgets.json"),
    ("page_tv", "skinvariables-shortcut-1102widgets.json"),
    ("page_mylist", "skinvariables-shortcut-1104widgets.json"),
]
STYLES = [  # (string key, widget_style)
    ("style_poster", "Poster"),
    ("style_landscape", "Landscape"),
    ("style_top10", "Ranked"),
]
MOVIE_GENRES = [
    ("Action", 28), ("Adventure", 12), ("Animation", 16), ("Comedy", 35), ("Crime", 80),
    ("Documentary", 99), ("Drama", 18), ("Family", 10751), ("Fantasy", 14), ("History", 36),
    ("Horror", 27), ("Music", 10402), ("Mystery", 9648), ("Romance", 10749),
    ("Science Fiction", 878), ("Thriller", 53), ("War", 10752), ("Western", 37),
]
TV_GENRES = [
    ("Action & Adventure", 10759), ("Animation", 16), ("Comedy", 35), ("Crime", 80),
    ("Documentary", 99), ("Drama", 18), ("Family", 10751), ("Kids", 10762), ("Mystery", 9648),
    ("Reality", 10764), ("Sci-Fi & Fantasy", 10765), ("Soap", 10766), ("Talk", 10767),
    ("War & Politics", 10768), ("Western", 37),
]
POPULAR = [  # (title, query, style)
    ("Top 10 Movies Today", "info=trending_day&tmdb_type=movie", "Ranked"),
    ("Top 10 TV Shows Today", "info=trending_day&tmdb_type=tv", "Ranked"),
    ("Trending Movies", "info=trending_week&tmdb_type=movie", "Landscape"),
    ("Trending TV Shows", "info=trending_week&tmdb_type=tv", "Landscape"),
    ("Popular Movies", "info=popular&tmdb_type=movie", "Poster"),
    ("Popular TV Shows", "info=popular&tmdb_type=tv", "Poster"),
    ("Critically Acclaimed Movies", "info=top_rated&tmdb_type=movie", "Poster"),
    ("Critically Acclaimed TV", "info=top_rated&tmdb_type=tv", "Poster"),
    ("New Episodes", "info=on_the_air&tmdb_type=tv", "Landscape"),
    ("K-Dramas", "info=discover&tmdb_type=tv&with_original_language=ko", "Poster"),
]
GENRE_TILES = {
    "movie": ("Movie Genres", "info=genres&tmdb_type=movie", "Landscape"),
    "tv": ("TV Genres", "info=genres&tmdb_type=tv", "Landscape"),
}


def genre_row(kind, name, genre_id):
    return (name, "info=discover&tmdb_type=%s&with_genres=%d&with_id=True" % (kind, genre_id), "Landscape")


def make_row(label, query_or_path, style):
    """A row dict ready for the skin's row file, or None if anything about it isn't safe."""
    path = query_or_path if query_or_path.startswith(TMDBH) else TMDBH + "?" + query_or_path
    path = traktlists._base(path)
    label = traktlists._clean_label(label)
    if not label or not traktlists.safe_path(path) or style not in [s for _, s in STYLES]:
        return None
    return {"label": label, "icon": "", "path": path + traktlists.RELOAD, "target": "videos",
            "widget_style": style, "guid": ROW_GUID + hashlib.sha1(path.encode("utf-8")).hexdigest()[:8]}


def has_row(rows, row):
    base = traktlists._base(row["path"])
    return any(traktlists._base(str(r.get("path", ""))) == base for r in rows)


def move(rows, i, step):
    j = i + step
    if 0 <= i < len(rows) and 0 <= j < len(rows):
        rows[i], rows[j] = rows[j], rows[i]
        return j
    return i


def rename(rows, i, label):
    label = traktlists._clean_label(label)
    if label and 0 <= i < len(rows):
        rows[i]["label"] = label
        return True
    return False


def restyle(rows, i, style):
    if style in [s for _, s in STYLES] and 0 <= i < len(rows):
        rows[i]["widget_style"] = style
        return True
    return False


def add(rows, row, at_top):
    if row is None or has_row(rows, row):
        return False
    rows.insert(0, row) if at_top else rows.append(row)
    return True


def swap_in_genre_tiles(rows, kind="movie", label=None):
    """Kozie 1.3: an "In Cinemas" / "Coming Soon" row becomes genre tiles (Jimmy's call).
    Returns True when something changed."""
    changed = False
    title, query, style = GENRE_TILES[kind]
    tiles = make_row(label or title, query, style)
    for i, r in enumerate(list(rows)):
        path = str(r.get("path", ""))
        if "info=now_playing" in path or "info=upcoming" in path:
            if has_row(rows, tiles):
                rows.remove(r)
            else:
                rows[rows.index(r)] = tiles
            changed = True
    return changed


# ---- dialogs --------------------------------------------------------------------------------

def _style_name(style):
    for key, s in STYLES:
        if s == (style or "Landscape"):
            return t(key)
    return t("style_landscape")


def _row_label(r):
    return "%s  [%s]" % (r.get("label", "").replace("$LOCALIZE", "").strip() or "?", _style_name(r.get("widget_style")))


def _pick_new_row():
    d = xbmcgui.Dialog()
    sources = [("trakt_mine", t("add_trakt_mine")), ("trakt_liked", t("add_trakt_liked")),
               ("trakt_picks", t("add_trakt_picks")), ("genre_movie", t("add_genre_movie")),
               ("genre_tv", t("add_genre_tv")), ("tiles", t("add_genre_tiles")), ("popular", t("add_popular"))]
    if kodi.cond("PVR.HasTVChannels"):
        sources.append(("live", t("add_live")))
    pick = d.select(t("add_row"), [label for _, label in sources])
    if pick < 0:
        return None
    src = sources[pick][0]
    if src == "live":
        from . import pvrlive
        return pvrlive.live_row()
    options = []
    if src == "trakt_mine":
        options = traktlists._folder("info=trakt_mylists")
    elif src == "trakt_liked":
        options = traktlists._folder("info=trakt_likedlists")
    elif src == "trakt_picks":
        options = [(t(key), q, style) for key, q, style, _ in traktlists.BUILT_IN]
    elif src == "genre_movie":
        options = [genre_row("movie", n, g) for n, g in MOVIE_GENRES]
    elif src == "genre_tv":
        options = [genre_row("tv", n, g) for n, g in TV_GENRES]
    elif src == "tiles":
        options = [GENRE_TILES["movie"], GENRE_TILES["tv"]]
    elif src == "popular":
        options = list(POPULAR)
    if not options:
        d.ok(t("add_row"), t("add_none_trakt") if src.startswith("trakt") else t("lists_none"))
        return None
    pick = d.select(t("add_row"), [o[0] for o in options])
    if pick < 0:
        return None
    return make_row(*options[pick])


def _save(path, rows):
    try:
        traktlists.save_rows(path, rows)
        return True
    except OSError:
        xbmcgui.Dialog().ok(t("edit_rows"), t("rows_not_saved"))
        return False


def edit_page(filename):
    """Returns True when the page's rows were changed (the caller rebuilds once)."""
    d = xbmcgui.Dialog()
    path = traktlists.page_path(filename)
    rows = traktlists._load_rows(path)
    if rows is None:
        d.ok(t("edit_rows"), t("lists_none"))
        return False
    changed, focus = False, 0
    while True:
        labels = [t("add_row_plus")] + [_row_label(r) for r in rows]
        pick = d.select(t("edit_rows"), labels, preselect=focus)
        if pick < 0:
            return changed
        if pick == 0:
            row = _pick_new_row()
            if row is not None:
                where = d.select(t("add_where"), [t("add_top"), t("add_bottom")])
                if where >= 0 and add(rows, row, where == 0):
                    changed = _save(path, rows) or changed
                    focus = 1 if where == 0 else len(rows)
                elif where >= 0:
                    kodi.notify(t("add_already"))
            continue
        i = pick - 1
        focus = pick
        acts = [("up", t("row_up")), ("down", t("row_down")), ("rename", t("row_rename")),
                ("look", t("row_look")), ("remove", t("row_remove"))]
        a = d.select(rows[i].get("label", ""), [label for _, label in acts])
        if a < 0:
            continue
        act = acts[a][0]
        if act in ("up", "down"):
            focus = move(rows, i, -1 if act == "up" else 1) + 1
        elif act == "rename":
            new = d.input(t("row_rename"), rows[i].get("label", ""))
            if not rename(rows, i, new):
                continue
        elif act == "look":
            s = d.select(t("row_look"), [t(key) for key, _ in STYLES])
            if s < 0 or not restyle(rows, i, STYLES[s][1]):
                continue
        elif act == "remove":
            if not d.yesno(t("row_remove"), t("row_remove_q") % rows[i].get("label", "")):
                continue
            rows.pop(i)
            focus = min(pick, len(rows))
        changed = _save(path, rows) or changed


def run():
    d = xbmcgui.Dialog()
    changed = False
    while True:
        pick = d.select(t("edit_rows"), [t(key) for key, _ in PAGES])
        if pick < 0:
            break
        changed = edit_page(PAGES[pick][1]) or changed
    if changed:
        traktlists.rebuild()
        kodi.notify(t("rows_saved"))
    return changed


def genre_tiles_once():
    """Kozie 1.3, once per install: In Cinemas / Coming Soon rows on Home and Movies become movie
    genre tiles. Returns True when finished (whether or not anything changed)."""
    changed, found = False, False
    for key, filename in PAGES[:2]:
        path = traktlists.page_path(filename)
        rows = traktlists._load_rows(path)
        if rows is None:
            continue
        found = True
        label = "Genres" if key == "page_movies" else None  # on the Movies page "Genres" is enough
        if swap_in_genre_tiles(rows, "movie", label):
            traktlists.save_rows(path, rows)
            changed = True
    if changed:
        traktlists.rebuild()
    return found  # no row files yet (first start): try again next time
