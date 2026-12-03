"""Register Kozie Playback's own TMDb Helper player without touching other player definitions.

register() copies Kozie's bundled kozie.playback.json into TMDb Helper's players folder. An
existing file is replaced only when it is byte-for-byte a copy Kozie shipped earlier (its sha256
is in KNOWN); a file the user edited, a symlink or anything else is left alone.
"""
import hashlib
import os
import tempfile

import xbmc
import xbmcaddon
import xbmcvfs

FOLDER = "special://profile/addon_data/plugin.video.themoviedb.helper/players/"
NAME = "kozie.playback.json"
HELPER = "script.streamline.helper"
PLAYBACK = "plugin.video.kozie"
MAX_SIZE = 65536
# sha256 of every kozie.playback.json Kozie has shipped (see `git log -p` of
# addons/script.streamline.helper/resources/kozie.playback.json). Add the old hash here
# whenever the bundled file changes, so unchanged earlier copies are updated.
KNOWN = frozenset((
    "60ac509eda29a7402b26a444114b1c204ce3c94fb1301d792fdfd41ae5d02daa",  # first Kozie Playback player (624b4e9)
))


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _bundled():
    root = xbmcvfs.translatePath(xbmcaddon.Addon(HELPER).getAddonInfo("path"))
    with open(os.path.join(root, "resources", NAME), "rb") as f:
        data = f.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise ValueError("Bundled player too large")
    return data


def _atomic_write(path, data):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".kozie-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def register():
    """Install or update Kozie's player. Returns 1 if the file was written, else 0."""
    if not xbmc.getCondVisibility("System.AddonIsEnabled(%s)" % PLAYBACK):
        return 0  # Kozie Playback is optional; no player for an add-on that isn't there
    data = _bundled()
    folder = xbmcvfs.translatePath(FOLDER)
    if os.path.islink(folder.rstrip("/\\")):
        raise OSError("Refusing a symlinked players folder")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, NAME)
    if os.path.islink(target):
        return 0
    if os.path.lexists(target):
        if not os.path.isfile(target):
            return 0
        with open(target, "rb") as f:
            current = f.read(MAX_SIZE + 1)
        if current == data or _sha256(current) not in KNOWN:
            return 0  # already current, or edited by the user: never overwrite
    _atomic_write(target, data)
    return 1


cleanup = register  # older name, kept for callers
