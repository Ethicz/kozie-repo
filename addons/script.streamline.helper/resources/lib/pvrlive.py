# -*- coding: utf-8 -*-
"""Live TV (2.5): what the skin needs to know about the TV source, and the small things that make
watching live TV feel like a TV app.

- publish(): Home properties for the Live TV pages' tabs: Kozie.Live.CanTimer (the source can
  schedule recordings) and Kozie.Live.HasRecordings (there is something to play back). Without
  them the Recordings and Scheduled tabs stay hidden, so a plain IPTV list shows no empty pages.
- banner(): after a channel change, Kozie.Live.Banner is set for a few seconds; the skin's channel
  banner (DialogSeekBar.xml) shows while it is.
- setup_once(): the first time a TV source has channels: channel changes happen at once (no
  "confirm the switch" step), and Home gets an "On now" row of channels after its first row.
  Once only: if she removes the row, it stays removed.
"""
import xbmc
import xbmcgui

from . import kodi, traktlists
from .text import t

LIVE_PATH = "pvr://channels/tv/*"   # Kodi's own address for every TV channel
LIVE_STYLE = "Landscape"            # wide cards: the logo, the show on now, its progress
LIVE_GUID = "guid-kzlive"
BANNER = "Kozie.Live.Banner"
BANNER_FOR = "00:05"
CAN_TIMER = "Kozie.Live.CanTimer"
HAS_RECORDINGS = "Kozie.Live.HasRecordings"


def has_channels():
    return kodi.cond("PVR.HasTVChannels")


def capabilities(clients):
    """(can schedule, can record) from PVR.GetClients' list of TV sources."""
    can_timer = any(c.get("supportstimers") for c in clients or [])
    can_record = any(c.get("supportsrecordings") for c in clients or [])
    return can_timer, can_record


def publish():
    """Set or clear the two tab properties on Home. Quietly does nothing without a TV source."""
    home = xbmcgui.Window(10000)
    try:
        clients = kodi.jsonrpc("PVR.GetClients").get("clients") or []
    except (RuntimeError, ValueError, TypeError):
        clients = []
    can_timer, can_record = capabilities(clients)
    recordings = 0
    if can_record:
        try:
            got = kodi.jsonrpc("PVR.GetRecordings", {"limits": {"start": 0, "end": 1}})
            recordings = int((got.get("limits") or {}).get("total") or 0)
        except (RuntimeError, ValueError, TypeError):
            recordings = 0
    _set(home, CAN_TIMER, can_timer)
    _set(home, HAS_RECORDINGS, recordings > 0)
    return can_timer, recordings


def _set(home, name, on):
    if on:
        home.setProperty(name, "1")
    else:
        home.clearProperty(name)


def banner():
    """Show the channel banner for a few seconds (call on AV start or change)."""
    if not kodi.cond("PVR.IsPlayingTV"):
        return False
    xbmcgui.Window(10000).setProperty(BANNER, "1")
    kodi.builtin("CancelAlarm(KozieLiveBanner,true)")
    kodi.builtin("AlarmClock(KozieLiveBanner,ClearProperty(%s,home),%s,silent)" % (BANNER, BANNER_FOR))
    return True


def live_row(label=None):
    """The "On now" row for a page's row file."""
    return {"label": label or t("live_row"), "icon": "", "path": LIVE_PATH, "target": "videos",
            "widget_style": LIVE_STYLE, "guid": LIVE_GUID}


def is_live(row):
    return str(row.get("path", "")) == LIVE_PATH


def with_live_row(rows, at=1):
    """rows with the On now row after the first row (or first if there are none), once."""
    if any(is_live(r) for r in rows):
        return rows, False
    out = list(rows)
    out.insert(min(at, len(out)), live_row())
    return out, True


def setup_once():
    """The first time Live TV has channels. Returns True when done (False: no channels yet)."""
    if not has_channels():
        return False
    try:
        kodi.jsonrpc("Settings.SetSettingValue",
                     {"setting": "pvrplayback.confirmchannelswitch", "value": False})
    except (RuntimeError, ValueError, TypeError) as exc:
        xbmc.log("[Kozie] channel switch setting: %s" % exc, xbmc.LOGDEBUG)
    from . import homerows
    path = traktlists.page_path(homerows.PAGES[0][1])
    rows = traktlists._load_rows(path)
    if rows is None:
        return False   # Home's rows aren't written yet (first start): try again later
    rows, added = with_live_row(rows)
    if added:
        traktlists.save_rows(path, rows)
        homerows.publish_all()
    return True
