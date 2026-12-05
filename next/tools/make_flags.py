#!/usr/bin/env python3
"""Make the language flags Kozie shows beside languages (the player's Audio and Subtitles lists,
subtitle search results).

The flag artwork is flag-icons by Panayiotis Lipiridis (MIT licence, shipped beside the pictures
as media/kozie/flags/LICENSE-flag-icons.txt). This tool only turns its 4:3 SVGs into small PNGs
with Kozie's rounded corners and a faint edge, so white flags still show on a white focused row.

Which flags: every country Kozie Helper's flags.py can name, as <country>.png, plus
lang-<language>.png for each language's usual flag, because subtitle services label results with a
language code only.

    python3 next/tools/make_flags.py /path/to/flag-icons-package
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

NEXT = Path(__file__).resolve().parents[1]
OUT = NEXT.parent / "addons" / "skin.streamline" / "media" / "kozie" / "flags"
FLAGS_PY = NEXT.parent / "addons" / "script.streamline.helper" / "resources" / "lib" / "flags.py"

W, H = 48, 36       # drawn at the size shown (Kozie.Flag.W/H at 1080p), so nothing is scaled
RADIUS = 5          # Kozie's small-corner look at this size
SCALE = 4           # draw corners large, then shrink, for smooth edges
EDGE = (120, 124, 132, 110)


def tables():
    spec = importlib.util.spec_from_file_location("kozie_flags", FLAGS_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render(svg, target, tmp):
    raw = Path(tmp) / "raw.png"
    subprocess.run(["rsvg-convert", "-w", str(W * SCALE), "-h", str(H * SCALE), "-o", str(raw), str(svg)],
                   check=True)
    art = Image.open(raw).convert("RGBA").resize((W * SCALE, H * SCALE))
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * SCALE - 1, H * SCALE - 1), RADIUS * SCALE, fill=255)
    out = Image.new("RGBA", art.size, (0, 0, 0, 0))
    out.paste(art, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle((0, 0, W * SCALE - 1, H * SCALE - 1), RADIUS * SCALE,
                                          outline=EDGE, width=SCALE)
    out.resize((W, H), Image.LANCZOS).save(target, optimize=True)


def main(package):
    package = Path(package)
    svgs = package / "flags" / "4x3"
    if not svgs.is_dir():
        sys.exit("No flags/4x3 folder in %s" % package)
    mod = tables()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        for country in mod.countries():
            render(svgs / ("%s.svg" % country), OUT / ("%s.png" % country), tmp)
    for language, country in sorted(mod.LANGUAGE_COUNTRY.items()):
        shutil.copyfile(OUT / ("%s.png" % country), OUT / ("lang-%s.png" % language))
    shutil.copyfile(package / "LICENSE", OUT / "LICENSE-flag-icons.txt")
    print("%d flags in %s" % (len(list(OUT.glob("*.png"))), OUT))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
