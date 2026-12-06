# -*- coding: utf-8 -*-
"""Kozie Backup's service: keeps the main profile's setup file fresh, and offers it once to a new
profile the first time it logs in (kodiside.on_login)."""
import xbmc

from resources.lib import kodiside

if __name__ == "__main__":
    kodiside.on_login(xbmc.Monitor())
