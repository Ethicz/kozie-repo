# -*- coding: utf-8 -*-
"""Subtitle lines of a readable length, in the right order (Jimmy, 4 and 5 Dec 2026).

Some subtitle files split one two-line subtitle into two cues with the same timing; players then
stack the second above the first, so it reads bottom to top. Those cues are joined first.

Kodi has no setting for how long a subtitle line may be: it shows each line as the file has it
and only wraps at the edge of the picture. Most subtitle files already keep to about 42
characters a line (the usual broadcast rule), but downloaded ones often don't. So before Kozie
Helper loads a subtitle file it found (subtitles.py), it rewraps any line longer than the limit
into two balanced lines (three or more, still even, only when two can't hold it), in a copy
kept in Kodi's temp folder. Files that are already
fine are loaded as they are.

Only SubRip (.srt) files are rewrapped; other formats carry their own layout. A speaker line
that starts with "-" stays its own line. Italic and other tags are kept and not counted.
Pure Python apart from rewrap_file's file handling, so it can be tested off Kodi."""
import os
import re

DEFAULT_LIMIT = 42
TAG = re.compile(r"<[^>]+>|\{\\[^}]*\}")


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
    """The fewest lines within limit, as even as each other as they can be (no one-word line
    left dangling); greedy filling when a single word is longer than limit."""
    lens = [visible_len(w) for w in words]
    n = len(words)

    def width(i, j):  # words i..j-1 on one line
        return sum(lens[i:j]) + (j - i - 1)

    for lines in range(2, n + 1):
        # best[k][j]: smallest possible longest line putting words[:j] on k lines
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
    """One cue's text lines -> lines no longer than limit (when the words allow it)."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if not lines or all(visible_len(l) <= limit for l in lines):
        return lines
    if len(lines) > 1 and all(l.startswith("-") for l in lines):
        out = []
        for l in lines:  # two speakers: each keeps its own line, wrapped on its own if long
            out.extend(_greedy(l.split(), limit) if visible_len(l) > limit else [l])
        return out
    words = " ".join(lines).split()
    return _best_split(words, limit) or _even(words, limit) or _greedy(words, limit)


TIME = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
SAME_TIME_MS = 250   # cues this close at both ends are one subtitle split in two


def _ms(h, m, s, ms):
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms.ljust(3, "0")[:3])


def _cues(content):
    """SubRip text -> [(start ms, end ms, timing line, [text lines])]; blocks without a timing
    line are dropped (SubRip has nothing else worth keeping)."""
    out = []
    for block in re.split(r"\r?\n\s*\r?\n", content.strip("\ufeff\r\n ")):
        rows = block.splitlines()
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is None:
            continue
        m = TIME.search(rows[at])
        start, end = (_ms(*m.groups()[:4]), _ms(*m.groups()[4:])) if m else (None, None)
        out.append((start, end, rows[at].strip(), [r.strip() for r in rows[at + 1:] if r.strip()]))
    return out


def _merge(cues):
    """Join cues that are one subtitle split in two (same start and end, to within SAME_TIME_MS).
    Players stack such cues with the second one above the first, so the lines read bottom to top
    (Jimmy, 5 Dec 2026); as one cue they read in order. Returns (cues, number joined)."""
    out, joined = [], 0
    for cue in cues:
        prev = out[-1] if out else None
        if (prev and cue[0] is not None and prev[0] is not None
                and abs(cue[0] - prev[0]) <= SAME_TIME_MS and abs(cue[1] - prev[1]) <= SAME_TIME_MS):
            out[-1] = (prev[0], prev[1], prev[2], prev[3] + cue[3])
            joined += 1
        else:
            out.append(cue)
    return out, joined


def rewrap_srt(content, limit=DEFAULT_LIMIT):
    """SubRip text -> (new text, number of cues changed): split cues joined, then lines longer
    than limit (0: any length) rewrapped. Cues are numbered afresh."""
    cues, changed = _merge(_cues(content))
    out = []
    for n, (_, _, timing, lines) in enumerate(cues, 1):
        wrapped = wrap_text("\n".join(lines), limit) if limit else lines
        if wrapped != lines:
            changed += 1
        out.append("\n".join([str(n), timing] + wrapped))
    return "\n\n".join(out) + "\n", changed


def _decode(data):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def rewrap_file(path, folder, limit=DEFAULT_LIMIT):
    """The path Kodi should load: a tidied copy in folder, or path itself when the file isn't
    SubRip, can't be read, or needs nothing (no split cues, no line over limit; 0 = any length)."""
    if not path.lower().endswith(".srt") or not os.path.isfile(path):
        return path
    try:
        with open(path, "rb") as f:
            text = _decode(f.read())
        if text is None:
            return path
        new, changed = rewrap_srt(text, limit)
        if not changed:
            return path
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, os.path.basename(path))
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(new)
        os.replace(tmp, target)
        return target
    except OSError:
        return path
