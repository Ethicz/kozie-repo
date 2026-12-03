"""Scrapers: one list of every source Kozie Playback can search, each switched On or Off.

Two kinds:
  builtin:<id>   scrapers shipped inside Kozie Playback (resources/lib/scrapers/<id>.py)
  addon:<id>     separately installed Kodi add-ons that include a Kozie provider manifest
                 (kozie-provider.json + kozie_provider.py, see PROVIDERS.md)

Turning an add-on scraper On goes through the same per-version approval as before
(extensions.py): Kozie never runs another add-on's code without the user's Yes, and asks again
whenever that code changes. Listing scrapers only reads manifest files; it runs nothing."""
import re
import xbmcgui
from . import config, extensions
from .scraper_manager import builtin

D = xbmcgui.Dialog()
KEY = re.compile(r'^(builtin|addon):[A-Za-z0-9_.-]{1,128}$')
HOW_TO = ('Kozie Playback searches the scrapers switched On here.\n\n'
          'To add one: install a Kodi add-on that supports Kozie scrapers, then come back here and '
          'choose "Look for new scrapers". It appears in this list, switched Off. Turn it On to use it. '
          'Kozie asks before it runs a new scraper, and again whenever that scraper updates.\n\n'
          'Only use scrapers for media you have the right to watch.')


def _builtin_on(cfg, sid):
    return bool(cfg.get('archive', True)) and sid not in cfg.get('builtin_off', [])


def _addon_name(aid):
    try:
        import xbmcaddon
        name = re.sub(r'\[/?[A-Za-z][^\]]*\]', '', str(xbmcaddon.Addon(aid).getAddonInfo('name'))).strip()
    except RuntimeError:
        name = ''
    return name[:60] or aid


def rows(cfg=None, installed=None):
    """[{key, name, about, on, kind}] for every scraper Kozie knows about."""
    cfg = cfg or config.load()
    out = []
    for sid, cls in builtin():
        out.append({'key': 'builtin:' + sid, 'name': (cls.NAME or sid)[:60], 'about': cls.ABOUT[:120],
                    'on': _builtin_on(cfg, sid), 'kind': 'Built in'})
    enabled = {e.get('id') for e in cfg.get('extensions', []) if isinstance(e, dict)}
    found = extensions.discover() if installed is None else installed
    seen = set()
    for aid, _manifest in found:
        seen.add(aid)
        out.append({'key': 'addon:' + aid, 'name': _addon_name(aid), 'about': 'Installed add-on (%s)' % aid,
                    'on': aid in enabled, 'kind': 'Add-on'})
    for aid in sorted(enabled - seen):
        # Switched on but now missing or turned off in Kodi: show it so it can be switched off.
        if isinstance(aid, str) and aid:
            out.append({'key': 'addon:' + aid, 'name': aid, 'about': 'Not installed or turned off in Kodi',
                        'on': True, 'kind': 'Add-on'})
    return out


def summary(items):
    on = sum(1 for r in items if r['on'])
    return '%d of %d on' % (on, len(items)) if items else 'None installed'


def _set_builtin(cfg, sid, on):
    off = [x for x in cfg.get('builtin_off', []) if isinstance(x, str)]
    if on and not cfg.get('archive', True):
        # Old master switch was Off: keep the other built-ins Off, turn this one On.
        cfg['archive'] = True
        off = [s for s, _ in builtin() if s != sid]
    elif on:
        off = [x for x in off if x != sid]
    elif sid not in off:
        off.append(sid)
    cfg['builtin_off'] = off


def _enable_addon(cfg, aid):
    """Same checks as Manage > Add installed provider, for one add-on."""
    from .setup import approve
    if not approve(cfg, 'extension-v1', 'External add-ons run code with Kodi permissions and can access your '
                   'device and profile. Only install trusted software and access authorized media. '
                   'Kozie does not audit external scrapers.'):
        return False
    try:
        m, _, _, fingerprint = extensions.inspect('provider', aid)
    except Exception:
        D.ok('Kozie', 'This add-on is not turned on in Kodi, or it does not include a Kozie scraper.')
        return False
    services = m.get('services', [])
    service = ''
    if services:
        i = D.select('Choose a service for ' + _addon_name(aid), services)
        if i < 0:
            return False
        service = services[i]
        if not approve(cfg, 'service-' + service, 'This scraper manages its own ' + service +
                       ' sign-in. Subscription fees may apply. Only use authorized media.'):
            return False
    if not extensions.ask('provider', aid, False):
        return False
    try:
        extensions.approve('provider', aid, fingerprint)
    except (OSError, ValueError):
        D.ok('Kozie', 'Could not save your approval. The scraper was not turned on.')
        return False
    cfg['extensions'] = [e for e in cfg['extensions'] if e.get('id') != aid] + [{'id': aid, 'service': service}]
    return True


def _disable_addon(cfg, aid):
    cfg['extensions'] = [e for e in cfg['extensions'] if e.get('id') != aid]
    try:
        extensions.revoke('provider', aid)
    except (OSError, ValueError):
        pass


def toggle(key, cfg=None):
    """Flip one scraper. Returns True if anything changed."""
    if not isinstance(key, str) or not KEY.fullmatch(key):
        return False
    cfg = cfg or config.load()
    kind, _, ident = key.partition(':')
    item = next((r for r in rows(cfg) if r['key'] == key), None)
    if item is None:
        return False
    if kind == 'builtin':
        _set_builtin(cfg, ident, not item['on'])
    elif item['on']:
        _disable_addon(cfg, ident)
    elif not _enable_addon(cfg, ident):
        return False
    config.save(cfg)
    return True


def show():
    """The Scrapers screen: every scraper with On/Off, plus look-again and help."""
    while True:
        items = rows()
        labels = []
        for r in items:
            li = xbmcgui.ListItem(r['name'], '%s  ·  %s' % ('On' if r['on'] else 'Off', r['about'] or r['kind']))
            labels.append(li)
        labels.append(xbmcgui.ListItem('Look for new scrapers', 'Check for scraper add-ons you installed'))
        labels.append(xbmcgui.ListItem('How to add a scraper', 'What works with Kozie'))
        i = D.select('Kozie • Scrapers (%s)' % summary(items), labels, useDetails=True)
        if i < 0:
            return
        if i < len(items):
            toggle(items[i]['key'])
        elif i == len(items):
            n = sum(1 for r in rows() if r['kind'] == 'Add-on')
            D.notification('Kozie', 'Found %d scraper add-on%s' % (n, '' if n == 1 else 's'))
        else:
            D.ok('Kozie • How to add a scraper', HOW_TO)
