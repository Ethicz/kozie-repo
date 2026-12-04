# Kozie Settings (KozieSettings.xml)

The screen belongs to Kozie Helper (resources/lib/hub.py). Kodi uses a skin's file of the same
name instead of the add-on's own, so Kozie Next restyles it and the current Kozie keeps the
helper's look. The same way works for any add-on's own screens.

```
 30   176                       704                                              1824
 [K]                                                                                    40
      Settings                  Look                                                   88/112
                                Text size, contrast and motion.                        160
      [(o) Accounts      ]      Subtitle size                              Small       232
      [(>) Playing       ]        Small, Medium, Large or Extra large...
      [::  Home rows     ]      Bigger text                                 (o  )
      [##  Look          ]        Makes every word on screen larger...
      [*   More          ]      Reduce motion                               (  o)  red = on
```

- Left: the five sections with Font Awesome icons (Kozie Helper tags each with its key). Dim at
  rest; the open section keeps a soft glass tile while you are in its options; white under focus.
- Right: the section's name and one line about it, then its options: name, a lighter
  description underneath, and the current setting on the right.
  - On/Off options show a switch, red when on (the one accent on this screen).
  - Other values show as text ("Connected", "Ask every time", "Small"); red when Kozie Helper
    flags them as needing attention ("Not set up").
- OK runs an option and focus stays on it. Left/Right move between the two lists; Back closes.

Not working yet under Kozie Next: Bigger text, High contrast and Reduce motion. They switch the
current Kozie's font set, colours and motion setting; Kozie Next needs its own (see PLAN, M7).
