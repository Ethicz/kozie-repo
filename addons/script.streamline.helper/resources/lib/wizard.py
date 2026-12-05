# -*- coding: utf-8 -*-
"""Kozie's setup wizard (Kozie 2): Kozie's settings in one go, then a few quick choices.

Offered once after the update to Kozie 2 or on a fresh install (service.py), and any time from
Kozie Settings > More > Run setup again. Every step can be skipped (Back), and everything it
sets can be changed later in Kozie Settings.

    1. Set up, restore a backup (Kozie Backup), or skip.
    2. Kozie's defaults, silently: plain subtitles at 42 characters a line, Inter Display for
       subtitles, a4kSubtitles as the subtitle service once installed, OK opening title pages,
       TMDb Helper's thread limit, no ".." items, Kozie 2's rows. Only settings still at Kodi's
       own default are changed, as everywhere in Kozie Helper.
    3. Trakt (sign-in, then the lists for Home).
    4. TMDb Helper's player for films and for episodes.
    5. Subtitles: a4kSubtitles, finding them by themselves, size, line length.
    6. Look: bigger text, high contrast, reduce motion, Korean, Japanese and Chinese text.
    7. Save a backup (Kozie Backup).
Look changes that reload the skin are applied last, so the wizard isn't cut off halfway.
"""
import xbmc
import xbmcgui

from . import appearance, homerows, kodi, rowcopy, subtitles, tmdbh, trakt, traktlists
from .text import t, addon

BACKUP = "script.kozie.backup"
LINE_CHOICES = (32, 36, 42, 48, 0)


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
        return choose_lists()
    if _yes(d, t("w2_trakt"), t("wiz_connect"), t("wiz_later")) and trakt.sign_in():
        d.ok(t("trakt_title"), t("trakt_done"))
        return choose_lists()
    return False


def _players(d):
    if not kodi.has_addon(tmdbh.TMDB_HELPER):
        return
    if _yes(d, t("w2_players"), t("w2_choose"), t("w2_ask")):
        tmdbh.choose_default_player("movie")
        tmdbh.choose_default_player("tv")


def _subtitles(d):
    if not subtitles.a4k_installed() and _yes(d, t("w2_a4k"), t("w2_install"), t("wiz_later"), True):
        if subtitles.install_a4k():
            subtitles.use_a4k_by_default()
    a = addon()
    a.setSettingBool("auto_subtitles", _yes(d, t("w2_autosubs"), t("wiz_yes"), t("wiz_no"), True))
    names = [n for n, _ in appearance.SUBTITLE_SIZES]
    current, _ = appearance.subtitle_size()
    i = d.select(t("w2_subsize"), appearance.size_labels(), preselect=names.index(current) if current in names else 1)
    if i >= 0:
        appearance.set_subtitle_size(appearance.SUBTITLE_SIZES[i][1])
    labels = [t("hub_42") % c if c else t("hub_43") for c in LINE_CHOICES]
    now = subtitles.line_limit()
    i = d.select(t("w2_lines"), labels, preselect=LINE_CHOICES.index(now) if now in LINE_CHOICES else 2)
    if i >= 0:
        a.setSettingInt("subs_line_chars", LINE_CHOICES[i])


def _look(d):
    """Returns the changes to make at the very end (they reload the skin)."""
    options = [("big", t("w2_look_big"), appearance.big_text_on()),
               ("contrast", t("w2_look_contrast"), appearance.high_contrast_on()),
               ("motion", t("w2_look_motion"), appearance.reduce_motion_on())]
    if appearance.all_languages_available():
        options.append(("cjk", t("w2_look_cjk"), appearance.all_languages_on()))
    picked = d.multiselect(t("w2_look"), [label for _, label, _ in options],
                           preselect=[i for i, o in enumerate(options) if o[2]])
    if picked is None:
        return {}
    return {key: (i in picked) for i, (key, _, _) in enumerate(options)}


def _apply_look(look):
    if "motion" in look:
        appearance.set_reduce_motion(look["motion"])
    if "contrast" in look:
        appearance.set_high_contrast(look["contrast"])
    # One font set at a time: all languages wins over bigger text when both are ticked.
    if look.get("cjk"):
        appearance.set_all_languages(True)
    else:
        if "cjk" in look:
            appearance.set_all_languages(False)
        if "big" in look:
            appearance.set_big_text(look["big"])


def run():
    d = xbmcgui.Dialog()
    a = addon()
    a.setSettingBool("wizard_done", True)
    a.setSettingBool("wizard2_done", True)  # offered once; Kozie Settings can run it again
    has_backup = kodi.has_addon(BACKUP)
    choices = [t("w2_fresh")] + ([t("w2_restore")] if has_backup else []) + [t("w2_skip")]
    d.ok(t("w2_title"), t("w2_welcome"))
    i = d.select(t("w2_title"), choices)
    if i < 0 or choices[i] == t("w2_skip"):
        apply_defaults()
        return False
    if choices[i] == t("w2_restore"):
        kodi.builtin("RunScript(%s,restore)" % BACKUP, wait=True)
        return True
    apply_defaults()
    _trakt(d)
    _players(d)
    _subtitles(d)
    look = _look(d)
    if has_backup and _yes(d, t("w2_backup"), t("w2_backup_now"), t("wiz_later")):
        kodi.builtin("RunScript(%s,backup)" % BACKUP, wait=True)
    d.ok(t("w2_title"), t("w2_done"))
    _apply_look(look)
    return True
