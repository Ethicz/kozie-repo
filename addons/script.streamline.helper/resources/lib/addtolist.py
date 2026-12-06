# -*- coding: utf-8 -*-
"""Kozie's title page: My List in one press.

OK on the title page's list button puts the title on My List (the Trakt watchlist, which the
side menu's My List shows), or takes it off when it is already there. TMDb Helper does the
adding and says what it did. Not signed in to Trakt yet: Kozie's Trakt sign-in first, then the
title goes on My List, so she gets what she asked for (UX audit P1-4, 5 Dec 2026).

The account's other lists are one step further away, from the title's Options:

    RunScript(script.streamline.helper,action=addtolist,type=movie,id=550)
    RunScript(script.streamline.helper,action=otherlists,type=movie,id=550)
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


def _signed_in():
    from resources.lib import menu
    return menu.connect_trakt()


def add_to_my_list(kind, tmdb_id):
    """My List in one press (signing in first when needed). Returns True when TMDb Helper was
    asked to do it."""
    cmd = command("watchlist", kind, tmdb_id)
    if not cmd or not _signed_in():
        return False
    xbmc.executebuiltin(cmd)
    return True


def other_lists(kind, tmdb_id):
    """TMDb Helper's pick-a-list (every list on the account, and New list)."""
    cmd = command("userlist", kind, tmdb_id)
    if not cmd or not _signed_in():
        return False
    xbmcgui.Window(10000).setProperty(HEADING, t("list_other"))
    xbmc.executebuiltin(cmd)
    return True
