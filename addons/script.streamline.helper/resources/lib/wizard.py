# -*- coding: utf-8 -*-
"""Kozie quick setup (first start, or Kozie Helper > Setup). Rows already work; this only offers
Trakt (then her lists) and a players pack. Every step can be skipped and run again later."""
import xbmcgui

from . import tmdbh, trakt, traktlists
from .text import t, addon


def run():
    d = xbmcgui.Dialog()
    if d.yesno(t("kozie"), t("wiz_welcome"), nolabel=t("wiz_later"), yeslabel=t("wiz_connect")):
        if trakt.sign_in():
            traktlists.choose()
        else:
            d.ok(t("kozie"), t("wiz_signin_failed"))
    if d.yesno(t("kozie"), t("wiz_pack"), nolabel=t("wiz_no"), yeslabel=t("wiz_yes")):
        tmdbh.update_players()
    addon().setSettingBool("wizard_done", True)
    d.ok(t("kozie"), t("wiz_done"))
