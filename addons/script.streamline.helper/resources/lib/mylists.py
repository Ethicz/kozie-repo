# -*- coding: utf-8 -*-
"""My List as rows: the Trakt watchlist split into movies and shows, then her own Trakt lists.

The page is the skin's Custom_1104_MyList.xml; its rows live in their own row file (MYLIST_FILE)
and homerows.publish_all() hands them to the skin like the other pages. Kozie Settings > Rows >
My List rows (choose) ticks which rows show; Edit rows can rename and reorder them.

The first time she opens My List signed in (seed_once), every one of her own Trakt lists is added
after the two watchlist rows, so the page starts full. Lists come from TMDb Helper's own folder of
her lists (traktlists._folder), so only addresses TMDb Helper made are ever used; liked lists are
left out on purpose.
"""
import xbmcgui

from . import kodi, traktlists
from .text import t, addon

MYLIST_FILE = "skinvariables-shortcut-1104widgets.json"
OWN_LISTS = "info=trakt_mylists"
WATCHLIST = (  # (string key, TMDb Helper query): always offered, first on the page
    ("ml_movies", "info=sync_watchlist&tmdb_type=movie"),
    ("ml_shows", "info=sync_watchlist&tmdb_type=tv"),
)
SEEDED = "mylist_seeded"


def watchlist_rows():
    """The two watchlist rows as (label, address, style)."""
    return [(t(key), traktlists.TMDBH + "?" + q, "Poster") for key, q in WATCHLIST]


def own_lists():
    """Her own Trakt lists from TMDb Helper, as (label, address, style). Empty when signed out
    or when TMDb Helper can't be asked."""
    return traktlists._folder(OWN_LISTS)


def options():
    """Everything the chooser offers: the watchlist rows, then her own lists (no repeats)."""
    seen, out = set(), []
    for label, path, style in watchlist_rows() + own_lists():
        if path not in seen:
            seen.add(path)
            out.append((label, path, style))
    return out


def _path():
    return traktlists.page_path(MYLIST_FILE)


def load():
    return traktlists._load_rows(_path()) or []


def save(rows):
    traktlists.save_rows(_path(), rows)


def _row(label, path, style):
    from . import rows as rowtools  # rows.py imports traktlists; keep this module light
    return rowtools.make_row(label, path, style)


def bases(rows):
    return [traktlists._base(str(r.get("path", ""))) for r in rows]


def apply(rows, offered, chosen):
    """My List's rows after the chooser. offered: what the chooser listed; chosen: the ticked
    ones (both as (label, address, style)). Rows she ticked that are already there keep their
    place (and any name she gave them); rows she unticked go; newly ticked rows join at the end in
    the chooser's order. Rows that weren't offered (added by hand in Edit rows) stay."""
    offered_paths = {path for _, path, _ in offered}
    chosen_paths = {path for _, path, _ in chosen}
    kept = [r for r in rows
            if traktlists._base(str(r.get("path", ""))) not in offered_paths
            or traktlists._base(str(r.get("path", ""))) in chosen_paths]
    have = set(bases(kept))
    for label, path, style in chosen:
        if path not in have:
            row = _row(label, path, style)
            if row:
                kept.append(row)
                have.add(path)
    return kept


def with_own_lists(rows, lists):
    """rows plus every list in lists that isn't on the page yet (the first fill)."""
    return apply(rows, [], lists)


def seed_once():
    """The first time she is signed in: add all her own Trakt lists after the watchlist rows.
    Returns True when it ran (whether or not she has lists)."""
    a = addon()
    if a.getSettingBool(SEEDED):
        return False
    from . import trakt
    if not trakt.connected():
        return False
    rows = load() or [r for r in (_row(*w) for w in watchlist_rows()) if r]
    lists = own_lists()
    save(with_own_lists(rows, lists))
    a.setSettingBool(SEEDED, True)
    traktlists.rebuild()
    return True


def count_label():
    n = len(load())
    if n == 0:
        return t("ml_none")
    return t("ml_one_row") if n == 1 else t("ml_rows") % n


def choose():
    """Kozie Settings > My List rows: tick which rows show on My List."""
    offered = options()
    rows = load()
    current = set(bases(rows))
    pre = [i for i, (_, path, _) in enumerate(offered) if path in current]
    picked = xbmcgui.Dialog().multiselect(t("ml_title"), [label for label, _, _ in offered], preselect=pre)
    if picked is None:
        return False
    save(apply(rows, offered, [offered[i] for i in picked]))
    addon().setSettingBool(SEEDED, True)  # her choice stands; no first fill on top of it
    traktlists.rebuild()
    kodi.notify(t("ml_saved"))
    return True
