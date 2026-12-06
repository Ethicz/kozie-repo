# -*- coding: utf-8 -*-
"""Kozie Helper's simple actions (Kozie Settings and the setup wizard use them)."""
import xbmc
import xbmcgui

from . import appearance, kodi, rowcopy, trakt
from .text import t, addon

HELPER = "script.streamline.helper"
MY_LIST_WINDOW = "1104"  # Custom_1104_MyList.xml


def big_text(mode="toggle"):
    on = (not appearance.big_text_on()) if mode == "toggle" else mode == "on"
    if appearance.set_big_text(on):
        addon().setSettingBool("big_text", on)
        return True
    xbmcgui.Dialog().ok(t("set_bigtext"), t("bigtext_missing"))
    addon().setSettingBool("big_text", False)
    return False


def high_contrast(mode="toggle"):
    on = (not appearance.high_contrast_on()) if mode == "toggle" else mode == "on"
    if appearance.set_high_contrast(on):
        addon().setSettingBool("high_contrast", on)
        return True
    xbmcgui.Dialog().ok(t("set_contrast"), t("contrast_missing"))
    addon().setSettingBool("high_contrast", False)
    return False


def connect_trakt():
    """Connect Trakt: one friendly screen, Trakt's code, then a short "connected" note. Kozie's
    default rows (Continue Watching, My List) start working at once; which other Trakt lists show
    on Home is a choice in Kozie Settings > Home rows, not a step here. Returns True when
    connected."""
    if trakt.connected():
        return True
    if not trakt.intro():
        return False  # she backed out of the first screen: nothing more to say
    if trakt.sign_in(explain=False):
        kodi.notify(t("trakt_connected"), t("trakt_title"))
        return True
    xbmcgui.Dialog().ok(t("kozie"), t("wiz_signin_failed"))
    return False


def open_my_list():
    """The side menu's My List: signed in, it opens; not yet, sign in first and then open it,
    so she gets what she asked for. The first time, her own Trakt lists join the page."""
    if connect_trakt():
        from . import mylists
        mylists.seed_once()
        xbmc.executebuiltin("ReplaceWindow(%s)" % MY_LIST_WINDOW)
        return True
    return False


def reduce_motion(mode="toggle"):
    on = (not appearance.reduce_motion_on()) if mode == "toggle" else mode == "on"
    if appearance.set_reduce_motion(on):
        addon().setSettingBool("reduce_motion", on)
        return True
    return False


def export_rows():
    d = xbmcgui.Dialog()
    folder = d.browse(3, t("export_where"), "files")
    if not folder:
        return False
    try:
        path = rowcopy.export_to(folder)
    except OSError:
        d.ok(t("kozie"), t("export_failed"))
        return False
    if path is None:
        d.ok(t("kozie"), t("export_empty"))
        return False
    d.ok(t("kozie"), t("export_done"))
    return True


def import_rows():
    d = xbmcgui.Dialog()
    path = d.browse(1, t("import_pick"), "files", ".json")
    if not path:
        return False
    try:
        done = rowcopy.import_from(path)
    except (rowcopy.BadFile, OSError, RuntimeError):
        d.ok(t("kozie"), t("import_bad"))
        return False
    if done is None:
        d.ok(t("kozie"), t("lists_none"))
        return False
    d.ok(t("kozie"), t("import_done"))
    return True


def show():
    """Kozie Settings (hub.py): the one place for every Kozie setting."""
    from . import hub
    return hub.open_hub()
