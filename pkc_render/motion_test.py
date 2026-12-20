"""M2 temporal-stability test: a short chase shot (3 karts at racing speed on the pit straight),
rendered with passes and run through the pixel-art post frame by frame (with hysteresis).

    .venv/bin/python pkc_render/motion_test.py      # env: PKC_FRAMES (48), PKC_PRESET (back), PKC_SAMPLES (32)

Outputs renders/motion_test/: frames/, raw.mp4, pixel.mp4, side_by_side.mp4 (raw | pixel art, 60 fps)
"""
from __future__ import annotations
import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_render.coords import track_pose_blender  # noqa: E402
from pkc_render.kart_factory import make_kart, place, pose_wheels, yaw_from_heading  # noqa: E402
from pkc_render.lighting import cycles_preset, golden_hour  # noqa: E402
from pkc_render.lookdev import PRESETS  # noqa: E402
from pkc_render.passes import frame_meta, render_with_passes, setup_passes, tag_kart  # noqa: E402
from pkc_render.test_kart import KARTS, ground_pose, track  # noqa: E402

OUT = os.environ.get("PKC_OUT", os.path.join(ROOT, "renders/motion_test"))
FPS = 60
# pid -> (start s m, speed m/s, lateral m, weave amplitude m, weave period s)
MOTION = {1: (80.0, 25.0, 2.0, 0.25, 1.7), 2: (70.0, 25.9, -1.8, 0.35, 1.3), 3: (61.0, 26.4, 1.2, 0.30, 1.1)}


def kart_state(pid, t):
    s0, v, lat0, amp, per = MOTION[pid]
    s = s0 + v * t
    lat = lat0 + amp * math.sin(2 * math.pi * t / per + pid)
    dlat = amp * 2 * math.pi / per * math.cos(2 * math.pi * t / per + pid) / v     # d(lat)/ds
    return s, lat, dlat


def main():
    nfr = int(os.environ.get("PKC_FRAMES", 48))
    preset = os.environ.get("PKC_PRESET", "back")
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "data/blend/circuit.blend"))
    sc = bpy.context.scene
    cycles_preset(sc, w=360, h=640, samples=int(os.environ.get("PKC_SAMPLES", 32)))
    sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0
    sc.render.fps = FPS
    el, az, ss, sk = PRESETS[preset]
    sun = golden_hour(sc, elevation_deg=el, azimuth_deg=az, sun_strength=ss, sky_strength=sk)
    cam = bpy.data.objects.new("PKC_Cam", bpy.data.cameras.new("PKC_Cam")); sc.collection.objects.link(cam)
    cam.data.clip_start = 0.05; cam.data.clip_end = 6000; sc.camera = cam

    # all kart poses first (ground raycasts must not hit karts)
    poses = {pid: [] for pid in MOTION}
    for f in range(nfr):
        t = f / FPS
        for pid in MOTION:
            s, lat, dlat = kart_state(pid, t)
            pos, hd = track_pose_blender(track, s, lat)
            yaw = yaw_from_heading(hd[0], hd[1]) + math.atan(dlat)
            z, pitch, roll = ground_pose(sc, pos[0], pos[1], yaw)
            poses[pid].append((Vector((pos[0], pos[1], z)), yaw, pitch, roll, s, math.atan(dlat) * 2.5))
    roots = {}
    for pid, user, colr, num, *_ in KARTS:
        roots[pid] = make_kart(sc, pid, user, colr, num)
    setup_passes(sc)
    for r in roots.values():
        tag_kart(r)

    rng = np.random.default_rng(7)
    ph = rng.random(6) * 6.28
    fdir = os.path.join(OUT, "frames"); os.makedirs(fdir, exist_ok=True)
    from PIL import Image
    from pkc_look.frames import load_frame
    from pkc_look.pixelart import load_look, stylise, upscale
    look = load_look(); prev = None
    cam_pos = None
    t0 = time.time()
    for f in range(nfr):
        t = f / FPS
        for pid, r in roots.items():
            loc, yaw, pitch, roll, s, steer = poses[pid][f]
            place(r, loc, yaw, pitch, roll)
            pose_wheels(r, distance=s, steer=steer)
        bpy.context.view_layer.update()
        # chase camera on kart 2: offset behind/right/up in the kart frame, a little lag + speed shake
        r = roots[2]
        loc, yaw = poses[2][f][0], poses[2][f][1]
        Rz = Matrix.Rotation(yaw, 3, "Z")
        want = loc + Rz @ Vector((0.9, -3.4, 1.15))
        cam_pos = want if cam_pos is None else cam_pos.lerp(want, 0.35)
        shake = Vector((0.012 * math.sin(31 * t + ph[0]) + 0.006 * math.sin(57 * t + ph[1]),
                        0.0, 0.010 * math.sin(43 * t + ph[2]) + 0.005 * math.sin(71 * t + ph[3])))
        cam.location = cam_pos + Rz @ shake
        tgt = loc + Rz @ Vector((0.0, 1.2, 0.45))
        q = (tgt - cam.location).to_track_quat("-Z", "Y")
        cam.rotation_euler = (q @ Euler((0, 0, 0.004 * math.sin(37 * t + ph[4]))).to_quaternion()).to_euler()
        cam.data.lens = 32
        sc.frame_current = f
        bpy.context.view_layer.update()
        base = os.path.join(fdir, f"f{f:04d}")
        render_with_passes(sc, base, frame_meta(sc, cam, sun, roots.values()))
        fr = load_frame(base)
        rgb, prev = stylise(fr["beauty"], fr["depth"], fr["obj"], fr["mat"], fr["glossy"], fr["meta"], look, prev=prev)
        Image.fromarray(upscale(rgb, look["upscale"])).save(base + "_px.png")
        Image.open(base + ".png").convert("RGB").resize((1080, 1920), Image.NEAREST).save(base + "_raw.png")
        os.remove(base + ".exr")
        print(f"[motion] frame {f + 1}/{nfr}  {time.time() - t0:.0f}s", flush=True)

    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    for kind in ("px", "raw"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i",
                        os.path.join(fdir, f"f%04d_{kind}.png"), *enc,
                        os.path.join(OUT, "pixel.mp4" if kind == "px" else "raw.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "raw.mp4"), "-i",
                    os.path.join(OUT, "pixel.mp4"), "-filter_complex",
                    "[0:v]scale=540:960:flags=neighbor[a];[1:v]scale=540:960:flags=neighbor[b];[a][b]hstack",
                    *enc, os.path.join(OUT, "side_by_side.mp4")], check=True)


if __name__ == "__main__":
    main()
