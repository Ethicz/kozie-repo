# -*- coding: utf-8 -*-
"""Kozie 2's season page: a show's seasons down the left, the chosen season's episodes on the right.

Opened from the Seasons row on a show's title page (RunScript(...,action=season,id=,season=)).
The page opens at once with the show's name and picture (read from the title page under it) and
a spinner; the seasons and episodes load behind it. A second OK while it opens is ignored. If
the seasons can't be loaded she is told so and the page closes.
Moving through the seasons swaps the episodes; the page lands on the first episode she hasn't
watched. OK on an episode plays it; the page closes once the video starts, so it never covers
it, and stays if she backs out of a player's own choices. Stopping that video brings her back
here (service.py reads Kozie.Return). Back from the episodes goes to the seasons if she went
there herself; otherwise Back closes the page.

Window file: KozieSeason.xml in the skin. Controls: 60 the seasons, 50 the episodes. Window
properties: Kozie.Season.Show, .Logo, .Fanart, .Loading, .Note (an empty or failed season).
"""
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.kodi import jsonrpc
from resources.lib.text import t

TMDBH = "plugin://plugin.video.themoviedb.helper/"
HELPER = "script.streamline.helper"
SEASONS, EPISODES = 60, 50
EPISODE_FIELDS = ["title", "plot", "art", "episode", "season", "runtime", "firstaired",
                  "playcount", "resume", "file"]
PLAY_WAIT = 120          # seconds to wait for a video after OK, before giving up on closing
OPENING = "Kozie.Season.Opening"   # Home property while a page opens: a second OK is ignored
OPENING_FOR = 15         # seconds after which a leftover OPENING no longer blocks


def seasons_path(tmdb_id):
    return "%s?info=seasons&tmdb_type=tv&tmdb_id=%s" % (TMDBH, tmdb_id)


def episodes_path(tmdb_id, season):
    return "%s?info=episodes&tmdb_type=tv&tmdb_id=%s&season=%s" % (TMDBH, tmdb_id, season)


def details_path(tmdb_id):
    return "%s?info=details&tmdb_type=tv&tmdb_id=%s" % (TMDBH, tmdb_id)


def season_label(season):
    return t("specials") if season == 0 else t("season_n") % season


def real_seasons(files):
    """TMDb Helper's season list, without the extra entries it adds (they have no season number).
    Specials (0) go last, as on Netflix. Returns [(number, label)]."""
    out = []
    for f in files:
        n = f.get("season")
        if isinstance(n, int) and n >= 0 and n not in [s for s, _ in out]:
            out.append((n, season_label(n)))
    return sorted(out, key=lambda s: (s[0] == 0, s[0]))


def first_unwatched(episodes):
    """Where to start: the first episode not watched yet (one already started counts), else
    the first."""
    for i, e in enumerate(episodes):
        if not e.get("playcount"):
            return i
    return 0


def _fetch_files(path, fields):
    """The folder's items, or None when it couldn't be read (no internet, TMDb Helper off)."""
    try:
        return jsonrpc("Files.GetDirectory", {"directory": path, "media": "video",
                                              "properties": fields}).get("files") or []
    except RuntimeError:
        return None


def _get(path, fields):
    return _fetch_files(path, fields) or []


def note_for(episodes):
    """What the page says where the episodes would be: nothing when there are some."""
    if episodes is None:
        return t("season_failed")
    return "" if episodes else t("season_empty")


def show_from_page(label):
    """The show's name and pictures from the title page underneath (ListItem there is the show,
    or one of its seasons or episodes), so the page has them before anything loads."""
    name = label("ListItem.TVShowTitle") or label("ListItem.Title")
    return {"title": name,
            "art": {"clearlogo": label("ListItem.Art(clearlogo)") or label("ListItem.Art(tvshow.clearlogo)"),
                    "fanart": label("ListItem.Art(fanart)") or label("ListItem.Art(tvshow.fanart)")}}


def _episode_item(e):
    li = xbmcgui.ListItem(e.get("title") or e.get("label", ""), path=e.get("file", ""))
    art = e.get("art") or {}
    li.setArt(art)
    tag = li.getVideoInfoTag()
    tag.setMediaType("episode")
    tag.setTitle(e.get("title") or e.get("label", ""))
    tag.setPlot(e.get("plot", ""))
    tag.setSeason(int(e.get("season") or 0))
    tag.setEpisode(int(e.get("episode") or 0))
    tag.setDuration(int(e.get("runtime") or 0))
    tag.setFirstAired(e.get("firstaired", ""))
    tag.setPlaycount(int(e.get("playcount") or 0))
    resume = e.get("resume") or {}
    if resume.get("position") and resume.get("total"):
        tag.setResumePoint(float(resume["position"]), float(resume["total"]))
    li.setProperty("file", e.get("file", ""))
    return li


class SeasonPage(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tmdb_id = ""
        self.start = 1
        self.show = {}
        self.seasons = []        # [(number, label)]
        self.cache = {}          # season number -> episode dicts (None: couldn't be read)
        self.showing = None
        self.chose_season = False   # she went to the seasons list herself
        self.lock = threading.Lock()

    def onInit(self):
        xbmcgui.Window(10000).clearProperty(OPENING)   # up: OK now goes to the page, not the card
        self.show_header()
        self.setProperty("Kozie.Season.Loading", "true")
        threading.Thread(target=self._open, daemon=True).start()

    def show_header(self):
        art = self.show.get("art") or {}
        self.setProperty("Kozie.Season.Show", self.show.get("title") or self.show.get("label", ""))
        self.setProperty("Kozie.Season.Logo", art.get("clearlogo") or art.get("tvshow.clearlogo") or "")
        self.setProperty("Kozie.Season.Fanart", art.get("fanart") or art.get("tvshow.fanart") or "")

    def _open(self):
        """Seasons (and, if the title page had none, the show's name and pictures), then the
        season she picked."""
        found = _fetch_files(seasons_path(self.tmdb_id), ["season"])
        self.seasons = real_seasons(found or [])
        if not self.seasons:
            self.close()
            xbmcgui.Dialog().ok(t("seasons_failed"), t("seasons_failed_text"))
            return
        if not self.show.get("title") or not (self.show.get("art") or {}).get("fanart"):
            details = (_get(details_path(self.tmdb_id), ["title", "art"]) or [{}])[0]
            if details:
                art = dict(details.get("art") or {})
                art.update({k: v for k, v in (self.show.get("art") or {}).items() if v})
                self.show = {"title": self.show.get("title") or details.get("title") or details.get("label", ""),
                             "art": art}
                self.show_header()
        menu = self.getControl(SEASONS)
        menu.reset()
        menu.addItems([self._season_item(n, label) for n, label in self.seasons])
        at = next((i for i, (n, _) in enumerate(self.seasons) if n == self.start), 0)
        menu.selectItem(at)
        self.load(self.seasons[at][0], focus=True)

    @staticmethod
    def _season_item(number, label):
        li = xbmcgui.ListItem(label)
        li.setProperty("season", str(number))
        return li

    def selected_season(self):
        try:
            item = self.getControl(SEASONS).getSelectedItem()
            return int(item.getProperty("season")) if item else None
        except (RuntimeError, ValueError):
            return None

    def load(self, season, focus=False):
        """Show a season's episodes, fetching them on a thread the first time."""
        if season is None or season == self.showing:
            return
        self.showing = season
        if season in self.cache and self.cache[season] is not None:
            self.fill(season, focus)
            return
        self.getControl(EPISODES).reset()
        self.clearProperty("Kozie.Season.Note")
        self.setProperty("Kozie.Season.Loading", "true")
        threading.Thread(target=self._fetch, args=(season, focus), daemon=True).start()

    def _fetch(self, season, focus):
        episodes = _fetch_files(episodes_path(self.tmdb_id, season), EPISODE_FIELDS)
        with self.lock:
            self.cache[season] = episodes
        if self.showing == season:   # she may have moved on while it loaded
            self.fill(season, focus)

    def fill(self, season, focus=False):
        episodes = self.cache.get(season)
        lst = self.getControl(EPISODES)
        lst.reset()
        lst.addItems([_episode_item(e) for e in episodes or []])
        self.setProperty("Kozie.Season.Note", note_for(episodes))
        self.clearProperty("Kozie.Season.Loading")
        if episodes:
            lst.selectItem(first_unwatched(episodes))
            if focus:
                self.setFocusId(EPISODES)
        elif focus:
            self.setFocusId(SEASONS)

    def onAction(self, action):
        if action.getId() in (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK):
            if self.getFocusId() == EPISODES and self.chose_season:
                self.setFocusId(SEASONS)
                return
            self.close()
            return
        if self.getFocusId() == SEASONS:
            self.chose_season = True
            xbmc.sleep(40)  # let the list move first
            self.load(self.selected_season())

    def onClick(self, control_id):
        if control_id == SEASONS:
            self.chose_season = True
            self.load(self.selected_season())
            if self.getControl(EPISODES).size():
                self.setFocusId(EPISODES)
        elif control_id == EPISODES:
            item = self.getControl(EPISODES).getSelectedItem()
            path = item.getProperty("file") if item else ""
            if path:
                # Stopping this video brings her back to this season (service.py).
                xbmcgui.Window(10000).setProperty(
                    "Kozie.Return", "season|%s|%s" % (self.tmdb_id, self.showing if self.showing is not None else self.start))
                xbmc.executebuiltin("PlayMedia(%s)" % path)
                threading.Thread(target=self._close_when_playing, daemon=True).start()

    def _close_when_playing(self):
        monitor = xbmc.Monitor()
        for _ in range(PLAY_WAIT * 4):
            if xbmc.getCondVisibility("Player.HasVideo"):
                self.close()
                return
            if monitor.waitForAbort(0.25):
                return


def valid_id(tmdb_id):
    text = (tmdb_id or "").strip()
    return text if text.isdigit() else None


def already_opening(value, now):
    """True while another season page is still opening (a second OK on the same card)."""
    try:
        return 0 <= now - float(value) < OPENING_FOR
    except (TypeError, ValueError):
        return False


def open_page(tmdb_id, season):
    tmdb_id, text = valid_id(tmdb_id), (season or "").strip()
    if not tmdb_id or not text.isdigit():
        return False
    home = xbmcgui.Window(10000)
    if already_opening(home.getProperty(OPENING), time.time()):
        return False
    home.setProperty(OPENING, str(time.time()))
    try:
        path = xbmcaddon.Addon(HELPER).getAddonInfo("path")
        page = SeasonPage("KozieSeason.xml", path, "Default", "1080i")
        page.tmdb_id, page.start = tmdb_id, int(text)
        page.show = show_from_page(xbmc.getInfoLabel)
        page.doModal()
        del page
    finally:
        home.clearProperty(OPENING)
    return True
