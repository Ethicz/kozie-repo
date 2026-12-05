# -*- coding: utf-8 -*-
"""Kozie Next's title page: Add to list, the page's one list button (Jimmy, 4 Dec, late).

One sheet headed "Add to list": My List (the Trakt watchlist, which the side menu's My List
shows) first, then "Your other lists", which opens TMDb Helper's own pick-a-list (every list on
the account, and New list). TMDb Helper does the adding, and takes a title off a list it is
already on. TMDb Helper's picker can't be told which list to use, so the other lists stay one
step further in.

    RunScript(script.streamline.helper,action=addtolist,type=movie,id=550)
"""
import xbmc
import xbmcgui

from resources.lib.text import t
from resources.lib.titlepage import tmdb_type, valid_id

TMDB_HELPER = "plugin.video.themoviedb.helper"
HEADING = "Kozie.MenuHeading"   # the options sheet's heading (Home window property)
CHOICES = ("watchlist", "userlist")


def command(choice, kind, tmdb_id):
    """The TMDb Helper call for a choice ("watchlist" or "userlist"), or None."""
    if choice not in CHOICES or not tmdb_type(kind) or not valid_id(tmdb_id):
        return None
    return "RunScript(%s,sync_trakt,tmdb_type=%s,tmdb_id=%s,sync_type=%s)" % (
        TMDB_HELPER, tmdb_type(kind), valid_id(tmdb_id), choice)


def _heading():
    xbmcgui.Window(10000).setProperty(HEADING, t("list_heading"))


def open_menu(kind, tmdb_id):
    if not command("watchlist", kind, tmdb_id):
        return False
    _heading()
    i = xbmcgui.Dialog().contextmenu([t("list_mylist"), t("list_other")])
    if i < 0:
        return False
    if CHOICES[i] == "userlist":
        _heading()  # the sheet cleared it on closing; TMDb Helper's picker is the same sheet
    xbmc.executebuiltin(command(CHOICES[i], kind, tmdb_id))
    return True
