# -*- coding: utf-8 -*-
"""Kozie Backup on Kodi: the two flows (back up, restore) and everything that touches Kodi.
What a backup holds and how it is checked lives in archive.py."""
import json
import os
import xml.etree.ElementTree as ET

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from . import archive
from .words import t

ME = "script.kozie.backup"
DATA = "special://profile/addon_data/"
USERDATA = "special://profile/"
LOCAL = "special://profile/addon_data/%s/backups/" % ME
UNDO = "special://profile/addon_data/%s/undo/" % ME
KEEP_LOCAL = 3


def _path(special):
    return xbmcvfs.translatePath(special)


def _rpc(method, params=None):
    req = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        req["params"] = params
    resp = json.loads(xbmc.executeJSONRPC(json.dumps(req)))
    if "error" in resp:
        raise RuntimeError(resp["error"].get("message", "JSON-RPC error"))
    return resp.get("result")


def _installed():
    out = []
    for addon_id, name in archive.KNOWN_ADDONS:
        if xbmc.getCondVisibility("System.HasAddon(%s)" % addon_id):
            try:
                version = xbmcaddon.Addon(addon_id).getAddonInfo("version")
            except RuntimeError:
                version = ""
            out.append((addon_id, name, version))
    return out


def _kodi_settings():
    out = {}
    for setting in archive.KODI_SETTINGS:
        try:
            out[setting] = _rpc("Settings.GetSettingValue", {"setting": setting})["value"]
        except (RuntimeError, KeyError, TypeError):
            continue  # not on this Kodi, or disabled by another setting
    return out


def _write(folder, name, data):
    """Write bytes through Kodi's file layer, so a USB stick or network share works too."""
    if not folder.endswith(("/", "\\")):
        folder += "/"
    xbmcvfs.mkdirs(folder)
    f = xbmcvfs.File(folder + name, "w")
    try:
        ok = f.write(bytearray(data))
    finally:
        f.close()
    return bool(ok)


def _read(path):
    f = xbmcvfs.File(path)
    try:
        return bytes(f.readBytes())
    finally:
        f.close()


def _prune(folder, keep):
    """Keep only the newest local backups."""
    real = _path(folder)
    try:
        names = sorted(n for n in os.listdir(real) if n.endswith(".zip"))
    except OSError:
        return
    for n in names[:-keep]:
        try:
            os.remove(os.path.join(real, n))
        except OSError:
            pass


def _make(addons, include_secrets):
    return archive.build(
        [(a, v) for a, _, v in addons], _path(DATA), _kodi_settings(),
        favourites_path=os.path.join(_path(USERDATA), "favourites.xml"),
        include_secrets=include_secrets, kodi_version=xbmc.getInfoLabel("System.BuildVersion"))


# ------------------------------------------------------------------ back up

def back_up():
    d = xbmcgui.Dialog()
    installed = _installed()
    if not installed:
        d.ok(t("title"), t("nothing_installed"))
        return False
    picked = d.multiselect(t("pick_addons"), [n for _, n, _ in installed],
                           preselect=list(range(len(installed))))
    if not picked:
        return False
    addons = [installed[i] for i in picked]
    include = d.yesno(t("signins_title"), t("signins_text"),
                      nolabel=t("signins_leave"), yeslabel=t("signins_include"))
    folder = d.browse(3, t("save_where"), "files")
    if not folder:
        return False
    name = archive.file_name()
    data, manifest = _make(addons, include)
    if not _write(folder, name, data):
        d.ok(t("title"), t("save_failed"))
        return False
    _write(LOCAL, name, data)  # a copy on this box too, the newest few kept
    _prune(LOCAL, KEEP_LOCAL)
    d.ok(t("title"), t("saved") % (name, folder, len(addons)) + "[CR]" +
         (t("saved_with_signins") if include else t("saved_no_signins")))
    return True


# ------------------------------------------------------------------ restore

def _current_settings(addon_id):
    path = os.path.join(_path(DATA), addon_id, "settings.xml")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return archive.read_settings(f.read())
    except (OSError, ET.ParseError, UnicodeDecodeError):
        return {}


def _apply_skin_settings(xml_text):
    """The skin in use keeps its settings in memory: set them through Kodi, not the file."""
    root = ET.fromstring(xml_text)
    for s in root.iter("setting"):
        sid, kind, value = s.get("id"), s.get("type"), (s.text or "")
        if not sid or any(c in sid for c in ",()"):
            continue
        if kind == "bool":
            xbmc.executebuiltin(("Skin.SetBool(%s)" if value == "true" else "Skin.Reset(%s)") % sid)
        elif value:
            xbmc.executebuiltin('Skin.SetString(%s,"%s")' % (sid, value.replace('"', '\\"')))
        else:
            xbmc.executebuiltin("Skin.Reset(%s)" % sid)


def _restore_addon(addon_id, entry, files):
    """Put one add-on's files back. A running add-on's settings go through Kodi (setSetting),
    so Kodi doesn't write its old values back over the file later."""
    installed = xbmc.getCondVisibility("System.HasAddon(%s)" % addon_id)
    blanked = set(entry.get("blanked") or [])
    prefix = "addon_data/%s/" % addon_id
    for zip_name, data in files.items():
        if not zip_name.startswith(prefix):
            continue
        rel = zip_name[len(prefix):]
        if rel == "settings.xml" and installed:
            text = data.decode("utf-8")
            if addon_id == xbmc.getSkinDir():
                _apply_skin_settings(text)
                continue
            if not addon_id.startswith("skin."):
                values = archive.merge_settings(archive.read_settings(text),
                                                _current_settings(addon_id), blanked)
                addon = xbmcaddon.Addon(addon_id)
                for sid, value in values.items():
                    addon.setSetting(sid, value)
                continue
        target = archive.target_path(zip_name, _path(DATA), _path(USERDATA))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        tmp = target + ".kozie-tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, target)


def _restore_kodi(manifest, files):
    """Kodi's own settings from the backup, and its favourites."""
    for setting, value in manifest["kodi_settings"].items():
        try:
            _rpc("Settings.SetSettingValue", {"setting": setting, "value": value})
        except RuntimeError:
            pass
    if archive.FAVOURITES in files:
        target = archive.target_path(archive.FAVOURITES, _path(DATA), _path(USERDATA))
        with open(target, "wb") as f:
            f.write(files[archive.FAVOURITES])


KOZIE = "skin.streamline"


def _offer_kozie(d, manifest):
    """A new Kodi profile starts in Estuary even when it copies the main one's settings. After
    restoring a Kozie backup there, offer to switch this profile to Kozie (Kodi then asks to keep
    it). True when switched: the skin loads fresh, so no restart question."""
    if KOZIE not in manifest.get("addons", {}) or not xbmc.getCondVisibility("System.HasAddon(%s)" % KOZIE):
        return False
    if xbmc.getSkinDir() == KOZIE:
        return False
    if not d.yesno(t("title"), t("restored") + "[CR]" + t("use_kozie"), nolabel=t("later"), yeslabel=t("switch")):
        return False
    try:
        _rpc("Settings.SetSettingValue", {"setting": "lookandfeel.skin", "value": KOZIE})
    except (RuntimeError, ValueError) as exc:
        xbmc.log("[Kozie Backup] couldn't switch to Kozie: %s" % exc, xbmc.LOGDEBUG)
        return False
    return True


def restore():
    d = xbmcgui.Dialog()
    path = d.browse(1, t("pick_backup"), "files", ".zip", False, False, LOCAL)
    if not path:
        return False
    try:
        manifest, files = archive.open_backup(_read(path))
    except archive.BadBackup as exc:
        xbmc.log("[Kozie Backup] refused %s: %s" % (os.path.basename(path), exc), xbmc.LOGDEBUG)
        d.ok(t("title"), t("bad_backup"))
        return False
    names = dict((a, n) for a, n in archive.KNOWN_ADDONS)
    listed = ", ".join(names.get(a, a) for a in manifest["addons"])
    summary = t("restore_summary") % (manifest.get("created", "?").replace("T", " "), listed,
                                      len(manifest["kodi_settings"]))
    if not d.yesno(t("title"), summary, nolabel=t("cancel"), yeslabel=t("restore")):
        return False
    # Undo first: what this box has now, sign-ins included, kept only on this box.
    now_addons = [(a, n, v) for a, n, v in _installed() if a in manifest["addons"]]
    undo, _ = _make(now_addons, True)
    _write(UNDO, "Before restore.zip", undo)
    failed = []
    for addon_id, entry in manifest["addons"].items():
        try:
            _restore_addon(addon_id, entry, files)
        except (OSError, RuntimeError, ET.ParseError, UnicodeDecodeError, archive.BadBackup) as exc:
            xbmc.log("[Kozie Backup] %s not restored: %s" % (addon_id, exc), xbmc.LOGDEBUG)
            failed.append(names.get(addon_id, addon_id))
    _restore_kodi(manifest, files)
    message = t("restored") + ("[CR]" + t("restore_partly") % ", ".join(failed) if failed else "")
    if _offer_kozie(d, manifest):
        return not failed
    if d.yesno(t("title"), message + "[CR]" + t("restart_ask"), nolabel=t("later"), yeslabel=t("restart")):
        xbmc.executebuiltin("RestartApp")
    return not failed


def undo():
    """Put back what the box had before the last restore."""
    d = xbmcgui.Dialog()
    path = UNDO + "Before restore.zip"
    if not xbmcvfs.exists(path):
        d.ok(t("title"), t("no_undo"))
        return False
    manifest, files = archive.open_backup(_read(path))
    if not d.yesno(t("title"), t("undo_ask") % manifest.get("created", "?").replace("T", " ")):
        return False
    for addon_id, entry in manifest["addons"].items():
        try:
            _restore_addon(addon_id, entry, files)
        except (OSError, RuntimeError, ET.ParseError, UnicodeDecodeError, archive.BadBackup):
            pass
    _restore_kodi(manifest, files)
    d.ok(t("title"), t("undone"))
    return True


def menu():
    d = xbmcgui.Dialog()
    choices = [t("menu_backup"), t("menu_restore"), t("menu_undo")]
    i = d.select(t("title"), choices)
    if i == 0:
        return back_up()
    if i == 1:
        return restore()
    if i == 2:
        return undo()
    return False
