"""Painter's-algorithm preview of the kart from several angles (no GPU / no Blender needed).
Colours each part by its texture's average colour; highlights rear-wing decal faces."""
import sys, numpy as np, trimesh
from PIL import Image, ImageDraw
scene = trimesh.load(sys.argv[1]); out = sys.argv[2]
COL = {"root.0.0_":(200,30,30),"root.0.1_":(210,35,35),"root.0.2_":(220,40,40),"root.0.3_":(190,30,30),
       "root.6_":(205,35,35),"root.7_":(205,35,35),"Steering":(180,40,40),"root.0.6_":(160,160,165),
       "root.0.4_":(70,70,75),"root.0.5_":(70,70,75),"root.9_":(120,120,125),"Cylinder":(170,170,175),"root.1_":(25,25,28)}
tris=[]; cols=[]; tags=[]
for node in scene.graph.nodes_geometry:
    T, gname = scene.graph[node]; m = scene.geometry[gname].copy(); m.apply_transform(T)
    c = next((v for k,v in COL.items() if k in gname), (28,28,30))
    tris.append(m.triangles); cols.append(np.tile(c,(len(m.faces),1)))
    wing = "root.0.2_" in gname
    n = m.face_normals
    tags.append(np.where(wing & (n[:,2] < -0.7), 1, np.where(wing & (n[:,1] > 0.7), 2, 0)))
tris=np.concatenate(tris); cols=np.concatenate(cols).astype(float); tags=np.concatenate(tags)
cols[tags==1]=(255,215,0); cols[tags==2]=(0,200,255)
def view(yaw, pitch, size=520, scale=260):
    cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch)
    R=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]); P=np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]])
    M=P@R; v=(tris-[0,0.33,0])@M.T
    nrm=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); nl=np.linalg.norm(nrm,axis=1)+1e-12; nz=np.abs(nrm[:,2])/nl
    light=np.array([0.4,0.7,0.6]); light/=np.linalg.norm(light)
    lam=np.abs((nrm/nl[:,None])@light)
    order=np.argsort(v[:,:,2].mean(1))  # far (low z) first: camera looks down -z
    im=Image.new("RGB",(size,size),(18,16,32)); d=ImageDraw.Draw(im)
    for i in order:
        if nl[i]<1e-9: continue
        sh=cols[i]*(0.35+0.65*lam[i]); p=v[i]
        d.polygon([(size/2+p[k,0]*scale,size/2-p[k,1]*scale) for k in range(3)],fill=tuple(int(x) for x in sh))
    return im
views=[("front 3/4",np.radians(35),np.radians(20)),("rear (chase cam)",np.radians(180),np.radians(12)),("rear 3/4 high",np.radians(150),np.radians(35)),("side",np.radians(90),0.0)]
sheet=Image.new("RGB",(520*4,560),(0,0,0)); d=ImageDraw.Draw(sheet)
for i,(lbl,y,p) in enumerate(views):
    sheet.paste(view(y,p),(i*520,40)); d.text((i*520+10,12),lbl,fill=(255,255,255))
d.text((10,545-12),"yellow = wing rear face (primary decal)   cyan = wing top face (secondary decal)",fill=(255,215,0))
sheet.save(out)
