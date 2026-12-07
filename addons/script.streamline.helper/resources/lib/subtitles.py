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

from . import kodi, subfix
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


UNKNOWN = ("", "und", "unk", "unknown", "mis", "zxx")


def local_subtitles(subs, codes):
    """True when the video already has subtitles to use: a track (in the file, beside it or
    already loaded) in one of the wanted languages, or one with no language given (a plain
    Movie.srt is usually in the viewer's language). Forced tracks, which only cover the odd
    foreign line, don't count."""
    for sub in subs or []:
        name = (sub.get("name") or "").lower()
        if sub.get("isforced") or "forced" in name:
            continue
        lang = (sub.get("language") or "").lower()
        if lang in codes or lang in UNKNOWN:
            return True
    return False


def has_wanted_subtitles(wanted):
    try:
        props = kodi.jsonrpc("Player.GetProperties", {"playerid": 1, "properties": ["subtitles"]})
    except RuntimeError:
        return True  # can't tell: do nothing rather than guess
    return local_subtitles(props.get("subtitles", []), _codes(wanted))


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
    try:
        HANDLED.add(xbmcvfs.translatePath(files[0]))
    except RuntimeError:
        pass
    player.setSubtitles(_tidy(files[0]))
    player.showSubtitles(True)
    kodi.notify(t("subs_added") % (chosen.get("label") or wanted[0]), ms=3000)
    return True


def line_limit():
    """Longest subtitle line, in characters (Kozie Helper setting; 0 leaves lines as they are)."""
    try:
        return max(0, int(addon().getSettingInt("subs_line_chars")))
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return subfix.DEFAULT_LIMIT


FIXED = "special://temp/kozie-subs/"
HANDLED = set()   # subtitle files already fixed and loaded this session (fetch and the watcher)


def _tidy(path):
    """The subtitle file to load: fixed by subfix.py (lines in speaking order, long lines
    rewrapped, WebVTT as SubRip) in Kodi's temp folder, or the file itself when it reads right."""
    try:
        local = xbmcvfs.translatePath(path)
        folder = xbmcvfs.translatePath(FIXED)
    except RuntimeError:
        return path
    loaded = subfix.fix_file(local, folder, line_limit())
    return loaded if loaded != local else path


# ---------------------------------------------------------------- every subtitle file Kodi loads
# Subtitles reach Kodi in several ways that don't pass through fetch() above: picked by hand in
# Kodi's Subtitles window (Kodi saves the file to its temp folder, its subtitle folder or beside
# the video), loaded by a subtitle add-on on its own (a4kSubtitles' automatic download keeps the
# file in its own data folder, one folder per download), or sitting beside a video Kodi plays.
# While a video plays Kozie looks in all of those for subtitle files saved since it started (and,
# once, at the ones beside the video); any that wouldn't read right is fixed (subfix.py) and the
# fixed copy is loaded and shown in its place.

SCAN_DEPTH = 3   # folders below a subtitle add-on's data folder (a4kSubtitles: temp/<download>/)


def _download_folders(playing):
    """[(folder, look in subfolders too)] where subtitle files are saved."""
    found = []
    for spec, deep in (("special://temp/", False), ("special://subtitles/", False)):
        try:
            found.append((xbmcvfs.translatePath(spec), deep))
        except RuntimeError:
            pass
    try:
        data = xbmcvfs.translatePath("special://profile/addon_data/")
        for name in os.listdir(data):
            if name.startswith("service.subtitles."):
                found.append((os.path.join(data, name), True))
    except (OSError, RuntimeError):
        pass
    if playing and "://" not in playing:
        found.append((os.path.dirname(playing), False))
    out, seen = [], set()
    for folder, deep in found:
        if folder and not folder.startswith("special://") and os.path.isdir(folder) and folder not in seen:
            seen.add(folder)
            out.append((folder, deep))
    return out


def _files(folder, deep, depth=0):
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return
    for e in entries:
        try:
            if e.is_file() and e.name.lower().endswith(subfix.TYPES):
                yield e.path, e.stat().st_mtime
            elif deep and depth < SCAN_DEPTH and e.is_dir() and e.name != "kozie-subs":
                yield from _files(e.path, deep, depth + 1)
        except OSError:
            continue


def new_downloads(folders, since, seen):
    """Subtitle files in folders ([(folder, deep)]) saved at or after since, not yet in seen."""
    found = []
    for folder, deep in folders:
        for path, mtime in _files(folder, deep):
            if mtime >= since and (path, mtime) not in seen:
                seen.add((path, mtime))
                found.append(path)
    return found


def beside(playing):
    """Subtitle files next to a local video that belong to it (same name, any language part)."""
    if not playing or "://" in playing:
        return []
    folder, name = os.path.split(playing)
    stem = os.path.splitext(name)[0].lower()
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return [os.path.join(folder, n) for n in sorted(names)
            if n.lower().endswith(subfix.TYPES) and n.lower().startswith(stem)]


def pick_beside(paths, codes):
    """The file beside the video that Kodi is showing: the only one, or the one whose name
    carries the language of the subtitles on screen (movie.en.srt, movie.eng.srt,
    movie.English.srt). None when that can't be told."""
    if len(paths) == 1:
        return paths[0]
    for path in paths:
        parts = os.path.basename(path).lower().split(".")[1:-1]
        if any(part in codes for part in parts):
            return path
    return None


def _showing_codes():
    try:
        sub = kodi.jsonrpc("Player.GetProperties", {"playerid": 1, "properties": ["currentsubtitle"]})
        lang = (sub.get("currentsubtitle") or {}).get("language", "")
    except RuntimeError:
        return set()
    if not lang:
        return set()
    codes = _codes([lang])
    try:
        codes.add(xbmc.convertLanguage(lang, xbmc.ENGLISH_NAME).lower())   # movie.English.srt
    except Exception:  # unknown codes in some Kodi builds
        pass
    return {c for c in codes if c}


def _load_fixed(player, path, folder):
    if path in HANDLED:
        return False
    HANDLED.add(path)
    loaded = subfix.fix_file(path, folder, line_limit())
    if loaded != path:
        player.setSubtitles(loaded)
        player.showSubtitles(True)
        return True
    return False


EARLY = 5   # seconds before playback was asked for that still count as this video's


def watch_downloads(player, monitor, asked_at=None):
    """Runs on its own thread for one video (service.Player.onAVStarted). asked_at: when playback
    was asked for (onPlayBackStarted); a subtitle add-on can save its file before the picture
    shows, so files from then on (less EARLY seconds) count."""
    since = (asked_at or time.time()) - EARLY
    seen = set()
    try:
        playing = player.getPlayingFile()
        fixed = xbmcvfs.translatePath(FIXED)
    except RuntimeError:
        return
    # The video's own subtitle file that Kodi is showing: a fixed copy takes its place.
    own = pick_beside(beside(playing), _showing_codes())
    if own and kodi.cond("VideoPlayer.SubtitlesEnabled"):
        _load_fixed(player, own, fixed)
    folders, tick = _download_folders(playing), 0
    while not monitor.waitForAbort(1):
        try:
            if not player.isPlayingVideo() or player.getPlayingFile() != playing:
                return
        except RuntimeError:
            return
        tick += 1
        if tick % 10 == 0:   # a subtitle add-on's folder appears with its first download
            folders = _download_folders(playing)
        for path in new_downloads(folders, since, seen):
            _load_fixed(player, path, fixed)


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
    # Kodi asks to confirm, then downloads in the background: wait for it to finish (or for
    # her to say no) before the next screen.
    return kodi.run_and_wait("InstallAddon(%s)" % A4K, settle=3, total=180, done=a4k_installed)


def one_searcher():
    """While Kozie's automatic subtitles are on, Kozie is the only one searching on its own: it
    looks for subtitles only when the video has none to use (local_subtitles). a4kSubtitles' own
    automatic search can search (or open its search window) even when the video has subtitles,
    so it's turned off. Turning Kozie's off leaves a4kSubtitles' setting as it is."""
    if not addon().getSettingBool("auto_subtitles") or not a4k_installed():
        return False
    try:
        import xbmcaddon
        a4k = xbmcaddon.Addon(A4K)
        if a4k.getSettingBool("general.auto_search"):
            a4k.setSettingBool("general.auto_search", False)
            return True
    except (RuntimeError, TypeError):
        pass
    return False


def hand_back_to_a4k():
    """Kozie Fuse: Kozie doesn't search for subtitles there, so a4kSubtitles' own automatic search
    (which one_searcher turned off under Kozie) is turned back on while Kozie's automatic
    subtitles setting is on. True when it changed."""
    if not addon().getSettingBool("auto_subtitles") or not a4k_installed():
        return False
    try:
        import xbmcaddon
        a4k = xbmcaddon.Addon(A4K)
        if not a4k.getSettingBool("general.auto_search"):
            a4k.setSettingBool("general.auto_search", True)
            return True
    except (RuntimeError, TypeError):
        pass
    return False


def set_a4k_auto_search(on):
    """Kozie Fuse's "Find subtitles by themselves" switch: a4kSubtitles' own automatic search."""
    if not a4k_installed():
        return False
    try:
        import xbmcaddon
        xbmcaddon.Addon(A4K).setSettingBool("general.auto_search", bool(on))
        return True
    except (RuntimeError, TypeError):
        return False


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
