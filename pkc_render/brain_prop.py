"""The brain of the hook as a thing in the world of the karts: the same surface with few faces, matt, a colour per region."""
from __future__ import annotations

import bmesh
import bpy
import numpy as np

from pkc_render import brain as B
from pkc_render.passes import CLASS_INDEX
from pkc_render.storyboard import principled


def brain(name, col):
    parts = [(B.gii(f"{B.SRC}/tpl-fsaverage_hemi-{h}_den-41k_pial.surf.gii"), gulf(h)) for h in "LR"]; V, F, S, n = [], [], [], 0
    for (v, f), s in parts:
        V.append(v.astype(float)); F.append(f + n); S.append(s); n += len(v)
    for v, f, s in (B.cerebellum(-1, 90, 56), B.cerebellum(1, 90, 56)):
        V.append(v); F.append(f + n); S.append(np.clip(s, -1, 1)); n += len(v)
    v, f, s = np.concatenate(V), np.concatenate(F), np.concatenate(S); v = v + [0, 18, -2]; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", (v / 100).astype(np.float32).ravel()); me.loops.add(3 * len(f)); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(f), 3, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); k = np.clip(.62 - .60 * s, .12, 1.0)[:, None]
    c = me.color_attributes.new("hue", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", np.c_[B.rainbow(v - [0, 18, -2]) ** 2.2 * k, np.ones(len(v))].astype(np.float32).ravel())
    m = principled("PKC_Brain", "#FFFFFF", 0.0, .35); N, L = m.node_tree.nodes, m.node_tree.links; a = N.new("ShaderNodeAttribute"); a.attribute_name = "hue"; b = N["Principled BSDF"]; L.new(a.outputs["Color"], b.inputs["Base Color"]); L.new(a.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .55
    me.materials.append(m); o = bpy.data.objects.new(name, me); o.pass_index = CLASS_INDEX["signs"]; col.objects.link(o); return o


def gulf(h):
    return B.gii(f"{B.SRC}/tpl-fsaverage_hemi-{h}_den-41k_sulc.shape.gii")[0].ravel()


BUILDERS = {"brain": brain}
