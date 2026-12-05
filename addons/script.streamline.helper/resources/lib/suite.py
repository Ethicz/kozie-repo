# -*- coding: utf-8 -*-
"""Manage Kozie: check for updates, repair, and a guided uninstall (Kozie Settings > More).

Nothing is installed or removed silently: Kodi asks before every install, and Kodi itself does
the removal. No sign-in details are read. Choosing players and connecting services stay where
they belong: Kozie Settings > Playing, and TMDb Helper's own settings."""
import xbmc
import xbmcgui

from . import cleanup, kodi
from .text import t

CORE = ("skin.streamline", "script.streamline.helper", "repository.kozie")
REQUIRED = ("plugin.video.themoviedb.helper", "service.upnext")


def status():
    """Installed add-ons by id (Kodi's own list, through JSON-RPC)."""
    found = kodi.jsonrpc("Addons.GetAddons", {"properties": ["version", "enabled"]}).get("addons", [])
    return {a["addonid"]: a for a in found}


def missing_from(installed):
    """Kozie's own add-ons and the ones it needs that are missing or turned off."""
    return [a for a in CORE + REQUIRED if a not in installed or not installed[a].get("enabled", True)]


def repair():
    d = xbmcgui.Dialog()
    try:
        missing = missing_from(status())
        cleanup.run()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError):
        d.ok(t("kozie"), t("suite_repair_failed"))
        return
    if not missing:
        d.ok(t("suite_repair"), t("suite_all_there"))
        return
    d.ok(t("suite_repair"), t("suite_missing") % ", ".join(missing))
    if d.yesno(t("suite_open_manager"), t("suite_manager_asks")):
        xbmc.executebuiltin("ActivateWindow(addonbrowser)")


def uninstall():
    d = xbmcgui.Dialog()
    if not d.yesno(t("suite_uninstall"), t("suite_uninstall_ask")):
        return
    try:
        cleanup.run()
    except (OSError, ValueError, RuntimeError):
        d.ok(t("kozie"), t("suite_uninstall_failed"))
        return
    d.ok(t("suite_uninstall"), t("suite_uninstall_ready"))
    xbmc.executebuiltin("ActivateWindow(interfacesettings)")


def show():
    d = xbmcgui.Dialog()
    while True:
        pick = d.select(t("suite_title"), [t("suite_updates"), t("suite_repair"), t("suite_uninstall")])
        if pick < 0:
            return
        if pick == 0:
            xbmc.executebuiltin("UpdateAddonRepos()")
            d.notification(t("kozie"), t("suite_checking"))
        elif pick == 1:
            repair()
        else:
            uninstall()
            return
