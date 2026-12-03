"""Optional account-scoped Real-Debrid download history. No torrent index or cache search."""
from .net import get_json
from .base_scraper import Source

def downloads(token):
    if not token or any(c.isspace() for c in token): return []
    data=get_json('https://api.real-debrid.com/rest/1.0/downloads?limit=100', {'Authorization':'Bearer '+token})
    out=[]
    for entry in data if isinstance(data,list) else []:
        filename=entry.get('filename','')
        if not isinstance(filename,str) or not filename.lower().endswith(('.mp4','.mkv','.webm','.m4v','.mov')): continue
        s=Source(filename,entry.get('download',''),'Real-Debrid · account history',rights='User-confirmed authorization; verify rights before playback')
        if s.valid(): out.append(s)
    return out

from .premiumize import matches
from .base_scraper import BaseScraper
def account(token):
    if not token or any(c.isspace() for c in token): raise ValueError('Missing token')
    data=get_json('https://api.real-debrid.com/rest/1.0/user', {'Authorization':'Bearer '+token})
    if not isinstance(data,dict) or not data.get('id'): raise ValueError('Account validation failed')
    return data
class RealDebrid(BaseScraper):
    def __init__(self, token): self.token=token
    def search(self, query): return [s for s in downloads(self.token) if matches(s.title,query)]
