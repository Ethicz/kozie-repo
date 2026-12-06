# -*- coding: utf-8 -*-
"""Kozie Backup's words: (string id, English). Kodi's language file wins when it has them."""
import xbmcaddon

WORDS = {
    "title": (32000, "Kozie Backup"),
    "menu_backup": (32001, "Back up now"),
    "menu_restore": (32002, "Restore from a backup"),
    "menu_undo": (32003, "Undo the last restore"),
    "nothing_installed": (32004, "None of Kozie's add-ons are installed, so there is nothing to back up."),
    "pick_addons": (32005, "What to back up"),
    "signins_title": (32006, "Sign-ins"),
    "signins_text": (32007, "Trakt, TMDb and streaming service sign-ins and API keys can go in the backup too, so a restore needs no signing in again. Anyone with the file could use them, so keep it private. Most people leave them out."),
    "signins_leave": (32008, "Leave out"),
    "signins_include": (32009, "Include"),
    "save_where": (32010, "Where to save the backup"),
    "save_failed": (32011, "The backup couldn't be saved there. Try another folder."),
    "saved": (32012, "Saved \"%s\" in %s (%d add-ons)."),
    "saved_no_signins": (32013, "Sign-ins were left out."),
    "saved_with_signins": (32014, "Sign-ins are in this file: keep it private."),
    "pick_backup": (32015, "Choose a Kozie backup"),
    "bad_backup": (32016, "This isn't a Kozie backup, or it is damaged. Nothing was changed."),
    "restore_summary": (32017, "Backup from %s.[CR]Restores: %s, and %d of Kodi's settings.[CR]What this box has now is saved first, so you can undo."),
    "cancel": (32018, "Cancel"),
    "restore": (32019, "Restore"),
    "restored": (32020, "Restored."),
    "restore_partly": (32021, "Not restored: %s."),
    "restart_ask": (32022, "Restart Kodi now so every add-on picks it up?"),
    "later": (32023, "Later"),
    "restart": (32024, "Restart"),
    "no_undo": (32025, "There is no restore to undo on this box."),
    "undo_ask": (32026, "Put back this box's settings from before the restore (saved %s)?"),
    "undone": (32027, "Done. Restart Kodi so every add-on picks it up."),
    "use_kozie": (32028, "This profile isn't using Kozie yet. Switch to Kozie now?"),
    "switch": (32029, "Switch"),
    "setup_ask": (32030, "Set up this profile like the main one? Kozie, Home rows, TMDb Helper and its players, subtitles, favorites and sign-ins come over. Trakt doesn't, so this person signs in to their own."),
    "setup_yes": (32031, "Set it up"),
    "setup_no": (32032, "Not now"),
    "menu_setup": (32033, "Set up this profile like the main one"),
    "setup_none": (32034, "The main profile hasn't saved its setup yet. Open the main profile with Kozie once, then try again."),
    "setup_main": (32035, "This is the main profile. Other profiles copy their setup from here."),
    "profiles_ready": (32036, "Set up like this profile: %s"),
}


def t(key):
    sid, text = WORDS[key]
    try:
        return xbmcaddon.Addon("script.kozie.backup").getLocalizedString(sid) or text
    except RuntimeError:
        return text
