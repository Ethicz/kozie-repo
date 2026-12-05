# Lists and menus (DialogSelect.xml, DialogContextMenu.xml)

Every "choose one" and the options menu share one shape: a floating panel that slides in from the right,
full height, with the page still visible on the left (its left edge fades into the page). The
keyboard's panel comes up from the bottom; lists and menus come from the side.

```
 0                                  840   1160                              1920
 |  page stays visible (hero art)    ~fade~|  Play with                       |  88
 |                                          |  4 items                         | 136
 |                                          |  [pic] Archive Player            | 192
 |                                          |        1080p · 2.1 GB · ...      |
 |                                          |  [pic] K-Drama Player   (white)  |
 |                                          |  ...                             |
 |                                          |  [ OK ] [ ... ] [ Cancel ]       | 936
 +-------------------------------------------------------------------------- --+
```

Pick from a list (Kodi's select dialog, used by Kodi and every add-on):
- Plain list: one row per choice, 64 high. Nothing behind a row at rest; white tile under focus.
  A second detail sits on the right, dim. The current choice has a tick (subtitles: the track
  that's on). Multi-select: ticks on everything picked, and OK below.
- Detailed list = Kozie's one source picker. Whenever an add-on asks for details (TMDb Helper's
  "Play with", a source list), rows show the add-on's picture, the name, and the details line
  (quality, size, where from) in dark tiles. Whichever add-on asks, sources look the same.
- Up at the top of a list stays put (no wrap to the bottom); Down from the last row reaches the
  buttons. Back cancels.

Options menu (hold OK on a poster):
- The same panel, headed "Options", Kodi's or the add-on's choices as dark rows.
- No background image with Kodi's id 999 on purpose: with it, Kodi moves the menu next to the
  poster; without it the panel stays on the right.
- From inside the menu Kodi can't see the poster's title, so the heading is always "Options".

Add-ons that draw their own screens (some source pickers): Kodi uses a skin's file of the same
name instead of the add-on's own, so Kozie can restyle them one add-on at a time. Waiting on the
list of add-ons on her box (M5 follow-up).
