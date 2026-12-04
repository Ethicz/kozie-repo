"""Draw Kozie Next's few interface images, so they can be rebuilt instead of hand-edited.

Every shape is white; the skin tints it with a named colour. Masks match the card
sizes in 1080i/Tokens.xml, so a change there means running this again.

    python3 next/tools/make_media.py
"""
from pathlib import Path

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "skin.kozie" / "media" / "kozie"
# Kodi asks the skin for these by name (notifications: info, warning, error), at the media root.
MEDIA = OUT.parent
ICON_FONT = Path(__file__).resolve().parents[1] / "skin.kozie" / "fonts" / "fa-solid-900.ttf"
NOTE_ICONS = {"DefaultIconInfo.png": ("\uf05a", (255, 255, 255)),
              "DefaultIconWarning.png": ("\uf071", (255, 255, 255)),
              "DefaultIconError.png": ("\uf057", (242, 13, 48))}   # Kozie red, the one accent
RADIUS = 8          # the one corner radius: cards, buttons and panels, px at 1080p
RING = 4            # focus ring thickness
DOT = 12            # the "on" mark on a toggle key (Shift, Caps, Symbols)
CARDS = {"Poster": (192, 288), "Wide": (384, 216), "Tile": (288, 160)}
SCALE = 4           # draw large, shrink: smooth corners without a blur
# Glass buttons (opacities before the skin's tint; Kozie.Button takes about 60% of them).
GLASS = (64, 96)    # tall enough that the shine never squeezes; 9-sliced at 16 px
GLASS_EDGE = 1.5    # border width, px
GLASS_SHINE_DEPTH = 0.45  # the top-edge shine fades out by this share of the height
REST_TOP, REST_BOTTOM = 0.19, 0.06   # fill opacity, top to bottom (darker, Jimmy 4 Dec)
EDGE_BASE, EDGE_SHINE = 0.12, 0.62   # border opacity, plus the shine at the very top
FOCUS_BOTTOM = 222  # focused button: white at the top shading to this grey
EDGE_BOTTOM = 196   # and a slightly darker lower edge
SPINNER, SPINNER_WIDTH = 64, 6   # loading spinner size and ring width
SWITCH, KNOB = (64, 36), 28      # on/off switch in Kozie Settings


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


def _shape(size, radius, inset=0.0):
    """Coverage (0..1) of a rounded rectangle, drawn large and shrunk for smooth corners."""
    w, h = size
    big = Image.new("L", (w * SCALE, h * SCALE), 0)
    d = ImageDraw.Draw(big)
    i = round(inset * SCALE)
    d.rounded_rectangle((i, i, w * SCALE - 1 - i, h * SCALE - 1 - i),
                        max(radius * SCALE - i, 0), fill=255)
    return np.asarray(big.resize(size, Image.LANCZOS), dtype=np.float64) / 255.0


def glass(size, focused):
    """The button: a soft top-to-bottom gradient with a thin shine along the top edge.

    At rest it is white at varying opacity, tinted down by the skin (Kozie.Button for an
    ordinary button, full white for the main action). Focused it is solid white shading to a
    pale grey, so dark text stays crisp. Kept gentle on purpose: no hard lines, no glare.
    """
    w, h = size
    body = _shape(size, RADIUS)
    edge = body - _shape(size, RADIUS, inset=GLASS_EDGE)    # the 1.5 px border ring
    t = np.linspace(0.0, 1.0, h)[:, None]                    # 0 at the top, 1 at the bottom
    shine = np.clip(1.0 - t / GLASS_SHINE_DEPTH, 0.0, 1.0) ** 1.5
    img = np.zeros((h, w, 4))
    if focused:
        grey = 255 - (255 - FOCUS_BOTTOM) * t ** 1.2         # white at the top, pale grey below
        grey = grey - (grey - EDGE_BOTTOM) * edge * t        # a touch darker along the lower edge
        img[..., 0] = img[..., 1] = img[..., 2] = np.broadcast_to(grey, (h, w))
        img[..., 3] = body * 255
    else:
        fill = REST_TOP + (REST_BOTTOM - REST_TOP) * t
        ring = EDGE_BASE + EDGE_SHINE * shine
        alpha = 1 - (1 - fill * body) * (1 - ring * edge)
        img[..., 0] = img[..., 1] = img[..., 2] = 255
        img[..., 3] = alpha * 255
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")


def spinner(size, width):
    """The loading spinner: three quarters of a ring with round ends; the skin turns it."""
    w, h = size
    big = Image.new("L", (w * SCALE, h * SCALE), 0)
    d = ImageDraw.Draw(big)
    pad = width * SCALE // 2 + SCALE
    box = (pad, pad, w * SCALE - 1 - pad, h * SCALE - 1 - pad)
    d.arc(box, start=0, end=270, fill=255, width=width * SCALE)
    r = width * SCALE // 2
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    rad = (box[2] - box[0]) / 2 - r
    for angle in (0, 270):    # round ends
        x = cx + rad * math.cos(math.radians(angle))
        y = cy + rad * math.sin(math.radians(angle))
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    alpha = big.resize(size, Image.LANCZOS)
    img = Image.new("RGBA", size, (255, 255, 255, 0))
    img.putalpha(alpha)
    return img


def glyph(char, colour, size=64):
    """One Font Awesome icon, centred on a clear square."""
    big = size * SCALE
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    font = ImageFont.truetype(str(ICON_FONT), int(big * 0.8))
    d = ImageDraw.Draw(img)
    box = d.textbbox((0, 0), char, font=font)
    x = (big - (box[2] - box[0])) / 2 - box[0]
    y = (big - (box[3] - box[1])) / 2 - box[1]
    d.text((x, y), char, font=font, fill=colour + (255,))
    return img.resize((size, size), Image.LANCZOS)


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
    glass(GLASS, focused=False).save(OUT / "button.png")
    glass(GLASS, focused=True).save(OUT / "button-focus.png")
    spinner((SPINNER, SPINNER), SPINNER_WIDTH).save(OUT / "spinner.png")
    rounded(SWITCH, SWITCH[1] // 2).save(OUT / "switch.png")       # on/off track (a pill)
    rounded((KNOB, KNOB), KNOB // 2).save(OUT / "knob.png")         # its knob
    for name, (char, colour) in NOTE_ICONS.items():
        glyph(char, colour).save(MEDIA / name)
    gradient((256, 8), horizontal=True).save(OUT / "fade-left.png")
    gradient((8, 256), horizontal=False).save(OUT / "fade-bottom.png")
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
