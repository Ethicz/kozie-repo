# -*- coding: utf-8 -*-
"""All user-facing text for Kozie Helper. tools/streamline/gen_helper_strings.py turns this table
into resources/language/resource.language.en_gb/strings.po. Code calls t("key").

Plain words only: every message says what happened and what to press next. No technical words
such as "widget", "provider", "plugin" or "sync". [CR] is a line break in Kodi dialogs."""
import xbmcaddon

STRINGS = {
    # Names
    "kozie": (32000, "Kozie"),
    "settings": (32001, "Kozie Helper"),

    # Settings screen
    "set_touch": (32002, "Shortcuts: hold Back to go Home, Back stops a video, swipe to go back"),
    "set_subs": (32003, "Find subtitles by itself when a video has none"),
    "set_bigtext": (32004, "Bigger text"),
    "set_contrast": (32005, "High contrast (brighter text and icons)"),
    "set_motion": (32014, "Less movement on screen"),
    "grp_setup": (32006, "Setup"),
    "grp_look": (32007, "Look"),
    "grp_watch": (32008, "Watching"),
    "grp_copy": (32009, "Copy to another device"),

    # First start
    "wiz_welcome": (32010, "Welcome to Kozie. Your movies and TV shows are ready on Home.[CR][CR]"
                           "Do you use Trakt? Connect it to add your own lists to Home.[CR]"
                           "Choose Connect Trakt, or Not now to start watching."),
    "wiz_connect": (32011, "Connect Trakt"),
    "wiz_later": (32012, "Not now"),
    "wiz_later_note": (32013, "You can connect Trakt any time: open Kozie Helper in Add-ons."),
    "wiz_signin_failed": (32015, "Trakt isn't connected yet. That's OK, Home works without it.[CR][CR]"
                                 "To try again later, open Kozie Helper in Add-ons and choose Connect Trakt."),
    "wiz_yes": (32017, "Yes"),
    "wiz_no": (32018, "No"),
    "wiz_done": (32019, "All set. Press OK to start watching."),

    # Trakt sign-in
    "trakt_title": (32020, "Connect Trakt"),
    "trakt_intro": (32021, "Next you'll see a website and a short code.[CR][CR]"
                           "On your phone, go to the website shown and type the code. Take your time.[CR][CR]"
                           "This screen moves on by itself when you're done. Press OK to start."),
    "trakt_done": (32022, "Trakt is connected. Next, tick the lists you want on Home, then choose OK."),

    # Trakt lists (traktlists.py)
    "lists_title": (32030, "Tick the lists to show on Home"),
    "lists_none": (32031, "Home isn't ready yet, so your lists can't be added.[CR][CR]"
                          "Go to Home and wait until the rows appear, then try again."),
    "lists_saved": (32032, "Done. Your lists are on Home now."),
    "l_watch_movies": (32033, "Watchlist: movies"),
    "l_watch_tv": (32034, "Watchlist: TV shows"),
    "l_next": (32035, "Next episodes to watch"),
    "l_history": (32036, "Recently watched"),
    "l_continue": (32037, "Next Up"),
    "l_mylist": (32038, "My List"),
    "l_because": (32039, "Because You Watched"),

    # Actions (settings screen and the Kozie Helper menu)
    "act_wizard": (32040, "Show the welcome steps again"),
    "act_trakt": (32041, "Connect Trakt"),
    "act_players": (32042, "Add video sources from a web address"),
    "act_rows": (32077, "Edit rows on Home, Movies and TV Shows"),
    "edit_rows": (32078, "Edit rows"),
    "page_home": (32079, "Home"),
    "page_movies": (32080, "Movies"),
    "page_tv": (32081, "TV Shows"),
    "add_row_plus": (32082, "+ Add a row"),
    "add_row": (32083, "Add a row"),
    "add_trakt_mine": (32084, "My Trakt lists"),
    "add_trakt_liked": (32085, "Trakt lists I liked"),
    "add_trakt_picks": (32086, "Continue Watching, My List and more (Trakt)"),
    "add_genre_movie": (32087, "A movie genre"),
    "add_genre_tv": (32088, "A TV genre"),
    "add_genre_tiles": (32089, "Genre tiles"),
    "add_popular": (32090, "Popular, trending and Top 10"),
    "add_none_trakt": (32091, "No Trakt lists found. Connect Trakt first from the Kozie Helper menu."),
    "add_where": (32092, "Where should the row go?"),
    "add_top": (32093, "At the top"),
    "add_bottom": (32094, "At the bottom"),
    "add_already": (32095, "That row is already on this page."),
    "row_up": (32096, "Move up"),
    "row_down": (32097, "Move down"),
    "row_rename": (32098, "Rename"),
    "row_look": (32099, "Change the look"),
    "row_remove": (32100, "Remove"),
    "row_remove_q": (32101, "Remove %s from this page?"),
    "style_poster": (32102, "Posters"),
    "style_landscape": (32103, "Wide pictures"),
    "style_top10": (32104, "Top 10 with numbers"),
    "rows_saved": (32105, "Rows saved. They update in a moment."),
    "rows_not_saved": (32106, "Kozie couldn't save that change. Restart Kodi and try again."),
    "act_player_movie": (32073, "Default player for movies"),
    "act_player_tv": (32074, "Default player for TV shows"),
    "player_set": (32075, "Chosen"),
    "player_unset": (32076, "Not chosen, so you pick each time"),
    "act_lists": (32043, "Choose your Trakt lists for Home"),
    "act_export": (32044, "Save Home rows to a file (for another device)"),
    "act_import": (32045, "Load Home rows from a file"),
    "act_more": (32046, "More settings"),
    "state_on": (32047, "On"),
    "state_off": (32048, "Off"),

    # Copy rows to another device
    "export_where": (32050, "Choose where to save the file, such as a USB stick"),
    "export_done": (32051, "Saved as kozie-rows.json.[CR][CR]"
                           "On the other device, open Kozie Helper and choose Load Home rows from a file."),
    "export_failed": (32052, "The file couldn't be saved there. Press OK, then try another place, such as a USB stick."),
    "export_empty": (32053, "There are no Trakt rows to save yet.[CR][CR]Choose your Trakt lists for Home first."),
    "import_pick": (32054, "Choose the kozie-rows.json file"),
    "import_done": (32055, "Done. Home now has the same rows as the other device."),
    "import_bad": (32056, "That file can't be used. Choose a kozie-rows.json file that Kozie saved."),

    # Look
    "bigtext_missing": (32060, "Bigger text isn't in this version of Kozie yet. Update Kozie, then try again."),
    "contrast_missing": (32061, "High contrast isn't in this version of Kozie yet. Update Kozie, then try again."),

    # Subtitles while watching
    "subs_no_source": (32070, "No subtitle service yet. Open Kozie Settings > Playing > Subtitles to add a4kSubtitles."),
    "a4k_offer": (32150, "Want subtitles to appear by themselves?[CR][CR]"
                         "Kozie recommends a4kSubtitles. When a movie or episode has no subtitles in your "
                         "language, Kozie finds and loads them for you.[CR][CR]"
                         "Choose Add a4kSubtitles. Kodi asks you to confirm."),
    "a4k_install": (32151, "Add a4kSubtitles"),

    # Kozie 2: voice search (hold OK on the Search page)
    "voice_heading": (32160, "Say a movie, show or person"),
    "subs_not_found": (32071, "No %s subtitles found for this video."),
    "subs_added": (32072, "%s subtitles added."),
    "tracks_audio": (32170, "Audio"),
    "tracks_subtitles": (32171, "Subtitles"),
    "tracks_off": (32172, "Off"),
    "tracks_size": (32173, "Subtitle size"),
    "tracks_commentary": (32174, "Commentary"),
    "tracks_described": (32175, "Described"),
    "tracks_sdh": (32176, "SDH"),
    "tracks_forced": (32177, "Forced"),
    "tracks_ch_mono": (32178, "Mono"),
    "tracks_ch_stereo": (32179, "Stereo"),
    "tracks_ch_many": (32180, "%s channels"),
    "tracks_track": (32181, "Track %s"),
    "list_heading": (32182, "Add to list"),
    "list_mylist": (32183, "My List"),
    "list_other": (32184, "Your other lists"),
    # Kozie 2 setup wizard (wizard.py)
    "w2_title": (32187, "Set up Kozie"),
    "w2_welcome": (32188, "Welcome to Kozie 2. Kozie's settings go on in one go, then a few quick choices."
                          " Everything can be changed later in Kozie Settings."),
    "w2_fresh": (32189, "Set up Kozie"),
    "w2_restore": (32190, "Restore a backup"),
    "w2_skip": (32191, "Skip for now"),
    "w2_trakt": (32192, "Do you use Trakt? Connect it for My List, your lists on Home and watched ticks."),
    "w2_players": (32193, "Choose the player TMDb Helper uses for films and for episodes now?"
                          " Otherwise it asks each time you press Play."),
    "w2_choose": (32194, "Choose now"),
    "w2_ask": (32195, "Ask each time"),
    "w2_a4k": (32196, "Install a4kSubtitles, Kozie's recommended subtitle service?"),
    "w2_autosubs": (32197, "When a video has no subtitles in your language, should Kozie find some by itself?"),
    "w2_subsize": (32198, "Subtitle size"),
    "w2_lines": (32199, "Longest subtitle line"),
    "w2_look": (32200, "Anything to make Kozie easier to see?"),
    "w2_look_big": (32201, "Bigger text"),
    "w2_look_contrast": (32202, "High contrast"),
    "w2_look_motion": (32203, "Reduce motion"),
    "w2_look_cjk": (32204, "Korean, Japanese and Chinese text"),
    "w2_backup": (32205, "Save a backup of this setup, to put it back later or on another box?"),
    "w2_backup_now": (32206, "Save a backup"),
    "w2_done": (32207, "Kozie is set up. Enjoy!"),
    "w2_install": (32208, "Install"),
    "set_sub_lines": (32185, "Longest subtitle line (characters)"),
    "set_sub_lines_help": (32186, "Subtitles Kozie finds for you are rewrapped so no line is longer than this. 42 is the usual rule. 0 leaves lines as the file has them."),
}


def addon():
    return xbmcaddon.Addon("script.streamline.helper")


def t(key):
    sid, text = STRINGS[key]
    value = addon().getLocalizedString(sid)
    return value or text
