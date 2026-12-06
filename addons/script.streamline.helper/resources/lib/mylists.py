# -*- coding: utf-8 -*-
"""My List as rows: the Trakt watchlist split into movies and shows, then her own Trakt lists.

The page is the skin's Custom_1104_MyList.xml; its rows live in their own row file (MYLIST_FILE)
and homerows.publish_all() hands them to the skin like the other pages. Kozie Settings > Rows >
My List rows (choose) ticks which rows show; Edit rows can rename and reorder them.

Once she is signed in (seed_once), every one of her own Trakt lists is added after the two
watchlist rows, so the page starts full. That fill only counts as done when TMDb Helper actually
answered with her lists: right after Kodi starts its Trakt module can be slow or busy and answer
nothing, and then Kozie tries again (opening My List, Kozie Settings, or the service a few times
per session) instead of giving up. Once she has used the chooser, her choice stands. Lists come from TMDb Helper's own folder of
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
SEEDED = "mylist_seeded"   # her own lists have been added (or she chose rows herself)
CHOSEN = "mylist_chosen"   # she has used the chooser: no automatic fill after that
OWN_LIST_INFO = "info=trakt_userlist"


def watchlist_rows():
    """The two watchlist rows as (label, address, style)."""
    return [(t(key), traktlists.TMDBH + "?" + q, "Poster") for key, q in WATCHLIST]


def own_lists():
    """Her own Trakt lists from TMDb Helper, as (label, address, style). Empty when signed out
    or when TMDb Helper can't be asked."""
    return traktlists._folder(OWN_LISTS)


def options(lists=None):
    """Everything the chooser offers: the watchlist rows, then her own lists (no repeats)."""
    seen, out = set(), []
    lists = own_lists() if lists is None else lists
    for label, path, style in watchlist_rows() + lists:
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


def has_own_list(rows):
    """Whether any row is one of her own Trakt lists."""
    return any(OWN_LIST_INFO in b for b in bases(rows))


def needs_seed():
    """The fill is still to do: she hasn't chosen rows herself and the page has none of her lists
    (also true after 2.3.0 marked it done when TMDb Helper had answered nothing)."""
    a = addon()
    if a.getSettingBool(CHOSEN):
        return False
    return not (a.getSettingBool(SEEDED) and has_own_list(load()))


def seed_once():
    """Add all her own Trakt lists after the watchlist rows. Counts as done only when TMDb Helper
    answered with at least one list; otherwise the watchlist rows are kept and it tries again
    later. Returns True when lists were added."""
    if not needs_seed():
        return False
    from . import trakt
    if not trakt.connected():
        return False
    rows = load() or [r for r in (_row(*w) for w in watchlist_rows()) if r]
    lists = own_lists()
    if not lists:
        if not load():
            save(rows)   # the page still gets its two watchlist rows
            traktlists.rebuild()
        return False
    save(with_own_lists(rows, lists))
    addon().setSettingBool(SEEDED, True)
    traktlists.rebuild()
    return True


def count_label():
    n = len(load())
    if n == 0:
        return t("ml_none")
    return t("ml_one_row") if n == 1 else t("ml_rows") % n


def choose():
    """Kozie Settings > My List rows: tick which rows show on My List."""
    lists = own_lists()
    if not lists:   # TMDb Helper didn't answer (or she has none): say so rather than look broken
        kodi.notify(t("ml_lists_late"))
    offered = options(lists)
    rows = load()
    current = set(bases(rows))
    pre = [i for i, (_, path, _) in enumerate(offered) if path in current]
    picked = xbmcgui.Dialog().multiselect(t("ml_title"), [label for label, _, _ in offered], preselect=pre)
    if picked is None:
        return False
    save(apply(rows, offered, [offered[i] for i in picked]))
    addon().setSettingBool(SEEDED, True)  # her choice stands; no first fill on top of it
    addon().setSettingBool(CHOSEN, True)
    traktlists.rebuild()
    kodi.notify(t("ml_saved"))
    return True
