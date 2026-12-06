# -*- coding: utf-8 -*-
"""Keeping Kozie quick: English first, lighter pictures, and a tidy picture cache.

- english_first (once): Kodi picks English audio and English subtitles when a video has them,
  and looks for English when it downloads subtitles.
- lighter_pictures (once): Kodi keeps its copies of posters and backgrounds at sizes that look
  sharp at the size Kozie shows them, not at full resolution. Kodi reads this from
  advancedsettings.xml when it starts; anything else in that file is kept, and the file as it
  was is saved beside it once (advancedsettings.xml.kozie-backup).
- tidy_pictures: every few days, while nothing plays, Kodi forgets pictures it hasn't shown for
  a while (its own Textures.RemoveTexture, so its picture list and the files stay in step).
  Kozie Settings > More has "Clear picture cache" to do it now.
"""
import os
import time
import xml.etree.ElementTree as ET

import xbmc
import xbmcvfs

from . import appearance, kodi

ENGLISH = "English"
UK_ENGLISH = "resource.language.en_gb"   # Kodi's default
US_ENGLISH = "resource.language.en_us"   # Kodi's English (US) pack, installed only when asked
# Pictures: posters, stills and logos never show taller than about 540 px in Kozie;
# backgrounds sit under a shade, where 720 px looks as good as 1080 and decodes much faster.
PICTURE_SIZES = (("imageres", "540"), ("fanartres", "720"))
ADVANCED = "special://profile/advancedsettings.xml"
BACKUP_SUFFIX = ".kozie-backup"

TIDY_EVERY_DAYS = 3        # how often the cache is tidied
UNUSED_DAYS = 3            # a picture not shown for this long is let go
CLEAR_NOW_DAYS = 1 / 24.0  # "Clear picture cache": everything not on screen in the last hour
BATCH = 50                 # pictures removed between checks that nothing has started playing


def english_first():
    """None if Kodi could not be asked."""
    if appearance.get("locale.audiolanguage") is None:
        return None
    ok = appearance.put("locale.audiolanguage", ENGLISH)
    ok = appearance.put("locale.subtitlelanguage", ENGLISH) and ok
    wanted = appearance.get("subtitles.languages") or []
    if ENGLISH not in wanted:
        ok = appearance.put("subtitles.languages", [ENGLISH] + list(wanted)) and ok
    return ok


def american_english():
    """Kodi's own words in American English: switch Kodi's language from its default English (UK)
    to English (US), once, on a box that already has the English (US) pack (Kozie never needs it:
    Kozie's own words are American English in any case; Look > American English installs it).
    Leaves any other language she chose alone. None (look again next start) while Kodi can't be
    asked or the pack isn't there."""
    language = appearance.get("locale.language")
    if language is None:
        return None
    if language != UK_ENGLISH:
        return True
    if not kodi.has_addon(US_ENGLISH):
        return None
    return appearance.put("locale.language", US_ENGLISH) or None


def us_english_on():
    return appearance.get("locale.language") == US_ENGLISH


def set_us_english(on):
    """Look > American English. On: install Kodi's English (US) pack if needed (Kodi asks first),
    then switch Kodi to it. Off: back to Kodi's default English (UK). True when done."""
    if on and not kodi.has_addon(US_ENGLISH):
        kodi.run_and_wait("InstallAddon(%s)" % US_ENGLISH, settle=3, total=180,
                          done=lambda: kodi.has_addon(US_ENGLISH))
        if not kodi.has_addon(US_ENGLISH):
            return False
    return bool(appearance.put("locale.language", US_ENGLISH if on else UK_ENGLISH))


def merged_settings(text, sizes=PICTURE_SIZES):
    """advancedsettings.xml text (or "" for none) -> the text with Kozie's picture sizes set and
    everything else kept. None if the file can't be read as Kodi's settings: Kozie leaves a file
    it doesn't understand alone."""
    if text.strip():
        try:   # keep her comments too
            root = ET.fromstring(text, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
        except ET.ParseError:
            return None
        if root.tag != "advancedsettings":
            return None
    else:
        root = ET.Element("advancedsettings", {"version": "1.0"})
    for tag, value in sizes:
        node = root.find(tag)
        if node is None:
            node = ET.SubElement(root, tag)
        node.text = value
    ET.indent(root, space="    ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def lighter_pictures():
    """True once the sizes are in advancedsettings.xml (Kodi uses them from its next start)."""
    path = xbmcvfs.translatePath(ADVANCED)
    text = ""
    if os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    new = merged_settings(text)
    if new is None:
        return True   # her own file in a shape Kozie doesn't know: leave it, and don't try again
    if new == text:
        return True
    if text and not os.path.exists(path + BACKUP_SUFFIX):
        with open(path + BACKUP_SUFFIX, "w", encoding="utf-8") as f:
            f.write(text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    return True


def cutoff(now, days):
    """Kodi's date format for 'days ago'."""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now - days * 86400))


def due(last, now, every=TIDY_EVERY_DAYS):
    try:
        return now - float(last or 0) >= every * 86400
    except ValueError:
        return True


def unused_pictures(before):
    """Ids of cached pictures not shown since `before` (Kodi's own date text)."""
    found = kodi.jsonrpc("Textures.GetTextures", {
        "properties": ["url"],   # the id always comes back; "textureid" is not a field Kodi accepts
        "filter": {"field": "lastused", "operator": "lessthan", "value": before}}).get("textures") or []
    return [t["textureid"] for t in found if "textureid" in t]


def tidy_pictures(days=UNUSED_DAYS, monitor=None, now=None):
    """Remove pictures not shown for `days`. Stops as soon as a video starts or Kodi closes.
    Returns how many were removed."""
    monitor = monitor or xbmc.Monitor()
    try:
        ids = unused_pictures(cutoff(now or time.time(), days))
    except RuntimeError:
        return 0
    removed = 0
    for i, texture_id in enumerate(ids):
        if i % BATCH == 0 and (kodi.cond("Player.HasMedia") or monitor.waitForAbort(0.05)):
            break
        try:
            kodi.jsonrpc("Textures.RemoveTexture", {"textureid": texture_id})
            removed += 1
        except RuntimeError:
            continue
    xbmc.log("[Kozie] picture cache: removed %d unused" % removed, xbmc.LOGDEBUG)
    return removed
