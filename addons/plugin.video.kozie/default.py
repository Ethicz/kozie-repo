import sys
from urllib.parse import parse_qs,urlencode
import xbmc, xbmcgui, xbmcplugin
from resources.lib import config, premiumize, selector, debrid, torrent
from resources.lib.base_scraper import Query
from resources.lib.scraper_manager import search,discover
from resources.lib.scrapers.archive_org import Scraper
from resources.lib import extensions
from resources.lib.extensions import External
HANDLE=int(sys.argv[1]); BASE=sys.argv[0]; D=xbmcgui.Dialog()
def url(**kw): return BASE+'?'+urlencode(kw)
def add(label,folder,**kw):
    li=xbmcgui.ListItem(label=label)
    if not folder: li.setProperty('IsPlayable','true')
    xbmcplugin.addDirectoryItem(HANDLE,url(**kw),li,folder)
def end(ok=True): xbmcplugin.endOfDirectory(HANDLE,succeeded=ok,cacheToDisc=False)
def fail(): xbmcplugin.setResolvedUrl(HANDLE,False,xbmcgui.ListItem())
def play(s,q=None):
    if not s.valid(): return fail()
    if s.stream_url.startswith('magnet:'):
        engine=config.load().get('torrent_engine','')
        if not engine or not D.yesno('Kozie • Peer-to-peer playback','Only play authorized media. The engine may upload data to peers and expose your IP address. Continue?'): return fail()
        try: s=torrent.resolve(engine,s,ui=True)
        except extensions.NotApproved: return fail()
        except Exception: D.ok('Kozie','Torrent engine could not resolve this source.'); return fail()
    li=xbmcgui.ListItem(label=q.title if q and q.title else s.title,path=s.stream_url)
    if s.poster: li.setArt({'poster':s.poster,'thumb':s.poster})
    tag=li.getVideoInfoTag(); tag.setTitle(q.title if q and q.title else s.title)
    if s.duration: tag.setDuration(s.duration)
    if q:
        tag.setMediaType(q.kind if q.kind in ('movie','episode') else 'video')
        if q.year.isdigit(): tag.setYear(int(q.year))
        if q.tmdb.isdigit(): tag.setUniqueIDs({'tmdb':q.tmdb},'tmdb')
        if q.kind=='episode':
            tag.setTvShowTitle(q.show)
            if q.season.isdigit(): tag.setSeason(int(q.season))
            if q.episode.isdigit(): tag.setEpisode(int(q.episode))
    xbmcplugin.setResolvedUrl(HANDLE,True,li)
def rank(s):
    q=s.quality.lower(); return 4 if ('2160' in q or '4k' in q) else 3 if '1080' in q else 2 if '720' in q else 1 if '480' in q else 0

def main():
    p={k:v[0] for k,v in parse_qs(sys.argv[2].lstrip('?')).items() if v}; a=p.get('action','home'); cfg=config.load()
    if a=='home':
        add('Search media',False,action='search')
        if cfg['premiumize'] and config.token(): add('My Cloud • Premiumize',True,action='cloud')
        if cfg['realdebrid'] and config.rd_token(): add('My Downloads • Real-Debrid',True,action='rd')
        li=xbmcgui.ListItem(label='Manage media & services'); li.addContextMenuItems([('Open settings','RunScript(plugin.video.kozie,manage)')]); xbmcplugin.addDirectoryItem(HANDLE,url(action='manage'),li,True)
        return end()
    if a=='manage':
        from resources.lib.setup import manage
        manage(); return end(False)
    if a in ('rd','rdplay'):
        if not cfg['realdebrid'] or not config.rd_token(): return end(False) if a=='rd' else fail()
        try:
            items=debrid.downloads(config.rd_token())
            if a=='rd':
                for i,s in enumerate(items): add(s.title,False,action='rdplay',name=s.title,index=i)
                return end()
            idx=int(p['index']); s=items[idx]
            if idx<0 or s.title!=p.get('name') or sum(x.title==s.title for x in items)!=1: return fail()
            return play(s)
        except Exception: D.ok('Kozie','Could not retrieve account downloads.'); return end(False) if a=='rd' else fail()
    if a in ('cloud','cloudplay'):
        if not cfg['premiumize'] or not config.token(): return end(False) if a=='cloud' else fail()
        try:
            if a=='cloud':
                for e in premiumize.listing(config.token(),p.get('id','')):
                    if e.get('type')=='folder': add(e['name'],True,action='cloud',id=e['id'])
                    elif premiumize.is_video(e): add(e['name'],False,action='cloudplay',id=e['id'])
                return end()
            return play(premiumize.source(premiumize.request(config.token(),'item/details',id=p['id'])))
        except Exception:
            D.ok('Kozie','Could not retrieve your cloud media. Check the connected account.'); return end(False) if a=='cloud' else fail()
    if a not in ('search','play'): return fail()
    title=p.get('title','').strip() or (D.input('Search your media').strip() if a=='search' else '')
    if not title: return fail()
    q=Query(title,p.get('year',''),p.get('kind','movie'),p.get('show',''),p.get('season',''),p.get('episode',''),p.get('tmdb',''))
    providers=[]
    if cfg['archive']: providers.extend(discover(off=[x for x in cfg.get('builtin_off',[]) if isinstance(x,str)]))
    if cfg['premiumize'] and config.token(): providers.append(premiumize.Premiumize(config.token()))
    if cfg['realdebrid'] and config.rd_token(): providers.append(debrid.RealDebrid(config.rd_token()))
    for e in cfg['extensions']:
        # Another add-on's code runs only if this exact version is approved; new or changed code asks first.
        aid=e.get('id','') if isinstance(e,dict) else ''
        if extensions.permit('provider',aid,ui=True): providers.append(External(aid,str(e.get('service',''))))
    progress=xbmcgui.DialogProgress(); progress.create('Kozie','Looking for available media…')
    def update(done,total):
        progress.update(int(100*done/max(1,total)),"Checking media providers (%d/%d)"%(done,total)); return not progress.iscanceled()
    try: sources,failed=search(q,providers,timeout=12,progress=update)
    finally: canceled=progress.iscanceled(); progress.close()
    if canceled: return fail()
    if failed: D.notification('Kozie','Some providers did not respond or failed.')
    if not sources: D.ok('Kozie','No matching playable sources found. You can browse My Cloud directly or choose another player.'); return fail()
    sources=[s for s in sources if not s.stream_url.startswith('magnet:') or cfg.get('torrent_engine')]
    if not sources: D.ok('Kozie','No enabled playback engine for the available sources.'); return fail()
    from resources.lib.preferences import order
    sources=order(sources,cfg,rank)
    idx=0 if cfg['auto'] and p.get('manual')!='1' and not sources[0].stream_url.startswith('magnet:') else selector.choose(title,sources)
    if not 0<=idx<len(sources): return fail()
    return play(sources[idx],q)
if __name__=='__main__':
    try: main()
    except Exception:
        xbmc.log('Kozie Playback: request failed (details omitted)',xbmc.LOGWARNING)
        try:
            action=parse_qs(sys.argv[2].lstrip('?')).get('action',['home'])[0]
            end(False) if action in ('home','cloud','rd','manage') else fail()
        except Exception: pass
