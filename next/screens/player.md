# Player (VideoOSD.xml, DialogSeekBar.xml, VideoOSDBookmarks.xml, VideoFullScreen.xml)

The concept's player, in the Kozie design package's style. Nothing sits over a playing picture
until you press OK; then the controls. Red only for progress and the countdown.

```
 96                                                                     1824
 Show title                                                          9:58 PM    56
 S1 E4  •  Episode title  •  Chapter name                    Ends at 11:04 PM   120

                                              +---------------------------+
                                              | Subtitles                 |  330 the track
                                              | Off                       |      list, when
                                              | English               ✓   |      open
                                              | English            SDH    |
                                              +---------------------------+
 ======|=======|=====###########|=======|========================      896 bar (red: how far
 0:28:14                       Paused                    -1:05:46     916   in; grey: loaded)
 [▶] [«] [»]               Down for chapters              [♪] [CC] [⏭]  968 buttons
```

## Parts

| Part | What it does |
| --- | --- |
| Header | Show (or film) name; season, episode and its name (or the year); the chapter. Clock, and when it will end. |
| Bar | Red progress over grey loaded-ahead, a white mark where each chapter starts. Elapsed left, "Paused" centre, time left right. |
| Left buttons | Play/pause, back 10 s, forward 10 s. |
| Right buttons | Audio, Subtitles (Kozie Helper's track list), next in the playlist (only when there is one). |
| Track list | A sheet bottom right: language names with short notes ("Commentary  •  5.1", "SDH"), a tick on the one playing, Off first and the subtitle size last for subtitles. OK switches at once; the list stays open. |
| Chapters | Down from the buttons: a strip of stills along the bottom, start time and name under each. OK jumps there. The bar and buttons step aside while it is open. |
| Bar alone | Paused, seeking or skipping with the controls closed: just the bar, lower down. Only over a full-screen video. |
| Start cover | While a video starts: black, "Starting  •  name", a spinner. |
| Up Next | The Up Next add-on's countdown, "Still watching?" and skip button, as a panel bottom right (Includes_Player.xml, Kozie.UpNext). |

## Heights (subtitles)

Kozie Helper lifts subtitles while the controls show (subtitlelift.py): to 19% of the screen
for the full controls and 13.5% for the bar alone. The full controls' bar sits at 896 (17%
from the bottom) and the bar alone at 964 (11%), so lifted subtitles stay clear of both.

## Remote

| Key | Controls | Track list | Chapters |
| --- | --- | --- | --- |
| Left / Right | Between buttons | | Along the strip |
| Up / Down | Down: chapters | Through the rows | Up: back to the controls |
| OK | The button | Switch | Jump to that chapter |
| Back | Close the controls | Close the list | Back to the controls |
