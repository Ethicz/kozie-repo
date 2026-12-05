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
CODE_SCREEN = 10101      # Kodi's progress dialog: Trakt's code screen (Trakt's module draws it there)
INSTALL_WAIT = 180       # TMDb Helper may first install its Trakt module from the repositories
CLOSED = 3               # seconds after the code screen closes before Kozie calls it finished


def connected():
    """True only when TMDb Helper says a Trakt sign-in is active."""
    return kodi.has_addon(tmdbh.TRAKT_MODULE) and bool(kodi.info(AUTH_FLAG))


def _wait_for_sign_in(monitor, base, total=CODE_LIFETIME + INSTALL_WAIT):
    """Wait for the whole sign-in to finish, never cutting it short while the code is on screen.
    TMDb Helper first installs its Trakt module (Kodi asks to confirm, then downloads), then the
    module opens the code screen. Finished means: TMDb Helper reports a sign-in (and its own
    follow-up screens have closed), or the code screen has been shown and closed again (Back, or
    the code ran out), or the module was never installed (she said no), or nothing showed at all
    for INSTALL_WAIT seconds. base is the dialog that was on top before it started."""
    seen_code = False
    idle = 0.0
    for _ in range(int(total * 2)):
        if connected():
            kodi.wait_for_dialogs(base, appear=2, settle=2, total=120)
            return True
        top = kodi.top_dialog()
        if top == CODE_SCREEN:
            seen_code = True
        if top != base:
            idle = 0.0
        else:
            idle += 0.5
            if seen_code and idle >= CLOSED:
                break
            if not seen_code and idle >= 15 and not kodi.has_addon(tmdbh.TRAKT_MODULE):
                break
            if not seen_code and idle >= INSTALL_WAIT:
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
    base = kodi.top_dialog()
    kodi.builtin("RunScript(%s,authenticate_trakt)" % tmdbh.TMDB_HELPER)
    if _wait_for_sign_in(monitor, base):
        tmdbh.use_trakt()
        return True
    return False
