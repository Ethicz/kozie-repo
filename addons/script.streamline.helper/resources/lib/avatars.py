# -*- coding: utf-8 -*-
"""Profile pictures (Kozie Helper 2.8.0).

Pick one of Kozie's own avatars (skin media/kozie/avatars, next/tools/make_avatars.py) or a photo
from the box, for any profile: from the "Who's watching?" picker (the profile in focus) or Kozie
Settings > Accounts (the one in use).

Kodi has no way for an add-on to set a profile's own picture, so Kozie keeps the choices itself,
by profile name, in the main profile's helper folder (every profile and the picker can read it):
    avatars/avatars.json       {profile name: picture path}
    avatars/<name>-<time>.jpg  copied photos (a new name each time, so Kodi never shows an old
                               cached copy)
and hands them to the skin as skin strings:
    Kozie.MyAvatar             the profile in use (the side menu)
    Kozie.Avatar.<n>           the n-th profile in the picker, in the main profile's skin
                               settings (the picker runs as the main profile)."""
import json
import os
import re
import time
import xml.etree.ElementTree as ET

import xbmc
import xbmcgui
import xbmcvfs

from . import kodi
from .text import t

BUILT_IN = "special://skin/media/kozie/avatars/"
STORE = "special://masterprofile/addon_data/script.streamline.helper/avatars/"
CHOICES = "avatars.json"
PROFILES = "special://masterprofile/profiles.xml"
MASTER_SKIN = "special://masterprofile/addon_data/%s/settings.xml"   # % the Kozie skin in use
MAX_PICKER = 10            # profiles the picker can show pictures for (Includes_Form.xml)
MAX_PHOTO = 15 * 1024 * 1024
PHOTO_TYPES = (".jpg", ".jpeg", ".png")
PHOTO_TILE = "photo.png"   # the "Use a photo" choice's own tile, not an avatar
_SAFE = re.compile(r"[^A-Za-z0-9]+")


def _path(special):
    return xbmcvfs.translatePath(special)


def is_main_profile():
    return os.path.normcase(os.path.normpath(_path("special://profile"))) == \
        os.path.normcase(os.path.normpath(_path("special://masterprofile")))


def profile_names(xml_text):
    """profiles.xml -> names in the picker's order (the main profile first)."""
    return [(p.findtext("name") or "").strip() for p in ET.fromstring(xml_text).iter("profile")]


def _profiles():
    try:
        with open(_path(PROFILES), encoding="utf-8") as f:
            return profile_names(f.read())
    except (OSError, ET.ParseError):
        return [kodi.info("System.ProfileName")]


def load():
    try:
        with open(os.path.join(_path(STORE), CHOICES), encoding="utf-8") as f:
            data = json.load(f)
        return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(choices):
    folder = _path(STORE)
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, CHOICES + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(choices, f, indent=1)
    os.replace(tmp, os.path.join(folder, CHOICES))


def built_ins():
    try:
        _, files = xbmcvfs.listdir(BUILT_IN)
    except (OSError, RuntimeError):
        return []
    return sorted(f for f in files if f.endswith(".png") and f != PHOTO_TILE)


def by_index(names, choices, limit=MAX_PICKER):
    """{n: picture} for the picker: n is the profile's place (1 = main), only those with one."""
    return {n: choices[name] for n, name in enumerate(names[:limit], 1) if choices.get(name)}


def write_master_skin(xml_text, pictures, limit=MAX_PICKER):
    """The main profile's skin settings with Kozie.Avatar.1..limit set to pictures (others
    emptied). Kodi keeps skin setting ids in lower case."""
    root = ET.fromstring(xml_text) if xml_text.strip() else ET.Element("settings")
    by_id = {s.get("id"): s for s in root.iter("setting")}
    for n in range(1, limit + 1):
        sid = "kozie.avatar.%d" % n
        s = by_id.get(sid)
        if s is None:
            s = ET.SubElement(root, "setting", {"id": sid, "type": "string"})
        s.text = pictures.get(n, "")
    return ET.tostring(root, encoding="unicode")


def publish():
    """Hand the choices to the skin. Safe to call at every start."""
    choices = load()
    names = _profiles()
    me = kodi.info("System.ProfileName")
    kodi.set_skin_string("Kozie.MyAvatar", choices.get(me, ""))
    pictures = by_index(names, choices)
    if is_main_profile():
        for n in range(1, MAX_PICKER + 1):
            kodi.set_skin_string("Kozie.Avatar.%d" % n, pictures.get(n, ""))
        return True
    # Another profile: the picker runs as the main profile and reads its skin settings file when
    # it opens. The main profile isn't open now, so its file can be written directly.
    path = _path(MASTER_SKIN % kodi.skin_id())
    try:
        text = open(path, encoding="utf-8").read() if os.path.isfile(path) else ""
        new = write_master_skin(text, pictures)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".kozie-tmp", "w", encoding="utf-8") as f:
            f.write(new)
        os.replace(path + ".kozie-tmp", path)
    except (OSError, ET.ParseError) as exc:
        xbmc.log("[Kozie] profile pictures not handed to the picker: %s" % exc, xbmc.LOGDEBUG)
        return False
    return True


def _copy_photo(source, name):
    """Copy a chosen photo into Kozie's folder under a new name. Returns the new path or ""."""
    ext = os.path.splitext(source)[1].lower()
    if ext not in PHOTO_TYPES:
        return ""
    f = xbmcvfs.File(source)
    try:
        if f.size() > MAX_PHOTO:
            xbmcgui.Dialog().ok(t("avatar_title"), t("avatar_big"))
            return ""
    finally:
        f.close()
    slug = _SAFE.sub("-", name).strip("-").lower() or "profile"
    target = "%s%s-%d%s" % (STORE, slug, int(time.time()), ext)
    xbmcvfs.mkdirs(STORE)
    return target if xbmcvfs.copy(source, target) else ""


def _forget_photo(path):
    """Delete an earlier copied photo of Kozie's (never a built-in, never anything else)."""
    if path.startswith(STORE) and os.path.basename(path) != CHOICES:
        xbmcvfs.delete(path)


def choose(index=""):
    """Pick a picture for the profile at the picker's place index (1 = main), or this one."""
    names = _profiles()
    try:
        name = names[int(index) - 1] if index else kodi.info("System.ProfileName")
    except (ValueError, IndexError):
        name = kodi.info("System.ProfileName")
    choices = load()
    current = choices.get(name, "")
    files = built_ins()
    items = [xbmcgui.ListItem(t("avatar_photo"))]
    items[0].setArt({"icon": BUILT_IN + PHOTO_TILE, "thumb": BUILT_IN + PHOTO_TILE})
    for f in files:
        li = xbmcgui.ListItem(os.path.splitext(f)[0].replace("-", " ").title())
        li.setArt({"icon": BUILT_IN + f, "thumb": BUILT_IN + f})
        items.append(li)
    if current:
        items.append(xbmcgui.ListItem(t("avatar_remove")))
    i = xbmcgui.Dialog().select(t("avatar_for") % name, items, useDetails=True)
    if i < 0:
        return False
    if i == 0:
        source = xbmcgui.Dialog().browse(2, t("avatar_photo"), "files", "|".join(PHOTO_TYPES))
        if not source or source.endswith(("/", "\\")):
            return False
        picture = _copy_photo(source, name)
        if not picture:
            return False
    elif i <= len(files):
        picture = BUILT_IN + files[i - 1]
    else:
        picture = ""
    if current and current != picture:
        _forget_photo(current)
    if picture:
        choices[name] = picture
    else:
        choices.pop(name, None)
    _save(choices)
    publish()
    if kodi.cond("Window.IsActive(loginscreen)"):
        kodi.builtin("SetFocus(52)")   # back on the people, so the new picture shows at once
    return True
