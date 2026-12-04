# Search (window 1103)

From the concept canvas's Search board: keys on the left, results on the right, live as you type.

```
 0      176                       896  976                                  1920
 +--+   [ (magnifier)  dune          ]  Movies (Trending movies before typing) 120
 |K |   [1][2][3][4][5][6][7][8][9][0]  [poster][poster][poster][poster]...
 |  |   [Q][W][E][R][T][Y][U][I][O][P]  TV Shows (Trending shows)
 |  |   [A][S][D][F][G][H][J][K][L]['] [poster][poster][poster][poster]...
 |  |   [Z][X][C][V][B][N][M][-][&]     People
 |  |   [ Space ][ Backspace ][ Clear ]    [photo][photo]...
 +--+--------------------------------------------------------------------+ 1080
```

- Keys: a regular QWERTY board in ten straight columns (Up and Down keep the column), 64 x 64,
  8 px gaps, rounded like the cards. Focus is white with dark text; the rest a faint white tile.
  Below them Space, Backspace, Clear.
- Results: three rows, Movies, TV Shows and People, refreshed as the query changes. Before you type,
  Trending movies and Trending shows. A row with no matches fades out but stays in place (Kodi only
  re-reads a list's address while it is on screen); if all three are empty: "No results. Try
  fewer letters."
- The query stays between visits; Clear empties it.

| Key | On the keys | On the results |
| --- | --- | --- |
| Arrows | Move between keys; Right from the last column goes to the results; Left from the first opens the rail | Move along a row, Up/Down between rows; Left from the first card goes back to the keys |
| OK | Types the key | Opens the title |
| Back | Opens the rail | Back to the keys |

How typing works: each key sends `NotifyAll(Kozie,SearchKey_<key>)`; Kozie Helper (search.py)
keeps the query in `Window(Home).Property(Kozie.Search.Query)` (and a URL-safe copy for the
results' address). No script starts per key, so it keeps up with the remote.
