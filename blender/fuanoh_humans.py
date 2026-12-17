"""Postavy hráčů (4 povolání × muž/žena) a NPC z vesnice – procedurální low-poly modely pro Blender 5.3.

Spuštění (na pozadí, neruší otevřený Blender):
    blender -b -P Tools/blender/fuanoh_humans.py -- [--render] [--only player_ninja_f]

Výstup: Unity/My project/Assets/_Project/Resources/Models/Humans/<id>.fbx
Díly (počátek = kloub, stejně jako HumanoidRig ve hře):
    Torso (boky, 0.95 m), Head (krk, 1.73 m), ArmL / ArmR (ramena), ForeL / ForeR (lokty, předloktí s dlaní),
    LegL / LegR (kyčle, stehna), ShinL / ShinR (kolena, holeně s botou)
Materiály (jména čte Unity):
    Armor, ArmorDark   – barva podle nasazené zbroje (u NPC podle barvy z Village.cs)
    Col_RRGGBB         – pevná barva (kůže, vlasy, kalhoty, kov…)
    Glow_RRGGBB        – svítící (oči cromera)
Souřadnice: Z nahoru, postava kouká do -Y, chodidla na Z = 0.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT_FBX = os.path.join(ROOT, "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Humans")
OUT_PREV = os.path.join(HERE, "previews")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--render" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else None

SKIN = "Col_EDC2A0"
HIP_Z, NECK_Z, SHOULDER_Z, LEG_Z = 0.95, 1.73, 1.50, 0.83
ELBOW_Z, KNEE_Z = 1.19, 0.45   # lokty a kolena (dvoudílné končetiny)


def lin(c):
    return tuple(x ** 2.2 for x in c)


def hexcol(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ---------------------------------------------------------------- materiály (registr jmen pro jeden model)
MAT_ORDER = []
PREVIEW_ARMOR = [(0.5, 0.45, 0.4)]


def M(name):
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


def build_materials(suffix=""):
    mats = []
    for n in MAT_ORDER:
        m = bpy.data.materials.new(n + suffix)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        if n == "Armor":
            c = PREVIEW_ARMOR[0]
        elif n == "ArmorDark":
            c = tuple(x * 0.72 for x in PREVIEW_ARMOR[0])
        else:
            c = hexcol(n.split("_")[1])
        b.inputs["Base Color"].default_value = (*lin(c), 1)
        b.inputs["Roughness"].default_value = 0.8
        if n.startswith("Glow_"):
            b.inputs["Emission Color"].default_value = (*lin(c), 1)
            b.inputs["Emission Strength"].default_value = 4.0
        mats.append(m)
    return mats


# ---------------------------------------------------------------- geometrie
def tube(bm, pts, sides=8, mat=0, phase=None, cap0=True, cap1=True):
    if phase is None:
        phase = math.pi / sides
    rings, n = [], len(pts)
    for i, (p, rx, ry) in enumerate(pts):
        p = V(p)
        t = (V(pts[min(i + 1, n - 1)][0]) - V(pts[max(i - 1, 0)][0])).normalized()
        ref = V((0, 0, 1)) if abs(t.z) < 0.9 else V((0, -1, 0))
        u = t.cross(ref).normalized()
        v = u.cross(t).normalized()
        if rx <= 0 and ry <= 0:
            rings.append([bm.verts.new(p)])
        else:
            rings.append([bm.verts.new(p + u * math.cos(a) * rx + v * math.sin(a) * ry)
                          for a in (2 * math.pi * k / sides + phase for k in range(sides))])
    faces = []
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(sides):
            k1 = (k + 1) % sides
            if len(A) == 1:
                faces.append(bm.faces.new((A[0], B[k1], B[k])))
            elif len(B) == 1:
                faces.append(bm.faces.new((A[k], A[k1], B[0])))
            else:
                faces.append(bm.faces.new((A[k], A[k1], B[k1], B[k])))
    if len(rings[0]) > 1 and cap0:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
    if len(rings[-1]) > 1 and cap1:
        faces.append(bm.faces.new(rings[-1]))
    for f in faces:
        f.material_index = mat
    return faces


def vtube(bm, x, y, rings, sides=8, mat=0, cap0=True, cap1=True):
    """Svislá trubice: rings = [(z, rx, ry, dy)] – střed (x, y+dy, z), rx do strany, ry dopředu/dozadu."""
    pts = [((x, y + dy, z), rx, ry) for (z, rx, ry, dy) in rings]
    return tube(bm, pts, sides=sides, mat=mat, cap0=cap0, cap1=cap1)


def gem(bm, center, radius, mat, axis=(0, -1, 0), sides=4):
    d = V(axis).normalized() * radius * 0.7
    c = V(center)
    return tube(bm, [(c - d, 0, 0), (c, radius, radius), (c + d, 0, 0)], sides=sides, mat=mat)


def box(bm, center, size, mat):
    c, s = V(center), V(size) / 2
    vs = [bm.verts.new(c + V((sx * s.x, sy * s.y, sz * s.z))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for q in idx:
        bm.faces.new([vs[i] for i in q]).material_index = mat


PARTS = []
MAT_IDX = {}


def part(name, origin, build):
    bm = bmesh.new()
    build(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = V(origin)
    bm.faces.ensure_lookup_table()
    mat_idx = [f.material_index for f in bm.faces]
    smooth = [f.smooth for f in bm.faces]
    for v in bm.verts:
        v.co -= o
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", smooth)   # jen plochy označené smooth (prsa) – zbytek ostré low-poly
    ob = bpy.data.objects.new(name, me)
    ob.location = o
    bpy.context.scene.collection.objects.link(ob)
    MAT_IDX[ob.name] = mat_idx
    PARTS.append(ob)
    return ob


def ring_band(bm, pts, half_w, out_n, mat):
    """Uzavřený pás po smyčce bodů: pts = [(střed, normála ven)], průřez obdélník (výška 2*half_w ve svislém směru, tloušťka 0.012)."""
    n = len(pts)
    rings = []
    for (c, nrm) in pts:
        up = V((0, 0, 1))
        o_ = nrm * 0.012
        rings.append([bm.verts.new(c + o_ + up * half_w), bm.verts.new(c + o_ - up * half_w), bm.verts.new(c - up * half_w), bm.verts.new(c + up * half_w)])
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(4):
            k1 = (k + 1) % 4
            bm.faces.new((A[k], A[k1], B[k1], B[k])).material_index = mat


def sash_band(bm, W, fem, mat):
    """Šerpa: elipsa kolem trupu ve šikmé rovině (vysoko u pravého ramene, nízko u levého boku), těsně na povrchu."""
    prof = [(0.97, 0.205 * W, 0.135), (1.04, 0.19 * W * (0.85 if fem else 1.0), 0.12), (1.3, 0.25 * W, 0.15), (1.5, 0.28 * W, 0.14), (1.58, 0.2 * W, 0.12)]

    def radius(z):
        z = max(prof[0][0], min(prof[-1][0], z))
        for a, b in zip(prof, prof[1:]):
            if a[0] <= z <= b[0]:
                f = (z - a[0]) / (b[0] - a[0])
                return a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f
        return prof[-1][1], prof[-1][2]
    pts = []
    N = 24
    for i in range(N):
        a = 2 * math.pi * i / N
        cx, cy = math.cos(a), math.sin(a)
        z = 1.25 + 0.24 * cx                     # +x (pravé rameno) nahoře, -x (levý bok) dole
        rx, ry = radius(z)
        extra = 0.02 + (0.035 if fem and cy < 0 and 1.22 < z < 1.45 else 0.0)   # přes hrudník
        p = V((cx * (rx + extra), cy * (ry + extra), z))
        nrm = V((cx / max(rx, 0.01), cy / max(ry, 0.01), 0)).normalized()
        pts.append((p, nrm))
    ring_band(bm, pts, 0.032, None, mat)


def hood_shell(bm, z0, top, h, is_hood, mat):
    """Kápě / šátek: skořepina kolem hlavy otevřená vpředu (otvor pro obličej), s vnitřní stranou."""
    yb = 0.03 if is_hood else 0.02
    rings = [(z0 - 0.03, 0.16, 0.15, 0.02, 0.9), (z0 + 0.08, 0.172, 0.168, 0.0, 1.0), (z0 + 0.18, 0.176, 0.172, 0.0, 1.0),
             (top + 0.05, 0.162, 0.158, 0.005, 0.85), (top + (0.12 if is_hood else 0.1), 0.115, 0.115, 0.02, 0.45),
             (top + (0.17 if is_hood else 0.13), 0.0, 0.0, 0.04 if is_hood else 0.01, 0.0)]
    steps = 14
    outer, inner = [], []
    for (z, rx, ry, dy, gap) in rings:
        ro, ri = [], []
        # úhel od zadní strany (+Y); otvor vpředu (-Y) široký podle 'gap'
        half_open = gap * 0.95    # rad od přední osy
        for k in range(steps + 1):
            a = -math.pi + half_open + (2 * math.pi - 2 * half_open) * k / steps   # od pravé přední hrany kolem zad k levé
            x = math.sin(a) * rx * h
            y = math.cos(a) * ry * h + yb + dy   # a = 0 vzadu (+Y), otvor vpředu (-Y)
            ro.append(bm.verts.new((x, y, z)))
            ri.append(bm.verts.new((x * 0.94, (y - yb - dy) * 0.94 + yb + dy, z)))
        outer.append(ro); inner.append(ri)
    for i in range(len(rings) - 1):
        for k in range(steps):
            bm.faces.new((outer[i][k], outer[i][k + 1], outer[i + 1][k + 1], outer[i + 1][k])).material_index = mat
            bm.faces.new((inner[i][k + 1], inner[i][k], inner[i + 1][k], inner[i + 1][k + 1])).material_index = mat
    # lem kolem otvoru a dole (spojí vnější a vnitřní stranu)
    for i in range(len(rings) - 1):
        for k in (0, steps):
            a, b, c, d = outer[i][k], outer[i + 1][k], inner[i + 1][k], inner[i][k]
            f = bm.faces.new((a, b, c, d) if k == 0 else (d, c, b, a))
            f.material_index = mat
    for k in range(steps):
        bm.faces.new((outer[0][k + 1], outer[0][k], inner[0][k], inner[0][k + 1])).material_index = mat


# ---------------------------------------------------------------- postava
def human(o):
    """o = slovník s popisem postavy (viz OUTFITS)."""
    fem = o.get("gender") == "f"
    W = o.get("width", 0.88 if fem else 1.0)        # šířka ramen/hrudi
    build = o.get("build", "normal")
    if build == "muscle":
        W *= 1.12
    hs = 0.95 if fem else 1.0                        # velikost hlavy
    armor, armor_d = M("Armor"), M("ArmorDark")
    skin = M(SKIN)
    hair = M(o.get("hair_col", "Col_1A1411"))
    pants = M(o.get("pants", "Col_3F322B"))
    boots = M(o.get("boots", "Col_33241A"))
    belt = M(o.get("belt", "Col_4D3219"))
    metal = M(o.get("metal", "Col_9A9CA3"))
    extras = set(o.get("extras", []))
    torso_kind = o.get("torso", "armor")
    sx = 0.33 * W if not fem else 0.30 * W / 0.88

    # --- trup
    def torso(bm):
        waist = 0.85 if fem else 1.0
        hipw = 1.12 if fem else 1.0
        top = armor
        if fem:
            # ženský trup: užší pas, hrudník vpředu plnější (prsa tvoří hlavní tvar, žádné přilepené tvary)
            vtube(bm, 0, 0, [(0.84, 0.2 * W * hipw, 0.13, 0), (1.04, 0.19 * W * waist, 0.12, 0), (1.18, 0.215 * W, 0.13, -0.008),
                             (1.27, 0.245 * W, 0.155, -0.022), (1.36, 0.26 * W, 0.16, -0.026), (1.44, 0.27 * W, 0.145, -0.012),
                             (1.52, 0.27 * W, 0.135, 0), (1.6, 0.17 * W, 0.11, 0)], sides=12, mat=top)
            for s in (-1, 1):
                if "shawl" in extras:
                    break   # pod šálem není vidět
                # měkce zaoblená prsa: široký, nízký elipsoid zasunutý do trupu, mírně do stran a dolů, vyhlazené stínování
                c = V((s * 0.08 * W, -0.1, 1.32))
                d = V((s * 0.2, -1.0, -0.25)).normalized()
                for f in tube(bm, [(c - d * 0.03, 0.084, 0.08), (c + d * 0.015, 0.088, 0.084), (c + d * 0.042, 0.076, 0.072),
                                   (c + d * 0.06, 0.048, 0.045), (c + d * 0.067, 0, 0)], sides=12, mat=top):
                    f.smooth = True
        else:
            vtube(bm, 0, 0, [(0.84, 0.2 * W * hipw, 0.13, 0), (1.04, 0.19 * W * waist, 0.12, 0), (1.3, 0.25 * W, 0.15, -0.01),
                             (1.5, 0.28 * W, 0.14, 0), (1.6, 0.17 * W, 0.11, 0)], sides=8, mat=top)
        vtube(bm, 0, 0, [(1.58, 0.075, 0.07, 0), (1.76, 0.065, 0.06, 0)], sides=6, mat=skin)  # krk
        # pás
        vtube(bm, 0, 0, [(0.97, 0.205 * W * (0.88 if fem else 1.0), 0.135, 0), (1.04, 0.2 * W * (0.88 if fem else 1.0), 0.13, 0)], sides=8, mat=belt)
        skirt = o.get("skirt", "tassets")
        if skirt == "tassets":
            vtube(bm, 0, 0, [(1.0, 0.22 * W * hipw, 0.15, 0), (0.62, 0.27 * W * hipw, 0.19, 0)], sides=8, mat=armor_d, cap0=False)
        elif skirt == "short":
            vtube(bm, 0, 0, [(1.0, 0.21 * W * hipw, 0.14, 0), (0.7, 0.24 * W * hipw, 0.17, 0)], sides=8, mat=armor_d, cap0=False)
        elif skirt == "robe":
            vtube(bm, 0, 0, [(1.02, 0.21 * W * hipw, 0.14, 0), (0.55, 0.3 * W * hipw, 0.22, 0), (0.1, 0.36 * W * hipw, 0.27, 0)], sides=10, mat=armor, cap0=False)
            if "trim_gold" in extras:
                vtube(bm, 0, 0, [(0.16, 0.355 * W * hipw, 0.265, 0), (0.1, 0.365 * W * hipw, 0.275, 0)], sides=10, mat=M("Col_E0B84A"))
        if "trim_gold" in extras:
            vtube(bm, 0, 0, [(0.96, 0.21 * W, 0.14, 0), (1.05, 0.205 * W, 0.135, 0)], sides=8, mat=M("Col_E0B84A"))
            tube(bm, [((0, -0.155, 1.56), 0.035, 0.012), ((0, -0.16, 1.05), 0.035, 0.012)], sides=4, mat=M("Col_E0B84A"))
        if "pauldrons" in extras or "horned" in extras:
            pm = M("Col_3A3338") if "horned" in extras else armor_d
            for s in (-1, 1):
                vtube(bm, s * (sx + 0.01), 0, [(1.44, 0.13, 0.13, 0), (1.55, 0.125, 0.125, 0), (1.62, 0, 0, 0)], sides=7, mat=pm)
                if "horned" in extras:
                    tube(bm, [((s * (sx + 0.04), 0, 1.6), 0.05, 0.05), ((s * (sx + 0.12), 0.0, 1.75), 0.03, 0.03), ((s * (sx + 0.13), 0.04, 1.86), 0, 0)], sides=5, mat=M("Col_D8D0C0"))
        if "cape" in extras:
            tube(bm, [((0, 0.16, 1.58), 0.24 * W, 0.02), ((0, 0.24, 1.0), 0.28 * W, 0.02), ((0, 0.3, 0.45), 0.31 * W, 0.02)], sides=4, mat=M(o.get("cape_col", "Col_5A0D14")), phase=math.pi / 4)
        if "sash" in extras:
            sash_band(bm, W, fem, M("Col_B31A1A"))
            # uzel na levém boku a dva volné konce
            kx = -0.2 * W
            gem(bm, (kx - 0.02, -0.07, 1.01), 0.045, M("Col_8E1414"), axis=(-1, -0.4, 0), sides=6)
            for k, (dx, dz) in enumerate(((-0.03, -0.24), (0.02, -0.2))):
                tube(bm, [((kx - 0.03, -0.09, 0.99), 0.035, 0.008), ((kx - 0.05 + dx, -0.11, 0.99 + dz * 0.5), 0.032, 0.007), ((kx - 0.04 + dx, -0.1, 0.99 + dz), 0.028, 0.006)],
                     sides=4, mat=M("Col_B31A1A"), phase=math.pi / 4)
        if "apron" in extras:
            tube(bm, [((0, -0.16, 1.32), 0.17 * W, 0.012), ((0, -0.21, 0.6), 0.2 * W, 0.012)], sides=4, mat=M(o.get("apron_col", "Col_5B3A22")), phase=math.pi / 4)
        if "shawl" in extras:
            vtube(bm, 0, 0, [(1.62, 0.2 * W, 0.14, 0), (1.5, 0.33 * W, 0.2, 0), (1.25, 0.3 * W, 0.19, 0.01)], sides=8, mat=M(o.get("shawl_col", "Col_6E3A4A")), cap0=False)
        if "keys" in extras:  # svazek klíčů u pasu (Skladník)
            kx = 0.2 * W
            tube(bm, [((kx + math.sin(a) * 0.045, -0.06, 0.93 + math.cos(a) * 0.045), 0.008, 0.008) for a in [i * math.pi / 5 for i in range(11)]], sides=4, mat=M("Col_C9A23A"), cap0=False, cap1=False)
            for k, dx in enumerate((-0.025, 0.0, 0.03)):
                box(bm, (kx + dx, -0.06, 0.86 - k * 0.01), (0.012, 0.01, 0.09), M("Col_8A8A90"))
        if "satchel" in extras:  # brašna přes rameno
            tube(bm, [((-0.22 * W, -0.16, 1.5), 0.025, 0.008), ((0.2 * W, -0.17, 1.0), 0.025, 0.008)], sides=4, mat=M("Col_4A2E1A"), phase=math.pi / 4)
            box(bm, (0.24 * W, -0.05, 0.95), (0.08, 0.2, 0.16), M("Col_5B3A22"))
        if "vest" in extras:
            for s in (-1, 1):
                tube(bm, [((s * 0.11 * W, -0.155, 1.55), 0.07, 0.012), ((s * 0.13 * W, -0.165, 1.02), 0.07, 0.012)], sides=4, mat=M(o.get("vest_col", "Col_7A1F1F")), phase=math.pi / 4)

    # --- hlava
    def head(bm):
        h = hs
        z0 = NECK_Z
        vtube(bm, 0, 0, [(z0 - 0.02, 0.07 * h, 0.07 * h, 0), (z0 + 0.04, 0.105 * h, 0.11 * h, -0.01), (z0 + 0.13, 0.135 * h, 0.14 * h, -0.005),
                         (z0 + 0.22, 0.14 * h, 0.145 * h, 0), (z0 + 0.3, 0.11 * h, 0.115 * h, 0.005), (z0 + 0.34, 0, 0, 0.005)], sides=8, mat=skin)
        ez = z0 + 0.17
        eye = M("Glow_FF2A10") if "glow_eyes" in extras else M("Col_141010")
        for s in (-1, 1):
            gem(bm, (s * 0.052 * h, -0.138 * h, ez), 0.022, eye)
            box(bm, (s * 0.055 * h, -0.14 * h, ez + 0.035), (0.05, 0.015, 0.014), hair if o.get("hair") != "bald" else M(o.get("beard_col", "Col_DDDDDD")))
        gem(bm, (0, -0.15 * h, ez - 0.045), 0.02, skin, axis=(0, -1, 0))  # nos
        if fem:
            box(bm, (0, -0.138 * h, ez - 0.095), (0.045, 0.012, 0.012), M("Col_B5585A"))  # rty
        style = o.get("hair", "short")
        top = z0 + 0.22

        def cap():
            vtube(bm, 0, 0.005, [(top - 0.005, 0.15 * h, 0.155 * h, 0.0), (top + 0.08, 0.128 * h, 0.13 * h, 0.005), (top + 0.13, 0, 0, 0.01)], sides=8, mat=hair)
            vtube(bm, 0, 0.075 * h, [(top + 0.06, 0.125 * h, 0.08 * h, 0), (z0 + 0.04, 0.11 * h, 0.07 * h, 0.0)], sides=8, mat=hair)
        if style in ("short", "topknot", "ponytail", "long", "bun", "spiky", "twin"):
            cap()
        if style == "topknot":
            vtube(bm, 0, 0.03, [(top + 0.1, 0.05, 0.05, 0), (top + 0.18, 0.055, 0.055, 0), (top + 0.22, 0, 0, 0)], sides=6, mat=hair)
        if style == "ponytail":
            tube(bm, [((0, 0.13 * h, top + 0.03), 0.05, 0.05), ((0, 0.19 * h, top - 0.1), 0.055, 0.045), ((0, 0.2 * h, z0 - 0.15), 0.04, 0.035), ((0, 0.19 * h, z0 - 0.25), 0, 0)], sides=6, mat=hair)
            vtube(bm, 0, 0.12 * h, [(top + 0.02, 0.035, 0.035, 0), (top + 0.05, 0.035, 0.035, 0)], sides=6, mat=M("Col_B31A1A"))
        if style == "long":
            tube(bm, [((0, 0.1 * h, top + 0.04), 0.14 * h, 0.06), ((0, 0.13 * h, z0 - 0.05), 0.15 * h, 0.05), ((0, 0.15 * h, z0 - 0.32 * (1.2 if fem else 0.8)), 0.13 * h, 0.04)], sides=6, mat=hair)
        if style == "bun":
            gem(bm, (0, 0.14 * h, top + 0.04), 0.075, hair, axis=(0, 1, 0.3), sides=7)
        if style == "spiky":
            for (x, y, z, dx, dy) in [(0, 0.0, top + 0.1, 0, 0.3), (-0.07, 0.03, top + 0.07, -0.6, 0.4), (0.07, 0.03, top + 0.07, 0.6, 0.4), (0, 0.09, top + 0.04, 0, 1)]:
                tube(bm, [((x, y, z), 0.045, 0.045), ((x + dx * 0.09, y + dy * 0.1, z + 0.1), 0, 0)], sides=4, mat=hair)
        if style == "twin":
            for s in (-1, 1):
                gem(bm, (s * 0.1 * h, 0.06, top + 0.07), 0.06, hair, axis=(s, 0.2, 0.4), sides=7)
        if style == "grey_bun":
            cap()
            if o.get("headgear") not in ("hood", "scarf"):   # pod šátkem drdol není vidět (dřív trčel skrz)
                gem(bm, (0, 0.13 * h, top + 0.02), 0.07, hair, axis=(0, 1, 0.2), sides=7)
        beard = o.get("beard")
        if beard:
            bc = M(o.get("beard_col", "Col_5A3A22"))
            ln = 0.22 if beard == "long" else 0.1
            tube(bm, [((0, -0.1 * h, ez - 0.075), 0.09 * h, 0.05), ((0, -0.125 * h, ez - 0.075 - ln * 0.6), 0.075 * h, 0.045), ((0, -0.11 * h, ez - 0.085 - ln), 0, 0)], sides=6, mat=bc)
        if "mustache" in extras or beard:
            mc = M(o.get("beard_col", "Col_3A2618"))
            tube(bm, [((-0.07 * h, -0.135 * h, ez - 0.08), 0.012, 0.012), ((0, -0.15 * h, ez - 0.065), 0.02, 0.016), ((0.07 * h, -0.135 * h, ez - 0.08), 0.012, 0.012)], sides=4, mat=mc)
        gear = o.get("headgear")
        if gear == "ninja":
            vtube(bm, 0, 0, [(z0 + 0.03, 0.115 * h, 0.12 * h, -0.012), (z0 + 0.145, 0.145 * h, 0.15 * h, -0.006)], sides=8, mat=M("Col_1E1E28"))
            vtube(bm, 0, 0, [(top - 0.005, 0.152 * h, 0.157 * h, 0), (top + 0.035, 0.15 * h, 0.155 * h, 0)], sides=8, mat=M("Col_B31A1A"))
            for s in (-1, 1):
                tube(bm, [((s * 0.03, 0.15 * h, top + 0.015), 0.03, 0.008), ((s * 0.09, 0.32 * h, top - 0.12), 0.025, 0.006)], sides=4, mat=M("Col_B31A1A"), phase=math.pi / 4)
        if gear == "headband_gold":
            vtube(bm, 0, 0, [(top - 0.01, 0.153 * h, 0.158 * h, 0), (top + 0.02, 0.152 * h, 0.157 * h, 0)], sides=8, mat=M("Col_E0B84A"))
            gem(bm, (0, -0.16 * h, top + 0.005), 0.03, M("Glow_E83A3A"))
        if gear in ("hood", "scarf"):
            hc = M(o.get("hood_col", "Col_2B3566"))
            hood_shell(bm, z0, top, h, gear == "hood", hc)
        if gear == "turban":
            tc = M(o.get("hood_col", "Col_E8DCC0"))
            vtube(bm, 0, 0.01, [(top - 0.03, 0.158 * h, 0.163 * h, 0), (top + 0.04, 0.19 * h, 0.195 * h, 0), (top + 0.11, 0.195 * h, 0.2 * h, 0.01), (top + 0.18, 0.13 * h, 0.135 * h, 0.015), (top + 0.21, 0, 0, 0.02)], sides=8, mat=tc)
            vtube(bm, 0, 0.01, [(top + 0.0, 0.165 * h, 0.17 * h, 0), (top + 0.025, 0.168 * h, 0.173 * h, 0)], sides=8, mat=M(o.get("turban_band", "Col_B8862E")))
            gem(bm, (0, -0.17 * h, top + 0.05), 0.03, M(o.get("turban_gem", "Glow_3AA0E8")))
        if gear == "strawhat":
            vtube(bm, 0, 0, [(top + 0.03, 0.34, 0.34, 0), (top + 0.06, 0.3, 0.3, 0), (top + 0.19, 0, 0, 0)], sides=10, mat=M("Col_C9A75A"))
        if gear == "cap":
            vtube(bm, 0, 0, [(top - 0.01, 0.155 * h, 0.16 * h, 0), (top + 0.06, 0.15 * h, 0.155 * h, 0), (top + 0.1, 0.1, 0.1, 0)], sides=8, mat=M(o.get("cap_col", "Col_7A1F1F")))

    part("Torso", (0, 0, HIP_Z), torso)
    part("Head", (0, 0, NECK_Z), head)

    # --- ruce: paže (rameno → loket) a předloktí s dlaní (loket → prsty)
    sleeve = {"armor": armor_d, "cloth": M(o.get("sleeve_col", "Col_6B5A48")), "wide": armor, "bare": skin}[o.get("sleeves", "armor")]
    ar = 0.058 if fem else 0.068
    if build == "muscle":
        ar *= 1.08
    for side, s in (("L", -1), ("R", 1)):
        S = V((s * sx, 0, SHOULDER_Z))
        E = V((s * sx, 0, ELBOW_Z))

        def upper(bm, x=S.x):
            # deltový sval, biceps, zúžení k lokti; spodní čepička překrývá loket při ohnutí
            vtube(bm, x, 0, [(SHOULDER_Z + 0.06, ar * 0.75, ar * 0.75, 0), (SHOULDER_Z + 0.01, ar * 1.12, ar * 1.08, 0), (1.36, ar * 1.02, ar * 1.02, -0.004),
                             (1.27, ar * 0.95, ar * 0.92, -0.006), (ELBOW_Z + 0.01, ar * 0.8, ar * 0.8, 0), (ELBOW_Z - 0.035, ar * 0.5, ar * 0.5, 0)], sides=8, mat=sleeve)
            if o.get("sleeves") == "bare":
                vtube(bm, x, 0, [(SHOULDER_Z + 0.06, ar * 1.2, ar * 1.2, 0), (1.32, ar * 1.12, ar * 1.12, 0)], sides=8, mat=armor)
        part("Arm" + side, S, upper)

        def fore(bm, x=E.x, s=s):
            fs = skin if o.get("sleeves") == "bare" else sleeve
            vtube(bm, x, 0, [(ELBOW_Z + 0.04, ar * 0.62, ar * 0.62, 0), (ELBOW_Z - 0.01, ar * 0.86, ar * 0.86, -0.004), (1.08, ar * 0.84, ar * 0.8, -0.01),
                             (0.985, ar * 0.66, ar * 0.62, -0.014)], sides=8, mat=fs)
            if o.get("sleeves") == "wide":
                vtube(bm, x, 0, [(1.16, ar * 1.05, ar * 1.05, -0.005), (0.97, ar * 1.95, ar * 1.85, -0.03)], sides=8, mat=armor, cap1=False)
            if "bracers" in extras:
                vtube(bm, x, 0, [(1.11, ar * 0.98, ar * 0.95, -0.01), (0.99, ar * 0.84, ar * 0.8, -0.015)], sides=8, mat=metal)
                vtube(bm, x, 0, [(1.115, ar * 1.02, ar * 0.99, -0.01), (1.095, ar * 1.02, ar * 0.99, -0.01)], sides=8, mat=M("Col_4D3219"))
            # dlaň (sevřená pěst) a palec
            vtube(bm, x, -0.012, [(0.99, ar * 0.62, ar * 0.5, 0), (0.95, ar * 0.82, ar * 0.62, -0.006), (0.885, ar * 0.84, ar * 0.66, -0.01),
                                   (0.845, ar * 0.62, ar * 0.5, -0.008), (0.83, 0, 0, -0.006)], sides=6, mat=skin)
            tube(bm, [((x - s * ar * 0.55, -0.03, 0.955), 0.018, 0.016), ((x - s * ar * 0.62, -0.065, 0.915), 0.016, 0.014), ((x - s * ar * 0.5, -0.075, 0.885), 0, 0)], sides=5, mat=skin)
        part("Fore" + side, E, fore)

    # --- nohy: stehno (kyčel → koleno) a holeň s botou (koleno → chodidlo)
    lr = 0.085 if fem else 0.092
    for side, s in (("L", -1), ("R", 1)):
        Lp = V((s * 0.125, 0, LEG_Z))
        K = V((s * 0.125, 0, KNEE_Z))

        def thigh(bm, x=Lp.x):
            vtube(bm, x, 0, [(LEG_Z + 0.09, lr * 1.05, lr * 1.05, 0), (LEG_Z - 0.02, lr * 1.12, lr * 1.1, -0.004), (0.62, lr * 0.98, lr * 0.98, -0.01),
                             (KNEE_Z + 0.02, lr * 0.8, lr * 0.82, -0.008), (KNEE_Z - 0.04, lr * 0.55, lr * 0.55, -0.004)], sides=8, mat=pants)
        part("Leg" + side, Lp, thigh)

        def shin(bm, x=K.x):
            vtube(bm, x, 0, [(KNEE_Z + 0.045, lr * 0.6, lr * 0.6, -0.006), (KNEE_Z - 0.01, lr * 0.82, lr * 0.84, -0.008), (0.36, lr * 0.84, lr * 0.9, 0.004),
                             (0.26, lr * 0.68, lr * 0.72, 0.0)], sides=8, mat=pants)
            if "bracers" in extras:  # chránič kolena u obrněných povolání
                gem(bm, (x, -lr * 0.78, KNEE_Z - 0.005), 0.05, metal, axis=(0, -1, 0), sides=6)
            vtube(bm, x, 0, [(0.33, lr * 0.9, lr * 0.94, 0.003), (0.31, lr * 0.92, lr * 0.96, 0.003), (0.12, lr * 0.8, lr * 0.85, 0.0), (0.05, lr * 0.84, lr * 0.88, 0.0)], sides=8, mat=boots)
            tube(bm, [((x, 0.04, 0.055), 0.075, 0.055), ((x, -0.06, 0.05), 0.072, 0.05), ((x, -0.15, 0.04), 0.058, 0.034), ((x, -0.19, 0.03), 0.03, 0.02)], sides=6, mat=boots)
            tube(bm, [((x, 0.05, 0.012), 0.078, 0.014), ((x, -0.18, 0.012), 0.062, 0.014)], sides=6, mat=M("Col_1E1612"))   # podrážka
        part("Shin" + side, K, shin)


# ---------------------------------------------------------------- katalog postav
WAR = dict(torso="armor", skirt="tassets", sleeves="armor", extras=["pauldrons", "bracers"], pants="Col_3A2E26", boots="Col_2E2018")
SHA = dict(torso="robe", skirt="robe", sleeves="wide", headgear="headband_gold", extras=["trim_gold"], pants="Col_3A2E26", boots="Col_4A2A1A")
NIN = dict(torso="armor", skirt="short", sleeves="armor", headgear="ninja", extras=["sash", "bracers"], pants="Col_23232E", boots="Col_1A1A22")
CRO = dict(torso="armor", skirt="tassets", sleeves="armor", extras=["horned", "cape", "glow_eyes", "bracers"], pants="Col_2A2228", boots="Col_1E1418")

OUTFITS = {
    "player_warrior_m": dict(WAR, gender="m", build="muscle", hair="topknot"),
    "player_warrior_f": dict(WAR, gender="f", hair="ponytail"),
    "player_shaman_m": dict(SHA, gender="m", build="muscle", hair="topknot", beard="short", beard_col="Col_1A1411"),
    "player_shaman_f": dict(SHA, gender="f", hair="long"),
    "player_ninja_m": dict(NIN, gender="m", hair="short"),
    "player_ninja_f": dict(NIN, gender="f", hair="ponytail"),
    "player_cromer_m": dict(CRO, gender="m", hair="spiky"),
    "player_cromer_f": dict(CRO, gender="f", hair="long", hair_col="Col_2A1420"),
    # NPC z vesnice Reeka (stejně pojmenovaná NPC v Sodenu použijí stejný model)
    "npc_blacksmith": dict(gender="m", build="muscle", hair="bald", beard="short", beard_col="Col_6A3A1E", torso="armor", skirt="short", sleeves="bare",
                           extras=["apron"], apron_col="Col_4A2E1A", pants="Col_3A3028"),
    "npc_weapon_merchant": dict(gender="m", hair="short", torso="armor", skirt="short", sleeves="cloth", sleeve_col="Col_D9CBA8", headgear="cap", cap_col="Col_5A1515",
                                extras=["vest", "mustache"], vest_col="Col_2A2A2A", pants="Col_4A3B2A"),
    "npc_armor_merchant": dict(gender="m", build="muscle", hair="short", hair_col="Col_4A3420", beard="short", beard_col="Col_4A3420", torso="armor", skirt="tassets",
                               sleeves="armor", extras=["pauldrons", "bracers"], pants="Col_3A3A44"),
    "npc_general_store": dict(gender="f", hair="bun", hair_col="Col_3A2214", torso="armor", skirt="robe", sleeves="cloth", sleeve_col="Col_E6D8BC",
                              extras=["apron"], apron_col="Col_EFE6D2"),
    "npc_guard": dict(gender="m", build="muscle", hair="short", torso="armor", skirt="tassets", sleeves="armor", extras=["pauldrons", "bracers"], pants="Col_2E2A28"),
    "npc_teleporter": dict(gender="m", hair="short", beard="short", beard_col="Col_8A8A90", torso="robe", skirt="robe", sleeves="wide", headgear="hood",
                           hood_col="Col_1F2A5A", extras=["trim_gold"]),
    "npc_skill_master": dict(gender="m", hair="bald", beard="long", beard_col="Col_EEEEEE", torso="robe", skirt="robe", sleeves="wide", extras=["trim_gold"]),
    "npc_old_woman": dict(gender="f", hair="grey_bun", hair_col="Col_BFBEBA", torso="robe", skirt="robe", sleeves="cloth", sleeve_col="Col_5A4A44",
                          headgear="scarf", hood_col="Col_7A3046", extras=["shawl"], shawl_col="Col_5A2A3A"),
    "npc_villager": dict(gender="m", hair="short", torso="armor", skirt="short", sleeves="cloth", sleeve_col="Col_A89A7A", headgear="strawhat",
                         pants="Col_5A4A32", boots="Col_4A3A2A"),
    # Skladník – stejný v obou vesnicích
    "npc_storekeeper": dict(gender="m", hair="short", hair_col="Col_8A8580", beard="short", beard_col="Col_9A958F", torso="armor", skirt="short", sleeves="cloth",
                            sleeve_col="Col_C9B48A", headgear="cap", cap_col="Col_3A4A2A", extras=["vest", "keys", "satchel", "mustache"], vest_col="Col_3A4A2A",
                            pants="Col_4A3A2A", boots="Col_3A2A1E"),
    # Koniař u ohrady v Reece – kožená vesta, brašna s ovsem, hnědá čapka
    "npc_stablemaster": dict(gender="m", build="muscle", hair="short", hair_col="Col_5A3A22", beard="short", beard_col="Col_5A3A22", torso="armor", skirt="short",
                             sleeves="cloth", sleeve_col="Col_E2D2B0", headgear="cap", cap_col="Col_6A4224", extras=["vest", "satchel"], vest_col="Col_7A4A26",
                             pants="Col_4A4032", boots="Col_3A2618"),
    # NPC z vesnice Soden (step, pískovec, modré a žluté střechy) – jen ta, která mají jiné jméno než v Reece
    "npc_soden_blacksmith": dict(gender="m", build="muscle", hair="topknot", hair_col="Col_2A1A12", beard="long", beard_col="Col_2A1A12", torso="armor", skirt="short",
                                 sleeves="bare", extras=["apron", "bracers"], apron_col="Col_3A2416", pants="Col_4A3A2A", boots="Col_3A2A1E"),
    "npc_soden_weapon_master": dict(gender="m", build="muscle", hair="short", beard="short", beard_col="Col_2A1A12", torso="armor", skirt="tassets", sleeves="armor",
                                    headgear="turban", hood_col="Col_1F3F7A", turban_band="Col_E0B84A", extras=["pauldrons", "bracers", "cape", "mustache"],
                                    cape_col="Col_C9A23A", pants="Col_3A3028"),
    "npc_soden_armorer": dict(gender="m", hair="short", hair_col="Col_6A6A6A", beard="long", beard_col="Col_8A8A8A", torso="armor", skirt="tassets", sleeves="cloth",
                              sleeve_col="Col_7A6A50", headgear="cap", cap_col="Col_2A3A6A", extras=["vest", "bracers"], vest_col="Col_3A2A1E", pants="Col_3A3A44"),
    "npc_soden_merchant": dict(gender="f", hair="long", hair_col="Col_1A1411", torso="armor", skirt="robe", sleeves="cloth", sleeve_col="Col_E8DCC0",
                               headgear="turban", hood_col="Col_C9A23A", turban_band="Col_8A1F3A", turban_gem="Glow_E83A8A", extras=["shawl", "trim_gold"], shawl_col="Col_1F3F7A"),
    "npc_soden_guard": dict(gender="m", build="muscle", hair="short", torso="armor", skirt="tassets", sleeves="armor", extras=["pauldrons", "bracers", "cape"],
                            cape_col="Col_1F3F7A", pants="Col_2E2A28", boots="Col_2A1E16"),
    "npc_soden_resident": dict(gender="m", hair="short", beard="short", beard_col="Col_3A2618", torso="armor", skirt="short", sleeves="cloth", sleeve_col="Col_E8DCC0",
                               headgear="turban", hood_col="Col_E8DCC0", turban_band="Col_7A3A1E", turban_gem="Col_7A3A1E", extras=["vest"], vest_col="Col_7A3A1E",
                               pants="Col_6A5A40", boots="Col_4A3A2A"),
}

# barva „Armor“ jen pro náhled (ve hře ji určí vybavení / Village.cs)
PREVIEW_ARMOR_COL = {
    "player_warrior": (0.55, 0.5, 0.45), "player_shaman": (0.55, 0.15, 0.2), "player_ninja": (0.25, 0.25, 0.3), "player_cromer": (0.3, 0.22, 0.28),
    "npc_blacksmith": (0.45, 0.3, 0.2), "npc_weapon_merchant": (0.6, 0.2, 0.18), "npc_armor_merchant": (0.25, 0.35, 0.55), "npc_general_store": (0.65, 0.5, 0.6),
    "npc_guard": (0.5, 0.15, 0.12), "npc_teleporter": (0.25, 0.3, 0.6), "npc_skill_master": (0.55, 0.45, 0.2), "npc_old_woman": (0.35, 0.3, 0.4),
    "npc_villager": (0.5, 0.55, 0.4), "npc_storekeeper": (0.4, 0.32, 0.22), "npc_stablemaster": (0.45, 0.4, 0.3),
    "npc_soden_blacksmith": (0.45, 0.3, 0.2), "npc_soden_weapon_master": (0.55, 0.35, 0.12), "npc_soden_armorer": (0.2, 0.3, 0.55),
    "npc_soden_merchant": (0.6, 0.45, 0.55), "npc_soden_guard": (0.2, 0.28, 0.5), "npc_soden_resident": (0.6, 0.55, 0.35),
}


def preview_armor(mid):
    for k, v in PREVIEW_ARMOR_COL.items():
        if mid.startswith(k):
            return v
    return (0.5, 0.45, 0.4)


# ---------------------------------------------------------------- export + náhled
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear()
    MAT_ORDER.clear()
    MAT_IDX.clear()


def assign(objs, mats):
    for ob in objs:
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
        idx = MAT_IDX.get(ob.name)
        if idx and len(idx) == len(ob.data.polygons):
            ob.data.polygons.foreach_set("material_index", idx)
            ob.data.update()


def export(path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in PARTS:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE",
                             add_leaf_bones=False, embed_textures=False)


def render(path, n, spacing):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.render.resolution_x, sc.render.resolution_y = 2400, 700
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.42, 0.55, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin((0.42, 0.5, 0.3)), 1)
    g.data.materials.append(gm)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(45), math.radians(10), math.radians(-30))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    span = (n - 1) * spacing
    cam.data.ortho_scale = max(span + 1.6, 8.0)
    cam.location = (span / 2, -20, 1.15)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT_FBX, exist_ok=True)
    os.makedirs(OUT_PREV, exist_ok=True)
    ids = [ONLY] if ONLY else list(OUTFITS)
    # v0.22.0: hráči mají nové modely z Tools/blender/chars/variant_b.py (--game) – staré se už nepřepisují
    ids = [i for i in ids if not i.startswith("player_") or "--old-players" in sys.argv]
    for mid in ids:
        clear()
        human(OUTFITS[mid])
        PREVIEW_ARMOR[0] = preview_armor(mid)
        assign(PARTS, build_materials())
        export(os.path.join(OUT_FBX, mid + ".fbx"))
        print("[Fuanoh] export", mid, "verts=%d" % sum(len(o.data.vertices) for o in PARTS), "mats=%d" % len(MAT_ORDER))
    if RENDER:
        for group, sel in (("players", [i for i in ids if i.startswith("player_")]), ("npcs", [i for i in ids if i.startswith("npc_") and not i.startswith("npc_soden")]), ("npcs_soden", [i for i in ids if i.startswith("npc_soden")])):
            if not sel:
                continue
            clear()
            spacing = 1.0
            for i, mid in enumerate(sel):
                start = len(PARTS)
                MAT_ORDER.clear()
                human(OUTFITS[mid])
                PREVIEW_ARMOR[0] = preview_armor(mid)
                mats = build_materials("_" + mid)
                assign(PARTS[start:], mats)
                for ob in PARTS[start:]:
                    old = ob.name
                    ob.name = mid + "_" + ob.name
                    MAT_IDX[ob.name] = MAT_IDX.pop(old)
                    # natočení o 20° ať je vidět i bok
                    a = math.radians(-20)
                    x, y = ob.location.x, ob.location.y
                    ob.location = (x * math.cos(a) - y * math.sin(a) + i * spacing, x * math.sin(a) + y * math.cos(a), ob.location.z)
                    ob.rotation_euler.z = a
            render(os.path.join(OUT_PREV, "fuanoh_%s.png" % group), len(sel), spacing)
            print("[Fuanoh] preview", group)


main()
