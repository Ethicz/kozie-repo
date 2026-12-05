# -*- coding: utf-8 -*-
"""Kozie Backup.

    RunScript(script.kozie.backup)            the menu: back up, restore, undo
    RunScript(script.kozie.backup,backup)     straight to backing up
    RunScript(script.kozie.backup,restore)    straight to restoring
    RunScript(script.kozie.backup,undo)       put back what was there before the last restore
"""
import sys

from resources.lib import kodiside

ACTIONS = {"backup": kodiside.back_up, "restore": kodiside.restore, "undo": kodiside.undo}

if __name__ == "__main__":
    action = sys.argv[1].strip().lower() if len(sys.argv) > 1 else ""
    ACTIONS.get(action, kodiside.menu)()
