# Kozie source

Source for the Kozie Kodi skin and its helper. The `main` branch of this repository is the
built Kodi add-on repository served at https://ethicz.github.io/kozie-repo/.

- `addons/skin.streamline` - Kozie 2, written from scratch (GPL-2.0-or-later). Kozie 1.x was a fork of Arctic Fuse 3 by jurialmunkey; none of that code remains (`next/tests/test_originality.py`).
- `addons/script.streamline.helper` - Kozie Helper (GPL-2.0-or-later): setup wizard, settings, rows, subtitles.
- `addons/script.kozie.backup` - Kozie Backup (GPL-2.0-or-later): save and restore a Kozie setup.
- `next/` - Kozie 2's design notes (PLAN.md, screens/), tools that draw its images and rows, and its structure tests.
- `addons/repository.kozie` - the repository add-on.
- `tools/streamline/make_repo.py` - builds the repository site: `python3 tools/streamline/make_repo.py /path/to/main-checkout`
- Tests: `python3 -m unittest discover -s tests/streamline`, `-s tests/backup`, `-s next/tests`
