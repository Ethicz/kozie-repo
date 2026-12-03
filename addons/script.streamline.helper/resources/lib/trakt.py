# -*- coding: utf-8 -*-
"""Connect Trakt through TMDb Helper. TMDb Helper installs its Trakt module from the installed
repositories and shows Trakt's own sign-in code; Kozie only explains the step first and then
waits for it to finish. Kozie never sees, stores or logs the code or any account detail.

Whether Trakt is connected comes only from TMDb Helper's own Home window flag
(TMDbHelper.TraktIsAuth). That flag holds an expiry time, never a token, and TMDb Helper sets it
after a real sign-in and clears it on sign-out or failure. Having the Trakt module installed is
NOT proof of a sign-in: the code screen can close (Back, timeout) with nothing connected."""
import xbmc
import xbmcgui

from . import kodi, tmdbh
from .text import t

AUTH_FLAG = "Window(Home).Property(TMDbHelper.TraktIsAuth)"
CODE_LIFETIME = 900      # Trakt codes last about 10 minutes; allow a little extra.
SETTLE = 20              # Seconds with no dialog open before Kozie decides the sign-in ended.


def connected():
    """True only when TMDb Helper says a Trakt sign-in is active."""
    return kodi.has_addon(tmdbh.TRAKT_MODULE) and bool(kodi.info(AUTH_FLAG))


def _wait_for_sign_in(monitor, total=CODE_LIFETIME, settle=SETTLE):
    """Wait until TMDb Helper reports a sign-in, or its screens have stayed closed for `settle`
    seconds. TMDb Helper installs the module first and opens the code screen a moment later, so a
    short gap with no dialog open is normal and must not end the wait."""
    quiet = 0.0
    for _ in range(int(total * 2)):
        if connected():
            return True
        if kodi.cond("System.HasModalDialog"):
            quiet = 0.0
        else:
            quiet += 0.5
            if quiet >= settle:
                break
        if monitor.waitForAbort(0.5):
            return False
    return connected()


def intro():
    """One friendly screen before Trakt's own code screen (plan E4). Back cancels."""
    return xbmcgui.Dialog().ok(t("trakt_title"), t("trakt_intro")) is not False


def sign_in(explain=True):
    """Returns True only after TMDb Helper confirms the sign-in."""
    if connected():
        tmdbh.use_trakt()
        return True
    if explain and not intro():
        return False
    monitor = xbmc.Monitor()
    kodi.builtin("RunScript(%s,authenticate_trakt)" % tmdbh.TMDB_HELPER)
    if _wait_for_sign_in(monitor):
        tmdbh.use_trakt()
        return True
    return False
