#!/usr/bin/env python3
"""Build Kozie Fuse (addons/skin.kozie.fuse) from the published Arctic Fuse 3 release.

Kozie Fuse is Arctic Fuse 3 by jurialmunkey with Kozie's name, look and features. Arctic Fuse 3
is licensed CC BY-NC-SA 4.0, so Kozie Fuse is too: it credits jurialmunkey, says what changed,
stays non-commercial and uses the same licence.

This script is the source of truth for Kozie Fuse. It never edits a copy by hand: it downloads
the exact upstream release (UPSTREAM, checked against its SHA-256), unpacks it and applies Kozie's
changes (CHANGES below, and the files in tools/fuse/overlay/). To move to a newer Arctic Fuse 3,
change UPSTREAM and run it again; Kozie's changes come along.

    python3 tools/fuse/make_fuse.py            # build addons/skin.kozie.fuse
"""
import hashlib
import io
import os
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "addons" / "skin.kozie.fuse"
CACHE = Path(os.environ.get("KOZIE_FUSE_CACHE", "/tmp/kozie-fuse-cache"))
HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "overlay"

# The published Kodi 21 (Omega) build from jurialmunkey's repository.
UPSTREAM = {
    "id": "skin.arctic.fuse.3",
    "version": "3.6.3",
    "url": "https://raw.githubusercontent.com/jurialmunkey/repository.jurialmunkey/master/"
           "omega/zips/skin.arctic.fuse.3/skin.arctic.fuse.3-3.6.3.zip",
    "sha256": "fd0e9c1e951917b8b4f16491739c57fc01153b97105abb9d4dd62c160573aedb",
}

ID = "skin.kozie.fuse"
NAME = "Kozie Fuse"
VERSION = (HERE / "VERSION").read_text(encoding="utf-8").strip()
HELPER = ("script.streamline.helper", "2.10.0")   # Kozie Helper: Kozie's features in this skin


def fetch():
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / os.path.basename(UPSTREAM["url"])
    if not path.exists():
        with urllib.request.urlopen(UPSTREAM["url"], timeout=120) as r:
            path.write_bytes(r.read())
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != UPSTREAM["sha256"]:
        path.unlink()
        sys.exit("upstream zip checksum mismatch: %s" % digest)
    return data


def unpack(data):
    if OUT.exists():
        shutil.rmtree(OUT)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        prefix = UPSTREAM["id"] + "/"
        for info in z.infolist():
            if not info.filename.startswith(prefix) or info.is_dir():
                continue
            rel = info.filename[len(prefix):]
            if ".." in Path(rel).parts:
                sys.exit("unsafe path in upstream zip: %s" % info.filename)
            target = OUT / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(info))


def addon_xml():
    """Kozie Fuse's identity, credit and requirements, on top of upstream's requirements."""
    p = OUT / "addon.xml"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'<addon id="[^"]+" name="[^"]+" provider-name="[^"]+" version="[^"]+">',
               '<addon id="%s" name="%s" provider-name="Ethicz, based on Arctic Fuse 3 by jurialmunkey" version="%s">'
               % (ID, NAME, VERSION), s, count=1)
    helper = '        <import addon="%s" version="%s" />\n' % HELPER
    s = s.replace("    </requires>", helper + "    </requires>", 1)
    s = re.sub(r"\s*<summary lang=\"(?!en\")[^\"]+\">.*?</summary>", "", s)
    s = re.sub(r"\s*<description lang=\"(?!en\")[^\"]+\">.*?</description>", "", s, flags=re.S)
    s = re.sub(r'<summary lang="en">.*?</summary>',
               '<summary lang="en">Kozie\'s look and features on Arctic Fuse 3</summary>', s, count=1)
    s = re.sub(r'<description lang="en">.*?</description>',
               '<description lang="en">Kozie Fuse is Arctic Fuse 3 by jurialmunkey '
               '(https://github.com/jurialmunkey/skin.arctic.fuse.3) with Kozie\'s colors, name and '
               'features added by Ethicz. Licensed CC BY-NC-SA 4.0, like Arctic Fuse 3. '
               'Based on Arctic Fuse 3 %s.</description>' % UPSTREAM["version"], s, count=1, flags=re.S)
    s = re.sub(r"<forum ?/>|<forum>.*?</forum>", "<forum>https://github.com/Ethicz/kozie-repo</forum>", s)
    s = re.sub(r"<source ?/>|<source>.*?</source>", "<source>https://github.com/Ethicz/kozie-repo</source>", s)
    p.write_text(s, encoding="utf-8")


def rename():
    """Upstream refers to its own add-on id in paths and settings; Kozie Fuse has its own id, so
    its settings and Home rows never mix with Arctic Fuse 3's or Kozie's."""
    for path in list(OUT.rglob("*.xml")) + list(OUT.rglob("*.json")):
        if path.name == "addon.xml":
            continue
        s = path.read_text(encoding="utf-8")
        if UPSTREAM["id"] in s:
            path.write_text(s.replace(UPSTREAM["id"], ID), encoding="utf-8")
    po = OUT / "language" / "resource.language.en_gb" / "strings.po"
    s = po.read_text(encoding="utf-8")
    s = s.replace("# Addon Name: Arctic Fuse 3", "# Addon Name: Kozie Fuse")
    s = s.replace('msgid "Welcome to Arctic Fuse 3"', 'msgid "Welcome to Kozie Fuse"')
    po.write_text(s, encoding="utf-8")


def _swap(rel, old, new):
    """Replace one exact piece of an upstream file; stop loudly if upstream changed it."""
    path = OUT / rel
    s = path.read_text(encoding="utf-8")
    if s.count(old) != 1:
        sys.exit("make_fuse: %s no longer has the expected text; review this change: %r" % (rel, old[:80]))
    path.write_text(s.replace(old, new), encoding="utf-8")


KEEP_SKIN_TIMER = """    <timer>
        <name>kozie_home_build</name>
        <description>Kozie Fuse: Home's first builds wait until Kodi's "Keep this skin?" question is answered, so the reload they cause can't cancel the question and undo the switch.</description>
        <start reset="true">!String.IsEmpty(Window(home).Property(Kozie.Build)) + !Window.IsVisible(yesnodialog)</start>
        <stop>Window.IsVisible(yesnodialog) | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(kozie_home_build),1)</stop>
        <onstop condition="!Window.IsVisible(yesnodialog) + String.IsEqual(Window(home).Property(Kozie.Build),views)">RunScript(script.skinvariables,action=buildviews)</onstop>
        <onstop condition="!Window.IsVisible(yesnodialog) + String.IsEqual(Window(home).Property(Kozie.Build),views)">RunScript(script.skinvariables,run_executebuiltin=special://skin/shortcuts/skinvariables-migrate-ratings.json,use_rules=True)</onstop>
        <onstop condition="!Window.IsVisible(yesnodialog) + String.IsEqual(Window(home).Property(Kozie.Build),shortcuts)">runscript(script.skinvariables,"run_executebuiltin=special://skin/shortcuts/skinvariables-build-templates.json",use_rules)</onstop>
        <onstop condition="!Window.IsVisible(yesnodialog) + !String.IsEmpty(Window(home).Property(Kozie.FirstReload))">AlarmClock(reloadskin,ReloadSkin(),00:00,silent)</onstop>
        <onstop condition="!Window.IsVisible(yesnodialog)">ClearProperty(Kozie.FirstReload,home)</onstop>
        <onstop condition="!Window.IsVisible(yesnodialog)">ClearProperty(Kozie.Build,home)</onstop>
    </timer>
"""


def keep_skin_question():
    """Switching to Kozie Fuse: Kodi asks "Keep this skin?" for a few seconds and undoes the
    switch unless it's answered. Upstream (1) reloads the skin as Home opens the first time, which
    cancels the question, and (2) shows its loading splash on top of the question, hiding it. So
    the first switch always went back. Home's builds now wait for the question (a timer), and the
    splash steps aside while it is up."""
    _swap("1080i/Home.xml",
          "    <include>Action_BuildViews</include>\n    <include>Action_MigrateSettings</include>\n",
          "    <onload condition=\"$EXP[Exp_ViewTypes_RebuildPending]\">SetProperty(Kozie.Build,views,home)</onload>\n")
    _swap("1080i/Home.xml",
          "    <include condition=\"!$EXP[Exp_ViewTypes_RebuildPending]\">Action_BuildShortcuts_OnLoad</include>\n",
          "    <onload condition=\"!$EXP[Exp_ViewTypes_RebuildPending]\">SetProperty(Kozie.Build,shortcuts,home)</onload>\n")
    _swap("1080i/Home.xml",
          "<onload condition=\"!Skin.HasSetting(Home.FirstRun)\">AlarmClock(reloadskin,ReloadSkin(),00:00,silent)</onload>",
          "<onload condition=\"!Skin.HasSetting(Home.FirstRun)\">SetProperty(Kozie.FirstReload,1,home)</onload>")
    _swap("1080i/Timers.xml", "<timers>\n", "<timers>\n" + KEEP_SKIN_TIMER)
    _swap("1080i/Custom_1198_Dialog_Startup.xml",
          "    <controls>\n",
          "    <visible>!Window.IsVisible(yesnodialog)</visible>\n    <controls>\n")


def overlay():
    """Kozie's own files: name, artwork, colors, credits. Copied over upstream's."""
    for src in OVERLAY.rglob("*"):
        if src.is_file():
            dst = OUT / src.relative_to(OVERLAY)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


def credits():
    lic = OUT / "LICENSE.txt"
    upstream = lic.read_text(encoding="utf-8").strip()
    lic.write_text(
        "Kozie Fuse\n"
        "Based on Arctic Fuse 3 (version %s) by jurialmunkey:\n"
        "https://github.com/jurialmunkey/skin.arctic.fuse.3\n\n"
        "Changes by Ethicz: the add-on id and name, Kozie's colors and artwork, and Kozie Helper\n"
        "features (Kozie Settings, setup, Home rows from Trakt lists, profiles, help tools).\n"
        "The full list of changes is tools/fuse/make_fuse.py and tools/fuse/overlay/ in\n"
        "https://github.com/Ethicz/kozie-repo (branch source).\n\n"
        "Like Arctic Fuse 3, Kozie Fuse is licensed under the Creative Commons\n"
        "Attribution-NonCommercial-ShareAlike 4.0 International License:\n"
        "http://creativecommons.org/licenses/by-nc-sa/4.0/\n\n"
        "Arctic Fuse 3's own licence notice:\n%s\n" % (UPSTREAM["version"], upstream),
        encoding="utf-8")


def main():
    data = fetch()
    unpack(data)
    addon_xml()
    rename()
    keep_skin_question()
    overlay()
    credits()
    print("built %s %s from %s %s" % (ID, VERSION, UPSTREAM["id"], UPSTREAM["version"]))


if __name__ == "__main__":
    main()
