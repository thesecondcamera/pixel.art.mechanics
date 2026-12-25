"""The liveries of the website's garage on the rendered karts.

Lines, shapes, helmet designs, rims and tyre bands are the shaders of the website's src/kart.js, written here as Blender
nodes: same formulas, same sizes, so a kart in the video carries the pattern its driver saw. The kart axes there are
(x, up, back) = Blender's (x, z, -y). The glow under the kart is not here: pkc_look.pixelart draws it on the road.
"""
from __future__ import annotations

import bpy

from pkc_look.garage import LINES, SHAPES
from pkc_render.kart_factory import srgb_to_linear

SCALE = {1: 14.0, 2: 9.5, 3: 6.0}                    # shapes per metre: small, medium, large


class Val:
    """A number in a node tree, with the arithmetic of a shader."""

    def __init__(self, nt, sock):
        self.nt, self.s = nt, sock

    def op(self, name, *args):
        n = self.nt.nodes.new("ShaderNodeMath"); n.operation = name
        for i, a in enumerate((self, *args)):
            if isinstance(a, Val):
                self.nt.links.new(a.s, n.inputs[i])
            else:
                n.inputs[i].default_value = float(a)
        return Val(self.nt, n.outputs[0])

    def __add__(self, o): return self.op("ADD", o)
    def __sub__(self, o): return self.op("SUBTRACT", o)
    def __mul__(self, o): return self.op("MULTIPLY", o)
    def __truediv__(self, o): return self.op("DIVIDE", o)
    __radd__ = __add__
    __rmul__ = __mul__

    def __rsub__(self, o): return (self * -1.0) + o
    def __abs__(self): return self.op("ABSOLUTE")
    def floor(self): return self.op("FLOOR")
    def fract(self): return self - self.floor()                       # GLSL fract, also below zero
    def below(self, o): return self.op("LESS_THAN", o)
    def above(self, o): return self.op("GREATER_THAN", o)
    def mod(self, m): return self - (self / m).floor() * m
    def max(self, o): return self.op("MAXIMUM", o)
    def min(self, o): return self.op("MINIMUM", o)


def pick(w, a, b):
    """a where w is 1, b where it is 0."""
    return w * a + (1.0 - w) * b


def noise(x, y):
    """h21 of the website: the same dice for every cell."""
    x, y = (x * 123.34).fract(), (y * 456.21).fract()
    d = x * (x + 45.32) + y * (y + 45.32)
    return ((x + d) * (y + d)).fract()


def line_mask(kind, x, u, v):
    a = abs(x)
    if kind == "center":
        return a.below(0.062)
    if kind == "twin":
        return a.above(0.022) * a.below(0.072)
    if kind == "edges":
        return (a.above(0.15) * a.below(0.20)).max(a.above(0.555) * a.below(0.60))
    if kind == "diagonal":
        return ((v + u * 0.8) * 3.2).fract().below(0.36)
    if kind == "chevron":
        return ((v - abs(u) * 1.1) * 3.6).fract().below(0.40)
    if kind == "split":
        return x.above(0.0)
    if kind == "pinstripe":
        return (x * 13.0 + 0.5).fract().below(0.26)
    raise KeyError(kind)


def shape_mask(kind, size, cover, u, v, back):
    k = SCALE[size]; qx, qy = u * k, (v + 0.03) * k
    cx, cy = qx.floor(), qy.floor(); fx, fy = qx - cx, qy - cy
    if kind == "checker":
        m = (cx + cy).mod(2.0).above(0.5)
    elif kind == "triangles":
        m = (abs(fx - 0.5) * 2.0).below(1.0 - fy)
    elif kind == "dots":
        sx = qx + cy.mod(2.0) * 0.5; cx = sx.floor(); dx, dy = sx - cx - 0.5, fy - 0.5
        m = (dx * dx + dy * dy).below(0.33 ** 2)
    elif kind == "hexagons":
        sx, sy = 1.0, 1.732
        ax, ay = qx.mod(sx) - sx / 2, qy.mod(sy) - sy / 2
        bx, by = (qx - sx / 2).mod(sx) - sx / 2, (qy - sy / 2).mod(sy) - sy / 2
        near = (ax * ax + ay * ay).below(bx * bx + by * by)
        gx, gy = pick(near, ax, bx), pick(near, ay, by); cx, cy = qx - gx, qy - gy
        m = abs(gx).max(abs(gx) * 0.5 + abs(gy) * 0.866).below(0.42)
        cx, cy = (cx + 0.001).floor(), (cy + 0.001).floor()          # centres fall on whole numbers: keep the dice stable
    elif kind == "diamonds":
        m = (abs(fx - 0.5) * 1.5 + abs(fy - 0.5)).below(0.48)
    elif kind == "zigzag":
        m = (qy + abs(fx - 0.5)).fract().below(0.42)
    elif kind == "pixels":
        cx, cy = (qx * 1.6).floor(), (qy * 1.6).floor()
        m = noise(cx + 7.0, cy + 7.0).above(0.52)
    else:
        raise KeyError(kind)
    if cover != "full":
        t = ((back + 1.0) / 1.75).max(0.0).min(1.0)
        limit = 1.15 - t * 1.5 if cover == "front" else t * 1.5 - 0.35
        m = m * noise(cx + 3.0, cy + 3.0).below(limit)
    return m


def _mix(nt, fac, a, b):
    """Colour b over a. a: socket; b: hex."""
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
    inp = {s.identifier: s for s in n.inputs}; out = {s.identifier: s for s in n.outputs}
    nt.links.new(fac.s, inp["Factor_Float"]); nt.links.new(a, inp["A_Color"])
    inp["B_Color"].default_value = (*srgb_to_linear(b), 1.0)
    return out["Result_Color"]


def _xyz(nt, which):
    tc = nt.nodes.new("ShaderNodeTexCoord"); s = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs[which], s.inputs[0])
    return [Val(nt, o) for o in s.outputs]


def _livery(nt, base, look):
    """The painted colour of the body, on top of the plain kart colour."""
    if look["line"] == "none" and look["shape"] == "none":
        return base
    x, y, z = _xyz(nt, "Object"); nx, ny, _ = _xyz(nt, "Normal"); back = y * -1.0
    side, rear = abs(nx).above(0.62), abs(ny).above(0.75)             # flanks, back and nose, everything else from above
    u = pick(side, z, x); v = pick(side, back, pick(rear, z, back))
    if look["shape"] != "none":
        base = _mix(nt, shape_mask(look["shape"], look["size"], look["cover"], u, v, back), base, look["shapeColor"])
    if look["line"] != "none":
        base = _mix(nt, line_mask(look["line"], x, u, v), base, look["lineColor"])
    return base


def _own(ob, prefix, pid):
    """The kart's own copy of the material whose name starts with prefix (the mesh stays shared)."""
    slot = next(s for s in ob.material_slots if s.material and s.material.name.startswith(prefix))
    m = slot.material
    if slot.link != "OBJECT":
        m = m.copy(); m.name = f"{prefix}.{pid}"; slot.link = "OBJECT"; slot.material = m
    return m, m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _finish(b, look):
    if look["finish"] == "matte":
        for l in list(b.inputs["Roughness"].links):
            b.id_data.links.remove(l)
        b.inputs["Roughness"].default_value = 0.85; b.inputs["Coat Weight"].default_value = 0.0


def paint(root, look):
    """Dress a kart made by make_kart (its base colour and metal are already those of the look)."""
    if look["line"] not in LINES or look["shape"] not in SHAPES:
        raise ValueError((look["line"], look["shape"]))
    pid = root["pkc_participant_id"]; ob = lambda part: bpy.data.objects.get(f"{root.name}.{part}")        # noqa: E731
    body = ob("body")

    _, nt, b = _own(body, "PKC_KartPaint", pid)
    nt.links.new(_livery(nt, b.inputs["Base Color"].links[0].from_socket, look), b.inputs["Base Color"]); _finish(b, look)

    for region in ("wing", "rear"):                                  # the name stays on top of the pattern
        _, nt, b = _own(body, f"PKC_Decal.{pid}.{region}", pid)
        name = b.inputs["Base Color"].links[0].from_node
        under = next(s for s in name.inputs if s.identifier == "A_Color")
        nt.links.new(_livery(nt, under.links[0].from_socket, look), under); _finish(b, look)

    if ob("helmet") is not None:
        _, nt, b = _own(ob("helmet"), "PKC_DriverHelmet", pid)
        x, y, z = _xyz(nt, "Object"); d = look["helmetDesign"]; shell = nt.nodes.new("ShaderNodeRGB")
        shell.outputs[0].default_value = (*srgb_to_linear(look["helmet"]), 1.0); col = shell.outputs[0]
        if d == "stripe":
            m = abs(x).below(0.024) * z.above(0.09)
        elif d == "halves":
            m = x.above(0.0)
        elif d == "rings":
            m = z.above(0.17) * z.below(0.20) + z.above(0.12) * z.below(0.145)
        elif d == "checker":
            m = ((x.op("ARCTAN2", y * -1.0) * 2.546).floor() + (z * 19.0).floor()).mod(2.0).above(0.5)
        if d != "plain":
            col = _mix(nt, m, col, look["helmetColor"])
        nt.links.new(_mix(nt, z.below(0.035), col, "#262628"), b.inputs["Base Color"])

    first = ob("wheel_FL"); wheels = [first, ob("wheel_FR"), ob("wheel_RL"), ob("wheel_RR")]
    for wheel in wheels:
        if wheel is not first:                                       # the four wheels share the two materials
            for i, s in enumerate(first.material_slots):
                if s.link == "OBJECT":
                    wheel.material_slots[i].link = "OBJECT"; wheel.material_slots[i].material = s.material
            continue
        _, nt, b = _own(wheel, "PKC_KartRim", pid)
        m = b.inputs["Base Color"].links[0].from_node
        next(s for s in m.inputs if s.identifier == "B_Color").default_value = (*srgb_to_linear(look["rim"]), 1.0)
        for l in list(b.inputs["Metallic"].links):                   # bare metal mirrors the dark road and hides the chosen colour
            nt.links.remove(l)
        b.inputs["Metallic"].default_value = 0.2
        if look["tyre"] != "none":
            _, nt, b = _own(wheel, "PKC_KartTyre", pid)
            _, y, z = _xyz(nt, "Object"); nx = _xyz(nt, "Normal")[0]; r2 = y * y + z * z
            rubber = nt.nodes.new("ShaderNodeRGB"); rubber.outputs[0].default_value = b.inputs["Base Color"].default_value
            nt.links.new(_mix(nt, r2.above(0.128 ** 2) * r2.below(0.15 ** 2) * abs(nx).above(0.5), rubber.outputs[0], look["tyre"]), b.inputs["Base Color"])
