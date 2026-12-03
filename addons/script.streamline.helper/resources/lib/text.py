# -*- coding: utf-8 -*-
"""All user-facing text for Kozie Helper. tools/streamline/gen_helper_strings.py turns this table
into resources/language/resource.language.en_gb/strings.po. Code calls t("key")."""
import xbmcaddon

STRINGS = {
    "kozie": (32000, "Kozie"),
    "settings": (32001, "Kozie Helper"),
    "set_touch": (32002, "Touch gestures (swipe right to go back)"),
    "set_subs": (32003, "Fetch missing subtitles automatically"),
    "wiz_welcome": (32010, "Welcome to Kozie. Your movie and TV rows are ready. Do you want to connect Trakt now? It adds My List, Continue Watching across devices and your own lists."),
    "wiz_connect": (32011, "Connect Trakt"),
    "wiz_later": (32012, "Not now"),
    "wiz_installing": (32013, "Installing Trakt support for TMDb Helper..."),
    "wiz_install_failed": (32014, "Trakt support could not be installed. Check your internet connection and try again from Kozie settings."),
    "wiz_signin_failed": (32015, "Trakt is not connected yet. You can connect any time from Kozie settings."),
    "wiz_pack": (32016, "Do you use a TMDb Helper players pack (a web address someone gave you)?"),
    "wiz_yes": (32017, "Yes"),
    "wiz_no": (32018, "No"),
    "wiz_done": (32019, "All set. Enjoy Kozie."),
    "act_wizard": (32040, "Run Kozie setup again"),
    "act_trakt": (32041, "Connect Trakt"),
    "act_players": (32042, "Add a TMDb Helper players pack"),
    "lists_title": (32030, "Choose your Trakt lists"),
    "lists_none": (32031, "No Trakt lists found. Connect Trakt first."),
    "lists_saved": (32032, "Home rows updated"),
    "l_continue": (32037, "Next Up"),
    "l_mylist": (32038, "My List"),
    "l_because": (32039, "Because You Watched"),
    "l_watch_movies": (32033, "Watchlist: movies"),
    "l_watch_tv": (32034, "Watchlist: TV shows"),
    "l_next": (32035, "Next episodes to watch"),
    "l_history": (32036, "Recently watched"),
}


def addon():
    return xbmcaddon.Addon("script.streamline.helper")


def t(key):
    sid, text = STRINGS[key]
    value = addon().getLocalizedString(sid)
    return value or text
