# -*- coding: utf-8 -*-
"""Which flag goes next to a language.

A language has no flag of its own, so each gets the country most viewers would expect (English
the US, Spanish Spain, Portuguese Portugal), and a region named in the track overrides it
("Spanish (Latin America)" Mexico, "Portuguese (Brazil)" Brazil, "English (UK)" the UK).

Pure Python, no Kodi imports: Kozie Next's tools/make_flags.py reads these tables to decide which
flag pictures the skin ships, so the two can't drift apart. Codes are ISO 639-1 (two letters) for
languages and ISO 3166-1 alpha-2 (lower case) for countries, as the picture files are named."""

import re

LANGUAGE_COUNTRY = {
    "en": "us", "es": "es", "fr": "fr", "de": "de", "it": "it", "pt": "pt", "ru": "ru",
    "ja": "jp", "ko": "kr", "zh": "cn", "ar": "sa", "hi": "in", "nl": "nl", "sv": "se",
    "no": "no", "nb": "no", "nn": "no", "da": "dk", "fi": "fi", "pl": "pl", "tr": "tr",
    "el": "gr", "he": "il", "cs": "cz", "hu": "hu", "ro": "ro", "th": "th", "vi": "vn",
    "id": "id", "ms": "my", "uk": "ua", "bg": "bg", "hr": "hr", "sr": "rs", "sk": "sk",
    "sl": "si", "et": "ee", "lv": "lv", "lt": "lt", "fa": "ir", "ta": "in", "te": "in",
    "ml": "in", "bn": "bd", "tl": "ph", "is": "is", "ga": "ie", "ur": "pk", "sq": "al",
    "mk": "mk", "bs": "ba", "ka": "ge", "hy": "am", "az": "az", "kk": "kz", "mn": "mn",
    "km": "kh", "lo": "la", "my": "mm", "ne": "np", "si": "lk", "sw": "ke", "af": "za",
    "cy": "gb", "ca": "es", "eu": "es", "gl": "es",
}

# A region in a track's name, or a language tag's region part, and the flag it means.
REGION_COUNTRY = {
    "latin america": "mx", "latam": "mx", "419": "mx", "mexico": "mx", "mexican": "mx",
    "spain": "es", "castilian": "es", "european spanish": "es",
    "brazil": "br", "brazilian": "br", "br": "br",
    "portugal": "pt", "european portuguese": "pt",
    "canada": "ca", "canadian": "ca", "quebec": "ca", "ca": "ca",
    "uk": "gb", "united kingdom": "gb", "british": "gb", "gb": "gb", "england": "gb",
    "us": "us", "united states": "us", "american": "us",
    "australia": "au", "australian": "au", "au": "au",
    "ireland": "ie", "india": "in", "belgium": "be", "flemish": "be", "switzerland": "ch",
    "austria": "at", "taiwan": "tw", "tw": "tw", "traditional": "tw",
    "hong kong": "hk", "hk": "hk", "cantonese": "hk",
    "simplified": "cn", "mandarin": "cn", "argentina": "ar", "colombia": "co", "chile": "cl",
}

# Kodi's own three-letter codes that mean a language and region together.
KODI_CODES = {"pob": ("pt", "br"), "spn": ("es", "mx"), "zht": ("zh", "tw"), "zhs": ("zh", "cn")}


def _region(words):
    text = (words or "").lower()
    for part in re.findall(r"\(([^()]{2,30})\)", text):
        if part.strip() in REGION_COUNTRY:
            return REGION_COUNTRY[part.strip()]  # "(UK)", "(BR)": a short tag in brackets counts
    for name in sorted(REGION_COUNTRY, key=len, reverse=True):
        if len(name) <= 3:
            continue  # short tags only count as a tag's region part, not inside a name
        if name in text:
            return REGION_COUNTRY[name]
    return ""


def country(code, region_words="", to_two_letter=None):
    """The flag's country for a language code (two or three letters, or a tag like "pt-BR")
    and any words naming a region ("Latin America"). "" when there is no flag for it.
    to_two_letter turns a three-letter code into two letters (Kodi's xbmc.convertLanguage)."""
    code = (code or "").strip().lower().replace("_", "-")
    if not code:
        return ""
    if code in KODI_CODES:
        language, where = KODI_CODES[code]
        return _region(region_words) or where
    language, _, tag_region = code.partition("-")
    if len(language) == 3 and to_two_letter:
        language = (to_two_letter(language) or "").lower()
    named = _region(region_words) or REGION_COUNTRY.get(tag_region, "")
    if language not in LANGUAGE_COUNTRY:
        return ""
    return named or LANGUAGE_COUNTRY[language]


def countries():
    """Every country a flag can be needed for: the pictures the skin must ship."""
    return sorted(set(LANGUAGE_COUNTRY.values()) | set(REGION_COUNTRY.values()))
