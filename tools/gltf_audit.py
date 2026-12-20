"""glTF/GLB structural audit: hierarchy, meshes, materials, bounds, textures."""
import sys, json, collections
import numpy as np
from pygltflib import GLTF2

def accessor_count(g, idx):
    return g.accessors[idx].count if idx is not None else 0

def main(path, max_nodes=200):
    g = GLTF2().load(path)
    print("FILE", path)
    print("asset", g.asset.generator, g.asset.version)
    print("extensionsUsed", g.extensionsUsed, "required", g.extensionsRequired)
    print(f"scenes={len(g.scenes)} nodes={len(g.nodes)} meshes={len(g.meshes)} materials={len(g.materials)} "
          f"textures={len(g.textures)} images={len(g.images)} animations={len(g.animations)} skins={len(g.skins)}")
    # triangles per mesh
    tri_total = 0; vert_total = 0
    mesh_tris = {}
    for mi, m in enumerate(g.meshes):
        t = 0; v = 0
        for p in m.primitives:
            v += accessor_count(g, p.attributes.POSITION)
            t += (accessor_count(g, p.indices) // 3) if p.indices is not None else accessor_count(g, p.attributes.POSITION)//3
        mesh_tris[mi] = (t, v, [p.material for p in m.primitives], [list(k for k,val in p.attributes.__dict__.items() if val is not None) for p in m.primitives][:1])
        tri_total += t; vert_total += v
    print(f"unique mesh tris={tri_total} verts={vert_total}")
    # materials
    print("\nMATERIALS")
    for i, mat in enumerate(g.materials):
        pbr = mat.pbrMetallicRoughness
        tex = pbr.baseColorTexture.index if pbr and pbr.baseColorTexture else None
        img = None
        if tex is not None:
            src = g.textures[tex].source
            img = g.images[src].name or g.images[src].uri or f"img{src}"
        print(f" [{i}] {mat.name!r} base={pbr.baseColorFactor if pbr else None} metal={pbr.metallicFactor if pbr else None} "
              f"rough={pbr.roughnessFactor if pbr else None} tex={img} alpha={mat.alphaMode} double={mat.doubleSided} ext={list((mat.extensions or {}).keys())}")
    # hierarchy with world transforms
    print("\nHIERARCHY")
    def local(n):
        if n.matrix: return np.array(n.matrix).reshape(4,4).T
        T = np.eye(4); 
        if n.translation: T[:3,3] = n.translation
        R = np.eye(4)
        if n.rotation:
            x,y,z,w = n.rotation
            R[:3,:3] = [[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
        S = np.eye(4)
        if n.scale: S[0,0],S[1,1],S[2,2] = n.scale
        return T@R@S
    printed = [0]
    world_bounds = []
    def walk(ni, M, depth):
        n = g.nodes[ni]; W = M @ local(n)
        info = ""
        if n.mesh is not None:
            t,v,mats,attrs = mesh_tris[n.mesh]
            # bounds
            mins=[];maxs=[]
            for p in g.meshes[n.mesh].primitives:
                a = g.accessors[p.attributes.POSITION]
                if a.min and a.max:
                    corners = np.array([[x,y,z,1] for x in (a.min[0],a.max[0]) for y in (a.min[1],a.max[1]) for z in (a.min[2],a.max[2])])
                    wc = (W @ corners.T).T[:,:3]
                    mins.append(wc.min(0)); maxs.append(wc.max(0))
            if mins:
                lo = np.min(mins,0); hi = np.max(maxs,0); world_bounds.append((lo,hi,n.name))
                info = f" mesh={n.mesh} tris={t} mats={mats} attrs={attrs} wmin={np.round(lo,3).tolist()} wmax={np.round(hi,3).tolist()}"
        if printed[0] < max_nodes:
            print("  "*depth + f"- [{ni}] {n.name!r}{info}")
        printed[0]+=1
        for c in (n.children or []): walk(c, W, depth+1)
    for s in g.scenes:
        for r in s.nodes: walk(r, np.eye(4), 0)
    if printed[0] > max_nodes: print(f"  ... {printed[0]-max_nodes} more nodes")
    if world_bounds:
        lo = np.min([b[0] for b in world_bounds],0); hi = np.max([b[1] for b in world_bounds],0)
        print("\nSCENE WORLD BOUNDS min", np.round(lo,2).tolist(), "max", np.round(hi,2).tolist(), "size", np.round(hi-lo,2).tolist())
    return g, world_bounds

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv)>2 else 200)
