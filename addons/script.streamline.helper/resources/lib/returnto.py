# -*- coding: utf-8 -*-
"""Kozie 2.1: Stop brings her back to the page she played from.

The title page sets the Home property Kozie.Return as it opens (its Trailer button changes it
to "trailer"), and the season page as an episode starts:
    title|<tv or movie>|<tmdb id>       the title page
    trailer|<tv or movie>|<tmdb id>     the title page, from its Trailer button
    season|<tmdb id>|<season>           the season page
When the video starts while one of those pages is still open, the service keeps it (armed). If
she stops the video, the page opens again. A video that plays to its end doesn't (the next
episode, Up Next, or the credits are what she wants then), except a trailer, which goes back to
its title either way. A video started anywhere else forgets it.
"""
import xbmc

PROPERTY = "Kozie.Return"
PAGES_OPEN = "Window.IsVisible(movieinformation) | Window.IsVisible(KozieSeason.xml)"
SETTLE_WAIT = 8      # seconds to wait for the player to close before reopening the page
KINDS = {"tv", "movie"}


def armed(value, page_open):
    """What to reopen for a video that just started: the parsed Kozie.Return, or None."""
    if not page_open:
        return None
    parts = (value or "").strip().split("|")
    if len(parts) != 3 or not all(parts):
        return None
    kind, first, second = parts
    if kind in ("title", "trailer") and first in KINDS and second.isdigit():
        return (kind, first, second)
    if kind == "season" and first.isdigit() and second.isdigit():
        return (kind, first, second)
    return None


def command(target, stopped):
    """The RunScript that reopens the page, or None (nothing armed, or played to the end)."""
    if not target:
        return None
    kind, first, second = target
    if not stopped and kind != "trailer":
        return None
    if kind == "season":
        return "RunScript(script.streamline.helper,action=season,id=%s,season=%s)" % (first, second)
    return "RunScript(script.streamline.helper,action=title,type=%s,id=%s)" % (first, second)


def reopen(cmd, monitor):
    """Once the player has closed (and nothing else started), open the page again."""
    for _ in range(SETTLE_WAIT * 4):
        if not xbmc.getCondVisibility("Player.HasMedia | Window.IsActive(fullscreenvideo)"):
            break
        if monitor.waitForAbort(0.25):
            return
    else:
        return
    if monitor.waitForAbort(0.5) or xbmc.getCondVisibility("Player.HasMedia"):
        return   # something else is playing now (the next episode)
    xbmc.executebuiltin(cmd)
