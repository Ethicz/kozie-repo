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

HELPER = "script.streamline.helper"
ICON = "special://skin/extras/icons/%s.png"

SECTIONS = (
    ("accounts", "Accounts", "Sign in to Trakt.", "user-lock"),
    ("playing", "Playing", "What happens when you press Play.", "circle-play"),
    ("rows", "Home rows", "Choose what shows up on Home.", "rectangle-list"),
    ("look", "Look", "Text size, contrast and motion.", "palette"),
    ("more", "More", "Setup, backups and advanced options.", "gears"),
    ("kodi", "Kodi", "Kodi's own settings, add-ons and power.", "sliders"),
)



def _opt(key, label, value="", desc="", state=""):
    return {"key": key, "label": label, "value": value, "desc": desc, "state": state}


def _onoff(on):
    return ("On", "on") if on else ("Off", "off")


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
        out = [_opt("trakt", "Trakt", "Connected" if trakt_on else "Not connected",
                    "Watched history, watchlists and your own lists.", "on" if trakt_on else "off")]
        return out
    if section == "playing":
        def player(kind):
            on = tmdbh.has_default_player(kind)
            return ("Set", "on") if on else ("Ask every time", "off")
        mv, ms = player("movie")
        tv, ts = player("tv")
        # TMDb Helper's own default-player setting, through its own picker: one setting, not a copy.
        out = [_opt("player_movie", "Movies play with", mv, "TMDb Helper's player for movies.", ms),
               _opt("player_tv", "Episodes play with", tv, "TMDb Helper's player for episodes.", ts)]
        if subtitles.a4k_installed():
            out.append(_opt("subs_service", "Subtitles from", "a4kSubtitles",
                            "Kozie's recommended subtitle service.", "on"))
        else:
            out.append(_opt("subs_service", "Subtitles from", "Not set up",
                            "Add a4kSubtitles, Kozie's recommended subtitle service.", "warn"))
        a, s = _onoff(xbmcaddon.Addon(HELPER).getSettingBool("auto_subtitles"))
        out.append(_opt("auto_subs", "Find subtitles by themselves", a,
                        "When a video has none in your language, Kozie loads them for you.", s))
        return out
    if section == "rows":
        return [_opt("rows", "Edit Home rows", "", "Add, remove, rename and reorder rows."),
                _opt("lists", "Trakt lists on Home", "", "Pick which of your Trakt lists show up."),
                _opt("export", "Save my rows to a file", "", "A backup you can load on another device."),
                _opt("import", "Load rows from a file", "", "Use a backup you saved before.")]
    if section == "look":
        b, bs = _onoff(appearance.big_text_on())
        c, cs = _onoff(appearance.high_contrast_on())
        m, ms = _onoff(appearance.reduce_motion_on())
        size, _ = appearance.subtitle_size()
        n = subtitles.line_limit()
        out = [_opt("subsize", "Subtitle size", size, "Small, Medium, Large or Extra large. Also in the player's Subtitles list."),
               _opt("sublines", "Subtitle line length", ("%d characters" % n) if n else "As the file has it",
                    "Subtitles Kozie finds are rewrapped so no line is longer. 42 is the usual rule."),
               _opt("bigtext", "Bigger text", b, "Makes every word on screen larger. Kodi reloads the screen.", bs),
               _opt("contrast", "High contrast", c, "Stronger colours for easier reading. Kodi reloads the screen.", cs),
               _opt("motion", "Reduce motion", m, "Stops sliding and drifting backgrounds.", ms)]
        if appearance.all_languages_available():
            a, as_ = _onoff(appearance.all_languages_on())
            out.append(_opt("alllang", "Korean, Japanese and Chinese text", a,
                            "Shows every language, in a plainer font. Kodi reloads the screen.", as_))
        return out
    if section == "more":
        out = [_opt("wizard", "Run setup again", "", "The first-time setup, from the start."),
               _opt("connections", "Players and connected services", "", "What is installed and working."),
               _opt("suite", "Manage Kozie installation", "", "Check for updates, repair or remove Kozie.")]
        out.append(_opt("helper_settings", "All Kozie Helper settings", "", "Every setting, in Kodi's settings screen."))
        out.append(_opt("backup", "Back up or restore", "", "Save TMDb Helper, Kozie and subtitle settings to a file, or load one."))
        return out
    if section == "kodi":
        return [_opt("kodi_settings", "Kodi settings", "", "Picture, sound, network, subtitles and more."),
                _opt("addons", "Add-ons", "", "Install, update or set up add-ons."),
                _opt("power", "Exit or power off", "", "Leave Kodi, or restart or turn off this box.")]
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
            i = d.select("Trakt • Connected", ["Choose Trakt lists for Home", "Sign out of Trakt"])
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
        i = d.select("Subtitle size", names, preselect=names.index(current) if current in names else 1)
        if i >= 0:
            appearance.set_subtitle_size(appearance.SUBTITLE_SIZES[i][1])
    elif key == "sublines":
        choices = [32, 36, 42, 48, 0]
        names = ["%d characters" % c if c else "As the file has it" for c in choices]
        current = subtitles.line_limit()
        i = d.select("Subtitle line length", names, preselect=choices.index(current) if current in choices else 2)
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
    elif key == "connections":
        from . import suite
        suite.connections()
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
