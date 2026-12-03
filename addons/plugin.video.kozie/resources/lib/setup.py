import xbmc, xbmcgui, xbmcaddon
from . import config, premiumize, extensions, debrid, pairing, torrent
D=xbmcgui.Dialog()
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
    try: root,m=extensions.manifest(addon_id)
    except Exception: D.ok('Kozie','This add-on does not expose a compatible Kozie provider manifest. Use its own player/settings instead.'); return
    services=m.get('services',[]); service=''
    if services:
        idx=D.select('Choose a service for '+addon_id,services)
        if idx<0: return
        service=services[idx]
        if not approve(cfg,'service-'+service,'This extension manages its own '+service+' authorization. Subscription fees may apply. Only use authorized media.'): return
    if not D.yesno('Enable '+addon_id+'?','The extension will run Python code whenever you search. Its service configuration remains separate from Kozie.'): return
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
    try: torrent.manifest(aid)
    except Exception: D.ok('Kozie','No compatible enabled engine manifest found.'); return
    cfg['torrent_engine']=aid; config.save(cfg)

def manage():
    while True:
        cfg=config.load(); choices=['Public-domain collections: '+('On' if cfg['archive'] else 'Off'),'Premiumize: '+('Connected' if config.token() and cfg['premiumize'] else 'Connect'),'Disconnect Premiumize','Premiumize account information','Real-Debrid: '+('Connected' if config.rd_token() and cfg['realdebrid'] else 'Connect'),'Disconnect Real-Debrid','Automatic playback: '+('On' if cfg['auto'] else 'Off'),'Quality and cloud preferences','Add installed provider','Remove enabled provider','Torrent engine (optional)','Disable torrent engine','Compatible players and connected services','Manage Kozie installation','Reset Kozie Playback']
        i=D.select('Kozie • Media & services',choices)
        if i<0: return
        if i==0: cfg['archive']=not cfg['archive']; config.save(cfg)
        elif i==1: connect(cfg)
        elif i==2:
            if D.yesno('Disconnect Premiumize','Remove the local key? This does not revoke it on Premiumize.'): config.set_token(''); cfg['premiumize']=False; config.save(cfg)
        elif i==3:
            try:
                from datetime import datetime
                a=premiumize.request(config.token(),'account/info'); expiry=a.get('premium_until'); end=datetime.fromtimestamp(expiry).strftime('%Y-%m-%d') if expiry else 'Not available'; D.ok('Premiumize account','Premium until: '+end+'\nFair-use used: '+str(round(float(a.get('limit_used',0))*100,1))+'%')
            except Exception: D.ok('Kozie','Account unavailable.')
        elif i==4: connect_rd(cfg)
        elif i==5:
            if D.yesno('Disconnect Real-Debrid','Remove the local token? This does not revoke it at the provider.'): config.set_rd_token(''); cfg['realdebrid']=False; config.save(cfg)
        elif i==6: cfg['auto']=not cfg['auto']; config.save(cfg)
        elif i==7: preferences(cfg)
        elif i==8: external(cfg)
        elif i==9:
            n=D.select('Disable provider',[e['id'] for e in cfg['extensions']])
            if n>=0: del cfg['extensions'][n]; config.save(cfg)
        elif i==10: engine(cfg)
        elif i==11: cfg['torrent_engine']=''; config.save(cfg)
        elif i==12: xbmc.executebuiltin('RunScript(script.streamline.helper,action=connections)',wait=True)
        elif i==13: xbmc.executebuiltin('RunScript(script.streamline.helper,action=manage_suite)',wait=True); return
        elif i==14:
            if D.yesno('Reset playback','Clear provider choices, acknowledgments and local cloud credentials?'): config.set_token(''); config.set_rd_token(''); config.save(dict(config.DEFAULT))

def welcome():
    cfg=config.load(); picks=D.multiselect('Kozie • Choose your media',['Local Kodi library (already available)','Public-domain collections','Premiumize personal cloud','Real-Debrid account downloads','Other installed providers'],preselect=[0,1])
    if picks is None: return
    cfg['archive']=1 in picks; config.save(cfg)
    if 2 in picks: connect(cfg)
    if 3 in picks: connect_rd(cfg)
    if 4 in picks: external(cfg)
    if D.yesno('Kozie • Playback','Set quality and automatic playback preferences now?',yeslabel='Configure',nolabel='Later'):
        preferences(cfg); cfg['auto']=D.yesno('Automatic playback','Automatically play the best eligible source? You can always use Sources for manual selection.'); config.save(cfg)
