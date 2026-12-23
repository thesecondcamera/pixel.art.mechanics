"""The second, slower cut of "Race 1, part 1" (config/race1_clear.yaml).

The plans of pkc_anim.race1 are not touched. This module plays them at varying speed: every output frame is a
position in a plan, in twelfths of a planned frame, so frames of the first cut are reused wherever the speed
passes over them and only the ones in between are rendered. It also turns the moments of the config ("strike,
0.1 s later", "at the end of line b2") into seconds, giving the compositor and the mix a config like the first one's.
"""
from __future__ import annotations
import copy
import math
import os

import numpy as np
import soundfile as sf
import yaml

from pkc_anim import race1 as F
from pkc_anim.shots import FPS, ROOT, Plan

Q = 12                                                              # positions per planned frame
SPEC = yaml.safe_load(open(os.path.join(ROOT, "config/race1_clear.yaml")))
TAIL = 0.14                                                         # silence at the end of a voice piece


def local(name, t):
    """Old output time -> position in the shot's plan."""
    return max(0.0, float(F.act(t) - F.act(F.SHOT[name]["t0"]))) * FPS * Q


def build_edit():
    """[(shot, position)] for every output frame, and the frame spans of the holds."""
    out, holds, starts = [], {}, {}
    for name in F.SHOT:
        n = len(F.shot_frames(name)[0]); starts[name] = len(out); x = 0
        for a, b, c in SPEC["edit"][name]:
            if a == "hold":
                holds[c] = (len(out), len(out) + round(b * FPS)); out += [(name, min(x, (n - 1) * Q))] * round(b * FPS)
                continue
            e = F.EV.get(a); e = e[0] if isinstance(e, list) else e
            to = (n - 1) * Q + 1 if a == "end" else min(round((local(name, e) / Q + b * FPS)) * Q, (n - 1) * Q + 1)
            while x < to:
                out.append((name, x)); x += c
    return out, holds, starts


EDIT, HOLDS, STARTS = build_edit()
DURATION = len(EDIT) / FPS


def new_time(t):
    """Old output time -> new output time (the first frame that reaches that action)."""
    s = next((s for s in F.CFG["shots"] if s["t0"] <= t < s["t1"]), F.CFG["shots"][-1]); n = s["name"]
    p = local(n, t); i = STARTS[n]
    while i + 1 < len(EDIT) and EDIT[i][0] == n and EDIT[i][1] < p - 0.5:
        i += 1
    return i / FPS


# ------------------------------------------------------------------------------------------ moments
def piece(ln):
    """(path, parts [(from, to)], spoken seconds) of a voice line; without the take, a guess from the text."""
    v = F.CFG["voice"]; d = os.path.join(ROOT, "cache/vo_gemini", v["gemini_voice"], SPEC["hook_take"] if ln.get("hook") else SPEC["take"])
    p = os.path.join(d, ln["id"] + ".wav")
    if not os.path.exists(p):
        return p, None, 0.055 * len(ln["text"])
    a, sr = sf.read(p, dtype="float32")
    if ln.get("keep"):
        parts = [tuple(k) for k in ln["keep"]]
        return p, parts, sum(b - a_ for a_, b in parts)
    hop = int(0.01 * sr); e = np.array([np.sqrt((a[i:i + hop] ** 2).mean()) for i in range(0, len(a) - hop, hop)])
    loud = np.flatnonzero(e > 0.012); s = max(0.0, loud[0] * 0.01 - 0.04); parts = []
    for i, j in zip(loud, loud[1:]):                                # pauses inside the line, shortened to `squeeze` seconds
        if ln.get("squeeze") and (j - i) * 0.01 > ln["squeeze"] + 0.04:
            h = ln["squeeze"] / 2; parts.append((s, i * 0.01 + h)); s = j * 0.01 - h
    end = min(len(a) / sr, loud[-1] * 0.01 + TAIL); parts.append((s, end))
    return p, parts, sum(b - a_ for a_, b in parts) - TAIL


def build_cfg():
    cfg = copy.deepcopy(F.CFG); ev = {}
    for k, v in F.EV.items():
        ev[k] = [i / FPS for i in HOLDS[k]] if k in HOLDS else [new_time(x) for x in v] if isinstance(v, list) else new_time(v)
    ev.update({k: [i / FPS for i in v] for k, v in HOLDS.items() if k not in ev})
    at = {**{k: (v[0] if isinstance(v, list) else v) for k, v in ev.items()}, **{k: v / FPS for k, v in STARTS.items()}}
    M = lambda m: round(at[m[0]] + m[1], 4)                          # noqa: E731
    names = {f"n{i}": n for i, n in F.NICK.items()}
    friend = {"spoken": "A friend", "username": "your-friend", "code": cfg["code_example"]}
    path = os.path.join(ROOT, SPEC["boost"]["friend"])               # who commented: private, like the roster
    if os.path.exists(path):
        with open(path) as f:
            friend.update(yaml.safe_load(f))
    names["friend"], cfg["boost_friend"] = friend["spoken"], friend
    lines, timing = [], []
    for ln in SPEC["voice"]:
        ln = dict(ln); ln["t"] = M(ln.pop("at")); ln["text"] = ln["text"].format(**names)
        ln["path"], ln["parts"], d = piece(ln)
        at[ln["id"]] = ln["t"]; at[">" + ln["id"]] = ln["t"] + d
        if ln.get("caption_delay"):
            ln["caption_from"] = ln["t"] + ln["caption_delay"]
        lines.append(ln); timing.append({"id": ln["id"], "t0": ln["t"], "t1": round(ln["t"] + d, 3), "text": ln["text"]})
    for k, m in SPEC["events"].items():
        ev[k] = at[k] = M(m)
    cfg["voice"]["lines"] = lines
    cfg["events"], cfg["duration"] = ev, DURATION
    order = list(STARTS) + [None]
    cfg["shots"] = [{"name": n, "t0": STARTS[n] / FPS, "t1": DURATION if m is None else STARTS[m] / FPS} for n, m in zip(order, order[1:])]
    cfg["heroes"] = [{"t0": M(h["from"]), "t1": M(h["to"]), "karts": h["karts"]} for h in SPEC["heroes"]]
    cfg["cards"] = {k: {**F.CFG["cards"][k], "karts": [r[0] for r in c["rows"]], "rows": [M(r[1]) for r in c["rows"]], "joke": M(c["joke"]), "to": M(c["to"])}
                    for k, c in SPEC["cards"].items()}
    cfg["stamps"] = [{"kart": s["kart"], "t0": M(s["from"]), "t1": M(s["to"]), "line": s["line"]} for s in SPEC["stamps"]]
    cfg["pops"] = [{"t0": M(p["from"]), "t1": M(p["to"]), "text": p["text"]} for p in SPEC["pops"]]
    cfg["out_at"] = {k: new_time(v) for k, v in F.OUT_AT.items()}
    cfg["tags"] = SPEC["tags"]
    m = SPEC["music"]; off = m["last_hit"] - at[m["last_hit_at"]]; go = ev["go"] - 0.06
    cfg["music"] = {**F.CFG["music"], "gain_db": m["gain_db"],
                    "clips": [[0.0, *m["hook"]], [go, go + off, m["track_end"], 0.40]]}
    slow = []                                                       # where slow motion starts, for the mix
    for i in range(1, len(EDIT)):
        (n0, a), (n1, b) = EDIT[i - 1], EDIT[i]
        if n0 == n1 and 0 < b - a <= 4 and i > 1 and EDIT[i - 2][0] == n0 and a - EDIT[i - 2][1] > 4:
            slow.append(i / FPS)
    cfg["slow"] = slow
    return cfg, timing


# --------------------------------------------------------------------------------------------- plans
def positions(name):
    return sorted({x for n, x in EDIT if n == name})


def missing(name, root, near=0):
    """The positions still to render: those without a rendered one within `near` twelfths of a frame (2 = 3 ms, not visible)."""
    d = os.path.join(root, name)
    have = np.array([int(f[1:6]) for f in os.listdir(d) if f.endswith("_px.png")] if os.path.isdir(d) else [], int)
    return [x for x in positions(name) if not len(have) or np.abs(have - x).min() > near]


def _sample(v, i, w, m, jump=None):
    """Per-frame arrays between two frames; flags, and values that jump (a cut, a kart put elsewhere), are not mixed."""
    if isinstance(v, dict):
        return {k: _sample(x, i, w, m) for k, x in v.items()}
    if not (isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == m):
        return v
    a, b = v[i], v[np.minimum(i + 1, m - 1)]
    if v.dtype == bool:
        return a
    a, b = a.astype(float), b.astype(float); W = w.reshape(-1, *[1] * (v.ndim - 1))
    out = a * (1 - W) + b * W
    if v.ndim == 2 and v.shape[1] >= 3:
        far = np.linalg.norm(b[:, :3] - a[:, :3], axis=1) > 1.5
        out = np.where(far[:, None], a, out)
        if v.shape[1] == 8:                                         # a prop: its last column says whether it is there
            out = np.where((a[:, 7] != b[:, 7])[:, None], a, out)
    return out


def plan(name, xs=None):
    """The plan of a shot at the given positions (default: all this cut needs); frame number = position."""
    p = F.plan(name); xs = np.asarray(positions(name) if xs is None else xs, int); m = len(p.t)
    i = np.minimum(xs // Q, m - 1); w = np.where(xs // Q >= m - 1, 0.0, (xs % Q) / Q)
    S = lambda v: _sample(v, i, w, m)                                # noqa: E731
    return Plan(p.name, xs, p.t[i] * (1 - w) + p.t[np.minimum(i + 1, m - 1)] * w, S(p.karts), S(p.visible), S(p.cam), S(p.cam_rot),
                p.scene, p.preset, S(p.props), p.anchors, p.look_overrides, None, p.mount, p.raycast)


def reuse(src, dst, shots):
    """Hard links: the frames of the first cut under their position in this one."""
    for name in F.PLANS if list(shots) == ["all"] else shots:
        if name in ("r1_boost", "r1_final"):                        # another kart is boosted in this cut, and leads
            continue
        need = set(positions(name)); os.makedirs(os.path.join(dst, name), exist_ok=True)
        for k, f in enumerate(F.plan(name).frames):
            if k * Q in need:
                for ext in (".json", ".png", "_p.npz", "_px.png", "_ix.npz"):
                    a, b = os.path.join(src, name, f"f{f:05d}{ext}"), os.path.join(dst, name, f"f{k * Q:05d}{ext}")
                    if os.path.exists(a) and not os.path.exists(b):
                        os.link(a, b)


F.BOOSTED = SPEC["boost"]["kart"]
PLANS, DRIVERS, PROPS = F.PLANS, F.DRIVERS, F.PROPS
