# -*- coding: utf-8 -*-
"""Kozie 1.2 Team A (navigation and touch): side menu, Back rules, hold Back, tap targets, focus memory."""
import json
import os
import re
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
XML = os.path.join(SKIN, "1080i")
KEYMAP = os.path.join(HELPER, "resources", "keymaps", "streamline_touch.xml")

OWNED = ["Includes_Home.xml", "Home.xml", "Custom_1181_Dialog_Submenu.xml",
         "Custom_1182_Dialog_Topmenu_Overlay.xml", "Includes_Actions.xml"]


def _root(name):
    return ET.parse(os.path.join(XML, name)).getroot()


def _include(root, name):
    for inc in root.iter("include"):
        if inc.get("name") == name:
            return inc
    raise AssertionError("include %s missing" % name)


def _named(root, tag, name):
    for el in root.iter(tag):
        if el.get("name") == name:
            return el
    raise AssertionError("%s %s missing" % (tag, name))


def _text(el):
    return ET.tostring(el, encoding="unicode")


VERTICAL = "Skin.HasSetting(HomeSwitcher.Vertical)"


class OwnedFilesTests(unittest.TestCase):
    def test_owned_files_parse(self):
        for name in OWNED:
            ET.parse(os.path.join(XML, name))
        ET.parse(KEYMAP)


class SideMenuTests(unittest.TestCase):
    """A1: Up/Down only move the highlight; OK/Right open the page; no wrap; no window change on Up/Down."""

    def setUp(self):
        self.home = _root("Includes_Home.xml")

    def _button_300(self):
        ctrl = _include(self.home, "Home_Control")
        for c in ctrl.iter("control"):
            if c.get("id") == "300":
                return c
        raise AssertionError("button 300 missing")

    def test_up_down_never_switch_window_with_side_menu(self):
        # direct children of 300 (the Arctic Fuse live switch lived here)
        b = self._button_300()
        for tag in ("onup", "ondown"):
            for el in b.findall(tag):
                cond = el.get("condition") or ""
                self.assertNotIn("Vertical)", cond.replace("!Skin.HasSetting(HomeSwitcher.Vertical)", ""), _text(el))
        # every Up/Down action used by the side menu only sets/clears properties
        for name in ("Kozie_Rail_Up", "Kozie_Rail_Down", "Kozie_Rail_Steps"):
            inc = _include(self.home, name)
            for el in list(inc.iter("onup")) + list(inc.iter("ondown")):
                self.assertRegex(el.text.strip(), r"^(SetProperty|ClearProperty)\(", _text(el))
                self.assertIn(VERTICAL, el.get("condition", ""))
        self.assertNotIn("ActivateWindow", _text(_include(self.home, "Kozie_Rail_Steps")))
        self.assertNotIn("ReplaceWindow", _text(_include(self.home, "Kozie_Rail_Steps")))

    def test_steps_cover_every_offset_one_by_one(self):
        steps = _include(self.home, "Kozie_Rail_Steps")
        ups, downs = [], []
        for inc in steps.findall("include"):
            p = {x.get("name"): x.text for x in inc.findall("param")}
            (ups if inc.get("content") == "Kozie_Rail_Up" else downs).append((int(p["from"]), int(p["to"]), p.get("zero")))
        self.assertEqual(sorted(f for f, _, _ in ups), list(range(-10, 12)))
        self.assertEqual(sorted(f for f, _, _ in downs), list(range(-11, 11)))
        for f, t, zero in ups:
            self.assertEqual(t, f - 1)
            self.assertEqual(zero == "true", f == 0)
        for f, t, zero in downs:
            self.assertEqual(t, f + 1)
            self.assertEqual(zero == "true", f == 0)

    def test_step_stops_at_ends(self):
        for name in ("Kozie_Rail_Up", "Kozie_Rail_Down"):
            text = _text(_include(self.home, name))
            self.assertIn("Property(action),noop)", text)
            self.assertIn("Property(action),kozie_rail_end)", text)
            self.assertIn("Kozie.RailFocus,$INFO[Container(399).ListItem($PARAM[to]).Property(action)]", text)
        lst = _include(self.home, "Home_ControlList")
        actions = [i.find("property").text for i in lst.iter("item") if i.find("property") is not None]
        self.assertIn("kozie_rail_end", actions)
        self.assertEqual(lst.find("control").find("onfocus").text, "SetFocus(300)")  # Back absorber hands focus back

    def test_ok_and_right_open_the_highlighted_page(self):
        go = _text(_include(self.home, "Kozie_Rail_Go"))
        self.assertIn("<onclick", go)
        self.assertIn("<onright", go)
        self.assertEqual(go.count(">$INFO[Window(Home).Property(Kozie.RailFocus)]<"), 2)
        self.assertIn("SetProperty(Kozie.RailEnter,1,Home)", go)
        mv = _include(self.home, "Home_Vert_Movement")
        right = [e for e in mv.iter("onright") if e.text == "400"]
        self.assertEqual(right[0].get("condition"), "$EXP[Kozie_Rail_AtCurrent]")
        # OK on the page already on screen still goes into it (Hub_ClickActions -> SetFocus(400))
        b = _text(self._button_300())
        self.assertIn("$EXP[Kozie_Rail_AtCurrent]]</param>", b)

    def test_new_page_takes_focus_into_its_rows(self):
        f = _text(_include(self.home, "Kozie_Rail_OnFocus"))
        self.assertIn("AlarmClock(kozie_rail_enter,SetFocus(400),00:00,silent)", f)
        self.assertIn("ClearProperty(Kozie.RailEnter,Home)", f)
        # the menu stays shut while the new page hands focus on
        self.assertIn('condition="[!Skin.HasSetting(HomeSwitcher.Vertical) | String.IsEmpty(Window(Home).Property(Kozie.RailEnter))]">SetProperty(HomeSwitcher.IsVisible,True,Home)', f)
        # the highlight starts on the page on screen and is dropped when the menu closes
        self.assertIn("SetProperty(Kozie.RailFocus,$INFO[Container(399).ListItem(0).Property(action)],Home)", f)
        self.assertIn("<onunfocus", f)
        home = open(os.path.join(XML, "Home.xml"), encoding="utf-8").read()
        self.assertIn("<onload>ClearProperty(Kozie.RailEnter,Home)</onload>", home)

    def test_menu_draws_highlight_from_property(self):
        icon = _text(_include(self.home, "Home_Object_VertIcon"))
        self.assertIn("$EXP[Kozie_Rail_Choosing]", icon)
        self.assertIn("String.Contains(Window(Home).Property(Kozie.RailFocus),$PARAM[window])", icon)
        vert = _text(_include(self.home, "Home_Switcher_Vert"))
        self.assertIn("<param name=\"match\">run_multisearch</param>", vert)

    def test_model_highlight_walk(self):
        """Simulate Kodi's rotated list 399 for each page and walk the highlight with the step rules."""
        order = ["search", "home", "1101", "1102", "1107"]  # A7: menu order, then Power
        for current in order:
            i = order.index(current)
            items = order[i:] + ["power", "noop", "kozie_rail_end"] + order[:i]

            def at(k):
                return items[k % len(items)]

            def move(k, d):
                nxt = k + d
                if at(nxt) in ("noop", "kozie_rail_end", "") or not -11 <= nxt <= 11:
                    return k
                return nxt

            k, seen = 0, [current]
            for _ in range(12):
                k = move(k, 1)
                seen.append(at(k))
            self.assertEqual(seen[-1], "power")  # stops on Power
            k2, up = 0, []
            for _ in range(12):
                k2 = move(k2, -1)
                up.append(at(k2))
            self.assertEqual(up[-1], "search")  # stops on Search, never wraps
            full = list(reversed(up)) + [current] + seen[1:]
            dedup = [x for n, x in enumerate(full) if n == 0 or x != full[n - 1]]
            self.assertEqual(dedup, order + ["power"])

    def test_rail_order_a7(self):
        vert = _include(self.home, "Home_Switcher_Vert")
        gl = [c for c in vert.iter("control") if c.get("type") == "grouplist"][0]
        seq = []
        for inc in gl.findall("include"):
            p = {x.get("name"): x.text for x in inc.findall("param")}
            seq.append(p.get("window") or inc.get("content"))
        self.assertEqual(seq, ["script-skinvariables-multisearch-generated.xml", "home", "skinvariables-hubs-all", "1170"])
        hubs = json.load(open(os.path.join(SKIN, "shortcuts", "presets", "kozie", "skinvariables-shortcut-hubs.json")))
        on = [h["window"] for h in hubs if not h.get("disabled")]
        self.assertEqual(on, ["1101", "1102", "1107"])  # Movies, TV Shows, Live TV in that order


class BackTests(unittest.TestCase):
    """A3: no confirmations; rows -> first item -> hero/top row -> menu -> Home."""

    def setUp(self):
        self.home = _root("Includes_Home.xml")
        self.actions = _root("Includes_Actions.xml")

    def test_menu_back(self):
        mv = _include(self.home, "Home_Movement")
        backs = [(e.get("condition") or "", e.text) for e in mv.iter("onback")]
        vert = [(c, t) for c, t in backs if VERTICAL in c and "!" + VERTICAL not in c]
        texts = [t for _, t in vert]
        self.assertIn("AlarmClock(kozie_rail_back,ReplaceWindow(Home),00:00,silent)", texts)
        self.assertIn("399", texts)  # absorbs Back so Kodi's own Back never runs
        self.assertNotIn("303", texts)  # 303 opened the power menu
        cond_home = [c for c, t in vert if "ReplaceWindow(Home)" in t][0]
        self.assertIn("!Window.IsVisible(Home)", cond_home)
        self.assertIn("$EXP[Kozie_Rail_AtCurrent]", cond_home)
        for _, t in backs:
            self.assertNotIn("1170", t)
            self.assertNotIn("DialogConfirm", t)

    def test_row_back_top_row_step(self):
        wb = _text(_include(self.actions, "Action_Widget_OnBack"))
        self.assertIn("$EXP[Kozie_Back_RowsWithoutHero]", wb)
        self.assertIn("AlarmClock(refocus2,$VAR[Kozie_Action_BackToTopRow],00:00,silent)", wb)
        self.assertIn("SetFocus($PARAM[id],0,absolute)", wb)  # first Back: first item (Arctic Fuse)
        inc = _include(self.actions, "Action_Widget_OnBack")
        params = {p.get("name"): p.text for p in inc.findall("param")}
        self.assertIn("| Skin.HasSetting(HomeSwitcher.Vertical)", params["onprevious"])  # Kozie ignores OnBack=Parent
        self.assertIn("+ !Skin.HasSetting(HomeSwitcher.Vertical)", params["onparent"])
        var = _named(self.actions, "variable", "Kozie_Action_BackToTopRow")
        vals = var.findall("value")
        for row in range(501, 521):
            self.assertIn("SetFocus(%d,0,absolute)" % row, [v.text for v in vals])
        self.assertEqual(vals[-1].text, "SetFocus(302)")
        exp = _named(self.actions, "expression", "Kozie_Back_RowsWithoutHero").text
        for part in ("ControlGroup(602).HasFocus()", "!Control.IsVisible(301)", "!Control.IsVisible(601)"):
            self.assertIn(part, exp)
        mv = _text(_include(self.actions, "Action_View_Movement_OnBack"))  # Arctic Fuse structure kept
        self.assertIn("$PARAM[menuid]", mv)


class TouchTests(unittest.TestCase):
    """A2 tap targets and A6 touch-only Back chevron."""

    def setUp(self):
        self.home = _root("Includes_Home.xml")

    def test_tap_targets_match_menu_geometry(self):
        tap = _include(self.home, "Kozie_Rail_TapTargets")
        vert = _include(self.home, "Home_Switcher_Vert")
        g1 = [c for c in tap.iter("control") if c.get("type") == "grouplist"][0]
        g2 = [c for c in vert.iter("control") if c.get("type") == "grouplist"][0]
        for tag in ("top", "height", "itemgap", "align", "orientation"):
            self.assertEqual(g1.find(tag).text, g2.find(tag).text, tag)
        btn = [c for c in _include(self.home, "Kozie_Rail_Tap").iter("control") if c.get("type") == "button"][0]
        self.assertIsNone(btn.get("id"))  # nothing can navigate to it
        self.assertEqual(btn.find("height").text, "72")  # one full menu row
        self.assertEqual(btn.find("width").text, "112")  # the whole black strip
        clicks = [e.text for e in btn.findall("onclick")]
        self.assertIn("SetFocus(300)", clicks)
        self.assertIn("SetFocus(400)", clicks)
        self.assertIn("$VAR[Kozie_Rail_Tap_Action_$PARAM[window]]", clicks)
        for w in ("home", "1101", "1102", "1103", "1104", "1106", "1107", "1108", "1109", "1170",
                  "script-skinvariables-multisearch-generated.xml"):
            _named(self.home, "variable", "Kozie_Rail_Tap_Action_" + w)
        ctrl = _text(_include(self.home, "Home_Control"))
        self.assertIn('content="Kozie_Rail_TapTargets" condition="Skin.HasSetting(HomeSwitcher.Vertical)"', ctrl)

    def test_tap_does_not_touch_dpad_paths(self):
        # the dialog that draws the menu stays without focusable controls (Kodi never gives it keys or taps)
        d = _root("Custom_1182_Dialog_Topmenu_Overlay.xml")
        self.assertIsNone(d.find("defaultcontrol"))
        icon = _include(self.home, "Home_Object_VertIcon")
        self.assertFalse([c for c in icon.iter("control") if c.get("type") == "button"])

    def test_rail_icons_bigger_and_centred(self):
        icon = _include(self.home, "Home_Object_VertIcon")
        imgs = [c for c in icon.iter("control") if c.get("type") == "image" and "$PARAM[icon]" in (c.findtext("texture") or "")]
        self.assertEqual(len(imgs), 3)
        for c in imgs:
            w, left, top = int(c.findtext("width")), int(c.findtext("left")), int(c.findtext("top"))
            self.assertGreaterEqual(w, 60)  # glyph about 28-32 px (the icon files carry padding)
            self.assertEqual(left + w // 2, 56)  # centre of the 112 px strip
            self.assertEqual(top + w // 2, 36)  # centre of the 72 px row
        bar = [c for c in icon.iter("control") if "fff20d30" in (c.findtext("texture") or "") or
               (c.find("texture") is not None and c.find("texture").get("colordiffuse") == "fff20d30")]
        self.assertEqual(bar[0].findtext("width"), "4")  # red marker unchanged

    def test_clock_hidden_over_full_page_dialogs(self):
        vert = _text(_include(self.home, "Home_Switcher_Vert"))
        self.assertIn("<visible>!$EXP[Kozie_Rail_FullPageDialog]</visible>", vert)
        exp = _named(self.home, "expression", "Kozie_Rail_FullPageDialog").text
        self.assertIn("Window.IsVisible(movieinformation)", exp)

    def test_chevron_touch_only(self):
        chev = _include(self.home, "Kozie_Touch_BackChevron")
        self.assertIn("Kozie.TouchUsed", _named(chev, "param", "visible").text)
        ctrl = _text(_include(self.home, "Home_Control"))
        self.assertIn("!String.IsEmpty(Window(Home).Property(Kozie.TouchUsed)) + !Window.IsVisible(Home)", ctrl)
        self.assertIn("Kozie_Touch_BackChevron_Page$PARAM[multisearch]", ctrl)
        page = [e.text for e in _include(self.home, "Kozie_Touch_BackChevron_Pagefalse").findall("onclick")]
        self.assertEqual(page[0], "SetFocus(300)")  # never leave focus on the invisible-later button
        self.assertIn("ReplaceWindow(Home)", page)
        self.assertIn("SendClick(109)", [e.text for e in _include(self.home, "Kozie_Touch_BackChevron_Pagetrue").findall("onclick")])
        steps = _text(_include(self.home, "Kozie_Rail_Steps"))
        self.assertIn("ClearProperty(Kozie.TouchUsed,Home)", steps)  # any remote key on the menu hides it again
        self.assertNotIn("System.HasActiveMouse", _text(self.home))  # not a Kodi 21 condition


class FocusMemoryTests(unittest.TestCase):
    """A5: Home and the hubs put her back on the card she left after a page reload (player, lists)."""

    def test_focus_memory_include(self):
        home = _root("Includes_Home.xml")
        fm = _text(_include(home, "Kozie_FocusMemory"))
        self.assertIn("SetProperty(Kozie.Refocus.$PARAM[window_id].Item,$INFO[Container.CurrentItem],Home)", fm)
        self.assertIn("skinvariables-kozie-refocus.json", fm)
        self.assertIn("<onunload", fm)
        self.assertIn("<onload", fm)
        win = open(os.path.join(XML, "Home.xml"), encoding="utf-8").read()
        hubs = open(os.path.join(XML, "Includes_Hubs.xml"), encoding="utf-8").read()
        # once, through Hub_Onload (Home and every hub), never twice on Home
        self.assertIn('<include content="Kozie_FocusMemory">', hubs)
        self.assertNotIn('<include content="Kozie_FocusMemory">', win)
        self.assertIn('<include content="Hub_Onload">', win)

    def test_refocus_rules_only_when_she_has_not_moved(self):
        path = os.path.join(SKIN, "shortcuts", "builtins", "skinvariables-kozie-refocus.json")
        self.assertTrue(os.path.exists(path))  # shipped with the skin
        meta = json.load(open(path))
        last = meta["actions"][-1]
        self.assertIn("Integer.IsEqual(Container({control}).CurrentItem,1)", last["rules"])
        self.assertIn("Control.HasFocus({control})", last["rules"])
        self.assertEqual(last["value"], ["SetFocus({control},{item},absolute)"])
        self.assertIn("{attempts}!=0", meta["actions"][0]["rules"])


class HoldBackTests(unittest.TestCase):
    """A4: hold Back = Home everywhere, normal Back and hold OK untouched."""

    def setUp(self):
        self.km = ET.parse(KEYMAP).getroot()

    def _keys(self, section):
        out = []
        for sec in self.km:
            if sec.tag.lower() == section:
                for kb in sec.findall("keyboard"):
                    out += [(k.tag, k.get("mod"), (k.text or "").strip()) for k in kb]
        return out

    def test_global_and_home(self):
        g = [a for t, m, a in self._keys("global") if (t, m) == ("backspace", "longpress")]
        self.assertEqual(len(g), 1)
        self.assertIn("Dialog.Close(all,true)||ActivateWindow(Home)", g[0])  # works over dialogs too
        self.assertIn(("backspace", "longpress", "ActivateWindow(Home)"), self._keys("home"))
        home = [s for s in self.km if s.tag.lower() == "home"][0]
        self.assertIsNone(home.find("touch"))  # sideways swipes still scroll Home's rows

    def test_info_page_closes_dialog_first(self):
        keys = self._keys("movieinformation")
        self.assertEqual(len(keys), 1)
        tag, mod, action = keys[0]
        self.assertEqual((tag, mod), ("backspace", "longpress"))
        self.assertIn("Dialog.Close(all,true)||ActivateWindow(Home)", action)
        self.assertTrue(action.startswith("RunScript(script.skinvariables,"))

    def test_nothing_else_on_the_remote_changes(self):
        for sec in self.km:
            name = sec.tag.lower()
            for kb in sec.findall("keyboard"):
                for k in kb:
                    if name == "fullscreenvideo":
                        continue
                    self.assertEqual(k.tag, "backspace", ET.tostring(k))  # never return/enter (hold OK = voice, menu)
                    self.assertEqual(k.get("mod"), "longpress", ET.tostring(k))  # short Back stays Back
            if name != "fullscreenvideo":
                self.assertFalse(sec.findall("remote") + sec.findall("joystick") + sec.findall("gamepad"))
        names = {s.tag.lower() for s in self.km if s.find("keyboard") is not None}
        self.assertEqual(names, {"global", "home", "movieinformation", "fullscreenvideo", "videoosd"})

    def test_back_in_video_stops_but_osd_back_only_hides(self):
        fs = [s for s in self.km if s.tag.lower() == "fullscreenvideo"]
        self.assertEqual(len(fs), 1)
        keys = {(k.tag, k.get("mod")): k.text for k in fs[0].find("keyboard")}
        self.assertEqual(keys, {("backspace", None): "Stop", ("backspace", "longpress"): "Stop",
                                ("browser_back", None): "Stop", ("escape", None): "Stop"})
        self.assertEqual(fs[0].find("remote/back").text, "Stop")
        self.assertIsNone(fs[0].find("keyboard/return"))  # OK still opens the controls
        osd = [s for s in self.km if s.tag.lower() == "videoosd"]
        for sec in osd:
            kb = [(k.tag, k.get("mod"), k.text) for k in sec.findall("keyboard/*")]
            self.assertEqual(kb, [("backspace", "longpress", "Stop")])  # short Back still only hides the controls
            self.assertIsNone(sec.find("remote"))

if __name__ == "__main__":
    unittest.main()
