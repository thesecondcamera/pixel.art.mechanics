"""Comment colour parser and referral codes."""
import random
import tomllib

import pytest
import yaml

from pkc_paddock import colors, referral


@pytest.mark.parametrize("text,status,color", [
    # English and Italian, the common cases
    ("red", "color", "red"),
    ("RED!!!", "color", "red"),
    ("I want the blue one please", "color", "blue"),
    ("rosso", "color", "red"),
    ("voglio il kart giallo 🔥", "color", "yellow"),
    ("light blue", "color", "cyan"),
    ("azzurro", "color", "cyan"),
    ("reeeed!", "color", "red"),
    # other languages
    ("rojo", "color", "red"), ("vermelho", "color", "red"), ("rouge", "color", "red"),
    ("weiß", "color", "white"), ("grün bitte", "color", "green"), ("grun bitte", "color", "green"),
    ("kırmızı", "color", "red"), ("kirmizi", "color", "red"), ("ko'k", "color", "blue"),
    ("czerwony", "color", "red"), ("красный", "color", "red"), ("синий", "color", "blue"),
    ("الأحمر", "color", "red"), ("قرمز", "color", "red"), ("אדום", "color", "red"),
    ("लाल", "color", "red"), ("নীল", "color", "blue"), ("สีแดง", "color", "red"),
    ("我要红色的", "color", "red"), ("金色", "color", "gold"), ("赤", "color", "red"), ("あおい", "color", "blue"),
    ("빨간색으로 주세요", "color", "red"), ("xanh lá", "color", "green"), ("vàng kim", "color", "gold"),
    ("merah muda", "color", "pink"), ("ukwu", "none", None),
    # emoji and hex
    ("🔵", "color", "blue"), ("🟣🟣🟣", "color", "purple"), ("#00ff00", "color", "green"),
    ("🔴 let's go", "color", "red"),
    # more than one colour
    ("red or blue?", "ambiguous", None), ("noir et blanc", "ambiguous", None), ("🔴🔵", "ambiguous", None),
    # one colour plus "or nothing" is still one colour
    ("blue or nothing", "color", "blue"),
    # hearts alone are only a hint
    ("❤️", "soft", "red"), ("love it ❤️", "none", None),
    # words that contain or resemble a colour but are not one
    ("boa sorte!", "none", None), ("che arte!", "none", None), ("roda", "none", None), ("alba", "none", None),
    ("hong kong", "none", None), ("vịt", "none", None), ("xanh", "none", None), ("明白了", "none", None),
    ("赤ちゃん", "none", None), ("ไฟฟ้า", "none", None), ("rot bitte schön danke sehr gut", "none", None),
    ("redemption arc", "none", None), ("goldfish", "none", None),
    # mentions, links and codes are not read as colours
    ("@red_racer blue", "color", "blue"), ("@blue.team", "none", None), ("https://red.example.com", "none", None),
    ("PKC-7XQ2MK red", "color", "red"),
])
def test_parse(text, status, color):
    p = colors.parse(text)
    assert (p.status, p.color) == (status, color), p.as_dict()


def test_lexicon_matches_palette():
    lex = colors.load()
    pal = yaml.safe_load(open(colors.ROOT + "/config/palette.yaml"))["kart_colors"]
    assert set(lex.hex) == set(pal) == set(colors.COLORS)
    for c, v in pal.items():
        assert lex.hex[c].upper() == v["hex"].upper(), c


def test_lexicon_has_no_conflicts_and_many_languages():
    lex = colors.load()
    assert lex.conflicts == []
    assert lex.languages >= 70
    with open(colors.LEXICON_PATH, "rb") as f:
        raw = tomllib.load(f)
    for lang, table in raw["lang"].items():
        assert set(table) <= set(colors.COLORS), lang


def test_codes_in_comment():
    code = referral.make_code(random.Random(4))
    for written in (code, code.lower(), code.replace("-", " "), code.replace("-", ""), "pkc_" + code[4:]):
        p = colors.parse(f"green {written} 🔥")
        assert p.color == "green"
        assert p.codes == [(code, True)], written


def test_referral_codes():
    rng = random.Random(1)
    codes = set()
    for _ in range(2000):
        c = referral.make_code(rng, taken=codes)
        assert c not in codes and referral.is_valid(c) and len(c) == 10
        codes.add(c)
    c = sorted(codes)[0]
    # O/0 and I/L/1 are read the same; one wrong character is caught by the check character
    assert referral.normalise(c.replace("0", "O")) == referral.normalise(c)
    body = c[4:-1]
    wrong = c[:4] + ("X" if body[0] != "X" else "Y") + body[1:] + c[-1]
    assert not referral.is_valid(wrong)
    swapped = c[:4] + body[1] + body[0] + body[2:] + c[-1]
    if body[0] != body[1]:
        assert not referral.is_valid(swapped)
    assert referral.find_codes("no code here, apkc-123456x") == []
