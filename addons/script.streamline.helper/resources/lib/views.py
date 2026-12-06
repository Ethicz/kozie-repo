# -*- coding: utf-8 -*-
"""The browse screen's View button (MyVideoNav.xml, id 60): a short list of the views that suit
the folder, the one in use already picked. Picking one switches to it; Kodi remembers the choice
for that kind of folder.

The rules match the views' <visible> conditions in the skin (Includes_Browse.xml,
Kozie.Browse.Titles / Films / People / Plain), so the list never offers a view Kodi would hide."""
import xbmc
import xbmcgui

TITLES = ("movies", "tvshows", "seasons", "sets", "episodes", "videos", "musicvideos")
FILMS = ("movies", "tvshows", "seasons", "sets")
PEOPLE = ("actors", "directors")
PLAIN = ("", "files", "addons", "genres", "studios", "tags", "countries", "years")

# (view id, skin string with its name, the kinds of folder it suits; None = every folder)
VIEWS = (
    (50, 31417, None),
    (51, 31418, TITLES),
    (52, 31419, PLAIN),
    (53, 31420, PEOPLE),
    (54, 31421, FILMS),
    (55, 31422, ("movies", "tvshows", "episodes", "videos", "musicvideos")),
    (56, 31423, TITLES),
    (57, 31424, None),
    (58, 31425, ("movies", "tvshows", "seasons", "sets", "episodes")),
)


def suitable(content):
    """The (id, string) pairs of the views that suit a folder of this content."""
    content = (content or "").strip().lower()
    return [(view, label) for view, label, kinds in VIEWS if kinds is None or content in kinds]


def choose():
    views = suitable(xbmc.getInfoLabel("Container.Content"))
    names = [xbmc.getInfoLabel("$LOCALIZE[%d]" % label) for _, label in views]
    current = xbmc.getInfoLabel("Container.ViewMode")
    picked = names.index(current) if current in names else -1
    pick = xbmcgui.Dialog().select(xbmc.getInfoLabel("$LOCALIZE[31426]"), names, preselect=picked)
    if pick < 0 or pick == picked:
        return False
    xbmc.executebuiltin("Container.SetViewMode(%d)" % views[pick][0])
    return True
