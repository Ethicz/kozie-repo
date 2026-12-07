# -*- coding: utf-8 -*-
"""Kozie Backup on Kodi: the two flows (back up, restore) and everything that touches Kodi.
What a backup holds and how it is checked lives in archive.py."""
import json
import os
import time
import xml.etree.ElementTree as ET

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from . import archive, profiles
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


def _make(addons, include_secrets, keep_out=None):
    return archive.build(
        [(a, v) for a, _, v in addons], _path(DATA), _kodi_settings(),
        favourites_path=os.path.join(_path(USERDATA), "favourites.xml"),
        include_secrets=include_secrets, kodi_version=xbmc.getInfoLabel("System.BuildVersion"),
        keep_out=keep_out, skin=xbmc.getSkinDir() if _on_kozie() else "")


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
FUSE = "skin.kozie.fuse"
KOZIE_SKINS = (KOZIE, FUSE)   # Kozie Fuse: Kozie's screens with Arctic Fuse 3's player


def _on_kozie():
    return xbmc.getSkinDir() in KOZIE_SKINS


def _target_skin(manifest):
    """The Kozie skin a restored setup should use: the one it was saved under, if installed here,
    otherwise Kozie. None when neither is installed."""
    for skin in (manifest.get("skin"), KOZIE):
        if skin in KOZIE_SKINS and skin in manifest.get("addons", {}) and \
                xbmc.getCondVisibility("System.HasAddon(%s)" % skin):
            return skin
    return None


def _apply(manifest, files):
    """Restore a checked backup. Saves what's here first (sign-ins included, kept only on this
    box) so it can be undone. Returns the names of add-ons that couldn't be restored."""
    names = dict((a, n) for a, n in archive.KNOWN_ADDONS)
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
    return failed


def _use_kozie(skin=KOZIE):
    try:
        _rpc("Settings.SetSettingValue", {"setting": "lookandfeel.skin", "value": skin})
    except (RuntimeError, ValueError) as exc:
        xbmc.log("[Kozie Backup] couldn't switch to Kozie: %s" % exc, xbmc.LOGDEBUG)
        return False
    return True


def _offer_kozie(d, manifest):
    """A new Kodi profile starts in Estuary even when it copies the main one's settings. After
    restoring a Kozie backup there, offer to switch this profile to Kozie (Kodi then asks to keep
    it). True when switched: the skin loads fresh, so no restart question."""
    skin = _target_skin(manifest)
    if not skin or xbmc.getSkinDir() == skin:
        return False
    if not d.yesno(t("title"), t("restored") + "[CR]" + t("use_kozie"), nolabel=t("later"), yeslabel=t("switch")):
        return False
    return _use_kozie(skin)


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
    failed = _apply(manifest, files)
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


# ------------------------------------------------------------------ new profiles
# Kodi's own "Copy default settings" leaves a new profile in Estuary with nothing set up. The main
# profile keeps a setup file (sign-ins except Trakt's) where every profile on this device can read it; the first time
# another profile logs in, it's offered once. Yes restores it, switches to Kozie and asks Kozie
# Helper to drop the main profile's own Trakt lists, so this person's lists load instead.

TEMPLATE_DIR = "special://masterprofile/addon_data/%s/" % ME
TEMPLATE = "profile-setup.zip"
ASKED = "special://profile/addon_data/%s/" % ME
ASKED_FILE = "profile-setup-asked"


def is_main_profile():
    return os.path.normcase(os.path.normpath(_path("special://profile"))) == \
        os.path.normcase(os.path.normpath(_path("special://masterprofile")))


def refresh_template():
    """Main profile: save the setup file. Sign-ins come along (Jimmy: "this is just for us"),
    except Trakt's, so each person keeps their own lists and history. It never leaves this
    device: it's in the main profile's own data folder. Only when Kozie is the look here."""
    if not is_main_profile() or not _on_kozie():
        return False
    installed = _installed()
    if not installed:
        return False
    data, _ = _make(installed, True, keep_out=archive.trakt_signin)
    return _write(TEMPLATE_DIR, TEMPLATE, data)


def _asked():
    return xbmcvfs.exists(ASKED + ASKED_FILE)


def _mark_asked():
    _write(ASKED, ASKED_FILE, b"1")


def offer_setup(force=False):
    """Another profile: offer the main profile's setup once (or again with force, from the menu)."""
    d = xbmcgui.Dialog()
    if is_main_profile():
        if force:
            d.ok(t("title"), t("setup_main"))
        return False
    if not force and (_asked() or _on_kozie()):
        return False
    path = TEMPLATE_DIR + TEMPLATE
    if not xbmcvfs.exists(path):
        if force:
            d.ok(t("title"), t("setup_none"))
        return False
    _mark_asked()
    if not d.yesno(t("title"), t("setup_ask"), nolabel=t("setup_no"), yeslabel=t("setup_yes")):
        return False
    try:
        manifest, files = archive.open_backup(_read(path))
    except archive.BadBackup as exc:
        xbmc.log("[Kozie Backup] setup file refused: %s" % exc, xbmc.LOGDEBUG)
        d.ok(t("title"), t("bad_backup"))
        return False
    failed = _apply(manifest, files)
    if failed:
        d.ok(t("title"), t("restore_partly") % ", ".join(failed))
    # This person's own Trakt lists, not the main profile's (Kozie Helper 2.7.1).
    if xbmc.getCondVisibility("System.HasAddon(script.streamline.helper)"):
        xbmc.executebuiltin("RunScript(script.streamline.helper,action=newperson)", True)
    skin = _target_skin(manifest)
    if skin and xbmc.getSkinDir() != skin:
        _use_kozie(skin)
    return True


REFRESH = 6 * 3600   # the main profile's setup file follows its changes this often
WATCH = 10           # how often the main profile looks for new profiles (only reads a file's time)


def prepare_profiles():
    """Main profile: set up every other profile that isn't yet (profiles.py). Returns names."""
    if not is_main_profile() or not _on_kozie():
        return []
    master = _path("special://masterprofile")
    try:
        with open(os.path.join(master, "profiles.xml"), encoding="utf-8") as f:
            others = profiles.read_profiles(f.read(), master)
    except (OSError, ET.ParseError):
        return []
    todo = [(n, d) for n, d in others if not os.path.exists(os.path.join(d, profiles.DONE))]
    if not todo:
        return []
    master_db = profiles.addons_db(os.path.join(master, "Database"))
    installed = _installed()
    if not master_db or not installed:
        return []
    data, _ = _make(installed, True, keep_out=archive.trakt_signin)
    manifest, files = archive.open_backup(data)
    done = []
    for name, folder in todo:
        try:
            if profiles.prepare(folder, master_db, manifest, files, xbmc.getSkinDir()):
                done.append(name)
        except (OSError, ET.ParseError, archive.BadBackup, ValueError) as exc:
            xbmc.log("[Kozie Backup] profile %s not set up: %s" % (name, exc), xbmc.LOGWARNING)
        except Exception as exc:  # sqlite3.Error and friends: never take the service down
            xbmc.log("[Kozie Backup] profile %s not set up: %s" % (name, exc), xbmc.LOGWARNING)
    if done:
        xbmcgui.Dialog().notification(t("title"), t("profiles_ready") % ", ".join(done),
                                      xbmcaddon.Addon(ME).getAddonInfo("icon"), 6000)
    return done


def _profiles_time():
    try:
        return os.path.getmtime(os.path.join(_path("special://masterprofile"), "profiles.xml"))
    except OSError:
        return 0


def on_login(monitor):
    """Kozie Backup's service, at every profile login (it stops when the profile logs out).
    Main profile: keeps the setup file fresh and sets up new profiles as soon as they're made.
    Another profile: offers the setup once, for a profile the main one couldn't prepare."""
    if monitor.waitForAbort(8):
        return
    if not is_main_profile():
        try:
            offer_setup()
        except (OSError, RuntimeError, ValueError) as exc:
            xbmc.log("[Kozie Backup] profile setup: %s" % exc, xbmc.LOGDEBUG)
        return
    seen, last_refresh = None, 0
    while True:
        try:
            now = time.time()
            if now - last_refresh >= REFRESH:
                refresh_template()
                last_refresh = now
            stamp = _profiles_time()
            if stamp != seen:
                seen = stamp
                prepare_profiles()
        except (OSError, RuntimeError, ValueError) as exc:
            xbmc.log("[Kozie Backup] profile setup: %s" % exc, xbmc.LOGDEBUG)
        if monitor.waitForAbort(WATCH):
            return


def menu():
    d = xbmcgui.Dialog()
    choices = [t("menu_backup"), t("menu_restore"), t("menu_undo")]
    if not is_main_profile():
        choices.append(t("menu_setup"))
    i = d.select(t("title"), choices)
    if i == 0:
        return back_up()
    if i == 1:
        return restore()
    if i == 2:
        return undo()
    if i == 3:
        return offer_setup(force=True)
    return False
