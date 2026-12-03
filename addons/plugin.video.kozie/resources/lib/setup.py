import xbmc, xbmcgui, xbmcaddon
from . import config, premiumize, extensions, debrid, pairing, torrent
D=xbmcgui.Dialog()
# Forgetting a key on this device does not switch it off at the provider (no network call is made).
REVOKE_PREMIUMIZE=('Kozie removed the key from this device, but it still works at Premiumize until you switch it off there. '
    'To do that, sign in at premiumize.me, open your Account page, then remove this device from your devices or reset your API key.')
REVOKE_REALDEBRID=('Kozie removed the token from this device, but it still works at Real-Debrid until you reset it there. '
    'To do that, sign in at real-debrid.com, open My Account, then reset your API token.')
REVOKE_BOTH=('Kozie removed its saved cloud keys from this device. Keys still work at the provider until you switch them off there: '
    'premiumize.me > Account > remove this device or reset your API key; real-debrid.com > My Account > reset your API token.')
def approve(cfg,key,message):
    if key in cfg['ack']: return True
    if not D.yesno('Kozie • Before you continue',message): return False
    cfg['ack']=list(cfg['ack'])+[key]; config.save(cfg); return True

def connect(cfg):
    if not approve(cfg,'cloud-v1','Only connect accounts and media you are authorized to access. Your access token or API key is stored locally in Kodi settings, not encrypted by Kozie. Do not share your Kodi profile or debug logs.'): return
    client = config.client_id()
    choice = D.select('Connect Premiumize',['Pair using phone or browser','Enter API key']) if client else 1
    if choice < 0: return
    if choice == 0:
        progress=xbmcgui.DialogProgress()
        try:
            device=pairing.begin(client); progress.create('Kozie • Premiumize',device['verification_uri']+'  Code: '+device['user_code'])
            monitor=xbmc.Monitor()
            def wait(seconds):
                for _ in range(seconds*4):
                    if progress.iscanceled() or monitor.waitForAbort(.25): return False
                return True
            value=pairing.poll(client,device,wait)
            if not value: return
            premiumize.request(value,'account/info'); config.set_token(value); cfg['premiumize']=True; config.save(cfg); D.notification('Kozie','Premiumize connected.'); return
        except Exception: D.notification('Kozie','Pairing failed. Try again or use an API key.'); return
        finally: progress.close()
    key=xbmc.Keyboard('','Premiumize API key',True); key.doModal()
    if not key.isConfirmed(): return
    value=key.getText().strip()
    try: premiumize.request(value,'account/info')
    except Exception: D.ok('Kozie','Could not validate the key. Check your account and internet connection.'); return
    config.set_token(value); cfg['premiumize']=True; config.save(cfg); D.ok('Kozie','Premiumize connected.')

def external(cfg):
    if not approve(cfg,'extension-v1','External add-ons run code with Kodi permissions and can access your device and profile. Only install trusted software and access authorized media. Kozie does not audit external providers.'): return
    found=extensions.discover()
    if not found: D.ok('Kozie','No compatible enabled provider manifests found. Use Manage compatible players for other installed Kodi add-ons.'); return
    idx=D.select('Choose installed provider',[a for a,m in found])
    if idx<0: return
    addon_id=found[idx][0]
    if not addon_id: return
    try: m,_,_,fingerprint=extensions.inspect('provider',addon_id)
    except Exception: D.ok('Kozie','This add-on does not expose a compatible Kozie provider manifest. Use its own player/settings instead.'); return
    services=m.get('services',[]); service=''
    if services:
        idx=D.select('Choose a service for '+addon_id,services)
        if idx<0: return
        service=services[idx]
        if not approve(cfg,'service-'+service,'This extension manages its own '+service+' authorization. Subscription fees may apply. Only use authorized media.'): return
    if not D.yesno('Enable '+addon_id+'?','Kozie will run this add-on\'s code whenever you search. Kodi add-ons are not sandboxed: they run with full access to this device and your Kodi settings. If the add-on changes, Kozie asks you again before running the new code. Its service sign-in stays separate from Kozie.'): return
    try: extensions.approve('provider',addon_id,fingerprint)
    except Exception: D.ok('Kozie','Could not save your approval. The provider was not enabled.'); return
    cfg['extensions']=[e for e in cfg['extensions'] if e['id']!=addon_id]+[{'id':addon_id,'service':service}]; config.save(cfg)
    xbmcaddon.Addon(addon_id).openSettings()

def connect_rd(cfg):
    if not approve(cfg,'rd-v1','Connect only your own authorized account. The token is stored locally, not encrypted. This reads your account download history, not external indexes.'): return
    key=xbmc.Keyboard('','Real-Debrid account token',True); key.doModal()
    if not key.isConfirmed(): return
    value=key.getText().strip()
    try: debrid.account(value)
    except Exception: D.ok('Kozie','Could not validate account token.'); return
    config.set_rd_token(value); cfg['realdebrid']=True; config.save(cfg)

def preferences(cfg):
    options=['Highest available','Up to 1080p','Up to 720p']; idx=D.select('Preferred resolution',options,preselect=options.index(cfg['quality']) if cfg['quality'] in options else 0)
    if idx<0:return
    cfg['quality']=options[idx]; cfg['prefer_cloud']=D.yesno('Prefer personal cloud?','Within your preferred quality, prioritize your account media?'); config.save(cfg)

def engine(cfg):
    if not D.yesno('Torrent playback','Peer-to-peer engines may upload data and expose your IP. Use only authorized magnets and trusted engines. Continue?'): return
    aid=D.input('Installed Kozie torrent adapter ID',cfg['torrent_engine']).strip()
    if not aid: return
    try: _,_,_,fingerprint=extensions.inspect('torrent',aid)
    except Exception: D.ok('Kozie','No compatible enabled engine manifest found.'); return
    if not extensions.ask('torrent',aid,False): return
    try: extensions.approve('torrent',aid,fingerprint)
    except Exception: D.ok('Kozie','Could not save your approval. The engine was not enabled.'); return
    cfg['torrent_engine']=aid; config.save(cfg)

def manage():
    while True:
        cfg=config.load(); choices=['Public-domain collections: '+('On' if cfg['archive'] else 'Off'),'Premiumize: '+('Connected' if config.token() and cfg['premiumize'] else 'Connect'),'Disconnect Premiumize','Premiumize account information','Real-Debrid: '+('Connected' if config.rd_token() and cfg['realdebrid'] else 'Connect'),'Disconnect Real-Debrid','Automatic playback: '+('On' if cfg['auto'] else 'Off'),'Quality and cloud preferences','Add installed provider','Remove enabled provider','Torrent engine (optional)','Disable torrent engine','Compatible players and connected services','Manage Kozie installation','Reset Kozie Playback']
        i=D.select('Kozie • Media & services',choices)
        if i<0: return
        if i==0: cfg['archive']=not cfg['archive']; config.save(cfg)
        elif i==1: connect(cfg)
        elif i==2:
            if D.yesno('Disconnect Premiumize','Remove the Premiumize key from this device?'):
                config.set_token(''); cfg['premiumize']=False; config.save(cfg)
                D.ok('Premiumize disconnected',REVOKE_PREMIUMIZE)
        elif i==3:
            try:
                from datetime import datetime
                a=premiumize.request(config.token(),'account/info'); expiry=a.get('premium_until'); end=datetime.fromtimestamp(expiry).strftime('%Y-%m-%d') if expiry else 'Not available'; D.ok('Premiumize account','Premium until: '+end+'\nFair-use used: '+str(round(float(a.get('limit_used',0))*100,1))+'%')
            except Exception: D.ok('Kozie','Account unavailable.')
        elif i==4: connect_rd(cfg)
        elif i==5:
            if D.yesno('Disconnect Real-Debrid','Remove the Real-Debrid token from this device?'):
                config.set_rd_token(''); cfg['realdebrid']=False; config.save(cfg)
                D.ok('Real-Debrid disconnected',REVOKE_REALDEBRID)
        elif i==6: cfg['auto']=not cfg['auto']; config.save(cfg)
        elif i==7: preferences(cfg)
        elif i==8: external(cfg)
        elif i==9:
            n=D.select('Disable provider',[e['id'] for e in cfg['extensions']])
            if n>=0:
                gone=cfg['extensions'].pop(n); config.save(cfg)
                if not any(e['id']==gone['id'] for e in cfg['extensions']):
                    try: extensions.revoke('provider',gone['id'])
                    except (OSError,ValueError): pass
        elif i==10: engine(cfg)
        elif i==11:
            old=cfg['torrent_engine']; cfg['torrent_engine']=''; config.save(cfg)
            if old:
                try: extensions.revoke('torrent',old)
                except (OSError,ValueError): pass
        elif i==12: xbmc.executebuiltin('RunScript(script.streamline.helper,action=connections)',wait=True)
        elif i==13: xbmc.executebuiltin('RunScript(script.streamline.helper,action=manage_suite)',wait=True); return
        elif i==14:
            if D.yesno('Reset playback','Clear provider choices, add-on approvals, acknowledgments and the cloud keys saved on this device?'):
                config.set_token(''); config.set_rd_token(''); config.save(dict(config.DEFAULT))
                try: extensions.clear()
                except OSError: pass
                D.ok('Kozie',REVOKE_BOTH)

def welcome():
    cfg=config.load(); picks=D.multiselect('Kozie • Choose your media',['Local Kodi library (already available)','Public-domain collections','Premiumize personal cloud','Real-Debrid account downloads','Other installed providers'],preselect=[0,1])
    if picks is None: return
    cfg['archive']=1 in picks; config.save(cfg)
    if 2 in picks: connect(cfg)
    if 3 in picks: connect_rd(cfg)
    if 4 in picks: external(cfg)
    if D.yesno('Kozie • Playback','Set quality and automatic playback preferences now?',yeslabel='Configure',nolabel='Later'):
        preferences(cfg); cfg['auto']=D.yesno('Automatic playback','Automatically play the best eligible source? You can always use Sources for manual selection.'); config.save(cfg)
