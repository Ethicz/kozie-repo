# -*- coding: utf-8 -*-
"""Kozie Settings: one screen for everything a viewer changes in Kozie.

Left: sections. Right: the options in the focused section, each with its current state.
OK changes an option; the screen then refreshes its states.

Security: this screen never reads a key, token or password. Trakt state comes from TMDb Helper's
TMDbHelper.TraktIsAuth flag; Premiumize, Real-Debrid and scraper states come from the plain
Kozie.Playback.* flags Kozie Playback publishes (see plugin.video.kozie/resources/lib/status.py).
Changing those goes through Kozie Playback's or TMDb Helper's own screens."""
import json
import re

import xbmc
import xbmcaddon
import xbmcgui

from . import appearance, kodi, rows, tmdbh, trakt, wizard

HELPER = "script.streamline.helper"
PLAYBACK = kodi.PLAYBACK
ICON = "special://skin/extras/icons/%s.png"
SCRAPER_KEY = re.compile(r"^(builtin|addon):[A-Za-z0-9_.-]{1,128}$")

SECTIONS = (
    ("accounts", "Accounts", "Sign in to Trakt and your cloud services.", "user-lock"),
    ("playing", "Playing", "What happens when you press Play.", "circle-play"),
    ("scrapers", "Scrapers", "Where Kozie Playback looks for something to play.", "puzzle-piece"),
    ("rows", "Home rows", "Choose what shows up on Home.", "rectangle-list"),
    ("look", "Look", "Text size, contrast and motion.", "palette"),
    ("more", "More", "Setup, backups and advanced options.", "gears"),
)

HOW_TO_SCRAPER = ("Kozie Playback searches the scrapers switched On here.[CR][CR]"
                  "To add one, install a Kodi add-on that supports Kozie scrapers, then choose "
                  "\"Look for new scrapers\". It shows up here switched Off. Turn it On to use it. "
                  "Kozie asks before it runs a new scraper, and again whenever it updates.[CR][CR]"
                  "Only use scrapers for media you have the right to watch.")
NEED_PLAYBACK = ("This needs Kozie Playback. Install it from the Kozie Repository: Add-ons > "
                 "Install from repository > Kozie Repository > Video add-ons > Kozie Playback.")


def _opt(key, label, value="", desc="", state=""):
    return {"key": key, "label": label, "value": value, "desc": desc, "state": state}


def _onoff(on):
    return ("On", "on") if on else ("Off", "off")


# ---------- state readers (flags only, never secrets) ----------

def playback_ready():
    return kodi.playback_enabled() and kodi.info("Window(Home).Property(Kozie.Playback.Ready)") == "1"


def _pb(name):
    return kodi.info("Window(Home).Property(Kozie.Playback.%s)" % name)


READY = "Kozie.Playback.Ready"


def playback(command, timeout=5):
    """Run one Kozie Playback action and wait until it has finished.

    Kodi's RunScript returns before the script ends, so Kozie Playback re-publishes its Ready flag
    when every action finishes (script.py, in a finally block). The flag is cleared first, then
    this waits for it to come back. Interactive actions (pairing, approvals) get a long timeout."""
    if not kodi.playback_enabled():
        return False
    home = xbmcgui.Window(10000)
    home.clearProperty(READY)
    kodi.builtin("RunScript(%s,%s)" % (PLAYBACK, command))
    monitor = xbmc.Monitor()
    for _ in range(int(timeout * 10)):
        if home.getProperty(READY) == "1":
            return True
        if monitor.waitForAbort(0.1):
            break
    return False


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


def refresh_playback():
    """Ask Kozie Playback to publish its plain On/Off states."""
    return playback("status", timeout=5)


def scraper_list():
    """Validated scraper rows from Kozie Playback's published list."""
    try:
        data = json.loads(_pb("ScraperList") or "[]")
    except ValueError:
        return []
    out = []
    for r in data if isinstance(data, list) else []:
        if not isinstance(r, dict) or not isinstance(r.get("key"), str) or not SCRAPER_KEY.fullmatch(r["key"]):
            continue
        out.append({"key": r["key"], "name": kodi.redact(str(r.get("name", ""))[:60]) or r["key"],
                    "about": kodi.redact(str(r.get("about", ""))[:120]), "on": r.get("on") is True})
        if len(out) >= 50:
            break
    return out


# ---------- sections ----------

def options(section):
    if section == "accounts":
        trakt_on = trakt.connected()
        out = [_opt("trakt", "Trakt", "Connected" if trakt_on else "Not connected",
                    "Watched history, watchlists and your own lists.", "on" if trakt_on else "off")]
        if playback_ready():
            pm, rd = _pb("Premiumize") == "1", _pb("RealDebrid") == "1"
            out.append(_opt("premiumize", "Premiumize", "Connected" if pm else "Not connected",
                            "Your Premiumize cloud.", "on" if pm else "off"))
            out.append(_opt("realdebrid", "Real-Debrid", "Connected" if rd else "Not connected",
                            "Your Real-Debrid downloads.", "on" if rd else "off"))
        else:
            out.append(_opt("need_playback", "Premiumize and Real-Debrid", "Needs Kozie Playback",
                            "Install Kozie Playback to connect a cloud service.", "warn"))
        return out
    if section == "playing":
        def player(kind):
            on = tmdbh.has_default_player(kind)
            return ("Set", "on") if on else ("Ask every time", "off")
        mv, ms = player("movie")
        tv, ts = player("tv")
        out = [_opt("player_movie", "Movies play with", mv, "Pick the player that starts when you press Play.", ms),
               _opt("player_tv", "Episodes play with", tv, "Pick the player that starts when you press Play.", ts)]
        if playback_ready():
            a, s = _onoff(_pb("Auto") == "1")
            out.append(_opt("auto", "Play the best source automatically", a,
                            "Off shows the source list every time.", s))
            out.append(_opt("quality", "Quality", _pb("Quality") or "Highest available",
                            "Highest quality Kozie Playback picks, and cloud first or not."))
        out.append(_opt("playerpack", "Compatible players", "", "Add or remove players for other add-ons."))
        out.append(_opt("update_players", "Refresh player list", "", "Use after installing a new player add-on."))
        return out
    if section == "scrapers":
        if not playback_ready():
            return [_opt("need_playback", "Kozie Playback is not installed", "Install",
                         "Scrapers are part of Kozie Playback.", "warn")]
        out = []
        for r in scraper_list():
            v, s = _onoff(r["on"])
            out.append(_opt("scraper:" + r["key"], r["name"], v, r["about"], s))
        out.append(_opt("scrapers_find", "Look for new scrapers", _pb("Scrapers"),
                        "Check for scraper add-ons you installed."))
        out.append(_opt("scrapers_help", "How to add a scraper", "", "What works with Kozie."))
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
        return [_opt("subsize", "Subtitle size", size, "Small, Medium, Large or Extra large. Also in the player's Subtitles list."),
                _opt("bigtext", "Bigger text", b, "Makes every word on screen larger. Kodi reloads the screen.", bs),
                _opt("contrast", "High contrast", c, "Stronger colours for easier reading. Kodi reloads the screen.", cs),
                _opt("motion", "Reduce motion", m, "Stops sliding and drifting backgrounds.", ms)]
    if section == "more":
        out = [_opt("wizard", "Run setup again", "", "The first-time setup, from the start."),
               _opt("connections", "Players and connected services", "", "What is installed and working."),
               _opt("suite", "Manage Kozie installation", "", "Back up, repair or remove Kozie.")]
        if kodi.playback_enabled():
            out.append(_opt("playback_menu", "Kozie Playback options", "", "Torrent engine, reset and more."))
        out.append(_opt("helper_settings", "All Kozie Helper settings", "", "Every setting, in Kodi's settings screen."))
        return out
    return []


INTERACTIVE = 1800  # seconds: a pairing code or approval screen can stay up a while

# Options that reload the skin or restart setup: the screen closes first, then they run.
CLOSE_FIRST = ("bigtext", "contrast", "wizard", "suite")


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
    elif key == "need_playback":
        d.ok("Kozie", NEED_PLAYBACK)
    elif key in ("premiumize", "realdebrid", "auto", "quality"):
        playback(key, timeout=INTERACTIVE)
    elif key.startswith("scraper:"):
        skey = key.split(":", 1)[1]
        if SCRAPER_KEY.fullmatch(skey):
            playback("toggle_scraper,key=%s" % skey, timeout=INTERACTIVE)
    elif key == "scrapers_find":
        refresh_playback()
        kodi.notify("Scrapers: %s" % (_pb("Scrapers") or "none"))
    elif key == "scrapers_help":
        d.ok("Kozie • How to add a scraper", HOW_TO_SCRAPER)
    elif key == "player_movie":
        tmdbh.choose_default_player("movie")
    elif key == "player_tv":
        tmdbh.choose_default_player("tv")
    elif key == "playerpack":
        from . import playerpack
        playerpack.show()
    elif key == "update_players":
        tmdbh.update_players()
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
    elif key == "bigtext":
        menu.big_text()
    elif key == "contrast":
        menu.high_contrast()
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
    elif key == "playback_menu":
        playback("manage", timeout=INTERACTIVE)
    elif key == "helper_settings":
        xbmcaddon.Addon(HELPER).openSettings()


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


def open_hub(section=0):
    refresh_playback()
    path = xbmcaddon.Addon(HELPER).getAddonInfo("path")
    win = Hub("KozieSettings.xml", path, "Default", "1080i")
    win.section = section if 0 <= section < len(SECTIONS) else 0
    win.doModal()
    after = win.after
    del win
    if after:
        run(after)
