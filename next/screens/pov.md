# POV's screens

POV (plugin.video.pov) opens its own windows by file name, and Kodi uses a skin's file of the
same name instead of the add-on's. Kozie Next ships five, written from scratch in Kozie's look
(they read POV's control ids and window properties, listed at the top of each file). POV's own
add-on is unchanged; nothing of POV's is copied.

| POV window | File | Kozie's look |
|---|---|---|
| Choose a source | sources_results.xml | Laid out for scanning: a fixed column for the quality tag, a status icon (red bolt cached, hourglass not cached, server for a file host), how it plays and the service, the size right-aligned so sizes line up, then POV's details ("N/A" left out) and the file name in a quieter tone. Sources that aren't cached are drawn quieter. "3 of 24" top right, and a hint that holding OK opens options and details. |
| (layout) | | A floating panel over the dimmed picture: "Choose a source", the title and how many; a raised row per source: the quality as a tag (the row's left end in black, white letters, a red line after it), then type, service and size, then details and file name; the rest of the row turns white for focus; the poster and plot on the right; "Search all sources" last when POV offers it. All three of POV's results styles (list, info list, wide list) get this layout. |
| Finding sources, starting, resume? | progress_media.xml | The title's picture full screen, darkened like Home; logo or name and year; what POV says; a red bar and spinner, or POV's two buttons when it asks; "Back to cancel". |
| A source's details (Info) | sources_info.xml | A pop-up: the file name, then quality, type, where it was found, service, size, details. |
| A source's options | contextmenu.xml | Kozie's options sheet. |
| Next episode, Still watching?, Skip intro? | episodes.xml | The Up Next panel (Kozie.UpNext): Play now, Hide, Cancel; or Yes and No. |

Not restyled: POV's own info, people and picture viewers (extras.xml, people.xml, slideshow.xml,
thumbviewer.xml, textviewer_media.xml, videoplayer.xml). Kozie's title page covers what extras
did; the rest open rarely. Kodi's own pop-ups POV uses (lists, yes/no, keyboard) are already
Kozie's.

Checked on the test copy with a stand-in script that opens each file with POV's ids and
properties (POV itself isn't installed there). Check with POV on the TV.

The file names are POV's. Fen and other add-ons from the same family use the same names with
the same ids and properties, so they pick up this look too.
