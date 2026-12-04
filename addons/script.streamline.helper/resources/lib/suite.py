"""Manage Kozie: updates, repair, connected services and a guided uninstall.
Nothing is installed silently (Kodi asks to confirm every install) and no credentials are read."""
import re
from pathlib import Path
import xbmc, xbmcaddon, xbmcgui, xbmcvfs
from . import cleanup, kodi, subtitles, tmdbh
D = xbmcgui.Dialog()
CORE = ('skin.streamline', 'script.streamline.helper', 'repository.kozie')
REQUIRED = ('plugin.video.themoviedb.helper', 'script.skinvariables', 'service.upnext')
SERVICES = ('trakt', 'simkl', 'mdblist', 'wetrakr')


def status():
    installed = kodi.jsonrpc('Addons.GetAddons', {'properties': ['version', 'enabled', 'dependencies']}).get('addons', [])
    return {a['addonid']: a for a in installed}


def repair():
    try:
        inventory = status()
        missing = [a for a in CORE + REQUIRED if a not in inventory or not inventory[a].get('enabled', True)]
        cleanup.run()
        D.ok('Kozie repair', 'Missing or turned off: ' + ', '.join(missing) if missing else 'Everything Kozie needs is installed.')
        if missing and D.yesno('Open add-on manager?', 'Kodi will install what is missing and ask you to confirm.'):
            xbmc.executebuiltin('ActivateWindow(AddonBrowser)')
    except (OSError, RuntimeError, ValueError, KeyError, TypeError):
        D.ok('Kozie', 'Repair could not finish. Nothing was removed.')


def _connect(name, key):
    if not D.yesno('Connect ' + name + '?', 'Your viewing activity and lists may be shared with this service. Only turn on the sync features you want.'):
        return
    # Only run the action when this TMDb Helper's own settings file declares it.
    try:
        a = xbmcaddon.Addon(tmdbh.TMDB_HELPER)
        settings = Path(xbmcvfs.translatePath(a.getAddonInfo('path'))) / 'resources/settings.xml'
        action = 'authenticate_' + key
        if ('id="' + action + '"') in settings.read_text(encoding='utf8'):
            xbmc.executebuiltin('RunScript(' + tmdbh.TMDB_HELPER + ',' + action + ')', wait=True)
        else:
            D.ok('Kozie', 'This TMDb Helper version does not offer that service.')
    except (OSError, RuntimeError):
        D.ok('Kozie', 'TMDb Helper is not available.')


def connections():
    while True:
        entries = ['Choose movie player', 'Choose episode player', 'Trakt', 'SIMKL', 'MDBList', 'WeTrakr',
                   'Sync and scrobbling settings', 'a4kSubtitles', 'Other installed add-on settings']
        i = D.select('Kozie • Players & connected services', entries)
        if i < 0:
            return
        if i in (0, 1):
            tmdbh.choose_default_player('movie' if i == 0 else 'tv')
        elif 2 <= i <= 5:
            _connect(entries[i], SERVICES[i - 2])
        elif i == 6:
            if D.yesno('Sync & scrobbling', 'Sync can copy watched status and list changes to other accounts. Scrobbling shares what you watch. Check the options before turning them on.'):
                xbmcaddon.Addon(tmdbh.TMDB_HELPER).openSettings()
        elif i == 7:
            if subtitles.a4k_installed():
                xbmcaddon.Addon(subtitles.A4K).openSettings()
            elif D.yesno('a4kSubtitles', 'Kozie recommends a4kSubtitles for finding subtitles. To look them up it sends the title you are watching. Add it now? Kodi asks you to confirm.'):
                if subtitles.install_a4k():
                    subtitles.use_a4k_by_default()
        else:
            try:
                inv = status()
                ids = sorted(a for a, v in inv.items() if v.get('enabled', True) and re.fullmatch(r'[A-Za-z0-9_.-]+', a))
                pick = D.select('Installed add-ons', ids)
                if pick >= 0:
                    xbmcaddon.Addon(ids[pick]).openSettings()
            except (RuntimeError, ValueError):
                D.ok('Kozie', 'Settings unavailable.')


def uninstall():
    if not D.yesno('Prepare to uninstall Kozie', 'Get Kozie ready to remove? Your other add-ons, shared add-ons and your own files stay as they are.'):
        return
    try:
        cleanup.run()
        D.ok('Kozie removal', 'Ready. Switch to Estuary first, then uninstall Kozie, Kozie Helper and the Kozie Repository in Kodi. Keep the shared add-ons. Kodi does the actual removal.')
        xbmc.executebuiltin('ActivateWindow(InterfaceSettings)')
    except (OSError, ValueError, RuntimeError):
        D.ok('Kozie', 'Could not finish. No shared add-ons were removed.')


def show():
    while True:
        pick = D.select('Manage Kozie', ['Check for updates', 'Repair installation', 'Players & connected services', 'Uninstall Kozie (guided)'])
        if pick < 0:
            return
        if pick == 0:
            xbmc.executebuiltin('UpdateAddonRepos()')
            D.notification('Kozie', 'Checking for updates')
        elif pick == 1:
            repair()
        elif pick == 2:
            connections()
        elif pick == 3:
            uninstall()
            return
