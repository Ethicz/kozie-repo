# -*- coding: utf-8 -*-
"""Manage Kozie: check for updates, repair, and a guided uninstall (Kozie Settings > More).

Nothing is installed or removed silently except Kodi's own update of Kozie's add-ons, which
Kodi does from the Kozie Repository it already trusts. No sign-in details are read.

Check for updates (Jimmy, 5 Dec 2026: "It doesn't seem to want to update, are you sure it's
there"): Kozie reads the Kozie Repository's own index of versions, compares it with what is
installed, asks Kodi to refresh its repositories (Kodi then installs the update by itself), and
says what happened: up to date, installing, installed, or couldn't check. If Kodi is set to only
notify about updates, Kozie opens Kodi's list of available updates instead."""
import re
import time
import xml.etree.ElementTree as ET

import xbmc
import xbmcgui

from . import cleanup, kodi
from .text import t

CORE = ("skin.streamline", "script.streamline.helper", "repository.kozie")
REQUIRED = ("plugin.video.themoviedb.helper", "service.upnext")
# The four add-ons a Kozie update can bring; the skin's version is "Kozie's version".
KOZIE = ("skin.streamline", "script.streamline.helper", "script.kozie.backup", "repository.kozie")
SKIN = "skin.streamline"
NAMES = {"skin.streamline": "Kozie", "script.streamline.helper": "Kozie Helper",
         "script.kozie.backup": "Kozie Backup", "repository.kozie": "Kozie Repository"}
# The Kozie Repository's index (the same file the repository add-on reads). Read only.
INDEX = "https://ethicz.github.io/kozie-repo/omega/addons.xml"
INDEX_MAX = 2 * 1024 * 1024
WAIT = 60              # seconds to wait for Kodi to install an update
DAILY = 24 * 3600
LAST_CHECK = "Kozie.Updates.Checked"   # Home window property: when Kozie last refreshed
OUTDATED = "addons://outdated/"


def status():
    """Installed add-ons by id (Kodi's own list, through JSON-RPC)."""
    found = kodi.jsonrpc("Addons.GetAddons", {"properties": ["version", "enabled"]}).get("addons", [])
    return {a["addonid"]: a for a in found}


def missing_from(installed):
    """Kozie's own add-ons and the ones it needs that are missing or turned off."""
    return [a for a in CORE + REQUIRED if a not in installed or not installed[a].get("enabled", True)]


def version_key(text):
    """"2.0.10" > "2.0.9": compare versions as numbers. Anything odd sorts lowest."""
    parts = re.findall(r"\d+", str(text or ""))
    return tuple(int(p) for p in parts[:4]) if parts else (0,)


def installed_versions():
    try:
        found = status()
    except (RuntimeError, ValueError, KeyError, TypeError):
        return {}
    return {a: str(found[a].get("version", "")) for a in KOZIE if a in found}


def parse_index(data):
    """Versions of Kozie's add-ons in the repository's addons.xml (bytes or text)."""
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, ValueError, TypeError):
        return {}
    out = {}
    for node in root.iter("addon"):
        aid, ver = node.get("id", ""), node.get("version", "")
        if aid in KOZIE and ver:
            out[aid] = ver
    return out


def latest_versions():
    """The repository's versions, or None when it can't be reached."""
    try:
        from urllib.request import Request, urlopen
        req = Request(INDEX + "?t=%d" % int(time.time()), headers={"User-Agent": "Kozie Helper"})
        with urlopen(req, timeout=15) as resp:
            data = resp.read(INDEX_MAX + 1)
    except (OSError, ValueError):
        return None
    if len(data) > INDEX_MAX:
        return None
    found = parse_index(data)
    return found or None


def outdated(installed, latest):
    """Add-ons with a newer version in the repository (only ones that are installed)."""
    return [a for a in KOZIE if a in installed and a in latest
            and version_key(latest[a]) > version_key(installed[a])]


def what(targets, latest):
    """"Kozie 2.1.0" or "Kozie Backup 1.0.1 and Kozie Repository 1.4.2": what is new."""
    parts = ["%s %s" % (NAMES.get(a, a), latest[a]) for a in targets]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " " + t("upd_and") + " " + parts[-1]


def _wait_for_install(targets, latest, monitor):
    """Wait up to WAIT seconds for Kodi to install the newer versions. True when it has, None
    when she pressed Cancel, False when it didn't happen in time."""
    bar = xbmcgui.DialogProgress()
    bar.create(t("suite_updates"), t("upd_installing") % what(targets, latest))
    try:
        for step in range(WAIT * 2):
            if bar.iscanceled():
                return None
            if monitor.waitForAbort(0.5):
                return False
            now = installed_versions()
            if not outdated(now, latest):
                return True
            bar.update(int(step * 100 / (WAIT * 2)))
    finally:
        bar.close()
    return False


def check_updates():
    """Check for updates now and say what happened. Returns "current", "installed", "manual"
    (Kodi only notifies, so its list of updates was opened), "cancelled" or "offline"."""
    d = xbmcgui.Dialog()
    installed = installed_versions()
    xbmc.executebuiltin("ActivateWindow(busydialognocancel)")
    try:
        latest = latest_versions()
    finally:
        xbmc.executebuiltin("Dialog.Close(busydialognocancel)")
    if not latest:
        d.ok(t("suite_updates"), t("upd_offline"))
        return "offline"
    todo = outdated(installed, latest)
    if not todo:
        d.ok(t("suite_updates"), t("upd_current") % installed.get(SKIN, ""))
        return "current"
    xbmcgui.Window(10000).setProperty(LAST_CHECK, str(int(time.time())))
    xbmc.executebuiltin("UpdateAddonRepos()")
    done = _wait_for_install(todo, latest, xbmc.Monitor())
    if done is None:
        return "cancelled"
    if done:
        d.ok(t("suite_updates"), t("upd_done") % what(todo, latest))
        return "installed"
    d.ok(t("suite_updates"), t("upd_manual") % what(todo, latest))
    xbmc.executebuiltin("ActivateWindow(addonbrowser,%s,return)" % OUTDATED)
    return "manual"


def check_quietly_if_due(now=None):
    """Once a day, while nothing plays: ask Kodi to refresh its repositories, so a new Kozie
    arrives the same day instead of whenever Kodi gets round to it. Silent. Called by Kozie
    Helper's service. Returns True when it asked."""
    now = now or time.time()
    if kodi.cond("Player.HasMedia"):
        return False
    try:
        last = float(xbmcgui.Window(10000).getProperty(LAST_CHECK) or 0)
    except ValueError:
        last = 0
    if last and now - last < DAILY:
        return False
    xbmcgui.Window(10000).setProperty(LAST_CHECK, str(int(now)))
    xbmc.executebuiltin("UpdateAddonRepos()")
    return True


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
    """Repair or remove Kozie (Check for updates has its own row in Kozie Settings > More)."""
    d = xbmcgui.Dialog()
    pick = d.select(t("suite_title"), [t("suite_repair"), t("suite_uninstall")])
    if pick == 0:
        repair()
    elif pick == 1:
        uninstall()
