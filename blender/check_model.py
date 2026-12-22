"""v0.29.0: kontrola modelů – najde kusy, které se nedotýkají zbytku, a vykreslí rychlý náhled ze 4 stran.

    blender -b -P Tools/blender/check_model.py -- <výstupní složka> soubor.fbx [soubor2.fbx …]
"""
import bpy, sys, os, math
import bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:]
OUT, FILES = args[0], args[1:]
os.makedirs(OUT, exist_ok=True)


def islands():
    res = []
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.verts.ensure_lookup_table(); seen = set()
        for v0 in bm.verts:
            if v0 in seen: continue
            st = [v0]; seen.add(v0); vs = []
            while st:
                v = st.pop(); vs.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen: seen.add(w); st.append(w)
            idx = {v: i for i, v in enumerate(vs)}
            fs = list({f for v in vs for f in v.link_faces})
            if not fs: continue
            mat = ob.data.materials[fs[0].material_index].name if ob.data.materials else "-"
            res.append((ob.name, mat, [v.co.copy() for v in vs], BVHTree.FromPolygons([v.co for v in vs], [[idx[v] for v in f.verts] for f in fs])))
        bm.free()
    return res


def report(name):
    isl = islands(); n = len(isl); par = list(range(n))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    box = [(V([min(p[k] for p in i[2]) for k in range(3)]), V([max(p[k] for p in i[2]) for k in range(3)])) for i in isl]
    def inside(p, t):   # paprsek nahoru: lichý počet průsečíků
        c = 0; o = p.copy()
        for _ in range(12):
            h = t.ray_cast(o, V((0.013, 0.017, 1)))
            if h[0] is None: break
            c += 1; o = h[0] + V((0, 0, 1e-4))
        return c % 2 == 1
    for a in range(n):
        for b in range(a + 1, n):
            if find(a) == find(b) or any(box[a][0][k] > box[b][1][k] + 1e-3 or box[b][0][k] > box[a][1][k] + 1e-3 for k in range(3)): continue
            if isl[a][3].overlap(isl[b][3]) or inside(isl[a][2][0], isl[b][3]) or inside(isl[b][2][0], isl[a][3]): par[find(a)] = find(b)
    groups = {}
    for i in range(n): groups.setdefault(find(i), []).append(i)
    main = max(groups.values(), key=lambda g: sum(len(isl[i][2]) for i in g))
    print("[Check] %s: kusů %d, volných skupin %d" % (name, n, len(groups) - 1))
    for g in groups.values():
        if g is main: continue
        d = min((isl[j][3].find_nearest(p)[3] for i in g for p in isl[i][2] for j in main), default=9)
        c = isl[g[0]][2][0]
        print("   volný: %s/%s kusů %d vrcholů %d mezera %.3f u (%.2f, %.2f, %.2f)" % (isl[g[0]][0], isl[g[0]][1], len(g), sum(len(isl[i][2]) for i in g), d, *c))


def render(name):
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    ps = [o.matrix_world @ V(c) for o in obs for c in o.bound_box]
    lo = V([min(p[k] for p in ps) for k in range(3)]); hi = V([max(p[k] for p in ps) for k in range(3)]); c = (lo + hi) / 2; size = max((hi - lo).length * 0.8, 0.1)
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sh.show_shadows = False
    sc.display.render_aa = "8"; sc.view_settings.view_transform = "Standard"
    for m in bpy.data.materials:
        n = m.name.split(".")[0]
        if "_" in n and len(n.split("_")[1]) == 6:
            h = n.split("_")[1]
            try: m.diffuse_color = (*[(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1)
            except ValueError: pass
        elif n in PAL: m.diffuse_color = (*PAL[n], 1)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = size; cam.data.clip_end = 1000
    sc.render.resolution_x = sc.render.resolution_y = 640
    for i, (yaw, tilt) in enumerate(((0, 6), (40, 12), (90, 6), (180, 6))):
        a, t = math.radians(yaw), math.radians(tilt)
        d = V((math.sin(a) * math.cos(t), -math.cos(a) * math.cos(t), math.sin(t)))
        cam.location = c + d * (size * 3); cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(OUT, "%s_%d.png" % (name, i)); bpy.ops.render.render(write_still=True)


PAL = {"Fur": (0.28, 0.2, 0.13), "Dark": (0.14, 0.1, 0.07), "Light": (0.42, 0.33, 0.24)}
for f in FILES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    name = os.path.splitext(os.path.basename(f))[0]
    bpy.context.view_layer.update()
    if name == "ghost": PAL.update(Fur=(0.25, 0.57, 0.55), Dark=(0.12, 0.3, 0.3), Light=(0.5, 0.8, 0.78))
    if name == "sporeling": PAL.update(Fur=(0.35, 0.04, 0.08), Dark=(0.17, 0.02, 0.04), Light=(0.55, 0.3, 0.3))
    report(name); render(name)
