"""The animals of the reel "Race 2, part 1" as vertex tables -> data/creatures/{trex,reindeer}.npz

    .venv/bin/python -I tools/bake_creatures.py [--sheet out.png]

Sources, both CC0 by Quaternius (quaternius.com), not in the repository: assets_raw/creatures/Trex.fbx ("Animated
Dinosaurs" pack) and assets_raw/creatures/Stag.gltf ("Ultimate Animated Animals"). Their skeletons are only needed here:
the reel poses the meshes from tables (pkc_render/creatures.py), which is quick and the same in every render process.

trex      v[phase of the walk 0..32, pitch level, jaw 0/1, vertex, 3], metres / 0.8; it looks along +Y like the karts
reindeer  v[phase of the gallop 0..24, vertex, 3], metres; harness and red nose are painted here
"""
from __future__ import annotations
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, "assets_raw/creatures"), os.path.join(ROOT, "data/creatures")
FLIP = np.array([-1.0, -1.0, 1.0])            # both animals look along -Y in their files
# rotation about the lateral axis (degrees, + = nose down) of each bone, per pitch level: roaring, normal, ..., to the tarmac
PITCH = [dict(Torso=-14, Neck=-16, Head=-14), {}, dict(Torso=14, Neck=8, Head=2), dict(Torso=28, Neck=16, Head=4), dict(Torso=40, Neck=26, Head=8), dict(Torso=50, Neck=36, Head=10)]
JAW = 30.0                                    # degrees the skull opens from the lower jaw (which hangs on the neck)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (bpy.ops.import_scene.fbx if path.endswith("fbx") else bpy.ops.import_scene.gltf)(filepath=path)
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def play(arm, clip):
    a = next(x for x in bpy.data.actions if x.name.endswith(clip)); arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    return a


def verts(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.data; c = np.empty(3 * len(me.vertices)); me.vertices.foreach_get("co", c)
        M = np.array(e.matrix_world); out.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(out) * FLIP


def topology(objs):
    faces, mats, names, base = [], [], [], 0
    for o in objs:
        idx = [names.index(m.name) if m.name in names else (names.append(m.name) or len(names) - 1) for m in o.data.materials]
        for p in o.data.polygons:
            faces.append([base + v for v in p.vertices]); mats.append(idx[p.material_index])
        base += len(o.data.vertices)
    size = np.array([len(f) for f in faces])
    return dict(loops=np.concatenate(faces).astype(np.int32), size=size.astype(np.int32), mat=np.array(mats, np.int32), names=np.array(names))


def trex():
    arm = load(os.path.join(SRC, "Trex.fbx")); me = [bpy.data.objects["Trex"]]; play(arm, "Walk"); sc = bpy.context.scene; P = arm.pose.bones

    def turn(bone, deg):
        """Rotate a bone, with its children, about the lateral world axis through its head."""
        if deg:
            W = arm.matrix_world; h = W @ P[bone].head; R = Matrix.Translation(h) @ Matrix.Rotation(np.radians(deg), 4, "X") @ Matrix.Translation(-h)
            P[bone].matrix = W.inverted() @ R @ W @ P[bone].matrix; bpy.context.view_layer.update()
    phases = 16; table = []
    for k in range(phases):
        row = []
        for lev in PITCH:
            for jaw in (0, 1):
                sc.frame_set(1); f = 1 + 32 * k / phases; sc.frame_set(int(f), subframe=f % 1)
                for b in ("BackFoot.R", "BackFoot.L"):
                    P[b].scale = (1.35,) * 3                                     # big cartoon feet
                bpy.context.view_layer.update()
                for b in ("Torso", "Neck", "Head"):
                    turn(b, lev.get(b, 0) - (JAW if jaw and b == "Head" else 0) + (JAW * 0.35 if jaw and b == "Neck" else 0))
                row.append(verts(me))
        table.append(np.array(row).reshape(len(PITCH), 2, -1, 3))
    v = np.array(table); t = topology(me); red = list(t["names"]).index("Red")
    where = np.repeat(t["mat"], t["size"]) == red; mouth = np.unique(t["loops"][where])
    g = {x.name: x.index for x in me[0].vertex_groups}
    foot = {s: [i.index for i in me[0].data.vertices for q in i.groups if q.group == g[f"BackFoot.{s}"] and q.weight > .5] for s in "RL"}
    head = [i.index for i in me[0].data.vertices for q in i.groups if q.group == g["Head"] and q.weight > .5]
    np.savez_compressed(os.path.join(OUT, "trex.npz"), v=v.astype(np.float32), mouth=mouth, foot_r=foot["R"], foot_l=foot["L"], head=head, **t)
    print("trex", v.shape, t["names"])


def reindeer():
    arm = load(os.path.join(SRC, "Stag.gltf")); me = [bpy.data.objects["Stag"], bpy.data.objects["Stag_Horns"]]; sc = bpy.context.scene
    arm.data.pose_position = "REST"; bpy.context.view_layer.update(); rest = verts(me); arm.data.pose_position = "POSE"
    play(arm, "Gallop"); v = []
    for k in range(24):
        f = 12.8 * k / 24; sc.frame_set(int(f), subframe=f % 1); v.append(verts(me))
    t = topology(me); names = list(t["names"]) + ["Harness", "Nose"]; start = np.concatenate([[0], np.cumsum(t["size"])[:-1]])
    c = np.add.reduceat(rest[t["loops"]], start) / t["size"][:, None]; stag = np.arange(len(c)) < len(me[0].data.polygons)
    nose = int(np.argmax(np.where(np.arange(len(rest)) < len(me[0].data.vertices), rest[:, 1], -9)))
    lo, hi = np.percentile(rest[:, 1], 1), rest[nose, 1]
    print("reindeer rest y", lo, hi, "height", rest[:, 2].max())
    np.savez_compressed(os.path.join(OUT, "reindeer.npz"), v=np.array(v, np.float32), rest=rest.astype(np.float32), centre=c.astype(np.float32), body=stag, nose=nose, **{**t, "names": np.array(names)})


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); trex(); reindeer()
