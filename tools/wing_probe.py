"""Find candidate decal surfaces on the rear wing mesh (faces by normal direction)."""
import sys, numpy as np, trimesh
scene = trimesh.load(sys.argv[1])
name = sys.argv[2]
for gname, geom in scene.geometry.items():
    if name in gname:
        # world transform of the node using this geometry
        node = [n for n in scene.graph.nodes_geometry if scene.graph[n][1] == gname][0]
        T = scene.graph[node][0]
        m = geom.copy(); m.apply_transform(T)
        n = m.face_normals; c = m.triangles_center; a = m.area_faces
        print(gname, "faces", len(m.faces), "bounds", np.round(m.bounds,3).tolist())
        for label, d in [("rear(-Z)", [0,0,-1]), ("front(+Z)", [0,0,1]), ("top(+Y)", [0,1,0]), ("bottom(-Y)", [0,-1,0])]:
            sel = (n @ np.array(d)) > 0.7
            if sel.any():
                pts = m.triangles[sel].reshape(-1,3)
                avgn = (n[sel]*a[sel,None]).sum(0); avgn/=np.linalg.norm(avgn)
                print(f"  {label:10s} area={a[sel].sum():.4f} m2  x[{pts[:,0].min():.3f},{pts[:,0].max():.3f}] y[{pts[:,1].min():.3f},{pts[:,1].max():.3f}] z[{pts[:,2].min():.3f},{pts[:,2].max():.3f}] avg_normal={np.round(avgn,3).tolist()}")
