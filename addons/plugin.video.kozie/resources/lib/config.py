import json, os, tempfile
import xbmcaddon, xbmcvfs
ADDON='plugin.video.kozie'
DEFAULT={'archive':True,'premiumize':False,'manual':True,'auto':False,'extensions':[],'ack':[],'realdebrid':False,'torrent_engine':'','quality':'Highest available','prefer_cloud':True,'builtin_off':[]}
def profile():
    path=xbmcvfs.translatePath(xbmcaddon.Addon(ADDON).getAddonInfo('profile')); os.makedirs(path,exist_ok=True); return path
def load():
    try:
        with open(os.path.join(profile(),'config.json'),encoding='utf8') as f: return dict(DEFAULT,**json.load(f))
    except (OSError,ValueError,TypeError): return dict(DEFAULT)
def save(cfg):
    fd,path=tempfile.mkstemp(dir=profile());
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f: json.dump(cfg,f,indent=2)
        os.replace(path,os.path.join(profile(),'config.json'))
    finally:
        if os.path.exists(path): os.unlink(path)
    _publish(cfg)
def _publish(cfg=None):
    # Plain On/Off states for the Kozie Settings screen; never a key or token (see status.py).
    try:
        from . import status
        status.publish(cfg)
    except Exception: pass
def token(): return xbmcaddon.Addon(ADDON).getSetting('premiumize_token')
def set_token(value): xbmcaddon.Addon(ADDON).setSetting('premiumize_token',value); _publish()

def rd_token(): return xbmcaddon.Addon(ADDON).getSetting('rd_token')
def set_rd_token(value): xbmcaddon.Addon(ADDON).setSetting('rd_token',value); _publish()
PREMIUMIZE_CLIENT_ID = '166434506'
def client_id():
    return xbmcaddon.Addon(ADDON).getSetting('premiumize_client_id').strip() or PREMIUMIZE_CLIENT_ID
