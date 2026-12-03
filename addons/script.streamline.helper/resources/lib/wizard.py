# -*- coding: utf-8 -*-
"""Kozie first start (or Kozie Helper > Show the welcome steps again). Home rows already work, so
the only question is Trakt and which of her lists to show. Everything can be skipped and done
again later; video sources are left to whoever set Kodi up (Kozie Helper menu)."""
import xbmcgui

from . import kodi, rowcopy, trakt, traktlists
from .text import t, addon


def choose_lists():
    """The Trakt list picker, then remember her choice so a Kozie update can put it back."""
    done = traktlists.choose()
    if done:
        try:
            rowcopy.remember_home()
        except OSError:
            pass
    return done


def _playback_welcome():
    """Kozie Playback is optional: only open its welcome when it is installed and enabled."""
    if kodi.playback_enabled():
        kodi.builtin("RunScript(plugin.video.kozie,welcome)", wait=True)


def run():
    d = xbmcgui.Dialog()
    addon().setSettingBool("wizard_done", True)  # offered once; the menu can run it again
    yes_first = getattr(xbmcgui, "DLG_YESNO_YES_BTN", None)  # Kodi 20+: OK on "Connect Trakt"
    kwargs = {"defaultbutton": yes_first} if yes_first is not None else {}
    from . import players
    try: players.register()
    except (OSError,RuntimeError,ValueError): pass
    if not d.yesno(t("kozie"), t("wiz_welcome"), nolabel=t("wiz_later"), yeslabel=t("wiz_connect"), **kwargs):
        kodi.notify(t("wiz_later_note"), ms=6000)
        from . import playerpack
        playerpack.offer()
        _playback_welcome()
        return
    if trakt.sign_in():
        d.ok(t("trakt_title"), t("trakt_done"))
        choose_lists()
    else:
        d.ok(t("kozie"), t("wiz_signin_failed"))

    from . import playerpack
    playerpack.offer()
    _playback_welcome()
