# Home

1920 x 1080, 8 px grid. Token names in brackets.

```
 0      136                640                                         1920
 +--+   +------------------+-------------------------------------------+  0
 |K |   |                  |                                           |
 |  |   | LOGO or TITLE    |  fan art of the focused title             |  152 [Hero.TextTop]
 |  |   | (760 x 200)      |  1280 x 720, fades left and down          |
 |H |   | 2026 · PG · Drama|                                           |  376 [Hero.MetaTop]
 |S |   | plot, 3 lines    |                                           |  424 [Hero.PlotTop]
 |  |   +------------------+-------------------------------------------+
 |  |   Row heading                                                       600 [Rows.Top]
 |  |   [card][card][card][card][card][card][card][card] -> off screen    656
 |  |   Next row heading (peeks)
 +--+--------------------------------------------------------------------+ 1080
 rail (list 9000)        rows column (grouplist 5000), 1784 wide to the edge
```

## Parts

| Part | What it shows |
| --- | --- |
| Rail | Kozie mark; Home and Kozie Settings icons. With focus: 360 wide, labels, page darkens. |
| Hero | The focused film or show. Logo if TMDb has one, else the title. Hidden for genres and the rail. |
| Rows | Continue Watching (wide, progress bar), Top 10 TV Shows Today, Trending Now, Top 10 Movies Today, New Episodes, K-Dramas (posters), Movie Genres (tiles). |

## Remote

| Key | On a row | On the rail |
| --- | --- | --- |
| Up / Down | Row above / below, skipping empty rows | Previous / next item |
| Left | Previous card; from the first card, the rail | |
| Right | Next card | Back to the rows, same card as before |
| OK | Opens the title page (screens/title-page.md); Continue Watching plays; a genre tile opens the genre | Runs the item |
| Back | Opens the rail | Back to the rows |

## Behaviour

- Rows above the focused one fade out, so the focused row reads as the top of the page.
- A row with nothing in it hides; Up/Down passes straight over it.
- 10 s after Home first opens, every row asks TMDb Helper again, once, to pick up rows it
  refreshed in the background.
