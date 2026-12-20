"""Top-down raster of the Monza GLB by material class (local XY plane; local -Z is up)."""
import sys, numpy as np
from pygltflib import GLTF2
from PIL import Image, ImageDraw
path, out = sys.argv[1], sys.argv[2]
g = GLTF2().load(path); blob = g.binary_blob()
def acc(i):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a.componentType]
    n = {"SCALAR":1,"VEC2":2,"VEC3":3}[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    arr = np.frombuffer(blob, dtype=dt, count=a.count*n, offset=off)
    return arr.reshape(a.count, n) if n > 1 else arr
CLASSES = [  # (match prefixes, colour) – drawn in this order
    (("grass", "grassberm"), (40, 90, 40)),
    (("grvl",), (190, 170, 120)),
    (("tree",), (20, 60, 25)),
    (("road_oval", "oval_conc"), (110, 110, 140)),
    (("road1", "rdax1", "road2_y", "road3", "roadgrd"), (70, 70, 75)),
    (("psroad", "roadgar"), (120, 90, 60)),
    (("rmbl",), (230, 40, 40)),
    (("gurdr", "twall", "grdr", "cmwl", "monza_wall"), (240, 240, 240)),
    (("stang", "standtop", "aa3-", "people", "standa", "standk"), (90, 130, 230)),
    (("garage", "pitbld", "pit_tent", "tent"), (240, 180, 40)),
]
S = 0.4  # px per metre
X0, X1, Y0, Y1 = -1400, 1300, -900, 650
W, H = int((X1-X0)*S), int((Y1-Y0)*S)
im = Image.new("RGB", (W, H), (12, 14, 20)); d = ImageDraw.Draw(im)
prims = g.meshes[0].primitives
road_area = 0.0
for keys, col in CLASSES:
    for p in prims:
        name = g.materials[p.material].name
        if not name.startswith(keys): continue
        pos = acc(p.attributes.POSITION); idx = acc(p.indices).reshape(-1, 3)
        tri = pos[idx]
        if col == (70, 70, 75):
            e1 = tri[:,1,:2]-tri[:,0,:2]; e2 = tri[:,2,:2]-tri[:,0,:2]
            road_area += 0.5*np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()
        px = (tri[:,:,0]-X0)*S; py = (tri[:,:,1]-Y0)*S
        for t in range(len(tri)):
            d.polygon([(px[t,0],py[t,0]),(px[t,1],py[t,1]),(px[t,2],py[t,2])], fill=col)
print("road surface area m2:", round(road_area))
# scale bar 500 m
d.rectangle([20, H-30, 20+500*S, H-24], fill=(255,255,255)); d.text((20, H-22), "500 m", fill=(255,255,255))

def P(x, y): return ((x-X0)*S, (y-Y0)*S)
LABELS = [((700, 300), "PIT STRAIGHT + START/FINISH"), ((420, 205), "PITS / PADDOCK"), ((-450, 320), "1st CHICANE"),
          ((-1080, 190), "CURVA GRANDE"), ((-1230, -300), "ROGGIA"), ((-1050, -870), "LESMO 1-2"),
          ((-640, -170), "OVAL BRIDGE"), ((-150, -70), "ASCARI"), ((380, -25), "BACK STRAIGHT"), ((1030, 120), "PARABOLICA")]
for (x, y), t in LABELS:
    px, py = P(x, y); d.rectangle([px-2, py-1, px+6*len(t)+2, py+11], fill=(0,0,0)); d.text((px, py), t, fill=(255,230,80))
def arrow(x0, y0, x1, y1, col=(0,230,255)):
    a, b = P(x0, y0), P(x1, y1); d.line([a, b], fill=col, width=3)
    import math; ang = math.atan2(b[1]-a[1], b[0]-a[0])
    for s in (2.6, -2.6): d.line([b, (b[0]-12*math.cos(ang+s/6), b[1]-12*math.sin(ang+s/6))], fill=col, width=3)
arrow(600, 285, 200, 285); arrow(-200, 10, 300, 10); arrow(-1250, -100, -1250, -450)
SHOTS = [((420, 280), "S10 GRID"), ((980, 230), "S4 AERIAL"), ((150, 285), "S3/S7 SIDE+OVERTAKE"), ((-1000, 120), "S8 SWEEP"), ((450, 10), "S6 ONBOARD")]
for (x, y), t in SHOTS:
    px, py = P(x, y); d.ellipse([px-5, py-5, px+5, py+5], outline=(255,60,200), width=2); d.text((px+8, py+4), t, fill=(255,120,220))
d.text((W-330, 8), "TRUE TOP VIEW  |  cyan = direction of travel (clockwise)", fill=(0,230,255))
d.text((W-330, 22), "magenta = proposed trailer shot locations", fill=(255,120,220))
im.save(out); print(im.size)
