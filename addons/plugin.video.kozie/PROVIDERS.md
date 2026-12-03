# Writing a scraper for Kozie Playback

Kozie Playback searches every scraper the viewer has switched On under **Kozie Settings > Scrapers**.
A scraper can be built in, or shipped as its own Kodi add-on.

Kozie is for media the viewer has the right to watch: public-domain collections, Creative Commons
releases, and the viewer's own cloud accounts. Every result must say what gives the right to play it
(the `rights` field below), or Kozie drops it.

## Option 1: a separate Kodi add-on (recommended)

Add two files to the root of your add-on, next to `addon.xml`.

### `kozie-provider.json`

```json
{
  "api": 1,
  "addon_id": "plugin.video.example",
  "entry": "kozie_provider.py",
  "services": []
}
```

- `addon_id` must match your add-on's id.
- `entry` must be `kozie_provider.py`.
- `services` is usually empty. If your scraper reads the viewer's own account at one of these
  services, list it so Kozie can ask which one to use: `premiumize`, `real-debrid`, `torbox`,
  `alldebrid`, `offcloud`, `easynews`.

### `kozie_provider.py`

```python
def search(query, service):
    """query: dict with title, year, kind ('movie' or 'episode'), show, season, episode, tmdb.
    service: the service the viewer picked, or ''. Return a list of dicts."""
    return [{
        "title": "Night of the Living Dead (1968)",
        "stream_url": "https://example.org/files/notld.mp4",
        "source": "Example Archive",
        "rights": "Public domain (no copyright notice, 1968)",
        "quality": "1080p",
        "size": 1400000000,
    }]
```

Fields Kozie reads: `title`, `stream_url`, `source`, `rights` (all required), and optionally
`quality`, `size` (bytes), `duration` (seconds), `poster`, `hdr`, `audio`, `codec`.

Rules Kozie enforces:
- `stream_url` must be `https://` or `http://` with no user name or password in it.
- At most 50 results per search are kept. A search that takes longer than 12 seconds is skipped.
- Your code runs with the full access every Kodi add-on has, so Kozie asks the viewer before it runs
  your scraper the first time, and again after every update (it checks your version and the SHA-256
  of both files). Kozie never passes its own account keys to your code.

The viewer then opens **Kozie Settings > Scrapers > Look for new scrapers** and switches yours On.

## Option 2: built into Kozie Playback

For scrapers maintained with Kozie itself. Add a file to `resources/lib/scrapers/`:

```python
from ..base_scraper import BaseScraper, Source

class Scraper(BaseScraper):
    NAME = 'Example Archive'
    ABOUT = 'Public-domain films from example.org.'

    def search(self, query):   # query is a Query object (title, year, kind, ...)
        return [Source(title='...', stream_url='https://...', source='Example Archive',
                       rights='Public domain', quality='1080p')]
```

It shows up in Scrapers automatically, switched On. `resources/lib/scrapers/archive_org.py` is a
complete example.
