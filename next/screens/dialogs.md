# Pop-ups (DialogConfirm.xml)

One window for three of Kodi's pop-ups: yes/no questions, OK messages, and Kodi's own progress
("Installing update", with Cancel).

```
           480                                         1440
           +-------------------------------------------+
           |                                           |
           |  Sign in to Trakt?                        |   heading
           |  My List keeps the shows and movies you   |   text: 1 to 4 lines, then it scrolls
           |  save on Trakt. Sign in now to see them.  |
           |  ======================-----------------  |   progress (progress pop-ups only)
           |  [   Yes   ] [   No    ] [ third ]        |   buttons Kodi uses, left to right
           |                                           |
           +-------------------------------------------+
```

- The panel stays one size (960 x 400, centred) and its content sits in the middle of it, so a
  one-line message and a four-line one both look settled. Long text scrolls on its own.
- The page behind is dimmed.
- Buttons are the one Kozie button: rounded like the cards, white with dark text when focused.
- The skin never chooses the focused button. Kodi does: No on a yes/no (the safe answer),
  Yes when the add-on asks for it, OK on a message, Cancel on progress.
