# -*- coding: utf-8 -*-
"""Kozie 1.2 Team B: Home rows, hero and performance (the Shield "No Results" fix)."""
import json
import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
SC = os.path.join(SKIN, "shortcuts")
GEN = os.path.join(SC, "generator", "data")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcvfs" not in sys.modules:  # one stub set for the whole run (other test files hold references)
    kodistubs.install()

from resources.lib import traktlists  # noqa: E402

TMDBH = "plugin://plugin.video.themoviedb.helper/?"
RELOAD = "&reload=$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]&widget=true"


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def preset(name):
    return json.loads(read(SC, "presets", "kozie", "skinvariables-shortcut-%s.json" % name))


def include_block(text, name):
    start = text.index('<include name="%s">' % name)
    return text[start:text.index("</include>", start)]


class PresetTests(unittest.TestCase):
    """B1, B8: at most 10 rows, best first; Continue Watching (works without Trakt) on top."""

    def test_home_rows(self):
        home = preset("homewidgets")
        labels = [w["label"] for w in home]
        self.assertLessEqual(len(home), 10)
        self.assertEqual(labels[0], "Continue Watching")
        self.assertEqual(labels[1:4], ["Top 10 TV Shows Today", "Trending Now", "Top 10 Movies Today"])
        # 1.7: Home trimmed to 7 rows; Popular, Comedies and Family Movie Night live on the Movies/TV pages
        for want in ("Movie Genres", "New Episodes", "K-Dramas"):
            self.assertIn(want, labels)
        # Jimmy (Dec 3): genre tiles instead of In Cinemas, no upcoming movies
        self.assertFalse([w for w in home if "info=now_playing" in w["path"] or "info=upcoming" in w["path"]])
        self.assertEqual(len(set(labels)), len(labels))
        for w in home:
            self.assertTrue(w["path"].startswith(TMDBH), w)
            self.assertTrue(w["path"].endswith(RELOAD), w)
            self.assertNotIn("guid", w)  # skinvariables assigns them when it copies the preset
        sync = [w for w in home if "info=sync_" in w["path"]]
        self.assertEqual([w["label"] for w in sync], ["Continue Watching"])
        # same list address as Kozie Helper's own Continue Watching choice, so it is never added twice
        cw = traktlists.TMDBH + "?" + traktlists.BUILT_IN[0][1]
        self.assertEqual(traktlists._base(sync[0]["path"]), cw)

    def test_hub_rows(self):
        for hub in ("1101", "1102"):
            rows = preset(hub + "widgets")
            self.assertLessEqual(len(rows), 10, hub)
            self.assertTrue(rows[0]["label"].startswith("Top 10"), hub)
            self.assertEqual(rows[0].get("widget_style"), "Ranked")
            for w in rows:
                self.assertTrue(w["path"].startswith(TMDBH), w)  # no library rows that are empty for her

    def test_genre_rows_live_in_hubs(self):
        home = {w["label"] for w in preset("homewidgets")}
        movies = {w["label"] for w in preset("1101widgets")}
        tv = {w["label"] for w in preset("1102widgets")}
        for moved in ("Action & Adventure", "Documentaries", "Critically Acclaimed"):
            self.assertNotIn(moved, home)
            self.assertIn(moved, movies)
        self.assertNotIn("Crime TV Shows", home)
        self.assertIn("Crime TV Shows", tv)


class MigrationTests(unittest.TestCase):
    """B2: existing 1.1.x installs get the new preset once and keep their Trakt rows."""

    def setUp(self):
        self.start = json.loads(read(SC, "skinvariables-startup.json"))
        self.text = read(SC, "skinvariables-startup.json")

    def _blocks(self, node=None):
        node = self.start["actions"] if node is None else node
        if isinstance(node, dict):
            yield node
            yield from self._blocks(node.get("value"))
        elif isinstance(node, list):
            for x in node:
                yield from self._blocks(x)

    def _block(self, rule):
        found = [b for b in self._blocks() if rule in b.get("rules", [])]
        self.assertTrue(found, rule)
        return found

    def test_one_time_block(self):
        block = [b for b in self._block("!Skin.HasSetting(Kozie.Preset12)") if "Skin.HasSetting(DefaultConfig.InitDone)" in b["rules"]]
        self.assertEqual(len(block), 1)
        b = block[0]
        self.assertIn("String.IsEqual(Skin.String(SetupWizard.WidgetGroup),kozie)", b["rules"])
        v = b["value"]
        backup = "route=copy_menufolder=special://profile/addon_data/script.skinvariables/nodes/{SkinFolder}/&skin={SkinFolder}.kozie11&force=True"
        copy = "route=copy_menufolder=special://skin/shortcuts/presets/kozie/&skin={SkinFolder}&force=True"
        # route= runs inside skinvariables in order (synchronously); RunScript only starts after it
        self.assertEqual(v[0], backup)
        self.assertEqual(v[1], copy)
        self.assertTrue(any(x.startswith("Skin.SetString(Shortcuts.RebuildDateTime,") for x in v))
        self.assertEqual(v[-1], "RunScript(script.streamline.helper,action=traktlists_reapply)")
        self.assertNotIn("HomeSwitcher.Vertical", json.dumps(v))  # the side menu is left alone
        self.assertEqual(traktlists.BACKUP, "special://profile/addon_data/script.skinvariables/nodes/skin.streamline.kozie11/")
        for key in ("SkinFolder", "Date", "Time"):
            self.assertIn(key, self.start["infolabels"])

    def test_flag_set_for_everyone(self):
        flag = [b for b in self._block("!Skin.HasSetting(Kozie.Preset12)") if b["rules"] == ["!Skin.HasSetting(Kozie.Preset12)"]]
        self.assertEqual(flag[0]["value"], "Skin.SetBool(Kozie.Preset12)")
        first = [b for b in self._block("!Skin.HasSetting(DefaultConfig.InitDone)")][0]["value"]
        self.assertIn("Skin.SetBool(Kozie.Preset12)", first)  # new installs already have the 1.2 rows
        self.assertLess(first.index("Skin.SetBool(Kozie.Preset12)"), first.index("Skin.SetBool(DefaultConfig.InitDone)"))

    def test_migration_after_first_run_block(self):
        self.assertLess(self.text.index("!Skin.HasSetting(DefaultConfig.InitDone)"), self.text.index("action=traktlists_reapply"))


class RetryTileTests(unittest.TestCase):
    """B3: an empty TMDb row says what happened and what to press; OK reloads the rows."""

    def setUp(self):
        self.w = read(SKIN, "1080i", "Includes_Widgets.xml")

    def test_tile_text_and_flags(self):
        block = self.w[self.w.index('<include name="_Widget_NoResults">'):self.w.index('<include name="Widget_NoResults">')]
        self.assertIn("<label>Couldn't load. Press OK to try again</label>", block)
        self.assertIn('<property name="kozie_retry">true</property>', block)
        self.assertIn('<property name="kozie_placeholder">true</property>', block)
        self.assertIn("[$PARAM[retry]]", block)
        self.assertIn("!Container($PARAM[id]).IsUpdating", block)
        self.assertNotIn("$LOCALIZE[31046]", self.w)

    def test_loading_tile_always_present(self):
        block = self.w[self.w.index('<include name="Widget_NoResults">'):self.w.index("</includes>")]
        # the loading tile keeps waiting rows visible (Kodi stops updating hidden lists), so it must
        # not depend on Widgets.DisableNoResultsItem; only the retry tile does
        self.assertIn('<include content="_Widget_Placeholder_Loading">', block)
        self.assertIn('<include content="_Widget_NoResults" condition="!Skin.HasSetting(Widgets.DisableNoResultsItem)">', block)
        self.assertIn("kozie_loading", self.w[self.w.index('<include name="_Widget_Placeholder_Loading">'):])

    def test_onclick_first_and_guarded(self):
        root = ET.fromstring(self.w)
        inc = [i for i in root.findall("include") if i.get("name") == "Widget_Action_OnClick"][0]
        children = list(inc.find("definition"))
        self.assertEqual(children[0].tag, "onclick")
        self.assertEqual(children[0].get("condition"), "$EXP[Exp_Kozie_Retry_Focused]")
        self.assertEqual(children[0].text, "SetProperty(TMDbHelper.Widgets.Reload,$INFO[System.Time(hh:mm:ss)],Home)")
        for c in children[1:]:
            self.assertIn("!$EXP[Exp_Kozie_Placeholder_Focused]", ET.tostring(c, encoding="unicode"))
        exps = {e.get("name"): e.text for e in root.findall("expression")}
        self.assertEqual(exps["Exp_Kozie_Retry_Focused"], "String.IsEqual(ListItem.Property(kozie_retry),true)")
        sub = include_block(self.w, "Widget_Submenu_OnClick")
        self.assertEqual(sub.count("!$EXP[Exp_Kozie_Placeholder_Focused]"), 2)

    def test_spinner_and_splash_use_placeholder_flags(self):
        self.assertIn("ListItemAbsolute(0).Property(kozie_loading),true)]]</param>", self.w)
        splash = read(SC, "skinvariables-splash.json")
        self.assertNotIn("31046", splash)
        self.assertEqual(splash.count("Property(kozie_placeholder),true)"), 2)

    def test_which_rows_retry(self):
        setup = read(GEN, "setup", "widgets_row.xml")
        rules = ET.fromstring(setup)
        r = [x for x in rules.findall("rules") if x.get("name") == "widget_kozie_retry"][0]
        got = [(x.findtext("condition"), x.findtext("value")) for x in r.findall("rule")]
        self.assertEqual(got, [("{item_path}<<info=sync_", "False"),
                               ("{item_path}<<info=trakt_", "False"),  # an empty Trakt list is fine
                               ("{item_path}<<plugin://plugin.video.themoviedb.helper/", "True"),
                               ("True", "False")])


class AutoRetryTests(unittest.TestCase):
    """B4: one automatic retry about 25 s after the page opens, only if a row shows the retry tile."""

    def test_alarm(self):
        hubs = read(SKIN, "1080i", "Includes_Hubs.xml")
        block = include_block(hubs, "Hub_Kozie_AutoRetry")
        self.assertIn("<onload>CancelAlarm(KozieRowRetry,true)</onload>", block)
        self.assertIn("AlarmClock(KozieRowRetry,RunScript(script.skinvariables,run_executebuiltin=special://skin/shortcuts/builtins/skinvariables-kozie-retry.json,use_rules=True),00:25,silent)", block)
        self.assertIn("<onunload>CancelAlarm(KozieRowRetry,true)</onunload>", block)
        self.assertNotIn(",loop", block)
        onload = hubs[hubs.index('<include name="Hub_Onload">'):]
        self.assertIn("<include>Hub_Kozie_AutoRetry</include>", onload[:onload.index("</definition>")])

    def test_rules(self):
        meta = json.loads(read(SC, "builtins", "skinvariables-kozie-retry.json"))
        action = meta["actions"][0]
        self.assertIn("!System.HasVisibleModalDialog", action["rules"])
        anyretry = action["rules"][1]
        for i in range(501, 511):
            self.assertIn("String.IsEqual(Container(%d).ListItemAbsolute(0).Property(kozie_retry),true)" % i, anyretry)
        for rule in action["rules"]:  # skinvariables would read these as its own operators
            for op in ("||", "==", "!=", ">>", "<<", "!>", "!<"):
                self.assertNotIn(op, rule)
        self.assertIn("SetProperty(TMDbHelper.Widgets.Reload,{Stamp},Home)", action["value"])
        self.assertEqual(meta["infolabels"]["Stamp"], "System.Time(hh:mm:ss)")


class RowPathTests(unittest.TestCase):
    """B5 outcome: no wave gating (rig: Kodi queues row jobs in control order, 3 at a time, so rows
    already start top-first; gating made rows fetch twice on a page's first visit). The row path
    variable only holds back sync_ rows until TMDb Helper's sync settings are set (B8)."""

    def test_templates(self):
        row = read(GEN, "parts", "widgets_row.xmltemplate")
        self.assertIn(">$VAR[Kozie_Row_Path_{window_id}_{widget_id}]</content>", row)
        self.assertNotIn(">{widget_path}</content>", row)
        self.assertNotIn("Kozie_Row_Ready", row)
        self.assertIn("<param name=\"retry\">{widget_kozie_retry}</param>", row)
        # rows with a retry tile never hide (a hidden list stops updating, so the tile could not appear)
        self.assertIn('<param name="altvisible">[{widget_altvisible}] | [[{widget_kozie_retry}] + '
                      '!Skin.HasSetting(Widgets.DisableNoResultsItem)]</param>', row)
        path = read(GEN, "parts", "widgets_row_path.xmltemplate")
        self.assertIn("{widget_kozie_gate}", path)
        self.assertIn("<value>{widget_path}</value>", path)
        self.assertLess(path.index("{widget_kozie_gate}"), path.index("<value>{widget_path}"))
        self.assertNotIn("Kozie_Row_Ready", read(SKIN, "1080i", "Includes_Widgets.xml"))
        gate = ET.fromstring(read(GEN, "setup", "widgets_row.xml"))
        gate = [x for x in gate.findall("rules") if x.get("name") == "widget_kozie_gate"][0]
        self.assertEqual([r.findtext("condition") for r in gate.findall("rule")],
                         ["{item_path}<<info=sync_watchlist", "{item_path}<<info=sync_"])
        self.assertEqual(gate.findall("rule")[1].findtext("value"),
                         '<value condition="String.IsEmpty(Addon.SettingStr(plugin.video.themoviedb.helper,sync_provider_watched))" />')
        self.assertIn("{kozie_row_paths}", read(GEN, "parts", "widgets_standard_include.xmltemplate"))
        self.assertIn("{kozie_row_paths}", read(GEN, "parts", "widgets_simple_include.xmltemplate"))
        for base in ("home_widgets_standard.xml", "home_widgets_simple.xml"):
            text = read(GEN, "base", base)
            ET.fromstring(text)
            self.assertIn('<value name="kozie_row_paths">', text, base)
            self.assertEqual(text.count("widgets_row_path.xmltemplate"), text.count("parts/widgets_row.xmltemplate"), base)
        self.assertIn("widgets_simple_include.xmltemplate", read(GEN, "base", "home_widgets_simple.xml"))
        self.assertEqual(json.loads(read(SC, "skinvariables-generator.json"))["buildv"], "0.3.30")


class TraktLabelTests(unittest.TestCase):
    """B6: list names can't break the generated skin XML (all rows "No Results", AF3 #266)."""

    def test_clean_label(self):
        c = traktlists._clean_label
        self.assertEqual(c("<b>K-Dramas</b>"), "bK-Dramas/b")
        self.assertEqual(c("Tom & Jerry"), "Tom & Jerry")
        self.assertEqual(c("[B]Mine[/B] {widget_path} $INFO[System.Time] x"), "Mine widget_path x")
        self.assertEqual(c("a\nb\tc"), "abc")
        self.assertEqual(c(None), "")
        self.assertEqual(len(c("x" * 300)), 80)
        for bad in "<>{}":
            self.assertNotIn(bad, c("a%sb" % bad))

    def test_apply_cleans_and_skips_duplicates(self):
        cw = traktlists.TMDBH + "?info=sync_currentlywatching&tmdb_type=both"
        mine = traktlists.TMDBH + "?info=sync_watchlist&tmdb_type=both"
        rows = [{"label": "Continue Watching", "path": cw + traktlists.RELOAD, "guid": "guid-aaaa"},
                {"label": "Top 10", "path": "p", "guid": "guid-bbbb"}]
        out = traktlists.apply(rows, [("Next Up", cw, "Landscape"), ("My <List>", mine, "Poster")])
        self.assertEqual([r["label"] for r in out], ["Continue Watching", "My List", "Top 10"])
        self.assertTrue(out[1]["guid"].startswith(traktlists.GUID))

    def test_backup_reader(self):
        tmp = tempfile.mkdtemp()
        real = traktlists._backup_path
        traktlists._backup_path = lambda: os.path.join(tmp, traktlists.HOME_FILE)
        try:
            self.assertIsNone(traktlists.load_backup())
            rows = [{"label": "My List", "path": "x", "guid": "guid-kozie12345678"}]
            with open(os.path.join(tmp, traktlists.HOME_FILE), "w", encoding="utf-8") as f:
                json.dump(rows, f)
            self.assertEqual(traktlists.load_backup(), rows)
            with open(os.path.join(tmp, traktlists.HOME_FILE), "w", encoding="utf-8") as f:
                f.write("{not json")
            self.assertIsNone(traktlists.load_backup())
        finally:
            traktlists._backup_path = real


class HeroAndDebugTests(unittest.TestCase):
    """B7 hero calm, B9 debug panel (off by default)."""

    def setUp(self):
        self.hubs = read(SKIN, "1080i", "Includes_Hubs.xml")

    def test_hero_calm(self):
        self.assertNotIn("System.IdleTime(3)]</param>", include_block(self.hubs, "Hub_Spotlight_List"))
        info = self.hubs[self.hubs.index('<include name="Hub_Combined_Info">'):]
        info = info[:info.index("</include>")]
        self.assertIn('condition="Container($PARAM[id]).Scrolling"', info)
        self.assertIn('delay="250" condition="!Container($PARAM[id]).Scrolling"', info)

    def test_lead_requests(self):
        self.assertIn('<include content="Kozie_FocusMemory"><param name="window_id">$PARAM[window_id]</param></include>',
                      self.hubs[self.hubs.index('<include name="Hub_Onload">'):])
        self.assertIn("Control.HasFocus($PARAM[id]) + !Skin.HasSetting(Kozie.ReduceMotion)", self.hubs)
        w = read(SKIN, "1080i", "Includes_Widgets.xml")
        busy = w[w.index('<include name="Widget_Busy">'):w.index('<include name="Widget_Busy_Wall">')]
        self.assertIn("<include>Animation_Kozie_SkeletonPulse</include>", busy)

    def test_debug_panel(self):
        self.assertIn('<include condition="Skin.HasSetting(Kozie.DebugRows)">Hub_Kozie_DebugRows</include>', self.hubs)
        panel = self.hubs[self.hubs.index('<include name="Hub_Kozie_DebugRows">'):]
        self.assertIn("ConnectionError.TMDb", self.hubs[self.hubs.index('<variable name="Kozie_Debug_TMDbBlocked">'):])
        for i in range(501, 511):
            self.assertIn('<param name="id">%d</param>' % i, panel)
        settings = json.loads(read(SC, "skinvariables-skinsettings.json"))
        self.assertIn("Skin.ToggleSetting(Kozie.DebugRows)", json.dumps(settings))


class FilesParseTests(unittest.TestCase):
    def test_owned_files_parse(self):
        xml = ["Includes_Widgets.xml", "Includes_Hubs.xml", "Custom_1199_Debug_Overlay.xml"]
        xml += [f for f in os.listdir(os.path.join(SKIN, "1080i")) if re.match(r"Custom_110\d_Hub\.xml$", f)]
        for f in xml:
            ET.parse(os.path.join(SKIN, "1080i", f))
        for dirpath, _, files in os.walk(SC):
            for f in files:
                p = os.path.join(dirpath, f)
                if f.endswith(".json"):
                    json.loads(read(p))
                elif f.endswith(".xml"):
                    ET.parse(p)


if __name__ == "__main__":
    unittest.main()
