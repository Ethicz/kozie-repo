"""Opt-in registration of upstream player definitions for enabled add-ons.
Does not install add-ons, contact providers, or alter default-player settings.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

import xbmcaddon
import xbmcgui
import xbmcvfs
from . import kodi, players

HELPER = 'script.streamline.helper'
STATE = 'managed-playerpack.json'
VALID_NAME = re.compile(r'[A-Za-z0-9_.-]+\.json\Z')
VALID_ID = re.compile(r'[A-Za-z0-9_.-]+\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def catalog(root):
    entries = {}
    for path in sorted(root.glob('*.json')):
        if not VALID_NAME.fullmatch(path.name):
            continue
        raw = path.read_bytes()
        obj = json.loads(raw.decode('utf-8-sig'))
        if not isinstance(obj, dict) or not VALID_ID.fullmatch(str(obj.get('plugin', ''))):
            continue
        entries[path.name] = (obj, raw)
    return entries


def load_state(path):
    if not path.exists():
        return {}
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict) or any(not VALID_NAME.fullmatch(k) or not isinstance(v, str) or not re.fullmatch(r'[0-9a-f]{64}', v) for k,v in obj.items()):
        raise ValueError('Invalid ownership ledger')
    return obj


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def reconcile(entries, selected, destination, ledger):
    """Apply explicit selection. Never claim or overwrite unmanaged files."""
    destination.mkdir(parents=True, exist_ok=True)
    state = load_state(ledger)
    changed = skipped = removed = 0
    # Remove only unchanged files previously created by this manager.
    for name, old in list(state.items()):
        target = destination / name
        if target.is_symlink() or (target.exists() and (not target.is_file() or digest(target.read_bytes()) != old)):
            state.pop(name)
            skipped += 1
            continue
        # Deselected, or retired from the bundled pack (e.g. a definition withdrawn for security).
        if name not in selected or name not in entries:
            if target.exists():
                target.unlink()
                removed += 1
            state.pop(name)
    for name in sorted(selected):
        if name not in entries:
            continue
        target = destination / name
        raw = entries[name][1]
        if target.is_symlink() or (target.exists() and name not in state):
            skipped += 1
            continue
        if target.exists() and digest(target.read_bytes()) == digest(raw):
            continue
        atomic_write(target, raw)
        state[name] = digest(raw)
        changed += 1
    atomic_write(ledger, json.dumps(state, sort_keys=True, indent=2).encode('utf-8'))
    return changed, removed, skipped


def paths():
    addon = xbmcaddon.Addon(HELPER)
    root = Path(xbmcvfs.translatePath(addon.getAddonInfo('path'))) / 'resources' / 'playerpack'
    profile = Path(xbmcvfs.translatePath(addon.getAddonInfo('profile')))
    return root, Path(xbmcvfs.translatePath(players.FOLDER)), profile / STATE


def available(entries):
    result = kodi.jsonrpc('Addons.GetAddons', {'enabled': True})
    ids = {a['addonid'] for a in result.get('addons', [])}
    return {name: data for name, data in entries.items() if data[0]['plugin'] in ids}


def label(obj):
    name = re.sub(r'\[/?(?:COLOR[^\]]*|B|I)\]', '', str(obj.get('name', obj['plugin'])), flags=re.I)
    return name.strip() + '  (' + obj['plugin'] + ')'


def show():
    d = xbmcgui.Dialog()
    try:
        root, dest, ledger = paths()
        entries = catalog(root)
        eligible = available(entries)
        state = load_state(ledger)
        # Include formerly managed entries so removal is still possible after add-on removal.
        names = sorted(set(eligible) | (set(state) & set(entries)), key=lambda n: label(entries[n][0]).lower())
        if not names and not state:
            d.ok('Kozie players', 'No compatible enabled playback add-ons were found. You can use Kozie Playback now or return after installing a compatible add-on yourself.')
            return
        if not d.yesno('External player configurations', 'These definitions connect already installed independent add-ons. Kozie cannot verify their media rights, privacy or reliability. Only play authorized media. External add-ons may require accounts or subscriptions and may use their own interface. No add-ons or accounts are installed by this step.', yeslabel='Continue', nolabel='Cancel'):
            return
        labels = [label(entries[n][0]) + (' [Unavailable]' if n not in eligible else '') for n in names]
        pick = d.multiselect('Enable compatible players', labels, preselect=[i for i,n in enumerate(names) if n in state]) if names else []
        if pick is None:
            return
        selected = {names[i] for i in pick if names[i] in eligible}
        if set(state) - selected and not d.yesno('Remove player definitions?', 'Only unchanged Kozie-managed definitions will be removed. If you selected one as a default or per-title player, choose a replacement in TMDb Helper. External add-ons and their settings stay installed.'):
            return
        updated, removed, skipped = reconcile(entries, selected, dest, ledger)
        players.register()
        d.ok('Kozie players', '{} installed or updated; {} removed; {} existing or edited files preserved. Choose movie and TV default players from Kozie Helper if desired.'.format(updated, removed, skipped))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        d.ok('Kozie players', 'Could not manage player definitions. Check the Kodi log and your configuration. Existing player settings have not been reset.')


def offer():
    try:
        if available(catalog(paths()[0])) and xbmcgui.Dialog().yesno('Kozie players', 'Compatible external playback add-ons were found. Would you like to configure their player definitions now?', yeslabel='Configure', nolabel='Later'):
            show()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        return
