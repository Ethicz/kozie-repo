# -*- coding: utf-8 -*-
"""Kozie Backup: what goes in a backup file and how one is read back safely.

A backup is one .zip:
    kozie-backup.json          what this is: date, Kodi version, add-ons and their versions,
                               Kodi settings, and whether sign-ins were included
    addon_data/<add-on>/...    each chosen add-on's settings and its small files (TMDb Helper's
                               players, Kozie Helper's rows...), never its caches or databases
    userdata/favourites.xml    Kodi's favourites, when there are any

Sign-ins (tokens, API keys, passwords, PINs) are left out unless asked for: a backup file is
easy to copy around, and a Trakt or debrid token in it is as good as the password. Left-out
values are blanked in the file and listed in the manifest, so a restore keeps whatever the box
already has for them instead of wiping them.

Restoring only ever writes inside addon_data/<an add-on named in the manifest>/ and
userdata/favourites.xml; anything else in the zip, any path that climbs out ("..", absolute,
drive letters), and oversized archives are refused before anything is written.

No Kodi imports: the Kodi side is in kodiside.py, so this can be tested off Kodi."""
import io
import json
import os
import re
import time
import xml.etree.ElementTree as ET
import zipfile

FORMAT = 1
MANIFEST = "kozie-backup.json"
FAVOURITES = "userdata/favourites.xml"

# The add-ons a Kozie box is set up with. Only those installed are offered.
KNOWN_ADDONS = (
    ("script.streamline.helper", "Kozie Helper"),
    ("skin.streamline", "Kozie"),
    ("skin.kozie.fuse", "Kozie Fuse"),
    ("plugin.video.themoviedb.helper", "TMDb Helper"),
    ("script.module.tmdbhelper.sync.trakt", "TMDb Helper Trakt sync"),
    ("script.module.tmdbhelper.sync.kodi", "TMDb Helper Kodi sync"),
    ("script.skinvariables", "Skin Variables"),
    ("service.upnext", "Up Next"),
    ("service.subtitles.a4ksubtitles", "a4kSubtitles"),
    ("plugin.video.pov", "POV"),
    ("plugin.video.seren", "Seren"),
)

# Kodi's own settings that shape how Kozie looks and behaves. Nothing tied to one box (screen,
# sound device, network, paths) is saved, so a backup can move to another device.
KODI_SETTINGS = (
    "lookandfeel.font", "lookandfeel.skincolors", "myvideos.selectaction",
    "locale.audiolanguage", "locale.subtitlelanguage",
    "subtitles.fontname", "subtitles.fontsize", "subtitles.style", "subtitles.colorpick",
    "subtitles.opacity", "subtitles.bordersize", "subtitles.bordercolorpick", "subtitles.blur",
    "subtitles.backgroundtype", "subtitles.shadowcolor", "subtitles.shadowopacity",
    "subtitles.shadowsize", "subtitles.align", "subtitles.marginvertical", "subtitles.languages",
    "subtitles.movie", "subtitles.tv", "subtitles.downloadfirst",
    "videoplayer.autoplaynextitem",
)

# Names of settings that hold a sign-in. Matched against the setting id's parts.
SECRET = re.compile(r"(token|apikey|api_key|clientkey|client_key|client_id|clientid|secret|"
                    r"password|passwd|pass\b|pin\b|_pin|auth|refresh_token|cookie|session_id|"
                    r"\.key\b|_key\b|account_id|user_code|device_code)", re.I)

# Folders and files never worth keeping: caches, databases, logs, downloads, thumbnails.
SKIP_DIRS = {"cache", "caches", "temp", "tmp", "pickle", "thumbs", "thumbnails", "logs",
             "packages", "downloads", "__pycache__"}
SKIP_DIR_PREFIX = ("database",)
SKIP_EXT = {".db", ".db-wal", ".db-shm", ".db-journal", ".sqlite", ".log", ".tmp", ".pyc",
            ".zip", ".jpg", ".jpeg", ".png", ".mp4", ".mkv"}
MAX_FILE = 2 * 1024 * 1024          # one file kept: settings and lists, not media
MAX_TOTAL = 50 * 1024 * 1024        # a restore reads no more than this, unpacked
MAX_FILES = 2000

ADDON_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,99}$")


class BadBackup(Exception):
    """The file isn't a Kozie backup, or asks to write somewhere it shouldn't."""


def is_secret(setting_id):
    return bool(SECRET.search(setting_id or ""))


# ------------------------------------------------------------------ settings.xml

def read_settings(xml_text):
    """Kodi add-on settings.xml (version 2, or the older attribute form) -> {id: value}."""
    root = ET.fromstring(xml_text)
    out = {}
    for s in root.iter("setting"):
        sid = s.get("id")
        if not sid:
            continue
        value = s.get("value") if s.get("value") is not None else (s.text or "")
        out[sid] = value
    return out


def trakt_signin(addon_id, name):
    """Trakt's sign-in: left out of a new profile's setup so each person signs in to their own."""
    return is_secret(name) and (addon_id == "script.module.tmdbhelper.sync.trakt" or "trakt" in name.lower())


def strip_secrets(xml_text, which=None):
    """settings.xml with every sign-in value blanked (or only those which(id) picks)
    -> (new text, ids blanked)."""
    root = ET.fromstring(xml_text)
    blanked = []
    for s in root.iter("setting"):
        sid = s.get("id") or ""
        if not (which(sid) if which else is_secret(sid)):
            continue
        has_value = (s.get("value") not in (None, "")) or bool((s.text or "").strip())
        if not has_value:
            continue
        if s.get("value") is not None:
            s.set("value", "")
        else:
            s.text = ""
        s.attrib.pop("default", None)
        blanked.append(sid)
    return ET.tostring(root, encoding="unicode"), blanked


# ------------------------------------------------------------------ choosing files

def keep_file(relpath, size):
    """Whether a file in an add-on's data folder belongs in a backup."""
    parts = relpath.replace("\\", "/").split("/")
    for d in parts[:-1]:
        low = d.lower()
        if low in SKIP_DIRS or low.startswith(SKIP_DIR_PREFIX):
            return False
    name = parts[-1].lower()
    if name.startswith(".") or os.path.splitext(name)[1] in SKIP_EXT:
        return False
    return size <= MAX_FILE


def addon_files(folder):
    """(relative path, full path) for each file worth keeping in an add-on's data folder."""
    out = []
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS and not d.lower().startswith(SKIP_DIR_PREFIX))
        for f in sorted(files):
            full = os.path.join(base, f)
            rel = os.path.relpath(full, folder).replace("\\", "/")
            try:
                size = os.path.getsize(full)
            except OSError:
                continue
            if keep_file(rel, size):
                out.append((rel, full))
    return out


# ------------------------------------------------------------------ writing

def build(addons, data_root, kodi_settings, favourites_path=None, include_secrets=False,
          kodi_version="", now=None, keep_out=None, skin=""):
    """The backup as zip bytes, and its manifest.
        addons          [(id, version)] to save
        data_root       Kodi's addon_data folder
        kodi_settings   {setting: value} from Kodi
        keep_out        with include_secrets: keep_out(addon_id, name) picks sign-ins to leave
                        out all the same (a new profile's setup leaves out Trakt's)
        skin            the Kozie skin in use (Kozie or Kozie Fuse), so a restore can switch to it
    """
    manifest = {"format": FORMAT, "kind": "kozie-backup",
                "created": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)),
                "kodi": kodi_version, "secrets_included": bool(include_secrets),
                "addons": {}, "kodi_settings": dict(kodi_settings), "favourites": False}
    if skin:
        manifest["skin"] = skin
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for addon_id, version in addons:
            folder = os.path.join(data_root, addon_id)
            entry = {"version": version, "files": [], "blanked": []}
            if include_secrets:
                which = (lambda name, a=addon_id: keep_out(a, name)) if keep_out else (lambda name: False)
            else:
                which = is_secret
            if os.path.isdir(folder):
                for rel, full in addon_files(folder):
                    with open(full, "rb") as f:
                        data = f.read()
                    if rel.lower().endswith("settings.xml") and (not include_secrets or keep_out):
                        try:
                            text, blanked = strip_secrets(data.decode("utf-8"), which)
                            data = text.encode("utf-8")
                            entry["blanked"].extend(blanked)
                        except (ET.ParseError, UnicodeDecodeError):
                            continue  # unreadable settings: safer left out than saved raw
                    elif which(os.path.basename(rel).rsplit(".", 1)[0]):
                        continue  # a token file (e.g. trakt_token.json)
                    z.writestr("addon_data/%s/%s" % (addon_id, rel), data)
                    entry["files"].append(rel)
            manifest["addons"][addon_id] = entry
        if favourites_path and os.path.isfile(favourites_path):
            with open(favourites_path, "rb") as f:
                z.writestr(FAVOURITES, f.read())
            manifest["favourites"] = True
        z.writestr(MANIFEST, json.dumps(manifest, indent=2, sort_keys=True))
    return buf.getvalue(), manifest


def file_name(now=None):
    return time.strftime("Kozie backup %Y-%m-%d %H%M.zip", time.localtime(now))


# ------------------------------------------------------------------ reading

def _safe_member(name):
    """A zip entry's path if it is one a restore may write, else None."""
    if not name or name.endswith("/"):
        return None
    if name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name) or "\\" in name:
        return None
    parts = name.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None
    return name


def open_backup(data):
    """Check a backup file's bytes -> (manifest, {zip path: bytes}) of what may be restored.
    Raises BadBackup for anything that isn't a Kozie backup or tries to write elsewhere."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise BadBackup("not a zip")
    with z:
        infos = z.infolist()
        if len(infos) > MAX_FILES:
            raise BadBackup("too many files")
        if sum(i.file_size for i in infos) > MAX_TOTAL:
            raise BadBackup("too large")
        try:
            manifest = json.loads(z.read(MANIFEST).decode("utf-8"))
        except (KeyError, ValueError, UnicodeDecodeError):
            raise BadBackup("no manifest")
        if not isinstance(manifest, dict) or manifest.get("kind") != "kozie-backup":
            raise BadBackup("not a Kozie backup")
        if int(manifest.get("format", 0)) > FORMAT:
            raise BadBackup("made by a newer Kozie Backup")
        addons = manifest.get("addons") or {}
        if not isinstance(addons, dict) or not all(ADDON_ID.match(a) for a in addons):
            raise BadBackup("bad add-on names")
        files = {}
        for info in infos:
            if info.filename == MANIFEST or info.filename.endswith("/"):
                continue
            name = _safe_member(info.filename)
            if name is None:
                raise BadBackup("unsafe path: %s" % info.filename)
            parts = name.split("/")
            in_addon = parts[0] == "addon_data" and len(parts) >= 3 and parts[1] in addons
            if name != FAVOURITES and not in_addon:
                raise BadBackup("unexpected file: %s" % name)
            files[name] = z.read(info)
    settings = manifest.get("kodi_settings") or {}
    manifest["kodi_settings"] = {k: v for k, v in settings.items() if k in KODI_SETTINGS}
    return manifest, files


def merge_settings(backup_values, current_values, blanked):
    """Values to set when restoring an add-on's settings.xml: the backup's, except where the
    backup left a sign-in out (blanked), which keeps the box's own value."""
    out = {}
    for sid, value in backup_values.items():
        if sid in blanked or (is_secret(sid) and value == "" and current_values.get(sid)):
            continue
        out[sid] = value
    return out


def target_path(zip_name, data_root, userdata_root):
    """Where a checked zip entry goes on this box (inside addon_data, or favourites.xml)."""
    if zip_name == FAVOURITES:
        return os.path.join(userdata_root, "favourites.xml")
    rel = zip_name.split("/", 1)[1]  # "<add-on>/<path>"
    full = os.path.normpath(os.path.join(data_root, *rel.split("/")))
    root = os.path.normpath(data_root)
    if os.path.commonpath([full, root]) != root:
        raise BadBackup("unsafe path: %s" % zip_name)
    return full
