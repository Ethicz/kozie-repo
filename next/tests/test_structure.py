"""Kozie Next structure checks: the rules in next/PLAN.md, enforced.

    python3 -m unittest discover -s next/tests
"""
import importlib.util
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

NEXT = Path(__file__).resolve().parents[1]
SKIN = NEXT.parent / "addons" / "skin.streamline"
XML = SKIN / "1080i"
REPO = NEXT.parent

# Elements and attributes whose value is a size, position or time: tokens only.
SIZED_TAGS = {"left", "top", "right", "bottom", "width", "height", "textoffsetx", "fadetime"}
SIZED_ATTRS = {"width", "height", "time", "border"}
# Kodi reads these as plain numbers, so Tokens.xml holds them inside an include.
PLAIN_NUMBER_TAGS = {"scrolltime"}


def window_files():
    return sorted(p for p in XML.glob("*.xml") if p.name not in {"Includes.xml", "Font.xml"})


def all_xml_text():
    return {p.name: p.read_text(encoding="utf-8") for p in XML.glob("*.xml")}


def load_media_tool():
    spec = importlib.util.spec_from_file_location("make_media", NEXT / "tools" / "make_media.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Parses(unittest.TestCase):
    def test_every_xml_file_parses(self):
        for path in list(SKIN.rglob("*.xml")):
            with self.subTest(path=path.name):
                ET.parse(path)


class Tokens(unittest.TestCase):
    def test_no_raw_sizes_outside_tokens(self):
        for path in window_files():
            if path.name == "Tokens.xml":
                continue
            for el in ET.parse(path).iter():
                values = []
                if el.tag in SIZED_TAGS and el.text:
                    values.append((el.tag, el.text.strip()))
                for attr in SIZED_ATTRS & set(el.attrib):
                    if el.tag in {"itemlayout", "focusedlayout", "texture", "animation"}:
                        values.append((f"{el.tag}@{attr}", el.attrib[attr]))
                for where, value in values:
                    with self.subTest(file=path.name, where=where, value=value):
                        self.assertTrue(value == "0" or value.startswith(("Kozie.", "$PARAM[")),
                                        "use a token from Tokens.xml")

    def test_size_params_are_tokens(self):
        # A size handed in as $PARAM[w] / $PARAM[h] must itself be a token, at the default and every call.
        for path in window_files():
            for el in ET.parse(path).iter("param"):
                if el.get("name") in {"w", "h"}:
                    value = el.get("value", el.text or "")
                    with self.subTest(file=path.name, param=el.get("name"), value=value):
                        self.assertTrue(value.startswith("Kozie."), "use a token from Tokens.xml")

    def test_no_raw_colours_outside_the_palette(self):
        for name, text in all_xml_text().items():
            with self.subTest(file=name):
                self.assertNotRegex(text, r"\b[0-9A-Fa-f]{8}\b", "use a colour name")

    def test_auto_sizes_live_only_in_tokens(self):
        # Kodi resolves the "auto" but not a constant in its min/max, so those stay in Tokens.xml.
        for path in window_files():
            if path.name == "Tokens.xml":
                continue
            for el in ET.parse(path).iter():
                if el.tag in {"width", "height"}:
                    with self.subTest(file=path.name, tag=el.tag):
                        self.assertNotEqual((el.text or "").strip(), "auto")

    def test_plain_number_settings_live_only_in_tokens(self):
        for path in window_files():
            if path.name == "Tokens.xml":
                continue
            for el in ET.parse(path).iter():
                with self.subTest(file=path.name, tag=el.tag):
                    self.assertNotIn(el.tag, PLAIN_NUMBER_TAGS)

    def test_fades_that_set_an_end_also_set_a_start(self):
        # Kodi's fade starts at 0 unless told otherwise, so end="0" alone hides a control for good.
        for path in XML.glob("*.xml"):
            for el in ET.parse(path).iter("animation"):
                if el.get("effect") == "fade" and "end" in el.attrib:
                    with self.subTest(file=path.name, condition=el.get("condition")):
                        self.assertIn("start", el.attrib)

    def test_card_tokens_match_the_drawn_masks(self):
        constants = {c.get("name"): c.text for c in ET.parse(XML / "Tokens.xml").iter("constant")}
        for card, (w, h) in load_media_tool().CARDS.items():
            with self.subTest(card=card):
                self.assertEqual(constants[f"Kozie.Card.{card}.W"], str(w))
                self.assertEqual(constants[f"Kozie.Card.{card}.H"], str(h))
                self.assertTrue((SKIN / "media" / "kozie" / f"mask-{card}.png").exists())


class NoDeadCode(unittest.TestCase):
    def setUp(self):
        self.text = all_xml_text()
        self.everything = "\n".join(self.text.values())

    def uses(self, name, defined_in):
        rest = self.everything.replace(f'name="{name}"', "", 1)
        if name in rest:
            return True
        # Tokens built from a $PARAM, e.g. Kozie.Card.$PARAM[card].W
        parts = name.split(".")
        for i in range(1, len(parts)):
            pattern = re.escape(".".join(parts[:i])) + r"\.\$PARAM\[\w+\]\." + re.escape(".".join(parts[i + 1:]))
            if re.search(pattern, rest):
                return True
        # Tokens built from more than one $PARAM, e.g. Kozie.Card.$PARAM[card].$PARAM[fit]
        pattern = r"\.".join(r"(?:%s|\$PARAM\[\w+\])" % re.escape(part) for part in parts)
        if re.search(pattern, rest):
            return True
        # Variables named by a $PARAM, e.g. $VAR[Kozie.Art.$PARAM[card]]
        prefix = ".".join(parts[:-1])
        return bool(re.search(re.escape(prefix) + r"\.\$PARAM\[\w+\]", rest))

    def test_every_constant_is_used(self):
        for c in ET.parse(XML / "Tokens.xml").iter("constant"):
            with self.subTest(constant=c.get("name")):
                self.assertTrue(self.uses(c.get("name"), "Tokens.xml"))

    def test_every_include_variable_and_expression_is_used(self):
        for path in XML.glob("Includes_*.xml"):
            root = ET.parse(path).getroot()
            for kind in ("include", "variable", "expression"):
                for el in root.findall(kind):
                    name = el.get("name")
                    if not name:
                        continue
                    with self.subTest(file=path.name, kind=kind, name=name):
                        if kind == "variable" and name.startswith("Kozie.Slot."):
                            # used by name pattern: $VAR[Kozie.Slot.$PARAM[page].$PARAM[n].<Shape>]
                            shape = name.rsplit(".", 1)[1]
                            self.assertIn("$VAR[Kozie.Slot.$PARAM[page].$PARAM[n].%s]" % shape, self.everything)
                            continue
                        self.assertTrue(self.uses(name, path.name))

    def test_every_colour_and_font_is_used(self):
        colours = [c.get("name") for c in ET.parse(SKIN / "colors" / "defaults.xml").iter("color")]
        fonts = [f.findtext("name") for f in ET.parse(XML / "Font.xml").iter("font")]
        for name in colours + [f for f in fonts if f != "font13"]:
            with self.subTest(name=name):
                self.assertIn(name, self.everything.replace("<name>" + name, ""))


class References(unittest.TestCase):
    def setUp(self):
        self.everything = "\n".join(all_xml_text().values())

    def test_colours_and_fonts_exist(self):
        colours = {c.get("name") for c in ET.parse(SKIN / "colors" / "defaults.xml").iter("color")}
        fonts = {f.findtext("name") for f in ET.parse(XML / "Font.xml").iter("font")}
        for used in set(re.findall(r'(?:colordiffuse="|<textcolor>)(Kozie\.[\w.]+)', self.everything)):
            with self.subTest(colour=used):
                self.assertIn(used, colours)
        for used in set(re.findall(r"<font>([\w.]+)</font>", self.everything)):
            with self.subTest(font=used):
                self.assertIn(used, fonts)

    def test_strings_exist(self):
        po = (SKIN / "language" / "resource.language.en_gb" / "strings.po").read_text(encoding="utf-8")
        for sid in set(re.findall(r"\$LOCALIZE\[(\d+)\]", self.everything)):
            with self.subTest(string=sid):
                self.assertIn(f'msgctxt "#{sid}"', po)

    def test_textures_exist(self):
        for tex in set(re.findall(r">(kozie/[\w.-]+\.png)<", self.everything)):
            with self.subTest(texture=tex):
                self.assertTrue((SKIN / "media" / tex).exists())

    def test_ids_unique_in_each_window(self):
        for path in window_files():
            ids = [el.get("id") for el in ET.parse(path).iter("control") if el.get("id")]
            with self.subTest(file=path.name):
                self.assertEqual(len(ids), len(set(ids)))


class Shipped(unittest.TestCase):
    def test_is_kozie_in_the_published_addons(self):
        import xml.etree.ElementTree as ET2
        root = ET2.parse(SKIN / "addon.xml").getroot()
        self.assertEqual(root.get("id"), "skin.streamline")   # an update to Kozie, not a new skin
        self.assertEqual(root.get("name"), "Kozie")
        make_repo = (REPO / "tools" / "streamline" / "make_repo.py").read_text(encoding="utf-8")
        ship = re.search(r"SHIP\s*=\s*\[([^\]]*)\]", make_repo).group(1)
        for addon_id in ("skin.streamline", "script.streamline.helper", "script.kozie.backup"):
            self.assertIn(addon_id, ship)


class Generated(unittest.TestCase):
    def test_slots_file_is_current(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("make_slots", NEXT / "tools" / "make_slots.py")
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        self.assertEqual((XML / "Includes_Slots.xml").read_text(encoding="utf-8"), tool.text(),
                         "run python3 next/tools/make_slots.py")

