# Keyboard (DialogKeyboard.xml)

Kodi opens this whenever something needs typing: an add-on's search, a sign-in, a name.
Kodi 21 crashes if a skin has none, so it comes before any TV test. Kozie's own Search page
has its own keys and never opens it.

```
 344                                               1272  1296          1576
 Search for a movie                                   (heading, hidden when empty)   264
 [ dune|                                         (Show password) ]   text box        328
 [1][2][3][4][5][6][7][8][9][0][-][=][`]              [   Done    ]                  464
 [q][w][e][r][t][y][u][i][o][p][[][]][\]              [  Delete   ]
 [a][s][d][f][g][h][j][k][l][;][']                    [   Clear   ]
 [z][x][c][v][b][n][m][,][.][/]                       [  Cancel   ]
 [ Shift•][ Caps ][Symbols][    Space    ][<][>]      [English QWERTY]                752
```

- Solid background, not see-through: the keys' faint tiles go muddy over artwork.
- Kodi fills the letters from the chosen layout (English QWERTY, AZERTY, other languages) and
  hides the keys a row doesn't use, so rows end where the layout ends.
- Shift, Caps and Symbols stay on until pressed again; a small red dot in the corner says so.
  That dot is the only red on the screen.
- The bottom-right button shows the layout's name and switches to the next one.
- Show password appears inside the text box only when typing a password.
- Voice: on Android, the remote's microphone types into this box (Kodi handles it; no button).

| Key | Does |
| --- | --- |
| Arrows | Move between keys. Up/Down keep the column; a column a row doesn't have is skipped. Right from a row's last key goes to the button beside it (Done, Delete, Clear, Cancel) |
| OK | Types the key, or presses the button |
| Back | Cancel |

Kodi's control ids are listed at the top of the XML file.
