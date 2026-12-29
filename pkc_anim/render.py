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
from pkc_render.lighting import cycles_preset, golden_hour, moonlight  # noqa: E402
from pkc_render.lookdev import PRESETS  # noqa: E402
from pkc_render.passes import frame_meta, render_with_passes, setup_passes, tag_kart  # noqa: E402
from pkc_render.test_kart import ground_pose  # noqa: E402

PARK = Vector((0.0, 0.0, -1000.0))


# -------------------------------------------------------------------------------------------- scene
class Stage:
    """The circuit scene with every kart (built once; `drivers` {pid: (username, colour)}, default the 29
    example karts), optional props (pkc_render.props spec), plus the dark void stage of the hook and the
    prize (built on first use, in the same file)."""

    def __init__(self, samples, drivers=None, props=None):
        self.samples = samples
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
        for pid, (u, c) in (drivers or S.DRIVERS).items():
            self.roots[pid] = make_kart(sc, pid, u, c, pid)
        setup_passes(sc)
        for r in self.roots.values():
            tag_kart(r)
            place(r, PARK, 0.0)
        veh = bpy.data.collections.get("circuit_vehicles")      # parked scenery cars: the track is empty
        if veh is not None:
            for o in veh.all_objects:
                o.hide_render = True
        from pkc_render.storyboard import slot_glow
        fx = bpy.data.collections.new("FX"); sc.collection.children.link(fx)
        self.glow = slot_glow(fx); self.glow.hide_render = True
        li = bpy.data.lights.new("FX_BEAM", "POINT"); li.color = (0.35, 1.0, 0.95); li.shadow_soft_size = 0.6
        self.beam = bpy.data.objects.new("FX_BEAM", li); fx.objects.link(self.beam); self.beam.hide_render = True
        li = bpy.data.lights.new("FX_FILL", "SPOT"); li.color = (1.0, 0.90, 0.80); li.shadow_soft_size = 0.8; li.spot_size = 0.95; li.spot_blend = 1.0
        self.fill = bpy.data.objects.new("FX_FILL", li); fx.objects.link(self.fill); self.fill.hide_render = True
        self.void = None
        self.objects, self.away = {}, []
        if props:
            from pkc_render.props import build
            self.objects = build(props, fx)

    # ------------------------------------------------------------------------------------- stages
    def stage_for(self, plan):
        if plan.scene == "void":
            if self.void is None:
                from pkc_render.storyboard import build_void
                vs, vcam, kart, tro, lk, lp, floor = build_void()
                vs.cycles.samples = self.samples
                vs.cycles.pixel_filter_type = "BOX"; vs.cycles.filter_width = 1.0
                vs.render.fps = S.FPS
                li = bpy.data.lights.new("PRIZE_SWEEP", "AREA"); li.color = (1.0, 0.85, 0.55); li.size = 0.25
                sw = bpy.data.objects.new("PRIZE_SWEEP", li); vs.collection.objects.link(sw)
                sw.visible_glossy = True
                self.void = dict(sc=vs, cam=vcam, roots={101: kart}, trophy=tro, floor=floor, sweep=sw,
                                 key=lk[1], keys={"kart": lk[1], "prize": lp[0]})
            v = self.void
            return v["sc"], v["cam"], v["roots"]
        return self.sc, self.cam, self.roots

    def set_preset(self, name):
        """A named lookdev preset, or an explicit (elevation, azimuth, sun strength, sky strength)."""
        if name != self.preset:
            if name[0] == "night":
                self.sun = moonlight(self.sc, *name[1:])
            else:
                el, az, ss, sk = PRESETS[name] if isinstance(name, str) else name
                self.sun = golden_hour(self.sc, elevation_deg=el, azimuth_deg=az, sun_strength=ss, sky_strength=sk)
            self.preset = name

    def ground(self, plan, roots):
        """Real ground height, pitch and roll under every visible kart (raycasts onto the circuit only:
        karts are parked far below while casting). Lightly smoothed so kerbs read as bumps, not jitter.
        Plans with raycast=False (void stage) give the final height in the z column."""
        out = {}
        if not plan.raycast:
            for pid, rows in plan.karts.items():
                out[pid] = np.stack([rows[:, 2], np.zeros(len(rows)), np.zeros(len(rows))], 1)
            return out
        for r in roots.values():
            place(r, PARK, 0.0)
        for o in self.objects.values():
            o.parent = None; o.location = PARK
        bpy.context.view_layer.update()
        for pid, rows in plan.karts.items():
            vis = plan.visible[pid]
            g = np.zeros((len(rows), 3))
            g[:, 0] = rows[:, 2]
            cache = {}
            for i in np.flatnonzero(vis):
                key = (round(float(rows[i, 0]), 3), round(float(rows[i, 1]), 3), round(float(rows[i, 3]), 3))
                if key not in cache:                      # parked grid karts: one raycast, not one per frame
                    try:
                        cache[key] = ground_pose(self.sc, *key)
                    except (ZeroDivisionError, TypeError):    # off the mesh: keep the track height
                        cache[key] = (rows[i, 2], 0.0, 0.0)
                    if abs(cache[key][0] - rows[i, 2]) > 2.0:       # under a gantry the ray stops on its roof
                        cache[key] = (rows[i, 2], 0.0, 0.0)
                g[i] = cache[key]
            if vis.sum() > 4 and len(plan.frames) > 1 and len(cache) > 4:
                dt = float(plan.frames[1] - plan.frames[0]) / S.FPS
                for k in range(3):
                    g[vis, k] = zero_phase(g[vis, k], dt, 0.02)
            out[pid] = g
        return out

    # -------------------------------------------------------------------------------------- frame
    def pose(self, plan, ground, i, sc, cam, roots):
        P = plan.props
        shown = []
        for pid, r in roots.items():
            rows = plan.karts.get(pid)
            vis = rows is not None and bool(plan.visible[pid][i])
            if plan.scene == "void":
                vis = vis and P.get("show", {}).get("kart", True)
            for o in [r] + list(r.children_recursive):
                o.hide_render = not vis
            if not vis:
                place(r, PARK, 0.0)
                continue
            x, y, _, yaw, dz, dp, dr, wheel, steer, lean = rows[i]
            z, pitch, roll = ground[pid][i]
            place(r, Vector((x, y, z + dz)), yaw, pitch + dp, roll + dr)
            r.scale = tuple(P["kart_scale"][pid][i]) if pid in P.get("kart_scale", {}) else (1.0, 1.0, 1.0)
            pose_wheels(r, distance=float(wheel), steer=float(steer))
            h = bpy.data.objects.get(f"{r.name}.helmet")
            if h is not None:
                hy = float(P["helmet_yaw"][pid][i]) if pid in P.get("helmet_yaw", {}) else 0.0
                h.rotation_euler = (0.0, float(lean), hy)
            for part, gone in P.get("hide_parts", {}).get(pid, {}).items():      # e.g. a wheel that came off
                if bool(gone[i]):
                    bpy.data.objects[f"{r.name}.{part}"].hide_render = True
            shown.append(r)
        for name, o in self.objects.items():
            v = P.get("objects", {}).get(name)
            o.hide_render = bool(v is None or v[i][7] < 0.5)
            rider = P.get("ride", {}).get(name); on = bpy.data.objects[f"KART.{rider}.chassis"] if rider else None       # bolted on a kart: its row is in the frame of the chassis
            if o.parent is not on:
                o.parent = on; o.matrix_parent_inverse.identity()
            if not o.hide_render:
                x, y, z, rx, ry, rz, sc_ = v[i][:7]
                if name not in ("plants", "wood", "sea", "garage") or i == 0 or tuple(o.location) != (x, y, z):      # touching a big mesh makes Cycles build it again
                    o.location = (x, y, z); o.rotation_euler = (rx, ry, rz); o.scale = (sc_,) * 3
                if name in P.get("shape", {}):                                       # a mesh that moves: an animal, a tank track
                    from pkc_render.xmas_props import reshape
                    reshape(o, P["shape"][name][i])
                if name in P.get("object_scale", {}):                                # squash and stretch of a prop
                    o.scale = tuple(sc_ * float(k) for k in P["object_scale"][name][i])
        for name in self.away:                          # scenery the last plan did without
            bpy.data.objects[name].hide_render = False
        self.away = [o.name for n in P.get("hide_scene", ()) for o in bpy.data.collections[n.split(":")[1]].all_objects if not o.hide_render]
        for name in self.away:
            bpy.data.objects[name].hide_render = True
        for name, e in P.get("lights", {}).items():
            bpy.data.objects[name].data.energy = float(e[i])
        if plan.scene == "void":
            v = self.void; show = P.get("show", {})
            v["trophy"].hide_render = not show.get("trophy", False)
            v["floor"].hide_render = not show.get("floor", True)
            for o in bpy.data.objects:
                if o.name.startswith(("HOOK_", "PRIZE_")) and o.type == "LIGHT":
                    o.hide_render = (o.name.startswith("HOOK_") and not show.get("kart", True)) or \
                                    (o.name.startswith("PRIZE_") and not show.get("trophy", False))
            v["trophy"].rotation_euler = (0.0, 0.0, float(P["trophy_yaw"][i]) if "trophy_yaw" in P else 0.0)
            if "sweep" in P:
                x, y, z, e = P["sweep"][i]
                v["sweep"].location = (x, y, z); v["sweep"].data.energy = float(e)
                aim_at = v["trophy"].location + Vector((0, 0, 0.6))
                v["sweep"].rotation_euler = (aim_at - Vector((x, y, z))).to_track_quat("-Z", "Y").to_euler()
            else:
                v["sweep"].data.energy = 0.0
        else:
            g = P.get("slot_glow")
            self.glow.hide_render = g is None
            if g is not None:
                x, y, z, yw, e = g[i]
                self.glow.location = (x, y, z); self.glow.rotation_euler = (0.0, 0.0, yw)
                em = self.glow.active_material.node_tree.nodes.get("Emission")
                if em is not None:
                    em.inputs["Strength"].default_value = float(e)
            b = P.get("beam_light")
            self.beam.hide_render = b is None or float(b[i][3]) <= 0.0
            if b is not None:
                self.beam.location = tuple(b[i][:3]); self.beam.data.energy = float(b[i][3])
        loc, tgt, lens = Vector(plan.cam[i, :3]), Vector(plan.cam[i, 3:6]), plan.cam[i, 6]
        roll = 0.0
        if plan.mount is not None:                      # on-board: rigid on the rendered chassis (bumps, kerbs)
            bpy.context.view_layer.update()             # the chassis matrix must be this frame's
            pid, cl, ll = plan.mount
            M = bpy.data.objects[f"KART.{pid}.chassis"].matrix_world
            loc, tgt = M @ Vector(cl[i]), M @ Vector(ll[i])
            roll = -(M.to_euler("ZXY").y)
        q = (tgt - loc).to_track_quat("-Z", "Y")
        if plan.scene != "void":                        # a soft lamp above the camera, so that faces read against the moon
            g = float(P["fill_light"][i]) if P.get("fill_light") is not None else 0.0; at = loc + Vector((0, 0, 1.3)); away = tgt - at
            self.fill.hide_render = g <= 0.0; self.fill.location = at; self.fill.rotation_euler = away.to_track_quat("-Z", "Y").to_euler(); self.fill.data.energy = g * 4 * np.pi * away.length_squared
        p, yw, rl = plan.cam_rot[i]
        q = q @ Euler((p, yw, rl + roll), "XYZ").to_quaternion()
        cam.location = loc
        cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q
        cam.data.lens = float(lens)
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
    sc, cam, roots = stage.stage_for(plan)
    d = os.path.join(out, plan.name); os.makedirs(d, exist_ok=True)
    if plan.scene != "void":
        stage.set_preset(plan.preset)
    todo = [i for i, f in enumerate(plan.frames) if force or not os.path.exists(os.path.join(d, f"f{f:05d}_px.png"))]
    if not todo:
        print(f"[anim] {plan.name}: all {len(plan.frames)} frames done", flush=True)
        return
    ground = stage.ground(plan, roots)
    prev = None
    t0 = time.time(); done = 0
    for i, f in enumerate(plan.frames):
        base = os.path.join(d, f"f{f:05d}")
        if i not in todo:
            ix = base + "_ix.npz"
            prev = np.load(ix)["idx"].astype(np.int64) if os.path.exists(ix) else None
            continue
        sc.frame_current = int(f)
        shown = stage.pose(plan, ground, i, sc, cam, roots)
        key = stage.sun if plan.scene != "void" else stage.void["keys"]["kart" if plan.props.get("show", {}).get("kart") else "prize"]
        meta = frame_meta(sc, cam, key, shown, look_overrides=plan.look_overrides)
        if plan.scene == "void" or "objects" in plan.props:
            from pkc_render.passes import CLASS_INDEX
            meta["class_index"].update({str(CLASS_INDEX[k]): k for k in ("prize", "fx", "void")})
        meta["t"] = round(float(plan.t[i]), 4)
        meta["view_proj"] = view_projection(sc, cam)
        meta["camera"]["matrix_world"] = [list(r) for r in cam.matrix_world]
        meta["anchors"] = {f"kart:{r['pkc_participant_id']}": screen(sc, cam, bpy.data.objects[f"{r.name}.tag_anchor"]
                                                                     .matrix_world.translation) for r in shown}
        meta["kart_pose"] = {r["pkc_participant_id"]: [list(r.matrix_world.translation), r.rotation_euler.z,
                                                       float(plan.karts[int(r["pkc_participant_id"])][i, 7])]
                             for r in shown}
        for name, pts in plan.props.get("points", {}).items():
            meta["anchors"][name] = screen(sc, cam, pts[i])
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
    ap.add_argument("--reel", default="trailer", choices=("trailer", "formation", "race1", "race1_clear", "race1_part2", "race2_open", "race2_pick", "race2_more", "race2_part1", "race2_part2", "race3_part1", "race3_robot", "race3_jungle", "race4_open", "race4_part1", "race4_part2", "race5_open", "race5_part1", "race5_part2"))
    ap.add_argument("--at", default=None, help="only these places of each shot, 0..1 separated by commas (to check a shot on stills)")
    ap.add_argument("--near", type=int, default=0, help="race1_clear: skip positions with a rendered one this near (twelfths of a frame)")
    ap.add_argument("--threads", type=int, default=0, help="Cycles threads (several processes at once: 1 each)")
    ap.add_argument("--bounces", type=int, default=0, help="diffuse bounces (0: as in the scene)")
    ap.add_argument("--prefilter", default="ACCURATE", choices=("ACCURATE", "FAST"), help="denoiser guides: FAST takes a third off every frame, the pixel-art result looks the same")
    a = ap.parse_args()
    if a.reel == "formation":
        from pkc_anim import formation as F
        every, get, sub = list(F.PLANS), F.plan, "formation/"
        stage = Stage(a.samples, F.DRIVERS, F.PROPS)
    elif a.reel == "race1":
        from pkc_anim import race1 as F
        every, get, sub = list(F.PLANS), F.plan, "race1/"
        stage = Stage(a.samples, F.DRIVERS, F.PROPS)
    elif a.reel == "race1_part2":
        from pkc_anim import race1_part2 as F
        every, get, sub = list(F.PLANS), F.plan, "race1_part2/"
        stage = Stage(a.samples, F.DRIVERS, F.PROPS)
    elif a.reel in ("race2_part1", "race2_part2", "race3_part1", "race3_robot", "race3_jungle", "race4_open", "race4_part1", "race4_part2", "race5_open", "race5_part1", "race5_part2"):
        if a.reel == "race2_part1":
            from pkc_anim import race2_part1 as F
        elif a.reel == "race2_part2":
            from pkc_anim import race2_part2 as F
        elif a.reel == "race3_robot":
            from pkc_anim import race3_robot as F
        elif a.reel == "race4_part1":
            from pkc_anim import race4_part1 as F
        elif a.reel == "race4_part2":
            from pkc_anim import race4_part2 as F
        elif a.reel == "race5_part1":
            from pkc_anim import race5_part1 as F
        elif a.reel == "race5_part2":
            from pkc_anim import race5_part2 as F
        elif a.reel == "race5_open":
            from pkc_anim import race5_open as F
        elif a.reel == "race4_open":
            from pkc_anim import race4_open as F
        elif a.reel == "race3_jungle":
            from pkc_anim import race3_jungle as F
        else:
            from pkc_anim import race3_part1 as F
        every, get, sub = list(F.PLANS), F.plan, a.reel + "/"
        stage = Stage(a.samples, getattr(F, "CAST", F.DRIVERS), F.PROPS)           # CAST: with the doubles
    elif a.reel == "race2_open":
        from pkc_anim import race2_open as F
        from pkc_render.kart_factory import chevron_livery
        every, get, sub = list(F.PLANS), F.plan, "race2_open/"
        stage = Stage(a.samples, F.DRIVERS, F.PROPS)
        chevron_livery(stage.roots[F.MINE], F.CFG["livery"]["lineColor"], "#F4F4F0")
    elif a.reel in ("race2_pick", "race2_more"):
        if a.reel == "race2_pick":
            from pkc_anim import race2_pick as F
        else:
            from pkc_anim import race2_more as F
        every, get, sub = list(F.PLANS), F.plan, a.reel + "/"
        stage = Stage(a.samples, F.DRIVERS, F.PROPS)
        from pkc_render.kart_factory import round_steering_wheel
        round_steering_wheel(stage.roots[F.WHITE])      # nobody's hands are on it
    elif a.reel == "race1_clear":                      # the same shots at the positions the slower cut needs
        from pkc_anim import race1_clear as F
        every, sub = list(F.PLANS), "race1/"
        get = lambda n: F.plan(n, F.missing(n, a.out, a.near))    # noqa: E731
        a.out = a.out or os.path.join(ROOT, "renders/race1/anim_clear"); F.reuse(os.path.join(ROOT, "renders/race1/anim"), a.out, a.shots)
        stage = Stage(a.samples, F.DRIVERS, F.PROPS)
    else:
        every, get, sub = S.all_plans(), S.plan, ""
        stage = Stage(a.samples)
    stage.sc.cycles.denoising_prefilter = a.prefilter
    if a.bounces:
        stage.sc.cycles.diffuse_bounces = a.bounces
    if a.threads:
        stage.sc.render.threads_mode = "FIXED"; stage.sc.render.threads = a.threads
    names = every if a.shots == ["all"] else a.shots
    out = a.out or os.path.join(ROOT, "renders", sub + ("anim" if a.step == 1 else "anim_preview"))
    for name in names:
        p = get(name)
        keep = p.frames[p.frames % a.step == 0]
        if a.frames:
            lo, hi = (int(x) for x in a.frames.split(":"))
            keep = keep[(keep >= lo) & (keep < hi)]
        if a.at:
            keep = p.frames[[int(round(float(x) * (len(p.frames) - 1))) for x in a.at.split(",")]]
        render_plan(stage, p.window(keep), out, force=a.force)


if __name__ == "__main__":
    main()
