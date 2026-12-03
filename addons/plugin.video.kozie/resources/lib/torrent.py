"""User-approved installed torrent adapter. No bundled engine or public index.
Its code runs only with a per-version/hash approval (see extensions.py)."""
import os
from .extensions import ID, NotApproved, inspect, load, permit
from .base_scraper import Source

def manifest(aid):
    """Validate an engine's manifest (reads files only, runs nothing). Returns its folder."""
    _,_,path,_=inspect('torrent',aid)
    return os.path.dirname(path)

def resolve(aid,source,ui=False):
    if not source.valid() or not source.stream_url.startswith('magnet:'): raise ValueError('Invalid magnet')
    if not permit('torrent',aid,ui=ui): raise NotApproved(aid)
    module,_=load('torrent',aid)
    url=module.resolve_magnet(source.stream_url)
    if not isinstance(url,str): raise ValueError('Engine did not return an HTTP stream')
    out=Source(source.title,url,source.source,source.poster,source.duration,source.rights,source.quality,source.size,source.hdr,source.audio,source.codec)
    if not out.valid() or not url.startswith(('http://','https://')): raise ValueError('Engine did not return an HTTP stream')
    return out
