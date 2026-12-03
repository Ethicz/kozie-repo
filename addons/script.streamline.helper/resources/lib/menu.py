# -*- coding: utf-8 -*-
"""Kozie Helper menu (opening Kozie Helper from Add-ons) and its simple actions."""
import xbmcgui
import xbmc

from . import appearance, kodi, rowcopy, rows, tmdbh, trakt, wizard
from .text import t, addon

HELPER = "script.streamline.helper"


def _state(on):
    return t("state_on") if on else t("state_off")


def _player_state(kind):
    return t("player_set") if tmdbh.has_default_player(kind) else t("player_unset")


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


def trakt_and_lists():
    """Connect Trakt (friendly intro first), then pick the lists for Home."""
    d = xbmcgui.Dialog()
    if trakt.sign_in():
        d.ok(t("trakt_title"), t("trakt_done"))
        return wizard.choose_lists()
    d.ok(t("kozie"), t("wiz_signin_failed"))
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
    """Kozie Settings screen; the plain list below is the fallback if the screen can't open."""
    try:
        from . import hub
        return hub.open_hub()
    except Exception:  # noqa: BLE001  (a missing skin file must not lock the viewer out)
        xbmc.log("Kozie Helper: settings screen unavailable, using the list", xbmc.LOGWARNING)
        return classic()


def classic():
    d = xbmcgui.Dialog()
    while True:
        items = [
            ("media", "Media & services"),
            ("suite", "Manage Kozie installation"),
            ("connections", "Players & connected services"),
            ("rows", t("act_rows")),
            ("lists", t("act_lists")),
            ("trakt", t("act_trakt")),
            ("bigtext", "%s: %s" % (t("set_bigtext"), _state(appearance.big_text_on()))),
            ("contrast", "%s: %s" % (t("set_contrast"), _state(appearance.high_contrast_on()))),
            ("motion", "%s: %s" % (t("set_motion"), _state(appearance.reduce_motion_on()))),
            ("export", t("act_export")),
            ("import", t("act_import")),
            ("wizard", t("act_wizard")),
            ("player_movie", "%s: %s" % (t("act_player_movie"), _player_state("movie"))),
            ("player_tv", "%s: %s" % (t("act_player_tv"), _player_state("tv"))),
            ("pack", "Manage compatible players"),
            ("players", t("act_players")),
            ("more", t("act_more")),
        ]
        pick = d.select(t("settings"), [label for _, label in items])
        if pick < 0:
            return
        key = items[pick][0]
        if key == "media":
            if not kodi.playback_enabled():
                d.ok(t("kozie"), "Kozie Playback is not installed or is turned off. You can add it from the Kozie repository in Kodi's add-on browser.")
                continue
            from . import players
            try: players.register()
            except (OSError,RuntimeError,ValueError): pass
            xbmc.executebuiltin("RunScript(plugin.video.kozie,manage)", wait=True)
        elif key == "suite":
            from . import suite
            suite.show()
        elif key == "connections":
            from . import suite
            suite.connections()
        elif key == "rows":
            rows.run()
        elif key == "lists":
            wizard.choose_lists()
        elif key == "trakt":
            trakt_and_lists()
        elif key == "bigtext":
            big_text()
            return  # Kodi reloads the skin; start fresh
        elif key == "contrast":
            high_contrast()
            return
        elif key == "motion":
            reduce_motion()  # a skin bool: no reload, the menu stays open
        elif key == "export":
            export_rows()
        elif key == "import":
            import_rows()
        elif key == "wizard":
            wizard.run()
            return
        elif key == "player_movie":
            tmdbh.choose_default_player("movie")
        elif key == "player_tv":
            tmdbh.choose_default_player("tv")
        elif key == "pack":
            from . import playerpack
            playerpack.show()
        elif key == "players":
            tmdbh.update_players()
        elif key == "more":
            addon().openSettings()
            return
