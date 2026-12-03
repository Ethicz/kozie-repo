"""Kozie installation management. No silent installation or credential backups."""
import json, re
from pathlib import Path
import xbmc, xbmcaddon, xbmcgui, xbmcvfs
from . import kodi, players, playerpack, tmdbh
D=xbmcgui.Dialog()
CORE=('skin.streamline','script.streamline.helper','plugin.video.kozie','repository.kozie')
REQUIRED=('plugin.video.themoviedb.helper','script.skinvariables','service.upnext')
PREFS={'archive':bool,'auto':bool,'manual':bool,'prefer_cloud':bool,'quality':str}

def profile(aid):
    return Path(xbmcvfs.translatePath(xbmcaddon.Addon(aid).getAddonInfo('profile')))

def safe_prefs(data):
    if not isinstance(data,dict): raise ValueError('Invalid settings')
    return {k:v for k,v in data.items() if k in PREFS and type(v) is PREFS[k] and (k!='quality' or v in ('Highest available','Up to 1080p','Up to 720p'))}

def backup():
    folder=D.browse(3,'Choose backup folder','files')
    if not folder:return
    try:
        p=profile('plugin.video.kozie')/'config.json'; cfg=json.loads(p.read_text()) if p.exists() else {}
        data={'schema':1,'playback':safe_prefs(cfg)}
        dest=Path(xbmcvfs.translatePath(folder))/'kozie-preferences.json'
        if dest.exists() and not D.yesno('Replace backup?','Replace the existing Kozie preference backup?'):return
        playerpack.atomic_write(dest,json.dumps(data,indent=2).encode()); D.ok('Kozie','Saved playback preferences. Accounts, provider approvals and credentials are not included. Use Export home rows separately for your lists.')
    except (OSError,RuntimeError,ValueError,TypeError): D.ok('Kozie','Backup failed. Choose a writable local folder.')

def restore():
    filename=D.browse(1,'Select Kozie preference backup','files','.json')
    if not filename:return
    try:
        src=Path(xbmcvfs.translatePath(filename))
        if src.stat().st_size>65536:raise ValueError('Oversized backup')
        data=json.loads(src.read_text()); assert data['schema']==1
        if not D.yesno('Restore preferences?','Replace playback preferences only? Accounts and external provider approvals will remain unchanged.'):return
        p=profile('plugin.video.kozie')/'config.json'; current=json.loads(p.read_text()) if p.exists() else {}; current.update(safe_prefs(data['playback'])); playerpack.atomic_write(p,json.dumps(current,indent=2).encode()); D.notification('Kozie','Preferences restored')
    except (OSError,RuntimeError,ValueError,TypeError,KeyError,AssertionError):D.ok('Kozie','Invalid or inaccessible backup.')

def status():
    installed=kodi.jsonrpc('Addons.GetAddons',{'properties':['version','enabled','dependencies']}).get('addons',[])
    return {a['addonid']:a for a in installed}

def repair():
    try:
        inventory=status(); missing=[a for a in CORE+REQUIRED if a not in inventory or not inventory[a].get('enabled',True)]
        players.cleanup(); root,dest,ledger=playerpack.paths(); entries=playerpack.catalog(root); state=playerpack.load_state(ledger); eligible=playerpack.available(entries)
        # Only refresh prior consent, never enroll new definitions.
        playerpack.reconcile(entries,set(state),dest,ledger)
        D.ok('Kozie repair','Player files checked. '+('Missing or disabled: '+', '.join(missing) if missing else 'Core components detected.'))
        if missing and D.yesno('Open add-on manager?','Kodi will handle dependency installation and confirmation.'):xbmc.executebuiltin('ActivateWindow(AddonBrowser)')
    except (OSError,RuntimeError,ValueError,KeyError,TypeError):D.ok('Kozie','Repair could not complete. Existing unmanaged files were preserved.')

def connections():
    while True:
        entries=['Manage compatible players','Choose movie player','Choose episode player','Trakt','SIMKL','MDBList','WeTrakr','Sync and scrobbling settings','a4kSubtitles','Other installed add-on settings']
        i=D.select('Kozie • Players & connected services',entries)
        if i<0:return
        if i==0:playerpack.show()
        elif i in (1,2):tmdbh.choose_default_player('movie' if i==1 else 'tv')
        elif i in (3,4,5,6):
            key=('trakt','simkl','mdblist','wetrakr')[i-3]
            if not D.yesno('Connect '+entries[i]+'?','Your viewing activity and lists may be shared with this service. Only enable the synchronization features you want.'):continue
            # Actions verified against the supplied multiservice settings; require its settings file to contain action.
            try:
                a=xbmcaddon.Addon(tmdbh.TMDB_HELPER); settings=Path(xbmcvfs.translatePath(a.getAddonInfo('path')))/'resources/settings.xml'
                action='authenticate_'+key
                if ('id="'+action+'"') in settings.read_text(encoding='utf8'):
                    xbmc.executebuiltin('RunScript('+tmdbh.TMDB_HELPER+','+action+')',wait=True)
                else:D.ok('Kozie','This metadata version does not expose that service. The optional multiservice build adds it.')
            except (OSError,RuntimeError):D.ok('Kozie','Metadata service unavailable.')
        elif i==7:
            if D.yesno('Sync & scrobbling','Cross-service sync can propagate watched status and list changes to other accounts. Playback scrobbling shares viewing activity. Review options before enabling.'):
                xbmcaddon.Addon(tmdbh.TMDB_HELPER).openSettings()
        elif i==8:
            aid='service.subtitles.a4ksubtitles'
            if kodi.has_addon(aid):xbmcaddon.Addon(aid).openSettings()
            elif D.yesno('Optional subtitle add-on','Kodi will attempt installation from an enabled repository. Subtitle providers can require credentials and transmit search information. Continue?'):xbmc.executebuiltin('InstallAddon('+aid+')')
        else:
            try:
                inv=status(); ids=sorted(a for a,v in inv.items() if v.get('enabled',True) and re.fullmatch(r'[A-Za-z0-9_.-]+',a)); pick=D.select('Installed add-ons',ids)
                if pick>=0:xbmcaddon.Addon(ids[pick]).openSettings()
            except (RuntimeError,ValueError):D.ok('Kozie','Settings unavailable.')

def uninstall():
    if not D.yesno('Prepare to uninstall Kozie','Remove unchanged managed external player definitions? Your cloud media, external add-ons, shared dependencies and custom files will remain. Back up preferences first.'):return
    try:
        root,dest,ledger=playerpack.paths(); playerpack.reconcile(playerpack.catalog(root),set(),dest,ledger)
        target=dest/players.NAME; src=Path(xbmcaddon.Addon(CORE[1]).getAddonInfo('path'))/'resources'/players.NAME
        # Own player is only removed if byte-identical; never delete unknown/user-edited files.
        if target.is_file() and not target.is_symlink() and target.read_bytes()==src.read_bytes():target.unlink()
        D.ok('Kozie removal','Managed players cleaned. Choose a replacement default player if needed. Switch to Estuary before removing the skin, then uninstall Kozie Skin, Helper, Playback and Repository in Kodi. Keep shared dependencies. Kodi controls actual uninstallation and data deletion.')
        xbmc.executebuiltin('ActivateWindow(InterfaceSettings)')
    except (OSError,ValueError,RuntimeError):D.ok('Kozie','Could not clean managed players. No shared add-ons removed.')

def show():
    while True:
        pick=D.select('Manage Kozie',['Check for updates','Repair installation','Backup playback preferences','Restore playback preferences','Optional metadata and extension packages','Players & connected services','Uninstall Kozie (guided)'])
        if pick<0:return
        if pick==0:xbmc.executebuiltin('UpdateAddonRepos()'); D.notification('Kozie','Repository refresh requested')
        elif pick==1:repair()
        elif pick==2:backup()
        elif pick==3:restore()
        elif pick==4:
            if D.yesno('Optional packages','The multiservice fork replaces TMDb Helper using the same ID; compatibility with Kozie on Kodi 21 is unverified. Third-party repositories can deliver executable updates. Only use trusted packages, and back up Kodi before installing. Open Kodi installer?'):
                xbmc.executebuiltin('InstallFromZip');return
        elif pick==5:connections()
        elif pick==6:uninstall();return
