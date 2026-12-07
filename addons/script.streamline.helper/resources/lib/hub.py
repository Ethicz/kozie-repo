# -*- coding: utf-8 -*-
"""Kozie Settings: one screen for everything a viewer changes in Kozie.

Left: sections. Right: the options in the focused section, each with its current state.
OK changes an option; the screen then refreshes its states.

Security: this screen never reads a key, token or password. Trakt state comes from TMDb Helper's
TMDbHelper.TraktIsAuth flag; signing in and out goes through TMDb Helper's own screens."""
import time

import xbmc
import xbmcaddon
import xbmcgui

from . import appearance, kodi, rows, subtitles, tmdbh, trakt, wizard
from .text import t

HELPER = "script.streamline.helper"
ICON = "special://skin/extras/icons/%s.png"

SECTIONS = (
    ("accounts", t("hub_01"), t("hub_02"), "user-lock"),
    ("playing", t("hub_03"), t("hub_04"), "circle-play"),
    ("rows", t("hub_05"), t("hub_06"), "rectangle-list"),
    ("look", t("hub_07"), t("hub_08"), "palette"),
    ("more", t("hub_09"), t("hub_10"), "gears"),
    ("kodi", t("hub_11"), t("hub_12"), "sliders"),
)



def _opt(key, label, value="", desc="", state="", switch=""):
    """One option. state: "warn" paints the value red. switch: "on" or "off" draws a switch
    instead of the value (the skin reads this, never the words, so a translation can't break
    it)."""
    return {"key": key, "label": label, "value": value, "desc": desc, "state": state, "switch": switch}


def homerows_ready():
    from . import homerows
    return homerows.ready_on()


def _toggle(key, label, on, desc):
    return _opt(key, label, t("hub_13") if on else t("hub_14"), desc, switch="on" if on else "off")


def _version(addon_id):
    try:
        return xbmcaddon.Addon(addon_id).getAddonInfo("version")
    except RuntimeError:
        return ""


# ---------- sections ----------

def options(section):
    if section == "accounts":
        trakt_on = trakt.connected()
        out = [_opt("trakt", t("hub_15"), t("hub_16") if trakt_on else t("hub_17"),
                    t("hub_18"), "" if trakt_on else "warn")]
        out.append(_opt("profiles", t("prof_label"), kodi.info("System.ProfileName"), t("prof_desc")))
        out.append(_opt("avatar", t("avatar_title"), "", t("avatar_desc")))
        return out
    if section == "playing":
        def player(kind):
            name = tmdbh.default_player_name(kind)
            return name or t("hub_20")
        # TMDb Helper's own default-player setting, through its own picker: one setting, not a copy.
        out = [_opt("player_movie", t("hub_21"), player("movie"), t("hub_22")),
               _opt("player_tv", t("hub_23"), player("tv"), t("hub_24"))]
        if subtitles.a4k_installed():
            out.append(_opt("subs_service", t("hub_25"), "a4kSubtitles", t("hub_26")))
        else:
            out.append(_opt("subs_service", t("hub_25"), t("hub_27"), t("hub_28"), "warn"))
        out.append(_toggle("auto_subs", t("hub_29"),
                           xbmcaddon.Addon(HELPER).getSettingBool("auto_subtitles"),
                           t("hub_30") if kodi.kozie_player() else t("auto_subs_fuse")))
        return out
    if section == "rows":
        from . import mylists
        if trakt.connected():
            lists = _opt("lists", t("hub_33"), "", t("hub_34"))
            mine = _opt("mylist", t("ml_label"), mylists.count_label(), t("ml_desc"))
        else:
            lists = _opt("lists", t("hub_33"), t("lists_signin_first"), t("hub_34"))
            mine = _opt("mylist", t("ml_label"), t("lists_signin_first"), t("ml_desc"))
        return [_opt("rows", t("hub_31"), "", t("hub_32")),
                lists,
                mine,
                _toggle("ready", t("ready_label"), homerows_ready(), t("ready_desc")),
                _opt("defaults", t("rows_defaults"), "", t("rows_defaults_desc")),
                _opt("export", t("hub_35"), "", t("hub_36")),
                _opt("import", t("hub_37"), "", t("hub_38"))]
    if section == "look":
        size, _ = appearance.subtitle_size()
        out = []
        if kodi.fuse_player():
            from . import playercolors
            out += [_opt("player_highlight", t("player_highlight"), playercolors.highlight_label(),
                         t("player_highlight_desc")),
                    _opt("player_progress", t("player_progress"), playercolors.progress_label(),
                         t("player_progress_desc"))]
        out += [_opt("subsize", t("hub_39"), appearance.size_label(size), t("hub_40")),
               _toggle("bigtext", t("hub_45"), appearance.big_text_on(), t("hub_46")),
               _toggle("contrast", t("hub_47"), appearance.high_contrast_on(), t("hub_48")),
               _toggle("motion", t("hub_49"), appearance.reduce_motion_on(), t("hub_50")),
               _toggle("cinematic", t("cine_motion"), appearance.cinematic_motion_on(), t("cine_motion_desc"))]
        if appearance.all_languages_available():
            out.append(_toggle("alllang", t("hub_51"), appearance.all_languages_on(), t("hub_52")))
        return out
    if section == "more":
        return [_opt("updates", t("suite_updates"), "%s %s" % ("Kozie Fuse" if xbmc.getSkinDir() == kodi.FUSE_SKIN else "Kozie", _version(kodi.skin_id())), t("upd_desc")),
                _opt("wizard", t("hub_53"), "", t("hub_54")),
                _opt("backup", t("hub_61"), "", t("hub_62")),
                _opt("pictures", t("pictures_clear"), "", t("pictures_clear_desc")),
                _opt("addons", t("hub_65"), "", t("hub_66")),
                _opt("log", t("log_title"), "", t("log_desc")),
                _opt("logsend", t("send_title"), "", t("send_desc")),
                _opt("suite", t("hub_57"), "", t("hub_58"))]
    if section == "kodi":
        return [_opt("kodi_settings", t("hub_63"), "", t("hub_64")),
                _opt("power", t("hub_67"), "", t("hub_68"))]
    return []


# Options that reload the skin, or open a window of Kodi's own (which this screen, a dialog,
# would cover): the screen closes first, they run, and Kozie Settings opens again where she
# was once she is back (open_hub). Everything else runs on top of the screen.
RELOADS = ("bigtext", "contrast", "alllang")
KODI_WINDOWS = {"kodi_settings": "ActivateWindow(settings)",
                "addons": "ActivateWindow(addonbrowser)",
                "profiles": "ActivateWindow(profiles)",
                "power": "ActivateWindow(shutdownmenu)"}
CLOSE_FIRST = RELOADS + ("wizard",) + tuple(KODI_WINDOWS)


def run(key):
    """Do one option. Returns nothing; the screen refreshes states afterwards."""
    from . import menu
    d = xbmcgui.Dialog()
    if key == "trakt":
        if trakt.connected():
            # Which Trakt lists show on Home lives in Home rows; here, only signing out.
            # Back or "Stay signed in" (focused) keep her signed in; only "Sign out" signs out.
            if d.yesno(t("hub_15"), t("trakt_signed_in"), nolabel=t("trakt_stay"), yeslabel=t("hub_71"),
                       **_focus_no()):
                kodi.run_and_wait("RunScript(%s,revoke_trakt)" % tmdbh.TMDB_HELPER)
        else:
            menu.connect_trakt()
    elif key == "subs_service":
        if subtitles.a4k_installed():
            d.ok(t("hub_25"), t("subs_service_note"))
        elif subtitles.install_a4k():
            subtitles.use_a4k_by_default()
            subtitles.one_searcher()
    elif key == "auto_subs":
        a = xbmcaddon.Addon(HELPER)
        a.setSettingBool("auto_subtitles", not a.getSettingBool("auto_subtitles"))
        if kodi.kozie_player():
            subtitles.one_searcher()
        else:   # Kozie Fuse: the switch is a4kSubtitles' own automatic search
            subtitles.set_a4k_auto_search(a.getSettingBool("auto_subtitles"))
    elif key == "player_movie":
        tmdbh.choose_default_player("movie")
    elif key == "player_tv":
        tmdbh.choose_default_player("tv")
    elif key == "rows":
        rows.run()
    elif key == "ready":
        from . import homerows
        xbmcaddon.Addon("script.streamline.helper").setSettingBool(homerows.READY_SETTING, not homerows.ready_on())
        homerows.publish_all()
    elif key == "defaults":
        from . import homerows
        if d.yesno(t("rows_defaults"), t("rows_defaults_ask")) and homerows.load_defaults():
            kodi.notify(t("rows_defaults_done"))
    elif key == "lists":
        if trakt.connected() or menu.connect_trakt():
            wizard.choose_lists()
    elif key == "mylist":
        if trakt.connected() or menu.connect_trakt():
            from . import mylists
            mylists.seed_once()
            mylists.choose()
    elif key == "export":
        menu.export_rows()
    elif key == "import":
        menu.import_rows()
    elif key == "subsize":
        names = [n for n, _ in appearance.SUBTITLE_SIZES]
        current, _ = appearance.subtitle_size()
        i = d.select(t("hub_39"), appearance.size_labels(), preselect=names.index(current) if current in names else 1)
        if i >= 0:
            appearance.set_subtitle_size(appearance.SUBTITLE_SIZES[i][1])
    elif key == "player_highlight":
        from . import playercolors
        playercolors.choose_highlight()
    elif key == "player_progress":
        from . import playercolors
        playercolors.choose_progress()
    elif key == "bigtext":
        menu.big_text()
    elif key == "contrast":
        menu.high_contrast()
    elif key == "alllang":
        appearance.set_all_languages(not appearance.all_languages_on())
    elif key == "motion":
        menu.reduce_motion()
    elif key == "cinematic":
        appearance.set_cinematic_motion(not appearance.cinematic_motion_on())
    elif key == "wizard":
        wizard.run()
    elif key == "updates":
        from . import suite
        suite.check_updates()
    elif key == "log":
        from . import logview
        logview.show()
    elif key == "avatar":
        from . import avatars
        avatars.choose()
    elif key == "logsend":
        from . import logview
        logview.send()
    elif key == "suite":
        from . import suite
        suite.show()
    elif key in KODI_WINDOWS:
        xbmc.executebuiltin(KODI_WINDOWS[key])
    elif key == "pictures":
        from . import upkeep
        removed = upkeep.tidy_pictures(days=upkeep.CLEAR_NOW_DAYS)
        kodi.notify((t("pictures_cleared") % removed) if removed else t("pictures_tidy"), t("pictures_clear"))
    elif key == "backup":
        if kodi.has_addon("script.kozie.backup"):
            xbmc.executebuiltin("RunScript(script.kozie.backup)")
        else:
            xbmc.executebuiltin("InstallAddon(script.kozie.backup)")


def _focus_no():
    no = getattr(xbmcgui, "DLG_YESNO_NO_BTN", None)   # Kodi 20+: which button has focus
    return {"defaultbutton": no} if no is not None else {}


class Hub(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.section = 0
        self.option = -1      # >= 0: open with this option focused (coming back from an action)
        self.after = None

    def onInit(self):
        items = []
        for key, label, about, icon in SECTIONS:
            li = xbmcgui.ListItem(label)
            li.setArt({"icon": ICON % icon})
            li.setProperty("section", key)   # Kozie 2 picks its own icon from this
            items.append(li)
        menu = self.getControl(100)
        menu.reset()
        menu.addItems(items)
        menu.selectItem(self.section)
        self.fill()
        if self.option >= 0:
            lst = self.getControl(200)
            lst.selectItem(max(0, min(self.option, lst.size() - 1)))
            self.setFocusId(200)
        else:
            self.setFocusId(100)

    def fill(self, keep=None):
        key, label, about, _ = SECTIONS[self.section]
        self.setProperty("Kozie.Section", label)
        self.setProperty("Kozie.SectionAbout", about)
        lst = self.getControl(200)
        pos = lst.getSelectedPosition() if keep else 0
        lst.reset()
        out = []
        for o in options(key):
            li = xbmcgui.ListItem(o["label"], o["value"])
            li.setProperty("desc", o["desc"])
            li.setProperty("state", o["state"])
            li.setProperty("switch", o["switch"])
            li.setProperty("key", o["key"])
            out.append(li)
        lst.addItems(out)
        if out:
            lst.selectItem(max(0, min(pos, len(out) - 1)))

    def _section_moved(self):
        try:
            pos = self.getControl(100).getSelectedPosition()
        except RuntimeError:
            return
        if 0 <= pos < len(SECTIONS) and pos != self.section:
            self.section = pos
            self.fill()

    def onAction(self, action):
        if action.getId() in (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK):
            # Back steps out of the options to the sections first, as every TV app does;
            # Back on the sections closes. The Menu key always closes.
            if action.getId() == xbmcgui.ACTION_NAV_BACK and self.getFocusId() == 200:
                self.setFocusId(100)
                return
            self.close()
            return
        if self.getFocusId() == 100:
            xbmc.sleep(40)  # let the list move first
            self._section_moved()

    def onClick(self, control_id):
        if control_id == 100:
            self._section_moved()
            self.setFocusId(200)
            return
        if control_id != 200:
            return
        item = self.getControl(200).getSelectedItem()
        key = item.getProperty("key") if item else ""
        if not key:
            return
        if key in CLOSE_FIRST:
            self.after = key
            self.option = self.getControl(200).getSelectedPosition()
            self.close()
            return
        run(key)
        self.fill(keep=True)
        # Refilling the focused list can drop focus to the sections; stay on the option.
        self.setFocusId(200)


TOKEN = "Kozie.Hub.Token"     # Home window property: the newest Kozie Settings session
COMING_BACK = 3600            # stop waiting to reopen after an hour


def _back_from(key, origin, token, monitor):
    """After an option that closed Kozie Settings: True when Kozie Settings should open again.
    Skin reloads and setup: as soon as they are done. Kodi's own windows: once she backs out of
    them to where she opened Kozie Settings from. Not when she went somewhere else (Home key,
    a video), opened Kozie Settings again herself, or Kodi is closing."""
    if key in RELOADS or key == "wizard":
        # Kodi reloads the skin a moment after a look change; wait for it to settle.
        return not monitor.waitForAbort(2)
    if key not in KODI_WINDOWS:
        return True
    home = xbmcgui.Window(10000)
    opened = False
    for i in range(int(COMING_BACK / 0.5)):
        if monitor.waitForAbort(0.5) or home.getProperty(TOKEN) != token:
            return False
        if kodi.cond("Player.HasVideo"):
            return False
        here = xbmcgui.getCurrentWindowId()
        dialog = kodi.top_dialog()
        if key == "power":
            if dialog not in (9999, None) and dialog != origin[1]:
                opened = True
            elif opened or i > 10:
                return True
            continue
        if not opened:
            opened = here != origin[0]
            if not opened and i > 10:
                return False      # it never opened
            continue
        if here == origin[0] and dialog in (9999, None, origin[1]):
            return True
        if here == 10000 and origin[0] != 10000:
            return False          # she pressed Home
    return False


def open_hub(section=0, option=-1):
    path = xbmcaddon.Addon(HELPER).getAddonInfo("path")
    token = str(time.time())
    home = xbmcgui.Window(10000)
    home.setProperty(TOKEN, token)
    monitor = xbmc.Monitor()
    while True:
        origin = (xbmcgui.getCurrentWindowId(), kodi.top_dialog())
        win = Hub("KozieSettings.xml", path, "Default", "1080i")
        win.section = section if 0 <= section < len(SECTIONS) else 0
        win.option = option
        win.doModal()
        after, section, option = win.after, win.section, win.option
        del win
        if not after:
            return
        # Kodi refuses to open a window while a dialog is still closing: let this one go first.
        for _ in range(40):
            if not kodi.cond("System.HasActiveModalDialog") or monitor.waitForAbort(0.05):
                break
        run(after)
        if not _back_from(after, origin, token, monitor) or home.getProperty(TOKEN) != token:
            return
