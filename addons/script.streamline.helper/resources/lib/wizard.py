# -*- coding: utf-8 -*-
"""Kozie's setup (Kozie 2.1): at most five short steps, then Kozie is ready.

Offered once on a fresh install or a big update (service.py), and any time from Kozie Settings >
More > Run setup again. Every step can be skipped (Back), and everything can be changed later in
Kozie Settings.

    1. Welcome: Set up, Restore a backup (Kozie Backup), or Skip.
    2. Trakt: Connect or Not now (Kozie's default rows need no further choice).
    3. The player, only when TMDb Helper has more than one to choose from.
    4. Subtitle size (and Kodi's own confirmation to add a4kSubtitles, when it is missing).
    5. All set.
Done silently, only where a setting is still at Kodi's own default, as everywhere in Kozie
Helper: plain subtitles at 42 characters a line, Inter Display, a4kSubtitles as the subtitle
service, subtitles found by themselves, OK opening title pages, TMDb Helper's thread limit, no ".."
items, Kozie's rows. Look options (bigger text, contrast, motion, other scripts) are left as they
are: they live in Kozie Settings > Look.
"""
import xbmc
import xbmcgui

from . import appearance, homerows, kodi, rowcopy, subtitles, tmdbh, trakt, traktlists
from .text import t, addon

BACKUP = "script.kozie.backup"


def choose_lists():
    """The Trakt list picker, then remember her choice so a Kozie update can put it back."""
    done = traktlists.choose()
    if done:
        try:
            rowcopy.remember_home()
        except OSError:
            pass
    return done


def apply_defaults():
    """Kozie's settings, where they are still Kodi's defaults. Returns nothing; each step is
    safe to run again."""
    steps = [appearance.apply_subtitle_style, appearance.apply_plain_subtitles,
             appearance.smaller_default_subtitles, appearance.smaller_subtitles_2,
             appearance.apply_subtitle_font,
             appearance.ok_opens_title_page, appearance.hide_parent_folder_item,
             subtitles.use_a4k_by_default, homerows.publish_all]
    if kodi.has_addon(tmdbh.TMDB_HELPER):
        steps.append(tmdbh.set_thread_limit)
    for step in steps:
        try:
            step()
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            xbmc.log("[Kozie] setup step %s: %s" % (step.__name__, kodi.redact(str(exc))), xbmc.LOGDEBUG)


YES_FIRST = getattr(xbmcgui, "DLG_YESNO_YES_BTN", None)  # Kodi 20+: which button has focus


def _yes(d, text, yes, no, yes_first=False):
    """A yes/no step. yes_first puts focus on yes, for Kozie's recommended answer."""
    kwargs = {"defaultbutton": YES_FIRST} if yes_first and YES_FIRST is not None else {}
    return d.yesno(t("w2_title"), text, nolabel=no, yeslabel=yes, **kwargs)


def _trakt(d):
    if trakt.connected():
        return True
    if not _yes(d, t("w2_trakt"), t("wiz_connect"), t("wiz_later"), True):
        return False
    if trakt.sign_in(explain=False):
        kodi.notify(t("trakt_connected"), t("trakt_title"))
        return True
    d.ok(t("kozie"), t("wiz_signin_failed"))
    return False


def _players():
    """TMDb Helper's player pickers, only when there is a real choice and none is set yet."""
    if not kodi.has_addon(tmdbh.TMDB_HELPER) or tmdbh.player_count() < 2:
        return
    if not tmdbh.has_default_player("movie"):
        tmdbh.choose_default_player("movie")
    if not tmdbh.has_default_player("tv"):
        tmdbh.choose_default_player("tv")


def _subtitles(d):
    if not subtitles.a4k_installed() and subtitles.install_a4k():
        subtitles.use_a4k_by_default()
    names = [n for n, _ in appearance.SUBTITLE_SIZES]
    current, _ = appearance.subtitle_size()
    i = d.select(t("w2_subsize"), appearance.size_labels(), preselect=names.index(current) if current in names else 1)
    if i >= 0:
        appearance.set_subtitle_size(appearance.SUBTITLE_SIZES[i][1])


def _welcome(d, has_backup):
    """Step 1: "set", "restore" or "skip"."""
    if has_backup and hasattr(d, "yesnocustom"):
        # One screen, three buttons: Skip, Restore a backup, Set up (focused).
        kwargs = {"defaultbutton": YES_FIRST} if YES_FIRST is not None else {}
        pick = d.yesnocustom(t("w2_title"), t("w2_welcome"), t("w2_restore"),
                             nolabel=t("w2_skip"), yeslabel=t("w2_fresh"), **kwargs)
        return {1: "set", 2: "restore"}.get(pick, "skip")
    return "set" if _yes(d, t("w2_welcome"), t("w2_fresh"), t("w2_skip"), True) else "skip"


def run():
    d = xbmcgui.Dialog()
    a = addon()
    a.setSettingBool("wizard_done", True)
    a.setSettingBool("wizard2_done", True)  # offered once; Kozie Settings can run it again
    has_backup = kodi.has_addon(BACKUP)
    pick = _welcome(d, has_backup)
    if pick == "restore":
        kodi.run_and_wait("RunScript(%s,restore)" % BACKUP)
        return True
    apply_defaults()
    if pick == "skip":
        return False
    _trakt(d)
    _players()
    _subtitles(d)
    d.ok(t("w2_title"), t("w2_done"))
    return True
