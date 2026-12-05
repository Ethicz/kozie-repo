# Kodi's own screens (M6)

Usable and on-brand, not redesigned. Each reuses Kozie's parts.

| Screen | File | What it looks like |
| --- | --- | --- |
| Any add-on's settings | DialogAddonSettings.xml | Kozie Settings' page: title and rule, categories as tiles on the left, settings as rows on the right (value right, switches for on/off, < > for choices, sliders), the focused setting's help at the bottom, Defaults / Cancel / OK top right. |
| Kodi's settings pages | SettingsCategory.xml | The same page; Kodi saves as you go; its level button (Basic ... Expert) top right. |
| Kodi's small settings dialogs | DialogSettings.xml | The same page without categories (the player's audio and video settings, profile, source). |
| Kodi settings menu | Settings.xml | Tiles three across: icon, name, a line in plain words (Player, Media, Interface, System, Services, Add-ons, Profiles, File manager, System information, Event log). Reached from Kozie Settings > More > Kodi settings. |
| Add-on browser | AddonBrowser.xml | One column of rows: icon (a puzzle piece for Kodi's folders), name, summary, Kodi's note (version, Enabled). Reached from Kozie Settings > More > Add-ons. |
| Add-on details | DialogAddonInfo.xml | Icon, name, author and version, summary, description; Open, Settings, Update, Enable, Uninstall, Needs, Auto-update along the bottom (Kodi shows the ones that apply). |
| Who's watching? | LoginScreen.xml | Pictures in a centred row (an outline when someone has none), names under them, a white outline on the focused one. |
| Programs, Music, Pictures, Games | MyPrograms.xml, MyMusicNav.xml, MyPics.xml, MyGames.xml | The add-on browser's plain list (Kozie.Plain.Browse). |
| File manager | FileManager.xml | Two folders side by side with their paths above; Kozie's list rows. |

Shared parts: Kozie.Form and its templates, Kozie.Hub.Tile, Kozie.Addon.Row, Kozie.Plain.Browse,
Kozie.Profile (all in Includes_Form.xml). Settings switches, the slider track and knob are drawn
by tools/make_media.py; the switch and knob take their colours from colors/defaults.xml, because
Kodi draws those controls untinted.

## The rest of Kodi's screens

| Screen | File | What it is |
|---|---|---|
| System information | SettingsSystemInfo.xml | Sections on the left (Summary, Storage, Network, Video, Hardware, Live TV when a TV add-on is on, Privacy policy); the section's lines on the right; version at the foot. |
| Profiles | SettingsProfile.xml | The people on the box and Add profile; on the right, "Ask who's watching at start" and "Start as" with who it is. |
| Event log | EventLog.xml | The plain list; Clear, Level and "Show higher levels" top right. |
| Power | DialogButtonMenu.xml | A sheet: Exit Kodi, then Power off, Restart, Sleep, Hibernate when the box supports each. Also Kozie Settings > More > Exit or power off. |
| Subtitle search | DialogSubtitles.xml | A sheet: the service, what it is doing, the services as chips, results (language, file name, SDH), Search by name. |
| Volume and muted | DialogVolumeBar.xml, DialogMuteBug.xml | A small panel top right: speaker and a red bar, grey while muted. |
| Mouse pointer | Pointer.xml | One white arrow with a dark edge (media/kozie/pointer.png, drawn by tools/make_media.py). |
| Favourites | MyFavourites.xml | The plain list, titled Favourites. |
| Configure skin | SkinSettings.xml | Steps back and opens Kozie Settings. |

