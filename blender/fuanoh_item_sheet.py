"""Porovnávací arch modelů předmětů tak, jak leží na zemi (v0.13.1).

    blender -b -P Tools/blender/fuanoh_item_sheet.py -- --out cesta.png [--set items|gear|weapons|all] [--stats]

Načte FBX z Resources/Models/{Items,Gear,Weapons}, každý zmenší stejně jako hra (GroundItem.SpawnModel:
zbraň 0,75 m, zbroj 0,6 m, ostatní 0,4 m, nejvýš ×1,5) a vyrenderuje mřížku se jménem a počtem trojúhelníků.
"""
import bpy, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw

ARGS = fw.ARGS
OUT = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else os.path.join(fw.OUT_PREV, "fuanoh_item_sheet.png")
SET = ARGS[ARGS.index("--set") + 1] if "--set" in ARGS else "items"
M = os.path.join(fw.RES, "Models")
POTION_K = 0.95   # stejné jako GroundItem.PotionScale
FILTER = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None
COLS = int(ARGS[ARGS.index("--cols") + 1]) if "--cols" in ARGS else 8


def entries():
    out = []
    if SET in ("items", "all"):
        for f in sorted(os.listdir(os.path.join(M, "Items"))):
            if f.endswith(".fbx"):
                mid = f[:-4]
                kind = "armor" if mid.endswith("_plate") else "item"
                out.append((mid, os.path.join(M, "Items", f), kind))
    if SET in ("gear", "all"):
        for f in sorted(os.listdir(os.path.join(M, "Gear"))):
            if f.endswith(".fbx") and not f.endswith("_worn.fbx"):
                out.append((f[:-4], os.path.join(M, "Gear", f), "item"))
    if SET in ("weapons", "all"):
        for f in sorted(os.listdir(os.path.join(M, "Weapons"))):
            if f.endswith(".fbx"):
                out.append((f[:-4], os.path.join(M, "Weapons", f), "weapon"))
    return [e for e in out if not FILTER or e[0] in FILTER]


def main():
    fw.clear()
    sc = bpy.context.scene
    es = entries()
    cols = COLS
    cell = 1.0
    stats = []
    for i, (mid, path, kind) in enumerate(es):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        obs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        if not obs:
            continue
        ob = obs[0]
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        for m in ob.data.materials:
            n = m.name.split(".")[0]
            if "_" in n:
                c = fw.lin(fw.hexcol(n.split("_")[1][:6]))
                m.use_nodes = True
                b = m.node_tree.nodes.get("Principled BSDF")
                if b:
                    b.inputs["Base Color"].default_value = (*c, 1)
                    b.inputs["Roughness"].default_value = 0.45
                    if n.startswith("Glow_"):
                        b.inputs["Emission Color"].default_value = (*c, 1)
                        b.inputs["Emission Strength"].default_value = 1.2
        bpy.context.view_layer.update()
        d = ob.dimensions
        size = max(d.x, d.y, d.z)
        target = 0.75 if kind == "weapon" else 0.6 if kind == "armor" else 0.4
        k = min(1.5, target / size) if size > 0.01 else 1
        if "_potion_" in mid:   # v0.13.1: lektvary mají pevné měřítko, aby byla vidět velikost S / M / L
            k = POTION_K
        ob.scale = tuple(s * k for s in ob.scale)
        bpy.context.view_layer.update()
        # střed spodku na pozici buňky
        import mathutils
        bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
        cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8; zmin = min(v.z for v in bb)
        r, c_ = divmod(i, cols)
        ob.location.x += c_ * cell - cx
        ob.location.y += -cy
        ob.location.z += -r * cell * 1.0 - zmin
        stats.append((mid, tris, len(ob.data.materials)))
        # popisek
        bpy.ops.object.text_add(location=(c_ * cell, -0.2, -r * cell - 0.12))
        t = bpy.context.object
        t.data.body = "%s  %d" % (mid, tris)
        t.data.size = 0.065
        t.data.align_x = "CENTER"
        t.rotation_euler = (math.radians(90), 0, 0)
        tm = bpy.data.materials.new("lbl"); tm.use_nodes = True
        tm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)
        tm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.9, 0.9, 1)
        tm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0
        t.data.materials.append(tm)
    rows = (len(es) + cols - 1) // cols
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.render.resolution_x = 1600
    sc.render.resolution_y = int(1600 * rows / cols)
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.15, 0.14, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cols * cell
    cam.rotation_euler = (math.radians(72), 0, 0)
    midz = -(rows - 1) * cell / 2 + 0.2
    cam.location = (((cols - 1) * cell) / 2, -20 * math.sin(math.radians(72)), midz + 20 * math.cos(math.radians(72)))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    for s in stats:
        print("[sheet] %-22s tris=%5d mats=%d" % s)


main()
