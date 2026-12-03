# Kozie Repository

Kodi add-on repository for **Kozie** (a streaming-style, touch-friendly Kodi skin), **Kozie Helper**, and **Kozie Playback**.

Served by GitHub Pages at https://ethicz.github.io/kozie-repo/

## Install in Kodi
1. Settings > System > Add-ons: turn on **Unknown sources**, and set **Update official add-ons from** to **Any repositories**.
2. Settings > File manager > **Add source**: `https://ethicz.github.io/kozie-repo/`, name it `kozie`.
3. Settings > Add-ons > **Install from zip file** > kozie > `repository.kozie-1.3.0.zip`.
4. **Install from repository** > Kozie Repository > Look and feel > Skin > **Kozie** > Install.

Kozie needs Kodi 21 (Omega) or newer. Updates install automatically. Only the current version of each add-on is published.

## Current release

Kozie Skin 1.5.0, Kozie Helper 1.5.0, Kozie Playback 0.3.1, and repository 1.3.0. Premiumize device pairing includes the public Kozie application ID. Cloud authorization is optional; live Kodi playback and device pairing still require runtime validation.

Built by `tools/streamline/make_repo.py` on the `source` branch and published to `main` through GitHub Actions.
