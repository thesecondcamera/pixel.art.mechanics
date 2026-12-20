"""Username decal layout and floating-tag layout (pure Python, no Blender)."""
import random
import string

import numpy as np
import pytest

from pkc_render.decal_text import canvas, candidates, info, render_decal
from pkc_render.tags import layout_tags, tag_box

WING, REAR = 4.363, 3.3          # decal surface aspects measured from the kart (data/blend/kart_template.json)
IG_CHARS = string.ascii_lowercase + string.digits + "._"


def random_usernames(n, seed=7):
    rnd = random.Random(seed)
    out = ["ab", "x", "x_x", "pixel.art.mechanics", "the.longest_username_ever_2026", "a" * 30, "kartqueen",
           "_.__.._", "1234567890", "supercalifragilistic99"]
    while len(out) < n:
        out.append("".join(rnd.choice(IG_CHARS) for _ in range(rnd.randint(1, 30))))
    return out


@pytest.mark.parametrize("aspect", [WING, REAR])
def test_layout_never_drops_or_alters_characters(aspect):
    for u in random_usernames(300):
        lines = info(u, aspect)["lines"]
        assert "".join(lines) == u.upper()
        assert 1 <= len(lines) <= 2


def test_candidates_keep_separator_on_first_line():
    for kind, lines in candidates("MARCO_ROSSI93"):
        if kind == "separator":
            assert lines[0][-1] in "._"


def test_short_names_stay_on_one_line():
    for u in ("ab", "kartqueen", "x_x", "luca", "max.v"):
        assert len(info(u, WING)["lines"]) == 1


def test_long_names_prefer_separator_split():
    assert info("the.longest_username_ever_2026", WING)["lines"] == ["THE.LONGEST_", "USERNAME_EVER_2026"]


@pytest.mark.parametrize("aspect", [WING, REAR])
def test_decal_image_not_clipped_and_aspect_matches(aspect):
    for u in random_usernames(60, seed=11):
        im = render_decal(u, aspect, min_out_w=256)
        a = np.array(im)[:, :, 3]
        assert a.max() == 255, u                                   # something was drawn
        assert a[0, :].max() == 0 and a[-1, :].max() == 0, u        # nothing touches the borders
        assert a[:, 0].max() == 0 and a[:, -1].max() == 0, u
        cw, ch = canvas(u, aspect)
        assert abs((cw / ch) / aspect - 1) < 0.03, (u, cw, ch)
        assert im.width % cw == 0 and im.height % ch == 0           # integer upscale: crisp design pixels


def test_letter_height_bounds():
    for u in random_usernames(200, seed=3):
        cap = info(u, WING)["cap_fraction"]
        assert 0.10 <= cap <= 0.62, (u, cap)


def _overlap(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def test_tag_layout_no_overlaps_and_pointer_over_kart():
    rnd = random.Random(5)
    W, H = 360, 640
    for trial in range(300):
        tags = []
        for i in range(rnd.randint(1, 12)):
            x, y = rnd.uniform(20, W - 20), rnd.uniform(60, H - 20)
            s = rnd.uniform(4, 30)
            tags.append(dict(x=x, y=y, depth=rnd.uniform(3, 80), username=rnd.choice(random_usernames(40)),
                             color_hex="#E8333A", position=i + 1, kart_box=(x - s, y + 1, x + s, y + 1 + s * 0.8)))
        plan = layout_tags(W, tags, full_names=2)
        boxes = []
        for t, im, x, y, k in plan:
            box = (x, y, x + im.width, y + im.height)
            assert 0 <= box[0] and box[2] <= W and box[1] >= 0, box
            assert x + 3 <= t["x"] <= x + im.width - 3                    # pointer under the tag body
            assert y + im.height <= t["y"]                                  # tag above its anchor
            for o in boxes:
                assert not _overlap(box, o)
            for other in tags:
                assert not _overlap(box, tuple(int(round(v)) for v in other["kart_box"]))
            boxes.append(box)


def test_tag_full_name_uses_narrow_font_when_long():
    assert tag_box("the.longest_username_ever_2026", "#FFFFFF", 3).width <= 200
    assert tag_box("ab", "#FFFFFF", 1, "chip").width < 40
