# -*- coding: utf-8 -*-
"""Automatic subtitles: when a video starts without subtitles in one of your languages, ask your
subtitle service add-on for them and load the best match, without opening any dialog.

Uses Kodi's own subtitle add-on protocol (the same calls Kodi's subtitle search window makes):
    plugin://<service>/?action=search&languages=<Kodi download languages>&preferredlanguage=<first>
    <result path>(&action=download)  ->  a listing whose items are the subtitle files
Your choices in Settings > Player > Language decide the service and the languages.
"""
import os
import threading
import time
from urllib.parse import quote

import xbmc
import xbmcgui
import xbmcvfs

from . import kodi, sublines
from .text import addon, t

HOME = xbmcgui.Window(10000)
TRIED = "sl.subs.tried"
WARNED = "sl.subs.warned"
MIN_SECONDS = 5 * 60  # skip trailers and clips


def _setting(name):
    try:
        return kodi.jsonrpc("Settings.GetSettingValue", {"setting": name}).get("value")
    except RuntimeError:
        return None


def languages():
    """Kodi's subtitle download languages, as English names (e.g. ['English', 'Korean'])."""
    value = _setting("subtitles.languages") or ["English"]
    if isinstance(value, str):
        value = [v for v in value.split(",") if v]
    return [v.strip() for v in value if v and v.strip()] or ["English"]


def _codes(names):
    codes = set()
    for name in names:
        for fmt in (xbmc.ISO_639_2, xbmc.ISO_639_1):
            try:
                c = xbmc.convertLanguage(name, fmt)
            except Exception:  # unknown names in some Kodi builds
                c = ""
            if c:
                codes.add(c.lower())
        codes.add(name.lower())
    return codes


def has_wanted_subtitles(wanted):
    try:
        props = kodi.jsonrpc("Player.GetProperties", {"playerid": 1, "properties": ["subtitles"]})
    except RuntimeError:
        return True  # can't tell: do nothing rather than guess
    codes = _codes(wanted)
    for sub in props.get("subtitles", []):
        if (sub.get("language") or "").lower() in codes:
            return True
    return False


def service(is_episode):
    first, second = ("subtitles.tv", "subtitles.movie") if is_episode else ("subtitles.movie", "subtitles.tv")
    return _setting(first) or _setting(second) or ""


def _listing(path):
    return kodi.jsonrpc("Files.GetDirectory", {"directory": path, "media": "files",
                                               "properties": ["file", "thumbnail"]}).get("files", [])


def pick(results, wanted):
    """First result in the most preferred language (services already rank their results)."""
    for name in wanted:
        lang_codes = _codes([name])
        for r in results:
            label = (r.get("label") or "").strip().lower()
            flag = (r.get("thumbnail") or "").strip().lower()
            if label in lang_codes or flag in lang_codes:
                return r
    return None


def fetch(is_episode):
    svc = service(is_episode)
    if not svc:
        if not HOME.getProperty(WARNED):
            HOME.setProperty(WARNED, "1")
            kodi.notify(t("subs_no_source"), ms=7000)
        return False
    wanted = languages()
    search = "plugin://%s/?action=search&languages=%s&preferredlanguage=%s" % (
        svc, quote(",".join(wanted)), quote(wanted[0]))
    try:
        chosen = pick(_listing(search), wanted)
        if not chosen:
            kodi.notify(t("subs_not_found") % wanted[0], ms=4000)
            return False
        url = chosen.get("file", "")
        if not url.startswith("plugin://"):
            return False
        if "action=" not in url:
            url += ("&" if "?" in url else "?") + "action=download"
        files = [f.get("file") for f in _listing(url) if f.get("file")]
    except RuntimeError as exc:
        kodi.redact(str(exc))
        return False
    if not files or not xbmc.Player().isPlayingVideo():
        return False
    player = xbmc.Player()
    player.setSubtitles(_tidy(files[0]))
    player.showSubtitles(True)
    kodi.notify(t("subs_added") % (chosen.get("label") or wanted[0]), ms=3000)
    return True


def line_limit():
    """Longest subtitle line, in characters (Kozie Helper setting; 0 leaves lines as they are)."""
    try:
        return max(0, int(addon().getSettingInt("subs_line_chars")))
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return sublines.DEFAULT_LIMIT


def _tidy(path):
    """The subtitle file to load: long lines rewrapped (sublines.py), in Kodi's temp folder."""
    try:
        local = xbmcvfs.translatePath(path)
        folder = xbmcvfs.translatePath("special://temp/kozie-subs/")
    except RuntimeError:
        return path
    loaded = sublines.rewrap_file(local, folder, line_limit())
    return loaded if loaded != local else path


# ---------------------------------------------------------------- picked from Kodi's Subtitles list
# Subtitles picked by hand in Kodi's Subtitles window bypass fetch() above: Kodi saves the file to
# its temp folder (or the subtitle folder, or beside the video) and loads it itself. While a video
# plays, Kozie looks for a file saved there since it started; if it needs tidying (split cues that
# would read bottom to top, lines over the limit) the tidied copy is loaded in its place.

def _download_folders(playing):
    folders = []
    for spec in ("special://temp/", "special://subtitles/"):
        try:
            folders.append(xbmcvfs.translatePath(spec))
        except RuntimeError:
            pass
    if playing and "://" not in playing:
        folders.append(os.path.dirname(playing))
    out = []
    for f in folders:
        if f and not f.startswith("special://") and os.path.isdir(f) and f not in out:
            out.append(f)
    return out


def new_downloads(folders, since, seen):
    """SubRip files directly in folders, saved at or after since, not yet in seen (path, mtime)."""
    found = []
    for folder in folders:
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for name in names:
            if not name.lower().endswith(".srt"):
                continue
            path = os.path.join(folder, name)
            try:
                mtime = os.path.getmtime(path)
            except OSError:
                continue
            if mtime >= since and (path, mtime) not in seen:
                seen.add((path, mtime))
                found.append(path)
    return found


def watch_downloads(player, monitor):
    """Runs on its own thread for one video (service.Player.onAVStarted)."""
    since = time.time() - 1
    seen = set()
    try:
        playing = player.getPlayingFile()
        tidy = xbmcvfs.translatePath("special://temp/kozie-subs/")
    except RuntimeError:
        return
    folders = _download_folders(playing)
    while not monitor.waitForAbort(1):
        try:
            if not player.isPlayingVideo() or player.getPlayingFile() != playing:
                return
        except RuntimeError:
            return
        for path in new_downloads(folders, since, seen):
            loaded = sublines.rewrap_file(path, tidy, line_limit())
            if loaded != path:
                player.setSubtitles(loaded)
                player.showSubtitles(True)


# ---------------------------------------------------------------- a4kSubtitles
# Kozie recommends a4kSubtitles. The Kozie Repository carries a4kSubtitles' own feed, so Kodi can
# install it from there (Kodi asks to confirm). Once it is installed it becomes Kodi's default movie
# and TV subtitle service, but only where no service was chosen yet.
A4K = "service.subtitles.a4ksubtitles"


def a4k_installed():
    return kodi.cond("System.AddonIsEnabled(%s)" % A4K)


def install_a4k():
    """Ask Kodi to install a4kSubtitles (Kodi shows its own confirmation)."""
    if a4k_installed():
        return True
    kodi.builtin("UpdateAddonRepos", wait=True)
    kodi.builtin("InstallAddon(%s)" % A4K, wait=True)
    return a4k_installed()


def use_a4k_by_default():
    """Make a4kSubtitles Kodi's default movie and TV subtitle service where none is set.
    None (try again later) while a4kSubtitles isn't installed; True once done."""
    if not a4k_installed():
        return None
    for name in ("subtitles.movie", "subtitles.tv"):
        if not _setting(name):
            try:
                kodi.jsonrpc("Settings.SetSettingValue", {"setting": name, "value": A4K})
            except RuntimeError:
                return None
    return True


def offer_a4k():
    """End of setup: recommend a4kSubtitles once if it isn't installed."""
    if a4k_installed() or addon().getSettingBool("a4k_offered"):
        return
    addon().setSettingBool("a4k_offered", True)
    if xbmcgui.Dialog().yesno(t("kozie"), t("a4k_offer"), nolabel=t("wiz_later"), yeslabel=t("a4k_install")):
        if install_a4k():
            use_a4k_by_default()


def _should_run():
    if not addon().getSettingBool("auto_subtitles"):
        return None
    if not xbmc.getCondVisibility("Player.HasVideo") or xbmc.getCondVisibility("Pvr.IsPlayingTv"):
        return None
    current = xbmc.getInfoLabel("Player.Filenameandpath")
    if not current or HOME.getProperty(TRIED) == current:
        return None
    try:
        total = kodi.jsonrpc("Player.GetProperties", {"playerid": 1, "properties": ["totaltime"]}).get("totaltime", {})
        seconds = total.get("hours", 0) * 3600 + total.get("minutes", 0) * 60 + total.get("seconds", 0)
    except RuntimeError:
        seconds = 0
    if 0 < seconds < MIN_SECONDS:
        return None
    HOME.setProperty(TRIED, current)  # one attempt per video
    return bool(xbmc.getInfoLabel("VideoPlayer.TVShowTitle"))


def on_playback_started(monitor):
    """Runs in the background so the player is never held up."""
    def work():
        # Give the player a moment to list the file's own subtitle tracks.
        if monitor.waitForAbort(4):
            return
        is_episode = _should_run()
        if is_episode is None or has_wanted_subtitles(languages()):
            return
        fetch(is_episode)
    threading.Thread(target=work, name="streamline-subtitles", daemon=True).start()
