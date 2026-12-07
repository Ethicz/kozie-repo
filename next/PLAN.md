# Kozie 2 (built as Kozie Next): the theme, built from scratch

Branch `kozie-next`. Add-on id `skin.kozie`. Lives in `next/`, outside `addons/`, so the repository
builder (which only reads `addons/` and only ships `SHIP`) can never publish it. Nothing here reaches
her Shield until we decide to switch.

## Why rebuild

Kozie today is Arctic Fuse 3 with Kozie on top: 258 window files and about 43,700 lines of includes,
most of it code Kozie never shows. It is heavy on memory, hard to change without side effects, and
not ours. Kozie Next is written by us, line by line, for the screens Kozie actually has.

## What "not vibe coded" means here

These are the review rules. A change that breaks one doesn't merge.

0. **None of their code.** Nothing is copied from Arctic Fuse or any other skin.
   `next/tests/test_originality.py` checks every line against a fingerprint of Arctic Fuse 3
   (hashes only) and fails on any match. The only exceptions are listed in that test with a
   reason: five one-line Kodi idioms written independently, and the Inter and Font Awesome
   fonts (third-party, open licence, licence files included).
1. **Design system first.** Sizes, positions and times are named tokens in `1080i/Tokens.xml`;
   colours are named in `colors/defaults.xml`; text styles in `1080i/Font.xml`. No raw numbers or
   hex values in screens. Images are drawn by `tools/make_media.py`, not hand-edited.
2. **One way to do each thing.** One card, one row, one button, one focus style, one dialog frame,
   each a single include with documented parameters. A second variant needs a stated reason.
3. **Drawn before coded.** Each screen gets a sketch (sizes on the 8 px grid, focus order, what Back
   does) in `next/screens/` before its XML.
4. **Small and readable.** A window file stays under about 400 lines; an include does one job. Names
   say what a thing is (`Kozie.Card.Poster`, not `Object_Thing_2`).
5. **Comments say why, not what.**
6. **No dead code.** Nothing unused ships; a test checks every token, include, variable, colour
   and font is referenced.
7. **Tested.** `next/tests/test_structure.py` enforces rules 1 and 6 plus: XML parses, ids unique
   per window, every string, colour, font and image exists, card tokens match the drawn masks,
   and the skin stays out of the published repository. Plus screenshots on the Kodi 21 test copy
   for every screen, at 1080p.
8. **Checked on the real TV** before a milestone counts as done.

## Fixed decisions (carried over, not reopened)

- Netflix-style: cool near-black background (#0B0D10), red brand (#E62E42), left icon rail with Kozie
  logo, rows of cards, big title art on Home and title pages. Kozie branding and icons, tagline
  "Make yourself comfortable." Visual reference: Jimmy's "Kozie Skin Concept" design canvas
  (https://claude.ai/artifact/JHfy8Kk9T3WBMAyvQAiHBF): rail, Home, Search, title pages, player,
  profiles, setup. A look to follow, not code to copy.
- Full screen: the focused title's art fills the whole screen behind Home, Movies, TV Shows and
  Search, darkening to the left and bottom as in the concept (Jimmy, 4 Dec).
- Red is an accent, not a highlight: the logo, progress bars, small markers. Focus is white; the
  page you are on is a soft white tile. No red tiles, glows or red focus states (Jimmy, 4 Dec).
  More small accents, not overdone (Jimmy, 4 Dec night): switches when on, the slider knob, the
  tick on a list's current choice, group headings inside settings pages, the kind of title.
- Design system (Jimmy, 4 Dec, from the "Kozie Premium UI" package, "like this but even better"):
  Inter Display throughout (Bold 84 hero titles, SemiBold 56/44/34/30 headings, titles and buttons,
  Regular 30 body, 26 small text); surfaces #1B1E23 with a #30343B edge; text #F6F6F7, dim #B1B4BC;
  10 px corners on tiles and buttons, 24 px on floating panels. A red kind label (SERIES, MOVIE)
  above the hero title; runtime as 1h 52m.
- Remote first, touch never hurts it. Rail moves on Up/Down, opens on OK/Right. Back never asks.
  Hold Back goes Home. No sub-menus.
- Home rows: Continue Watching, Top 10 TV, Trending Now, Top 10 Movies, New Episodes, K-Dramas, Movie
  Genres; Trakt lists added from Kozie Settings. Posters except Continue Watching and genre tiles.
- Title page: Information first in the long-press menu; next episode above seasons; watched ticks.
- Player: icons only, no words under buttons, buttons the same rounded rectangles as everywhere else; Audio/Subtitles open on OK in a compact bottom-right
  list (language names, a tick, Off first); subtitle size in the list; calm black start cover.
- Subtitles: no black box; a4kSubtitles recommended; auto-load when none in her language.
  Plain look (Jimmy, 4 Dec, late): white, bold, no outline, no blur, only a faint shadow so
  words read on white scenes (appearance.py; boxes with the earlier outlined look move over
  once). Lines of 42 characters at most by default: Kodi has no such setting, so subtitles
  Kozie Helper finds are rewrapped into even lines before loading (sublines.py, .srt only);
  Kozie Settings > Look > Subtitle line length (32 to 48, or as the file has it).
- Subtitles lift while the player controls are up, to just above them: 13.5% with the bar alone
  (paused, seeking), 19% with the full controls, back to the viewer's own margin after (Kozie
  Helper `subtitlelift.py`, measured on Kodi 21 at 1080p). Kodi can't move a line already on
  screen, so the lift applies from the next line.
- Buttons: every button, the player's included, is a rounded rectangle with the same slight
  rounding as the cards (8 px corners at 1080p). One corner radius for cards, buttons and
  panels; one button include, one shape.
- Buttons, rows and panels are subtle glass (Jimmy, 4 Dec, late: "add back some very subtle
  gradients and semi translucent glassy text, subtle"; earlier that evening they were flat):
  resting tiles and panels are slightly see-through with a soft top-to-bottom fall (glass.png,
  glass-sheet.png) and a faint white rim; supporting text is see-through white. Main text and
  focus stay solid: focus is plain white with dark text. Still no blur and no shine.
- Backspace is called Backspace, not Delete (Jimmy, 4 Dec).
- Plays nothing itself: Play goes to TMDb Helper and whatever player the viewer set up.
- One look for add-ons (Jimmy, 4 Dec): every add-on that uses Kodi's pop-ups gets Kozie's; one
  source picker for all of them; add-ons with their own screens restyled one by one (Kodi uses
  a skin file of the same name), or switched to Kodi's list by Kozie Helper where they allow it.
- Every pop-up is a floating panel with rounded corners and a thin edge, never edge to edge: lists
  and menus on the right, the keyboard along the bottom with results visible above, messages in
  the middle. The side menu is not a floating panel (Jimmy, 4 Dec: the package only showed it as
  an example): its strip widens in place to show the labels and the page darkens beyond it.
- Kozie Settings is one screen (Kozie Helper's window, restyled to the new tokens).
- Korean, Japanese and Chinese: Inter can't draw them (they showed as boxes). A second font set,
  "Kozie, all languages", uses Kodi's own arial.ttf (installed with every Kodi) in the same
  styles; Kozie Settings > Look > "Korean, Japanese and Chinese text" switches to it, and Kodi
  picks it itself for a menu language that needs it. Bigger text (M7) will need the same pair.
- Seren stays its own add-on, themed to look like Kozie (Kozie Theme for Seren). Its
  source-finding is not built into Kozie (decided 4 Dec, late).
- POV gets the same retheme (Jimmy, 4 Dec, late): choosing a source, the finding and starting
  screen, a source's details and options, and the next-episode panel, as skin files of POV's
  own names (next/screens/pov.md).
- Rows scroll softly (Jimmy, 4 Dec, late: "how harsh the cut off rows look"): a row scrolling
  up melts into the picture over a 60 px band at the top of the column instead of being chopped
  (Kozie.Rows.Edge redraws the background there through edge-mask.png), and the column scrolls
  a row's heading in with its cards (usecontrolcoords, Rows.Reach and Rows.Gap), so a heading is
  never left cut off above its row. Home, Movies, TV Shows and the title page.
- Light on memory: no blur, no preloading off-screen cards, one background image at a time.

## Dependencies

| Keep | Why |
| --- | --- |
| TMDb Helper | All row content, title details, Trakt, players |
| Kozie Helper | Setup, settings, subtitles, rows; already our own code |
| Up Next | Next-episode countdown |

| Drop | Replaced by |
| --- | --- |
| Arctic Fuse 3 code | Our own XML |
| Skin Variables (script.skinvariables) | Kozie Helper writes the Home rows include itself |
| AF3 resource packs (weather icons, studio logos) | Not used on any Kozie screen |

## Milestones

| # | Milestone | Screens | Done when |
| --- | --- | --- | --- |
| M1 | Foundation | Tokens, fonts, Home (rail, hero, rows), background progress | Home works by remote and touch on the TV |
| M2 | Browsing | Movies, TV Shows, Search (voice hint), genre pages | All rail pages reachable, rows load top-first |
| M3 | Title page | Movie and show info, seasons, episodes, cast | Play, My List, Trailer, Episodes, More work |
| M4 | Player | Video OSD, seek bar, pickers, start cover, Up Next | Feature parity with Kozie 1.8 player |
| M5 | Dialogs | Select, Yes/No, OK, Busy, Notification, Keyboard, Context menu, Kozie Settings | Every common dialog in the Kozie style |
| M6 | Kodi's own windows | Settings, Add-on browser, File manager, Profiles ("Who's watching?") | Usable and on-brand, not redesigned |
| M7 | Switch | Kozie Helper migration (incl. Bigger text, High contrast and Reduce motion for Kozie Next: a large font set, a high-contrast colour file, the motion setting honoured; Kodi's video "select action" set to Show information, so OK in a browse grid opens the title page), repo release as `skin.kozie` | Her TV runs Kozie Next; old skin retired |

Windows Kodi requires but Kozie doesn't feature (music, pictures, games, PVR guide) get one plain,
shared layout in M6 instead of bespoke screens.

## How we work

- One milestone at a time; each ends with screenshots and a TV check by Jimmy.
- Commits on `kozie-next` only. `source` and the published repository keep Kozie 1.x until M7.
- Kozie 1.x gets fixes only, no new features, while Kozie Next is built.
- Nothing is loaded onto her Shield until Kozie Next is finished: no 1.x releases in the meantime.

## Status

**M1, built (4 Dec 2026), waiting on a TV check:**
- Tokens, colours, fonts, strings, generated images.
- Home: hero for the focused film or show (logo or title, year, rating, genres, plot, fan art);
  the seven rows (posters; Continue Watching wide with a progress bar; genre tiles); rows above
  the focused one fade so it reads as the top; empty rows hide and Up/Down skips them.
- Rail: Home and Kozie Settings; widens with labels and darkens the page when focused.
- Background progress panel (top right). Add-ons fail their task without it, so it moved up from M5.
- Rows ask TMDb Helper once more 10 s after Home first opens (see below).

**M2, built (4 Dec 2026), waiting on a TV check:**
- Movies and TV Shows pages (Home layout, own rows), browse grid (Kodi's Videos window: genre
  tiles, My List, any folder), rail in the concept's shape (mark on top; Search, Home, Movies, TV
  Shows, My List, Kozie Settings; opens on the page you are on), dark background, Inter Display.
- Search (window 1103): a regular QWERTY keyboard (number row, ten straight columns, ' - &), Space,
  Backspace, Clear; results in three rows, Movies, TV Shows and People, updating live as you type, and
  trending movies and shows before you type (Jimmy asked for a regular keyboard, 4 Dec). Keys send NotifyAll to Kozie Helper
  (search.py), which keeps the query; no Kodi keyboard involved.
- The one button shape exists now (Kozie.Key): rounded like the cards, faint white at rest, white
  with dark text under focus.
- My List opens the Trakt watchlist when signed in, otherwise Kozie's Trakt sign-in (its first
  message now shows in M5's pop-up; checked on the test copy, 4 Dec).
- Voice search ("Hold OK to talk" in the concept): on Android the remote's microphone types into
  Kodi's keyboard window, which exists now. The Search page itself has no voice key yet.

**M5, first part built (4 Dec 2026):** the two dialogs needed before any TV test.
- Keyboard (next/screens/keyboard.md): a sheet that slides up from the bottom with the page
  still visible above it, laid out like a real keyboard (Backspace top right, Done in the Enter
  spot, Shift bottom left, Space bar), flat dark keys with 12 px between them, no Cancel,
  cursor or language buttons (Jimmy, 4 Dec). Kodi no longer crashes when an add-on asks for text.
- Voice: holding OK in the keyboard starts Android speech-to-text (Kodi's own keymap); holding
  OK on the Search page opens the keyboard already listening (Kozie Helper keymap, installed only
  while skin.kozie is the skin). Needs the TV check: Linux has no speech engine.
- Pop-up for yes/no, OK and progress (next/screens/dialogs.md): fixed centred panel, content
  centred in it, text grows to four lines then scrolls, Kodi picks the focused button.
- Shared button look for real button controls (Kozie.Button.Look, Kozie.Button.Toggle).
- Checked on the test copy with a throwaway test add-on (not in the repo): every pop-up type,
  focus in each, typing, Shift/Symbols, password mode.
- Second part built (4 Dec 2026): pick from a list and the options menu as a sheet from the
  right (next/screens/lists-and-menus.md); the detailed list is Kozie's one source picker (any
  add-on's "Play with" or source list looks the same); loading spinner, notifications, number
  pad, text viewer (next/screens/dialogs.md). Checked on the test copy with the throwaway test
  add-on, plus TMDb Helper's real options menu on a poster.
- Kozie Settings restyled (4 Dec 2026, next/screens/settings.md): sections left, options right
  with descriptions, switches for On/Off (red when on), values as text. Kozie Next ships its own
  KozieSettings.xml, which Kodi uses instead of Kozie Helper's; the current Kozie is unchanged.
  Kozie Helper: sections carry a key for the icons; focus stays on an option after it runs.
- Rest of M5 to do: restyling add-on screens that don't use Kodi's pop-ups (one at a time, for
  the add-ons on her box: waiting on that list from Jimmy).

**Known outside problem:** TMDb Helper 6.22.7, on a row whose saved copy is out of date, logs
"Showing expired widget list" and then returns nothing, and its background refresh never runs.
On the test copy New Episodes and K-Dramas stay empty for this reason. It affects the current
Kozie skin the same way. To look into separately; not a Kozie Next bug.

**Kodi facts learned (keep):**
- Skin strings load from `language/`, not `resources/language/`.
- A grouplist links Up/Down by control id and overwrites numeric `onup`/`ondown`; a control
  without an id breaks the chain. Give headings ids; Kodi then passes through them and hidden rows.
- `SendClick` does not fire a hidden button's `onclick`; `AlarmClock` with `mm:ss` works.
- A list draws its selected item's focused layout even without focus; gate focus styling on
  `Control.HasFocus(list)`.
- A fade starts at 0 unless `start` is given: `end="0"` alone leaves the control hidden for good
  once it has run. A test now requires `start` whenever `end` is set.
- `<variable>` must live in an include file; Kodi ignores one written in a window file.
- Static list items take `<onclick condition="...">`, several per item.
- `Control.Move(id,n)` is relative to where the list already is: to preselect an item every time,
  use `SetFocus(id,n,absolute)`.
- A page kept in memory comes back with its old scroll; focus restored alone can sit on a row that
  is scrolled away. Kozie.Page.Open refocuses through the rail and nudges the column.
- TMDb Helper genre items carry `plugin_category=<Genre>`, which Kodi shows as
  `Container.PluginCategory`; `Container.FolderName` is just the add-on's name.
- A list loads its content address when the window opens even if hidden, so an address that must
  not load yet (TMDb Helper search with no query opens the keyboard) has to be blank. After that,
  Kodi only re-reads the address while the list is visible: a row whose address changes must fade
  out when empty, never hide (Kozie.Row `keep`).
- A static item's label that is a bare number is read as a Kodi string id: write `$NUMBER[4]`.
- `NotifyAll(Kozie,Name)` from the skin reaches a Python `Monitor.onNotification` as sender
  "Kozie", method "Other.Name": fast enough for key presses, no script start each time.
- A window's `<defaultcontrol>` overrides the focus a Kodi dialog chooses for itself, and if it
  names a hidden control nothing gets focus (the OK pop-up hides No). Leave it out of
  DialogConfirm.xml.
- Kodi reads the first of a repeated tag, so a control that changes the shared look puts its own
  `<font>` or `<align>` before the `<include>`.
- Kodi resolves a constant in an "auto" size's text but not in its `min`/`max`, so those numbers
  live in an include in Tokens.xml (Kozie.Dialog.TextHeight). A test keeps "auto" out of windows.
- A textbox with an auto height reports its real height, so a grouplist closes up behind it; a
  grouplist with `<align>center</align>` centres its content along its direction.
- A WindowOpen slide takes constants in `start`/`end` ("0,Kozie.Keyboard.SheetH"): Kodi resolves
  each comma-separated part.
- Kodi overwrites some buttons' labels (the keyboard's layout button). To show different text,
  hide Kodi's with a clear text colour and draw a label over it.
- Kodi 21 maps holding OK in its keyboard to `VoiceRecognizer` already; a keymap section for a
  skin's own window is `window<id>` (window1103 for Custom_1103), Kodi adds 10000 to the id.
- A list label's `selectedcolor` defaults to clear: a selected item (the current choice, a
  multi-select pick) shows no text unless every label sets it.
- Kodi pulses a focused button's texture unless `<pulseonselect>false</pulseonselect>`.
- The options menu moves itself next to the focused control when the skin has a control 999
  (its background); leave 999 out to keep it where the skin puts it. Inside it, `ListItem.*`
  is empty: the menu can't show the title it was opened on.
- Notifications ask the skin for DefaultIconInfo.png, DefaultIconWarning.png, DefaultIconError.png.
- An add-on's own screen (WindowXML / WindowXMLDialog) is replaced by a skin file of the same
  name in the skin's 1080i folder. Kozie Next does this for Kozie Settings.
- Refilling a focused list from Python can drop focus to the window's default control; set
  focus back afterwards.
- In Kodi's info screen, `ListItem` is always the title it was opened for, even while a list in it
  has focus; a list's own item is `Container(id).ListItem`.
- A list with its own `<onclick>` runs that instead of the add-on's action for the item, with
  `ListItem` meaning the clicked item. Info on a card inside the info screen closes it instead of
  opening another; Python's `xbmcgui.Dialog().info(listitem)` opens one for any title.
- Kodi opens no window underneath its info screen: close it first (`Dialog.Close(12003)`).
- The info screen stays in memory with its last focus: set focus on load.
- `myvideos.selectaction` 3 makes OK in a video browse screen open the info screen.
- Reloading the skin while a video browse screen is open crashes Kodi 21 (test copy, 4 Dec).
- Row fades key off `System.CurrentControlID` alone (simpler than also testing the column's
  focus, and it can't misfire while the rail has focus).

**M6, built (4 Dec 2026, night), waiting on a TV check** (next/screens/kodi-screens.md):
- Settings pages: any add-on's settings, Kodi's settings categories and Kodi's small settings
  dialogs share one layout in Kozie Settings' style (categories left, rows right with values,
  switches, < > choices and sliders, help line, Defaults / Cancel / OK top right).
- Kodi settings menu as tiles with plain descriptions; the add-on browser and add-on details;
  "Who's watching?"; Programs, Music, Pictures and Games in one plain list layout; the file
  manager in two columns.
- Kozie Settings > More gains "Kodi settings" and "Add-ons" (Kozie Helper, hub.py).
- Slider: a thin track with round ends that meets its knob; the knob has a dark rim so it shows
  on the white focused row too (Jimmy, 4 Dec: "make sure the settings slider radius is connected").
- Not checked on the test copy: Music, Pictures and Games (nothing there to browse).
- The rest of Kodi's screens (5 Dec, "Fix all the holes"): System information, Profiles and
  Event log as settings-style pages; a Power sheet (Exit Kodi, and power off, restart, sleep,
  hibernate when the box can), also in Kozie Settings > More as "Exit or power off"; the subtitle
  search sheet (a4kSubtitles); a volume panel top right (grey bar while muted) and a muted
  marker; a mouse pointer; Favourites in the plain list; Kodi's "Configure skin" steps back and
  opens Kozie Settings. Counts say "1 item". The paused seek bar no longer sits over the
  player's sheets. Live TV in System information shows only with a TV add-on.

**M4, built (4 Dec 2026, night), waiting on a TV check** (next/screens/player.md):
- Player controls: show and episode (or year) and the chapter top left, clock and "Ends at" top
  right; a bar with red progress over grey loaded-ahead and a mark per chapter; elapsed, "Paused",
  time left; icon buttons (play/pause, back and forward 10 s; Audio, Subtitles, next in the
  playlist). The bar alone, lower down, while paused or seeking with the controls closed.
- Audio and Subtitles: Kozie Helper's own track list (`action=tracks`, tracks.py, replacing Skin
  Variables): language names with short notes ("Commentary  •  Mono", "5.1", "SDH", "Forced"),
  regions kept ("Spanish (Latin America)"), a tick on the one playing, Off first and subtitle size
  last. OK switches at once and the list stays open. Drawn as a sheet bottom right.
- Chapters on Down: Kodi's chapter list as a strip of stills with times and names; OK jumps.
- Up Next add-on: its countdown, "Still watching?" and skip button restyled as a bottom-right
  panel (script-upnext-*.xml).
- Start cover while a video starts (black, "Starting", the name, a spinner): written, not yet
  seen; a local file starts too fast to show it. Check on the TV with a streamed source.
- Heights keep Kozie Helper's subtitle lift right: full controls' bar at 17% from the bottom
  (lift 19%), bar alone at 11% (lift 13.5%).
- Tested on the test copy with an 8-chapter video carrying 5 audio and 9 subtitle tracks.
- Language flags (Jimmy, 4 Dec, late): a small flag before each language in Audio and Subtitles
  and in subtitle search results. Each language gets its usual country (English the US, Korean
  Korea) and a region in the track overrides it ("Spanish (Latin America)" Mexico, "Portuguese
  (Brazil)" Brazil, "English (UK)" the UK). Kozie Helper flags.py decides; tools/make_flags.py
  makes the pictures from flag-icons (MIT, licence shipped beside them). The track sheet is a
  flag wider so names keep their room; a long name scrolls on the focused row. Subtitle search
  flags not yet seen: no subtitle service on the test copy.

**M3, built (4 Dec 2026, evening), waiting on a TV check** (next/screens/title-page.md):
- OK on a film or show opens its title page (Kodi's info screen, DialogVideoInfo.xml): Home's
  hero (kind, logo or title, details with "3 seasons" for shows, plot), then Play, Trailer and My
  List, then rows: for a show the chosen season's episodes (stills, "E3  Title", watched ticks)
  and the seasons; for both, cast (photo, name, character) and More like this.
- Buttons: Play and Add to list (Jimmy, 4 Dec night: Trailer dropped; late: My List dropped,
  "only keeping add to list"). Add to list opens a sheet: My List (the Trakt watchlist) and
  "Your other lists" (TMDb Helper's pick-a-list, every list on the account and New list; it
  can't be told which list to use, checked against its Trakt module's source). Kozie Helper
  addtolist.py. Not signed in: Kozie's Trakt sign-in.
- Play: films through TMDb Helper's default player; shows the next episode when TMDb Helper has
  watch history to go on ("Play S2 E4"), otherwise S1 E1. Trailer shows only when TMDb lists a
  video and the YouTube add-on is installed. My List opens TMDb Helper's Trakt menu, or Kozie's
  sign-in.
- Every row now says what OK does (Kozie.Row `click`): title page by default; Continue Watching
  and episodes play; genre tiles and people open their grid (named after the person).
- More like this opens that title's page through Kozie Helper (`action=title`, titlepage.py):
  inside the info screen Kodi won't open another one. Back from it goes to where you started.
- Watched titles carry a tick on their card everywhere. The hero's art is a little darker
  overall so white text reads on bright pictures (Home too).
- Not done: Home has no Play / More Info buttons on the hero (OK on the card is More Info now;
  Jimmy to say if he still wants them). The long-press menu's order is Kodi's own ("Information"
  last); with OK opening the title page it matters less. Back from a second title page goes to
  where you started, not to the first title page.
- Test copy note: Kodi there now gets the workspace's network proxy, so TMDb Helper loads live
  (it only had saved copies before). A genre address needs `with_id=True` with a genre number.

### 4 Dec, late: the Kozie design package applied

Jimmy sent a 30-screen design package ("Kozie Premium UI") and asked for it, but better. Done
across Kozie Next and the Seren theme:
- New palette and Inter Display type (see Fixed decisions); Outfit and the old Inter removed.
- Side menu: the page you are on keeps a raised tile and a red bar. (A floating open state from
  the package was tried and dropped: Jimmy only meant it as an example.)
- Home hero: red kind label, bold uppercase title when there is no logo art, 1h 52m runtimes.
  Continue Watching cards carry the episode or film name along the bottom.
- Every pop-up (keyboard, yes/no, lists, source picker, options, number pad, reader,
  notifications, progress, loading) is a floating panel.
- Kozie Settings: wordmark, "Settings" title and rule; section tiles on the left (white for
  focus, red bar on the open one); options as bordered cards with a white outline on focus,
  switches for on/off and a chevron after values.
- Search: "Search" heading above the field.
- Seren theme 1.2.0: a floating "Choose a source" panel with the poster, and full-art screens with
  the wordmark for finding sources, starting, and between episodes.
- Better than the package: the open settings section and the current page keep a red marker;
  logo art used where the package showed text; the number pad's arrows sit inside its field.
- Screenshot pack recaptured (rig/bin/pack.sh). Rig note: TMDb can't be reached live from the
  rig, so the browse grid shot uses a cached listing.

## Kozie Backup (4 Dec 2026, late)

Jimmy: "a backup plugin for Kozie, so we can save all of the TMDb settings". A separate add-on,
`addons/script.kozie.backup` ("Kozie Backup"), also reached from Kozie Settings > More > Back up
or restore. Not in the repository builder's SHIP list yet: it ships when Jimmy says.
- Saves one .zip: the settings and small files of the Kozie add-ons installed (Kozie Helper and
  its rows, both Kozie skins, TMDb Helper with its players, its sync modules, Skin Variables, Up
  Next, a4kSubtitles, POV, Seren), Kodi's subtitle, language and look settings (nothing tied to
  one box), and favourites. Never caches, databases, pictures or logs.
- Sign-ins (Trakt and TMDb tokens, API keys, debrid tokens, passwords, PINs) are left out unless
  chosen ("Leave out" is the default and has focus); left-out values are blanked and listed, and
  a restore keeps the box's own.
- Restore checks the file first (a Kozie backup, not too big, every path inside a listed
  add-on's data or favourites.xml; anything else refuses the whole file), saves what the box
  has now for Undo, sets running add-ons' settings through Kodi and the skin's through Skin.*
  so nothing is written back over them, then offers to restart Kodi.
- Saves to any folder Kodi can write (USB, network share), with the newest 3 also kept on the
  box. Tests: tests/backup. Checked on the test copy: backup built, a TMDb Helper setting changed
  and restored.

## Released as Kozie 2.0 (5 Dec 2026)

Jimmy (4 Dec, late): "push this as the current version of Kozie. An update to the original
theme. Not noted as separate." The skin moved to `addons/skin.streamline` as Kozie 2.0.0 (same
add-on id, so boxes update in place; name "Kozie"), with Kozie Helper 2.0.0 and Kozie Backup
1.0.0 in the repository. What went with it:
- Rows on Home, Movies and TV come from Kozie Helper's row files (homerows.py publishes them as
  skin strings; Includes_Slots.xml, next/tools/make_slots.py, 12 rows a page). On the update
  every page starts from Kozie 2's rows once (Jimmy: his few custom rows he adds by hand).
- Bigger text (Large font set), High contrast (colors/high contrast.xml), Reduce motion (sheets
  and the keyboard fade instead of sliding).
- Setup wizard (wizard.py), offered once after the update and in Kozie Settings > More: set up
  (Kozie's defaults, Trakt and lists, players, subtitles, look, a backup) or restore a backup.
- Touch pass (Jimmy: "every single nook and cranny ... touch compatible"), on the test copy with
  a mouse as the finger: cards, rows (wheel), side menu, Search keys, title page, Kozie Settings,
  Kodi settings, pop-ups, keyboard, long-press menu, player. Fixed: the side menu took taps across
  its open width (now only its strip, `hitrect`); tapping the picture now puts the player controls
  away; tapping or dragging the bar seeks; a tap outside any sheet closes it; pop-up text shows
  six lines before scrolling. Not checkable here: real swipes (Kodi's pan gesture) on a phone or
  tablet.
- Tests for the retired 1.x skin removed; the helper's own tests kept and updated.
- Not yet TV-checked by Jimmy: everything in M1 to M6 and the above.

## Kozie 2.0.1 and 2.0.2 (5 Dec 2026)

2.0.1, from Jimmy's first use: subtitle lines that read bottom to top (split cues joined, also for
subtitles picked in Kodi's own list), smaller subtitle sizes, titles moved off the cards into the
hero under the logo, no Movie / Series word, the menu's red bar centred.

2.0.2, "make it as simple as using Netflix or Hulu":
- Search: a Done key (to the results), and the search box opens Kodi's full keyboard.
- Kozie Settings: a Kodi section (Kodi settings, Add-ons, power). Those used to open behind the
  settings panel, which is a dialog, so nothing seemed to happen.
- A season opens its own page of episodes (Custom_1104_Season.xml): still, number and name,
  length and air date, story. Back returns to the show.
- The title and season pages close when the video starts (Kozie Helper), not on OK: they used to
  stay over the video, and backing out of a player's choices dumped her on Home.
- The player options in Kozie Settings say they are TMDb Helper's own setting (they always were);
  "Refresh player list" is gone. No extra message after backing out of Trakt sign-in.
- The played part of the seek bar sat under the track; it now fills it.

## Kozie 2.0.3 (5 Dec 2026): best practices from other skins, Kodi's add-on rules

Jimmy: "Find all the best themes and take their best practices but not the code", then "make a
skin so good that Kodi would want it in the repository". Patterns only; no code was looked at.
- Season page rebuilt as a Kozie Helper window (seasonpage.py + KozieSeason.xml): seasons down
  the left switch the episodes in place, and it opens on the next episode to watch (Titan
  BINGIE's season/episode view, Netflix). Extra non-season entries from TMDb Helper are dropped;
  Specials go last.
- TMDb's score leads the hero's details line ("★ 6.1"), as FENtastic and Nimbus show ratings.
- "1h" instead of "1h 0m".
- Kodi add-on rules (kodi.wiki/view/Add-on_rules), checked with kodi-addon-checker: LICENSE.txt
  in every add-on, solid icons, a short entry point (actions.py), every on-screen word in Kozie
  Settings and Manage Kozie localized, debug-level logging only, lower-case colour file
  ("high contrast.xml", moved over once), Timers.xml, no focus warnings on Kozie Helper's
  windows, no empty addresses requested on a film's title page. Manage Kozie rewritten; its
  duplicate players list is gone (Kozie Settings > Playing has it).
- Choice lists open as a centred panel over the dimmed page (pick-from-a-list, choosing a
  player, the options menu); the player's Audio, Subtitles, subtitle search and Up Next stay on
  the right (Jimmy: "Things like subtitles, audio and up next are fine").
- Nine browse views of Kozie's own (Includes_Browse.xml): Posters, Wide, Squares, Faces,
  Spotlight, Spotlight wide, Details, List, Showcase, with a View button. Arctic Fuse 3 was only
  checked for which kinds of view it offers (file and view names); none of its code was read.
- Outside steps finish before the next screen: kodi.run_and_wait (TMDb Helper's player picker,
  installing a4kSubtitles, Kozie Backup). Trakt sign-in waits for the code screen to be shown and
  closed, so the wizard can never open over the code.
- Pop-up buttons grow to fit their words.
- Streamlined: the old fallback settings list, the helper's duplicate settings page (now one
  button to Kozie Settings and the shortcuts switch), "Refresh player list", "All Kozie Helper
  settings", a second Trakt lists choice, three unused actions and functions, 30 unused words.
- Still between Kozie and the official repository: its dependencies. TMDb Helper there is 5.4.16
  (Kozie needs 6.22.2), the Kodi sync module isn't there, and Kozie Helper and Kozie Backup
  would each need their own submission. The POV and Seren screens would have to go from an
  official edition.

## Kozie 2.0.4 (5 Dec 2026)

- A Stop button in the player, between Play and the 10-second jumps.
- Once: English first for audio and subtitles (locale.audiolanguage, locale.subtitlelanguage),
  and English among the subtitle download languages (upkeep.english_first).
- Once: picture sizes for smooth scrolling in advancedsettings.xml (imageres 540, fanartres 720),
  merged into her own file, which is saved once as advancedsettings.xml.kozie-backup. Kodi uses
  them from its next start.
- Every three days, an hour after start or hourly after that and only while nothing plays,
  Kodi forgets pictures it hasn't shown for three days (Textures.RemoveTexture; it stops if a
  video starts). Kozie Settings > More > Clear picture cache does it now.

## Kozie 2.0.5 (5 Dec 2026)

- Menu: with more than one Kodi profile, an item with the current profile's name sits above
  Kozie Settings; OK goes back to "Who's watching?" (System.LogOff, LoginScreen.xml). Each
  profile keeps its own TMDb Helper Trakt sign-in, so its own Continue Watching and My List.
  The menu list now fits seven items.

## Kozie 2.1.0 (5 Dec 2026): the "no clunk" pass

Jimmy: "no conditional logic anywhere... buttons show up as blank rectangles." Three reviewers
(Kodi skinning, UI on the rig, UX flows) found about 120 issues; five builders fixed them, each
owning its own files. Reports: /home/claude/scratch/audit_{kodi,ui,ux}.md (session scratch).

- Pop-ups size to their rows (1-7, then scroll) and confirm dialogs to their text; solid panels,
  stronger dim; disabled buttons hidden (add-on details) or faint; menu rows clear at rest.
- Title page: works for library and add-on items, Resume / Start over / Trailer only when they
  work, opens on the next-up season, no Seasons row for one season, captioned seasons, no TMDb
  Helper placeholder art, meta line with bullets only between parts that exist.
- Stop reopens the title or season page the video started from (returnto.py).
- Rows pages: loading and "Nothing to show right now" states with Try again; one row anchor;
  search rows collapse when empty; views offered only for content they suit, picked from a list.
- Side menu: keeps the last card's picture, hides rows above, soft fade; "Switch profile" for
  Kodi's default profile name; Back on Home's menu opens Power with focus on Cancel.
- Player: Find subtitles, ENG/OFF tags under Audio and Subtitles, focused-button names, seek and
  pause only when possible, Audio only with 2+ tracks, cleaned titles, Next episode via TMDb
  Helper, paused screen.
- Kozie Settings: Back steps back, actions return to where she was, Check for updates reports
  the result (and runs quietly once a day), 5-step setup, one-press My List.
- New windows: FileBrowser, DialogMediaSource, DialogColorPicker, DialogSlider,
  DialogFullScreenInfo, DialogPlayerProcessInfo, MusicOSD, MusicVisualisation.
- Known left: first-letter profile tiles (not possible in a skin); red bar on Kodi's own settings
  categories (no hook); title-page rows anchor lower once scrolled.

## Kozie 2.2.0 (5 Dec 2026): "Lights down", the cinematic pass

Four designers (art direction, motion, type and colour, Kodi performance) proposed; the lead
locked one spec (cine_spec.md in session scratch); three builders (F foundation, G Home and rows,
H title page, player, dialogs) built it. Jimmy's rule: same structure, far more polish.
- Theatre palette (Ground 08090C), RedText for red words, TextMute; Barlow Condensed (OFL) for
  Marquee titles and kickers; dithered fades; one baked grade.png replaces dim and fade layers.
- Rail without its strip; outlined age badge (Home and title page); cards radius 6 with lift,
  ring and soft shadow; outline and round button looks; title page as a poster with one solid
  Play; player round buttons, rising controls, letterboxed pause, start title card; dialogs
  zoom from 96%, sheets rise; Who's watching on a spotlight.
- Motion tokens Quick 160 / Move 300 / Scene 400 / Drift 24000; Kozie.Motion (Reduce motion)
  and Kozie.Cinematic ("Slow picture motion" in Look, off by default).
- Performance: Home about 7.9 to 3.1 full-screen draws while moving; title page about 15.8 to
  4.8 (Home's hero hidden under it).
- Fixed on the way: closing a title no longer jumps Home's focus to the first row; rows above
  the focused one stay hidden under pop-ups and the side menu.
- Known: Large font set clips the 2-line plots; Marquee title unseen on the rig (no logo-less
  title came up); Continue Watching grey tiles (2.1) still waiting on a photo from Jimmy.

## Kozie 2.3.0 (5 Dec 2026): My List as a rows page

Jimmy: "Movies and shows split, my own Trakt lists too, I should be able to choose what lists."
- New window Custom_1104_MyList.xml (page "MyList" in homerows/rows/make_slots), rail My List
  opens it (signed out: sign in, first fill, open).
- Defaults: Movies on My List (sync_watchlist movie), Shows on My List (sync_watchlist tv), then
  every personal Trakt list (info=trakt_mylists via traktlists._folder; liked lists left out),
  filled once after sign-in (mylists.seed_once, hidden setting mylist_seeded).
- Kozie Settings > Home rows > My List rows: multi-select, keeps names and order of kept rows;
  order and rename through Edit rows (My List is a page there).
- Not checked with real Trakt lists on the rig (no Trakt sync module there).
- 2.2.1 side menu fade 720 px, one layer; 2.2.2 synopses autoscroll in every short plot box.

## Kozie 2.4.0 (5 Dec 2026): Midnight and smoked glass

Jimmy picked from options rendered on the rig (4 grades, 4 glass finishes): "3 Midnight" and
"B Smoked glass".
- Palette leans blue-teal: Ground 060B12, Surface 131922, Button 212A36, Rail 060C14, Shade,
  Vignette, TopFall and both scrims tinted 040A12; grade.png regenerated from the palette.
- New Kozie.Glass CC1E2530 for floating panels only (Kozie.Panel) over a lighter ModalScrim
  99040A12; glass-sheet.png is make_media.smoked_sheet() (sheen plus a lit rim). DialogConfirm
  uses Kozie.GlassSolid (its panel is three overlapping pieces). High contrast: no see-through.
- Removed Kozie.Rows.Edge and edge-mask.png: on the title page it drew a lighter band where
  its mask was half clear (the second picture plus grade double-composited).

## Kozie 2.5.0 (6 Dec 2026): Live TV, music, pictures; American English

Jimmy: "Do this, especially pvr"; "No need for games"; "Use American spellings for every thing."
Three builders (P Live TV, M music, X pictures) with real test content on the rig (IPTV Simple
with 12 channels and a two-day XMLTV guide, a tagged music library, 36 photos).
- Live TV: every Kodi 21 PVR window; channels with now/next and progress, guide grid with a now
  line, show info (Watch, from the start, Record, Remind: hidden when the client can't), guide
  search, channel and group managers; in the player a channel banner, live progress, Channels and
  Guide buttons, channel list and mini guide. Rail "Live TV" (only with channels). "On now" row
  added once to Home when channels first exist (pvrlive.setup_once). Guide settings timeblocks
  and rulerunit must be literal numbers (Kodi crashed dividing by 0 with tokens).
- Music: artists, albums, songs, album page with Play/Shuffle, now playing (MusicVisualisation),
  MusicOSD round controls, queue, playlist editor, DialogMusicInfo, music Now playing pill.
- Pictures: photo grid, albums with covers, slideshow info bar, Photo info; Apps and Favorites
  grids. Reduce motion also turns off slideshow pan and zoom.
- American English: Kozie's strings; Kozie Helper depends on resource.language.en_us and
  switches Kodi from its default English (UK) once (upkeep.american_english); other languages left.
- Integration: Kozie.Round.Size was defined twice (faces now Kozie.Face.RoundSize); the hero
  name label moved from id 5096 (clashed with the Now playing pill) to 5089; Live TV info length
  as "30m"; Kozie.Glass D9 (less see-through).

## Kozie Helper 2.5.1 (6 Dec 2026): English (US) optional

Jimmy questioned the language pack. Kozie's own words never needed it; as a hard dependency it
could block a Kozie Helper update on a box that can't reach Kodi's repository. Removed the
import; the one-time switch still runs where the pack is already installed; Kozie Settings >
Look > "American English" installs it (Kodi asks) and switches, or goes back to English (UK).

## Kozie Helper 2.5.2 (6 Dec 2026)

Jimmy: remove the American English switch for now. Look has no language row; the silent one-time
switch stays for boxes that already have the English (US) pack.

## Kozie Helper 2.5.3 (6 Dec 2026)

Jimmy's box showed Home rows under the wrong titles and some titles twice. Cause: row strings were
set with queued built-ins, so two quick passes in a row (start, then a Live TV or My List rebuild)
could read a value that was about to change, skip it, and leave an old address in a slot. A slot
with two shapes set draws two rows under one title.

- Row strings are now set and cleared with wait=True, so each pass sees what Kodi really holds.
- Once on update, every row string is set again (rows_repair_253), which clears old addresses.
- Kozie Settings > Home rows > Load default rows: asks first (No is the default), then puts Home,
  Movies, TV Shows and My List back to Kozie's own rows (On now stays second when there are
  channels; her own Trakt lists rejoin My List). Old files stay beside them as .before.

## Kozie Helper 2.5.4 (6 Dec 2026)

Jimmy: a play fails with "TMDb error" and there's no way to see the log. Kozie Settings > More >
Recent errors shows the newest errors and warnings from kodi.log (the end of the file only), newest
first, each message once, with sign-ins, tokens and keys hidden (kodi.redact). Photograph it and
send it.

## Kozie Helper 2.5.5 (6 Dec 2026)

Jimmy's Recent errors photo: info=trakt_mylists failed with "ListDefault.get_items() missing 1
required positional argument: 'tmdb_type'". TMDb Helper's Trakt module (1.3.x) serves that folder
and needs tmdb_type, which its own menus send as both. Kozie now asks for trakt_mylists and
trakt_likedlists with &tmdb_type=both (traktlists.MY_LISTS / LIKED_LISTS), so her own lists show
up in the choosers and My List fills them in again. The reconfigured_players GetDirectory error in
the same photo is harmless: that folder only exists after customizing a player.

## Kozie Helper 2.6.0 (6 Dec 2026)

Jimmy: she adds movies that are still in theaters or not out yet, then forgets they aren't
available. Kozie Settings > Home rows > Only movies you can watch now (on by default). Row files
stay as they are; homerows.ready_only swaps rows as they are published:
- Trending, Top 10 and Popular movie rows ask TMDb Helper's discover for films whose US digital,
  disc or TV release has happened (with_release_type 4/5/6, release_date.lte=t). TMDb Helper adds
  the region itself; sending region=US too returned nothing. Films made for streaming stay.
- In Cinemas becomes New to Watch at Home (digital or disc in the last 60 days); Coming Soon is
  left out. New installs get those rows directly.
- My List's movies row keeps films that premiered more than 45 days ago; the rest wait in a
  Coming Soon on My List row. Real dates are written in (TMDb Helper's $DAYS[] is compared as text
  in its Trakt lists), and the service republishes when the day changes.
Checked on the test Kodi: every swapped row returns films; ones still in theaters are gone.

## Kozie Helper 2.7.0 and Kozie 2.5.1 (6 Dec 2026)

Jimmy picked the next three ("you decide"):
- Now Ready to Watch: a Home row (after Continue Watching and On now) of My List movies that
  became ready in the last 14 days, signed in to Trakt only; readynotice.py says so once per film
  (never during a video), remembering what it said in ready_seen.json.
- Plain-English play errors: playcheck.py sets Kozie.NoPlayers when nothing can play (no player
  file whose add-ons are enabled, no library content; UPnP, trailers and YouTube don't count).
  The title page checks on open; Play then says "Can't play this yet" instead of TMDb Helper's
  error. Player files are only read.
- Send recent errors: Kozie Settings > More. Only what Recent errors shows (redacted), after a
  yes, to Kodi's own paste service; shows the short code. Checked on the test Kodi end to end.

## Kozie Backup 1.0.3 (6 Dec 2026)

A new Kodi profile made with "Copy default settings" still starts in Estuary. After restoring a
backup that has Kozie in it, on a profile not using Kozie, Kozie Backup asks "Switch to Kozie
now?" and sets lookandfeel.skin; Kodi then asks to keep it (the answer must be Yes, or Kodi puts
the old skin back). No restart question after a switch.

## Kozie Backup 1.1.0 and Kozie Helper 2.7.1 (6 Dec 2026)

Jimmy: a new profile should be the same as the main one except Trakt; sign-ins can come along
("this is just for us"). Found on the test Kodi: a new Kodi profile gets its own Addons database
with every add-on that didn't ship with Kodi turned off, so Kozie's skin is off and Kodi falls
back to Estuary; nothing of Kozie's can run in there. So the main profile does it:
- Kozie Backup gets a service. In the main profile it watches profiles.xml (its time, every 10 s)
  and sets up each other profile once (profiles.py): add-ons on as in the main profile (or a copy
  of its Addons database), Kozie as the skin plus the main profile's subtitle and language
  settings in guisettings.xml, each add-on's settings it doesn't have yet (sign-ins included except
  Trakt's: archive.trakt_signin), favorites, a note for Kozie Helper, and kozie-profile-ready.
- Kozie Helper, on finding the note: drops trakt_userlist rows (the main profile's own lists),
  resets the My List flags so this person's lists seed after they sign in, republishes.
- Fallback inside another profile: a one-time "Set up this profile like the main one?" and a menu
  entry, from the setup file the main profile keeps (every 6 h).
Normal backups still leave sign-ins out. Checked end to end on the test Kodi: a profile stuck in
Estuary was fixed from the main profile and opened straight into Kozie, set up.

## Kozie 2.6.0 and Kozie Helper 2.8.0 (6 Dec 2026)

Jimmy: "speed up page switching" and "an easy way to get profile photos".

Faster pages. Measured on the test Kodi: the page windows stay in memory and switching makes no
TMDb Helper calls, so the cost on a Shield is fetching rows again. Two causes, both fixed:
- After any video TMDb Helper changes TMDbHelper.Widgets.Reload, which was in every row's address,
  so every row on every page fetched again (a Python start each). Rows now carry their own
  Kozie.Reload.<page>.<n> (make_slots.py); the service passes TMDb Helper's value only to personal
  rows (homerows.personal: anything not in PUBLIC_INFOS, published as Kozie.<page>.<n>.Personal).
- Every start set Kozie.Rows.Retry after 10 s, so Home's rows all fetched twice. Now settle()
  checks for an empty public row and only then schedules retry_empty 7 s later, which retries if
  one is still empty and done loading (personal rows can be empty for real and don't count).

Profile pictures (avatars.py). 24 original avatars drawn by next/tools/make_avatars.py from Font
Awesome Free icons (CC BY 4.0, credited in LICENSE.txt) on gradients, plus "Use a photo from this
box" (copied into the main profile's helper folder under a new name each time, so no stale cache).
Chosen from Who's watching? (Change picture, for the profile in focus) or Kozie Settings >
Accounts > Profile picture. Kodi can't set a profile's own picture from an add-on, so choices live
in avatars.json by profile name; the picker reads Kozie.Avatar.<place> (main profile's skin
settings, written directly when chosen from another profile) and the side menu Kozie.MyAvatar.

Audio on the player controls. Jimmy: "the osd audio button is missing". It was left out with a
single audio track (most streams). Now always there, with the language under it; its list ends
with Audio settings (Kodi's osdaudiosettings: delay, volume boost), so it's never a dead button.

## Kozie Helper 2.9.0 (6 Dec 2026): subtitles rebuilt

Jimmy: two people talking still showed the second line on top. Cause, confirmed in Kodi 21's
source (DVDSubtitlesLibass.cpp AddEvent): every cue is its own libass event, and libass stacks
events on screen together with the later one above. Files that put an exchange in two cues read
bottom to top. No Kodi setting changes it and a skin can't reach the renderer, so the file must
be fixed before Kodi loads it. The old fix (sublines.py) only joined cues with the same start AND
end, only for .srt files Kozie loaded or found directly in temp, and never saw a4kSubtitles'
automatic downloads (it keeps them in its own addon_data/.../temp/<download>/).

subfix.py replaces sublines.py:
- Overlapping cues (per screen position) become one cue per stretch of time with the lines in
  the order they started; cues starting within 300 ms stay up together until the last ends;
  overlaps under 200 ms are cut instead; separate turns get "-", one sentence split in two
  doesn't; each speaker wrapped to the line limit on their own; {\an8} signs kept apart.
- WebVTT becomes SubRip. Fast: 2000 overlapping cues well under a second.
subtitles.py: the watcher looks in Kodi's temp and subtitle folders, beside the video, and every
service.subtitles.* add-on's data folder (3 levels down, refreshed every 10 s), for .srt and .vtt
saved since playback was asked for (onPlayBackStarted, less 5 s); the video's own subtitle file
that's showing (matched by language) is fixed at start. Each file is fixed and loaded once.
Checked on the test Kodi: a two-speaker file beside the video and one dropped into a4kSubtitles'
folder mid-video both showed in speaking order (Kodi's own track showed them reversed).
Limit: subtitle tracks inside the video itself (MKV, streams) are drawn by Kodi directly.

## Kozie Helper 2.9.1 (6 Dec 2026)

Jimmy: only search for subtitles when the video has none of its own. Kozie's fetch already checked
first; a4kSubtitles' own automatic search can search anyway (with its auto select off it never
checks the video's tracks, and with auto download off it opens its search window every time). So
while Kozie's "Find subtitles by themselves" is on, a4kSubtitles' general.auto_search is turned off
at every start (subtitles.one_searcher); Kozie is the only one searching. The local check
(local_subtitles) now also counts a track with no language (a plain Movie.srt) and ignores forced
tracks.

## Kozie 2.6.1 (6 Dec 2026)

Jimmy: the watched sync pops up at the end of an episode. It's TMDb Helper's "Sync progress"
(DialogProgressBG, its sync_notifications setting) drawn in DialogExtendedProgressBar.xml. The
window has to exist (add-ons fail without it), so its contents hide while Player.HasVideo; the
sync still runs. DialogNotification hides toasts headed "TMDbHelper" (library "Updating...")
during video, and only slides down for the progress panel when that panel is drawn. Kozie's own
notices still show. Checked on the test Kodi.

## Risk to watch

On 2 Dec 2026 a custom-built Kozie theme was dropped in favour of building on Arctic Fuse 3. The
difference this time: a written design system, a fixed screen list, and milestone gates, so it stays
finishable. If a milestone runs long, we cut scope inside it rather than add screens.

## Kozie Fuse 0.1.0 and Kozie Helper 2.10.0 (stage 1 of Kozie Fuse)

- New separate skin `skin.kozie.fuse`, built by `tools/fuse/make_fuse.py` from the published
  Arctic Fuse 3 3.6.3 (pinned by SHA-256). CC BY-NC-SA 4.0, jurialmunkey credited in LICENSE.txt.
- Build fix: upstream's first-load reload cancelled Kodi's "Keep this skin?" question and its
  splash hid that question, so the first switch always went back. Home's builds now wait for the
  question (timer `kozie_home_build`) and the splash steps aside while it is up.
- Kozie Helper 2.10.0: under Kozie Fuse none of Kozie's subtitle handling, player work, Home rows,
  play check or look settings run (`kodi.on_kozie()`); Fuse 3 and Kodi handle those. Update checks
  and picture tidying still run.
- Kozie Repository 1.5.0 adds jurialmunkey's resource folder (splash scenes, Inter font).
- Next: stage 2 (Kozie colors and branding in Fuse), stage 3 (Kozie Settings, setup, help tools,
  profiles, rows and My List under Fuse).

## Kozie Fuse 1.0.0, Kozie Helper 2.11.0, Kozie Backup 1.2.0

- Kozie Fuse is now Kozie's screens with Arctic Fuse 3's player (Jimmy: "look as much like
  regular Kozie as possible while taking the best functional parts of fuse ... to fix subtitles").
  `tools/fuse/make_fuse.py` copies `addons/skin.streamline`, renames Kozie's include files to
  `Kozie_*.xml`, moves Kozie's skin text numbers up by 1000, and brings in Fuse's player windows
  (VideoFullScreen, VideoOSD, seek bar, OSD panels 1140-1153 and 1193, DialogSubtitles,
  DialogSettings, DialogSlider, DialogPlayerProcessInfo) plus only the Fuse include files they
  reach. Fuse's global control defaults become `FuseDefaults_<type>` includes appended to Fuse's
  own controls, so Kozie's screens are untouched. Fuse's color names use Kozie's palette
  (`tools/fuse/fuse-colors.xml`); watched progress is Kozie red.
- Kozie Helper 2.11.0: `kodi.on_kozie()` covers both skins (rows, pages, profiles, settings);
  `kodi.kozie_player()` (Kozie only) gates subtitle tidying, search, lift, track info and the
  live banner. Under Kozie Fuse, "Find subtitles by themselves" is a4kSubtitles' own automatic
  search (`subtitles.hand_back_to_a4k`, `set_a4k_auto_search`).
- Kozie Backup 1.2.0: backs up Kozie Fuse, records the Kozie skin in use, and sets up new
  profiles and restores with that skin.
- Tests: `tests/streamline/test_kozie_fuse.py` checks the built skin and the helper's skin checks.

## Kozie 2.7.0 (published as skin.streamline), Kozie Helper 2.12.0

- Jimmy: "Put it on the repo as regular Kozie so my mother in law's box will get the update."
  `make_fuse.py` now also writes `dist/skin.streamline`: the same build under Kozie's id, name and
  version (`tools/fuse/KOZIE_VERSION`). `make_repo.py` ships skin.streamline from `dist/`
  (FROM_DIST); `addons/skin.streamline` stays Kozie's own source (originality tests unchanged).
  Kozie Fuse is no longer published (same thing under another name).
- Kozie Helper 2.12.0 tells the player apart by a marker the build writes
  (`1080i/Kozie_FusePlayer.xml`): `kodi.fuse_player()`; `kozie_player()` is Kozie without it.
- Player buttons and rows use Kozie's 10 px corners (Fuse's pill textures redrawn); Fuse's
  Textures.xbt isn't shipped (it duplicates the loose pictures and would win over them).
- Dependencies trimmed: no texturemaker or Inter Unicode font pack; only SkinVariables and the
  studio logos are new.

## Kozie 2.7.1: the player in Kozie's style (look only)

- `make_fuse.py` `kozie_player_look()` (patches on Fuse's files) and `kozie_player_look_files()`
  (`1080i/Kozie_FusePlayerLook.xml`, strings 32990-32991, `extras/icons/kozie-cc.png`):
  1. Kozie header: title and episode top left, clock and "Ends at" top right ("Ends at" hides
     while a panel is open). Fuse's clock and "Paused/Playing" heading replaced; "Playing" gone.
  2. Bar fill Kozie red; times as 0:18 and -0:42 (time left).
  3. OSD buttons: Kozie rounded squares (kozie/panel.png), dim at rest; CC icon for subtitles.
  4. Inter Display for Fuse's regular and bold player text.
  5. Audio/subtitle/video settings panels: list on Kozie glass, heading Kozie.Heading size.
  6. Hints: one quiet centered line ("Down for bookmarks and chapters").
  7. Chapter/bookmark captions: time dim on top, name bold below.
  8. "Seeking +00:10", "Paused" etc. in Kozie's body type without Fuse's rule line.

## Kozie 2.7.2

- Glass behind the short track lists shown while the audio or subtitle button is highlighted
  (Fuse's OSD_Stream_Row): five image controls, one per row count 1-4 and 5+, sized to Fuse's
  bottom-aligned five-row box with the settings panel's 24 px edge. Nothing else changed.

## Kozie 2.7.3, Kozie Helper 2.13.0: player colors

- Kozie Settings → Look (only with Fuse's player): "Player highlight" and "Player progress bar",
  eight colors each (`playercolors.py`). They set Fuse's own skin strings `focuscolor.name` and
  `watchedprogresscolor.name`; the highlight also sets `RevertSelectedText` so text on it reads
  (white on red/blue/green/purple/pink, dark on white/gold/teal). Choosing the default clears the
  string. The progress bar now uses `$VAR[ColorWatchedProgress]` (default Kozie red).
  Kozie's own screens keep Kozie's white focus.

## Kozie 2.7.4: one panel

- The glass now holds each whole player panel: the "N items" line, the list, the heading and its
  "Select" hint (y 108-784; track previews start where their "N items" line does). While an
  offset slider is open its heading and ruler draw in DialogSlider (zorder 0, under the panels),
  so the panel splits at y 592: the top part (kozie/fuse-glass-top.png) stays in the panel's
  window, DialogSlider draws the bottom part (fuse-glass-bottom.png) down to 876, pixel-exact.
  A slider opened straight from the player gets its own whole panel (576-876).
- Text on the default white highlight is always dark (ColorSelected also checks that
  focuscolor.name is empty), so a leftover white-text setting can't hide it.
