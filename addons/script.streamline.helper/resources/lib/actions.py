# -*- coding: utf-8 -*-
"""Kozie Helper actions.

    RunScript(script.streamline.helper)                          the Kozie Helper menu
    RunScript(script.streamline.helper,action=<name>)            one action (names below)
    RunScript(script.streamline.helper,<name>)                   the same, short form
    RunScript(script.streamline.helper,action=bigtext,mode=on)   mode: toggle (default), on, off
                                                                 (also contrast, motion)
    RunScript(script.streamline.helper,action=subs_size_next)   subtitles one size bigger (wraps to Small)
    RunScript(script.streamline.helper,action=tracks,type=audio)  Kozie 2 player: the Audio or
                                                                 Subtitles list (tracks.py)
    RunScript(script.streamline.helper,action=title,type=movie,id=550)
                                                                 Kozie 2: open a title's page from
                                                                 another title's page (titlepage.py)
    RunScript(script.streamline.helper,action=season,id=1399,season=2)
                                                                 Kozie 2: a season's own page of
                                                                 episodes (seasonpage.py)
    RunScript(script.streamline.helper,action=addtolist,type=movie,id=550)
                                                                 the title page's My List button:
                                                                 signs in first when needed
    RunScript(script.streamline.helper,action=otherlists,type=movie,id=550)
                                                                 the account's other lists
    RunScript(script.streamline.helper,action=mylist)              the side menu's My List
                                                                 (signs in first when needed)
    RunScript(script.streamline.helper,action=updates)             check for Kozie updates now

Only the names in ACTIONS do anything; everything else is ignored."""
import sys

ACTIONS = ("menu", "settings", "wizard", "traktlists", "trakt", "bigtext", "contrast", "motion",
           "export", "import", "traktlists_reapply", "rows",
           "subs_size_next", "title", "season", "tracks", "addtolist", "views", "settle", "retryempty", "avatar",
           "otherlists", "mylist", "updates", "playcheck", "noplayers", "newperson")
MODES = ("toggle", "on", "off")


def _params(argv):
    out = {}
    for arg in argv:
        arg = arg.strip()
        if "=" in arg:
            key, value = arg.split("=", 1)
            out[key.strip().lower()] = value.strip()
        elif arg and "action" not in out:
            out["action"] = arg
    return out


def main(argv=None):
    params = _params(sys.argv[1:] if argv is None else argv)
    action = params.get("action", "menu").lower()
    if action not in ACTIONS:
        return None
    mode = params.get("mode", "toggle").lower()
    mode = mode if mode in MODES else "toggle"
    if action == "rows":
        from resources.lib import rows
        return rows.run()
    if action == "newperson":
        from resources.lib import homerows
        return homerows.new_person()
    if action == "playcheck":
        from resources.lib import playcheck
        return playcheck.publish()
    if action == "noplayers":
        from resources.lib import playcheck
        return playcheck.explain()
    if action in ("menu", "settings"):
        from resources.lib import menu
        return menu.show()
    if action == "wizard":
        from resources.lib import wizard
        return wizard.run()
    if action == "traktlists":
        from resources.lib import wizard
        return wizard.choose_lists()
    if action == "trakt":
        from resources.lib import menu
        return menu.connect_trakt()
    if action == "mylist":
        from resources.lib import menu
        return menu.open_my_list()
    if action == "updates":
        from resources.lib import suite
        return suite.check_updates()
    if action == "bigtext":
        from resources.lib import menu
        return menu.big_text(mode)
    if action == "contrast":
        from resources.lib import menu
        return menu.high_contrast(mode)
    if action == "motion":
        from resources.lib import menu
        return menu.reduce_motion(mode)
    if action == "export":
        from resources.lib import menu
        return menu.export_rows()
    if action == "import":
        from resources.lib import menu
        return menu.import_rows()
    if action == "tracks":
        from resources.lib import tracks
        return tracks.open_picker(params.get("type", ""))
    if action == "addtolist":
        from resources.lib import addtolist
        return addtolist.add_to_my_list(params.get("type", ""), params.get("id", ""))
    if action == "otherlists":
        from resources.lib import addtolist
        return addtolist.other_lists(params.get("type", ""), params.get("id", ""))
    if action == "title":
        from resources.lib import titlepage
        return titlepage.open_title(params.get("type", ""), params.get("id", ""))
    if action == "season":
        from resources.lib import seasonpage
        return seasonpage.open_page(params.get("id", ""), params.get("season", ""))
    if action == "subs_size_next":
        # No pop-up: the Subtitle size row in the list already shows the new size, and a
        # notification there lands on top of the list and the player controls.
        from resources.lib import appearance
        return appearance.next_subtitle_size()
    if action == "settle":
        # Kozie 2.1: Home, Movies and TV Shows once their rows have arrived (homerows.settle).
        from resources.lib import homerows
        return homerows.settle()
    if action == "avatar":
        # Kozie 2.6: a profile picture, from the "Who's watching?" picker (index: the profile in
        # focus) or Kozie Settings > Accounts (the one in use).
        from resources.lib import avatars
        return avatars.choose(params.get("index", ""))
    if action == "retryempty":
        from resources.lib import homerows
        return homerows.retry_empty()
    if action == "views":
        # Kozie 2.1: the browse screen's View button (views.py).
        from resources.lib import views
        return views.choose()
    if action == "traktlists_reapply":
        from resources.lib import rowcopy
        return rowcopy.reapply()
    return None

