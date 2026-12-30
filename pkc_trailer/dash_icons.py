"""The five warning lights as pixel masks, shared by both versions of the dashboard reel."""
from __future__ import annotations
import math

import numpy as np
from PIL import Image, ImageDraw


def icon_mask(name):
    """48 x 36 pixels, drawn large and reduced without grey."""
    k = 10; im = Image.new("L", (48 * k, 36 * k)); d = ImageDraw.Draw(im); q = lambda *v: [x * k for x in v]; w = int(2.6 * k)
    L = lambda pts, c=255, wd=w: d.line([(x * k, y * k) for x, y in pts], fill=c, width=int(wd), joint="curve")
    Q = lambda pts, c=255: d.polygon([(x * k, y * k) for x, y in pts], fill=c)
    if name == "oil":
        Q([(12, 14), (29, 14), (33, 18), (44, 10), (46, 12), (33, 27), (12, 27)]); d.rectangle(q(18, 9, 23, 14), fill=255); d.rectangle(q(14, 7, 27, 9.6), fill=255); L([(12, 17), (5, 13), (4, 18), (12, 23)]); d.ellipse(q(42.4, 20, 46.6, 26), fill=255); Q([(44.5, 15.5), (42.7, 22), (46.3, 22)])
    elif name == "heat":
        d.rounded_rectangle(q(21, 2, 27, 22), 3 * k, fill=255); d.ellipse(q(18.5, 16, 29.5, 27), fill=255)
        for y in (5, 10, 15):
            d.rectangle(q(27, y, 33, y + 2), fill=255)
        for y in (25, 31):
            L([(x, y + 1.6 * math.sin(x * .62)) for x in np.arange(3, 16.5, .5)]); L([(x, y + 1.6 * math.sin(x * .62)) for x in np.arange(32, 45.5, .5)])
        L([(x, 31 + 1.6 * math.sin(x * .62)) for x in np.arange(14, 34, .5)])
    elif name == "battery":
        d.rectangle(q(5, 9, 43, 31), fill=255); d.rectangle(q(8, 12, 40, 28), fill=0); d.rectangle(q(9, 5, 16, 9), fill=255); d.rectangle(q(32, 5, 39, 9), fill=255); d.rectangle(q(12, 19, 20, 21.6), fill=255); d.rectangle(q(28, 19, 36, 21.6), fill=255); d.rectangle(q(30.7, 16.2, 33.3, 24.4), fill=255)
    elif name == "engine":
        o = [(13, 10), (19, 10), (19, 7), (15, 7), (15, 4), (29, 4), (29, 7), (25, 7), (25, 10), (32, 10), (36, 14), (39, 14), (39, 11), (43, 11), (43, 27), (39, 27), (39, 24), (36, 24), (36, 30), (19, 30), (14, 26), (10, 26), (10, 21), (7, 21), (7, 26), (4, 26), (4, 12), (7, 12), (7, 18), (10, 18), (10, 13)]
        Q(o); Q([(15, 13), (31, 13), (34.5, 16.5), (34, 27), (20, 27), (15.5, 23.5), (12.8, 23.5), (12.8, 15)], 0)
    else:                                                                                                   # the horseshoe: a tyre cut open
        L([(13, 28), (8.5, 20), (9, 12), (14, 4)]); L([(35, 28), (39.5, 20), (39, 12), (34, 4)]); L([(12, 28.6), (36, 28.6)]); [d.rectangle(q(x, 29, x + 2.8, 33), fill=255) for x in (12.5, 18, 23, 28, 33)]; d.rectangle(q(22.4, 7, 25.6, 18), fill=255); d.rectangle(q(22.4, 21, 25.6, 24.2), fill=255)
    return np.asarray(im.resize((48, 36), Image.BOX)) > 118
