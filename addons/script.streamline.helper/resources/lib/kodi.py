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


PLAYBACK = "plugin.video.kozie"  # optional: Kozie works without it


def playback_enabled():
    return cond("System.AddonIsEnabled(%s)" % PLAYBACK)


def info(label):
    return xbmc.getInfoLabel(label)


def _quote(value):
    """Quote a value for a Kodi built-in so commas, parentheses and quotes survive."""
    value = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return '"%s"' % value


def get_skin_string(name):
    return xbmc.getInfoLabel("Skin.String(%s)" % name)


def set_skin_string(name, value):
    value = value or ""
    if get_skin_string(name) == value:
        return False
    if value:
        xbmc.executebuiltin("Skin.SetString(%s,%s)" % (name, _quote(value)))
    else:
        xbmc.executebuiltin("Skin.Reset(%s)" % name)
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


def jsonrpc(method, params=None):
    req = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        req["params"] = params
    resp = json.loads(xbmc.executeJSONRPC(json.dumps(req)))
    if "error" in resp:
        raise RuntimeError("%s: %s" % (method, resp["error"].get("message")))
    return resp.get("result", {})


def wait_while_window_open(window, monitor=None, timeout=1800):
    """Block until the user leaves a window we opened for them (guided flows)."""
    monitor = monitor or xbmc.Monitor()
    # give Kodi a moment to open it
    for _ in range(30):
        if cond("Window.IsActive(%s)" % window) or monitor.waitForAbort(0.1):
            break
    waited = 0.0
    while cond("Window.IsActive(%s)" % window) and waited < timeout:
        if monitor.waitForAbort(0.5):
            return False
        waited += 0.5
    return True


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


def is_tv():
    """Anything that isn't a phone or tablet: TV boxes, PCs on a TV."""
    return not is_touch_device()
