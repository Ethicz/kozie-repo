# -*- coding: utf-8 -*-
"""Connect Trakt through TMDb Helper. TMDb Helper installs its Trakt module from the installed
repositories and shows Trakt's own sign-in code; Kozie only explains the step first and then
waits for it to finish. Kozie never sees, stores or logs the code or any account detail."""
import xbmc
import xbmcgui

from . import kodi, tmdbh
from .text import t


def _wait_dialogs(monitor, start_timeout=15, total=900):
    """Wait for TMDb Helper's install/sign-in dialogs to appear and close again."""
    for _ in range(start_timeout * 2):
        if kodi.cond("System.HasModalDialog") or monitor.waitForAbort(0.5):
            break
    for _ in range(total * 2):
        if not kodi.cond("System.HasModalDialog") or monitor.waitForAbort(0.5):
            break


def connected():
    """True when TMDb Helper's Trakt module is installed and lists come back."""
    if not kodi.has_addon(tmdbh.TRAKT_MODULE):
        return False
    try:
        res = kodi.jsonrpc("Files.GetDirectory", {
            "directory": "plugin://%s/?info=trakt_mylists" % tmdbh.TMDB_HELPER, "media": "files"})
    except (RuntimeError, ValueError, TypeError):
        return False
    return isinstance(res, dict) and "files" in res


def intro():
    """One friendly screen before Trakt's own code screen (plan E4). Back cancels."""
    return xbmcgui.Dialog().ok(t("trakt_title"), t("trakt_intro")) is not False


def sign_in(explain=True):
    monitor = xbmc.Monitor()
    if explain and not intro():
        return False
    kodi.builtin("RunScript(%s,authenticate_trakt)" % tmdbh.TMDB_HELPER)
    _wait_dialogs(monitor)
    if kodi.has_addon(tmdbh.TRAKT_MODULE):
        tmdbh.use_trakt()
        return True
    return False
