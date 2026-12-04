# Kozie Next: the theme, built from scratch

Branch `kozie-next`. Add-on id `skin.kozie`. Lives in `next/`, outside `addons/`, so the repository
builder (which only reads `addons/` and only ships `SHIP`) can never publish it. Nothing here reaches
her Shield until we decide to switch.

## Why rebuild

Kozie today is Arctic Fuse 3 with Kozie on top: 258 window files and about 43,700 lines of includes,
most of it code Kozie never shows. It is heavy on memory, hard to change without side effects, and
not ours. Kozie Next is written by us, line by line, for the screens Kozie actually has.

## What "not vibe coded" means here

These are the review rules. A change that breaks one doesn't merge.

1. **Design system first.** Every size, gap, colour and font comes from a named token in one file
   (`1080i/Tokens.xml`). No raw numbers or hex values in screens.
2. **One way to do each thing.** One card, one row, one button, one focus style, one dialog frame,
   each a single include with documented parameters. A second variant needs a stated reason.
3. **Drawn before coded.** Each screen gets a sketch (sizes on the 8 px grid, focus order, what Back
   does) in `next/screens/` before its XML.
4. **Small and readable.** A window file stays under about 400 lines; an include does one job. Names
   say what a thing is (`Kozie.Card.Poster`, not `Object_Thing_2`).
5. **Comments say why, not what.**
6. **No dead code.** Nothing unused ships; a test checks every include and variable is referenced.
7. **Tested.** Structure tests (XML parses, ids unique per window, every focusable control has
   navigation, tokens only), plus screenshots on the Kodi 21 test copy for every screen, at 1080p.
8. **Checked on the real TV** before a milestone counts as done.

## Fixed decisions (carried over, not reopened)

- Netflix-style: black background, red brand (#F20D30), left icon rail with Kozie logo, rows of cards,
  big title art on Home and title pages. Kozie branding and icons, tagline "Make yourself comfortable."
- Remote first, touch never hurts it. Rail moves on Up/Down, opens on OK/Right. Back never asks.
  Hold Back goes Home. No sub-menus.
- Home rows: Continue Watching, Top 10 TV, Trending Now, Top 10 Movies, New Episodes, K-Dramas, Movie
  Genres; Trakt lists added from Kozie Settings. Posters except Continue Watching and genre tiles.
- Title page: Information first in the long-press menu; next episode above seasons; watched ticks.
- Player: icons only, no words under buttons; Audio/Subtitles open on OK in a compact bottom-right
  list (language names, a tick, Off first); subtitle size in the list; calm black start cover.
- Subtitles: no black box; a4kSubtitles recommended; auto-load when none in her language.
- Plays nothing itself: Play goes to TMDb Helper and whatever player the viewer set up.
- Kozie Settings is one screen (Kozie Helper's window, restyled to the new tokens).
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
| M1 | Foundation | Tokens, fonts, Startup, Home (rail, hero, rows) | Home works by remote and touch on the TV |
| M2 | Browsing | Movies, TV Shows, Search (voice hint), genre pages | All rail pages reachable, rows load top-first |
| M3 | Title page | Movie and show info, seasons, episodes, cast | Play, My List, Trailer, Episodes, More work |
| M4 | Player | Video OSD, seek bar, pickers, start cover, Up Next | Feature parity with Kozie 1.8 player |
| M5 | Dialogs | Select, Yes/No, OK, Busy, Notification, Keyboard, Context menu, Kozie Settings | Every common dialog in the Kozie style |
| M6 | Kodi's own windows | Settings, Add-on browser, File manager, Profiles ("Who's watching?") | Usable and on-brand, not redesigned |
| M7 | Switch | Kozie Helper migration, repo release as `skin.kozie` | Her TV runs Kozie Next; old skin retired |

Windows Kodi requires but Kozie doesn't feature (music, pictures, games, PVR guide) get one plain,
shared layout in M6 instead of bespoke screens.

## How we work

- One milestone at a time; each ends with screenshots and a TV check by Jimmy.
- Commits on `kozie-next` only. `source` and the published repository keep Kozie 1.x until M7.
- Kozie 1.x gets fixes only, no new features, while Kozie Next is built.

## Risk to watch

On 2 Dec 2026 a custom-built Kozie theme was dropped in favour of building on Arctic Fuse 3. The
difference this time: a written design system, a fixed screen list, and milestone gates, so it stays
finishable. If a milestone runs long, we cut scope inside it rather than add screens.
