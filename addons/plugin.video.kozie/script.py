"""Kozie Playback script actions.

    RunScript(plugin.video.kozie)                 the Media & services menu
    RunScript(plugin.video.kozie,<action>)        one action from ACTIONS below
    RunScript(plugin.video.kozie,toggle_scraper,key=builtin:archive_org)

Used by the Kozie Settings screen in Kozie Helper. Anything not listed does nothing."""
import sys
import xbmc, xbmcgui
from urllib.parse import urlencode

ACTIONS = ('title', 'welcome', 'manage', 'status', 'scrapers', 'toggle_scraper', 'premiumize',
           'realdebrid', 'auto', 'quality')


def _params(argv):
    action = argv[0].strip().lower() if argv else 'manage'
    extra = {}
    for arg in argv[1:]:
        if '=' in arg:
            k, v = arg.split('=', 1)
            extra[k.strip().lower()] = v.strip()
    return action, extra


def play_title():
    def info(x): return xbmc.getInfoLabel('ListItem.' + x)
    kind = info('DBType'); title = info('Title'); show = info('TVShowTitle')
    if title and kind in ('movie', 'episode'):
        p = dict(action='play', title=title, year=info('Year'), kind=kind, show=show, season=info('Season'),
                 episode=info('Episode'), manual='1')
        xbmc.executebuiltin('PlayMedia(plugin://plugin.video.kozie/?' + urlencode(p) + ')')
    else:
        xbmcgui.Dialog().ok('Kozie', 'Select a movie or episode first.')


def main(argv):
    action, extra = _params(argv)
    try:
        if action not in ACTIONS:
            return
        from resources.lib import setup, scraper_admin
        if action == 'title': play_title()
        elif action == 'welcome': setup.welcome()
        elif action == 'manage': setup.manage()
        elif action == 'scrapers': scraper_admin.show()
        elif action == 'toggle_scraper': scraper_admin.toggle(extra.get('key', ''))
        elif action == 'premiumize': setup.premiumize_account()
        elif action == 'realdebrid': setup.realdebrid_account()
        elif action == 'auto': setup.toggle_auto()
        elif action == 'quality': setup.quality()
    finally:
        # Always re-publish, even after an error: Kozie Settings waits for the Ready flag.
        from resources.lib import status
        status.publish()


if __name__ == '__main__':
    main(sys.argv[1:])
