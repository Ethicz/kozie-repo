#!/usr/bin/env python3
"""Build the Kozie Kodi add-on repository as a static website (for GitHub Pages).

    python3 tools/streamline/make_repo.py /path/to/kozie-repo

Layout written into that folder:

    index.html                         landing page; Kodi's File manager reads its links
    repository.kozie-<ver>.zip         install this first ("Install from zip file")
    omega/addons.xml (+ .md5)          what Kodi 21 and newer see
    omega/zips/<id>/<id>-<ver>.zip     (+ .sha256), current version only
    .nojekyll                          serve files as they are

Only the current version of each add-on is kept (older zips are removed on every build).
"""
import hashlib
import html
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADDONS = os.path.normpath(os.path.join(HERE, "..", "..", "addons"))
SHIP = ["repository.kozie", "script.streamline.helper", "script.kozie.backup", "skin.streamline"]
# Kozie 2.7 (Dec 2026, Jimmy): the published Kozie is the build with Arctic Fuse 3's player
# (tools/fuse/make_fuse.py writes it to dist/). addons/skin.streamline stays the source it starts from.
FROM_DIST = {"skin.streamline"}
DIST = os.path.normpath(os.path.join(HERE, "..", "..", "dist"))


def addon_dir(addon_id):
    return os.path.join(DIST if addon_id in FROM_DIST else ADDONS, addon_id)
TARGETS = {  # folder: (label, xbmc.gui version the skin requires there)
    "omega": ("Kodi 21 (Omega) and newer", "5.17.0"),
}
# Kozie 1.3 (Dec 2026): only the current version of each add-on is published. Kodi 20 (Nexus) and
# every older zip were retired at Jimmy's request; old folders are removed on each build.
FROZEN = {}
RETIRED_TARGETS = ("nexus",)
SKIP_DIRS = {"__pycache__", ".git"}
# Fixed timestamp inside zips: the same files always give the same zip (and checksum).
ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def addon_xml(addon_id):
    with open(os.path.join(addon_dir(addon_id), "addon.xml"), encoding="utf-8") as f:
        return f.read()


def version_of(xml):
    return re.search(r'<addon\b[^>]*\bversion="([^"]+)"', xml).group(1)


def patch_for(target, addon_id, xml):
    if addon_id == "skin.streamline":
        gui = TARGETS[target][1]
        xml = re.sub(r'(<import addon="xbmc.gui" version=")[^"]+(")', r"\g<1>%s\g<2>" % gui, xml)
    return xml


def build_zip(addon_id, xml, out_path):
    root = addon_dir(addon_id)
    entries = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in sorted(files):
            if f.endswith((".pyc", ".tmp")) or f.startswith("."):
                continue
            full = os.path.join(d, f)
            entries.append((full, os.path.join(addon_id, os.path.relpath(full, root)).replace(os.sep, "/")))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = out_path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in entries:
            info = zipfile.ZipInfo(rel, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            if rel == addon_id + "/addon.xml":
                z.writestr(info, xml.encode("utf-8"))
            else:
                with open(full, "rb") as fh:
                    z.writestr(info, fh.read())
    os.replace(tmp, out_path)


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_assets(addon_id, xml, dest_dir):
    """Icon and fanart next to the zips, so Kodi can show them before installing."""
    for tag in ("icon", "fanart"):
        m = re.search(r"<%s>([^<]+)</%s>" % (tag, tag), xml)
        if m:
            src = os.path.join(addon_dir(addon_id), m.group(1))
            if os.path.isfile(src):
                dst = os.path.join(dest_dir, m.group(1))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)


def build_target(out, target):
    base = os.path.join(out, target)
    entries = []
    frozen = {}
    if FROZEN.get(target):
        try:
            with open(os.path.join(base, "addons.xml"), encoding="utf-8") as f:
                current = f.read()
        except OSError:
            current = ""
        for m in re.finditer(r"<addon\b.*?</addon>", current, re.S):
            aid = re.search(r'id="([^"]+)"', m.group(0)).group(1)
            if aid in FROZEN[target]:
                frozen[aid] = m.group(0)
    for addon_id in SHIP:
        if addon_id in frozen:
            entries.append(frozen[addon_id])
            continue
        xml = patch_for(target, addon_id, addon_xml(addon_id))
        ver = version_of(xml)
        zdir = os.path.join(base, "zips", addon_id)
        zpath = os.path.join(zdir, "%s-%s.zip" % (addon_id, ver))
        build_zip(addon_id, xml, zpath)
        with open(zpath + ".sha256", "w", encoding="ascii") as f:
            f.write(sha256_of(zpath))
        keep = {os.path.basename(zpath), os.path.basename(zpath) + ".sha256"}
        for old in os.listdir(zdir):  # only the current version stays
            if old.startswith(addon_id + "-") and (old.endswith(".zip") or old.endswith(".zip.sha256")) and old not in keep:
                os.remove(os.path.join(zdir, old))
        copy_assets(addon_id, xml, zdir)
        body = re.sub(r"^<\?xml[^>]*\?>\s*", "", xml.strip())
        entries.append(body)
    zips = os.path.join(base, "zips")
    for old in os.listdir(zips):  # an add-on no longer shipped leaves the repository completely
        if old not in SHIP and os.path.isdir(os.path.join(zips, old)):
            shutil.rmtree(os.path.join(zips, old))
    listing = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + "\n".join(entries) + "\n</addons>\n"
    with open(os.path.join(base, "addons.xml"), "w", encoding="utf-8") as f:
        f.write(listing)
    with open(os.path.join(base, "addons.xml.md5"), "w", encoding="ascii") as f:
        f.write(hashlib.md5(listing.encode("utf-8")).hexdigest())


def index_html(out, repo_zip):
    rows = []
    for target, (label, _) in TARGETS.items():
        rows.append("<li>%s: <a href=\"%s/addons.xml\">%s/addons.xml</a></li>" % (html.escape(label), target, target))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Kozie Repository</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{{font-family:system-ui,sans-serif;background:#0B0709;color:#fff;max-width:720px;margin:48px auto;padding:0 20px;line-height:1.5}}
a{{color:#ff5a72}}code{{background:#1c1a1b;padding:2px 6px;border-radius:4px}}</style></head>
<body>
<h1>Kozie Repository</h1>
<p>Kodi add-on repository for the Kozie skin and Kozie Helper.</p>
<p><a href="{repo_zip}">{repo_zip}</a></p>
<h2>Install in Kodi</h2>
<ol>
<li>Settings &gt; System &gt; Add-ons: turn on <b>Unknown sources</b>.</li>
<li>Settings &gt; File manager &gt; Add source: enter <code>https://ethicz.github.io/kozie-repo/</code> and name it <code>kozie</code>.</li>
<li>Settings &gt; Add-ons &gt; Install from zip file &gt; kozie &gt; <code>{repo_zip}</code>.</li>
<li>Install from repository &gt; Kozie Repository &gt; Look and feel &gt; Skin &gt; <b>Kozie</b> (Kodi 21 or newer). Everything it needs installs with it.</li>
</ol>
<ul>{"".join(rows)}</ul>
</body></html>
"""
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "kozie-repo")
    os.makedirs(out, exist_ok=True)
    for target in TARGETS:
        build_target(out, target)
    for target in RETIRED_TARGETS:
        shutil.rmtree(os.path.join(out, target), ignore_errors=True)
    # the repository add-on itself, at the top, for "Install from zip file"
    repo_xml = addon_xml("repository.kozie")
    repo_zip = "repository.kozie-%s.zip" % version_of(repo_xml)
    build_zip("repository.kozie", repo_xml, os.path.join(out, repo_zip))
    for old in os.listdir(out):  # keep only the newest repository zip at the top
        if old.startswith("repository.kozie-") and old.endswith(".zip") and old != repo_zip:
            os.remove(os.path.join(out, old))
    index_html(out, repo_zip)
    open(os.path.join(out, ".nojekyll"), "w").close()
    print("repository written to", out)


if __name__ == "__main__":
    main()
