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
    "set_bigtext": (32004, "Bigger text"),
    "set_contrast": (32005, "High contrast (brighter text and icons)"),
    "grp_setup": (32006, "Setup"),

    # First start
    "wiz_connect": (32011, "Connect Trakt"),
    "wiz_later": (32012, "Not now"),
    "wiz_signin_failed": (32015, "Trakt isn't connected yet. That's OK, Home works without it.[CR][CR]"
                                 "To try again later, open Kozie Settings > Accounts > Trakt."),
    "wiz_yes": (32017, "Yes"),
    "wiz_no": (32018, "No"),

    # Trakt sign-in
    "trakt_title": (32020, "Connect Trakt"),
    "trakt_intro": (32021, "Next you'll see a website and a short code. On your phone, go to the "
                           "website and type the code.[CR][CR]Kozie moves on by itself when you're done."),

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
    "add_none_trakt": (32091, "No Trakt lists found. Connect Trakt first in Kozie Settings > Accounts."),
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

    # Copy rows to another device
    "export_where": (32050, "Choose where to save the file, such as a USB stick"),
    "export_done": (32051, "Saved as kozie-rows.json.[CR][CR]"
                           "On the other device, open Kozie Settings > Home rows and choose Load rows from a file."),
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

    # Kozie 2: voice search (hold OK on the Search page)
    "voice_heading": (32160, "Say a movie, show or person"),
    # Kozie Settings (hub.py)
    "hub_01": (32300, "Accounts"),
    "hub_02": (32301, "Trakt and who's watching."),
    "hub_03": (32302, "Playing"),
    "hub_04": (32303, "What happens when you press Play."),
    "hub_05": (32304, "Home rows"),
    "hub_06": (32305, "Choose what shows up on Home."),
    "hub_07": (32306, "Look"),
    "hub_08": (32307, "Text size, contrast and motion."),
    "hub_09": (32308, "More"),
    "hub_10": (32309, "Updates, setup, backups and add-ons."),
    "hub_11": (32310, "Kodi"),
    "hub_12": (32311, "Kodi's own settings, and exit or power off."),
    "hub_13": (32312, "On"),
    "hub_14": (32313, "Off"),
    "hub_15": (32314, "Trakt"),
    "hub_16": (32315, "Connected"),
    "hub_17": (32316, "Not connected"),
    "hub_18": (32317, "Watched history, watchlists and your own lists."),
    "hub_20": (32319, "Ask every time"),
    "hub_21": (32320, "Movies play with"),
    "hub_22": (32321, "TMDb Helper's player for movies."),
    "hub_23": (32322, "Episodes play with"),
    "hub_24": (32323, "TMDb Helper's player for episodes."),
    "hub_25": (32324, "Subtitles from"),
    "hub_26": (32325, "Kozie's recommended subtitle service."),
    "hub_27": (32326, "Not set up"),
    "hub_28": (32327, "Add a4kSubtitles, Kozie's recommended subtitle service."),
    "hub_29": (32328, "Find subtitles by themselves"),
    "hub_30": (32329, "When a video has none in your language, Kozie loads them for you."),
    "hub_31": (32330, "Edit Home rows"),
    "hub_32": (32331, "Add, remove, rename and reorder rows."),
    "rows_defaults": (32683, "Load default rows"),
    "rows_defaults_desc": (32684, "Puts Home, Movies, TV Shows and My List back to Kozie's own rows."),
    "rows_defaults_ask": (32685, "Replace every page's rows with Kozie's own? Rows you added or renamed go away. Your Trakt sign-in stays."),
    "rows_defaults_done": (32686, "Kozie's rows are back."),
    "log_title": (32687, "Recent errors"),
    "log_desc": (32688, "The newest problems from Kodi's log, newest first. Sign-ins and keys are hidden."),
    "log_none": (32689, "No errors since Kodi last started."),
    "log_error": (32690, "Error"),
    "log_warning": (32691, "Warning"),
    "ready_label": (32692, "Only movies you can watch now"),
    "ready_desc": (32693, "Hides movies still in theaters or not out yet. Ones you saved wait in Coming Soon."),
    "hub_33": (32332, "Trakt lists on Home"),
    "hub_34": (32333, "Pick which of your Trakt lists show up."),
    "hub_35": (32334, "Save my rows to a file"),
    "hub_36": (32335, "A backup you can load on another device."),
    "hub_37": (32336, "Load rows from a file"),
    "hub_38": (32337, "Use a backup you saved before."),
    "hub_39": (32338, "Subtitle size"),
    "hub_40": (32339, "Small, Medium, Large or Extra large. Also in the player's Subtitles list."),
    "hub_45": (32344, "Bigger text"),
    "hub_46": (32345, "Makes every word on screen larger. Kodi reloads the screen."),
    "hub_47": (32346, "High contrast"),
    "hub_48": (32347, "Stronger colors for easier reading. Kodi reloads the screen."),
    "hub_49": (32348, "Reduce motion"),
    "hub_50": (32349, "Stops sliding and drifting backgrounds."),
    "hub_51": (32350, "Korean, Japanese and Chinese text"),
    "hub_52": (32351, "Shows every language, in a plainer font. Kodi reloads the screen."),
    "hub_53": (32352, "Run setup again"),
    "hub_54": (32353, "The first-time setup, from the start."),
    "hub_57": (32356, "Manage Kozie installation"),
    "hub_58": (32357, "Repair Kozie, or get it ready to remove."),
    "hub_61": (32360, "Back up or restore"),
    "hub_62": (32361, "Save TMDb Helper, Kozie and subtitle settings to a file, or load one."),
    "hub_63": (32362, "Kodi settings"),
    "hub_64": (32363, "Picture, sound, network, subtitles and more."),
    "hub_65": (32364, "Add-ons"),
    "hub_66": (32365, "Install, update or set up add-ons."),
    "hub_67": (32366, "Exit or power off"),
    "hub_68": (32367, "Leave Kodi, or restart or turn off this box."),
    "hub_71": (32370, "Sign out"),
    # Subtitle sizes (appearance.SUBTITLE_SIZES)
    "size_small": (32393, "Small"),
    "size_medium": (32394, "Medium"),
    "size_large": (32395, "Large"),
    "size_xl": (32396, "Extra large"),
    # Manage Kozie (suite.py)
    "suite_title": (32380, "Manage Kozie"),
    "suite_updates": (32381, "Check for updates"),
    "suite_repair": (32382, "Repair installation"),
    "suite_uninstall": (32383, "Uninstall Kozie (guided)"),
    "suite_all_there": (32385, "Everything Kozie needs is installed."),
    "suite_missing": (32386, "Missing or turned off: %s"),
    "suite_open_manager": (32387, "Open the add-on manager?"),
    "suite_manager_asks": (32388, "Kodi installs what is missing and asks you to confirm."),
    "suite_repair_failed": (32389, "Repair could not finish. Nothing was removed."),
    "suite_uninstall_ask": (32390, "Get Kozie ready to remove? Your other add-ons and your own files stay as they are."),
    "suite_uninstall_ready": (32391, "Ready. Switch to Estuary first, then uninstall Kozie, Kozie Helper and the Kozie Repository in Kodi."),
    "suite_uninstall_failed": (32392, "Could not finish. Nothing was removed."),
    "open_settings": (32397, "Open Kozie Settings"),
    "pictures_clear": (32399, "Clear picture cache"),
    "pictures_clear_desc": (32400, "Kozie does this every few days. Pictures come back as you browse."),
    "pictures_cleared": (32401, "Removed %d saved pictures"),
    "trakt_signed_in": (32398, "You're signed in. Watched ticks, Continue Watching and My List stay in step with Trakt."),
    "type_heading": (32209, "Search movies, shows and people"),
    "season_n": (32210, "Season %d"),
    "specials": (32211, "Specials"),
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

    # 2.1 B: title and season pages
    "season_empty": (32410, "No episodes yet."),
    "season_failed": (32411, "Couldn't load this season. Check the internet, then try again."),
    "seasons_failed": (32412, "Couldn't load the seasons."),
    "seasons_failed_text": (32413, "Check the internet connection, then try again."),
    # 2.1 D: the player
    "tracks_search": (32470, "Find subtitles"),
    "tracks_search_note": (32471, "Search online"),
    "next_last": (32472, "That was the last episode."),
    "list_other": (32184, "Your other lists"),
    # Kozie 2 setup wizard (wizard.py)
    "w2_title": (32187, "Set up Kozie"),
    "w2_welcome": (32188, "Welcome to Kozie. A few quick choices and you're ready. You can change any of them later in Kozie Settings."),
    "w2_fresh": (32189, "Set up Kozie"),
    "w2_restore": (32190, "Restore a backup"),
    "w2_skip": (32191, "Skip for now"),
    "w2_trakt": (32192, "Do you use Trakt? Connect it for My List, Continue Watching and watched ticks.[CR][CR]You'll see a website and a short code to type on your phone."),
    "w2_subsize": (32198, "Subtitle size"),
    "w2_done": (32207, "Kozie is set up. Enjoy!"),

    # 2.1 E: Kozie Settings, setup, Trakt and updates
    "prof_label": (32500, "Profiles"),
    "prof_desc": (32501, "Add a person, or change a name or picture."),
    "lists_signin_first": (32502, "Sign in first"),
    "trakt_stay": (32503, "Stay signed in"),
    "subs_service_note": (32504, "a4kSubtitles finds subtitles for you. There's nothing to set up."),
    "pictures_tidy": (32505, "Pictures are already tidy."),
    "upd_desc": (32506, "Kozie looks for a newer version and installs it."),
    "upd_offline": (32507, "Couldn't check for updates. Check the internet connection, then try again."),
    "upd_current": (32508, "Kozie is up to date (%s)."),
    "upd_installing": (32509, "%s is installing. This takes about a minute."),
    "upd_done": (32510, "%s is installed. The screen reloads by itself if it needs to."),
    "upd_manual": (32511, "%s is ready to install. In the list that opens next, choose it, then Update."),
    "upd_and": (32513, "and"),
    "trakt_connected": (32512, "Trakt is connected. Continue Watching and My List now follow your account."),
    # 2.2 F: the cinema pass
    "cine_motion": (32600, "Slow picture motion"),
    "cine_motion_desc": (32601, "A slow push-in on still pictures. Best on fast boxes."),
    # 2.3 I: My List as rows
    "ml_movies": (32640, "Movies on My List"),
    "ml_shows": (32641, "Shows on My List"),
    "ml_label": (32642, "My List rows"),
    "ml_desc": (32643, "Choose which of your Trakt lists show on My List."),
    "ml_rows": (32644, "%d rows"),
    "ml_one_row": (32645, "1 row"),
    "ml_title": (32646, "Rows on My List"),
    "ml_saved": (32647, "My List is updated."),
    "page_mylist": (32648, "My List"),
    "ml_none": (32649, "No rows"),
    "ml_lists_late": (32650, "Your Trakt lists didn't load yet. Try again in a minute."),
    # 2.5 P: Live TV
    "live_row": (32680, "On now"),
    "add_live": (32681, "Live TV: what's on now"),
    "live_none": (32682, "Live TV isn't set up on this box yet."),
}


def addon():
    return xbmcaddon.Addon("script.streamline.helper")


def t(key):
    sid, text = STRINGS[key]
    value = addon().getLocalizedString(sid)
    return value or text
