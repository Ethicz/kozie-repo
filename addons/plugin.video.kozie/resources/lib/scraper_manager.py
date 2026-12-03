from concurrent.futures import ThreadPoolExecutor, wait
from importlib import import_module
import pkgutil
from time import monotonic
from . import scrapers
from .base_scraper import BaseScraper, Source

def builtin():
    """Built-in scrapers shipped inside Kozie Playback: [(id, class)] sorted by id."""
    out=[]
    for info in sorted(pkgutil.iter_modules(scrapers.__path__),key=lambda i:i.name):
        if info.name.startswith('_') or info.ispkg: continue
        try:
            cls=import_module(scrapers.__name__+'.'+info.name).Scraper
            if issubclass(cls,BaseScraper): out.append((info.name,cls))
        except Exception:
            continue
    return out

def discover(off=()):
    """Instances of the built-in scrapers that are switched on (ids in `off` are skipped)."""
    return [cls() for sid,cls in builtin() if sid not in off]

def search(query, providers=None, timeout=12, progress=None):
    providers=discover() if providers is None else providers
    if not providers: return [], 0
    pool=ThreadPoolExecutor(max_workers=min(4,len(providers)))
    futures=[pool.submit(p.search,query) for p in providers]
    deadline=monotonic()+timeout
    pending=set(futures); done=set()
    while pending and monotonic()<deadline:
        completed,pending=wait(pending,timeout=min(.2,max(0,deadline-monotonic())))
        done.update(completed)
        if progress and not progress(len(done),len(futures)): break
    results=[]; failed=len(pending); seen=set()
    for f in futures:
        if f not in done: continue
        try:
            for item in f.result():
                if isinstance(item,Source) and item.valid() and item.stream_url not in seen:
                    seen.add(item.stream_url); results.append(item)
        except Exception:
            failed+=1
    for f in pending: f.cancel()
    pool.shutdown(wait=False)
    return results,failed
