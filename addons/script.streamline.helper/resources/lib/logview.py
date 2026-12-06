# -*- coding: utf-8 -*-
"""Kozie Settings > More > Recent errors: the newest problems from Kodi's log, on screen.

Kodi has no log screen of its own, so when something fails ("TMDb error") this is where to look.
Every line passes through kodi.redact first: sign-ins, tokens and keys never reach the screen
(or a photo of it)."""
import json
import os
import re

import xbmcgui
import xbmcvfs

from . import kodi
from .text import t

LOG = "special://logpath/kodi.log"
OLD = "special://logpath/kodi.old.log"
SHOW = 40           # problems shown, newest first
READ = 512 * 1024   # only the end of the log is read: logs on some boxes run to many megabytes
# "2026-12-06 10:41:07.123 T:1234   error <general>: ..." (Kodi 21). The time and level are kept.
_LINE = re.compile(r"^(\d{4}-\d\d-\d\d )?(\d\d:\d\d:\d\d)\.\d+ T:\d+\s+(\w+) <[^>]*>: ?(.*)$")
_LEVELS = ("error", "fatal", "warning")


def _tail(path):
    real = xbmcvfs.translatePath(path)
    try:
        with open(real, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - READ))
            data = f.read()
    except OSError:
        return []
    lines = data.decode("utf-8", "replace").splitlines()
    return lines[1:] if size > READ else lines   # the first line may be cut in half


def problems(lines, limit=SHOW):
    """(time, level, text) for the newest problems, newest first. A message Kodi wrote over
    several lines keeps its next lines. Each message is shown once (its newest time), so one noisy
problem repeating can't push the one you're after off the screen."""
    found = []
    for raw in lines:
        m = _LINE.match(raw)
        if m:
            level = m.group(3).lower()
            if level in _LEVELS:
                found.append([m.group(2), level, m.group(4).strip()])
            else:
                found.append(None)
        elif found and found[-1] is not None and raw.strip():
            found[-1][2] += " " + raw.strip()
    out, seen = [], set()
    for item in reversed([f for f in found if f]):
        item = (item[0], item[1], kodi.redact(item[2])[:600])
        if item[2] in seen:
            continue
        seen.add(item[2])
        out.append(item)
        if len(out) >= limit:
            break
    return out


def text(items):
    if not items:
        return t("log_none")
    rows = []
    for when, level, msg in items:
        tag = "[COLOR FFE50914]%s[/COLOR]" % t("log_error") if level != "warning" else t("log_warning")
        rows.append("[B]%s[/B]  %s\n%s" % (when, tag, msg))
    return "\n\n".join(rows)


PASTE = "https://paste.kodi.tv/"   # Kodi's own paste service (its log uploader uses it too)
_PASTE_KEY = re.compile(r"^[A-Za-z0-9]{4,32}$")


def plain(items):
    """The errors as plain text, for sending: no Kodi formatting."""
    return "\n\n".join("%s  %s\n%s" % (when, level.upper(), msg) for when, level, msg in items)


def report(items):
    import xbmc
    head = "Kozie recent errors\nKodi %s\nKozie Helper %s\n\n" % (
        xbmc.getInfoLabel("System.BuildVersionShort") or xbmc.getInfoLabel("System.BuildVersion"),
        xbmc.getInfoLabel("System.AddonVersion(script.streamline.helper)"))
    return head + plain(items)


def upload(text, opener=None):
    """Send text to Kodi's paste service. Returns the short code, or "" when it didn't work."""
    import urllib.request
    req = urllib.request.Request(PASTE + "documents", data=text.encode("utf-8"), method="POST",
                                 headers={"Content-Type": "text/plain; charset=utf-8",
                                          "User-Agent": "Kozie Helper"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=15) as resp:
            key = json.loads(resp.read(4096).decode("utf-8")).get("key", "")
    except (OSError, ValueError, AttributeError):
        return ""
    return key if _PASTE_KEY.fullmatch(str(key)) else ""


def send():
    """Kozie Settings > More > Send recent errors: only what Recent errors shows, already hidden
    of sign-ins and keys, after she says yes. Shows the short code to read out."""
    d = xbmcgui.Dialog()
    items = problems(_tail(LOG) or _tail(OLD))
    if not items:
        d.ok(t("send_title"), t("log_none"))
        return
    if not d.yesno(t("send_title"), t("send_ask")):
        return
    key = upload(report(items))
    if key:
        d.ok(t("send_title"), t("send_done") % ("paste.kodi.tv/" + key))
    else:
        d.ok(t("send_title"), t("send_failed"))


def show():
    lines = _tail(LOG)
    if not lines:
        lines = _tail(OLD)
    xbmcgui.Dialog().textviewer(t("log_title"), text(problems(lines)))
