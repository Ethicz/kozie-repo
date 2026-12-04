"""Draw Kozie Next's few interface images, so they can be rebuilt instead of hand-edited.

Every shape is white; the skin tints it with a named colour. Masks match the card
sizes in 1080i/Tokens.xml, so a change there means running this again.

    python3 next/tools/make_media.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "skin.kozie" / "media" / "kozie"
RADIUS = 8          # the one corner radius: cards, buttons and panels, px at 1080p
RING = 4            # focus ring thickness
DOT = 12            # the "on" mark on a toggle key (Shift, Caps, Symbols)
CARDS = {"Poster": (192, 288), "Wide": (384, 216), "Tile": (288, 160)}
SCALE = 4           # draw large, shrink: smooth corners without a blur


def rounded(size, radius, outline=0):
    w, h = size
    big = Image.new("L", (w * SCALE, h * SCALE), 0)
    d = ImageDraw.Draw(big)
    box = (0, 0, w * SCALE - 1, h * SCALE - 1)
    if outline:
        d.rounded_rectangle(box, radius * SCALE, outline=255, width=outline * SCALE)
    else:
        d.rounded_rectangle(box, radius * SCALE, fill=255)
    alpha = big.resize(size, Image.LANCZOS)
    img = Image.new("RGBA", size, (255, 255, 255, 0))
    img.putalpha(alpha)
    return img


def gradient(size, horizontal):
    """White fading from opaque to clear: left-to-right, or bottom-to-top."""
    w, h = size
    steps = w if horizontal else h
    img = Image.new("RGBA", size, (255, 255, 255, 0))
    px = img.load()
    for i in range(steps):
        t = i / (steps - 1)
        a = round(255 * (1 - t) ** 1.6)   # eased, so the fade has no visible edge
        for j in range(h if horizontal else w):
            if horizontal:
                px[i, j] = (255, 255, 255, a)
            else:
                px[j, h - 1 - i] = (255, 255, 255, a)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), (255, 255, 255, 255)).save(OUT / "white.png")
    for name, size in CARDS.items():
        rounded(size, RADIUS).save(OUT / f"mask-{name}.png")
    # 9-slice: the skin stretches the middle and keeps the corners (border=16).
    rounded((48, 48), RADIUS + RING, outline=RING).save(OUT / "ring.png")
    rounded((48, 48), RADIUS).save(OUT / "panel.png")
    rounded((DOT, DOT), DOT // 2).save(OUT / "dot.png")
    gradient((256, 8), horizontal=True).save(OUT / "fade-left.png")
    gradient((8, 256), horizontal=False).save(OUT / "fade-bottom.png")
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
