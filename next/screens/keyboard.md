# Keyboard (DialogKeyboard.xml)

Kodi opens this whenever something needs typing: an add-on's search, a sign-in, a name.
Kodi 21 crashes if a skin has none.

A sheet that slides up from the bottom (Jimmy, 4 Dec): the page stays visible above it, so
results that update as you type stay in view. No dimming; the sheet's top edge fades into the page.
Laid out like a real keyboard (Jimmy, 4 Dec).

```
 0                                                                                    1920
 |  (page stays visible: hero, rows, or live results)                                   |
 |  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~ soft fade into the sheet ~~~~~~~~~~~~~~~~~~~~~~~~~~~~  | 408
 |          386                                                   1534                     | 568
 |          Search for a movie                                                           |
 |          [ dune|                                       (Show password) ]              |
 |          [1][2][3][4][5][6][7][8][9][0][-][=][`][ Backspace ]                         |
 |          [ Symbols•][q][w][e][r][t][y][u][i][o][p][[][]][\]                           |
 |          [ Caps ][a][s][d][f][g][h][j][k][l][;]['][  Done   ]                         |
 |          [ Shift  ][z][x][c][v][b][n][m][,][.][/][  Clear   ]                         |
 |                       [            Space             ]                                |
 +--------------------------------------------------------------------------------------+ 1080
```

- Rows step in like a real keyboard; every row ends on the same right edge. Backspace top right,
  Done in the Enter spot, Shift bottom left, a Space bar underneath. Keys are 64 x 56, dark
  glass, 12 px apart (Jimmy asked for darker keys and more room, 4 Dec).
- Kodi fills the letters from the layout chosen in Kodi's settings and hides keys a row doesn't
  use; the wide keys close up behind them.
- Done is the main action: the same glass, brighter at rest.
- Shift, Caps and Symbols stay on until pressed again; a small red dot in the corner says so.
- Not here on purpose: Cancel (Back cancels), cursor arrows (Left/Right inside the text box move
  the cursor), a language switch (set once in Kodi's settings; Jimmy: unnecessary).
- Show password appears inside the text box only when typing a password.
- Opens on q every time.

Voice (Android):
- In this keyboard, holding OK starts Kodi's own speech-to-text (Kodi's default keymap does
  this); what she says lands in the box, then Done.
- On Kozie's Search page, holding OK opens this keyboard already listening, headed "Say a movie,
  show or person"; Done searches for it. Kozie Helper installs a one-line keymap for that page
  (resources/keymaps/kozie_next_voice.xml) only while Kozie Next is the skin.
- Checked on the test copy up to Kodi's speech request (Linux has no speech engine). The words
  themselves need the TV check.

| Key | Does |
| --- | --- |
| Arrows | Move between keys. Up/Down keep the column; a column a row doesn't have is skipped. Down from the last row's letters goes to Space |
| OK | Types the key, or presses the button. Hold to talk (Android) |
| Back | Cancel |

Kodi's control ids, and the ones left out, are listed at the top of the XML file.
