"""Which kart colour does a comment ask for? Words in many languages, emoji and hex codes.

    >>> parse("rosso!").color
    'red'
    >>> parse("I want the light blue one").color      # the phrase wins over "blue"
    'cyan'
    >>> parse("red or blue?").status
    'ambiguous'

The words live in config/color_lexicon.toml (see the rules at the top of that file).
Result statuses:
- "color"      exactly one kart colour: this comment can register a kart
- "ambiguous"  two or more different colours: no kart, the organiser decides in the review queue
- "soft"       only hearts or similar emoji (❤️ alone): handled as [options] soft_emoji says
- "none"       no colour at all
"""
from __future__ import annotations

import os
import re
import tomllib
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

from . import referral

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEXICON_PATH = os.path.join(ROOT, "config", "color_lexicon.toml")

COLORS = ("red", "blue", "purple", "orange", "yellow", "green", "cyan", "pink", "white", "black", "silver", "gold")

# ----------------------------------------------------------------------------------------- text helpers
_NOSPACE_RANGES = (
    (0x0E00, 0x0EFF),   # Thai, Lao
    (0x1000, 0x109F),   # Myanmar
    (0x1780, 0x17FF),   # Khmer
    (0x1100, 0x11FF), (0x3130, 0x318F), (0xAC00, 0xD7AF),   # Hangul
    (0x3040, 0x30FF),   # Hiragana, Katakana
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),   # CJK ideographs
)
_ARABIC_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ی", "ي": "ی", "ة": "ه", "ك": "ک",
                             "ـ": None})
_STRIP_MAP = str.maketrans({"ı": "i", "ł": "l", "đ": "d", "ħ": "h"})
_APOSTROPHES = str.maketrans({c: "'" for c in "’‘`ʻʼ´"})
_INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufe0e\ufe0f"), None)
_JP_SUFFIXES = ("色", "い", "색")

MENTION_RE = re.compile(r"@[\w.]+", re.UNICODE)
URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_RUN3 = re.compile(r"(.)\1{2,}")
HEX_RE = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9A-Za-z])")


def is_nospace(ch: str) -> bool:
    o = ord(ch)
    return any(a <= o <= b for a, b in _NOSPACE_RANGES)


def fold(s: str) -> str:
    """Case-fold and unify spellings, keeping accents (so 'đỏ' stays different from 'do')."""
    s = unicodedata.normalize("NFC", s).translate(_INVISIBLE).translate(_APOSTROPHES).casefold()
    s = s.translate(_ARABIC_MAP).replace("ё", "е")
    s = "".join(c for c in s if not (0x064B <= ord(c) <= 0x065F or ord(c) == 0x0670 or 0x0591 <= ord(c) <= 0x05C7))
    return unicodedata.normalize("NFC", s)


def strip_marks(s: str) -> str:
    """Remove accents from Latin and Greek letters only ('kırmızı' -> 'kirmizi'); other scripts untouched."""
    out, base_ok = [], False
    for c in unicodedata.normalize("NFD", s):
        if unicodedata.category(c) == "Mn":
            if base_ok:
                continue
        else:
            name = unicodedata.name(c, "")
            base_ok = name.startswith(("LATIN", "GREEK"))
        out.append(c)
    return unicodedata.normalize("NFC", "".join(out)).translate(_STRIP_MAP)


def tokenize(s: str):
    """Words of a folded text: letters, marks and digits; scripts without spaces form their own runs."""
    tokens, cur, cur_ns = [], [], None
    for c in s:
        cat = unicodedata.category(c)
        if cat[0] in "LMN":
            ns = is_nospace(c) if cat[0] != "M" else (cur_ns if cur_ns is not None else False)
            if cur and ns != cur_ns:
                tokens.append(("".join(cur), cur_ns)); cur = []
            cur.append(c); cur_ns = ns
        else:
            if cur:
                tokens.append(("".join(cur), cur_ns)); cur = []
            cur_ns = None
    if cur:
        tokens.append(("".join(cur), cur_ns))
    return tokens


# ----------------------------------------------------------------------------------------- lexicon
@dataclass
class Lexicon:
    hex: dict
    spaced: dict            # first token -> [(tokens tuple, colour, weak, plain_variant)]
    nospace: list           # [(entry, colour, weak)] longest first
    emoji: list             # [(emoji, colour, soft)] longest first
    options: dict
    conflicts: list = field(default_factory=list)
    languages: int = 0
    words: int = 0


@lru_cache(maxsize=4)
def load(path: str = LEXICON_PATH) -> Lexicon:
    with open(path, "rb") as f:
        d = tomllib.load(f)
    weak = {fold(w) for w in d.get("weak", {}).get("words", [])}
    excluded = {fold(w) for w in d.get("excluded", {}).get("words", [])}
    seen: dict = {}            # key -> colour (accented and plain keys live in separate namespaces)
    conflicts = []
    spaced: dict = {}
    nospace = []
    words = 0

    def add_spaced(key, colour, is_weak, plain):
        tag = ("p" if plain else "a",) + key
        if tag in seen and seen[tag] != colour:
            conflicts.append((" ".join(key), seen[tag], colour))
            return
        if tag in seen:
            return
        seen[tag] = colour
        spaced.setdefault(key[0], []).append((key, colour, is_weak, plain))

    for lang, table in d.get("lang", {}).items():
        for colour, entries in table.items():
            if colour not in COLORS:
                raise ValueError(f"{lang}: unknown colour {colour!r}")
            for w in entries:
                words += 1
                fw = fold(w)
                if fw in excluded:
                    continue
                toks = tokenize(fw)
                if not toks:
                    continue
                is_weak = fw in weak
                if all(ns for _, ns in toks) and len(toks) == 1:
                    tag = ("n", toks[0][0])
                    if tag in seen and seen[tag] != colour:
                        conflicts.append((toks[0][0], seen[tag], colour)); continue
                    if tag not in seen:
                        seen[tag] = colour
                        nospace.append((toks[0][0], colour, is_weak))
                    continue
                key = tuple(t for t, _ in toks)
                add_spaced(key, colour, is_weak, False)
                pkey = tuple(strip_marks(t) for t in key)
                if pkey != key:
                    # accent-less variants: 3 letters or fewer collide too often; 4 letters count as weak
                    n_letters = len("".join(pkey))
                    if n_letters >= 4 and " ".join(pkey) not in excluded:
                        add_spaced(pkey, colour, is_weak or n_letters == 4, True)
                else:
                    add_spaced(key, colour, is_weak, True)
    # a word that is a colour in one language and another colour in another: never used
    bad = {c[0] for c in conflicts}
    for k in list(spaced):
        spaced[k] = sorted([e for e in spaced[k] if " ".join(e[0]) not in bad], key=lambda e: -len(e[0]))
    nospace = sorted([e for e in nospace if e[0] not in bad], key=lambda e: -len(e[0]))
    emoji = []
    for soft, table in ((False, d.get("emoji", {})), (True, d.get("emoji_soft", {}))):
        for colour, items in table.items():
            emoji += [(e, colour, soft) for e in items]
    emoji.sort(key=lambda e: -len(e[0]))
    hexes = {k: v for k, v in d["colors"].items()}
    opts = {"soft_emoji": "review", "weak_max_words": 4, "hex_max_distance": 110}
    opts.update(d.get("options", {}))
    return Lexicon(hexes, spaced, nospace, emoji, opts, conflicts, len(d.get("lang", {})), words)


# ----------------------------------------------------------------------------------------- parsing
@dataclass
class Parse:
    status: str                         # color | ambiguous | soft | none
    color: str | None = None
    candidates: list = field(default_factory=list)
    matches: list = field(default_factory=list)       # [(colour, matched text, kind)]
    codes: list = field(default_factory=list)         # [(code or None, valid)]
    words: int = 0

    def as_dict(self):
        return {"status": self.status, "color": self.color, "candidates": self.candidates,
                "matches": [list(m) for m in self.matches], "codes": [list(c) for c in self.codes],
                "words": self.words}


def _hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def nearest_color(hex_code: str, lex: Lexicon):
    r, g, b = _hex_to_rgb(hex_code)
    best = min(lex.hex.items(), key=lambda kv: sum((x - y) ** 2 for x, y in zip(_hex_to_rgb(kv[1]), (r, g, b))))
    dist = sum((x - y) ** 2 for x, y in zip(_hex_to_rgb(best[1]), (r, g, b))) ** 0.5
    return best[0], dist


def parse(text: str, lex: Lexicon | None = None) -> Parse:
    lex = lex or load()
    text = text or ""
    codes = [(c, v) for c, v, _ in referral.find_codes(text)]
    t = referral.strip_codes(text)
    t = URL_RE.sub(" ", t)
    t = MENTION_RE.sub(" ", t)
    strong, weak, soft = [], [], []
    for m in HEX_RE.finditer(t):
        colour, dist = nearest_color(m.group(0), lex)
        if dist <= lex.options["hex_max_distance"]:
            strong.append((colour, m.group(0), "hex"))
    t = HEX_RE.sub(" ", t)
    t = t.translate(_INVISIBLE)
    for e, colour, is_soft in lex.emoji:
        n = t.count(e)
        if n:
            (soft if is_soft else strong).append((colour, e, "emoji"))
            t = t.replace(e, " ")
    t = t.replace("#", " ")
    tokens = tokenize(fold(t))
    words = len(tokens)

    i = 0
    while i < len(tokens):
        tok, ns = tokens[i]
        if ns:
            _match_nospace(tok, lex, strong, weak)
            i += 1
            continue
        hit = _match_spaced(tokens, i, lex)
        if hit is None and _RUN3.search(tok):                                 # "reeeed", "bluuuue"
            for v in (_RUN3.sub(r"\1", tok), _RUN3.sub(r"\1\1", tok)):
                hit = _match_spaced([(v, False)], 0, lex)
                if hit:
                    hit = (1,) + hit[1:]
                    break
        if hit is None and tok.startswith("ال") and len(tok) > 3:          # Arabic article
            hit = _match_spaced([(tok[2:], False)] + tokens[i + 1:], 0, lex)
        if hit:
            n, colour, is_weak, matched = hit
            (weak if is_weak else strong).append((colour, matched, "word"))
            i += max(n, 1)
        else:
            i += 1

    if strong:
        chosen = strong
    elif weak and words <= lex.options["weak_max_words"]:
        chosen = weak
    else:
        chosen = []
    cands = sorted({c for c, _, _ in chosen}, key=COLORS.index)
    if len(cands) == 1:
        return Parse("color", cands[0], cands, chosen, codes, words)
    if len(cands) > 1:
        return Parse("ambiguous", None, cands, chosen, codes, words)
    soft_cands = sorted({c for c, _, _ in soft}, key=COLORS.index)
    if soft_cands and words == 0:
        return Parse("soft", soft_cands[0] if len(soft_cands) == 1 else None, soft_cands, soft, codes, words)
    return Parse("none", None, [], [], codes, words)


def _match_spaced(tokens, i, lex):
    # Entries are indexed by their first word: the accented form, and (for words typed without accents)
    # the accent-less form, which only matches words that really carry no accent.
    for key, colour, is_weak, plain in lex.spaced.get(tokens[i][0], []):
        n = len(key)
        window = tokens[i:i + n]
        if len(window) < n or any(ns for _, ns in window):
            continue
        ok = True
        for (w, _), k in zip(window, key):
            if plain:
                # an accent-less form only matches words typed without accents
                if strip_marks(w) != w or w != k:
                    ok = False; break
            elif w != k:
                ok = False; break
        if ok:
            return n, colour, is_weak, " ".join(w for w, _ in window)
    return None


def _match_nospace(run, lex, strong, weak):
    """Find colour words inside a run of Chinese/Japanese/Korean/Thai/... text, longest first."""
    used = [False] * len(run)
    bare = run
    for suf in _JP_SUFFIXES:
        if bare.endswith(suf) and len(bare) > len(suf):
            bare = bare[: -len(suf)]
            break
    for entry, colour, is_weak in lex.nospace:
        if is_weak:
            if run == entry or bare == entry:
                if not any(used):
                    weak.append((colour, entry, "word"))
                    used = [True] * len(run)
            continue
        start = run.find(entry)
        while start != -1:
            end = start + len(entry)
            if not any(used[start:end]):
                strong.append((colour, entry, "word"))
                for k in range(start, end):
                    used[k] = True
            start = run.find(entry, end)
