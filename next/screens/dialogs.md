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

## Loading spinner (DialogBusy.xml)

A small dark disc in the middle of the screen with a turning white ring. No dimming, no words.
Kodi uses the one file for the cancellable and the plain spinner.

## Notifications (DialogNotification.xml)

A small panel top right, 600 wide: icon, heading, message (scrolls if very long). When the
background progress panel is showing, it slides down below it. Kodi asks the skin for three
icons by name (DefaultIconInfo/Warning/Error.png); make_media.py draws them from Font Awesome,
the error one in Kozie red.

## Number pad (DialogNumeric.xml)

PINs, times, jumping to a minute. Centred panel over the dimmed page:

```
 Enter your PIN
 [<] [   12   ] [>]        < > move between the parts of a time or date
 [ 1 ][ 2 ][ 3 ]
 [ 4 ][ 5 ][ 6 ]
 [ 7 ][ 8 ][ 9 ]
 [Backspace][ 0 ][ Done ]  Done is the brighter glass
```

## Text viewer (DialogTextViewer.xml)

Changelogs, add-on descriptions, long messages: a large centred panel, heading and text, a thin
scroll bar on the right. The scroll bar has focus, so Up and Down scroll; Back closes.
