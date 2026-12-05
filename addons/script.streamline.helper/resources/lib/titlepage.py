# -*- coding: utf-8 -*-
"""Kozie 2's title page for a title picked on another title page.

Kodi opens its info screen (DialogVideoInfo) for the card you press OK on, but not from
inside that screen: there OK on a card just closes it. So the title page's "More like
this" row runs RunScript(script.streamline.helper,action=title,type=<dbtype>,id=<tmdb id>)
and Kozie Helper does it: look the title up through TMDb Helper, close the page you are
on, and open the info screen for the new title with the same details a card carries.

A season on the Seasons row opens its own page of episodes over the title page
(Custom_1104_Season.xml), through open_season: the page reads the show and season from
Kozie.SeasonPage.* on Home, which this fills in first."""
import xbmc
import xbmcgui

from resources.lib.kodi import jsonrpc
from resources.lib.text import t

TMDBH = "plugin://plugin.video.themoviedb.helper/"
# Kodi's word for the kind of title -> TMDb Helper's.
TYPES = {"movie": "movie", "tvshow": "tv", "tv": "tv"}
FIELDS = ["title", "plot", "year", "art", "rating", "mpaa", "genre", "runtime", "studio",
          "premiered", "tagline", "director", "writer", "country", "file"]


def tmdb_type(dbtype):
    """TMDb Helper's type for a card's ListItem.DBType, or None for anything else."""
    return TYPES.get((dbtype or "").strip().lower())


def valid_id(tmdb_id):
    text = (tmdb_id or "").strip()
    return text if text.isdigit() else None


def details_path(kind, tmdb_id):
    return "%s?info=details&tmdb_type=%s&tmdb_id=%s" % (TMDBH, kind, tmdb_id)


def seasons_path(tmdb_id):
    return "%s?info=seasons&tmdb_type=tv&tmdb_id=%s" % (TMDBH, tmdb_id)


def episodes_path(tmdb_id, season):
    return "%s?info=episodes&tmdb_type=tv&tmdb_id=%s&season=%s" % (TMDBH, tmdb_id, season)


def season_label(season):
    return t("specials") if season == 0 else t("season_n") % season


SEASON_PAGE = 1104
SEASON_PROPS = ("Path", "Label", "Show", "Logo", "Fanart")


def season_page_props(tmdb_id, season, show):
    """Kozie.SeasonPage.<name> -> value for the season page; show is TMDb Helper's details."""
    art = show.get("art") or {}
    return {"Path": episodes_path(tmdb_id, season),
            "Label": season_label(season),
            "Show": show.get("title") or show.get("label", ""),
            "Logo": art.get("clearlogo") or art.get("tvshow.clearlogo") or "",
            "Fanart": art.get("fanart") or art.get("tvshow.fanart") or ""}


def open_season(tmdb_id, season):
    tmdb_id, text = valid_id(tmdb_id), (season or "").strip()
    if not tmdb_id or not text.isdigit():
        return False
    found = _lookup(details_path("tv", tmdb_id), ["title", "art"])
    props = season_page_props(tmdb_id, int(text), found[0] if found else {})
    home = xbmcgui.Window(10000)
    for name in SEASON_PROPS:
        home.setProperty("Kozie.SeasonPage." + name, props[name])
    xbmc.executebuiltin("ActivateWindow(%d)" % SEASON_PAGE)
    return True


def count_seasons(files):
    """Seasons as the page shows them: specials (season 0) don't count."""
    return sum(1 for f in files if isinstance(f.get("season"), int) and f["season"] > 0)


def _lookup(path, fields):
    try:
        found = jsonrpc("Files.GetDirectory", {"directory": path, "media": "video", "properties": fields})
    except RuntimeError:
        return []
    return found.get("files") or []


def _listitem(item, kind, tmdb_id, seasons):
    li = xbmcgui.ListItem(item.get("label", ""), path=item.get("file", ""))
    li.setArt(item.get("art") or {})
    tag = li.getVideoInfoTag()
    tag.setMediaType("tvshow" if kind == "tv" else "movie")
    tag.setTitle(item.get("title") or item.get("label", ""))
    tag.setPlot(item.get("plot", ""))
    tag.setTagLine(item.get("tagline", ""))
    tag.setYear(int(item.get("year") or 0))
    tag.setMpaa(item.get("mpaa", ""))
    tag.setGenres(item.get("genre") or [])
    tag.setStudios(item.get("studio") or [])
    tag.setDirectors(item.get("director") or [])
    tag.setWriters(item.get("writer") or [])
    tag.setCountries(item.get("country") or [])
    tag.setPremiered(item.get("premiered", ""))
    tag.setDuration(int(item.get("runtime") or 0))
    tag.setRating(float(item.get("rating") or 0))
    li.setProperty("tmdb_id", tmdb_id)
    li.setProperty("tmdb_type", kind)
    if seasons:
        li.setProperty("TotalSeasons", str(seasons))
    return li


def open_title(dbtype, tmdb_id):
    kind, tmdb_id = tmdb_type(dbtype), valid_id(tmdb_id)
    if not kind or not tmdb_id:
        return False
    files = _lookup(details_path(kind, tmdb_id), FIELDS)
    if not files:
        return False
    seasons = count_seasons(_lookup(seasons_path(tmdb_id), ["season"])) if kind == "tv" else 0
    li = _listitem(files[0], kind, tmdb_id, seasons)
    xbmc.executebuiltin("Dialog.Close(movieinformation,true)")
    xbmcgui.Dialog().info(li)
    return True
