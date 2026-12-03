"""Explicitly approved, separately installed Kodi providers. Python is not sandboxed."""
import json, os, re, importlib.util, sys
import xbmcaddon, xbmcvfs, xbmc
from .base_scraper import BaseScraper, Source
ID=re.compile(r'^[a-zA-Z0-9_.-]+$')
def manifest(addon_id):
    if not ID.fullmatch(addon_id): raise ValueError('Invalid add-on ID')
    if not xbmc.getCondVisibility('System.AddonIsEnabled(%s)'%addon_id): raise ValueError('Add-on not enabled')
    root=xbmcvfs.translatePath(xbmcaddon.Addon(addon_id).getAddonInfo('path'))
    with open(os.path.join(root,'kozie-provider.json'),encoding='utf8') as f: data=json.load(f)
    if data.get('api')!=1 or data.get('addon_id')!=addon_id or not isinstance(data.get('services',[]),list): raise ValueError('Unsupported provider manifest')
    if any(s not in ('premiumize','real-debrid','torbox','alldebrid','offcloud','easynews') for s in data.get('services',[])): raise ValueError('Unknown service')
    if data.get('entry')!='kozie_provider.py': raise ValueError('Unsupported entry')
    return root,data
class External(BaseScraper):
    def __init__(self,addon_id,service): self.addon_id=addon_id; self.service=service
    def search(self,query):
        root,m=manifest(self.addon_id)
        if m.get('services') and self.service not in m['services']: return []
        name='_kozie_ext_'+self.addon_id.replace('.','_').replace('-','_')
        spec=importlib.util.spec_from_file_location(name,os.path.join(root,'kozie_provider.py'))
        mod=importlib.util.module_from_spec(spec); sys.modules[name]=mod; spec.loader.exec_module(mod)
        # Extension owns authorization. No Kozie tokens are passed to it.
        out=[]
        for item in mod.search(vars(query),self.service) or []:
            if not isinstance(item,dict): continue
            try:
                s=Source(**{k:v for k,v in item.items() if k in Source.__dataclass_fields__})
                if s.valid(): out.append(s)
            except (TypeError,ValueError): continue
            if len(out)>=50: break
        return out

def discover():
    response=json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc':'2.0','id':1,'method':'Addons.GetAddons','params':{'enabled':True}})))
    out=[]
    for item in response.get('result',{}).get('addons',[]):
        aid=item.get('addonid','')
        try: _,m=manifest(aid); out.append((aid,m))
        except (OSError,ValueError,RuntimeError,TypeError): continue
    return out
