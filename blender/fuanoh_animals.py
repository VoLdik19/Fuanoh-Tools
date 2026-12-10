"""Zvířata a monstra z první mapy (Reeka) – procedurální low-poly modely pro Blender 5.3.

Spuštění (na pozadí, neruší otevřený Blender):
    blender -b -P Tools/blender/fuanoh_animals.py -- [--render] [--only wolf]

Výstup: Unity/My project/Assets/_Project/Resources/Models/Animals/<druh>.fbx
Druhy: dog (šakal), wolf (všichni vlci + boss Stříbrohřbet), boar (kanci), bear (medvědi), tiger (tygři), ape (boss Skalní kolos), horse (jezdecký kůň se sedlem).

Model je rozdělený na díly s počátkem v kloubu – Unity je rozpohybuje kódem (QuadrupedRig / ApeRig):
    čtyřnožci: Body, Head, Tail, Leg0..Leg3
    opice, golem, boss chrámu:     Body, Head, ArmL, ArmR, LegL, LegR
Materiály (jména čte Unity a nahrazuje je herními barvami):
    Fur (barva monstra), Dark (tmavší srst), Light (břicho, tlama), Eye (svítící oči), Nose, Tusk (kly, drápy), Stripe (pruhy), Stone (kamenné hroty)
Souřadnice: Blender Z nahoru, zvíře kouká do -Y, 1 jednotka = 1 m (před zvětšením MobDef.scale).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT_FBX = os.path.join(ROOT, "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Animals")
OUT_PREV = os.path.join(HERE, "previews")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--render" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else None

MAT_NAMES = ["Fur", "Dark", "Light", "Eye", "Nose", "Tusk", "Stripe", "Stone", "Hair", "Leather", "Cloth", "Metal"]
FUR, DARK, LIGHT, EYE, NOSE, TUSK, STRIPE, STONE, HAIR, LEATHER, CLOTH, METAL = range(12)

# barvy jen pro náhled (ve hře je přepíše kód podle MobDef.color)
PREVIEW = {
    "dog": (0.55, 0.42, 0.30), "wolf": (0.50, 0.48, 0.45), "boar": (0.40, 0.30, 0.22),
    "bear": (0.35, 0.25, 0.18), "tiger": (0.90, 0.55, 0.15), "ape": (0.45, 0.42, 0.40),
    "horse": (0.55, 0.33, 0.18), "golem": (0.36, 0.34, 0.38), "temple_boss": (0.2, 0.16, 0.2),
}


def lin(c):
    return tuple(x ** 2.2 for x in c)


def make_mats(fur, suffix=""):
    def mat(name, c, emit=0.0, rough=0.9):
        m = bpy.data.materials.new(name + suffix)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*lin(c), 1)
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = (*lin(c), 1)
            b.inputs["Emission Strength"].default_value = emit
        m.diffuse_color = (*lin(c), 1)
        return m
    dark = tuple(x * 0.62 for x in fur)
    light = tuple(x + (y - x) * 0.5 for x, y in zip(fur, (0.92, 0.86, 0.74)))
    return [mat("Fur", fur), mat("Dark", dark), mat("Light", light), mat("Eye", (1.0, 0.32, 0.1), emit=4.0),
            mat("Nose", (0.06, 0.05, 0.05), rough=0.4), mat("Tusk", (0.95, 0.92, 0.82), rough=0.5),
            mat("Stripe", (0.12, 0.09, 0.07)), mat("Stone", (0.3, 0.3, 0.32)),
            mat("Hair", (0.1, 0.07, 0.05), rough=0.7), mat("Leather", (0.3, 0.17, 0.08), rough=0.6),
            mat("Cloth", (0.5, 0.1, 0.09)), mat("Metal", (0.72, 0.7, 0.66), rough=0.3)]


# ---------------------------------------------------------------- stavební funkce
def tube(bm, pts, sides=6, mat=FUR, phase=None, cap0=True, cap1=True, res=1):
    """Trubice přes body pts = [(pozice, poloměr do strany, poloměr nahoru)]; poloměr 0 = špička.
    res > 1 vloží mezi body další prstence (jemnější síť, např. kvůli pruhům)."""
    if res > 1:
        fine = []
        for i in range(len(pts) - 1):
            (p0, x0, y0), (p1, x1, y1) = pts[i], pts[i + 1]
            for k in range(res):
                f = k / res
                if f > 0 and (x1 <= 0 and y1 <= 0):
                    pass
                fine.append((V(p0).lerp(V(p1), f), x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
        fine.append(pts[-1])
        pts = fine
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


def spike(bm, base, direction, radius, length, sides=4, mat=DARK):
    d = V(direction).normalized()
    return tube(bm, [(V(base) - d * radius * 0.3, radius, radius), (V(base) + d * length, 0, 0)], sides=sides, mat=mat)


def gem(bm, center, radius, mat=EYE, axis=(1, 0, 0)):
    d = V(axis).normalized() * radius * 0.8
    c = V(center)
    return tube(bm, [(c - d, 0, 0), (c, radius, radius), (c + d, 0, 0)], sides=4, mat=mat)


def shade(bm, faces=None, belly=None, back=None, front=None, stripes=None, stripe_axis="y"):
    """Obarví stěny podle směru normály: břicho světlejší, hřbet tmavší, pruhy podle polohy."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in (faces or bm.faces):
        if not f.is_valid or f.material_index != FUR:
            continue
        f.normal_update()
        n, c = f.normal, f.calc_center_median()
        if stripes:
            freq, width = stripes
            coord = c.y if stripe_axis == "y" else c.z
            if (coord * freq) % 1.0 < width and n.z > -0.35:
                f.material_index = STRIPE
                continue
        if belly is not None and n.z < belly:
            f.material_index = LIGHT
        elif back is not None and n.z > back:
            f.material_index = DARK
        elif front is not None and n.y < front:
            f.material_index = LIGHT


PARTS = []


def part(name, origin, build):
    """Jeden díl modelu: geometrie se postaví v souřadnicích zvířete, počátek objektu = kloub."""
    bm = bmesh.new()
    build(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = V(origin)
    for v in bm.verts:
        v.co -= o
    me = bpy.data.meshes.new(name)
    for m in MATS:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    ob.location = o
    bpy.context.scene.collection.objects.link(ob)
    PARTS.append(ob)
    return ob


# ---------------------------------------------------------------- psovité šelmy (šakal, vlk)
def canine(sh, bl, bw, bh, hd, ear, tr, saddle=True, bushy=1.0):
    zc = sh + bh * 0.55
    N = V((0, -bl * 1.12, zc + bh * 0.85))     # krk / kloub hlavy
    T = V((0, bl + 0.04, zc + 0.02))            # kořen ocasu

    def body(bm):
        tube(bm, [((0, bl + 0.06, zc - 0.01), bw * 0.5, bh * 0.55), ((0, bl * 0.75, zc), bw * 0.88, bh * 0.92),
                  ((0, 0.1, zc + 0.01), bw * 0.95, bh * 0.95), ((0, -bl * 0.5, zc + 0.05), bw * 1.1, bh * 1.15),
                  ((0, -bl * 0.9, zc + bh * 0.4), bw * 0.85, bh * 0.95), (N + V((0, 0.02, -0.02)), bw * 0.55, bh * 0.6)], sides=7)
        shade(bm, belly=-0.55, back=0.8 if saddle else None)

    def head(bm):
        tube(bm, [(N + V((0, 0.03, 0.02)), hd * 0.42, hd * 0.45), (N + V((0, -hd * 0.5, hd * 0.12)), hd * 0.55, hd * 0.52),
                  (N + V((0, -hd * 1.05, hd * 0.06)), hd * 0.36, hd * 0.34), (N + V((0, -hd * 1.55, -hd * 0.02)), hd * 0.22, hd * 0.2),
                  (N + V((0, -hd * 1.8, -hd * 0.04)), hd * 0.14, hd * 0.12), (N + V((0, -hd * 1.88, -hd * 0.04)), 0, 0)], sides=6)
        shade(bm, belly=-0.45)
        for s in (-1, 1):
            spike(bm, N + V((s * hd * 0.3, -hd * 0.42, hd * 0.42)), (s * 0.25, 0.15, 1), hd * 0.17 * ear, hd * 0.55 * ear, sides=3, mat=DARK)
            gem(bm, N + V((s * hd * 0.3, -hd * 0.98, hd * 0.25)), hd * 0.075, EYE, axis=(s, -0.3, 0))
        gem(bm, N + V((0, -hd * 1.86, -hd * 0.02)), hd * 0.09, NOSE, axis=(0, -1, 0))

    def tail(bm):
        tube(bm, [(T, tr * 0.6, tr * 0.6), (T + V((0, 0.16, 0.02)), tr * 0.8 * bushy, tr * 0.8 * bushy),
                  (T + V((0, 0.36, -0.1)), tr * bushy, tr * bushy), (T + V((0, 0.5, -0.27)), tr * 0.8 * bushy, tr * 0.8 * bushy),
                  (T + V((0, 0.56, -0.42)), 0, 0)], sides=5, mat=DARK if saddle else FUR)

    part("Body", (0, 0, zc), body)
    part("Head", N, head)
    part("Tail", T, tail)
    lw = bw / 0.24
    for i, (x, front) in enumerate([(-1, True), (1, True), (-1, False), (1, False)]):
        x *= bw * 0.55
        y = -bl * 0.68 if front else bl * 0.7
        top = V((x, y, sh))

        def leg(bm, x=x, y=y, front=front):
            if front:
                pts = [((x, y, sh + 0.06), 0.075 * lw, 0.085 * lw), ((x, y - 0.02, sh * 0.55), 0.055 * lw, 0.055 * lw),
                       ((x, y + 0.02, sh * 0.18), 0.042 * lw, 0.042 * lw), ((x, y - 0.03, 0.04), 0.05 * lw, 0.045 * lw), ((x, y - 0.04, 0.0), 0.04 * lw, 0.03 * lw)]
            else:
                pts = [((x, y, sh + 0.08), 0.1 * lw, 0.11 * lw), ((x, y + 0.09, sh * 0.55), 0.062 * lw, 0.062 * lw),
                       ((x, y + 0.03, sh * 0.2), 0.042 * lw, 0.042 * lw), ((x, y - 0.03, 0.04), 0.05 * lw, 0.045 * lw), ((x, y - 0.04, 0.0), 0.04 * lw, 0.03 * lw)]
            fs = tube(bm, pts, sides=5)
            for f in fs[-6:]:
                f.material_index = DARK
        part("Leg%d" % i, top, leg)


# ---------------------------------------------------------------- kanec
def boar():
    sh, bl, bw, bh = 0.33, 0.62, 0.34, 0.33
    zc = sh + bh * 0.55
    N = V((0, -bl * 0.98, zc + 0.04))
    T = V((0, bl + 0.05, zc + 0.08))

    def body(bm):
        tube(bm, [((0, bl + 0.08, zc), bw * 0.55, bh * 0.6), ((0, bl * 0.7, zc + 0.02), bw * 0.95, bh * 0.95),
                  ((0, 0.0, zc + 0.04), bw * 1.05, bh * 1.05), ((0, -bl * 0.6, zc + 0.08), bw * 1.05, bh * 1.15),
                  (N + V((0, 0.04, 0.0)), bw * 0.8, bh * 0.85)], sides=7)
        shade(bm, belly=-0.55)
        for i in range(7):  # štětiny na hřbetě
            y = -bl * 0.7 + i * 0.16
            spike(bm, (0, y, zc + bh * 1.0 + 0.02 - abs(y) * 0.08), (0, 0.5, 1), 0.07, 0.17, sides=3, mat=DARK)

    def head(bm):
        tube(bm, [(N + V((0, 0.02, 0.0)), 0.26, 0.29), (N + V((0, -0.2, -0.02)), 0.24, 0.26), (N + V((0, -0.42, -0.08)), 0.16, 0.16),
                  (N + V((0, -0.55, -0.1)), 0.12, 0.11)], sides=6)
        shade(bm, belly=-0.5)
        tube(bm, [(N + V((0, -0.55, -0.1)), 0.12, 0.11), (N + V((0, -0.58, -0.1)), 0.11, 0.1)], sides=6, mat=NOSE)
        for s in (-1, 1):
            tube(bm, [(N + V((s * 0.1, -0.44, -0.16)), 0.032, 0.032), (N + V((s * 0.15, -0.5, -0.07)), 0.026, 0.026),
                      (N + V((s * 0.15, -0.46, 0.04)), 0, 0)], sides=4, mat=TUSK)
            spike(bm, N + V((s * 0.18, -0.02, 0.2)), (s * 0.8, 0.3, 0.7), 0.07, 0.15, sides=3, mat=DARK)
            gem(bm, N + V((s * 0.17, -0.24, 0.1)), 0.03, EYE, axis=(s, -0.3, 0))

    def tail(bm):
        tube(bm, [(T, 0.03, 0.03), (T + V((0, 0.1, -0.05)), 0.025, 0.025), (T + V((0, 0.12, -0.15)), 0.02, 0.02), (T + V((0, 0.08, -0.2)), 0, 0)], sides=4, mat=DARK)

    part("Body", (0, 0, zc), body)
    part("Head", N, head)
    part("Tail", T, tail)
    for i, (x, front) in enumerate([(-1, True), (1, True), (-1, False), (1, False)]):
        x *= bw * 0.55
        y = -bl * 0.55 if front else bl * 0.6

        def leg(bm, x=x, y=y):
            fs = tube(bm, [((x, y, sh + 0.1), 0.1, 0.11), ((x, y, sh * 0.5), 0.07, 0.07), ((x, y - 0.01, 0.08), 0.06, 0.06), ((x, y - 0.02, 0.0), 0.065, 0.06)], sides=5)
            for f in fs[-6:]:
                f.material_index = NOSE  # kopýtka
        part("Leg%d" % i, (x, y, sh), leg)


# ---------------------------------------------------------------- medvěd
def bear():
    sh, bl, bw, bh = 0.5, 0.75, 0.42, 0.42
    zc = sh + bh * 0.5
    N = V((0, -bl * 1.02, zc + 0.12))
    T = V((0, bl + 0.05, zc + 0.05))

    def body(bm):
        tube(bm, [((0, bl + 0.08, zc - 0.02), bw * 0.55, bh * 0.55), ((0, bl * 0.65, zc + 0.02), bw * 0.95, bh * 0.95),
                  ((0, 0.0, zc + 0.05), bw * 1.0, bh * 1.0), ((0, -bl * 0.5, zc + 0.14), bw * 1.08, bh * 1.18),  # hrb nad plecemi
                  ((0, -bl * 0.85, zc + 0.12), bw * 0.85, bh * 0.9), (N + V((0, 0.04, -0.02)), bw * 0.6, bh * 0.62)], sides=7)
        shade(bm, belly=-0.6)

    def head(bm):
        tube(bm, [(N + V((0, 0.02, 0.0)), 0.25, 0.25), (N + V((0, -0.15, 0.04)), 0.3, 0.29), (N + V((0, -0.33, 0.0)), 0.22, 0.2),
                  (N + V((0, -0.46, -0.04)), 0.13, 0.11), (N + V((0, -0.52, -0.05)), 0.07, 0.06)], sides=6)
        shade(bm, belly=-0.45)
        gem(bm, N + V((0, -0.53, -0.04)), 0.05, NOSE, axis=(0, -1, 0))
        for s in (-1, 1):
            tube(bm, [(N + V((s * 0.18, -0.1, 0.22)), 0.08, 0.04), (N + V((s * 0.2, -0.1, 0.32)), 0.075, 0.035), (N + V((s * 0.21, -0.1, 0.36)), 0.04, 0.02)], sides=6, mat=DARK)
            gem(bm, N + V((s * 0.14, -0.33, 0.1)), 0.032, EYE, axis=(s, -0.3, 0))

    def tail(bm):
        tube(bm, [(T, 0.06, 0.06), (T + V((0, 0.08, -0.02)), 0.05, 0.05), (T + V((0, 0.11, -0.06)), 0, 0)], sides=5)

    part("Body", (0, 0, zc), body)
    part("Head", N, head)
    part("Tail", T, tail)
    for i, (x, front) in enumerate([(-1, True), (1, True), (-1, False), (1, False)]):
        x *= bw * 0.58
        y = -bl * 0.6 if front else bl * 0.62

        def leg(bm, x=x, y=y):
            tube(bm, [((x, y, sh + 0.12), 0.15, 0.16), ((x, y, sh * 0.5), 0.12, 0.12), ((x, y - 0.02, 0.1), 0.11, 0.11), ((x, y - 0.05, 0.0), 0.12, 0.08)], sides=6)
            for k in (-1, 0, 1):
                spike(bm, (x + k * 0.05, y - 0.14, 0.04), (0, -1, -0.3), 0.022, 0.07, sides=3, mat=TUSK)
        part("Leg%d" % i, (x, y, sh), leg)


# ---------------------------------------------------------------- tygr
def tiger():
    sh, bl, bw, bh = 0.5, 0.8, 0.27, 0.26
    zc = sh + bh * 0.55
    N = V((0, -bl * 1.08, zc + 0.18))
    T = V((0, bl + 0.04, zc + 0.04))
    ST = (7.5, 0.32)

    def body(bm):
        tube(bm, [((0, bl + 0.06, zc), bw * 0.5, bh * 0.55), ((0, bl * 0.7, zc + 0.01), bw * 0.9, bh * 0.92),
                  ((0, 0.1, zc - 0.01), bw * 0.88, bh * 0.9), ((0, -bl * 0.5, zc + 0.04), bw * 1.08, bh * 1.12),
                  ((0, -bl * 0.88, zc + 0.12), bw * 0.85, bh * 0.92), (N + V((0, 0.03, -0.03)), bw * 0.6, bh * 0.65)], sides=8, res=3)
        shade(bm, belly=-0.5, stripes=ST)

    def head(bm):
        tube(bm, [(N + V((0, 0.02, 0.0)), 0.2, 0.22), (N + V((0, -0.15, 0.04)), 0.25, 0.24), (N + V((0, -0.32, 0.0)), 0.21, 0.18),
                  (N + V((0, -0.44, -0.04)), 0.14, 0.11), (N + V((0, -0.49, -0.05)), 0.08, 0.06)], sides=7, res=2)
        shade(bm, belly=-0.35, stripes=(12.0, 0.25))
        gem(bm, N + V((0, -0.49, -0.02)), 0.04, NOSE, axis=(0, -1, 0))
        for s in (-1, 1):
            spike(bm, N + V((s * 0.15, -0.08, 0.2)), (s * 0.4, 0.1, 1), 0.07, 0.11, sides=3, mat=DARK)
            gem(bm, N + V((s * 0.12, -0.33, 0.1)), 0.035, EYE, axis=(s, -0.3, 0))

    def tail(bm):
        tube(bm, [(T, 0.06, 0.06), (T + V((0, 0.2, -0.05)), 0.05, 0.05), (T + V((0, 0.45, -0.2)), 0.045, 0.045),
                  (T + V((0, 0.65, -0.3)), 0.04, 0.04), (T + V((0, 0.85, -0.22)), 0.04, 0.04), (T + V((0, 0.95, -0.08)), 0.035, 0.035), (T + V((0, 0.98, 0.0)), 0, 0)], sides=5, res=2)
        shade(bm, stripes=(8.0, 0.35))

    part("Body", (0, 0, zc), body)
    part("Head", N, head)
    part("Tail", T, tail)
    for i, (x, front) in enumerate([(-1, True), (1, True), (-1, False), (1, False)]):
        x *= bw * 0.6
        y = -bl * 0.66 if front else bl * 0.66

        def leg(bm, x=x, y=y, front=front):
            if front:
                pts = [((x, y, sh + 0.08), 0.1, 0.11), ((x, y - 0.02, sh * 0.5), 0.075, 0.075), ((x, y, 0.1), 0.065, 0.065), ((x, y - 0.05, 0.0), 0.08, 0.05)]
            else:
                pts = [((x, y, sh + 0.1), 0.13, 0.14), ((x, y + 0.1, sh * 0.5), 0.08, 0.08), ((x, y + 0.02, 0.1), 0.065, 0.065), ((x, y - 0.05, 0.0), 0.08, 0.05)]
            fs = tube(bm, pts, sides=6, res=2)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in fs:  # pruhy jen na stehnech
                c = f.calc_center_median()
                if c.z > sh * 0.45 and (c.z * 9.0) % 1.0 < 0.3:
                    f.material_index = STRIPE
        part("Leg%d" % i, (x, y, sh), leg)


# ---------------------------------------------------------------- Skalní kolos (opice)
def ape():
    O = V((0, 0, 1.0))  # boky = kloub těla

    def body(bm):
        tube(bm, [(O + V((0, 0.02, -0.12)), 0.4, 0.32), (O + V((0, -0.04, 0.3)), 0.56, 0.43), (O + V((0, -0.12, 0.7)), 0.64, 0.46),
                  (O + V((0, -0.18, 0.95)), 0.46, 0.36), (O + V((0, -0.2, 1.05)), 0.26, 0.22)], sides=8, phase=0.0)
        shade(bm, front=-0.65)
        for (x, y, z) in [(-0.22, 0.33, 0.62), (0.22, 0.33, 0.62), (0.0, 0.36, 0.42), (-0.15, 0.3, 0.86), (0.15, 0.3, 0.86), (0.0, 0.33, 0.72)]:
            spike(bm, O + V((x, y, z)), (x * 1.5, 0.7, 0.75), 0.11, 0.32, sides=4, mat=STONE)

    H = O + V((0, -0.24, 1.0))

    def head(bm):
        tube(bm, [(H + V((0, 0.02, -0.04)), 0.19, 0.18), (H + V((0, -0.08, 0.14)), 0.26, 0.24), (H + V((0, -0.16, 0.3)), 0.2, 0.16), (H + V((0, -0.17, 0.36)), 0, 0)], sides=7)
        tube(bm, [(H + V((0, -0.17, 0.06)), 0.15, 0.11), (H + V((0, -0.3, 0.06)), 0.14, 0.1)], sides=6, mat=LIGHT)
        tube(bm, [(H + V((-0.2, -0.24, 0.22)), 0.05, 0.05), (H + V((0.2, -0.24, 0.22)), 0.05, 0.05)], sides=4, mat=STONE)  # obočí
        for s in (-1, 1):
            gem(bm, H + V((s * 0.1, -0.27, 0.16)), 0.04, EYE, axis=(0, -1, 0))

    part("Body", O, body)
    part("Head", H, head)
    for name, s in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s * 0.62, -0.1, 0.66))

        def arm(bm, A=A, s=s):
            tube(bm, [(A + V((0, 0, 0.05)), 0.18, 0.18), (A + V((s * 0.05, -0.05, -0.45)), 0.15, 0.15), (A + V((s * 0.06, -0.1, -0.88)), 0.13, 0.13),
                      (A + V((s * 0.06, -0.1, -1.05)), 0.22, 0.2), (A + V((s * 0.06, -0.1, -1.24)), 0.15, 0.13)], sides=7)
            fs = [f for f in bm.faces if f.calc_center_median().z < (A.z - 0.95)]
            for f in fs:
                f.material_index = DARK
            spike(bm, A + V((s * 0.12, 0.05, 0.12)), (s * 0.6, 0.3, 0.8), 0.09, 0.22, sides=4, mat=STONE)
        part(name, A, arm)
    for name, s in (("LegL", -1), ("LegR", 1)):
        L = O + V((s * 0.3, 0.0, -0.1))

        def leg(bm, L=L):
            tube(bm, [(L + V((0, 0, 0.08)), 0.18, 0.18), (L + V((0, -0.06, -0.45)), 0.16, 0.16), (L + V((0, -0.08, -0.8)), 0.14, 0.14),
                      (L + V((0, -0.15, -0.88)), 0.15, 0.1), (L + V((0, -0.2, -0.9)), 0.12, 0.06)], sides=6)
        part(name, L, leg)



# ---------------------------------------------------------------- kamenný strážce a boss Zapečetěného chrámu (v0.10)
# Hranatý golem z tmavého kamene (Fur = barva monstra), rudé runy (Eye – svítí), kostěné rohy (Tusk). Díly jako u opice (ApeRig).
def golem(boss=False):
    k = 1.15 if boss else 1.0
    O = V((0, 0, 1.05 * k))

    def body(bm):
        tube(bm, [(O + V((0, 0.02, -0.15)), 0.42 * k, 0.34 * k), (O + V((0, -0.02, 0.3 * k)), 0.6 * k, 0.44 * k), (O + V((0, -0.06, 0.72 * k)), 0.72 * k, 0.48 * k),
                  (O + V((0, -0.1, 0.98 * k)), 0.5 * k, 0.38 * k), (O + V((0, -0.12, 1.08 * k)), 0.28 * k, 0.24 * k)], sides=6, phase=0.0)
        shade(bm, back=0.75)
        # rudé runy na hrudi a na zádech
        for (x, z) in [(0.0, 0.62), (-0.2, 0.48), (0.2, 0.48), (0.0, 0.34), (-0.12, 0.8), (0.12, 0.8)]:
            gem(bm, O + V((x * k, -0.45 * k, z * k)), 0.05 * k, EYE, axis=(0, -1, 0))
        for (x, z) in [(-0.25, 0.7), (0.25, 0.7), (0.0, 0.5)]:
            gem(bm, O + V((x * k, 0.4 * k, z * k)), 0.045 * k, EYE, axis=(0, 1, 0))
        # kamenné desky na ramenou a hřbetu
        for s in (-1, 1):
            tube(bm, [(O + V((s * 0.5 * k, 0.0, 0.92 * k)), 0.26 * k, 0.12 * k), (O + V((s * 0.78 * k, 0.0, 0.98 * k)), 0.24 * k, 0.1 * k)], sides=4, mat=STONE)
        for (x, y, z) in [(-0.2, 0.36, 0.95), (0.2, 0.36, 0.95), (0.0, 0.4, 0.75)]:
            spike(bm, O + V((x * k, y * k, z * k)), (x * 1.2, 0.6, 0.9), 0.12 * k, 0.36 * k * (1.4 if boss else 1.0), sides=4, mat=STONE)
        if boss:
            # rudá runová obruč kolem pasu a plášť z kamenných šupin
            for i in range(8):
                a = i / 8 * 2 * math.pi
                gem(bm, O + V((math.cos(a) * 0.5 * k, math.sin(a) * 0.4 * k, 0.12 * k)), 0.05 * k, EYE, axis=(math.cos(a), math.sin(a), 0))
            for i in range(5):
                x = (i - 2) * 0.2 * k
                tube(bm, [(O + V((x, 0.36 * k, 0.9 * k)), 0.1 * k, 0.03), (O + V((x * 1.2, 0.48 * k, 0.2 * k)), 0.12 * k, 0.03), (O + V((x * 1.3, 0.5 * k, -0.25 * k)), 0, 0)], sides=4, mat=DARK)

    H = O + V((0, -0.14 * k, 1.1 * k))

    def head(bm):
        tube(bm, [(H + V((0, 0.02, -0.03)), 0.2 * k, 0.18 * k), (H + V((0, -0.05, 0.14 * k)), 0.26 * k, 0.24 * k), (H + V((0, -0.08, 0.32 * k)), 0.22 * k, 0.18 * k),
                  (H + V((0, -0.08, 0.38 * k)), 0, 0)], sides=5, phase=0.0)
        tube(bm, [(H + V((-0.2 * k, -0.22 * k, 0.22 * k)), 0.05, 0.05), (H + V((0.2 * k, -0.22 * k, 0.22 * k)), 0.05, 0.05)], sides=4, mat=STONE)  # obočí
        for s in (-1, 1):
            gem(bm, H + V((s * 0.1 * k, -0.25 * k, 0.15 * k)), 0.05 * k, EYE, axis=(0, -1, 0))
        gem(bm, H + V((0, -0.24 * k, 0.3 * k)), 0.045 * k, EYE, axis=(0, -1, 0))   # runa na čele
        if boss:
            # zahnuté kostěné rohy a koruna z hrotů
            for s in (-1, 1):
                tube(bm, [(H + V((s * 0.2 * k, 0.0, 0.26 * k)), 0.07 * k, 0.07 * k), (H + V((s * 0.42 * k, 0.05, 0.42 * k)), 0.055 * k, 0.055 * k),
                          (H + V((s * 0.5 * k, 0.0, 0.66 * k)), 0.035 * k, 0.035 * k), (H + V((s * 0.44 * k, -0.08, 0.82 * k)), 0, 0)], sides=5, mat=TUSK)
            for i in range(5):
                a = (i - 2) * 0.42
                spike(bm, H + V((math.sin(a) * 0.17 * k, -math.cos(a) * 0.12 * k + 0.04, 0.34 * k)), (math.sin(a) * 0.3, -0.2, 1.0), 0.04 * k, 0.22 * k, sides=4, mat=EYE)

    part("Body", O, body)
    part("Head", H, head)
    for name, s in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s * 0.72 * k, -0.05, 0.78 * k))

        def arm(bm, A=A, s=s):
            tube(bm, [(A + V((0, 0, 0.06)), 0.22 * k, 0.22 * k), (A + V((s * 0.06, -0.05, -0.45 * k)), 0.18 * k, 0.18 * k), (A + V((s * 0.07, -0.1, -0.86 * k)), 0.16 * k, 0.16 * k),
                      (A + V((s * 0.07, -0.1, -1.05 * k)), 0.27 * k, 0.24 * k), (A + V((s * 0.07, -0.1, -1.28 * k)), 0.2 * k, 0.17 * k)], sides=5, phase=0.0)
            for f in [f for f in bm.faces if f.calc_center_median().z < (A.z - 0.95 * k)]:
                f.material_index = DARK
            gem(bm, A + V((s * 0.2 * k, -0.08, -0.5 * k)), 0.045 * k, EYE, axis=(s, 0, 0))
            spike(bm, A + V((s * 0.14 * k, 0.05, 0.14 * k)), (s * 0.6, 0.3, 0.8), 0.11 * k, 0.28 * k, sides=4, mat=STONE)
        part(name, A, arm)
    for name, s in (("LegL", -1), ("LegR", 1)):
        L = O + V((s * 0.32 * k, 0.0, -0.12))

        def leg(bm, L=L):
            tube(bm, [(L + V((0, 0, 0.08)), 0.22 * k, 0.22 * k), (L + V((0, -0.05, -0.48 * k)), 0.19 * k, 0.19 * k), (L + V((0, -0.07, -0.84 * k)), 0.17 * k, 0.17 * k),
                      (L + V((0, -0.16, -0.92 * k)), 0.19 * k, 0.12 * k), (L + V((0, -0.22, -0.93 * k)), 0.15 * k, 0.07 * k)], sides=5, phase=0.0)
        part(name, L, leg)



# ---------------------------------------------------------------- kůň
# Jezdecký hnědák: černá hříva, ocas a spodky nohou, lysina, bílá ponožka vzadu vlevo; kožené sedlo na červené dece, uzda s otěžemi.
# Díly: Body, Neck (krk, kloub u kohoutku), Head (kloub v zátylku), Tail, Leg0..3 (stehna/předloktí), Shin0..3 (holeně, kloub v koleni/hleznu).
def horse():
    sh, bl, bw, bh = 0.95, 0.8, 0.33, 0.37
    zc = sh + bh * 0.6
    W = V((0, -bl * 0.82, zc + 0.14))       # kloub krku (kohoutek)
    N = W + V((0, -0.32, 0.62))              # kloub hlavy (zátylek)
    T = V((0, bl + 0.08, zc + 0.14))
    top = zc + bh * 0.98

    def body(bm):
        tube(bm, [((0, bl + 0.12, zc + 0.05), bw * 0.5, bh * 0.55), ((0, bl * 0.8, zc + 0.08), bw * 0.98, bh * 0.98),
                  ((0, bl * 0.35, zc + 0.01), bw * 1.0, bh * 1.02), ((0, -bl * 0.15, zc - 0.02), bw * 1.04, bh * 1.08),
                  ((0, -bl * 0.6, zc + 0.02), bw * 0.98, bh * 1.04), ((0, -bl * 0.88, zc + 0.08), bw * 0.74, bh * 0.84),
                  ((0, -bl * 1.0, zc + 0.14), bw * 0.4, bh * 0.5)], sides=10)
        shade(bm, belly=-0.65)
        # deka pod sedlem (červená se zlatým lemem), sedlo s hruškou a zadním obloukem, řemen pod břichem, třmeny
        tube(bm, [((0, 0.3, top - 0.05), bw * 1.12, 0.05), ((0, -0.05, top - 0.03), bw * 1.14, 0.06), ((0, -0.42, top - 0.04), bw * 1.12, 0.05)], sides=10, mat=CLOTH)
        tube(bm, [((0, 0.31, top - 0.1), bw * 1.13, 0.012), ((0, -0.43, top - 0.09), bw * 1.13, 0.012)], sides=10, mat=TUSK)
        tube(bm, [((0, 0.2, top + 0.02), bw * 0.85, 0.05), ((0, -0.05, top + 0.0), bw * 0.9, 0.05), ((0, -0.3, top + 0.02), bw * 0.85, 0.05)], sides=10, mat=LEATHER)
        tube(bm, [((0, 0.2, top + 0.02), 0.13, 0.04), ((0, 0.25, top + 0.1), 0.12, 0.03), ((0, 0.27, top + 0.13), 0.0, 0.0)], sides=6, mat=LEATHER)   # zadní oblouk
        tube(bm, [((0, -0.3, top + 0.02), 0.07, 0.04), ((0, -0.33, top + 0.1), 0.05, 0.04), ((0, -0.34, top + 0.14), 0.0, 0.0)], sides=6, mat=LEATHER)  # hruška
        tube(bm, [((0, -0.12, top), bw * 1.1, 0.02), ((0, -0.12, zc), bw * 1.1, bh * 1.1), ((0, -0.12, zc - bh * 0.9), bw * 0.9, 0.02)], sides=10, mat=LEATHER, cap0=False, cap1=False)
        for s in (-1, 1):
            tube(bm, [((s * bw * 0.95, -0.06, top), 0.014, 0.006), ((s * bw * 1.08, -0.06, zc - bh * 0.55), 0.014, 0.006)], sides=4, mat=LEATHER)
            tube(bm, [((s * bw * 1.08, -0.06, zc - bh * 0.55), 0.008, 0.008), ((s * bw * 1.12, -0.06, zc - bh * 0.72), 0.03, 0.01),
                      ((s * bw * 1.08, -0.06, zc - bh * 0.8), 0.04, 0.012)], sides=4, mat=METAL)

    def neck(bm):
        pts = [(W + V((0, 0.06, -0.06)), 0.19, 0.27), (W + V((0, -0.1, 0.2)), 0.15, 0.21), (W + V((0, -0.22, 0.44)), 0.115, 0.16), (N + V((0, 0.02, -0.02)), 0.1, 0.13)]
        tube(bm, pts, sides=8)
        shade(bm, belly=-0.7)
        # hříva: prameny podél hřbetu krku, splývají na pravou stranu
        for i in range(10):
            t = i / 9.0
            c = W.lerp(N, t)
            r = 0.27 + (0.13 - 0.27) * t
            base = c + V((0, 0.1 - 0.06 * t, r * 0.92))
            spike(bm, base, (0.75, 0.45, -0.45), 0.05, 0.2 - 0.05 * t, sides=3, mat=HAIR)
            spike(bm, base + V((0, 0.03, 0)), (0.3, 0.7, 0.2), 0.04, 0.12, sides=3, mat=HAIR)
        # otěže: od udidla k rukám jezdce nad kohoutkem
        for s in (-1, 1):
            bit = N + V((s * 0.075, -0.43, -0.25))
            tube(bm, [(bit, 0.008, 0.008), (N + V((s * 0.1, -0.15, -0.35)), 0.008, 0.008), (V((s * 0.1, -0.32, top + 0.33)), 0.008, 0.008)], sides=3, mat=LEATHER)

    def head(bm):
        tube(bm, [(N + V((0, 0.05, 0.02)), 0.09, 0.11), (N + V((0, -0.1, -0.04)), 0.105, 0.14), (N + V((0, -0.28, -0.16)), 0.08, 0.1),
                  (N + V((0, -0.42, -0.26)), 0.068, 0.078), (N + V((0, -0.49, -0.3)), 0.06, 0.062), (N + V((0, -0.52, -0.32)), 0, 0)], sides=8)
        shade(bm, belly=-0.55)
        for f in bm.faces:   # lysina
            c = f.calc_center_median()
            if f.material_index == FUR and abs(c.x) < 0.035 and f.normal.z > 0.2 and c.y < N.y - 0.08:
                f.material_index = LIGHT
        for s in (-1, 1):
            gem(bm, N + V((s * 0.1, -0.11, 0.02)), 0.026, NOSE, axis=(s, -0.3, 0))                 # oči
            gem(bm, N + V((s * 0.035, -0.5, -0.29)), 0.018, NOSE, axis=(s * 0.4, -1, 0))          # nozdry
            spike(bm, N + V((s * 0.055, 0.03, 0.1)), (s * 0.18, 0.12, 1), 0.035, 0.12, sides=4, mat=FUR)   # uši
            # uzda: lícní řemen, nánosník, udidlo
            tube(bm, [(N + V((s * 0.09, 0.02, 0.06)), 0.008, 0.008), (N + V((s * 0.085, -0.25, -0.12)), 0.008, 0.008),
                      (N + V((s * 0.075, -0.43, -0.25)), 0.008, 0.008)], sides=3, mat=LEATHER)
            gem(bm, N + V((s * 0.075, -0.43, -0.25)), 0.016, METAL, axis=(s, 0, 0))
        tube(bm, [(N + V((-0.075, -0.36, -0.2)), 0.009, 0.009), (N + V((0, -0.38, -0.13)), 0.009, 0.009), (N + V((0.075, -0.36, -0.2)), 0.009, 0.009)], sides=3, mat=LEATHER)
        tube(bm, [(N + V((-0.09, 0.03, 0.07)), 0.009, 0.009), (N + V((0, 0.0, 0.12)), 0.009, 0.009), (N + V((0.09, 0.03, 0.07)), 0.009, 0.009)], sides=3, mat=LEATHER)
        spike(bm, N + V((0, -0.02, 0.11)), (0.15, -0.7, 0.15), 0.045, 0.13, sides=3, mat=HAIR)   # ofina

    def tail(bm):
        tube(bm, [(T, 0.05, 0.05), (T + V((0, 0.12, 0.02)), 0.065, 0.06), (T + V((0, 0.22, -0.15)), 0.09, 0.08),
                  (T + V((0, 0.27, -0.45)), 0.1, 0.09), (T + V((0, 0.26, -0.72)), 0.075, 0.07), (T + V((0, 0.24, -0.88)), 0, 0)], sides=7, mat=HAIR)

    part("Body", (0, 0, zc), body)
    part("Neck", W, neck)
    part("Head", N, head)
    part("Tail", T, tail)
    for i, (x, front) in enumerate([(-1, True), (1, True), (-1, False), (1, False)]):
        x *= bw * 0.6
        y = -bl * 0.64 if front else bl * 0.66
        K = V((x, y, 0.5)) if front else V((x, y + 0.12, 0.5))   # koleno / hlezno
        sock = (i == 2)   # bílá ponožka vzadu vlevo

        def upper(bm, x=x, y=y, front=front, K=K):
            if front:
                pts = [((x, y, sh + 0.14), 0.1, 0.14), ((x, y + 0.02, 0.78), 0.075, 0.085), (K + V((0, 0, 0.02)), 0.055, 0.06)]
            else:
                pts = [((x, y, sh + 0.18), 0.13, 0.17), ((x, y + 0.08, 0.8), 0.09, 0.1), (K + V((0, 0, 0.02)), 0.055, 0.065)]
            tube(bm, pts, sides=8)

        def lower(bm, x=x, y=y, K=K, sock=sock):
            fs = tube(bm, [(K + V((0, 0, 0.02)), 0.055, 0.06), (V((x, y + (0.04 if K.y != y else 0), 0.3)), 0.04, 0.045), (V((x, y - 0.01, 0.13)), 0.048, 0.05),
                           (V((x, y - 0.03, 0.07)), 0.045, 0.045), (V((x, y - 0.035, 0.055)), 0.062, 0.062), (V((x, y - 0.04, 0.0)), 0.068, 0.072)], sides=8)
            for f in fs:
                z = f.calc_center_median().z
                f.material_index = NOSE if z < 0.06 else (LIGHT if sock and z < 0.24 else DARK)

        part("Leg%d" % i, (x, y, sh), upper)
        part("Shin%d" % i, K, lower)


SPECIES = {
    "dog": lambda: canine(sh=0.46, bl=0.5, bw=0.19, bh=0.2, hd=0.27, ear=1.4, tr=0.055, saddle=False, bushy=0.8),
    "wolf": lambda: canine(sh=0.55, bl=0.6, bw=0.24, bh=0.24, hd=0.3, ear=1.0, tr=0.08, saddle=True, bushy=1.15),
    "boar": boar, "bear": bear, "tiger": tiger, "ape": ape, "horse": horse,
    "golem": golem, "temple_boss": lambda: golem(True),
}


# ---------------------------------------------------------------- export a náhled
MATS = []


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear()


def export(path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in PARTS:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE",
                             add_leaf_bones=False, embed_textures=False)


def render(path, n):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.render.resolution_x, sc.render.resolution_y = 2100, 700
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.42, 0.55, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, 0))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin((0.42, 0.5, 0.3)), 1)
    g.data.materials.append(gm)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-40))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 42
    span = (n - 1) * 2.6
    cam.location = (span / 2, -23.0, 2.6)  # pohled zepředu-zboku (zvířata koukají do -Y)
    cam.rotation_euler = (math.radians(86), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    global MATS
    os.makedirs(OUT_FBX, exist_ok=True)
    os.makedirs(OUT_PREV, exist_ok=True)
    ids = ONLY.split(",") if ONLY else list(SPECIES)
    for sid in ids:
        clear()
        MATS = make_mats(PREVIEW[sid])
        SPECIES[sid]()
        export(os.path.join(OUT_FBX, sid + ".fbx"))
        print("[Fuanoh] export", sid, "parts=%d" % len(PARTS), "verts=%d" % sum(len(o.data.vertices) for o in PARTS))
    if RENDER:
        clear()
        for i, sid in enumerate(ids):
            MATS = make_mats(PREVIEW[sid], "_" + sid)
            start = len(PARTS)
            SPECIES[sid]()
            for ob in PARTS[start:]:
                ob.name = sid + "_" + ob.name
                ob.location.x += i * 2.6 - (0.0 if sid != "ape" else 0.2)
                ob.rotation_euler.z = 0.0
            # mírné natočení celé skupiny, ať je vidět profil
            pivot = V((i * 2.6, 0, 0))
            for ob in PARTS[start:]:
                rel = ob.location - pivot
                a = math.radians(-35)
                ob.location = pivot + V((rel.x * math.cos(a) - rel.y * math.sin(a), rel.x * math.sin(a) + rel.y * math.cos(a), rel.z))
                ob.rotation_euler.z = a
        render(os.path.join(OUT_PREV, "fuanoh_animals.png"), len(ids))
        print("[Fuanoh] preview ->", os.path.join(OUT_PREV, "fuanoh_animals.png"))


main()
