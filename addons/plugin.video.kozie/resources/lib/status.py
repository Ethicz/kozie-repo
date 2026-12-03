"""Non-secret status for the Kozie Settings screen (Kozie Helper).

Kozie Helper never reads Kozie Playback's keys or tokens. Instead Kozie Playback publishes plain
yes/no states and names on Kodi's Home window, and Kozie Helper reads only those:

  Kozie.Playback.Ready        "1" once published (tells Helper this version supports it)
  Kozie.Playback.Premiumize   "1" when a Premiumize key is saved and switched on, else ""
  Kozie.Playback.RealDebrid   "1" when a Real-Debrid token is saved and switched on, else ""
  Kozie.Playback.Auto         "1" when automatic playback is on, else ""
  Kozie.Playback.Quality      the preferred quality label
  Kozie.Playback.Scrapers     summary, for example "2 of 3 on"
  Kozie.Playback.ScraperList  JSON list of {key, name, about, on} for each scraper (names only)

Only booleans and labels are written. Never the key, the token, or anything derived from them."""
import json
import xbmcgui
from . import config

PREFIX = 'Kozie.Playback.'


def values(cfg=None, scraper_rows=None):
    cfg = cfg or config.load()
    if scraper_rows is None:
        from . import scraper_admin
        try:
            scraper_rows = scraper_admin.rows(cfg)
        except Exception:
            scraper_rows = []
    from .scraper_admin import summary
    return {
        'Ready': '1',
        'Premiumize': '1' if (cfg.get('premiumize') and config.token()) else '',
        'RealDebrid': '1' if (cfg.get('realdebrid') and config.rd_token()) else '',
        'Auto': '1' if cfg.get('auto') else '',
        'Quality': str(cfg.get('quality') or 'Highest available')[:40],
        'Scrapers': summary(scraper_rows),
        'ScraperList': json.dumps([{'key': r['key'], 'name': r['name'], 'about': r['about'] or r['kind'],
                                    'on': bool(r['on'])} for r in scraper_rows[:50]]),
    }


def publish(cfg=None):
    try:
        home = xbmcgui.Window(10000)
        for k, v in values(cfg).items():
            home.setProperty(PREFIX + k, v)
    except Exception:
        pass
