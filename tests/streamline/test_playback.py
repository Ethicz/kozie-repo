# -*- coding: utf-8 -*-
"""Kozie Playback (plugin.video.kozie) and its Kozie Helper glue: pairing, safe redirects, cloud
matching, add-on code approval, player registration, player pack ownership, backups, picker."""
import hashlib
import importlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
PLAYBACK = os.path.join(ROOT, "addons", "plugin.video.kozie")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()
for _name in ("WindowXMLDialog", "ControlList"):  # another test file may have installed older stubs
    if not hasattr(sys.modules["xbmcgui"], _name):
        setattr(sys.modules["xbmcgui"], _name, getattr(kodistubs, _name, object))

from resources.lib import players, playerpack, suite  # noqa: E402  (Kozie Helper)

# Kozie Playback's resources/lib under its own package name (Kozie Helper owns "resources").
PKG = "kozie_playback_lib"
if PKG not in sys.modules:
    _lib = os.path.join(PLAYBACK, "resources", "lib")
    _spec = importlib.util.spec_from_file_location(PKG, os.path.join(_lib, "__init__.py"),
                                                   submodule_search_locations=[_lib])
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[PKG] = _mod
    _spec.loader.exec_module(_mod)
pairing = importlib.import_module(PKG + ".pairing")
net = importlib.import_module(PKG + ".net")
premiumize = importlib.import_module(PKG + ".premiumize")
extensions = importlib.import_module(PKG + ".extensions")
torrent = importlib.import_module(PKG + ".torrent")
selector = importlib.import_module(PKG + ".selector")
base = importlib.import_module(PKG + ".base_scraper")
Query, Source = base.Query, base.Source


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.waits = []

    def __call__(self):
        return self.now

    def wait(self, seconds):
        self.waits.append(seconds)
        self.now += seconds
        return True


class PairingPollTests(unittest.TestCase):
    def poll(self, replies, device=None):
        clock, sent = FakeClock(), []
        replies = list(replies)
        real = pairing.post
        pairing.post = lambda fields: (sent.append(fields), replies.pop(0) if replies else {"error": "authorization_pending"})[1]
        try:
            out = pairing.poll("client-1", device or {"device_code": "dev-1", "interval": 5, "expires_in": 600},
                               clock.wait, clock=clock)
        finally:
            pairing.post = real
        return out, clock.waits, sent

    def test_pending_then_success_returns_token(self):
        out, waits, sent = self.poll([{"error": "authorization_pending"}, {"access_token": "tok-123"}])
        self.assertEqual(out, "tok-123")
        self.assertEqual(waits, [5, 5])
        self.assertEqual(sent[0], {"grant_type": "device_code", "code": "dev-1", "client_id": "client-1"})

    def test_slow_down_backs_off(self):
        out, waits, _ = self.poll([{"error": "slow_down"}, {"error": "authorization_pending"}, {"access_token": "t"}])
        self.assertEqual(out, "t")
        self.assertEqual(waits, [5, 10, 10])

    def test_expiry_stops_polling(self):
        out, waits, sent = self.poll([], {"device_code": "d", "interval": 5, "expires_in": 20})
        self.assertIsNone(out)
        self.assertEqual(len(sent), 3)
        self.assertLessEqual(sum(waits), 20)

    def test_interval_and_lifetime_are_clamped(self):
        out, waits, sent = self.poll([], {"device_code": "d", "interval": 0, "expires_in": 10 ** 9})
        self.assertIsNone(out)
        self.assertTrue(all(w >= 5 for w in waits))
        self.assertLessEqual(sum(waits), 900)

    def test_other_error_or_cancel_returns_none(self):
        self.assertIsNone(self.poll([{"error": "access_denied"}])[0])
        real = pairing.post
        pairing.post = lambda fields: self.fail("polled after cancel")
        try:
            self.assertIsNone(pairing.poll("c", {"device_code": "d"}, lambda s: False))
        finally:
            pairing.post = real


class SafeRedirectTests(unittest.TestCase):
    def redirect(self, url, newurl, headers=None, data=None):
        req = urllib.request.Request(url, headers=headers or {}, data=data)
        return net.SafeRedirect().redirect_request(req, None, 302, "Found", {}, newurl)

    def test_refuses_cross_host_redirect_with_authorization(self):
        with self.assertRaises(ValueError):
            self.redirect("https://www.premiumize.me/api/folder/list", "https://evil.example.net/steal",
                          {"Authorization": "Bearer secret"})

    def test_refuses_cross_host_post_and_plain_http(self):
        with self.assertRaises(ValueError):
            self.redirect("https://www.premiumize.me/token", "https://evil.example.net/", data=b"x=1")
        with self.assertRaises(ValueError):
            self.redirect("https://www.premiumize.me/api/x", "http://www.premiumize.me/api/x",
                          {"Authorization": "Bearer secret"})

    def test_allows_same_host_https(self):
        new = self.redirect("https://www.premiumize.me/api/a", "https://www.premiumize.me/api/b",
                            {"Authorization": "Bearer secret"})
        self.assertEqual(new.full_url, "https://www.premiumize.me/api/b")


class PremiumizeMatchTests(unittest.TestCase):
    def test_movies(self):
        q = Query("The Matrix", "1999")
        self.assertTrue(premiumize.matches("The.Matrix.1999.1080p.BluRay.x264.mkv", q))
        self.assertTrue(premiumize.matches("The Matrix.mkv", q))
        self.assertFalse(premiumize.matches("The Matrix Reloaded 2003.mkv", q))
        self.assertFalse(premiumize.matches("The.Matrix.1999.Directors.Commentary.mkv", q))
        self.assertFalse(premiumize.matches("anything.mkv", Query("")))

    def test_episodes(self):
        q = Query("Pilot", kind="episode", show="Breaking Bad", season="1", episode="2")
        self.assertTrue(premiumize.matches("Breaking.Bad.S01E02.720p.mkv", q))
        self.assertFalse(premiumize.matches("Breaking.Bad.S01E03.720p.mkv", q))
        self.assertFalse(premiumize.matches("Better.Call.Saul.S01E02.mkv", q))
        self.assertFalse(premiumize.matches("Breaking.Bad.S01E02.mkv",
                                            Query("Pilot", kind="episode", show="Breaking Bad", season="x", episode="2")))


class SelectorTextTests(unittest.TestCase):
    def test_badge(self):
        self.assertEqual(selector.badge("2160p"), ("4K", "4k"))
        self.assertEqual(selector.badge("1080p"), ("1080p", "hd"))
        self.assertEqual(selector.badge("480p"), ("SD", "sd"))
        self.assertEqual(selector.badge(""), ("Original", "sd"))

    def test_size_text(self):
        self.assertEqual(selector.size_text(0), "")
        self.assertEqual(selector.size_text(14100000000), "14.1 GB")
        self.assertEqual(selector.size_text(950000000), "950 MB")


PROVIDER_CODE = """
import os
open(os.path.join(os.path.dirname(__file__), 'ran.marker'), 'a').write('x')
def search(query, service):
    return [{'title': query['title'], 'stream_url': 'https://cdn.example.com/a.mkv', 'source': 'Test',
             'rights': 'Authorized test media'}]
"""


class ExtensionApprovalTests(unittest.TestCase):
    AID = "plugin.video.kozietestprovider"

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "addon")
        self.profile = os.path.join(self.tmp, "profile")
        os.makedirs(self.root)
        os.makedirs(self.profile)
        self.write("kozie-provider.json", json.dumps({"api": 1, "addon_id": self.AID, "entry": "kozie_provider.py",
                                                       "services": ["premiumize"]}))
        self.write("kozie_provider.py", PROVIDER_CODE)
        kodistubs.Addon.INFO[self.AID] = {"path": self.root, "version": "1.0.0", "name": "[B]Test[/B] Provider"}
        kodistubs.Addon.INFO["plugin.video.kozie"] = {"profile": self.profile}
        kodistubs.CONDITIONS["System.AddonIsEnabled(%s)" % self.AID] = True
        self.asked = []

    def tearDown(self):
        kodistubs.Addon.INFO.pop(self.AID, None)
        kodistubs.Addon.INFO.pop("plugin.video.kozie", None)
        kodistubs.CONDITIONS.pop("System.AddonIsEnabled(%s)" % self.AID, None)
        for kind in ("provider", "torrent"):
            sys.modules.pop("_kozie_%s_%s" % (kind, self.AID.replace(".", "_")), None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as f:
            f.write(text)

    def prompt(self, answer):
        def ask(kind, aid, changed):
            self.asked.append((kind, aid, changed))
            return answer
        return ask

    def ran(self):
        return os.path.exists(os.path.join(self.root, "ran.marker"))

    def search(self):
        return extensions.External(self.AID, "premiumize").search(Query("Night of the Living Dead"))

    def test_new_addon_asks_then_runs(self):
        self.assertTrue(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True)))
        self.assertEqual(self.asked, [("provider", self.AID, False)])
        self.assertFalse(self.ran())  # checking and approving never runs the add-on
        stored = json.load(open(os.path.join(self.profile, extensions.APPROVALS)))
        rec = stored["approved"]["provider:" + self.AID]
        self.assertEqual(rec["version"], "1.0.0")
        code = open(os.path.join(self.root, "kozie_provider.py"), "rb").read()
        self.assertEqual(rec["entry_sha256"], hashlib.sha256(code).hexdigest())
        self.assertEqual(len(self.search()), 1)
        self.assertTrue(self.ran())
        self.assertEqual([n for n in os.listdir(self.profile) if n.endswith(".tmp")], [])

    def test_same_version_and_hash_runs_without_asking(self):
        extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True))
        self.asked.clear()
        self.assertTrue(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(False)))
        self.assertTrue(extensions.permit("provider", self.AID, ui=False))
        self.assertEqual(self.asked, [])

    def test_changed_code_asks_again_and_no_skips(self):
        extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True))
        self.asked.clear()
        self.write("kozie_provider.py", PROVIDER_CODE + "\n# changed\n")
        self.assertFalse(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(False)))
        self.assertEqual(self.asked, [("provider", self.AID, True)])
        self.assertEqual(self.search(), [])  # not run, even from a worker thread
        self.assertFalse(self.ran())
        self.asked.clear()
        self.assertTrue(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True)))
        self.assertEqual(len(self.search()), 1)

    def test_changed_version_or_manifest_asks_again(self):
        extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True))
        kodistubs.Addon.INFO[self.AID]["version"] = "1.0.1"
        self.assertFalse(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(False)))
        kodistubs.Addon.INFO[self.AID]["version"] = "1.0.0"
        self.assertTrue(extensions.permit("provider", self.AID, ui=False))
        self.write("kozie-provider.json", json.dumps({"api": 1, "addon_id": self.AID, "entry": "kozie_provider.py",
                                                       "services": ["premiumize", "torbox"]}))
        self.assertFalse(extensions.permit("provider", self.AID, ui=False))

    def test_no_leaves_it_unapproved(self):
        self.assertFalse(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(False)))
        self.assertEqual(extensions.load_approvals(), {})
        self.assertEqual(self.search(), [])
        self.assertFalse(self.ran())

    def test_no_ui_skips_without_asking(self):
        self.assertFalse(extensions.permit("provider", self.AID, ui=False, prompt=self.prompt(True)))
        self.assertEqual(self.asked, [])
        self.assertFalse(self.ran())

    def test_disabled_or_invalid_addon_never_asks(self):
        kodistubs.CONDITIONS["System.AddonIsEnabled(%s)" % self.AID] = False
        self.assertFalse(extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True)))
        self.assertFalse(extensions.permit("provider", "bad id;rm", ui=True, prompt=self.prompt(True)))
        self.assertEqual(self.asked, [])

    def test_corrupt_approvals_fail_closed(self):
        extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True))
        path = os.path.join(self.profile, extensions.APPROVALS)
        data = json.load(open(path))
        data["approved"]["provider:" + self.AID]["entry_sha256"] = "not-a-hash"
        json.dump(data, open(path, "w"))
        self.assertEqual(extensions.load_approvals(), {})
        open(path, "w").write("{not json")
        self.assertFalse(extensions.permit("provider", self.AID, ui=False))
        self.assertEqual(self.search(), [])

    def test_revoke_and_clear(self):
        extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True))
        extensions.revoke("provider", self.AID)
        self.assertFalse(extensions.permit("provider", self.AID, ui=False))
        extensions.permit("provider", self.AID, ui=True, prompt=self.prompt(True))
        extensions.clear()
        self.assertFalse(os.path.exists(os.path.join(self.profile, extensions.APPROVALS)))

    def test_default_question_is_plain_and_names_the_addon(self):
        xbmcgui = extensions.xbmcgui  # the module extensions uses
        seen = []
        fake = type("D", (), {"yesno": lambda self, heading, text: seen.append(text) or False})
        real = xbmcgui.Dialog
        xbmcgui.Dialog = fake
        try:
            self.assertFalse(extensions.permit("provider", self.AID, ui=True))
        finally:
            xbmcgui.Dialog = real
        self.assertIn("Test Provider (%s)" % self.AID, seen[0])
        self.assertIn("new to Kozie", seen[0])
        self.assertIn("not sandboxed", seen[0])
        self.assertIn("full access", seen[0])

    def test_torrent_engine_needs_approval(self):
        self.write("kozie-torrent.json", json.dumps({"api": 1, "addon_id": self.AID, "entry": "kozie_torrent.py"}))
        self.write("kozie_torrent.py", "import os\nopen(os.path.join(os.path.dirname(__file__),'ran.marker'),'a')\n"
                                       "def resolve_magnet(m):\n    return 'http://127.0.0.1:65220/play'\n")
        magnet = Source("Film", "magnet:?xt=urn:btih:" + "a" * 40, "Test", rights="Authorized")
        with self.assertRaises(extensions.NotApproved):
            torrent.resolve(self.AID, magnet)  # no UI: skipped, not asked
        self.assertFalse(self.ran())
        self.assertTrue(extensions.permit("torrent", self.AID, ui=True, prompt=self.prompt(True)))
        self.assertEqual(torrent.resolve(self.AID, magnet).stream_url, "http://127.0.0.1:65220/play")
        self.assertFalse(extensions.permit("provider", self.AID, ui=False))  # approvals are per kind


class PlayersRegisterTests(unittest.TestCase):
    COND = "System.AddonIsEnabled(plugin.video.kozie)"

    def setUp(self):
        xbmcvfs = players.xbmcvfs  # the module players uses (another test file may reinstall stubs)
        self.tmp = tempfile.mkdtemp()
        self.folder = os.path.join(self.tmp, "players")
        self.bundled = open(os.path.join(HELPER, "resources", players.NAME), "rb").read()
        self.real_translate, self.real_bundled = xbmcvfs.translatePath, players._bundled
        xbmcvfs.translatePath = lambda p: self.folder if p == players.FOLDER else self.real_translate(p)
        players._bundled = lambda: self.bundled
        kodistubs.CONDITIONS[self.COND] = True
        self.target = os.path.join(self.folder, players.NAME)

    def tearDown(self):
        xbmcvfs = players.xbmcvfs
        xbmcvfs.translatePath, players._bundled = self.real_translate, self.real_bundled
        kodistubs.CONDITIONS.pop(self.COND, None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_installs_when_missing_and_alias_kept(self):
        self.assertIs(players.cleanup, players.register)
        self.assertEqual(players.register(), 1)
        self.assertEqual(open(self.target, "rb").read(), self.bundled)
        self.assertEqual(players.register(), 0)
        self.assertEqual(os.listdir(self.folder), [players.NAME])  # no temp files left

    def test_updates_only_a_known_earlier_kozie_copy(self):
        os.makedirs(self.folder)
        old = self.bundled  # the first shipped version is in KNOWN
        self.assertIn(hashlib.sha256(old).hexdigest(), players.KNOWN)
        open(self.target, "wb").write(old)
        self.bundled = b'{"name": "Kozie Playback", "plugin": "plugin.video.kozie", "v": 2}'
        self.assertEqual(players.register(), 1)
        self.assertEqual(open(self.target, "rb").read(), self.bundled)

    def test_never_overwrites_user_edited_file(self):
        os.makedirs(self.folder)
        edited = self.bundled.replace(b'"priority": 100', b'"priority": 1')
        self.assertNotEqual(edited, self.bundled)
        open(self.target, "wb").write(edited)
        self.assertEqual(players.register(), 0)
        self.assertEqual(open(self.target, "rb").read(), edited)

    def test_refuses_symlinks(self):
        os.makedirs(self.folder)
        elsewhere = os.path.join(self.tmp, "elsewhere.json")
        open(elsewhere, "wb").write(self.bundled.replace(b"100", b"7"))
        os.symlink(elsewhere, self.target)
        self.assertEqual(players.register(), 0)
        self.assertTrue(os.path.islink(self.target))
        self.assertIn(b"7", open(elsewhere, "rb").read())
        os.unlink(self.target)
        os.rmdir(self.folder)
        os.symlink(self.tmp, self.folder)
        with self.assertRaises(OSError):
            players.register()

    def test_skips_when_kozie_playback_missing(self):
        kodistubs.CONDITIONS[self.COND] = False
        self.assertEqual(players.register(), 0)
        self.assertFalse(os.path.exists(self.folder))


class PlayerPackReconcileTests(unittest.TestCase):
    def setUp(self):
        from pathlib import Path
        self.tmp = Path(tempfile.mkdtemp())
        self.dest = self.tmp / "players"
        self.ledger = self.tmp / "profile" / playerpack.STATE
        self.entries = {}
        for name in ("a.json", "b.json"):
            raw = json.dumps({"name": name, "plugin": "plugin.video.x"}).encode()
            self.entries[name] = (json.loads(raw), raw)

    def tearDown(self):
        shutil.rmtree(str(self.tmp), ignore_errors=True)

    def state(self):
        return playerpack.load_state(self.ledger)

    def test_installs_and_deletes_only_its_own(self):
        self.dest.mkdir(parents=True)
        (self.dest / "user.json").write_text("{}")
        playerpack.reconcile(self.entries, {"a.json"}, self.dest, self.ledger)
        self.assertEqual((self.dest / "a.json").read_bytes(), self.entries["a.json"][1])
        self.assertEqual(set(self.state()), {"a.json"})
        changed, removed, skipped = playerpack.reconcile(self.entries, set(), self.dest, self.ledger)
        self.assertEqual(removed, 1)
        self.assertFalse((self.dest / "a.json").exists())
        self.assertTrue((self.dest / "user.json").exists())
        self.assertEqual(self.state(), {})

    def test_keeps_user_edited_files(self):
        playerpack.reconcile(self.entries, {"a.json"}, self.dest, self.ledger)
        (self.dest / "a.json").write_text('{"edited": true}')
        playerpack.reconcile(self.entries, set(), self.dest, self.ledger)
        self.assertEqual((self.dest / "a.json").read_text(), '{"edited": true}')
        self.assertEqual(self.state(), {})  # no longer claimed
        playerpack.reconcile(self.entries, {"a.json"}, self.dest, self.ledger)
        self.assertEqual((self.dest / "a.json").read_text(), '{"edited": true}')  # never overwritten

    def test_refuses_symlinks(self):
        self.dest.mkdir(parents=True)
        outside = self.tmp / "outside.json"
        outside.write_text("mine")
        (self.dest / "b.json").symlink_to(outside)
        changed, removed, skipped = playerpack.reconcile(self.entries, {"b.json"}, self.dest, self.ledger)
        self.assertEqual(skipped, 1)
        self.assertTrue((self.dest / "b.json").is_symlink())
        self.assertEqual(outside.read_text(), "mine")
        self.assertEqual(self.state(), {})

    def test_retired_definitions_are_removed(self):
        playerpack.reconcile(self.entries, {"a.json", "b.json"}, self.dest, self.ledger)
        retired = {"a.json": self.entries["a.json"]}  # b.json withdrawn from the bundled pack
        playerpack.reconcile(retired, set(self.state()), self.dest, self.ledger)
        self.assertFalse((self.dest / "b.json").exists())
        self.assertEqual(set(self.state()), {"a.json"})

    def test_bundled_pack_is_clean(self):
        root = os.path.join(HELPER, "resources", "playerpack")
        for name in os.listdir(root):
            if not name.endswith(".json"):
                continue
            text = open(os.path.join(root, name), encoding="utf-8").read()
            obj = json.loads(text)
            self.assertNotIn("api_key", text, name)
            self.assertNotIn("=http://", text, name)
            # Every add-on a definition launches is the add-on it checks for (TMDb Helper's "plugin").
            launched = set(re.findall(r"plugin://([^/?\"]+)", text))
            self.assertLessEqual(launched, {obj["plugin"]}, name)


class SuiteBackupTests(unittest.TestCase):
    def test_validate_backup(self):
        good = {"schema": 1, "playback": {"auto": True, "quality": "Up to 720p", "token": "x", "archive": "yes"}}
        self.assertEqual(suite.validate_backup(good), {"auto": True, "quality": "Up to 720p"})
        for bad in ([], None, {"schema": 2, "playback": {}}, {"schema": True, "playback": {}},
                    {"schema": "1", "playback": {}}, {"schema": 1}, {"schema": 1, "playback": []}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                suite.validate_backup(bad)

    def test_no_assert_used_for_validation(self):
        text = open(os.path.join(HELPER, "resources", "lib", "suite.py"), encoding="utf-8").read()
        self.assertNotIn("assert ", text)
        self.assertNotIn("InstallFromZip", text)

    def test_restore_rejects_invalid_file(self):
        from pathlib import Path
        tmp = Path(tempfile.mkdtemp())
        backup = tmp / "kozie-preferences.json"
        backup.write_text(json.dumps({"schema": 9, "playback": {"auto": True}}))
        said = []
        fake = type("D", (), {"browse": lambda self, *a: str(backup), "yesno": lambda self, *a, **k: True,
                              "ok": lambda self, h, m: said.append(m), "notification": lambda self, *a: said.append("restored")})
        real_d, real_profile = suite.D, suite.profile
        suite.D, suite.profile = fake(), lambda aid: tmp
        try:
            suite.restore()
            self.assertEqual(said, ["Invalid or inaccessible backup."])
            self.assertFalse((tmp / "config.json").exists())
            backup.write_text(json.dumps({"schema": 1, "playback": {"auto": True}}))
            said.clear()
            suite.restore()
            self.assertEqual(said, ["restored"])
            self.assertEqual(json.loads((tmp / "config.json").read_text()), {"auto": True})
        finally:
            suite.D, suite.profile = real_d, real_profile
            shutil.rmtree(str(tmp), ignore_errors=True)


class DisconnectWordingTests(unittest.TestCase):
    def test_disconnect_explains_how_to_revoke(self):
        setup = importlib.import_module(PKG + ".setup")
        self.assertIn("premiumize.me", setup.REVOKE_PREMIUMIZE)
        self.assertIn("still works", setup.REVOKE_PREMIUMIZE)
        self.assertIn("real-debrid.com", setup.REVOKE_REALDEBRID)
        self.assertIn("reset your API token", setup.REVOKE_REALDEBRID)


if __name__ == "__main__":
    unittest.main()
