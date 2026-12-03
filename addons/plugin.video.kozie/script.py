import sys
import xbmc, xbmcgui
from urllib.parse import urlencode
from resources.lib.setup import manage,welcome
if len(sys.argv)>1 and sys.argv[1]=='title':
    def info(x): return xbmc.getInfoLabel('ListItem.'+x)
    kind=info('DBType'); title=info('Title'); show=info('TVShowTitle')
    if title and kind in ('movie','episode'):
        p=dict(action='play',title=title,year=info('Year'),kind=kind,show=show,season=info('Season'),episode=info('Episode'),manual='1')
        xbmc.executebuiltin('PlayMedia(plugin://plugin.video.kozie/?'+urlencode(p)+')')
    else: xbmcgui.Dialog().ok('Kozie','Select a movie or episode first.')
elif len(sys.argv)>1 and sys.argv[1]=='welcome': welcome()
else: manage()
