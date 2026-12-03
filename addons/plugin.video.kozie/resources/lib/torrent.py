"""Explicitly approved installed torrent adapter. No bundled engine or public index."""
import os,json,importlib.util
import xbmc,xbmcaddon,xbmcvfs
from .extensions import ID
from .base_scraper import Source
def manifest(aid):
    if not ID.fullmatch(aid) or not xbmc.getCondVisibility('System.AddonIsEnabled(%s)'%aid): raise ValueError('Engine unavailable')
    root=xbmcvfs.translatePath(xbmcaddon.Addon(aid).getAddonInfo('path'))
    with open(os.path.join(root,'kozie-torrent.json'),encoding='utf8') as f: data=json.load(f)
    if data != {'api':1,'addon_id':aid,'entry':'kozie_torrent.py'}: raise ValueError('Unsupported engine')
    return root
def resolve(aid,source):
    if not source.valid() or not source.stream_url.startswith('magnet:'): raise ValueError('Invalid magnet')
    root=manifest(aid); spec=importlib.util.spec_from_file_location('_kozie_torrent_adapter',os.path.join(root,'kozie_torrent.py'))
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    url=module.resolve_magnet(source.stream_url)
    out=Source(source.title,url,source.source,source.poster,source.duration,source.rights,source.quality,source.size,source.hdr,source.audio,source.codec)
    if not out.valid() or not url.startswith(('http://','https://')): raise ValueError('Engine did not return an HTTP stream')
    return out
