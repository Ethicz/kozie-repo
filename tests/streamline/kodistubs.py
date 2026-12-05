# -*- coding: utf-8 -*-
"""Minimal fake Kodi Python modules so Streamline Helper logic can be unit tested without
Kodi. Only what the helper uses is implemented. Skin strings/bools live in SKIN."""
import os
import re
import sys
import tempfile
import types

SKIN = {}
BUILTINS = []
CONDITIONS = {}
PROFILE = tempfile.mkdtemp(prefix="sl-test-")


def _split_params(s):
    out, cur, q, i = [], "", False, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] in '"\\':
            cur += s[i + 1]
            i += 2
            continue
        if ch == '"':
            q = not q
        elif ch == "," and not q:
            out.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    out.append(cur)
    return out


def executebuiltin(cmd, wait=False):
    BUILTINS.append(cmd)
    m = re.match(r"(\w[\w.]*)\((.*)\)$", cmd, re.S)
    if not m:
        return
    name, args = m.group(1).lower(), _split_params(m.group(2))
    if name == "skin.setstring":
        SKIN[args[0]] = args[1]
    elif name == "skin.reset":
        SKIN.pop(args[0], None)
    elif name == "skin.setbool":
        SKIN[args[0]] = (args[1] if len(args) > 1 else "true") == "true"


def getInfoLabel(label):
    m = re.match(r"Skin\.String\((.*)\)$", label)
    if m:
        v = SKIN.get(m.group(1), "")
        return v if isinstance(v, str) else ""
    return ""


def getCondVisibility(expr):
    m = re.match(r"Skin\.HasSetting\((.*)\)$", expr)
    if m:
        return bool(SKIN.get(m.group(1)) is True)
    return CONDITIONS.get(expr, False)


class Monitor:
    def abortRequested(self):
        return False

    def waitForAbort(self, t=0):
        return False


class Window:
    PROPS = {}

    def __init__(self, wid=10000):
        self.wid = wid

    def setProperty(self, k, v):
        Window.PROPS[(self.wid, k)] = v

    def getProperty(self, k):
        return Window.PROPS.get((self.wid, k), "")

    def clearProperty(self, k):
        Window.PROPS.pop((self.wid, k), None)


class WindowXMLDialog:
    """Base for custom dialogs (Kozie Settings); does nothing here."""

    def __init__(self, *args, **kwargs):
        pass


class Addon:
    STORE = {}  # settings shared by add-on id, like Kodi
    INFO = {}  # optional per add-on getAddonInfo overrides: {addon_id: {"path": ..., "version": ...}}

    def __init__(self, addon_id=None):
        self.addon_id = addon_id or "script.streamline.helper"
        self.settings = Addon.STORE.setdefault(self.addon_id, {})

    def getSettingString(self, key):
        return str(self.settings.get(key, ""))

    def setSettingString(self, key, value):
        self.settings[key] = value

    def getAddonInfo(self, key):
        info = {"profile": PROFILE, "path": os.path.dirname(__file__), "version": "0.1.0"}
        info.update(Addon.INFO.get(self.addon_id, {}))
        return info.get(key, "")

    def getLocalizedString(self, sid):
        return ""

    def getSettingBool(self, key):
        return bool(self.settings.get(key))

    def setSettingBool(self, key, value):
        self.settings[key] = value

    def setSetting(self, key, value):
        self.settings[key] = value

    def getSetting(self, key):
        return str(self.settings.get(key, ""))


def install():
    xbmc = types.ModuleType("xbmc")
    xbmc.executebuiltin = executebuiltin
    xbmc.getInfoLabel = getInfoLabel
    xbmc.getCondVisibility = getCondVisibility
    xbmc.log = lambda *a, **k: None
    xbmc.LOGDEBUG, xbmc.LOGINFO, xbmc.LOGWARNING, xbmc.LOGERROR = 0, 1, 2, 3
    xbmc.Monitor = Monitor
    xbmc.Player = type("Player", (), {"__init__": lambda self, *a, **k: None, "isPlayingVideo": lambda self: False})
    xbmc.executeJSONRPC = lambda s: '{"result": {}}'
    xbmc.sleep = lambda ms: None
    xbmc.getLocalizedString = lambda sid: {16026: "That didn't play"}.get(sid, "")
    xbmc.getSkinDir = lambda: "skin.streamline"
    xbmcaddon = types.ModuleType("xbmcaddon")
    xbmcaddon.Addon = Addon
    xbmcvfs = types.ModuleType("xbmcvfs")
    xbmcvfs.translatePath = lambda p: p
    xbmcvfs.exists = os.path.exists
    xbmcvfs.mkdirs = lambda p: os.makedirs(p, exist_ok=True)
    xbmcgui = types.ModuleType("xbmcgui")
    xbmcgui.NOTIFICATION_INFO = "info"
    xbmcgui.INPUT_NUMERIC = 1
    xbmcgui.ALPHANUM_HIDE_INPUT = 2
    xbmcgui.Dialog = object
    xbmcgui.Window = Window
    xbmcgui.ListItem = object
    xbmcgui.DialogProgress = object
    xbmcgui.WindowXMLDialog = WindowXMLDialog
    xbmcgui.ControlList = object
    xbmcgui.getCurrentWindowDialogId = lambda: 9999
    xbmcplugin = types.ModuleType("xbmcplugin")
    for name, mod in dict(xbmc=xbmc, xbmcaddon=xbmcaddon, xbmcvfs=xbmcvfs, xbmcgui=xbmcgui,
                          xbmcplugin=xbmcplugin).items():
        sys.modules[name] = mod
