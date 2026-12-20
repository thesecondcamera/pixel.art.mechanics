"""Contact sheet of the M1 kart test renders (pixel-exact x2 crops + measured letter heights)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "renders/tests/kart")
rep = json.load(open(os.path.join(D, "readability.json")))
F = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf"), 16)
S = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf"), 12)
# shot, crop top (in x2 px), caption
P = [("chase30_k1", 300, "SHORT NAME - CHASE 30deg"), ("chase45_k2", 300, "MEDIUM NAME - CHASE 45deg"),
     ("hero_rear34_k2", 330, "MEDIUM - HERO REAR 3/4"), ("low_rear_k2", 330, "MEDIUM - LOW REAR"),
     ("chase15_k1", 300, "SHORT - CHASE 15deg"), ("chase45_k3", 300, "30 CHARS - CHASE 45deg"),
     ("wing_close_k3", 230, "30 CHARS - WING CLOSE-UP"), ("wide_three_tags", 240, "WIDE + FLOATING TAGS")]
cw, ch, pad = 720, 900, 14
W = 4 * cw + 5 * pad; H = 120 + 2 * (ch + 90)
sheet = Image.new("RGB", (W, H), (11, 16, 48)); d = ImageDraw.Draw(sheet)
d.text((pad, 24), "PIXEL KART CHAMPIONSHIP - M1 KART TEST", font=F, fill=(255, 217, 59))
d.text((pad, 60), "raw Cycles at the internal 360x640 resolution, shown pixel-exact x2 - BEFORE the pixel-art "
       "post-process (M2). letter height = measured on-screen cap height in internal pixels", font=S, fill=(244, 240, 224))
for i, (name, top, cap) in enumerate(P):
    src = name.replace("_tags", "")
    path = os.path.join(D, (src + "_tags_x3.png") if name.endswith("_tags") else src + ".png")
    im = Image.open(path).convert("RGB")
    im = im.resize((720, 1280), Image.NEAREST)
    x = pad + (i % 4) * (cw + pad); y = 120 + (i // 4) * (ch + 90)
    sheet.paste(im.crop((0, top, 720, top + ch)), (x, y))
    d.text((x, y + ch + 10), cap, font=S, fill=(255, 217, 59))
    k = rep[src]["karts"]
    if len(k) == 1:
        (u, v), = k.items()
        d.text((x, y + ch + 34), f"wing {v['wing']['letter_height_px']:.1f}px  rear {v['rear']['letter_height_px']:.1f}px",
               font=S, fill=(47, 224, 240))
    else:
        d.text((x, y + ch + 34), "tags: nearest 2 full name, others chip", font=S, fill=(47, 224, 240))
out = os.path.join(ROOT, "docs/img/m1_kart_test_sheet.png")
sheet.save(out); print(out, sheet.size)
