# Keyboard (DialogKeyboard.xml)

Kodi opens this whenever something needs typing: an add-on's search, a sign-in, a name.
Kodi 21 crashes if a skin has none. Kozie's own Search page has its own keys and never opens it.

A sheet that slides up from the bottom (Jimmy, 4 Dec): the page stays visible above it, so
results that update as you type stay in view. No dimming; the sheet's top edge fades into the page.

```
 0                                                                                    1920
 |  (page stays visible: hero, rows, or live results)                                   |
 |  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~ soft fade into the sheet ~~~~~~~~~~~~~~~~~~~~~~~~~~~~  | 448
 |      272                                                              1648            | 608
 |      Search for a movie                                    English QWERTY             |
 |      [ dune|                                              (Show password) ]           |
 |      [  Shift•  ] [1][2][3][4][5][6][7][8][9][0][-][=][`] [   Done    ]               |
 |      [  Caps    ] [q][w][e][r][t][y][u][i][o][p][[][]][\] [  Delete   ]               |
 |      [ Symbols  ] [a][s][d][f][g][h][j][k][l][;][']       [  Space    ]               |
 |      [ Language ] [z][x][c][v][b][n][m][,][.][/]          [  Clear    ]               |
 +--------------------------------------------------------------------------------------+ 1080
```

Why this shape (what the best TV keyboards do):
- A compact centred block rather than an edge-to-edge bar: Gboard for Android TV moved to a
  narrower keyboard in its TV redesign.
- A grid, never one long line of letters: Apple TV users overwhelmingly prefer its Grid layout.
- Fewer buttons: no Cancel (Back cancels) and no cursor arrows (Left/Right inside the text box
  move the cursor). Modifiers on the left, actions on the right, letters in the middle.
- Done is the main action, so it is a brighter tile even at rest. Still no red for focus.
- Shift, Caps and Symbols stay on until pressed again; a small red dot in the corner says so.
- Language switches to the next keyboard layout; its name sits top right. (Kodi writes the long
  name onto the button itself, so the skin hides that text and draws "Language".)
- Show password appears inside the text box only when typing a password.
- Voice: on Android, the remote's microphone types into this box (Kodi handles it; no button).

| Key | Does |
| --- | --- |
| Arrows | Move between keys. Up/Down keep the column; a column a row doesn't have is skipped. Left/Right from a row's end goes to the button beside it; Up from the top row goes to the text box |
| OK | Types the key, or presses the button |
| Back | Cancel |

Kodi's control ids, and the ones left out, are listed at the top of the XML file.
