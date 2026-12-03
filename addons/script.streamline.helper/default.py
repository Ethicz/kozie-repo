# -*- coding: utf-8 -*-
"""Kozie Helper actions: RunScript(script.streamline.helper,action=<name>)."""
import sys


def _params():
    out = {}
    for arg in sys.argv[1:]:
        if "=" in arg:
            key, value = arg.split("=", 1)
            out[key.strip()] = value.strip()
    return out


def main():
    action = _params().get("action", "wizard")
    if action == "wizard":
        from resources.lib import wizard
        wizard.run()
    elif action == "traktlists":
        from resources.lib import traktlists
        traktlists.choose()
    elif action == "trakt":
        from resources.lib import trakt
        trakt.sign_in()
    elif action == "players":
        from resources.lib import tmdbh
        tmdbh.update_players()


if __name__ == "__main__":
    main()
