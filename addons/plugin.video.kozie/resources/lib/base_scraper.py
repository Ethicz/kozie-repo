from dataclasses import dataclass
from urllib.parse import urlsplit

@dataclass(frozen=True)
class Query:
    title: str
    year: str = ''
    kind: str = 'movie'
    show: str = ''
    season: str = ''
    episode: str = ''
    tmdb: str = ''

@dataclass(frozen=True)
class Source:
    title: str
    stream_url: str
    source: str
    poster: str = ''
    duration: int = 0
    rights: str = ''
    quality: str = ''
    size: int = 0
    hdr: str = ""
    audio: str = ""
    codec: str = ""
    def valid(self):
        try:
            if any(not isinstance(v,str) for v in (self.title,self.stream_url,self.source,self.poster,self.rights,self.quality,self.hdr,self.audio,self.codec)) or type(self.size) is not int or self.size<0 or type(self.duration) is not int or self.duration<0: return False
            u = urlsplit(self.stream_url)
            if u.scheme == 'magnet':
                import re
                from urllib.parse import parse_qs
                return bool(self.title and self.source and self.rights and any(re.fullmatch(r'urn:btih:(?:[0-9a-fA-F]{40}|[A-Z2-7a-z]{32})', x) for x in parse_qs(u.query).get('xt',[])))
            return bool(self.title and self.source and self.rights and u.scheme in ('http', 'https') and u.hostname and not u.username and not u.password and '|' not in self.stream_url)
        except (ValueError, TypeError, AttributeError):
            return False

class BaseScraper:
    NAME = ''    # Shown in Scrapers. Falls back to the module name.
    ABOUT = ''   # One short line shown under the name.

    def search(self, query):
        raise NotImplementedError
