# -*- coding: utf-8 -*-
"""The player's Audio and Subtitles lists (Kozie 2).

RunScript(script.streamline.helper,action=tracks,type=audio|subtitles) opens a small picker over
the playing video. Each row is a language name with a short note beside it ("Commentary",
"5.1", "SDH"), a tick on the one playing, Off first for subtitles and the subtitle size last.
OK switches straight away and the list stays open, so you can hear or see the change.

Kozie 2 draws the window (its own script-kozie-tracks.xml replaces the plain one here).
Kodi's JSON-RPC gives everything needed: Player.GetProperties for the tracks, Player.SetAudioStream
and Player.SetSubtitle to switch."""
import re

import xbmc
import xbmcgui

from resources.lib import appearance, flags
from resources.lib.kodi import jsonrpc
from resources.lib.text import t

KINDS = ("audio", "subtitles")
UNKNOWN = ("", "und", "unk", "unknown")
REGION = re.compile(r"\(([^()]{2,30})\)")
CHANNELS = {1: "ch_mono", 2: "ch_stereo", 6: "5.1", 8: "7.1"}


def region(name):
    """"Spanish (Latin America) Dub" -> "Latin America": the part a language name leaves out."""
    found = REGION.search(name or "")
    return found.group(1).strip() if found else ""


def channel_note(channels, words):
    word = CHANNELS.get(channels)
    if word is None:
        return words["ch_many"] % channels if isinstance(channels, int) and channels > 2 else ""
    return words.get(word, word)


def notes(kind, stream, words):
    """Short notes for a track, most telling first: what it is, then how it sounds."""
    name = (stream.get("name") or "").lower()
    out = []
    if kind == "audio":
        if "comment" in name:
            out.append(words["commentary"])
        if stream.get("isimpaired") or "descri" in name:
            out.append(words["described"])
        channels = channel_note(stream.get("channels"), words)
        if channels:
            out.append(channels)
    else:
        if stream.get("isimpaired") or "sdh" in name:
            out.append(words["sdh"])
        if stream.get("isforced") or "forced" in name:
            out.append(words["forced"])
    return "  •  ".join(out)


def track_label(stream, position, language_name, words):
    code = (stream.get("language") or "").strip().lower()
    name = language_name(code) if code not in UNKNOWN else ""
    if not name:
        return words["track"] % position
    where = region(stream.get("name"))
    return "%s (%s)" % (name, where) if where and where.lower() != name.lower() else name


def rows(kind, props, language_name, words, size_name="", flag_of=None):
    """Every row the picker shows, top to bottom. Each is a dict: label, label2, action
    (audio, subtitle, off, size), value (the track index for audio and subtitle), current, and
    flag (the country whose flag goes beside a language, "" for none; flag_of(stream) decides)."""
    flag = flag_of or (lambda stream: "")
    out = []
    if kind == "audio":
        playing = (props.get("currentaudiostream") or {}).get("index")
        for n, s in enumerate(props.get("audiostreams") or [], 1):
            out.append({"label": track_label(s, n, language_name, words), "label2": notes("audio", s, words),
                        "action": "audio", "value": s.get("index"), "current": s.get("index") == playing,
                        "flag": flag(s)})
        return out
    enabled = bool(props.get("subtitleenabled"))
    shown = (props.get("currentsubtitle") or {}).get("index") if enabled else None
    out.append({"label": words["off"], "label2": "", "action": "off", "value": None, "current": not enabled,
                "flag": ""})
    for n, s in enumerate(props.get("subtitles") or [], 1):
        out.append({"label": track_label(s, n, language_name, words), "label2": notes("subtitles", s, words),
                    "action": "subtitle", "value": s.get("index"), "current": enabled and s.get("index") == shown,
                    "flag": flag(s)})
    out.append({"label": words["size"], "label2": size_name, "action": "size", "value": None, "current": False,
                "flag": ""})
    return out


def switch(row, player_id):
    """What a row does when chosen, as one JSON-RPC call (or the size step)."""
    if row["action"] == "audio":
        return "Player.SetAudioStream", {"playerid": player_id, "stream": row["value"]}
    if row["action"] == "subtitle":
        return "Player.SetSubtitle", {"playerid": player_id, "subtitle": row["value"], "enable": True}
    if row["action"] == "off":
        return "Player.SetSubtitle", {"playerid": player_id, "subtitle": "off"}
    return None, None


# ---- Kodi side -------------------------------------------------------------------------------

WORD_KEYS = ("off", "size", "commentary", "described", "sdh", "forced", "ch_mono", "ch_stereo", "ch_many", "track")


def _words():
    return {k: t("tracks_" + k) for k in WORD_KEYS}


def _language_name(code):
    return xbmc.convertLanguage(code, xbmc.ENGLISH_NAME) or ""


def _flag_of(stream):
    return flags.country(stream.get("language"), stream.get("name"),
                         lambda code: xbmc.convertLanguage(code, xbmc.ISO_639_1))


def _video_player():
    for p in jsonrpc("Player.GetActivePlayers") or []:
        if p.get("type") == "video":
            return p.get("playerid")
    return None


def _props(player_id):
    return jsonrpc("Player.GetProperties", {"playerid": player_id, "properties": [
        "audiostreams", "currentaudiostream", "subtitles", "currentsubtitle", "subtitleenabled"]})


class TrackPicker(xbmcgui.WindowXMLDialog):
    LIST = 100

    def __init__(self, *args, **kwargs):
        super().__init__(*args)
        self.kind = kwargs.get("kind", "audio")
        self.player_id = kwargs.get("player_id")
        self.shown = []

    def onInit(self):
        self.setProperty("Kozie.Tracks.Heading", t("tracks_" + self.kind))
        self.fill(first=True)
        self.setFocusId(self.LIST)

    def fill(self, first=False):
        size_name = appearance.size_label(appearance.subtitle_size()[0]) if self.kind == "subtitles" else ""
        self.shown = rows(self.kind, _props(self.player_id), _language_name, _words(), size_name, _flag_of)
        lst = self.getControl(self.LIST)
        keep = lst.getSelectedPosition()
        lst.reset()
        items = []
        for row in self.shown:
            li = xbmcgui.ListItem(row["label"], row["label2"])
            li.select(row["current"])   # the skin's list row ticks a selected item
            li.setProperty("action", row["action"])
            li.setProperty("flag", row.get("flag", ""))
            items.append(li)
        lst.addItems(items)
        if first:
            keep = next((i for i, r in enumerate(self.shown) if r["current"]), 0)
        lst.selectItem(max(0, min(keep, len(items) - 1)))

    def onClick(self, control_id):
        if control_id != self.LIST:
            return
        pos = self.getControl(self.LIST).getSelectedPosition()
        if not 0 <= pos < len(self.shown):
            return
        row = self.shown[pos]
        if row["action"] == "size":
            appearance.next_subtitle_size()
        else:
            method, params = switch(row, self.player_id)
            jsonrpc(method, params)
            xbmc.sleep(150)   # Kodi reports the new track a moment after switching
        self.fill()


def open_picker(kind):
    if kind not in KINDS:
        return False
    player_id = _video_player()
    if player_id is None:
        return False
    from resources.lib.text import addon
    win = TrackPicker("script-kozie-tracks.xml", addon().getAddonInfo("path"), "Default", "1080i",
                      kind=kind, player_id=player_id)
    win.doModal()
    del win
    return True
