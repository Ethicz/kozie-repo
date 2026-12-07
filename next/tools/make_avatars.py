#!/usr/bin/env python3
"""Draw Kozie's profile avatars (skin media/kozie/avatars/*.png).

Each is a square with a two-tone diagonal gradient, a soft light from the top left and one bold
white icon from Font Awesome Free (fonts/fa-solid-900.ttf, icons CC BY 4.0, credited in
LICENSE.txt). Original art: no characters, logos or anyone else's avatars.

    python3 next/tools/make_avatars.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SKIN = Path(__file__).resolve().parents[2] / "addons" / "skin.streamline"
OUT = SKIN / "media" / "kozie" / "avatars"
FONT = SKIN / "fonts" / "fa-solid-900.ttf"
SIZE = 320

# name, icon code point, gradient from (top left) and to (bottom right)
AVATARS = [
    ("cat", 0xf6be, "#ff5f6d", "#ffc371"),
    ("dog", 0xf6d3, "#11998e", "#38ef7d"),
    ("otter", 0xf700, "#2b5876", "#4e9fd1"),
    ("frog", 0xf52e, "#56ab2f", "#a8e063"),
    ("hippo", 0xf6ed, "#8e2de2", "#d36bff"),
    ("dragon", 0xf6d5, "#b31217", "#e52d27"),
    ("dove", 0xf4ba, "#2193b0", "#6dd5ed"),
    ("fish", 0xf578, "#0f2027", "#2c5364"),
    ("kiwi", 0xf535, "#a1662f", "#e2b04a"),
    ("horse", 0xf6f0, "#614385", "#516395"),
    ("crow", 0xf520, "#232526", "#5b6069"),
    ("robot", 0xf544, "#00b4db", "#0083b0"),
    ("astronaut", 0xf4fb, "#141e30", "#35577d"),
    ("ghost", 0xf6e2, "#7f00ff", "#e100ff"),
    ("rocket", 0xf135, "#f12711", "#f5af19"),
    ("crown", 0xf521, "#c79081", "#dfa579"),
    ("gem", 0xf3a5, "#06beb6", "#48b1bf"),
    ("moon", 0xf186, "#0f0c29", "#4a3f9a"),
    ("sun", 0xf185, "#f7971e", "#ffd200"),
    ("star", 0xf005, "#e65c00", "#f9d423"),
    ("music", 0xf001, "#ee0979", "#ff6a00"),
    ("film", 0xf008, "#373b44", "#4286f4"),
    ("ice-cream", 0xf810, "#ff758c", "#ff7eb3"),
    ("mountain", 0xf6fc, "#134e5e", "#71b280"),
]
# Not an avatar: the "Use a photo from this box" choice's own tile (Kozie Helper avatars.py).
PHOTO = ("photo", 0xf030, "#3a3f4b", "#6b7280")


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def gradient(a, b):
    a, b = rgb(a), rgb(b)
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            t = (x + y) / (2 * (SIZE - 1))
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return img


def light(img):
    glow = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(glow).ellipse((-SIZE * 0.4, -SIZE * 0.5, SIZE * 0.9, SIZE * 0.6), fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(SIZE * 0.12))
    white = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    return Image.composite(white, img, glow)


def icon(img, code):
    font = ImageFont.truetype(str(FONT), int(SIZE * 0.5))
    ch = chr(code)
    box = font.getbbox(ch)
    w, h = box[2] - box[0], box[3] - box[1]
    pos = ((SIZE - w) / 2 - box[0], (SIZE - h) / 2 - box[1] + SIZE * 0.02)
    shadow = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(shadow).text((pos[0], pos[1] + SIZE * 0.025), ch, font=font, fill=90)
    shadow = shadow.filter(ImageFilter.GaussianBlur(SIZE * 0.03))
    img = Image.composite(Image.new("RGB", (SIZE, SIZE), (0, 0, 0)), img, shadow)
    ImageDraw.Draw(img).text(pos, ch, font=font, fill=(255, 255, 255))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, code, a, b in AVATARS + [PHOTO]:
        icon(light(gradient(a, b)), code).save(OUT / ("%s.png" % name), optimize=True)
    print("wrote %d avatars to %s" % (len(AVATARS), OUT))


if __name__ == "__main__":
    main()
