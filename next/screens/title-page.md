# Title page (DialogVideoInfo.xml)

What OK on a film or show opens. Built from the Kozie Skin Concept's movie and show pages,
in the Kozie design package's style, and from Home's own parts: the hero on top, a row of
buttons, then rows of cards. Kodi's info screen (window 12003, "movieinformation") shows it;
inside it, `ListItem` keeps meaning the title you opened even while a row has focus (tested
on Kodi 21, 4 Dec), so the hero and every row address read it directly.

```
 0      172                                                                  1920
 +------+------------------------------------------------------------------+   0
 |      | SERIES                                                           |  72 [Hero.KickerTop]
 |      | LOGO or TITLE                       fan art, darker to the left  | 112 [Hero.TextTop]
 |      | 2022 • TV-MA • Drama • 3 seasons    and to the bottom            | 324 [Hero.MetaTop]
 |      | plot, three lines                                                | 376 [Hero.PlotTop]
 |      | [ Play S1 E4 ] [ Trailer ] [ My List ]                           | 512 [Info.ButtonsTop]
 |      | Season 1                                                         | 600 [Rows.Top]
 |      | [episode][episode][episode][episode] ->                          |
 |      | Seasons (peeks)                                                  |
 +------+------------------------------------------------------------------+ 1080
```

## Rows

| Row | Film | Show | OK on a card |
| --- | --- | --- | --- |
| 5101 Season N | | episodes of the chosen season, wide stills with "E4  Title" and a watched tick | plays it |
| 5102 Seasons | | season posters, "Season 2" along the bottom | shows that season in the row above |
| 5103 Cast | photo, name and character | the same | that person's films and shows |
| 5104 More like this | TMDb's recommendations | the same | that title's page (Kozie Helper `action=title`) |

Rows that come back empty hide, as on Home; the season row stays in place on show pages
because its address changes when you pick a season.

## Buttons (grouplist 9001)

- **Play**: films play through TMDb Helper's default player. Shows play the next episode when
  TMDb Helper knows one (it needs watch history: Trakt or Kodi's own), labelled "Play S1 E4";
  otherwise the first episode.
- **Trailer**: only when TMDb lists a video and the YouTube add-on is installed.
- **My List**: TMDb Helper's Trakt menu (add to watchlist, mark watched); not signed in to
  Trakt, Kozie's sign-in instead.

## Remote

| Key | On the buttons | On a row |
| --- | --- | --- |
| Up / Down | Down to the rows | Row above / below; Up from the first row to the buttons |
| Left / Right | Between buttons | Along the row |
| OK | The button | See the table above |
| Back | Closes the page | Back to the buttons |

## How it opens

Every row in Kozie says what OK does (Kozie.Row `click`): on Home, Movies, TV Shows and Search
a film or show opens this page (`Action(Info)`); Continue Watching plays; genre tiles open the
genre. Inside this page Kodi won't open a second info screen, so "More like this" asks Kozie
Helper, which closes this page and opens the new one.
