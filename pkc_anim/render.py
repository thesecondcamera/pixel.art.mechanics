"""Render trailer shots frame by frame (Blender, Cycles CPU) from the plans in pkc_anim.shots.

    .venv/bin/python -I pkc_anim/render.py race_overtake                       # final: every frame, 60 fps
    .venv/bin/python -I pkc_anim/render.py race_overtake --step 5 --samples 8  # cheap preview (12 fps)
    .venv/bin/python -I pkc_anim/render.py all --step 5 --samples 8

Per frame, in <out>/<shot>/ (global frame index = trailer time x 60, so shots never collide):
    fNNNNN.png        beauty at the internal resolution (360x640)
    fNNNNN_p.npz      compact passes: depth (float16), obj (int16), mat (uint8), glossy (float16 x3)
    fNNNNN.json       frame meta: camera (+ view-projection matrix), sun, kart identities, tag anchors,
                      kart poses (for particle emitters), race time
    fNNNNN_px.png     pixel-art frame (palette-mapped, 360x640), after pkc_look.pixelart.stylise
    fNNNNN_ix.npz     palette-index map: the next frame's hysteresis input (`prev`)

Resumable: a frame whose _px.png exists is skipped (its index map still feeds the next frame), so an
interrupted overnight render continues where it stopped. The 32-bit EXR is converted and deleted.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import shots as S  # noqa: E402
from pkc_anim.motion import zero_phase  # noqa: E402
from pkc_render.kart_factory import make_kart, place, pose_wheels  # noqa: E402
from pkc_render.lighting import cycles_preset, golden_hour  # noqa: E402
from pkc_render.lookdev import PRESETS  # noqa: E402
from pkc_render.passes import frame_meta, render_with_passes, setup_passes, tag_kart  # noqa: E402
from pkc_render.test_kart import ground_pose  # noqa: E402

PARK = Vector((0.0, 0.0, -1000.0))


# -------------------------------------------------------------------------------------------- scene
class CircuitStage:
    def __init__(self, samples):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "data/blend/circuit.blend"))
        self.sc = sc = bpy.context.scene
        cycles_preset(sc, w=360, h=640, samples=samples)
        sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0
        sc.render.fps = S.FPS
        self.cam = bpy.data.objects.new("PKC_Cam", bpy.data.cameras.new("PKC_Cam"))
        sc.collection.objects.link(self.cam)
        self.cam.data.clip_start = 0.05; self.cam.data.clip_end = 6000; sc.camera = self.cam
        self.sun = golden_hour(sc)
        self.preset = None
        self.roots = {}
        for pid, (u, c) in S.DRIVERS.items():
            self.roots[pid] = make_kart(sc, pid, u, c, pid)
        setup_passes(sc)
        for r in self.roots.values():
            tag_kart(r)
            place(r, PARK, 0.0)

    def set_preset(self, name):
        """A named lookdev preset, or an explicit (elevation, azimuth, sun strength, sky strength)."""
        if name != self.preset:
            el, az, ss, sk = PRESETS[name] if isinstance(name, str) else name
            self.sun = golden_hour(self.sc, elevation_deg=el, azimuth_deg=az, sun_strength=ss, sky_strength=sk)
            self.preset = name

    def ground(self, plan):
        """Real ground height, pitch and roll under every visible kart (raycasts onto the circuit only:
        karts are parked far below while casting). Lightly smoothed so kerbs read as bumps, not jitter."""
        for r in self.roots.values():
            place(r, PARK, 0.0)
        bpy.context.view_layer.update()
        out = {}
        for pid, rows in plan.karts.items():
            vis = plan.visible[pid]
            g = np.zeros((len(rows), 3))
            g[:, 0] = rows[:, 2]
            for i in np.flatnonzero(vis):
                try:
                    g[i] = ground_pose(self.sc, float(rows[i, 0]), float(rows[i, 1]), float(rows[i, 3]))
                except (ZeroDivisionError, TypeError):          # off the mesh: keep the track height
                    g[i] = (rows[i, 2], 0.0, 0.0)
            if vis.sum() > 4 and len(plan.frames) > 1:
                dt = float(plan.frames[1] - plan.frames[0]) / S.FPS
                for k in range(3):
                    g[vis, k] = zero_phase(g[vis, k], dt, 0.02)
            out[pid] = g
        return out

    def pose(self, plan, ground, i):
        shown = []
        for pid, r in self.roots.items():
            rows = plan.karts.get(pid)
            vis = rows is not None and bool(plan.visible[pid][i])
            for o in [r] + list(r.children_recursive):
                o.hide_render = not vis
            if not vis:
                place(r, PARK, 0.0)
                continue
            x, y, _, yaw, dz, dp, dr, wheel, steer, lean = rows[i]
            z, pitch, roll = ground[pid][i]
            place(r, Vector((x, y, z + dz)), yaw, pitch + dp, roll + dr)
            pose_wheels(r, distance=float(wheel), steer=float(steer))
            h = bpy.data.objects.get(f"KART.{pid}.helmet")
            if h is not None:
                h.rotation_euler = (0.0, float(lean), 0.0)
            shown.append(r)
        loc, tgt, lens = plan.cam[i, :3], plan.cam[i, 3:6], plan.cam[i, 6]
        q = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y")
        p, yw, rl = plan.cam_rot[i]
        q = q @ Euler((p, yw, rl), "XYZ").to_quaternion()
        self.cam.location = Vector(loc)
        self.cam.rotation_mode = "QUATERNION"; self.cam.rotation_quaternion = q
        self.cam.data.lens = float(lens)
        bpy.context.view_layer.update()
        return shown


# --------------------------------------------------------------------------------------------- frame
def screen(sc, cam, p):
    v = world_to_camera_view(sc, cam, Vector(p))
    return [round(v.x * sc.render.resolution_x, 2), round((1 - v.y) * sc.render.resolution_y, 2), round(v.z, 3)]


def view_projection(sc, cam):
    dg = bpy.context.evaluated_depsgraph_get()
    P = cam.calc_matrix_camera(dg, x=sc.render.resolution_x, y=sc.render.resolution_y)
    return [list(r) for r in (P @ cam.matrix_world.inverted())]


def compact_passes(base):
    from pkc_look.frames import load_frame
    fr = load_frame(base)
    np.savez_compressed(base + "_p.npz", depth=np.minimum(fr["depth"], 6.0e4).astype(np.float16),
                        obj=np.rint(fr["obj"]).astype(np.int16), mat=np.rint(fr["mat"]).astype(np.uint8),
                        glossy=(fr["glossy"] if fr["glossy"] is not None else np.zeros(fr["depth"].shape + (3,)))
                        .astype(np.float16))
    os.remove(base + ".exr")


def load_compact(base):
    from PIL import Image
    p = np.load(base + "_p.npz")
    depth = p["depth"].astype(np.float32)
    depth[depth >= 6.0e4] = 1e10                                   # sky
    with open(base + ".json") as f:
        meta = json.load(f)
    beauty = np.asarray(Image.open(base + ".png").convert("RGB"), dtype=np.float32) / 255.0
    return dict(beauty=beauty, depth=depth, obj=p["obj"].astype(np.float32), mat=p["mat"].astype(np.float32),
                glossy=p["glossy"].astype(np.float32), meta=meta)


def stylise_frame(base, prev):
    from PIL import Image
    from pkc_look.pixelart import load_look, stylise
    fr = load_compact(base)
    rgb, idx = stylise(fr["beauty"], fr["depth"], fr["obj"], fr["mat"], fr["glossy"], fr["meta"], load_look(), prev=prev)
    Image.fromarray(rgb).save(base + "_px.png")
    np.savez_compressed(base + "_ix.npz", idx=idx.astype(np.uint16))
    return idx


# ---------------------------------------------------------------------------------------------- main
def render_plan(stage, plan, out, force=False):
    sc, cam = stage.sc, stage.cam
    d = os.path.join(out, plan.name); os.makedirs(d, exist_ok=True)
    stage.set_preset(plan.preset)
    todo = [i for i, f in enumerate(plan.frames) if force or not os.path.exists(os.path.join(d, f"f{f:05d}_px.png"))]
    if not todo:
        print(f"[anim] {plan.name}: all {len(plan.frames)} frames done", flush=True)
        return
    ground = stage.ground(plan)
    prev = None
    t0 = time.time(); done = 0
    for i, f in enumerate(plan.frames):
        base = os.path.join(d, f"f{f:05d}")
        if i not in todo:
            ix = base + "_ix.npz"
            prev = np.load(ix)["idx"].astype(np.int64) if os.path.exists(ix) else None
            continue
        sc.frame_current = int(f)
        shown = stage.pose(plan, ground, i)
        meta = frame_meta(sc, cam, stage.sun, shown, look_overrides=plan.look_overrides)
        meta["t"] = round(float(plan.t[i]), 4)
        meta["view_proj"] = view_projection(sc, cam)
        meta["camera"]["matrix_world"] = [list(r) for r in cam.matrix_world]
        meta["anchors"] = {f"kart:{r['pkc_participant_id']}": screen(sc, cam, bpy.data.objects[f"{r.name}.tag_anchor"]
                                                                     .matrix_world.translation) for r in shown}
        meta["kart_pose"] = {r["pkc_participant_id"]: [list(r.matrix_world.translation), r.rotation_euler.z,
                                                       float(plan.karts[int(r["pkc_participant_id"])][i, 7])]
                             for r in shown}
        if plan.sim_t is not None:
            meta["sim_t"] = round(float(plan.sim_t[i]), 4)
        render_with_passes(sc, base, meta)
        compact_passes(base)
        prev = stylise_frame(base, prev)
        done += 1
        el = time.time() - t0
        print(f"[anim] {plan.name} f{f:05d} ({done}/{len(todo)})  {el / done:.1f}s/frame  "
              f"eta {el / done * (len(todo) - done) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots", nargs="+", help="shot names (pkc_anim.shots.PLANS) or 'all'")
    ap.add_argument("--step", type=int, default=1, help="render every Nth frame (preview: 5 -> 12 fps)")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--out", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--frames", default=None, help="global frame range a:b (inclusive a, exclusive b)")
    a = ap.parse_args()
    names = list(S.PLANS) if a.shots == ["all"] else a.shots
    out = a.out or os.path.join(ROOT, "renders/anim" if a.step == 1 else "renders/anim_preview")
    stage = CircuitStage(a.samples)
    for name in names:
        p = S.plan(name)
        keep = p.frames[p.frames % a.step == 0]
        if a.frames:
            lo, hi = (int(x) for x in a.frames.split(":"))
            keep = keep[(keep >= lo) & (keep < hi)]
        render_plan(stage, p.window(keep), out, force=a.force)


if __name__ == "__main__":
    main()
