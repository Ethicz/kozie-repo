# -*- coding: utf-8 -*-
"""Thin, safe wrappers around Kodi APIs used by the helper."""
import json
import re

import xbmc
import xbmcgui


def cond(expr):
    return bool(xbmc.getCondVisibility(expr))


def has_addon(addon_id):
    return cond("System.HasAddon(%s)" % addon_id)


def info(label):
    return xbmc.getInfoLabel(label)


def _quote(value):
    """Quote a value for a Kodi built-in so commas, parentheses and quotes survive."""
    value = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return '"%s"' % value


def get_skin_string(name):
    return xbmc.getInfoLabel("Skin.String(%s)" % name)


def set_skin_string(name, value, force=False):
    """Set a skin string, or clear it for an empty value. Waits until Kodi has applied it: a
    queued change would still read as the old value, so a second pass right after could skip a
    string that was about to change and leave the old one behind (two rows under one title,
    Kozie 2.5). force: set it even when it already reads the same."""
    value = value or ""
    if not force and get_skin_string(name) == value:
        return False
    if value:
        xbmc.executebuiltin("Skin.SetString(%s,%s)" % (name, _quote(value)), True)
    else:
        xbmc.executebuiltin("Skin.Reset(%s)" % name, True)
    return True


def set_skin_bool(name, value):
    if cond("Skin.HasSetting(%s)" % name) == bool(value):
        return
    if value:
        xbmc.executebuiltin("Skin.SetBool(%s)" % name)
    else:
        xbmc.executebuiltin("Skin.Reset(%s)" % name)


def builtin(cmd, wait=False):
    xbmc.executebuiltin(cmd, wait)


def top_dialog():
    """The id of the dialog on top (9999: none)."""
    return xbmcgui.getCurrentWindowDialogId()


def run_and_wait(cmd, appear=5, settle=3, total=600, done=None):
    """Start another add-on's step (RunScript, InstallAddon...) and wait until it has finished:
    its screens open on top of whatever is showing now (given up to `appear` seconds), then
    nothing has been on top of that for `settle` seconds, or done() says it is finished.
    Kodi runs such steps in the background, so without this the next screen would cover theirs.
    Returns done() when given, else True (False if Kodi is shutting down)."""
    base = top_dialog()
    xbmc.executebuiltin(cmd)
    return wait_for_dialogs(base, appear, settle, total, done)


def wait_for_dialogs(base, appear=5, settle=3, total=600, done=None):
    """The waiting half of run_and_wait; base is the dialog that was on top before."""
    monitor = xbmc.Monitor()
    for _ in range(int(appear * 10)):
        if (done and done()) or top_dialog() != base:
            break
        if monitor.waitForAbort(0.1):
            return False
    quiet = 0
    for _ in range(int(total * 10)):
        if done and done():
            return True
        quiet = 0 if top_dialog() != base else quiet + 1
        if quiet >= settle * 10:
            break
        if monitor.waitForAbort(0.1):
            return False
    return bool(done()) if done else True


def jsonrpc(method, params=None):
    req = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        req["params"] = params
    resp = json.loads(xbmc.executeJSONRPC(json.dumps(req)))
    if "error" in resp:
        raise RuntimeError("%s: %s" % (method, resp["error"].get("message")))
    return resp.get("result", {})



def notify(message, heading="Kozie", ms=4000, icon=xbmcgui.NOTIFICATION_INFO):
    xbmcgui.Dialog().notification(heading, message, icon, ms)


_URL_CRED = re.compile(r"(://)([^/\s:@]+):([^@\s/]+)@")
_QUERY = re.compile(r"(https?://[^\s?#]+)\?[^\s]*", re.I)
_SECRETS = re.compile(r"((?:password|passwd|pass|token|key|username|user)=)[^&\s]+", re.I)


def redact(text):
    """Hide credentials, tokens and query strings before anything is logged or shown.
    Spec 13/14: treat playlist URLs and tokens as secrets."""
    text = _URL_CRED.sub(r"\1***:***@", text)
    text = _SECRETS.sub(r"\1***", text)
    text = _QUERY.sub(r"\1?***", text)
    return text


LEANBACK = ("/system/etc/permissions/android.software.leanback.xml",
            "/vendor/etc/permissions/android.software.leanback.xml",
            "/product/etc/permissions/android.software.leanback.xml")


def is_android_tv():
    """Android TV / Google TV / Shield: these declare Android's TV ("leanback") feature."""
    import os
    return cond("System.Platform.Android") and any(os.path.exists(p) for p in LEANBACK)


def is_touch_device():
    """Phones and tablets (Android that isn't a TV box, or iOS)."""
    return cond("System.Platform.IOS") or (cond("System.Platform.Android") and not is_android_tv())



KOZIE_SKIN = "skin.streamline"
FUSE_SKIN = "skin.kozie.fuse"
KOZIE_SKINS = (KOZIE_SKIN, FUSE_SKIN)


def on_kozie():
    """True while one of Kozie's skins is in use: Kozie, or Kozie Fuse (Kozie's screens with
    Arctic Fuse 3's player). Rows, pages, profiles and settings work the same in both."""
    return xbmc.getSkinDir() in KOZIE_SKINS


FUSE_PLAYER_MARKER = "special://skin/1080i/Kozie_FusePlayer.xml"


def fuse_player():
    """True when the Kozie skin in use has Arctic Fuse 3's player (Kozie 2.7 and later, and
    Kozie Fuse). Its build leaves a marker file in the skin (tools/fuse/make_fuse.py)."""
    if not on_kozie():
        return False
    try:
        import xbmcvfs
        return bool(xbmcvfs.exists(FUSE_PLAYER_MARKER))
    except (ImportError, RuntimeError):
        return False


def kozie_player():
    """True while Kozie's own player is in use (Kozie up to 2.6). With Arctic Fuse 3's player,
    Fuse and Kodi handle subtitles, audio and the player screens, so none of Kozie's subtitle
    handling, lift or player info runs."""
    return on_kozie() and not fuse_player()


def on_fuse():
    """Arctic Fuse 3's player is in use (Kozie 2.7+, or Kozie Fuse)."""
    return fuse_player()


def skin_id():
    """The Kozie skin in use, or Kozie when another skin is."""
    current = xbmc.getSkinDir()
    return current if current in KOZIE_SKINS else KOZIE_SKIN
