"""Tidy TMDb Helper's players folder of player files earlier Kozie Helper versions wrote.

Two kinds are known: files whose exact bytes Kozie shipped (KNOWN, by sha256), and files listed in
an ownership ledger an earlier version kept (file name -> sha256 of what it wrote). A file is only
removed when it is byte-for-byte what Kozie wrote: anything the viewer edited, a symlink, or a file
Kozie never wrote is left alone. A TMDb Helper default player that pointed at a removed file is
cleared, so TMDb Helper asks again instead of failing. Runs silently at start-up; once nothing is
left it does nothing.
"""
import hashlib
import json
from pathlib import Path
import re

import xbmcaddon
import xbmcvfs

HELPER = "script.streamline.helper"
FOLDER = "special://profile/addon_data/plugin.video.themoviedb.helper/players/"
LEDGER = "managed-playerpack.json"
VALID_NAME = re.compile(r"[A-Za-z0-9_.-]+\.json\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
MAX_LEDGER = 262144
KNOWN = {
    "kozie.playback.json": frozenset((
        "60ac509eda29a7402b26a444114b1c204ce3c94fb1301d792fdfd41ae5d02daa",
    )),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_ledger(path):
    """Raises ValueError if the ledger is malformed (then nothing from it is removed)."""
    if not path.exists():
        return {}
    if path.is_symlink() or path.stat().st_size > MAX_LEDGER:
        raise ValueError("Refusing the ledger")
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or any(not isinstance(k, str) or not VALID_NAME.fullmatch(k)
                                        or not isinstance(v, str) or not HEX64.fullmatch(v)
                                        for k, v in obj.items()):
        raise ValueError("Invalid ledger")
    return obj


def _remove_if_ours(target, hashes):
    if target.is_symlink() or not target.is_file():
        return False
    if digest(target.read_bytes()) not in hashes:
        return False
    target.unlink()
    return True


def tidy(folder, ledger):
    """Remove Kozie-written, unchanged player files. Returns the removed names. Deletes the ledger."""
    removed = []
    for name, hashes in sorted(KNOWN.items()):
        if _remove_if_ours(folder / name, hashes):
            removed.append(name)
    if ledger.exists():
        for name, old in sorted(load_ledger(ledger).items()):
            if _remove_if_ours(folder / name, {old}):
                removed.append(name)
        ledger.unlink()
    return removed


def paths():
    profile = Path(xbmcvfs.translatePath(xbmcaddon.Addon(HELPER).getAddonInfo("profile")))
    return Path(xbmcvfs.translatePath(FOLDER)), profile / LEDGER


def run():
    folder, ledger = paths()
    if not folder.is_dir() and not ledger.exists():
        return []
    removed = tidy(folder, ledger)
    if removed:
        from . import tmdbh
        tmdbh.clear_default_players_using(removed)
    return removed
