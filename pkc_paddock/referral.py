"""Referral codes: PKC- + 5 Crockford base-32 characters + 1 Luhn mod 32 check character.

Example: PKC-7XQ2MK. 32^5 = 33.5 million codes. The check character catches every single mistyped
character and most swaps of two neighbours. Reading is forgiving: lower case, O for 0, I or L for 1,
spaces or no dash after PKC ("pkc 7xq2mk", "PKC7XQ2MK") are all accepted.
"""
from __future__ import annotations

import re
import secrets

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"     # Crockford: no I, L, O, U
_VALUE = {c: i for i, c in enumerate(ALPHABET)}
_ALIASES = {"O": "0", "I": "1", "L": "1"}
N = len(ALPHABET)
PREFIX = "PKC-"
BODY = 5

CODE_RE = re.compile(r"(?<![0-9A-Za-z])pkc[\s\-_:#.]{0,2}([0-9A-Za-z]{6})(?![0-9A-Za-z])", re.IGNORECASE)


def _check_char(body: str) -> str:
    """Luhn mod N over the body (the check character makes the weighted sum divisible by N)."""
    total, factor = 0, 2
    for ch in reversed(body):
        v = factor * _VALUE[ch]
        total += v // N + v % N
        factor = 1 if factor == 2 else 2
    return ALPHABET[(N - total % N) % N]


def make_code(rng=None, taken=()) -> str:
    """A new random code that is not in `taken`."""
    choice = rng.choice if rng is not None else secrets.choice
    while True:
        body = "".join(choice(ALPHABET) for _ in range(BODY))
        code = PREFIX + body + _check_char(body)
        if code not in taken:
            return code


def normalise(raw: str) -> str | None:
    """'pkc 7xq2mk' -> 'PKC-7XQ2MK'; None if a character is not in the alphabet."""
    m = CODE_RE.fullmatch((raw or "").strip())
    if not m:
        return None
    out = "".join(_ALIASES.get(c, c) for c in m.group(1).upper())
    if len(out) != 6 or any(c not in _VALUE for c in out):
        return None
    return PREFIX + out


def is_valid(code: str) -> bool:
    if not code or not code.startswith(PREFIX) or len(code) != len(PREFIX) + BODY + 1:
        return False
    body, check = code[len(PREFIX):-1], code[-1]
    return all(c in _VALUE for c in body + check) and _check_char(body) == check


def find_codes(text: str):
    """Every PKC code written in a comment: [(normalised code or None, valid checksum, (start, end))]."""
    out = []
    for m in CODE_RE.finditer(text or ""):
        code = normalise("PKC-" + m.group(1))
        out.append((code, bool(code) and is_valid(code), m.span()))
    return out


def strip_codes(text: str) -> str:
    return CODE_RE.sub(" ", text or "")
