# -*- coding: utf-8 -*-
"""Subtitle files that read right in Kodi (Kozie Helper 2.9.0; replaces sublines.py).

Why this exists. Since Kodi 20 every text subtitle cue becomes its own libass event, and when two
events are on screen at once libass stacks the later one above the earlier one. Plenty of
subtitle files put two people talking as two cues with the same (or overlapping) times instead of
one two-line cue, so the second speaker lands on top and the lines read bottom to top (Jimmy,
5 and 6 Dec 2026). Kodi has no setting for this and a skin can't reach the renderer, so Kozie
fixes the file before Kodi loads it:

  1. Cues that overlap become one cue per stretch of time, holding every line on screen then,
     in the order they started (the first speaker on top), each speaker's line led by "-"
     (or, for one sentence split across cues, simply joined).
     Cues that start together (TOGETHER_MS) stay up together until the last one ends.
     A cue that only runs into the next by a moment (POUCH_MS, sloppy timing) is cut short
     instead, so nothing flashes up as two lines.
  2. Lines longer than the limit (42 characters by default, the usual broadcast rule) are
     rewrapped into balanced lines; each speaker is wrapped on their own.
  3. WebVTT becomes SubRip (italics, bold, underline and top-of-screen placement kept).

Cues placed somewhere else on screen ({\\an8} and friends) are kept apart from the bottom ones:
they're signs and captions, not dialogue. ASS/SSA files carry their own layout and are left alone.
Pure Python apart from fix_file's file handling, so it can be tested off Kodi."""
import os
import re

DEFAULT_LIMIT = 42
POUCH_MS = 200        # an overlap this short is sloppy timing: the earlier cue is cut short
TOGETHER_MS = 300     # cues starting this close together are one exchange: shown together
MIN_PIECE_MS = 80     # a stretch shorter than this (rounding) joins its neighbour
TAG = re.compile(r"<[^>]+>|\{\\[^}]*\}")
POSITION = re.compile(r"\{\\an?(\d+)\}")
TYPES = (".srt", ".vtt")


# ------------------------------------------------------------------ line length

def visible_len(text):
    return len(TAG.sub("", text))


def _best_split(words, limit):
    """Two lines from words, as even as possible, both within limit; None if impossible."""
    best = None
    for i in range(1, len(words)):
        top, bottom = " ".join(words[:i]), " ".join(words[i:])
        a, b = visible_len(top), visible_len(bottom)
        if a <= limit and b <= limit:
            score = (max(a, b), b < a)  # evener first; a slightly longer bottom line reads better
            if best is None or score < best[0]:
                best = (score, [top, bottom])
    return best[1] if best else None


def _even(words, limit):
    """The fewest lines within limit, as even as each other as they can be."""
    lens = [visible_len(w) for w in words]
    n = len(words)

    def width(i, j):
        return sum(lens[i:j]) + (j - i - 1)

    for lines in range(2, n + 1):
        inf = float("inf")
        best = [[inf] * (n + 1) for _ in range(lines + 1)]
        cut = [[0] * (n + 1) for _ in range(lines + 1)]
        best[0][0] = 0
        for k in range(1, lines + 1):
            for j in range(1, n + 1):
                for i in range(k - 1, j):
                    w = width(i, j)
                    if w <= limit and best[k - 1][i] < inf:
                        m = max(best[k - 1][i], w)
                        if m < best[k][j]:
                            best[k][j], cut[k][j] = m, i
        if best[lines][n] < inf:
            out, j = [], n
            for k in range(lines, 0, -1):
                i = cut[k][j]
                out.append(" ".join(words[i:j]))
                j = i
            return out[::-1]
    return None


def _greedy(words, limit):
    lines, line = [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if line and visible_len(trial) > limit:
            lines.append(line)
            line = w
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def wrap_text(text, limit=DEFAULT_LIMIT):
    """One speaker's text -> lines no longer than limit (when the words allow it). Lines that
    already start with "-" are separate speakers and are wrapped on their own."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if not lines or not limit or all(visible_len(l) <= limit for l in lines):
        return lines
    if len(lines) > 1 and all(l.startswith("-") for l in lines):
        out = []
        for l in lines:
            out.extend(_greedy(l.split(), limit) if visible_len(l) > limit else [l])
        return out
    words = " ".join(lines).split()
    return _best_split(words, limit) or _even(words, limit) or _greedy(words, limit)


# ------------------------------------------------------------------ reading files

SRT_TIME = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
VTT_TIME = re.compile(r"(?:(\d+):)?(\d+):(\d+)\.(\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)\.(\d+)")


def _ms(h, m, s, frac):
    return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int((frac or "0").ljust(3, "0")[:3])


def _blocks(content):
    return re.split(r"\r?\n\s*\r?\n", content.strip("﻿\r\n "))


def parse_srt(content):
    """SubRip text -> [cue]: {"start", "end", "lines"} in file order. Blocks without a readable
    timing line are dropped."""
    cues = []
    for block in _blocks(content):
        rows = block.splitlines()
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is None:
            continue
        m = SRT_TIME.search(rows[at])
        if not m:
            continue
        g = m.groups()
        lines = [r.strip() for r in rows[at + 1:] if r.strip()]
        if lines:
            cues.append({"start": _ms(*g[:4]), "end": _ms(*g[4:]), "lines": lines})
    return cues


_VTT_TOP = re.compile(r"\bline:\s*(\d+)%")
_VTT_SPEAKER = re.compile(r"<v(?:\.[^ >]*)?(?:\s+[^>]*)?>")
_VTT_DROP = re.compile(r"</?(?:c|v|lang|ruby|rt)(?:[.\s][^>]*)?>")
_VTT_TIMESTAMP = re.compile(r"<\d+:\d+(?::\d+)?\.\d+>")
_ENTITIES = (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&nbsp;", " "), ("&lrm;", ""), ("&rlm;", ""))


def _vtt_text(line):
    line = _VTT_TIMESTAMP.sub("", _VTT_DROP.sub("", _VTT_SPEAKER.sub("", line)))
    for a, b in _ENTITIES:
        line = line.replace(a, b)
    return line.strip()


def parse_vtt(content):
    """WebVTT text -> [cue] like parse_srt. A cue placed in the top part of the picture
    (line: under 50%) keeps that as {\\an8}."""
    cues = []
    for block in _blocks(content):
        rows = block.splitlines()
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is None:
            continue  # WEBVTT header, NOTE, STYLE, REGION
        m = VTT_TIME.search(rows[at])
        if not m:
            continue
        g = m.groups()
        lines = [_vtt_text(r) for r in rows[at + 1:]]
        lines = [l for l in lines if l]
        if not lines:
            continue
        top = _VTT_TOP.search(rows[at][m.end():])
        if top and int(top.group(1)) < 50:
            lines[0] = "{\\an8}" + lines[0]
        cues.append({"start": _ms(*g[:4]), "end": _ms(*g[4:]), "lines": lines})
    return cues


# ------------------------------------------------------------------ overlaps

def _lane(cue):
    """Where on screen a cue sits: its {\\an} position, or bottom centre (2) when it has none."""
    m = POSITION.search(cue["lines"][0]) if cue["lines"] else None
    return m.group(1) if m else "2"


def _speaker(lines):
    """One cue's lines as a speaker's turn: led by "-" (once), with any position tag kept first."""
    first = lines[0]
    tag = ""
    m = POSITION.match(first)
    if m:
        tag, first = m.group(0), first[m.end():]
    if not TAG.sub("", first).lstrip().startswith("-"):
        first = "- " + first.lstrip()
    return [tag + first] + lines[1:]


_ENDS = tuple('.?!…"\u201d\u266a)]')


def _turns(group):
    """True when cues on screen together are different people's turns (each gets a "-"), False
    when they're one sentence split across cues ("Hi, how are you," / "what have you been up
    to?"), which stays as it is."""
    texts = [TAG.sub("", " ".join(c["lines"])).strip() for c in group]
    if any(t.startswith("-") for t in texts):
        return True
    for before, after in zip(texts, texts[1:]):
        if not before.endswith(_ENDS) or not after[:1] or after[:1].islower():
            return False
    return True


def _trim_pouches(cues):
    """Cut a cue short when it only runs into a later one by a moment (sloppy timing), and keep
    cues that start together on screen together until the last one ends, as one two-line
    subtitle would (no line jumping down when the other ends first)."""
    ordered = sorted(cues, key=lambda c: (c["start"], c["order"]))
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and ordered[j]["start"] - ordered[i]["start"] <= TOGETHER_MS \
                and ordered[j]["start"] < max(c["end"] for c in ordered[i:j]):
            j += 1
        if j - i > 1:
            start, end = ordered[i]["start"], max(c["end"] for c in ordered[i:j])
            for c in ordered[i:j]:
                c["start"], c["end"] = start, end
        i = j
    for i, cue in enumerate(ordered):
        for later in ordered[i + 1:]:
            if later["start"] >= cue["end"]:
                break
            overlap = cue["end"] - later["start"]
            if later["start"] > cue["start"] and 0 < overlap <= POUCH_MS:
                cue["end"] = later["start"]
    return [c for c in ordered if c["end"] > c["start"]]


def _sweep(cues):
    """Overlapping cues (one screen position) -> pieces of time, each with the cues on screen
    then, in the order they started."""
    points = sorted({c["start"] for c in cues} | {c["end"] for c in cues})
    waiting = sorted(cues, key=lambda c: (c["start"], c["order"]))
    pieces, on, w = [], [], 0
    for a, b in zip(points, points[1:]):
        # Only the cues on screen are looked at: fast enough for a whole film on a TV box.
        while w < len(waiting) and waiting[w]["start"] <= a:
            on.append(waiting[w])
            w += 1
        on = [c for c in on if c["end"] >= b]
        if on:
            pieces.append({"start": a, "end": b, "cues": list(on)})
    # Join touching pieces that hold the same cues; fold tiny ones into the piece before.
    out = []
    for p in pieces:
        if out and out[-1]["end"] == p["start"] and (
                [id(c) for c in out[-1]["cues"]] == [id(c) for c in p["cues"]]
                or p["end"] - p["start"] < MIN_PIECE_MS):
            out[-1]["end"] = p["end"]
        else:
            out.append(p)
    return out


def resolve(cues, limit=DEFAULT_LIMIT):
    """[cue] -> ([cue] with nothing overlapping in the same screen position, number changed).
    Each speaker's lines are wrapped to limit (0: any length)."""
    for n, c in enumerate(cues):
        c["order"] = n
    lanes = {}
    for c in cues:
        lanes.setdefault(_lane(c), []).append(c)
    out, changed = [], 0
    for lane_cues in lanes.values():
        lane_cues = _trim_pouches(lane_cues)
        for piece in _sweep(lane_cues):
            group = piece["cues"]
            if len(group) == 1:
                lines = wrap_text("\n".join(group[0]["lines"]), limit)
                if lines != group[0]["lines"] or piece["start"] != group[0]["start"] or \
                        piece["end"] != group[0]["end"]:
                    changed += 1
            else:
                changed += 1
                lines = []
                turns = _turns(group)
                for k, c in enumerate(group):
                    turn = _speaker(c["lines"]) if turns else list(c["lines"])
                    if k:   # one position tag for the whole cue, the first one's
                        turn[0] = POSITION.sub("", turn[0], count=1)
                    lines.extend(wrap_text("\n".join(turn), limit))
            out.append({"start": piece["start"], "end": piece["end"], "lines": lines})
    out.sort(key=lambda c: (c["start"], c["end"]))
    return out, changed


# ------------------------------------------------------------------ writing

def _stamp(ms):
    h, rest = divmod(int(ms), 3600000)
    m, rest = divmod(rest, 60000)
    s, ms = divmod(rest, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def to_srt(cues):
    return "\n\n".join("%d\n%s --> %s\n%s" % (n, _stamp(c["start"]), _stamp(c["end"]), "\n".join(c["lines"]))
                       for n, c in enumerate(cues, 1)) + "\n"


def fix_text(content, kind, limit=DEFAULT_LIMIT):
    """Subtitle text of kind ("srt" or "vtt") -> (SubRip text, changed). WebVTT always counts as
    changed (Kodi gets SubRip, which it lays out the same way everywhere)."""
    cues = parse_vtt(content) if kind == "vtt" else parse_srt(content)
    fixed, changed = resolve(cues, limit)
    return to_srt(fixed), bool(changed) or kind == "vtt"


def _decode(data):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def fix_file(path, folder, limit=DEFAULT_LIMIT):
    """The path Kodi should load: a fixed SubRip copy in folder (same name, .srt), or path itself
    when it isn't a type Kozie fixes, can't be read, or already reads right."""
    ext = os.path.splitext(path)[1].lower()
    if ext not in TYPES or not os.path.isfile(path):
        return path
    try:
        if os.path.getsize(path) > 8 * 1024 * 1024:   # not a subtitle file
            return path
        with open(path, "rb") as f:
            text = _decode(f.read())
        if text is None:
            return path
        new, changed = fix_text(text, ext[1:], limit)
        if not changed:
            return path
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, os.path.splitext(os.path.basename(path))[0] + ".srt")
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(new)
        os.replace(tmp, target)
        return target
    except OSError:
        return path
