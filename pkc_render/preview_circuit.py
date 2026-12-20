"""Low-cost preview stills of the built circuit (golden hour), cameras placed from track data."""
import os, sys, time
import numpy as np
import bpy
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_render.coords import track_point_blender, track_heading_blender
from pkc_render.lighting import golden_hour, cycles_preset

OUT = os.path.join(ROOT, "renders/previews/circuit")
track = np.load(os.path.join(ROOT, "data/track/track.npz"))
N = len(track["centre"])

# (name, station, lateral m, height m, look-at station, look-at height, lens mm)
SHOTS = [
    ("A_pit_straight_kart_height", N - 35, 3.0, 0.9, 40, 0.5, 28),
    ("B_first_chicane_elevated", 530, -14.0, 7.0, 585, 0.0, 30),
    ("C_aerial_parabolica", 2430, -120.0, 70.0, 2560, 0.0, 24),
    ("D_lesmo_trees", 1060, 2.0, 1.6, 1095, 1.0, 26),
]


def place_camera(name, st, lat, up, look_st, look_up, lens):
    cam = bpy.data.objects.get("PKC_Cam") or bpy.data.objects.new("PKC_Cam", bpy.data.cameras.new("PKC_Cam"))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    p = Vector(track_point_blender(track, st % N, lat, up))
    q = Vector(track_point_blender(track, look_st % N, 0.0, look_up))
    cam.location = p
    cam.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.clip_start = 0.05; cam.data.clip_end = 6000
    bpy.context.scene.camera = cam


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "data/blend/circuit.blend"))
    sc = bpy.context.scene
    golden_hour(sc)
    cycles_preset(sc, samples=int(os.environ.get("PKC_SAMPLES", 24)))
    print("denoising:", sc.cycles.use_denoising, getattr(sc.cycles, "denoiser", None))
    os.makedirs(OUT, exist_ok=True)
    only = os.environ.get("PKC_SHOTS")
    for shot in SHOTS:
        if only and shot[0][0] not in only:
            continue
        place_camera(*shot)
        sc.render.filepath = os.path.join(OUT, f"{shot[0]}.png")
        t = time.time(); bpy.ops.render.render(write_still=True)
        print(f"[preview] {shot[0]}: {time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    main()
