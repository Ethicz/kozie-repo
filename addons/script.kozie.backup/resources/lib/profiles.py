# -*- coding: utf-8 -*-
"""New Kodi profiles, set up like the main one (Kozie Backup 1.1.0).

Kodi gives each profile its own add-on list, and in a new one every add-on that didn't come
with Kodi starts turned off. With Kozie's skin off, Kodi falls back to Estuary, and nothing of
Kozie's can run inside that profile to fix it. So the main profile does it, while the other
profile isn't open (Kodi only has one profile open at a time):

    1. turn on the add-ons the main profile has on (its Addons database; a copy of the main one
       when the profile has none yet)
    2. make Kozie its skin, with the main profile's subtitle and language settings
    3. copy in the main profile's setup: each add-on's settings that the profile doesn't have
       yet, and favorites (sign-ins included except Trakt's: kodiside.refresh_template)
    4. leave a note for Kozie Helper to drop the main profile's own Trakt lists there
    5. mark the profile done, so this happens once and later changes there are left alone

No Kodi imports, so this can be tested off Kodi."""
import os
import sqlite3
import xml.etree.ElementTree as ET

from . import archive

DONE = "kozie-profile-ready"
NEW_PERSON = ("script.streamline.helper", "kozie-new-person")


def read_profiles(xml_text, master_root):
    """profiles.xml -> [(name, folder)] for every profile but the main one. Folders are where
    Kodi keeps them: relative to the main profile unless written as a full path."""
    out = []
    root = ET.fromstring(xml_text)
    for p in root.iter("profile"):
        if (p.findtext("id") or "").strip() == "0":
            continue
        name = (p.findtext("name") or "").strip()
        folder = (p.findtext("directory") or "").strip()
        if not folder:
            continue
        if folder.startswith("special://masterprofile/"):
            folder = folder[len("special://masterprofile/"):]
        elif folder.startswith("special://"):
            continue
        full = folder if os.path.isabs(folder) else os.path.join(master_root, *folder.strip("/").split("/"))
        out.append((name, os.path.normpath(full)))
    return out


def addons_db(database_folder):
    """The newest Addons database in a Database folder, or None."""
    try:
        names = [n for n in os.listdir(database_folder) if n.startswith("Addons") and n.endswith(".db")]
    except OSError:
        return None
    if not names:
        return None
    names.sort(key=lambda n: int("".join(c for c in n if c.isdigit()) or 0))
    return os.path.join(database_folder, names[-1])


def turn_on_addons(master_db, profile_database_folder):
    """The add-ons the main profile has on, on in the profile too. Returns how many changed
    (-1 when the profile got a copy of the main database)."""
    target = addons_db(profile_database_folder)
    if target is None:
        os.makedirs(profile_database_folder, exist_ok=True)
        target = os.path.join(profile_database_folder, os.path.basename(master_db))
        src = sqlite3.connect("file:%s?mode=ro" % master_db, uri=True)
        dst = sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            src.close()
            dst.close()
        return -1
    src = sqlite3.connect("file:%s?mode=ro" % master_db, uri=True)
    try:
        on = [r[0] for r in src.execute("SELECT addonID FROM installed WHERE enabled=1")]
    finally:
        src.close()
    db = sqlite3.connect(target)
    try:
        changed = 0
        for addon_id in on:
            cur = db.execute("UPDATE installed SET enabled=1, disabledReason=0 "
                             "WHERE addonID=? AND enabled=0", (addon_id,))
            changed += cur.rowcount
        db.commit()
    finally:
        db.close()
    return changed


def _gui_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float, str)):
        return str(value)
    return None   # lists and the like: left to Kodi's default


def set_gui(guisettings_path, values):
    """Write settings into a profile's guisettings.xml (made if missing). Only scalar values."""
    if os.path.isfile(guisettings_path):
        root = ET.parse(guisettings_path).getroot()
    else:
        root = ET.Element("settings", {"version": "2"})
    by_id = {s.get("id"): s for s in root.iter("setting")}
    for sid, value in values.items():
        text = _gui_value(value)
        if text is None:
            continue
        s = by_id.get(sid)
        if s is None:
            s = ET.SubElement(root, "setting", {"id": sid})
        s.text = text
        s.attrib.pop("default", None)
    os.makedirs(os.path.dirname(guisettings_path), exist_ok=True)
    tmp = guisettings_path + ".kozie-tmp"
    ET.ElementTree(root).write(tmp, encoding="utf-8", xml_declaration=True)
    os.replace(tmp, guisettings_path)


def copy_setup(manifest, files, profile_folder):
    """The setup's files into a profile, for add-ons that have no settings there yet (and
    favorites when it has none). Returns the add-ons copied."""
    data_root = os.path.join(profile_folder, "addon_data")
    copied = []
    for addon_id in manifest.get("addons", {}):
        if os.path.isdir(os.path.join(data_root, addon_id)):
            continue
        prefix = "addon_data/%s/" % addon_id
        for zip_name, data in files.items():
            if not zip_name.startswith(prefix):
                continue
            target = archive.target_path(zip_name, data_root, profile_folder)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(data)
        copied.append(addon_id)
    if archive.FAVOURITES in files and not os.path.isfile(os.path.join(profile_folder, "favourites.xml")):
        with open(archive.target_path(archive.FAVOURITES, data_root, profile_folder), "wb") as f:
            f.write(files[archive.FAVOURITES])
    return copied


def prepare(profile_folder, master_db, manifest, files, skin):
    """Set one profile up like the main one, once. True when it did."""
    if os.path.exists(os.path.join(profile_folder, DONE)):
        return False
    os.makedirs(profile_folder, exist_ok=True)
    turn_on_addons(master_db, os.path.join(profile_folder, "Database"))
    gui = dict(manifest.get("kodi_settings") or {})
    gui["lookandfeel.skin"] = skin
    set_gui(os.path.join(profile_folder, "guisettings.xml"), gui)
    copied = copy_setup(manifest, files, profile_folder)
    if NEW_PERSON[0] in copied:
        note = os.path.join(profile_folder, "addon_data", *NEW_PERSON)
        with open(note, "w", encoding="utf-8") as f:
            f.write("1")
    with open(os.path.join(profile_folder, DONE), "w", encoding="utf-8") as f:
        f.write("1")
    return True

