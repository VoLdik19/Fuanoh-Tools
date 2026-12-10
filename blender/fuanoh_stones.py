"""Kameny Fuanoh – procedurální low-poly modely pro Blender (testováno v Blenderu 5.3).

Spuštění (Blender na pozadí, neruší otevřené okno Blenderu):
    blender -b -P Tools/blender/fuanoh_stones.py -- [--render] [--only id]

Každý kámen = jeden FBX v Unity/My project/Assets/_Project/Resources/Models/Stones/<id>.fbx
Objekty v FBX:
    Stone      – hlavní kámen, materiály: Rock (barva kamene), Glow (svítící runy), Base (suť)
    Float_N    – volně se vznášející úlomky (Unity je nechává kroužit)
Materiály se v Unity přepisují kódem (MetinRig), barvy tady jsou jen pro náhled.
Rozměry: výška ~4,5 m, 1 jednotka = 1 m, osa Y nahoru (pro Unity).
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT_FBX = os.path.join(ROOT, "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Stones")
OUT_PREV = os.path.join(HERE, "previews")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--render" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else None

# id: (barva kamene, barva záře) – barva kamene odpovídá MobDef.color ve hře
STONES = {
    "metin_sorrow":    ((0.35, 0.35, 0.40), (0.35, 0.70, 1.00)),  # Ozvěny – svítící prstence
    "metin_combat":    ((0.30, 0.32, 0.45), (1.00, 0.28, 0.08)),  # Hněvu – rozpraskaný, rudé trhliny
    "metin_battle":    ((0.45, 0.28, 0.25), (0.45, 0.90, 1.00)),  # Bouře – zkroucená věž + úlomky
    "metin_greed":     ((0.40, 0.38, 0.20), (1.00, 0.78, 0.15)),  # Hladu – tesáky kolem
    "metin_black":     ((0.12, 0.12, 0.14), (1.00, 0.42, 0.08)),  # Popela – ohořelý blok, žhavé uhlíky
    "metin_darkness":  ((0.16, 0.10, 0.22), (0.72, 0.35, 1.00)),  # Soumraku – shluk krystalů
    "metin_jealousy":  ((0.12, 0.25, 0.14), (0.40, 1.00, 0.30)),  # Šílenství – spirála run, prstenec úlomků
    "metin_war":       ((0.30, 0.22, 0.16), (1.00, 0.55, 0.15)),  # Války – kámen probodnutý kopími (Údolí orků)
    "metin_blood":     ((0.32, 0.08, 0.08), (1.00, 0.12, 0.10)),  # Krve – rudý kámen s kly a krvavými žilami
    "metin_ruin":      ((0.22, 0.24, 0.20), (0.70, 1.00, 0.20)),  # Zkázy – rozlomený na dvě půlky, jedovatá záře uvnitř
    "metin_curse":     ((0.16, 0.08, 0.20), (0.85, 0.30, 1.00)),  # Prokletí – vysoký obelisk s korunou hrotů a kroužícími runami
}

ROCK, GLOW, BASE = 0, 1, 2


# ---------------------------------------------------------------- pomocné funkce
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(c):
    """Barvy ve hře jsou v sRGB, Blender pracuje lineárně."""
    return tuple(x ** 2.2 for x in c)


CURRENT_MATS = []


def make_mats(sid, suffix=""):
    """Tři materiálové sloty: Rock, Glow, Base (jména čte Unity)."""
    rock_c, glow_c = STONES[sid]
    global CURRENT_MATS
    CURRENT_MATS = [material("Rock" + suffix, lin(rock_c)), material("Glow" + suffix, lin(glow_c), emit=3.5),
                    material("Base" + suffix, lin((0.36, 0.34, 0.31)))]
    return CURRENT_MATS


def material(name, color, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.85
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*color, 1)
    return m


def column(bm, rng, sides, height, radius, taper=0.7, twist=0.0, jitter=0.12, rings=6,
           tip=0.6, lean=(0.0, 0.0), offset=(0.0, 0.0, 0.0), squash=(1.0, 1.0), bulge=0.0, flat_top=False):
    """Hranolový „krystal“ z prstenců vrcholů. Vrací (prstence, boční stěny po prstencích, horní stěny)."""
    ox, oy, oz = offset
    ring_verts = []
    for i in range(rings + 1):
        t = i / rings
        h = t * height
        r = radius * (1 - (1 - taper) * t) * (1 + bulge * math.sin(t * math.pi))
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + twist * t + rng.uniform(-0.12, 0.12)
            rr = r * (1 + rng.uniform(-jitter, jitter))
            x = math.cos(a) * rr * squash[0] + lean[0] * t * t * height
            y = math.sin(a) * rr * squash[1] + lean[1] * t * t * height
            ring.append(bm.verts.new((x + ox, y + oy, h + oz + rng.uniform(-0.04, 0.04) * height * (0 < i < rings))))
        ring_verts.append(ring)
    side_faces = []
    for i in range(rings):
        row = []
        for k in range(sides):
            a, b = ring_verts[i][k], ring_verts[i][(k + 1) % sides]
            c, d = ring_verts[i + 1][(k + 1) % sides], ring_verts[i + 1][k]
            row.append(bm.faces.new((a, b, c, d)))
        side_faces.append(row)
    top = ring_verts[-1]
    if flat_top:
        top_faces = [bm.faces.new(top)]
    else:
        cx = sum(v.co.x for v in top) / sides + rng.uniform(-0.08, 0.08) * radius
        cy = sum(v.co.y for v in top) / sides + rng.uniform(-0.08, 0.08) * radius
        apex = bm.verts.new((cx + lean[0] * tip, cy + lean[1] * tip, height + oz + tip))
        top_faces = [bm.faces.new((top[k], top[(k + 1) % sides], apex)) for k in range(sides)]
    bm.faces.new(list(reversed(ring_verts[0])))
    return ring_verts, side_faces, top_faces


def glow_panels(bm, faces, shrink=0.4, depth=-0.03):
    """Vsadí do stěn menší svítící runy: vnitřní plocha (záře) + lem z kamene, zapuštěné o depth."""
    for f in [f for f in faces if f.is_valid]:
        c = f.calc_center_median()
        n = f.normal.copy()
        outer = list(f.verts)
        inner = [bm.verts.new(v.co.lerp(c, shrink) + n * depth) for v in outer]
        bm.faces.remove(f)
        m = len(outer)
        for k in range(m):
            bm.faces.new((outer[k], outer[(k + 1) % m], inner[(k + 1) % m], inner[k])).material_index = ROCK
        bm.faces.new(inner).material_index = GLOW


def glow_slit(bm, faces, width=0.22):
    """Úzká svislá svítící trhlina přes sloupec stěn (stěny pod sebou, vrcholy a,b dole, c,d nahoře)."""
    s = (1 - width) / 2
    for f in [f for f in faces if f.is_valid]:
        a, b, c, d = f.verts
        m0, m1 = (a.co + b.co) / 2, (c.co + d.co) / 2
        a2, b2 = bm.verts.new(a.co.lerp(m0, s * 2)), bm.verts.new(b.co.lerp(m0, s * 2))
        c2, d2 = bm.verts.new(c.co.lerp(m1, s * 2)), bm.verts.new(d.co.lerp(m1, s * 2))
        bm.faces.remove(f)
        bm.faces.new((a, a2, d2, d)).material_index = ROCK
        bm.faces.new((b2, b, c, c2)).material_index = ROCK
        bm.faces.new((a2, b2, c2, d2)).material_index = GLOW
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)


def rubble(bm, rng, count=7, radius=1.25, size=0.32):
    """Suť kolem paty kamene."""
    for i in range(count):
        a = 2 * math.pi * i / count + rng.uniform(-0.3, 0.3)
        r = radius * rng.uniform(0.85, 1.2)
        s = size * rng.uniform(0.6, 1.3)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s,
                                         matrix=Matrix.Translation((math.cos(a) * r, math.sin(a) * r, s * 0.25)))
        for v in res["verts"]:
            v.co.x += rng.uniform(-0.2, 0.2) * s
            v.co.y += rng.uniform(-0.2, 0.2) * s
            v.co.z = max(0.0, (v.co.z - s * 0.25) * rng.uniform(0.45, 0.7) + s * 0.25)
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = BASE


def shard(rng, name, length=0.7, radius=0.16, glow_tip=True):
    """Malý plovoucí úlomek (dvojitý jehlan)."""
    bm = bmesh.new()
    sides = 4 if rng.random() < 0.5 else 5
    mid = [bm.verts.new((math.cos(2 * math.pi * k / sides) * radius * rng.uniform(0.8, 1.2),
                         math.sin(2 * math.pi * k / sides) * radius * rng.uniform(0.8, 1.2),
                         rng.uniform(-0.03, 0.03))) for k in range(sides)]
    top = bm.verts.new((0, 0, length * 0.6))
    bot = bm.verts.new((0, 0, -length * 0.4))
    for k in range(sides):
        f1 = bm.faces.new((mid[k], mid[(k + 1) % sides], top))
        f2 = bm.faces.new((mid[(k + 1) % sides], mid[k], bot))
        f1.material_index = GLOW if glow_tip and k % 2 == 0 else ROCK
        f2.material_index = ROCK
    return finish(bm, name)


def finish(bm, name):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    for m in CURRENT_MATS:  # sloty musí existovat dřív, jinak Blender indexy materiálů zahodí
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- jednotlivé kameny
def build(sid, rng):
    bm = bmesh.new()
    floats = []
    if sid == "metin_sorrow":
        # Ozvěny: štíhlý šestiboký obelisk se dvěma svítícími prstenci
        rings, sides_f, top = column(bm, rng, 6, 3.9, 0.85, taper=0.72, jitter=0.06, rings=7, tip=0.75)
        glow_panels(bm, sides_f[2] + sides_f[5], shrink=0.36)
        glow_panels(bm, [sides_f[3][0], sides_f[4][3]], shrink=0.5)
    elif sid == "metin_combat":
        # Hněv: rozeklaný pětiboký blok, nakloněný, s rudými trhlinami
        rings, sides_f, top = column(bm, rng, 5, 3.6, 1.0, taper=0.55, jitter=0.22, rings=6, tip=1.0, lean=(0.05, 0.02))
        glow_slit(bm, [sides_f[i][0] for i in range(1, 6)], width=0.16)
        glow_slit(bm, [sides_f[i][3] for i in range(0, 4)], width=0.2)
        column(bm, rng, 4, 1.6, 0.42, taper=0.4, jitter=0.25, rings=2, tip=0.5, lean=(-0.35, 0.15), offset=(-0.7, 0.35, 0.0))
    elif sid == "metin_battle":
        # Bouře: zkroucená čtyřboká věž, runy střídavě, 3 úlomky kolem
        rings, sides_f, top = column(bm, rng, 4, 4.1, 0.95, taper=0.45, twist=math.pi * 0.6, jitter=0.05, rings=8, tip=0.6)
        glow_panels(bm, [sides_f[i][(i) % 4] for i in range(1, 8)], shrink=0.42)
        for i in range(3):
            floats.append(shard(rng, "Float_%d" % i, length=0.8, radius=0.18))
    elif sid == "metin_greed":
        # Hlad: nižší kámen obklopený zahnutými tesáky
        rings, sides_f, top = column(bm, rng, 6, 3.0, 1.0, taper=0.6, jitter=0.12, rings=5, tip=0.8, bulge=0.12)
        glow_panels(bm, sides_f[2][::2] + sides_f[3][1::2], shrink=0.45)
        for i in range(5):
            a = 2 * math.pi * i / 5 + 0.3
            d = (math.cos(a), math.sin(a))
            _, fs, tp = column(bm, rng, 4, 1.9, 0.26, taper=0.25, jitter=0.1, rings=3, tip=0.45,
                               lean=(d[0] * 0.55, d[1] * 0.55), offset=(d[0] * 1.15, d[1] * 1.15, -0.05))
            for f in tp:
                f.material_index = GLOW
    elif sid == "metin_black":
        # Popel: ohořelý sedmiboký blok s plochým vrškem a žhavými uhlíky
        rings, sides_f, top = column(bm, rng, 7, 3.5, 1.05, taper=0.82, jitter=0.1, rings=6, flat_top=True)
        embers = [f for row in sides_f[1:6] for f in row if rng.random() < 0.28]
        glow_panels(bm, embers, shrink=0.5, depth=-0.04)
        glow_panels(bm, top, shrink=0.3, depth=-0.12)
        column(bm, rng, 5, 1.2, 0.5, taper=0.7, jitter=0.2, rings=2, flat_top=True, offset=(0.95, -0.6, 0.0))
    elif sid == "metin_darkness":
        # Soumrak: shluk fialových krystalů se svítícími hroty
        _, sf, tp = column(bm, rng, 6, 3.8, 0.7, taper=0.85, jitter=0.05, rings=4, tip=0.9)
        for f in tp:
            f.material_index = GLOW
        glow_panels(bm, [sf[2][1], sf[1][4]], shrink=0.42)
        for i, (a, h, r) in enumerate([(0.4, 2.4, 0.45), (2.4, 1.9, 0.4), (4.2, 2.8, 0.5), (5.4, 1.4, 0.32)]):
            d = (math.cos(a), math.sin(a))
            _, sf2, tp2 = column(bm, rng, 5, h, r, taper=0.85, jitter=0.06, rings=2, tip=0.55,
                                 lean=(d[0] * 0.35, d[1] * 0.35), offset=(d[0] * 0.65, d[1] * 0.65, -0.05))
            for f in tp2:
                f.material_index = GLOW
    elif sid == "metin_jealousy":
        # Šílenství: vyboulený zkroucený kámen se spirálou run a prstencem úlomků
        rings, sides_f, top = column(bm, rng, 6, 3.9, 0.9, taper=0.5, twist=-math.pi * 0.9, jitter=0.1, rings=9,
                                     tip=0.7, bulge=0.3)
        glow_panels(bm, [sides_f[i][i % 6] for i in range(0, 9)] + [sides_f[i][(i + 3) % 6] for i in range(1, 9)], shrink=0.4)
        for i in range(5):
            floats.append(shard(rng, "Float_%d" % i, length=0.55, radius=0.13))
    elif sid == "metin_war":
        # Válka: hranatý blok, do kterého jsou zabodnutá kopí, rudé trhliny
        rings, sides_f, top = column(bm, rng, 5, 3.7, 1.05, taper=0.62, jitter=0.16, rings=6, tip=0.7, lean=(0.03, -0.03))
        glow_slit(bm, [sides_f[i][(i * 2) % 5] for i in range(1, 6)], width=0.18)
        for i in range(4):
            a = 2 * math.pi * i / 4 + 0.5
            d = (math.cos(a), math.sin(a))
            # kopí trčí z kamene šikmo ven a nahoru, hrot svítí
            bz = 1.0 + 0.5 * (i % 2)
            column(bm, rng, 4, 2.2, 0.07, taper=0.9, jitter=0.0, rings=4, tip=0.0, lean=(d[0] * 0.5, d[1] * 0.5), offset=(d[0] * 0.45, d[1] * 0.45, bz))
            tx, ty = d[0] * (0.45 + 0.5 * 2.2), d[1] * (0.45 + 0.5 * 2.2)
            _, _, tp = column(bm, rng, 4, 0.45, 0.15, taper=0.1, jitter=0.0, rings=1, tip=0.3, lean=(d[0] * 0.6, d[1] * 0.6), offset=(tx, ty, bz + 2.2))
            for f in tp:
                f.material_index = GLOW
    elif sid == "metin_blood":
        # Krev: vyboulený rudý kámen, kolem 6 zahnutých klů se zářícími špičkami, krvavé žíly
        rings, sides_f, top = column(bm, rng, 7, 3.4, 1.0, taper=0.55, jitter=0.1, rings=7, tip=0.9, bulge=0.25)
        glow_slit(bm, [sides_f[i][i % 7] for i in range(1, 7)], width=0.14)
        glow_slit(bm, [sides_f[i][(i + 3) % 7] for i in range(1, 7)], width=0.12)
        for i in range(6):
            a = 2 * math.pi * i / 6
            d = (math.cos(a), math.sin(a))
            _, fs, tp = column(bm, rng, 5, 1.5, 0.2, taper=0.2, jitter=0.05, rings=3, tip=0.4,
                               lean=(-d[0] * 0.45, -d[1] * 0.45), offset=(d[0] * 1.25, d[1] * 1.25, -0.05))
            for f in tp:
                f.material_index = GLOW
    elif sid == "metin_ruin":
        # Zkáza: kámen rozlomený na dvě nakloněné půlky, mezi nimi jedovatě zelené jádro
        _, sf1, tp1 = column(bm, rng, 6, 3.6, 0.7, taper=0.5, jitter=0.12, rings=5, tip=0.6, lean=(-0.28, 0.05), offset=(-0.55, 0.0, 0.0))
        _, sf2, tp2 = column(bm, rng, 6, 3.2, 0.68, taper=0.5, jitter=0.12, rings=5, tip=0.5, lean=(0.3, -0.04), offset=(0.55, 0.0, 0.0))
        glow_panels(bm, [sf1[2][0], sf1[3][1], sf2[1][3], sf2[3][4]], shrink=0.4)
        _, _, core = column(bm, rng, 6, 2.6, 0.32, taper=0.6, jitter=0.02, rings=2, tip=0.5, offset=(0.0, 0.0, 0.2))
        for f in core:
            f.material_index = GLOW
        for i in range(3):
            floats.append(shard(rng, "Float_%d" % i, length=0.6, radius=0.15))
    elif sid == "metin_curse":
        # Prokletí: vysoký štíhlý obelisk, koruna hrotů nahoře, svítící pásy a kroužící runy
        rings, sides_f, top = column(bm, rng, 4, 4.6, 0.85, taper=0.55, jitter=0.03, rings=8, tip=0.0, flat_top=True)
        glow_panels(bm, [sides_f[i][k] for i in (2, 5) for k in range(4)], shrink=0.35)
        for i in range(5):
            a = 2 * math.pi * i / 5
            d = (math.cos(a), math.sin(a))
            _, _, tp = column(bm, rng, 4, 0.9, 0.11, taper=0.15, jitter=0.0, rings=1, tip=0.4,
                              lean=(d[0] * 0.3, d[1] * 0.3), offset=(d[0] * 0.3, d[1] * 0.3, 4.55))
            for f in tp:
                f.material_index = GLOW
        for i in range(6):
            floats.append(shard(rng, "Float_%d" % i, length=0.45, radius=0.12))
    rubble(bm, rng, count=rng.randint(6, 9), radius=1.25)
    stone = finish(bm, "Stone")
    return stone, floats


# ---------------------------------------------------------------- export + náhled
def place_floats(floats, rng):
    n = len(floats)
    for i, f in enumerate(floats):
        a = 2 * math.pi * i / n
        f.location = (math.cos(a) * 1.55, math.sin(a) * 1.55, 2.4 + 0.6 * math.sin(i * 2.1))
        f.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28))


def export_fbx(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             add_leaf_bones=False, path_mode="AUTO", embed_textures=False)


def render_preview(path, groups):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.render.resolution_x, sc.render.resolution_y = 2100, 620
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("W"); sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.42, 0.55, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=120, location=(10, 0, 0))
    ground = bpy.context.active_object
    ground.data.materials.append(material("Ground", lin((0.42, 0.5, 0.3))))
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    span = (len(groups) - 1) * 3.4
    cam.location = (span / 2, -36, 4.5)
    cam.rotation_euler = (math.radians(87), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT_FBX, exist_ok=True)
    os.makedirs(OUT_PREV, exist_ok=True)
    ids = ONLY.split(",") if ONLY else list(STONES)
    # 1) každý kámen zvlášť do FBX
    for sid in ids:
        clear_scene()
        rng = random.Random(sid)
        make_mats(sid)
        stone, floats = build(sid, rng)
        place_floats(floats, rng)
        export_fbx(os.path.join(OUT_FBX, sid + ".fbx"), [stone] + floats)
        print("[Fuanoh] export", sid, "verts=%d" % len(stone.data.vertices), "floats=%d" % len(floats))
    # 2) náhled všech vedle sebe
    if RENDER:
        clear_scene()
        groups = []
        for i, sid in enumerate(ids):
            rng = random.Random(sid)
            make_mats(sid, "_" + sid)
            stone, floats = build(sid, rng)
            place_floats(floats, rng)
            for ob in [stone] + floats:
                ob.name = sid + "_" + ob.name
                ob.location.x += i * 3.4
            groups.append(sid)
        render_preview(os.path.join(OUT_PREV, "fuanoh_stones.png"), groups)
        print("[Fuanoh] preview ->", os.path.join(OUT_PREV, "fuanoh_stones.png"))


main()
