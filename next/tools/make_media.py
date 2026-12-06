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
RADIUS = 10         # tiles: buttons, rows, panels, px at 1080p
CARD_RADIUS = 6     # pictures: cards, stills, cast, profiles (2.2: tighter, more like film frames)
SHEET = 24          # floating panels: dialogs, sheets, the keyboard, the open side menu
EDGE = 2            # a panel's or card's thin border
RING = 4            # focus ring thickness
DOT = 12            # the "on" mark on a toggle key (Shift, Caps, Symbols)
CARDS = {"Poster": (192, 288), "Wide": (384, 216), "Tile": (288, 160),
         "Person": (192, 288),
         "Square": (216, 216),   # browse: add-ons, folders, music, channels

         "Profile": (260, 260)}  # a picture on "Who's watching?"   # a cast photo: poster-sized, with a name and character under it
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
        d.rounded_rectangle(box, radius * SCALE, outline=255, width=int(round(outline * SCALE)))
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


# ---- 2.2 "Lights down": the grade, framing and depth -------------------------------------------
# Every soft fade gets a 4x4 ordered (Bayer) dither of +-1 step in its alpha, so dark scenes on a
# TV show a smooth fall instead of bands. Invisible as texture; no cost when drawn.
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def dithered(alpha, x, y):
    """alpha (0-255, float) nudged by the Bayer cell at x, y, by up to one step either way."""
    nudge = (BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5     # -0.47 .. 0.47
    return max(0, min(255, int(round(alpha + nudge * 2))))


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def curve(points, t):
    """Alpha at t (0-1) along (t, alpha) points: a monotone cubic through them (Fritsch-Carlson),
    so the fall has no flat steps or kinks a TV would show as bands."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    if t <= xs[0]:
        return ys[0]
    if t >= xs[-1]:
        return ys[-1]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        if a * a + b * b > 9:
            k = 3 / math.sqrt(a * a + b * b)
            m[i], m[i + 1] = k * a * d[i], k * b * d[i]
    i = next(i for i in range(n - 1) if t <= xs[i + 1])
    h = xs[i + 1] - xs[i]
    u = (t - xs[i]) / h
    h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
    h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]


# The hero's left fade (2.2, measured): coverage stays high under the text block and falls away
# past it, so words read on bright pictures (dim text 5.8:1 at the end of the plot at worst) and
# the right of the picture is brighter than before. t is the share of Kozie.Hero.FadeW (1440).
LEFT_FADE = ((0.0, 255), (0.30, 248), (0.50, 224), (0.667, 196), (0.75, 150), (0.85, 72),
             (0.95, 14), (1.0, 0))


def white_alpha(size, alpha_at):
    """A white picture whose alpha is alpha_at(x, y), dithered."""
    w, h = size
    img = Image.new("RGBA", size, (255, 255, 255, 0))
    px = img.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = (255, 255, 255, dithered(alpha_at(x, y), x, y))
    return img


def fade_left():
    w, h = 256, 8
    return white_alpha((w, h), lambda x, y: curve(LEFT_FADE, x / (w - 1)))


def fade_bottom():
    """Bottom-to-top fade, as before (it already reaches solid at the foot), now dithered."""
    w, h = 8, 256
    return white_alpha((w, h), lambda x, y: 255 * (1 - (h - 1 - y) / (h - 1)) ** 1.6)


def fade_top():
    """Top edge falloff: solid at the top easing out (cubic) to clear; frames the picture like a
    letterbox edge and seats logos. Drawn Kozie.TopFall.H tall, tinted Kozie.TopFall."""
    w, h = 8, 256
    return white_alpha((w, h), lambda x, y: 255 * (1 - y / (h - 1)) ** 3)


def fade_band():
    """One soft band (Kozie.Rows.Edge in 2.2): solid at the top easing to clear, tinted the
    ground, instead of drawing the page's art again through a mask."""
    w, h = 8, 256
    return white_alpha((w, h), lambda x, y: 255 * (1 - y / (h - 1)) ** 1.4)


def vignette_alpha(nx, ny, inner=0.62):
    """0 inside an ellipse of radius inner (screen corners are 1), smoothstep to 1 at the corners."""
    r = math.hypot(nx, ny) / math.sqrt(2)
    return smoothstep(inner, 1.0, r)


def vignette():
    """Corner falloff, 64x36, stretched to the screen (bilinear hides the size), Kozie.Vignette."""
    w, h = 64, 36
    return white_alpha((w, h), lambda x, y: 255 * vignette_alpha(2 * x / (w - 1) - 1, 2 * y / (h - 1) - 1))


def spotlight():
    """A soft pool of light for "Who's watching?": clear in the middle, darkening outwards. Drawn
    over a tile colour in the ground colour, it leaves a lit centre in a dark room."""
    w, h = 64, 36
    return white_alpha((w, h), lambda x, y: 255 * vignette_alpha(2 * x / (w - 1) - 1, 2 * y / (h - 1) - 1, 0.2))


def argb(name):
    r, g, b, a = palette(name)[0]
    return (r, g, b, a / 255)


def grade():
    """The hero's whole grade in one picture (960x540, stretched to the screen): the light dim,
    the left fade, the bottom fade to the ground, the top falloff and the corner vignette, in
    that order, baked with their own colours. One full-screen layer instead of five; the skin
    draws it untinted over the backdrop. Keep in step with Kozie.Hero.FadeW/FadeTop/FadeH and
    Kozie.TopFall.H (1080p values, halved here)."""
    W, H, S = 960, 540, 0.5
    fade_w, fade_top_y, top_h = 1440 * S, 480 * S, 220 * S
    dim, shade, ground, topfall, vig = (argb(n) for n in ("Dim", "Shade", "Ground", "TopFall", "Vignette"))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        bottom = 0.0 if y < fade_top_y else (min(1.0, (y - fade_top_y) / (H - fade_top_y))) ** 1.6
        top = (1 - y / top_h) ** 3 if y < top_h else 0.0
        ny = 2 * y / (H - 1) - 1
        for x in range(W):
            left = curve(LEFT_FADE, x / fade_w) / 255 if x < fade_w else 0.0
            layers = ((dim, 1.0), (shade, left), (ground, bottom), (topfall, top),
                      (vig, vignette_alpha(2 * x / (W - 1) - 1, ny)))
            a, r, g, b = 0.0, 0.0, 0.0, 0.0     # premultiplied
            for (cr, cg, cb, ca), m in layers:
                la = ca * m
                if la <= 0:
                    continue
                r = cr * la + r * (1 - la)
                g = cg * la + g * (1 - la)
                b = cb * la + b * (1 - la)
                a = la + a * (1 - la)
            if a > 0:
                px[x, y] = (round(r / a), round(g / a), round(b / a), dithered(a * 255, x, y))
    return img


def smoked_sheet(size=96, top=0.92, bottom=0.78, rim=(1.0, 0.80), rim_w=1.5):
    """Floating panels' smoked glass (2.3): a sheen from lighter at the top to darker at the foot,
    and a lit rim, brightest at the top-left. White levels; the skin tints it Kozie.Glass. 9-slice
    with SHEET corners (Kozie.Sheet.Slice)."""
    rad = SHEET
    img = rounded((size, size), rad)
    px = img.load()
    for y in range(size):
        for x in range(size):
            a = px[x, y][3]
            if not a:
                continue
            v = top + (bottom - top) * (y / (size - 1)) ** 1.2
            cx = min(max(x + 0.5, rad), size - rad)
            cy = min(max(y + 0.5, rad), size - rad)
            if (x + 0.5 < rad or x + 0.5 > size - rad) and (y + 0.5 < rad or y + 0.5 > size - rad):
                d = rad - math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            else:
                d = min(x + 0.5, y + 0.5, size - x - 0.5, size - y - 0.5)
            k = max(0.0, min(1.0, rim_w - d + 0.5))
            t = (x + y) / (2 * (size - 1))
            v = v * (1 - k) + (rim[0] + (rim[1] - rim[0]) * t) * k
            g = round(255 * v)
            px[x, y] = (g, g, g, a)
    return img


def now_line():
    """The guide's "now" marker (2.5): clear, with a 3 px line down its right edge. Kodi stretches
    the guide's progress picture from the left of the grid to the present minute, so only that
    edge shows: a thin line at now. 9-slice, right border Kozie.Guide.NowSlice; tinted red."""
    w, h = 16, 16
    img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    px = img.load()
    for y in range(h):
        for x in range(w - 3, w):
            px[x, y] = (255, 255, 255, 255)
    return img


def shadow():
    """A focused card's soft shadow: a rounded block blurred about 18 px, 96x96, 9-slice
    (Kozie.Shadow.Slice); tinted Kozie.Glow, drawn Kozie.Shadow.Pad larger than the card."""
    from PIL import ImageFilter
    size, inset, blur = 96, 24, 9
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((inset, inset, size - 1 - inset, size - 1 - inset),
                                           CARD_RADIUS, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    img.putalpha(mask)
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
        a = 255 * (1 - t) ** 1.4
        for x in range(4):
            px[x, y] = dithered(a, x, y)
    out = Image.new("RGBA", img.size, (255, 255, 255, 0))
    out.putalpha(img)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), (255, 255, 255, 255)).save(OUT / "white.png")
    for name, size in CARDS.items():
        rounded(size, CARD_RADIUS).save(OUT / f"mask-{name}.png")
    # 9-slice: the skin stretches the middle and keeps the corners (border=16). Fits the cards.
    rounded((48, 48), CARD_RADIUS + RING, outline=RING).save(OUT / "ring.png")
    # browse "Faces" view: a round picture and its focus ring, drawn at the size they show
    rounded((ROUND, ROUND), ROUND // 2).save(OUT / "mask-round.png")
    rounded((ROUND + 2 * RING, ROUND + 2 * RING), ROUND // 2 + RING, outline=RING).save(OUT / "ring-round.png")
    rounded((48, 48), RADIUS).save(OUT / "panel.png")              # flat: focus, red markers
    glass((48, 48), RADIUS).save(OUT / "glass.png")                # resting tiles, rows, buttons
    tag_left((48, 48), RADIUS).save(OUT / "tag.png")               # a row's left-end tag (border 16,16,0,16)
    now_line().save(OUT / "now-line.png")                          # the guide's line at the present minute
    smoked_sheet().save(OUT / "glass-sheet.png")                   # floating panels (2.3 smoked glass)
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
    fade_left().save(OUT / "fade-left.png")                        # the hero's directional grade
    fade_bottom().save(OUT / "fade-bottom.png")
    # 2.2 "Lights down"
    fade_top().save(OUT / "fade-top.png")                          # top falloff (Kozie.TopFall)
    fade_band().save(OUT / "fade-band.png")                        # the rows' one soft band
    vignette().save(OUT / "vignette.png")                          # corner falloff (Kozie.Vignette)
    spotlight().save(OUT / "spotlight.png")                        # Who's watching: a lit centre
    grade().save(OUT / "grade.png")                                # the hero's whole grade, baked
    shadow().save(OUT / "shadow.png")                              # a focused card's soft shadow
    rounded((48, 48), RADIUS, outline=2).save(OUT / "outline.png")   # outline button (Kozie.Ghost)
    rounded((48, 48), 4, outline=1.5).save(OUT / "badge.png")      # the age rating's box
    rounded((64, 64), 32).save(OUT / "round.png")                  # a round player button, focused
    rounded((64, 64), 32, outline=2).save(OUT / "round-outline.png")   # ... and at rest
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
