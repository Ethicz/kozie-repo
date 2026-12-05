# Kozie Settings (KozieSettings.xml)

The screen belongs to Kozie Helper (resources/lib/hub.py). Kodi uses a skin's file of the same
name instead of the add-on's own, so Kozie Next restyles it and the current Kozie keeps the
helper's look. The same way works for any add-on's own screens.

```
 42  116  172                     662                                                1850
 [K] Kozie                                                                                 40
          Settings                                                                        120
          ------------------------------------------------------------------------------  226
          [ Accounts       ]  |   Look                                                    256
          [ Playing        ]  |   Text size, contrast and motion.                         320
          [ Home rows      ]  |   +--------------------------------------------------+   402
          [|Look           ]  |   | Subtitle size                         Small  >   |
          [ More           ]  |   |   Small, Medium, Large or Extra large...         |
                              |   +--------------------------------------------------+
                              |   | Bigger text                              (o  )   |
                              |   +--------------------------------------------------+
```

Laid out after the Kozie design package (screens 24 and 25).

- Top: the Kozie mark and wordmark, the "Settings" title, a thin rule across.
- Left: the five sections as text tiles. Dim on a raised tile at rest, white under focus; while
  you are in its options, the open section keeps a red bar on its left edge, as the side menu
  marks the page you are on. A thin rule separates the two halves.
- Right: the section's name and one line about it, then its options as bordered cards: name, a
  lighter description underneath, and the current setting on the right. Focus is a white
  outline around the card.
  - On/Off options show a switch, red when on.
  - Other values show as text with a chevron ("Connected ›", "Small ›"); red when Kozie Helper
    flags them as needing attention ("Not set up").
- OK runs an option and focus stays on it. Left/Right move between the two lists; Back closes.

Not working yet under Kozie Next: Bigger text, High contrast and Reduce motion. They switch the
current Kozie's font set, colours and motion setting; Kozie Next needs its own (see PLAN, M7).
