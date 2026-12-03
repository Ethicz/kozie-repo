# -*- coding: utf-8 -*-
"""Her Trakt row choices: remembered, copied to another device, and put back after a preset update.

The only thing saved, exported or imported is Kozie's own row choice: the preset name plus, for
each Trakt row, its title, its TMDb Helper list address and its card style. Never any account
detail, token or password. Imported files are checked strictly: unknown keys, unknown add-ons,
odd characters or anything too big make the whole file be refused.

File format (kozie-rows.json, also the remembered copy in Kozie Helper's own folder):
    {"kozie": "rows", "version": 1, "preset": "kozie",
     "rows": [{"label": "My List", "path": "plugin://plugin.video.themoviedb.helper/?info=...", "style": "Poster"}]}
"""
import json
import os
import re

import xbmc
import xbmcvfs

from . import traktlists

FILE_NAME = "kozie-rows.json"
SAVED = "special://profile/addon_data/script.streamline.helper/" + FILE_NAME
BACKUP = ("special://profile/addon_data/script.skinvariables/nodes/skin.streamline.kozie11/"
          "skinvariables-shortcut-homewidgets.json")
MAGIC, VERSION = "rows", 1
PRESETS = ("kozie",)
STYLES = ("Poster", "Landscape")
MAX_BYTES = 64 * 1024
MAX_ROWS = 40
TOP_KEYS = {"kozie", "version", "preset", "rows"}
ROW_KEYS = {"label", "path", "style"}
_PARAM_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")


class BadFile(ValueError):
    """The file isn't a Kozie rows file, or something in it isn't allowed."""


# ---------------------------------------------------------------- checking

def clean_label(label):
    """Plain text only: no Kodi formatting tags, no $INFO[...] style lookups, no < > or control
    characters (they could break the skin's generated XML)."""
    return traktlists._clean_label(label)  # one cleaner for Trakt names and imported files


def _built_in_queries():
    return {q for _, q, _, _ in traktlists.BUILT_IN}


def allowed_path(path):
    """A TMDb Helper list address of the kinds the Trakt list picker offers, nothing else."""
    if not isinstance(path, str) or not traktlists.safe_path(path):
        return False
    query = path[len(traktlists.TMDBH) + 1:]
    if query in _built_in_queries():
        return True
    if not query.startswith("info=trakt_userlist&"):
        return False
    keys = []
    for part in query.split("&"):
        key, sep, _ = part.partition("=")
        if not sep or not _PARAM_KEY.fullmatch(key):
            return False
        keys.append(key)
    if len(keys) != len(set(keys)) or "reload" in keys or "widget" in keys:
        return False
    return True


def check(data):
    """Return [(label, path, style), ...] from a parsed rows file, or raise BadFile."""
    if not isinstance(data, dict) or not set(data) <= TOP_KEYS:
        raise BadFile("not a Kozie rows file")
    if data.get("kozie") != MAGIC or data.get("version") != VERSION or isinstance(data.get("version"), bool):
        raise BadFile("not a Kozie rows file")
    if data.get("preset", PRESETS[0]) not in PRESETS:
        raise BadFile("unknown preset")
    rows = data.get("rows")
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise BadFile("rows missing or too many")
    out, seen = [], set()
    for row in rows:
        if not isinstance(row, dict) or not set(row) <= ROW_KEYS or not {"label", "path"} <= set(row):
            raise BadFile("bad row")
        label, path, style = row.get("label"), row.get("path"), row.get("style", "Poster")
        if not isinstance(label, str) or not isinstance(style, str) or style not in STYLES:
            raise BadFile("bad row")
        label = clean_label(label)
        if not label or not allowed_path(path):
            raise BadFile("bad row")
        if path not in seen:
            seen.add(path)
            out.append((label, path, style))
    return out


def parse(text):
    if isinstance(text, bytes):
        if len(text) > MAX_BYTES:
            raise BadFile("too big")
        try:
            text = text.decode("utf-8")
        except UnicodeDecodeError:
            raise BadFile("not text")
    if not isinstance(text, str) or len(text) > MAX_BYTES:
        raise BadFile("too big")
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        raise BadFile("not JSON")
    return check(data)


def dump(chosen, preset=PRESETS[0]):
    rows = [{"label": label, "path": path, "style": style} for label, path, style in chosen]
    return json.dumps({"kozie": MAGIC, "version": VERSION, "preset": preset, "rows": rows},
                      indent=2, ensure_ascii=False)


# ---------------------------------------------------------------- her current choice

def from_home(rows):
    """Kozie's Trakt rows in the Home row file, as (label, path, style), in Home order."""
    out = []
    for r in rows or []:
        if not isinstance(r, dict) or not str(r.get("guid", "")).startswith(traktlists.GUID):
            continue
        path = traktlists._base(str(r.get("path", "")))
        style = r.get("widget_style") if r.get("widget_style") in STYLES else "Poster"
        label = clean_label(str(r.get("label", "")))
        if label and allowed_path(path):
            out.append((label, path, style))
    return out


def _saved_path():
    return xbmcvfs.translatePath(SAVED)


def remember(chosen):
    """Keep her choice in Kozie Helper's own folder so it can be put back later."""
    path = _saved_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(dump(chosen))
    os.replace(tmp, path)


def remember_home():
    """Remember what is on Home now (after the list picker or an import)."""
    rows = traktlists.load_home()
    if rows is None:
        return False
    remember(from_home(rows))
    return True


def remembered():
    """Her remembered choice, or None if there is none (or it can't be trusted)."""
    try:
        with open(_saved_path(), "rb") as f:
            return parse(f.read(MAX_BYTES + 1))
    except (OSError, BadFile, RecursionError):
        return None


def remember_once():
    """Kozie 1.1 installs: remember the Trakt rows already on Home the first time 1.2 runs, so a
    later preset update can put them back."""
    if os.path.exists(_saved_path()):
        return False
    rows = traktlists.load_home()
    chosen = from_home(rows)
    if not chosen:
        return False
    remember(chosen)
    return True


# ---------------------------------------------------------------- put back / copy

def put_on_home(chosen, monitor=None, wait=10):
    """Write the chosen Trakt rows into the Home row file (other rows untouched) and rebuild."""
    monitor = monitor or xbmc.Monitor()
    rows = traktlists.load_home()
    for _ in range(wait * 2):
        if rows is not None or monitor.waitForAbort(0.5):
            break
        rows = traktlists.load_home()
    if rows is None:
        return None
    new = traktlists.apply(rows, chosen)
    if new == rows:
        return False
    traktlists.save_home(new)
    traktlists.rebuild()
    return True


def _backup_rows():
    """Kozie 1.2's skin keeps a copy of the 1.1 row files (skin.streamline.kozie11) before it puts
    the new preset in place; use her Trakt rows from there if nothing was remembered yet."""
    try:
        with open(xbmcvfs.translatePath(BACKUP), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return from_home(data if isinstance(data, list) else [])


def reapply():
    """RunScript(script.streamline.helper,action=traktlists_reapply): after the skin puts its preset
    rows back, add her remembered Trakt rows again. Never asks anything; does nothing if nothing is
    remembered. Returns True if Home changed."""
    chosen = remembered()
    if chosen is None:  # never remembered: the copy the skin kept of the old rows
        chosen = _backup_rows()
        if chosen:
            try:
                remember(chosen)
            except OSError:
                pass
    if not chosen:
        return False
    return bool(put_on_home(chosen))


def _read(path):
    f = xbmcvfs.File(path)
    try:
        data = f.readBytes(MAX_BYTES + 1)
    finally:
        f.close()
    return bytes(data)


def _write(path, text):
    f = xbmcvfs.File(path, "w")
    try:
        ok = f.write(text.encode("utf-8"))
    finally:
        f.close()
    return ok is not False


def export_to(folder):
    """Save her current Trakt rows to <folder>/kozie-rows.json. Returns the file path, None if
    there is nothing to save, or raises OSError if it can't be written."""
    rows = traktlists.load_home()
    chosen = from_home(rows) if rows is not None else (remembered() or [])
    if not chosen:
        return None
    sep = "" if folder.endswith(("/", "\\")) else "/"
    path = folder + sep + FILE_NAME
    if not _write(path, dump(chosen)):
        raise OSError("could not write %s" % FILE_NAME)
    return path


def import_from(path):
    """Read a kozie-rows.json and put its rows on Home. Raises BadFile if it isn't allowed.
    Returns True when Home was updated, None if Home isn't ready."""
    chosen = parse(_read(path))
    done = put_on_home(chosen)
    if done is None:
        return None
    remember(chosen)
    return True
