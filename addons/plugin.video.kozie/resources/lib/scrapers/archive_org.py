from urllib.parse import urlencode, quote, urlsplit
import re
from ..base_scraper import BaseScraper, Source
from ..net import get_json

def public_domain(license_url):
    if not isinstance(license_url, str):
        return False
    p = urlsplit(license_url)
    return p.hostname in ('creativecommons.org', 'www.creativecommons.org') and p.scheme in ('http','https') and p.path.rstrip('/') in ('/publicdomain/zero/1.0', '/publicdomain/mark/1.0')

def normalize(s):
    return ' '.join(re.findall(r'\w+', str(s).casefold()))

class Scraper(BaseScraper):
    NAME = 'Internet Archive'
    ABOUT = 'Public-domain and CC0 movies from archive.org.'

    def search(self, query):
        if query.kind == 'episode': return []
        title = re.sub(r'[^\w\s]', ' ', query.title).strip()[:150]
        if not title:
            return []
        q = 'mediatype:movies AND title:"'+title+'" AND (licenseurl:*publicdomain* OR licenseurl:*creativecommons.org/publicdomain*)'
        params = [('q', q), ('fl[]','identifier'), ('fl[]','title'), ('rows','12'), ('output','json')]
        data = get_json('https://archive.org/advancedsearch.php?'+urlencode(params))
        out = []
        for doc in data.get('response',{}).get('docs',[])[:4]:
            ident = doc.get('identifier','')
            if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+',ident):
                continue
            if normalize(doc.get('title','')) != normalize(query.title):
                continue
            try:
                detail = get_json('https://archive.org/metadata/'+quote(ident,safe=''))
            except Exception:
                continue
            meta = detail.get('metadata',{})
            if not public_domain(meta.get('licenseurl')) or meta.get('access-restricted-item') in (True,'true','1'):
                continue
            year = str(meta.get('year') or meta.get('date') or '')[:4]
            if query.year and year != query.year:
                continue
            for f in detail.get('files',[]):
                name = f.get('name','')
                if not isinstance(name,str) or not name.lower().endswith(('.mp4','.webm','.m4v','.m3u8')) or f.get('private') in (True,'true','1') or '..' in name.split('/'):
                    continue
                out.append(Source(str(meta.get('title',query.title)), 'https://archive.org/download/'+quote(ident,safe='')+'/'+quote(name,safe='/'), 'Internet Archive', 'https://archive.org/services/img/'+quote(ident,safe=''), rights='Uploader-declared public domain / CC0; '+str(meta['licenseurl']), quality=str(f.get('format',''))))
                if len(out)>=12: return out
        return out
