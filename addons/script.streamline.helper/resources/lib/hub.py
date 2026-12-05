# -*- coding: utf-8 -*-
"""Kozie Settings: one screen for everything a viewer changes in Kozie.

Left: sections. Right: the options in the focused section, each with its current state.
OK changes an option; the screen then refreshes its states.

Security: this screen never reads a key, token or password. Trakt state comes from TMDb Helper's
TMDbHelper.TraktIsAuth flag; signing in and out goes through TMDb Helper's own screens."""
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



def _opt(key, label, value="", desc="", state=""):
    return {"key": key, "label": label, "value": value, "desc": desc, "state": state}


def _onoff(on):
    return (t("hub_13"), "on") if on else (t("hub_14"), "off")


# ---------- state readers (flags only, never secrets) ----------

def _wait_for_dialogs(start=5, settle=2, total=300):
    """Wait for another add-on's dialogs (opened by an async RunScript) to appear and close."""
    monitor = xbmc.Monitor()
    for _ in range(start * 10):
        if kodi.cond("System.HasModalDialog") or monitor.waitForAbort(0.1):
            break
    quiet = 0
    for _ in range(total * 10):
        quiet = 0 if kodi.cond("System.HasModalDialog") else quiet + 1
        if quiet >= settle * 10 or monitor.waitForAbort(0.1):
            return


# ---------- sections ----------

def options(section):
    if section == "accounts":
        trakt_on = trakt.connected()
        out = [_opt("trakt", t("hub_15"), t("hub_16") if trakt_on else t("hub_17"),
                    t("hub_18"), "on" if trakt_on else "off")]
        return out
    if section == "playing":
        def player(kind):
            on = tmdbh.has_default_player(kind)
            return (t("hub_19"), "on") if on else (t("hub_20"), "off")
        mv, ms = player("movie")
        tv, ts = player("tv")
        # TMDb Helper's own default-player setting, through its own picker: one setting, not a copy.
        out = [_opt("player_movie", t("hub_21"), mv, t("hub_22"), ms),
               _opt("player_tv", t("hub_23"), tv, t("hub_24"), ts)]
        if subtitles.a4k_installed():
            out.append(_opt("subs_service", t("hub_25"), "a4kSubtitles",
                            t("hub_26"), "on"))
        else:
            out.append(_opt("subs_service", t("hub_25"), t("hub_27"),
                            t("hub_28"), "warn"))
        a, s = _onoff(xbmcaddon.Addon(HELPER).getSettingBool("auto_subtitles"))
        out.append(_opt("auto_subs", t("hub_29"), a,
                        t("hub_30"), s))
        return out
    if section == "rows":
        return [_opt("rows", t("hub_31"), "", t("hub_32")),
                _opt("lists", t("hub_33"), "", t("hub_34")),
                _opt("export", t("hub_35"), "", t("hub_36")),
                _opt("import", t("hub_37"), "", t("hub_38"))]
    if section == "look":
        b, bs = _onoff(appearance.big_text_on())
        c, cs = _onoff(appearance.high_contrast_on())
        m, ms = _onoff(appearance.reduce_motion_on())
        size, _ = appearance.subtitle_size()
        n = subtitles.line_limit()
        out = [_opt("subsize", t("hub_39"), appearance.size_label(size), t("hub_40")),
               _opt("sublines", t("hub_41"), (t("hub_42") % n) if n else t("hub_43"),
                    t("hub_44")),
               _opt("bigtext", t("hub_45"), b, t("hub_46"), bs),
               _opt("contrast", t("hub_47"), c, t("hub_48"), cs),
               _opt("motion", t("hub_49"), m, t("hub_50"), ms)]
        if appearance.all_languages_available():
            a, as_ = _onoff(appearance.all_languages_on())
            out.append(_opt("alllang", t("hub_51"), a,
                            t("hub_52"), as_))
        return out
    if section == "more":
        out = [_opt("wizard", t("hub_53"), "", t("hub_54")),
               _opt("suite", t("hub_57"), "", t("hub_58"))]
        out.append(_opt("helper_settings", t("hub_59"), "", t("hub_60")))
        out.append(_opt("backup", t("hub_61"), "", t("hub_62")))
        return out
    if section == "kodi":
        return [_opt("kodi_settings", t("hub_63"), "", t("hub_64")),
                _opt("addons", t("hub_65"), "", t("hub_66")),
                _opt("power", t("hub_67"), "", t("hub_68"))]
    return []


# Options that reload the skin, restart setup or open a window of Kodi's own (which this
# screen, a dialog, would cover): the screen closes first, then they run.
CLOSE_FIRST = ("bigtext", "contrast", "alllang", "wizard", "suite", "kodi_settings", "addons", "power")


def run(key):
    """Do one option. Returns nothing; the screen refreshes states afterwards."""
    from . import menu
    d = xbmcgui.Dialog()
    if key == "trakt":
        if trakt.connected():
            i = d.select(t("hub_69"), [t("hub_70"), t("hub_71")])
            if i == 0:
                wizard.choose_lists()
            elif i == 1:
                kodi.builtin("RunScript(%s,revoke_trakt)" % tmdbh.TMDB_HELPER)
                _wait_for_dialogs()
        else:
            menu.trakt_and_lists()
    elif key == "subs_service":
        if subtitles.a4k_installed():
            xbmcaddon.Addon(subtitles.A4K).openSettings()
        elif subtitles.install_a4k():
            subtitles.use_a4k_by_default()
    elif key == "auto_subs":
        a = xbmcaddon.Addon(HELPER)
        a.setSettingBool("auto_subtitles", not a.getSettingBool("auto_subtitles"))
    elif key == "player_movie":
        tmdbh.choose_default_player("movie")
    elif key == "player_tv":
        tmdbh.choose_default_player("tv")
    elif key == "rows":
        rows.run()
    elif key == "lists":
        wizard.choose_lists()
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
    elif key == "sublines":
        choices = [32, 36, 42, 48, 0]
        names = [t("hub_42") % c if c else t("hub_43") for c in choices]
        current = subtitles.line_limit()
        i = d.select(t("hub_41"), names, preselect=choices.index(current) if current in choices else 2)
        if i >= 0:
            xbmcaddon.Addon(HELPER).setSettingInt("subs_line_chars", choices[i])
    elif key == "bigtext":
        menu.big_text()
    elif key == "contrast":
        menu.high_contrast()
    elif key == "alllang":
        appearance.set_all_languages(not appearance.all_languages_on())
    elif key == "motion":
        menu.reduce_motion()
    elif key == "wizard":
        wizard.run()
    elif key == "suite":
        from . import suite
        suite.show()
    elif key == "helper_settings":
        xbmcaddon.Addon(HELPER).openSettings()
    elif key == "kodi_settings":
        xbmc.executebuiltin("ActivateWindow(settings)")
    elif key == "addons":
        xbmc.executebuiltin("ActivateWindow(addonbrowser)")
    elif key == "backup":
        if kodi.has_addon("script.kozie.backup"):
            xbmc.executebuiltin("RunScript(script.kozie.backup)")
        else:
            xbmc.executebuiltin("InstallAddon(script.kozie.backup)")
    elif key == "power":
        xbmc.executebuiltin("ActivateWindow(shutdownmenu)")


class Hub(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.section = 0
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
            self.close()
            return
        run(key)
        self.fill(keep=True)
        # Refilling the focused list can drop focus to the sections; stay on the option.
        self.setFocusId(200)


def open_hub(section=0):
    path = xbmcaddon.Addon(HELPER).getAddonInfo("path")
    win = Hub("KozieSettings.xml", path, "Default", "1080i")
    win.section = section if 0 <= section < len(SECTIONS) else 0
    win.doModal()
    after = win.after
    del win
    if after:
        run(after)
