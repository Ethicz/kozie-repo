# -*- coding: utf-8 -*-
"""Kozie Helper background service.

On start: keeps the touch keymap current, fills in TMDb Helper's sync settings once (only empty
ones), removes players older Kozie versions added, and offers quick setup the first time Kozie's
Home appears. While playing: fetches missing subtitles (setting)."""
import os

import xbmc
import xbmcvfs

from . import kodi, players, subtitles, tmdbh
from .text import addon

SKIN = "skin.streamline"
KEYMAP = "streamline_touch.xml"
OLD_KEYMAPS = ("streamline_remote.xml",)  # Kozie 0.7 (its search screen is gone)


def _install_keymap():
    target_dir = xbmcvfs.translatePath("special://profile/keymaps/")
    changed = False
    for name in OLD_KEYMAPS:
        old = os.path.join(target_dir, name)
        if os.path.exists(old):
            os.remove(old)
            changed = True
    target = os.path.join(target_dir, KEYMAP)
    if addon().getSettingBool("install_keymap"):
        src = os.path.join(xbmcvfs.translatePath(addon().getAddonInfo("path")), "resources", "keymaps", KEYMAP)
        with open(src, "rb") as f:
            new = f.read()
        try:
            with open(target, "rb") as f:
                current = f.read()
        except OSError:
            current = None
        if current != new:
            if not xbmcvfs.exists(target_dir):
                xbmcvfs.mkdirs(target_dir)
            tmp = target + ".tmp"
            with open(tmp, "wb") as f:
                f.write(new)
            os.replace(tmp, target)
            changed = True
    elif os.path.exists(target):
        os.remove(target)
        changed = True
    if changed:
        kodi.builtin("Action(reloadkeymaps)")


class Monitor(xbmc.Monitor):
    def __init__(self):
        super().__init__()
        self.player = Player(self)


class Player(xbmc.Player):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor

    def onAVStarted(self):
        subtitles.on_playback_started(self.monitor)


def run():
    monitor = Monitor()
    try:
        _install_keymap()
    except OSError as exc:
        xbmc.log("[Kozie] keymap install failed: %s" % exc, xbmc.LOGWARNING)
    if not addon().getSettingBool("defaults_done") and kodi.has_addon(tmdbh.TMDB_HELPER):
        tmdbh.set_local_defaults()
        addon().setSettingBool("defaults_done", True)
    if not addon().getSettingBool("pick_source_done") and kodi.has_addon(tmdbh.TMDB_HELPER):
        if tmdbh.always_choose_source():
            addon().setSettingBool("pick_source_done", True)
    try:
        players.cleanup()
    except OSError:
        pass
    settled = 0
    while not monitor.abortRequested():
        if monitor.waitForAbort(1):
            break
        if addon().getSettingBool("wizard_done") or xbmc.getSkinDir() != SKIN:
            continue
        # Offer setup once Kozie's own first start (rows preset, reload) has finished.
        ready = kodi.cond("Window.IsActive(home) + !System.HasModalDialog + Skin.HasSetting(DefaultConfig.InitDone)"
                          " + !Window.IsVisible(1198) + !Player.HasMedia")
        settled = settled + 1 if ready else 0
        if settled == 8:
            kodi.builtin("RunScript(script.streamline.helper,action=wizard)")
            addon().setSettingBool("wizard_done", True)  # offered once; Settings can run it again
