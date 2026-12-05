# -*- coding: utf-8 -*-
"""Kozie Helper's entry point: RunScript(script.streamline.helper[,action=<name>,...]).
The actions themselves live in resources/lib/actions.py."""
from resources.lib.actions import ACTIONS, MODES, main  # noqa: F401  (tests and callers use them)

if __name__ == "__main__":
    main()
