"""Draw Kozie Next's few interface images, so they can be rebuilt instead of hand-edited.

Every shape is white; the skin tints it with a named colour. Masks match the card
sizes in 1080i/Tokens.xml, so a change there means running this again.

    python3 next/tools/make_media.py
"""
from pathlib import Path

import math

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "addons" / "skin.streamline" / "media" / "kozie"
# Kodi asks the skin for these by name (notifications: info, warning, error), at the media root.
MEDIA = OUT.parent
ICON_FONT = Path(__file__).resolve().parents[2] / "addons" / "skin.streamline" / "fonts" / "fa-solid-900.ttf"
NOTE_ICONS = {"DefaultIconInfo.png": ("\uf05a", (255, 255, 255)),
              "DefaultIconWarning.png": ("\uf071", (255, 255, 255)),
              "DefaultIconError.png": ("\uf057", (230, 46, 66))}   # Kozie red, the one accent
RADIUS = 10         # tiles: cards, buttons, rows, px at 1080p
SHEET = 24          # floating panels: dialogs, sheets, the keyboard, the open side menu
EDGE = 2            # a panel's or card's thin border
RING = 4            # focus ring thickness
DOT = 12            # the "on" mark on a toggle key (Shift, Caps, Symbols)
CARDS = {"Poster": (192, 288), "Wide": (384, 216), "Tile": (288, 160),
         "Person": (192, 288),
         "Square": (216, 216),   # browse: add-ons, folders, music, channels

         "Profile": (200, 200)}  # a picture on "Who's watching?"   # a cast photo: poster-sized, with a name and character under it
SCALE = 4           # draw large, shrink: smooth corners without a blur
ROUND = 200         # browse "Faces" view: a person's round picture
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


def glass(size, radius, fall=0.14):
    """A rounded surface for resting tiles and panels: white at the top easing to a slightly
    darker grey at the bottom, so a tinted tile reads as a soft pane of glass rather than a flat
    card. fall is how much darker the bottom is (0.14: subtle). Corners as rounded()."""
    w, h = size
    img = rounded(size, radius)
    px = img.load()
    for y in range(h):
        v = round(255 * (1 - fall * (y / (h - 1)) ** 1.3))
        for x in range(w):
            px[x, y] = (v, v, v, px[x, y][3])
    return img


def tag_left(size, radius):
    """A tile's left end: rounded on the left, square on the right, so a dark tag can sit inside
    a rounded row and meet the rest of it along a straight edge (POV's source quality)."""
    w, h = size
    img = rounded((w + radius * 2, h), radius)
    return img.crop((0, 0, w, h))


def palette(*names):
    """Colours from colors/defaults.xml, as RGBA, for the few pictures that must carry their own
    colour (Kodi draws a radio button's state as one picture and can't tint its parts apart)."""
    import re
    text = (OUT.parents[1] / "colors" / "defaults.xml").read_text()
    out = []
    for name in names:
        argb = re.search(r'name="Kozie\.%s">([0-9A-Fa-f]{8})<' % name, text).group(1)
        out.append(tuple(int(argb[i:i + 2], 16) for i in (2, 4, 6, 0)))
    return out


def switch(on):
    """The settings switch as one picture: a pill with its knob at the right (on) or left (off)."""
    track_colour, knob_colour = palette("Red" if on else "ButtonMain", "Text")
    big = (SWITCH[0] * SCALE, SWITCH[1] * SCALE)
    img = Image.new("RGBA", big, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, big[0] - 1, big[1] - 1), radius=big[1] // 2, fill=track_colour)
    gap = (SWITCH[1] - KNOB) // 2 * SCALE
    k = KNOB * SCALE
    x = big[0] - gap - k if on else gap
    d.ellipse((x, gap, x + k, gap + k), fill=knob_colour)
    return img.resize(SWITCH, Image.LANCZOS)


def slider_track():
    """A settings slider's track: an 8 px pill centred in the knob's height, so the knob sits on
    it. The skin stretches only its middle (border 14,0,14,0), so the rounded ends stay round."""
    h, track = KNOB, 8
    img = Image.new("RGBA", (64 * SCALE, h * SCALE), (0, 0, 0, 0))
    top = (h - track) // 2 * SCALE
    ImageDraw.Draw(img).rounded_rectangle((0, top, 64 * SCALE - 1, top + track * SCALE - 1),
                                          radius=track * SCALE // 2, fill=(255, 255, 255, 255))
    return img.resize((64, h), Image.LANCZOS)


def slider_knob():
    """The settings slider's knob: red (one of Kozie's small red accents) with a thin dark rim, so
    it reads on a dark row and on the white focused one alike (Kodi doesn't tint it by focus)."""
    fill, rim = palette("Red", "Ground")
    big, edge = KNOB * SCALE, 3 * SCALE
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, big - 1, big - 1), fill=rim)
    d.ellipse((edge, edge, big - 1 - edge, big - 1 - edge), fill=fill)
    return img.resize((KNOB, KNOB), Image.LANCZOS)


def pointer():
    """The mouse pointer: a white arrow with a dark edge, readable over any picture."""
    fill, rim = palette("Text", "Ground")
    size = 40 * SCALE
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    arrow = [(0.12, 0.06), (0.12, 0.82), (0.32, 0.64), (0.46, 0.94), (0.58, 0.89),
             (0.45, 0.6), (0.72, 0.6)]
    pts = [(x * size, y * size) for x, y in arrow]
    d.polygon(pts, fill=rim)
    inner = [(x + (0.035 if x < 0.4 else -0.03), y + (0.05 if y < 0.5 else -0.02)) for x, y in arrow]
    d.polygon([(x * size, y * size) for x, y in inner], fill=fill)
    return img.resize((40, 40), Image.LANCZOS)


def chevron(pointing):
    """A small open arrow, < or >, for option pickers (tinted in the skin)."""
    size, w = 32 * SCALE, 4 * SCALE
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    a, b, c = (0.62, 0.22), (0.38, 0.5), (0.62, 0.78)
    if pointing == "right":
        a, b, c = (1 - a[0], a[1]), (1 - b[0], b[1]), (1 - c[0], c[1])
    pts = [(x * size, y * size) for x, y in (a, b, c)]
    d.line(pts, fill=(255, 255, 255, 255), width=w, joint="curve")
    for p in (pts[0], pts[2]):
        d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=(255, 255, 255, 255))
    return img.resize((32, 32), Image.LANCZOS)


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


# Where the rows column starts (Kozie.Rows.Top) and how tall its soft edge is (Kozie.Rows.Pad),
# on the 1080-high screen. Keep in step with Tokens.xml.
ROWS_TOP, ROWS_PAD, SCREEN_H = 540, 60, 1080


def edge_mask():
    """A full-screen-height mask for Kozie.Rows.Edge: clear everywhere except the band at the top
    of the rows column, solid at the column's edge and easing to clear where a focused row's
    title begins. Rows moving up melt into the picture behind instead of being cut off."""
    img = Image.new("L", (4, SCREEN_H), 0)
    px = img.load()
    for y in range(ROWS_TOP, ROWS_TOP + ROWS_PAD):
        t = (y - ROWS_TOP) / ROWS_PAD
        a = round(255 * (1 - t) ** 1.4)
        for x in range(4):
            px[x, y] = a
    out = Image.new("RGBA", img.size, (255, 255, 255, 0))
    out.putalpha(img)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), (255, 255, 255, 255)).save(OUT / "white.png")
    for name, size in CARDS.items():
        rounded(size, RADIUS).save(OUT / f"mask-{name}.png")
    # 9-slice: the skin stretches the middle and keeps the corners (border=16).
    rounded((48, 48), RADIUS + RING, outline=RING).save(OUT / "ring.png")
    # browse "Faces" view: a round picture and its focus ring, drawn at the size they show
    rounded((ROUND, ROUND), ROUND // 2).save(OUT / "mask-round.png")
    rounded((ROUND + 2 * RING, ROUND + 2 * RING), ROUND // 2 + RING, outline=RING).save(OUT / "ring-round.png")
    rounded((48, 48), RADIUS).save(OUT / "panel.png")              # flat: focus, red markers
    glass((48, 48), RADIUS).save(OUT / "glass.png")                # resting tiles, rows, buttons
    tag_left((48, 48), RADIUS).save(OUT / "tag.png")               # a row's left-end tag (border 16,16,0,16)
    glass((96, 96), SHEET, fall=0.10).save(OUT / "glass-sheet.png")  # floating panels
    rounded((4, 16), 2).save(OUT / "tick.png")                     # a chapter mark on the seek bar
    rounded((48, 48), RADIUS, outline=EDGE).save(OUT / "tile-edge.png")
    rounded((96, 96), SHEET, outline=EDGE).save(OUT / "sheet-edge.png")
    rounded((DOT, DOT), DOT // 2).save(OUT / "dot.png")
    spinner((SPINNER, SPINNER), SPINNER_WIDTH).save(OUT / "spinner.png")
    rounded(SWITCH, SWITCH[1] // 2).save(OUT / "switch.png")       # on/off track (a pill)
    rounded((KNOB, KNOB), KNOB // 2).save(OUT / "knob.png")         # its knob
    switch(True).save(OUT / "switch-on.png")                       # Kodi's own settings: one picture each
    switch(False).save(OUT / "switch-off.png")
    slider_track().save(OUT / "slider.png")                        # settings slider: a thin pill, ends kept
    slider_knob().save(OUT / "slider-knob.png")                    # its knob
    pointer().save(OUT / "pointer.png")                            # mouse pointer (Pointer.xml)
    chevron("left").save(OUT / "chevron-left.png")
    chevron("right").save(OUT / "chevron-right.png")
    for name, (char, colour) in NOTE_ICONS.items():
        glyph(char, colour).save(MEDIA / name)
    gradient((256, 8), horizontal=True).save(OUT / "fade-left.png")
    gradient((8, 256), horizontal=False).save(OUT / "fade-bottom.png")
    edge_mask().save(OUT / "edge-mask.png")                        # the rows' soft top edge
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
