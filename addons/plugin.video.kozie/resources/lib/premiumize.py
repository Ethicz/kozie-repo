"""Read-only personal cloud adapter. Never adds transfers or searches public indexes."""
import re
from urllib.parse import urlencode
from .net import get_json
from .base_scraper import Source, BaseScraper
BASE='https://www.premiumize.me/api/'
VIDEO=('.mp4','.mkv','.webm','.m4v','.mov','.avi','.ts','.m3u8')
RIGHTS='Personal cloud: play only media you are authorized to access.'
def request(token, endpoint, **params):
    if not token or any(c.isspace() for c in token): raise ValueError('Missing credential')
    result=get_json(BASE+endpoint+'?'+urlencode(params),{'Authorization':'Bearer '+token})
    if not isinstance(result,dict) or result.get('status')!='success': raise ValueError('Cloud request failed')
    return result

def listing(token, folder=''):
    return request(token,'folder/list',**({'id':folder} if folder else {})).get('content',[])

def is_video(entry):
    return entry.get('type','file')=='file' and str(entry.get('name','')).lower().endswith(VIDEO)

def source(entry):
    name=str(entry.get('name',''))
    q=re.search(r'\b(2160p|1080p|720p|480p|4k)\b',name,re.I)
    return Source(name,entry.get('link',''),'Premiumize • My Cloud',rights=RIGHTS,quality=q.group(0).upper() if q else '',size=int(entry.get('size') or 0))

def norm(value): return ' '.join(re.findall(r'\w+',value.casefold().replace('_',' ')))

def matches(name,q):
    stem=name.rsplit('.',1)[0]; n=norm(stem); title=norm(q.show if q.kind=='episode' else q.title)
    if not title: return False
    if q.kind=='episode':
        if not str(q.season).isdigit() or not str(q.episode).isdigit(): return False
        marker=re.search(r'(?i)\bs0*(\d+)\s*e0*(\d+)\b',n)
        return bool(marker and n[:marker.start()].strip()==title and int(marker[1])==int(q.season) and int(marker[2])==int(q.episode) and not re.search(r'(?i)\be\d+\b',n[marker.end():]))
    # Conservative: title only or exact title followed by release year and known quality descriptors.
    if n==title: return True
    if not q.year or not (n==title+' '+q.year or n.startswith(title+' '+q.year+' ')): return False
    suffix=n[len(title)+len(q.year)+1:].strip()
    return not suffix or bool(re.fullmatch(r'(?:2160p|1080p|720p|480p|4k|uhd|hdr|web|dl|bluray|x264|x265|h264|h265|hevc|aac|remux|dv|10bit|\s)+',suffix))

class Premiumize(BaseScraper):
    def __init__(self,token): self.token=token
    def search(self,query):
        term=query.show if query.kind=='episode' else query.title
        entries=request(self.token,'folder/search',q=term).get('content',[])
        return [source(e) for e in entries[:200] if is_video(e) and matches(e['name'],query)]
