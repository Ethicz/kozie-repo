# -*- coding: utf-8 -*-
"""Kozie Settings > More > Recent errors: the newest problems from Kodi's log, on screen.

Kodi has no log screen of its own, so when something fails ("TMDb error") this is where to look.
Every line passes through kodi.redact first: sign-ins, tokens and keys never reach the screen
(or a photo of it)."""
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


def show():
    lines = _tail(LOG)
    if not lines:
        lines = _tail(OLD)
    xbmcgui.Dialog().textviewer(t("log_title"), text(problems(lines)))
