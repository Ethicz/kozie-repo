# -*- coding: utf-8 -*-
"""Kozie Helper background service.

On start: keeps the touch keymap current, fills in TMDb Helper's sync settings once (only empty
ones), caps TMDb Helper's thread limit once (only while unlimited), sets the modern subtitle look
once (only settings still at Kodi's default), remembers her Trakt rows, removes players older Kozie
versions added, and offers quick setup the first time Kozie's Home appears.
While running: Bigger text / High contrast / Less movement follow Kozie Helper's settings.
While playing: fetches missing subtitles (setting)."""
import os
import threading
import time

import xbmc
import xbmcgui
import xbmcvfs

from . import appearance, homerows, kodi, returnto, rowcopy, search, subtitlelift, subtitles, tmdbh, upkeep
from .text import addon, t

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
    # Kozie 2: hold OK on the Search page to talk (only while skin.kozie is the skin).
    if search.sync_voice_keymap(xbmcvfs.translatePath(addon().getAddonInfo("path"))):
        changed = True
    if changed:
        kodi.builtin("Action(reloadkeymaps)")


def _once(flag, step):
    """Run a first-run step until it reports done, then never again."""
    if addon().getSettingBool(flag):
        return
    try:
        done = step()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        xbmc.log("[Kozie] %s step failed: %s" % (flag, kodi.redact(str(exc))), xbmc.LOGDEBUG)
        return
    if done is not None and done is not False:
        addon().setSettingBool(flag, True)


def first_run_steps():
    if kodi.has_addon(tmdbh.TMDB_HELPER):
        _once("threads_done", tmdbh.set_thread_limit)
    if kodi.kozie_player():
        _once("subs_style_done", appearance.apply_subtitle_style)
        _once("subs_plain_done", appearance.apply_plain_subtitles)
        _once("subs_size17_done", appearance.smaller_default_subtitles)
        _once("subs_size2_done", appearance.smaller_subtitles_2)
        _once("subs_a4k_done", subtitles.use_a4k_by_default)
        try:
            subtitles.one_searcher()   # every start: Kozie alone searches, only when needed
        except (RuntimeError, ValueError, TypeError):
            pass
        _once("subs_font_done", appearance.apply_subtitle_font)
    elif kodi.on_fuse():
        # Kozie Fuse: none of Kozie's subtitle handling. a4kSubtitles searches on its own again.
        try:
            subtitles.hand_back_to_a4k()
        except (RuntimeError, ValueError, TypeError):
            pass
    if not kodi.on_kozie():
        return
    _once("parent_item_done", appearance.hide_parent_folder_item)
    _once("file_thumbs_done", appearance.video_file_thumbs)
    _once("ok_info_done", appearance.ok_opens_title_page)
    _once("contrast_lower_done", appearance.lowercase_contrast_file)
    _once("english_done", upkeep.english_first)
    _once("american_done", upkeep.american_english)
    _once("pictures_done", upkeep.lighter_pictures)
    try:
        rowcopy.remember_once()
    except OSError:
        pass
    if kodi.on_kozie():
        _once("rows2_done", homerows.start_fresh)
        # 2.5.3: once, every row string set again: earlier quick saves could leave an old
        # address in a row (two rows under one title).
        _once("rows_repair_253", lambda: homerows.publish_all(force=True) or True)
        try:
            # A profile Kozie Backup just set up from the main one: drop the main profile's own
            # Trakt lists so this person's load (homerows.new_person), once.
            homerows.new_person_once()
            try:
                from . import avatars
                avatars.publish()   # profile pictures (avatars.py)
            except (OSError, RuntimeError, ValueError, TypeError):
                pass
            homerows.publish_all()  # every start: the rows files are the source, the skin follows
        except (OSError, RuntimeError, ValueError) as exc:
            xbmc.log("[Kozie] rows not published: %s" % kodi.redact(str(exc)), xbmc.LOGDEBUG)


def voice_hint():
    """Kozie.VoiceHint: Android TV boxes (Shield) can hold OK in the keyboard to talk; the skin shows
    "Hold OK to talk" only there (not on phones, tablets or PCs)."""
    if kodi.on_kozie():
        kodi.set_skin_bool("Kozie.VoiceHint", kodi.is_android_tv())


def look_from_kodi():
    """Show Kodi's current Bigger text / High contrast state in Kozie Helper's settings."""
    if not kodi.on_kozie():
        return
    for key, on in (("big_text", appearance.big_text_on()), ("high_contrast", appearance.high_contrast_on()),
                    ("reduce_motion", appearance.reduce_motion_on())):
        if addon().getSettingBool(key) != on:
            addon().setSettingBool(key, on)


def look_to_kodi():
    """Kozie Helper settings changed: switch Kodi's font set / colours to match the toggles."""
    if not kodi.on_kozie():
        return
    a = addon()
    want_big, want_contrast = a.getSettingBool("big_text"), a.getSettingBool("high_contrast")
    if want_big != appearance.big_text_on() and not appearance.set_big_text(want_big):
        a.setSettingBool("big_text", False)
        kodi.notify(t("bigtext_missing"), ms=6000)
    if want_contrast != appearance.high_contrast_on() and not appearance.set_high_contrast(want_contrast):
        a.setSettingBool("high_contrast", False)
        kodi.notify(t("contrast_missing"), ms=6000)
    want_still = a.getSettingBool("reduce_motion")
    if want_still != appearance.reduce_motion_on():
        appearance.set_reduce_motion(want_still)


COVER_MAX_SECONDS = 12


class Monitor(xbmc.Monitor):
    def __init__(self):
        super().__init__()
        self.player = Player(self)

    def onNotification(self, sender, method, data):
        # Kozie 2's Search page keyboard and voice search (search.py).
        search.on_notification(sender, method, t("voice_heading"), t("type_heading"))

    def onSettingsChanged(self):
        try:
            look_to_kodi()
        except (RuntimeError, ValueError, TypeError) as exc:
            xbmc.log("[Kozie] look settings failed: %s" % exc, xbmc.LOGDEBUG)


class Player(xbmc.Player):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor
        self._lift_running = False
        self.back_to = None   # the page to reopen when she stops this video (returnto.py)

    # The title page is a dialog: it would stay over the video it started. It closes once the
    # video starts, not on OK, so backing out of a player's own choices (which source, which
    # player) leaves her on it. (The season page closes itself the same way: seasonpage.py.)
    def _close_pages(self):
        xbmc.executebuiltin("Dialog.Close(movieinformation,true)")

    def onPlayBackStarted(self):
        self._asked_at = time.time()   # subtitles saved from here on belong to this video
        if not kodi.on_kozie():
            return
        # Before the pages close: a video started from the title page or the season page will
        # bring her back there when she stops it. Anything else (Home, Up Next) won't.
        # (Kodi can report one start more than once; only a fresh Kozie.Return changes it.)
        home = xbmcgui.Window(10000)
        value = home.getProperty(returnto.PROPERTY)
        if value:
            self.back_to = returnto.armed(value, xbmc.getCondVisibility(returnto.PAGES_OPEN))
            home.clearProperty(returnto.PROPERTY)
        if xbmc.getCondVisibility("Player.HasVideo"):
            self._close_pages()

    def onAVStarted(self):
        if not kodi.on_kozie():
            return
        if xbmc.getCondVisibility("Player.HasVideo"):
            self._close_pages()
        threading.Thread(target=self._cover_fallback, name="kozie-cover", daemon=True).start()
        if not kodi.kozie_player():
            return   # Kozie Fuse: Arctic Fuse 3's player and Kodi handle the rest
        self._publish_player_info()
        self._live_banner()
        subtitles.on_playback_started(self.monitor)
        # Subtitles picked in Kodi's own list get the same tidying as Kozie's (subtitles.py).
        threading.Thread(target=subtitles.watch_downloads,
                         args=(self, self.monitor, getattr(self, "_asked_at", None)),
                         name="kozie-subtitle-tidy", daemon=True).start()
        if not self._lift_running:
            self._lift_running = True
            threading.Thread(target=self._follow_for_lift, name="kozie-subtitle-lift", daemon=True).start()

    def onAVChange(self):
        if not kodi.kozie_player():
            return
        self._publish_player_info()
        self._live_banner()

    # Live TV: the channel banner for a few seconds after a channel starts (pvrlive.py).
    @staticmethod
    def _live_banner():
        try:
            from . import pvrlive
            pvrlive.banner()
        except Exception as exc:  # never let it stop the service
            xbmc.log("[Kozie] live banner skipped: %s" % exc, xbmc.LOGDEBUG)

    # The player's Audio button and title read these (tracks.py, VideoOSD.xml).
    @staticmethod
    def _publish_player_info():
        try:
            from . import tracks
            tracks.publish_player_info()
        except Exception as exc:  # never let it stop the service
            xbmc.log("[Kozie] player info not published: %s" % exc, xbmc.LOGDEBUG)

    @staticmethod
    def _clear_player_info():
        home = xbmcgui.Window(10000)
        home.clearProperty("Kozie.Player.AudioCount")
        home.clearProperty("Kozie.Player.Name")

    def _follow_for_lift(self):
        # Subtitles sit above the playback bar while it is up (subtitlelift.py).
        try:
            subtitlelift.follow_playback(self, self.monitor)
        finally:
            self._lift_running = False

    def _cover_fallback(self):
        # Safety net: if Kodi never opens the full screen player (an add-on playing in a window, or Back
        # pressed during start-up), lift the start cover after a few seconds so the menus are usable.
        if self.monitor.waitForAbort(COVER_MAX_SECONDS):
            return
        if xbmc.getCondVisibility("Player.HasVideo"):
            xbmcgui.Window(10000).setProperty("Kozie.PlayerShown", "1")

    # Kozie 1.7: the skin's start cover (Custom_1196) and quiet seek bar key off these two properties.
    # Clear them when playback is stopped, so the next video starts calmly even if Home never reloads
    # (for example when Stop returns to the title page).
    def _player_gone(self):
        xbmc.executebuiltin("CancelAlarm(KozieSettle,true)")
        home = xbmcgui.Window(10000)
        home.clearProperty("Kozie.PlayerShown")
        home.clearProperty("Kozie.PlayerSettled")

    def onPlayBackStopped(self):
        self._player_gone()
        self._clear_player_info()
        self._go_back(stopped=True)

    def onPlayBackEnded(self):
        self._clear_player_info()
        self._go_back(stopped=False)

    def _go_back(self, stopped):
        target, self.back_to = self.back_to, None
        if not kodi.on_kozie():
            return
        command = returnto.command(target, stopped)
        if command:
            threading.Thread(target=returnto.reopen, args=(command, self.monitor),
                             name="kozie-return", daemon=True).start()

    # Not on PlayBackEnded: the next episode of a playlist starts straight after it and must not get the cover.
    def onPlayBackError(self):
        self.back_to = None
        self._player_gone()


def _tidy_pictures_if_due(monitor):
    """Every few days, while nothing plays: let go of pictures Kodi hasn't shown for a while
    (upkeep.py). Its own thread, so the service keeps listening."""
    now = time.time()
    if not upkeep.due(addon().getSetting("pictures_tidied"), now) or kodi.cond("Player.HasMedia"):
        return
    addon().setSetting("pictures_tidied", str(int(now)))
    threading.Thread(target=upkeep.tidy_pictures, kwargs={"monitor": monitor},
                     name="kozie-picture-tidy", daemon=True).start()


def run():
    monitor = Monitor()
    try:
        _install_keymap()
    except OSError as exc:
        xbmc.log("[Kozie] keymap install failed: %s" % exc, xbmc.LOGDEBUG)
    def tmdbh_defaults():
        # Every start (it only fills settings that are empty): if TMDb Helper's settings are
        # ever reset, rows like Continue Watching would otherwise ask her to "choose a sync provider".
        tmdbh.set_local_defaults()
        addon().setSettingBool("defaults_done", True)

    def genre_tiles():
        # 1.3: In Cinemas / Coming Soon rows become genre tiles
        if not addon().getSettingBool("genres_done"):
            from . import rows
            if rows.genre_tiles_once():
                addon().setSettingBool("genres_done", True)
        # 1.3.1: Kozie draws genre tiles itself; no genre picture downloads
        if not addon().getSettingBool("genre_art_off_done"):
            if tmdbh.genre_pictures_off():
                addon().setSettingBool("genre_art_off_done", True)

    def default_player():
        # 1.2.2: use TMDb Helper's default player when one is set (undo the old "ask every time")
        if not addon().getSettingBool("default_player_restored"):
            if tmdbh.restore_default_player():
                addon().setSettingBool("default_player_restored", True)

    def lighter_pictures():
        # 1.7: TMDb Helper pictures sized for a 1080p TV instead of original files (memory)
        if not addon().getSettingBool("artwork_medium_done"):
            if tmdbh.artwork_medium():
                addon().setSettingBool("artwork_medium_done", True)
        # 1.7: smaller posters and no extra ratings lookups for every highlighted title
        if not addon().getSettingBool("fewer_lookups_done"):
            if tmdbh.fewer_lookups():
                addon().setSettingBool("fewer_lookups_done", True)

    if kodi.has_addon(tmdbh.TMDB_HELPER):
        for step in (tmdbh_defaults, genre_tiles, default_player, lighter_pictures):
            try:  # each on its own: one failing step (another TMDb Helper version) can't block the rest
                step()
            except Exception as exc:
                xbmc.log("[Kozie] TMDb Helper step %s skipped: %s" % (step.__name__, exc), xbmc.LOGDEBUG)
    for step in (first_run_steps, voice_hint):
        try:
            step()
        except Exception as exc:  # keep the service (subtitles, look sync) running whatever happens
            xbmc.log("[Kozie] start step %s skipped: %s" % (step.__name__, exc), xbmc.LOGDEBUG)
    try:
        look_from_kodi()
    except (RuntimeError, ValueError, TypeError):
        pass
    try:
        if kodi.kozie_player():
            appearance.publish_subtitle_size()
    except (RuntimeError, ValueError, TypeError):
        pass
    try:
        if kodi.kozie_player():
            subtitlelift.restore()  # in case Kodi stopped while subtitles were lifted
    except (RuntimeError, ValueError, TypeError):
        pass
    try:
        from . import cleanup
        cleanup.run()
    except (OSError,RuntimeError,ValueError,TypeError,KeyError):
        pass
    settled = 0
    tick = 0
    published_day = homerows.cutoff()
    ready_told = False
    seed_tries = 0
    try:
        if kodi.on_kozie():
            from . import playcheck
            playcheck.publish()
    except (OSError, RuntimeError, ValueError, TypeError):
        pass   # My List fill attempts this session
    reload_seen = None
    while not monitor.abortRequested():
        if monitor.waitForAbort(1):
            break
        tick += 1
        if not kodi.on_kozie():
            # Another skin: only what every skin shares (update checks, picture tidying).
            if tick % 3600 == 60:
                _tidy_pictures_if_due(monitor)
                try:
                    from . import suite
                    suite.check_quietly_if_due()
                except Exception as exc:
                    xbmc.log("[Kozie] update check skipped: %s" % exc, xbmc.LOGDEBUG)
            continue
        # TMDb Helper's reload signal (after a video) goes to the personal rows only.
        reload_now = xbmcgui.Window(10000).getProperty("TMDbHelper.Widgets.Reload")
        if reload_now != reload_seen:
            reload_seen = reload_now
            try:
                homerows.pass_reload(reload_now)
            except (RuntimeError, ValueError, TypeError):
                pass
        if tick % 600 == 300 and homerows.cutoff() != published_day:
            # a new day: "Only movies you can watch now" moves its date along
            published_day = homerows.cutoff()
            ready_told = False
            try:
                homerows.publish_all()
            except (OSError, RuntimeError, ValueError) as exc:
                xbmc.log("[Kozie] rows not published: %s" % kodi.redact(str(exc)), xbmc.LOGDEBUG)
        if tick % 600 == 0:   # every 10 minutes: can anything play? (playcheck.py)
            try:
                from . import playcheck
                playcheck.publish()
            except (OSError, RuntimeError, ValueError, TypeError) as exc:
                xbmc.log("[Kozie] play check: %s" % kodi.redact(str(exc)), xbmc.LOGDEBUG)
        if tick % 600 == 420 and not ready_told:   # a movie on My List is ready (once a day)
            try:
                from . import readynotice
                readynotice.check()
                ready_told = not kodi.cond("Player.HasVideo")
            except (OSError, RuntimeError, ValueError, TypeError) as exc:
                xbmc.log("[Kozie] ready check: %s" % kodi.redact(str(exc)), xbmc.LOGDEBUG)
        if tick % 3600 == 60:   # a minute after start, then hourly: tidy pictures if it's time
            _tidy_pictures_if_due(monitor)
            try:   # and look for a newer Kozie once a day, without a word unless there is one
                from . import suite
                suite.check_quietly_if_due()
            except Exception as exc:
                xbmc.log("[Kozie] update check skipped: %s" % exc, xbmc.LOGDEBUG)
        # Live TV: which tabs its pages show (once a minute while a TV source has channels), and
        # the first time it has channels, its one-time setup (pvrlive.py).
        if tick % 60 == 30 and kodi.cond("PVR.HasTVChannels"):
            try:
                from . import pvrlive
                pvrlive.publish()
                if not addon().getSettingBool("live_setup_done") and kodi.on_kozie():
                    if pvrlive.setup_once():
                        addon().setSettingBool("live_setup_done", True)
            except Exception as exc:
                xbmc.log("[Kozie] live TV step skipped: %s" % exc, xbmc.LOGDEBUG)
        # My List's fill: once she is signed in to Trakt, her own lists join the page. Tried
        # every two minutes, at most six times a session (TMDb Helper's Trakt module can be slow
        # to answer after Kodi starts); opening My List tries again too.
        if tick % 120 == 90 and seed_tries < 6 and not addon().getSettingBool("mylist_chosen"):
            try:
                from . import mylists
                if mylists.needs_seed():
                    seed_tries += 1
                    if mylists.seed_once():
                        seed_tries = 6
                else:
                    seed_tries = 6
            except Exception as exc:
                xbmc.log("[Kozie] My List lists skipped: %s" % exc, xbmc.LOGDEBUG)
        if addon().getSettingBool("wizard2_done") or not kodi.on_kozie():
            continue
        # Kozie 2's setup wizard, once (also after the update from Kozie 1), when Home has
        # settled with nothing else open and nothing playing.
        ready = kodi.cond("Window.IsActive(home) + !System.HasModalDialog + !Player.HasMedia")
        settled = settled + 1 if ready else 0
        if settled == 8:
            kodi.builtin("RunScript(script.streamline.helper,action=wizard)")
            addon().setSettingBool("wizard2_done", True)  # offered once; Settings can run it again
