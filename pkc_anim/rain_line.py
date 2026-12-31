"""Reel "Which line in rain?": the hairpin of pkc_anim/pass_choice.py in heavy rain. A racing line, B wide outside, C tight inside.
Only the chase is rendered frame by frame. From T_TOP the world stands still: one plate, one kart mask, and the lines are drawn by pkc_trailer/rain_line.py.

    .venv/bin/python -I pkc_anim/rain_line.py [--times 0,3 | --part 0/2] [--threads 2] [--samples 10] [--scale .6667] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, random, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402
from pkc_anim.pass_choice import lin, ss  # noqa: E402

FPS, DUR, T_RISE, T_TOP = 30, 326 / 30, 2.3, 3.0
PTS = {
    "A": [(6.8, -90), (6.8, -34), (7.2, -26), (8.2, -14), (7.5, -3.5), (4.7, 3.0), (0, 4.3), (-4.7, 3.0), (-7.5, -3.5), (-8.4, -14), (-8.4, -45)],
    "B": [(8.1, -90), (8.1, -34), (8.6, -26), (9.6, -14), (9.75, -4), (9.2, 3.2), (6.6, 7.0), (0, 9.6), (-6.6, 7.0), (-9.2, 3.2), (-9.8, -4), (-9.9, -14), (-9.9, -45)],
    "C": [(5.5, -90), (5.5, -34), (5.0, -26), (4.0, -14), (3.85, -4), (3.75, .4), (2.6, 2.75), (0, 3.55), (-2.6, 2.75), (-3.75, .4), (-4.0, -4), (-4.5, -14), (-5.4, -45)],
}
PC.LINES = {k: PC.spline(v) for k, v in PTS.items()}
START = -10.0 - 9.6 * T_RISE - 9.6 * (T_TOP - T_RISE) / 2 - 1.2


def ykart(t):
    d = T_TOP - T_RISE; u = min(max(t - T_RISE, 0), d); return START + 9.6 * min(t, T_RISE) + 9.6 * u - 9.6 * u * u / (2 * d)


def wet(m, dark, r0, r1, scale):
    """Turn a dry material into a wet one: darker, puddles of low roughness, no grain."""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; g = nt.nodes.new("ShaderNodeNewGeometry"); z = nt.nodes.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = scale; z.inputs["Detail"].default_value = 3; nt.links.new(g.outputs["Position"], z.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .42, .58, r0, r1; nt.links.new(z.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
    for n in ("Base Color", "Normal"):
        [nt.links.remove(k) for k in list(b.inputs[n].links)]
    b.inputs["Base Color"].default_value = (*lin(dark), 1); b.inputs["Specular IOR Level"].default_value = .8


def build():
    S = PC.build(); sc = S[0]; D = bpy.data; wet(D.materials["asphalt"], "#262C39", .05, .30, .33); wet(D.materials["rubber"], "#07080B", .03, .10, 1)
    for n, c in (("grass", "#1F6A33"), ("grass2", "#2A7C3B"), ("sand", "#A87C4C")):
        nt = D.materials[n].node_tree
        for q in nt.nodes:
            if q.type == "MIX":
                q.inputs[6].default_value = (*lin(c), 1); q.inputs[7].default_value = (*[v * .7 for v in lin(c)], 1)
    # the dry line, dark with rubber: the hint for who looks closely
    P, _ = PC.LINES["A"]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; q = np.stack([-t[:, 1], t[:, 0]], 1); m = D.materials.new("groove"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin("#11141B"), 1); b.inputs["Roughness"].default_value = .05; PC.strip("groove", P + q * .75, P - q * .75, .003, [m])
    for o in list(D.objects):
        if o.name.startswith("skid"):
            o.hide_render = True
    sun = D.objects["sun"]; sun.data.energy = 2.6; sun.data.color = (.80, .88, 1); sun.data.angle = .5
    e = [n for n in sc.world.node_tree.nodes if n.type == "VALTORGB"][0].color_ramp.elements
    for k, c in zip(e, ("#F2A45C", "#B9788A", "#64699E", "#3A4A7C", "#1B2650")):
        k.color = (*lin(c), 1)
    # floodlights: they make the wet track shine
    f = PC.mat("flood", "#FFF3D2", .4, emit=14); pole = PC.mat("pole", "#20263F", .5); it = []
    for x, y in ((-21, 23), (21, 23), (-10, 41), (10, 41), (17.5, -30), (-17.5, -30)):
        it += [(x, y, 7, .4, .4, 14, 1)] + [(x + i * .95, y - .3, 14 + j * .95, .8, .3, .8, 0) for i in (-1, 0, 1) for j in (0, 1)]
        a = D.lights.new("fl", "SPOT"); a.energy = 5200; a.color = (1, .93, .78); a.spot_size = 1.5; a.shadow_soft_size = .6; o = D.objects.new("fl", a); o.location = (x, y - 1, 14); o.rotation_euler = (Vector((x * .25, 0 if y > 0 else y + 14, 0)) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    PC.cubes("floods", it, [f, pole])
    for o in D.objects:                                                                                    # one kart only
        r = o
        while r.parent:
            r = r.parent
        if r == S[3]:
            o.hide_render = True
    rnd = random.Random(4); w = PC.mat("spray", "#DCE9F7", .3, emit=.25); dr = []
    for i in range(150):
        s = rnd.uniform(.02, .06); dr.append((PC.cubes(f"spray{i}", [(0, 0, 0, s, s, s, 0)], [w]), rnd.choice((-1, 1)), rnd.random(), rnd.gauss(0, .5), rnd.uniform(1.1, 2.9), rnd.uniform(2.2, 5.5)))
    return (*S, dr)


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines, dr = S; y = ykart(t); up = ss((t - T_RISE) / (T_TOP - T_RISE)); sl = 1 - up; big = 1 + .45 * up; wob = (math.sin(t * 5.3) * .03 + math.sin(t * 9.1) * .012) * sl; bump = .008 * math.sin(t * 61) * sl
    place(you, (6.8, y, abs(bump)), wob, roll=bump); you.scale = (big,) * 3; pose_wheels(you, y, -wob * 5)
    for o, sd, ph, vx, vz, vy in dr:                                                                       # water thrown up by the rear wheels
        a = (t * 1.9 + ph) % 1; q = a * .62; o.location = (6.8 + sd * .55 * big + vx * q * 1.6, y - .75 * big - vy * q * (.35 + .65 * sl), max(.12 + vz * q - 4.9 * q * q, .03)); k = (1 - a * .75) * big; o.scale = (k,) * 3; o.rotation_euler = (a * 5, a * 7, ph)
    c0, l0 = Vector((6.8 + .10 * math.sin(t * 2), y - 3.5 - .12 * t, 1.75)), Vector((6.5, y + 6, .85)); c1, l1 = Vector((5.0, -27, 33)), Vector((.4, -.2, 0))
    cam.location = c0.lerp(c1, up) + Vector((0, 0, 5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25 + 25 * up
    for k, obs in lines.items():
        P, s = PC.LINES[k]; n = P[:, 1].argmax(); at = lambda v: float(np.interp(v, P[:n, 1], s[:n])); h = at(-10.0)    # noqa: E731
        for o in obs:
            o.hide_render = t >= T_TOP; o["head"], o["tail"], o["flow"], o["power"] = h, at(y - 9) * sl, t * 4.0, 1.0; o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"t": t, "you": W((6.8, y, 1.2)), "ground": [[p, W((*p, 0))[:2]] for p in ((-10, -10), (10, -10), (10, 9), (-10, 9))]}


def main(build=build, pose=pose, top=T_TOP, out="renders/rain_line", exposure=.4, karts=(2,)):
    ap = argparse.ArgumentParser(); ap.add_argument("--times"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, out)); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transparent_max_bounces = 12; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = exposure
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/")); last = round(top * FPS); fr = [round(float(x) * FPS) for x in a.times.split(",")] if a.times else range(i, last + 1, n)
    for f in fr:
        p = os.path.join(a.out, f"f_{f:04d}")
        if os.path.exists(p + ".json") and not a.times:
            continue
        t0 = time.time(); j = pose(S, top if f == last else f / FPS); r.filepath = p + ".jpg"
        if f == last:
            c.samples = 64; r.resolution_x, r.resolution_y = 1080, 1920
        bpy.ops.render.render(write_still=True)
        if f == last:                                                                                      # mask of the kart: the lines pass under it
            for o in bpy.data.objects:
                q = o
                while q.parent:
                    q = q.parent
                if q not in [S[k] for k in karts] and o.type == "MESH":
                    o.hide_render = True
            c.samples = 8; r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.filepath = os.path.join(a.out, "kart.png"); bpy.ops.render.render(write_still=True)
        json.dump(j, open(p + ".json", "w")); print(f"[rain] {f} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
