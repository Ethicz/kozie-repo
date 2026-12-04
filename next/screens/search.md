# Search (window 1103)

From the concept canvas's Search board: keys on the left, results on the right, live as you type.

```
 0      176                       896  976                                  1920
 +--+   [ (magnifier)  nosf          ]  Results                              120
 |K |   [a][b][c][d][e][f]              [poster][poster][poster][poster]    232
 |  |   [g][h][i][j][k][l]              [poster][poster][poster][poster]
 |  |   ... six rows: a-z, 0-9
 |  |   [ Space ][ Delete ][ Clear ]
 +--+--------------------------------------------------------------------+ 1080
```

- Keys: 6 x 6 (a-z then 0-9), 112 x 64, 8 px gaps, rounded like the cards. Focus is white with dark
  text; the rest a faint white tile. Below them Space, Delete, Clear.
- Results: TMDb Helper's search for films, shows and people together, four posters across,
  refreshed as the query changes. Before you type: "Start typing to search."
- The query stays between visits; Clear empties it.

| Key | On the keys | On the results |
| --- | --- | --- |
| Arrows | Move between keys; Right from the last column goes to the results; Left from the first opens the rail | Move between posters; Left from the first column goes back to the keys |
| OK | Types the key | Opens the title |
| Back | Opens the rail | Back to the keys |

How typing works: each key sends `NotifyAll(Kozie,SearchKey_<key>)`; Kozie Helper (search.py)
keeps the query in `Window(Home).Property(Kozie.Search.Query)` (and a URL-safe copy for the
results' address). No script starts per key, so it keeps up with the remote.
