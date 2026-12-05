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
                                                                 Kozie 2: the title page's Add to
                                                                 list sheet (addtolist.py)

Only the names in ACTIONS do anything; everything else is ignored."""
import sys

ACTIONS = ("menu", "settings", "wizard", "traktlists", "trakt", "players", "bigtext", "contrast", "motion",
           "export", "import", "traktlists_reapply", "rows", "connections", "manage_suite",
           "subs_size_next", "title", "season", "tracks", "addtolist")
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
    if action == "manage_suite":
        from resources.lib import suite
        return suite.show()
    if action == "connections":   # older name for the players list: Kozie Settings > Playing now
        from resources.lib import hub
        return hub.open_hub(section=1)
    if action == "rows":
        from resources.lib import rows
        return rows.run()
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
        return menu.trakt_and_lists()
    if action == "players":
        from resources.lib import tmdbh
        return tmdbh.update_players()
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
        return addtolist.open_menu(params.get("type", ""), params.get("id", ""))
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
    if action == "traktlists_reapply":
        from resources.lib import rowcopy
        return rowcopy.reapply()
    return None

