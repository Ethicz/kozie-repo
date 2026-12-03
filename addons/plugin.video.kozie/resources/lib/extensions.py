"""Separately installed Kodi add-ons that offer a Kozie provider (kozie_provider.py) or torrent
adapter (kozie_torrent.py).

Kodi add-on Python is NOT sandboxed: it runs with the same access as Kodi itself. So Kozie never
runs another add-on's code automatically. The user approves each add-on, and the approval is tied
to that add-on's version and the sha256 of its manifest and entry file. Before every run Kozie
reads both files once, hashes them and, if anything differs from the approval, asks again (or
skips the add-on where it cannot ask). The bytes that were hashed are the bytes that run.
"""
import hashlib, json, os, re, sys, tempfile, types
import xbmc, xbmcaddon, xbmcgui, xbmcvfs
from . import config
from .base_scraper import BaseScraper, Source

ID=re.compile(r'^[a-zA-Z0-9_.-]{1,128}$')
KINDS={'provider':('kozie-provider.json','kozie_provider.py'),'torrent':('kozie-torrent.json','kozie_torrent.py')}
SERVICES=('premiumize','real-debrid','torbox','alldebrid','offcloud','easynews')
APPROVALS='extension-approvals.json'
MAX_MANIFEST=65536
MAX_ENTRY=2_000_000
MAX_APPROVALS=262144
HEX64=re.compile(r'[0-9a-f]{64}\Z')
FIELDS=('version','manifest_sha256','entry_sha256')

class NotApproved(Exception):
    """The user has not approved this exact add-on code (or said No this time)."""

def _sha256(data): return hashlib.sha256(data).hexdigest()

def _read(path,limit):
    if os.path.islink(path): raise ValueError('Refusing a symlink')
    with open(path,'rb') as f: data=f.read(limit+1)
    if len(data)>limit: raise ValueError('File too large')
    return data

def _check_provider(aid,data):
    services=data.get('services',[])
    if data.get('api')!=1 or data.get('addon_id')!=aid or not isinstance(services,list): raise ValueError('Unsupported provider manifest')
    if any(s not in SERVICES for s in services): raise ValueError('Unknown service')
    if data.get('entry')!=KINDS['provider'][1]: raise ValueError('Unsupported entry')

def _check_torrent(aid,data):
    if data!={'api':1,'addon_id':aid,'entry':KINDS['torrent'][1]}: raise ValueError('Unsupported engine')

def inspect(kind,aid):
    """Read an enabled add-on's Kozie manifest and entry file once.
    Returns (manifest dict, entry bytes, entry path, fingerprint dict)."""
    if kind not in KINDS or not isinstance(aid,str) or not ID.fullmatch(aid): raise ValueError('Invalid add-on ID')
    if not xbmc.getCondVisibility('System.AddonIsEnabled(%s)'%aid): raise ValueError('Add-on not enabled')
    addon=xbmcaddon.Addon(aid)
    root=xbmcvfs.translatePath(addon.getAddonInfo('path'))
    manifest_name,entry_name=KINDS[kind]
    raw=_read(os.path.join(root,manifest_name),MAX_MANIFEST)
    data=json.loads(raw.decode('utf-8'))
    if not isinstance(data,dict): raise ValueError('Unsupported manifest')
    (_check_provider if kind=='provider' else _check_torrent)(aid,data)
    path=os.path.join(root,entry_name); code=_read(path,MAX_ENTRY)
    version=str(addon.getAddonInfo('version'))[:64]
    if not version: raise ValueError('Unknown add-on version')
    return data,code,path,{'version':version,'manifest_sha256':_sha256(raw),'entry_sha256':_sha256(code)}

def manifest(addon_id):
    """Validated provider manifest (reads files only, runs nothing)."""
    data,_,path,_=inspect('provider',addon_id)
    return os.path.dirname(path),data

# Approval store: <Kozie Playback addon_data>/extension-approvals.json
# {"schema": 1, "approved": {"provider:<id>" | "torrent:<id>": {version, manifest_sha256, entry_sha256}}}
def _store(): return os.path.join(config.profile(),APPROVALS)

def _key(kind,aid): return kind+':'+aid

def _valid(key,rec):
    kind,_,aid=key.partition(':')
    return (kind in KINDS and bool(ID.fullmatch(aid)) and isinstance(rec,dict) and set(rec)==set(FIELDS)
            and isinstance(rec['version'],str) and 0<len(rec['version'])<=64
            and all(isinstance(rec[f],str) and HEX64.fullmatch(rec[f]) for f in FIELDS[1:]))

def load_approvals():
    """Validated approvals. Anything unreadable or malformed counts as not approved."""
    try: data=json.loads(_read(_store(),MAX_APPROVALS).decode('utf-8'))
    except (OSError,ValueError): return {}
    if not isinstance(data,dict) or data.get('schema')!=1 or not isinstance(data.get('approved'),dict): return {}
    return {k:dict(v) for k,v in data['approved'].items() if isinstance(k,str) and _valid(k,v)}

def _save(approved):
    folder=config.profile(); fd,tmp=tempfile.mkstemp(dir=folder,prefix='.approvals-',suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f: json.dump({'schema':1,'approved':approved},f,indent=2,sort_keys=True)
        os.replace(tmp,_store())
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def approve(kind,aid,fingerprint):
    key=_key(kind,aid)
    if not _valid(key,fingerprint): raise ValueError('Invalid approval')
    approved=load_approvals(); approved[key]={f:fingerprint[f] for f in FIELDS}; _save(approved)

def revoke(kind,aid):
    approved=load_approvals()
    if approved.pop(_key(kind,aid),None) is not None: _save(approved)

def clear():
    try: os.unlink(_store())
    except FileNotFoundError: pass

def _label(aid):
    try: name=re.sub(r'\[/?[A-Za-z][^\]]*\]','',str(xbmcaddon.Addon(aid).getAddonInfo('name'))).strip()[:60]
    except RuntimeError: name=''
    return '%s (%s)'%(name,aid) if name and name!=aid else aid

def ask(kind,aid,changed):
    """Plain-language Yes/No before running another add-on's code."""
    what='a search provider' if kind=='provider' else 'a torrent engine'
    news='Its code has changed since you last allowed it.' if changed else 'Its code is new to Kozie.'
    text=('Kozie wants to run code from the add-on %s, %s. %s\n'
          'Kodi add-ons are not sandboxed: they run with full access to this device, your network and your Kodi '
          'settings, including saved accounts. Only choose Yes if you trust this add-on.\nRun it?')%(_label(aid),what,news)
    return bool(xbmcgui.Dialog().yesno('Kozie • Run add-on code?',text))

def permit(kind,aid,ui=False,prompt=None):
    """True only if this exact add-on code is approved. New or changed code: ask when ui is True
    (Yes updates the approval); with no UI, or on No, it is skipped and stays unapproved."""
    try: _,_,_,fp=inspect(kind,aid)
    except (OSError,ValueError,RuntimeError,TypeError): return False
    current=load_approvals().get(_key(kind,aid))
    if current==fp: return True
    if not ui or not (prompt or ask)(kind,aid,current is not None): return False
    try: approve(kind,aid,fp)
    except (OSError,ValueError): return False
    return True

def load(kind,aid):
    """Run the entry file only if its exact bytes are approved. Never asks."""
    data,code,path,fp=inspect(kind,aid)
    if load_approvals().get(_key(kind,aid))!=fp: raise NotApproved(aid)
    name='_kozie_%s_%s'%(kind,re.sub(r'[^A-Za-z0-9_]','_',aid))
    module=types.ModuleType(name); module.__file__=path
    sys.modules[name]=module
    exec(compile(code,path,'exec'),module.__dict__)
    return module,data

class External(BaseScraper):
    def __init__(self,addon_id,service): self.addon_id=addon_id; self.service=service
    def search(self,query):
        # Runs in a worker thread: never asks. default.py asked (permit with ui=True) before the search.
        try: mod,m=load('provider',self.addon_id)
        except NotApproved: return []
        if m.get('services') and self.service not in m['services']: return []
        # The provider handles its own sign-in. Kozie passes it only the search query (title, year,
        # season, episode) and service name, never Kozie's own provider keys. This is not a security
        # boundary: add-on code runs with Kodi's full access, hence the per-version approval above.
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
    """Enabled add-ons with a valid Kozie provider manifest. Reads files only; runs no add-on code."""
    response=json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc':'2.0','id':1,'method':'Addons.GetAddons','params':{'enabled':True}})))
    out=[]
    for item in response.get('result',{}).get('addons',[]):
        aid=item.get('addonid','')
        try: _,m=manifest(aid); out.append((aid,m))
        except (OSError,ValueError,RuntimeError,TypeError): continue
    return out
