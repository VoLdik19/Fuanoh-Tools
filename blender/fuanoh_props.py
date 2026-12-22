"""Rekvizity a prostředí Fuanoh (v0.11) – low-poly, Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_props.py -- [--only id1,id2] [--render] [--icons]
    --icons: ikony 128×128 předmětů z modelů (Resources/Icons/Items/<id>.png), ať inventář vypadá jako to, co leží na zemi

Výstup:
    Resources/Models/Props/<id>.fbx   – prostředí (stromy, kameny, sloupy, kovadlina, seno, sudy, bedny, pochodeň)
    Resources/Models/Items/<id>.fbx   – modely předmětů ležících na zemi (lektvary, materiály, svitky, knihy, šperky…)
    Tools/blender/previews/fuanoh_props.png, fuanoh_items.png  (s --render)

Materiály:
    Col_RRGGBB  – pevná barva,  Glow_RRGGBB – svítí
    Tint_RRGGBB – barva instance (zadá ji hra) × tento odstín; stromy tak mají různé zelené / podzimní listí,
                  kameny různou šeď / rez z jediného modelu.
Osa Z nahoru, předek k -Y, počátek = střed spodku (na zemi).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw
from fuanoh_weapons import tube, vt, box, gem, slab, MAT_ORDER, tohex

OUT_PROPS = os.path.join(fw.RES, "Models", "Props")
OUT_ITEMS = os.path.join(fw.RES, "Models", "Items")
ARGS = fw.ARGS
ONLY = fw.ONLY
RENDER = "--render" in ARGS
ICONS = "--icons" in ARGS          # v0.14.0 (G1): ikony předmětů z modelů → Resources/Icons/Items/<id>.png
OUT_ICONS = os.path.join(fw.RES, "Icons", "Items")


def C(h):
    return fw.M(h)


def G(h):
    return fw.M(h, glow=True)


def T(h="FFFFFF"):
    name = "Tint_" + h
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


def blob(bm, c, r, mat, sides=7, squash=1.0, rnd=None, jit=0.0):
    """Hranatá „koule“ (listí, balvan): prstence po výšce, volitelně rozkmitané vrcholy."""
    c = V(c)
    rings = [(-1.0, 0.0), (-0.75, 0.62), (-0.25, 0.97), (0.3, 0.95), (0.75, 0.6), (1.0, 0.0)]
    pts = [(c + V((0, 0, z * r * squash)), rr * r, rr * r) for z, rr in rings]
    fs = tube(bm, pts, sides=sides, mat=mat, up=(1, 0, 0))
    if rnd and jit > 0:
        vs = {v for f in fs for v in f.verts}
        for v in vs:
            v.co += V((rnd.uniform(-jit, jit), rnd.uniform(-jit, jit), rnd.uniform(-jit, jit) * 0.6)) * r
    return fs


def lean_tube(bm, base, top, rs, sides, mat):
    """Kmen / větev: lineárně od base k top, rs = poloměry po úsecích."""
    b, t = V(base), V(top)
    n = len(rs)
    return tube(bm, [(b + (t - b) * (i / (n - 1)), r, r) for i, r in enumerate(rs)], sides=sides, mat=mat, up=(1, 0, 0))


# ================================================================== STROMY
BARK = "5A3E26"


def conifer(variant):
    def build(bm):
        rnd = random.Random(11 + variant)
        if variant == 0:   # klasický smrk: 4 patra „sukní“, mírně rozkmitané
            vt(bm, [(0, 0.3), (0.5, 0.24), (2.2, 0.16), (5.6, 0.05)], C(BARK), sides=6)
            tiers = [(1.1, 1.9, 1.9), (2.3, 1.55, 1.7), (3.4, 1.15, 1.5), (4.4, 0.75, 1.4)]
        else:              # štíhlá jedle: víc užších pater, převislé okraje
            vt(bm, [(0, 0.26), (0.5, 0.2), (2.6, 0.14), (6.4, 0.04)], C("4E3522"), sides=6)
            tiers = [(1.4, 1.45, 1.5), (2.3, 1.3, 1.4), (3.2, 1.05, 1.3), (4.1, 0.8, 1.2), (5.0, 0.55, 1.1)]
        for i, (z, r, h) in enumerate(tiers):
            sides = 8
            ph = rnd.uniform(0, math.pi)
            ring = []
            # sukně: spodní okraj zubatý (střídavě níž), horní špička
            lo = []
            for k in range(sides):
                a = ph + 2 * math.pi * k / sides
                rr = r * (1.0 if k % 2 == 0 else 0.86) * rnd.uniform(0.92, 1.06)
                dz = -0.18 if (k % 2 == 0 and variant == 1) else 0.0
                lo.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z + dz)))
            inner = [bm.verts.new((math.cos(ph + 2 * math.pi * k / sides) * r * 0.35, math.sin(ph + 2 * math.pi * k / sides) * r * 0.35, z + 0.25)) for k in range(sides)]
            tip = bm.verts.new((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), z + h))
            m = T("FFFFFF") if i % 2 == 0 else T("E6EDE6")
            for k in range(sides):
                k1 = (k + 1) % sides
                bm.faces.new((lo[k], lo[k1], tip)).material_index = m
                bm.faces.new((lo[k1], lo[k], inner[k], inner[k1])).material_index = m
            bm.faces.new(list(reversed(inner))).material_index = m
    return build


def broadleaf(variant):
    def build(bm):
        rnd = random.Random(31 + variant)
        bark = C(BARK)
        if variant == 0:   # dub: silný kmen se dvěma větvemi, tři velké chomáče
            lean_tube(bm, (0, 0, 0), (0.1, 0.05, 2.4), [0.38, 0.3, 0.26], 7, bark)
            lean_tube(bm, (0.08, 0.04, 2.0), (0.95, 0.3, 3.1), [0.17, 0.1], 5, bark)
            lean_tube(bm, (0.05, 0.0, 2.2), (-0.85, -0.35, 3.3), [0.16, 0.09], 5, bark)
            crowns = [((0.1, 0.0, 3.9), 1.55, "FFFFFF"), ((1.05, 0.35, 3.35), 1.05, "E8E8E8"), ((-0.95, -0.4, 3.55), 1.1, "F2F2F2"),
                      ((0.2, 0.7, 3.4), 0.9, "DCDCDC"), ((-0.2, -0.3, 4.6), 0.85, "FFFFFF")]
        else:              # bříza/lípa: štíhlý vyšší kmen, užší protáhlá koruna
            lean_tube(bm, (0, 0, 0), (-0.15, 0.1, 3.4), [0.27, 0.21, 0.16], 6, C("6B5038"))
            lean_tube(bm, (-0.1, 0.06, 2.6), (0.6, -0.2, 3.5), [0.1, 0.06], 5, C("6B5038"))
            crowns = [((-0.1, 0.1, 4.3), 1.25, "FFFFFF"), ((0.55, -0.25, 3.7), 0.85, "E4E4E4"), ((-0.6, 0.35, 3.6), 0.8, "EEEEEE"),
                      ((-0.2, 0.05, 5.2), 0.8, "F6F6F6"), ((0.3, 0.5, 4.6), 0.7, "DDDDDD")]
        for c, r, tone in crowns:
            blob(bm, c, r, T(tone), sides=7, squash=0.82, rnd=rnd, jit=0.12)
    return build


def dead_tree(variant):
    def build(bm):
        rnd = random.Random(51 + variant)
        bark = C("4A3D33")
        if variant == 0:   # suchý strom s rozvětvením
            lean_tube(bm, (0, 0, 0), (0.15, 0.0, 3.6), [0.36, 0.28, 0.2, 0.1], 6, bark)
            for (a, z, l, tilt) in ((20, 1.9, 1.3, 50), (140, 2.4, 1.1, 45), (260, 2.9, 0.9, 55), (330, 3.3, 0.7, 35)):
                d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
                b0 = V((0.1 * z / 3.6, 0, z))
                end = b0 + d * l * math.sin(math.radians(tilt)) + V((0, 0, l * math.cos(math.radians(tilt))))
                lean_tube(bm, b0, end, [0.11, 0.07, 0.02], 5, bark)
                tw = end + d * 0.35 + V((0, 0, 0.3))
                lean_tube(bm, end, tw, [0.05, 0.01], 4, bark)
        else:              # zlomený pahýl s jednou dlouhou větví a kořeny
            lean_tube(bm, (0, 0, 0), (-0.2, 0.1, 2.2), [0.45, 0.36, 0.3], 6, bark)
            for k in range(3):   # roztřepený zlom
                a = k * 2.1
                lean_tube(bm, (-0.2 + math.cos(a) * 0.12, 0.1 + math.sin(a) * 0.12, 2.15), (-0.2 + math.cos(a) * 0.18, 0.1 + math.sin(a) * 0.18, 2.55 + k * 0.12), [0.1, 0.0], 4, bark)
            lean_tube(bm, (-0.15, 0.08, 1.6), (1.4, 0.4, 2.9), [0.14, 0.09, 0.03], 5, bark)
            for k in range(4):   # kořeny
                a = k * math.pi / 2 + 0.4
                lean_tube(bm, (math.cos(a) * 0.25, math.sin(a) * 0.25, 0.25), (math.cos(a) * 0.85, math.sin(a) * 0.85, -0.05), [0.14, 0.04], 4, bark)
    return build


# ================================================================== KAMENY
def rock(variant):
    def build(bm):
        rnd = random.Random(71 + variant)
        if variant == 0:     # hranatý balvan
            blob(bm, (0, 0, 0.35), 0.75, T("FFFFFF"), sides=7, squash=0.7, rnd=rnd, jit=0.22)
            blob(bm, (0.55, 0.2, 0.2), 0.42, T("D8D8D8"), sides=6, squash=0.7, rnd=rnd, jit=0.25)
        elif variant == 1:   # plochá skupina kamenů
            blob(bm, (0, 0, 0.15), 0.85, T("EEEEEE"), sides=8, squash=0.38, rnd=rnd, jit=0.18)
            blob(bm, (-0.6, 0.45, 0.2), 0.45, T("FFFFFF"), sides=6, squash=0.6, rnd=rnd, jit=0.25)
            blob(bm, (0.7, -0.35, 0.12), 0.32, T("D0D0D0"), sides=6, squash=0.6, rnd=rnd, jit=0.25)
        else:                # skalní jehla (náhrada šedých kuželů): zubatý zkroucený hrot ze tří vrstev
            sides = 7
            prev = None
            levels = [(0.0, 1.0), (0.25, 0.85), (0.5, 0.62), (0.72, 0.4), (0.9, 0.18), (1.0, 0.0)]
            rings = []
            for i, (z, r) in enumerate(levels):
                tw = i * 0.22
                if r <= 0:
                    rings.append([bm.verts.new((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), z))])
                    continue
                rings.append([bm.verts.new((math.cos(tw + 2 * math.pi * k / sides) * r * 0.5 * rnd.uniform(0.8, 1.15),
                                            math.sin(tw + 2 * math.pi * k / sides) * r * 0.5 * rnd.uniform(0.8, 1.15), z + rnd.uniform(-0.02, 0.02)))
                              for k in range(sides)])
            for i in range(len(rings) - 1):
                A, B = rings[i], rings[i + 1]
                m = T("FFFFFF") if i % 2 == 0 else T("DADADA")
                for k in range(sides):
                    k1 = (k + 1) % sides
                    if len(B) == 1:
                        bm.faces.new((A[k], A[k1], B[0])).material_index = m
                    else:
                        bm.faces.new((A[k], A[k1], B[k1], B[k])).material_index = m
            bm.faces.new(list(reversed(rings[0]))).material_index = T("FFFFFF")
            # odlomené kusy u paty
            blob(bm, (0.5, 0.15, 0.06), 0.14, T("CFCFCF"), sides=5, squash=0.6, rnd=rnd, jit=0.3)
            blob(bm, (-0.35, -0.42, 0.05), 0.1, T("DDDDDD"), sides=5, squash=0.6, rnd=rnd, jit=0.3)
    return build


def pillar(variant):
    """Skalní pilíře Sodenu (výška ~1 = škáluje hra). 0 = zvětralý hoodoo s čepicí, 1 = napůl zřícený nakloněný pilíř s ulomeným kusem."""
    def build(bm):
        rnd = random.Random(91 + variant)

        def stack(x, y, z0, parts, lean=(0, 0)):
            z = z0
            for (h, rx, ry, tone) in parts:
                c0 = V((x + lean[0] * z, y + lean[1] * z, z))
                c1 = V((x + lean[0] * (z + h), y + lean[1] * (z + h), z + h))
                tube(bm, [(c0, rx, ry), (c0 + (c1 - c0) * 0.5, rx * 1.04, ry * 1.02), (c1, rx * 0.93, ry * 0.95)], sides=7,
                     mat=T(tone), phase=rnd.uniform(0, 1), up=(1, 0, 0))
                z += h
            return z
        if variant == 0:
            top = stack(0, 0, 0, [(0.22, 0.5, 0.55, "FFFFFF"), (0.2, 0.4, 0.44, "E2E2E2"), (0.18, 0.34, 0.37, "F2F2F2"),
                                  (0.16, 0.3, 0.32, "D9D9D9"), (0.1, 0.27, 0.29, "EEEEEE")])
            # široká plochá čepice (tvrdší kámen)
            tube(bm, [((0, 0, top - 0.02), 0.42, 0.46), ((0, 0, top + 0.06), 0.47, 0.5), ((0, 0, top + 0.13), 0.38, 0.41)],
                 sides=8, mat=T("C8C8C8"), up=(1, 0, 0))
            blob(bm, (0.55, 0.3, 0.04), 0.12, T("DDDDDD"), sides=5, squash=0.5, rnd=rnd, jit=0.3)
        else:
            top = stack(0, 0, 0, [(0.25, 0.48, 0.52, "FFFFFF"), (0.22, 0.4, 0.43, "E6E6E6"), (0.2, 0.36, 0.38, "F0F0F0")], lean=(0.35, 0.05))
            # zlom: šikmá ulomená plocha + vedle ležící spadlý kus
            blob(bm, (0.35 * top, 0.05 * top, top + 0.02), 0.32, T("DADADA"), sides=6, squash=0.35, rnd=rnd, jit=0.2)
            lean_tube(bm, (0.95, -0.3, 0.16), (1.65, -0.75, 0.2), [0.3, 0.3, 0.27], 7, T("E8E8E8"))
            blob(bm, (1.75, -0.8, 0.1), 0.22, T("D2D2D2"), sides=6, squash=0.6, rnd=rnd, jit=0.25)
            blob(bm, (0.6, 0.55, 0.06), 0.16, T("DDDDDD"), sides=5, squash=0.5, rnd=rnd, jit=0.3)
    return build


# ================================================================== VESNICE
def anvil(bm):
    dark, steel = C("3A3A3E"), C("5C5E63")
    wood = C("6A4A2C")
    vt(bm, [(0.0, 0.3), (0.45, 0.28), (0.5, 0.0)], wood, sides=9)                       # špalek
    box(bm, (0, 0, 0.56), (0.26, 0.2, 0.12), dark)                                        # pata
    box(bm, (0, 0, 0.66), (0.16, 0.14, 0.1), dark)                                        # krk
    box(bm, (0.03, 0, 0.76), (0.46, 0.2, 0.1), steel)                                     # plocha
    tube(bm, [((0.26, 0, 0.76), 0.1, 0.05), ((0.42, 0, 0.78), 0.05, 0.03), ((0.52, 0, 0.8), 0.0, 0.0)], sides=6, mat=steel, up=(0, 0, 1))  # roh
    box(bm, (-0.24, 0, 0.77), (0.06, 0.18, 0.08), steel)
    # kladivo na kraji
    box(bm, (-0.05, -0.06, 0.835), (0.04, 0.24, 0.03), C("7A5634"))
    box(bm, (-0.05, 0.07, 0.85), (0.07, 0.05, 0.06), dark)


def forge(bm):
    """v0.21.0 (G2): výheň kováře – zděné ohniště (2 × 1,4 m), lem kolem uhlíků, zadní zeď s digestoří a komínem,
    měch na boku a nářadí na zdi. Žhnoucí uhlíky dává hra (stejné jako dřív), model má jen tmavé lože.
    Předek (k -Y) míří ke kováři, zeď s komínem je vzadu (+Y)."""
    rnd = random.Random(21)
    stones = [C("6E6A64"), C("625E58"), C("77716A"), C("5A5650")]
    dark, coal, soot = C("4A4642"), C("2A2522"), C("3A3532")
    wood, leather, iron = C("6A4A2C"), C("5A3826"), C("3A3A3E")
    # jádro (vyplní spáry mezi kameny)
    box(bm, (0, 0, 0.45), (1.92, 1.32, 0.9), dark)
    # tři řady kamenů po obvodu, každá řada posunutá o půl kamene
    for row in range(3):
        z0, h = row * 0.3, 0.29
        off = 0.25 if row % 2 else 0.0
        for side, (L, axis, fixed) in enumerate(((2.0, "x", -0.7), (2.0, "x", 0.7), (1.4, "y", -1.0), (1.4, "y", 1.0))):
            n = 4 if axis == "x" else 3
            seg = L / n
            for k in range(n + (1 if off else 0)):
                a0 = -L / 2 + k * seg - (seg * off * 2 if off else 0)
                a1 = a0 + seg
                a0, a1 = max(a0, -L / 2), min(a1, L / 2)
                if a1 - a0 < 0.08:
                    continue
                c = (a0 + a1) / 2
                ln = (a1 - a0) - 0.025
                d = 0.16 + rnd.uniform(-0.01, 0.02)
                hz = h - rnd.uniform(0.0, 0.02)
                m = stones[rnd.randrange(len(stones))]
                if axis == "x":
                    box(bm, (c, fixed + (0.08 if fixed > 0 else -0.08) * 0.0, z0 + h / 2), (ln, d, hz), m)
                else:
                    box(bm, (fixed, c, z0 + h / 2), (d, ln, hz), m)
    # lem kolem lože s uhlíky (uhlíky 1,4 × 0,9 uprostřed, z 0,9 – 1,1)
    box(bm, (0, -0.575, 1.0), (2.06, 0.26, 0.22), dark)
    box(bm, (0, 0.575, 1.0), (2.06, 0.26, 0.22), dark)
    box(bm, (-0.85, 0, 1.0), (0.36, 0.9, 0.22), dark)
    box(bm, (0.85, 0, 1.0), (0.36, 0.9, 0.22), dark)
    box(bm, (0, -0.6, 1.13), (2.12, 0.22, 0.05), stones[2])   # přední hrana – kámen přes okraj
    box(bm, (0, 0, 0.93), (1.42, 0.92, 0.06), coal)             # lože pod uhlíky
    for k in range(9):                                          # pár hrud uhlí na lemu
        x = rnd.choice((-1, 1)) * rnd.uniform(0.72, 0.95)
        y = rnd.uniform(-0.4, 0.4)
        box(bm, (x, y, 1.13), (rnd.uniform(0.05, 0.09), rnd.uniform(0.05, 0.09), 0.04), coal)
    # zadní zeď, boční líce a digestoř nad ohništěm
    box(bm, (0, 0.6, 1.5), (2.06, 0.22, 0.8), stones[1])
    for sx in (-1, 1):
        box(bm, (sx * 0.93, 0.36, 1.5), (0.2, 0.5, 0.8), stones[0])
    hood = [(-1.04, -0.28, 1.9), (1.04, -0.28, 1.9), (1.04, 0.71, 1.9), (-1.04, 0.71, 1.9),
            (-0.36, 0.26, 2.58), (0.36, 0.26, 2.58), (0.36, 0.71, 2.58), (-0.36, 0.71, 2.58)]
    hv = [bm.verts.new(V(p)) for p in hood]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([hv[i] for i in q]).material_index = soot
    box(bm, (0, 0.215, 1.93), (2.14, 1.03, 0.07), dark)            # římsa pod digestoří
    box(bm, (0, 0.48, 2.98), (0.62, 0.48, 0.8), stones[3])         # komín
    box(bm, (0, 0.48, 3.42), (0.76, 0.62, 0.08), dark)
    box(bm, (0, 0.48, 3.5), (0.46, 0.36, 0.1), soot)
    # nářadí na zadní zdi: kleště a pohrabáč
    for x, l in ((-0.45, 0.42), (0.4, 0.5)):
        box(bm, (x, 0.475, 1.62), (0.03, 0.025, l), iron)
        box(bm, (x, 0.47, 1.62 + l / 2 + 0.03), (0.05, 0.03, 0.05), iron)
    box(bm, (-0.42, 0.47, 1.4), (0.1, 0.025, 0.03), iron)
    # měch na kamenném podstavci po levé straně, hubice míří do ohniště
    box(bm, (-1.32, 0, 0.22), (0.5, 0.5, 0.44), stones[2])
    box(bm, (-1.32, 0, 0.47), (0.58, 0.34, 0.04), wood)            # spodní deska
    tube(bm, [((-1.6, 0, 0.56), 0.16, 0.09), ((-1.36, 0, 0.58), 0.17, 0.1), ((-1.1, 0, 0.56), 0.08, 0.05)], sides=8, mat=leather, up=(0, 0, 1))
    box(bm, (-1.36, 0, 0.67), (0.52, 0.3, 0.035), wood)            # horní deska
    box(bm, (-1.68, 0, 0.67), (0.14, 0.05, 0.03), wood)            # rukojeť
    tube(bm, [((-1.08, 0, 0.56), 0.035, 0.035), ((-0.98, 0, 0.6), 0.025, 0.025)], sides=6, mat=iron, up=(0, 0, 1))


def hay_bale(bm):
    straw, dark = C("D9B95A"), C("B8963E")
    for i, (cy, h) in enumerate(((-0.35, 0.0), (0.35, 0.0))):
        pass
    # hranatý balík (1.1 × 0.55 × 0.5) s pruhy stébel a dvěma provázky
    box(bm, (0, 0, 0.25), (1.1, 0.55, 0.5), straw)
    for k in range(5):
        box(bm, (-0.44 + k * 0.22, 0, 0.25), (0.1, 0.57, 0.46), dark if k % 2 else straw)
    for x in (-0.3, 0.3):
        box(bm, (x, 0, 0.25), (0.03, 0.57, 0.52), C("7A5A33"))
    # trčící stébla
    rnd = random.Random(5)
    for k in range(14):
        x, y = rnd.uniform(-0.5, 0.5), rnd.choice((-0.28, 0.28))
        tube(bm, [((x, y, rnd.uniform(0.1, 0.45)), 0.012, 0.012), ((x + rnd.uniform(-0.05, 0.05), y * 1.25, rnd.uniform(0.1, 0.5)), 0, 0)], sides=3, mat=straw)


def barrel(bm):
    wood, band = C("7A5230"), C("3F3F44")
    vt(bm, [(0.0, 0.26), (0.2, 0.31), (0.45, 0.33), (0.7, 0.31), (0.9, 0.26)], wood, sides=10)
    for z, r in ((0.1, 0.29), (0.8, 0.29), (0.32, 0.325), (0.58, 0.325)):
        vt(bm, [(z - 0.025, r + 0.012), (z + 0.025, r + 0.012)], band, sides=10)
    vt(bm, [(0.9, 0.24), (0.905, 0.24)], C("5E3E22"), sides=10)


def crate(bm):
    wood, frame = C("9A7448"), C("6B4B2B")
    box(bm, (0, 0, 0.35), (0.7, 0.7, 0.7), wood)
    s = 0.36
    for (x, y) in ((-s, -s), (s, -s), (-s, s), (s, s)):
        box(bm, (x * 0.97, y * 0.97, 0.35), (0.08, 0.08, 0.72), frame)
    for z in (0.02, 0.68):
        for (c, sz) in (((0, -s, z), (0.72, 0.06, 0.06)), ((0, s, z), (0.72, 0.06, 0.06)), ((-s, 0, z), (0.06, 0.72, 0.06)), ((s, 0, z), (0.06, 0.72, 0.06))):
            box(bm, c, sz, frame)
    # úhlopříčky na předku a boku
    tube(bm, [((-0.3, -0.365, 0.06), 0.035, 0.02), ((0.3, -0.365, 0.64), 0.035, 0.02)], sides=4, mat=frame, up=(0, 1, 0), phase=math.pi / 4)
    tube(bm, [((0.365, -0.3, 0.06), 0.02, 0.035), ((0.365, 0.3, 0.64), 0.02, 0.035)], sides=4, mat=frame, up=(1, 0, 0), phase=math.pi / 4)


def sack(bm):
    cloth = C("C2A878")
    tube(bm, [((0, 0, 0.0), 0.2, 0.18), ((0, 0, 0.08), 0.27, 0.24), ((0, 0, 0.3), 0.26, 0.23), ((0, 0, 0.46), 0.15, 0.13), ((0, 0, 0.52), 0.06, 0.06),
              ((0, 0, 0.6), 0.09, 0.08), ((0, 0, 0.63), 0.0, 0.0)], sides=8, mat=cloth, up=(1, 0, 0))
    vt(bm, [(0.5, 0.07), (0.54, 0.07)], C("6B4B2B"), sides=8)


def wall_torch(bm):
    """Pochodeň do zdi: kovový držák (zadní deska u +Y = u zdi), šikmá násada, ovinutá hlava. Plamen přidá hra."""
    iron, wood, rag = C("2E2E33"), C("6A4A2C"), C("4A3826")
    box(bm, (0, 0.0, 0.0), (0.14, 0.03, 0.28), iron)                       # deska na zdi
    tube(bm, [((0, 0.0, -0.05), 0.02, 0.02), ((0, -0.16, -0.02), 0.02, 0.02)], sides=4, mat=iron)   # rameno
    vt(bm, [(-0.04, 0.05), (0.0, 0.055)], iron, sides=8, x=0, y=-0.18)     # kroužek
    tube(bm, [((0, -0.17, -0.22), 0.028, 0.028), ((0, -0.21, 0.18), 0.032, 0.032)], sides=6, mat=wood)
    tube(bm, [((0, -0.205, 0.12), 0.05, 0.05), ((0, -0.212, 0.22), 0.058, 0.058), ((0, -0.215, 0.27), 0.045, 0.045)], sides=7, mat=rag)


# ================================================================== PŘEDMĚTY NA ZEMI
# v0.13.1: sjednocená kvalita – každý drobný předmět má zkosené hrany, 2–3 odstíny a několik detailů
# (zhruba 250–700 trojúhelníků jako výbava), aby nic nevypadalo novější nebo hrubší než zbroj a zbraně.
def loft(bm, rings, mat, cap0=True, cap1=True):
    """Spojí prstence se stejným počtem 3D bodů a uzavře konce."""
    vs = [[bm.verts.new(V(p)) for p in r] for r in rings]
    n = len(vs[0])
    fs = []
    for A, B in zip(vs, vs[1:]):
        for k in range(n):
            k1 = (k + 1) % n
            fs.append(bm.faces.new((A[k], A[k1], B[k1], B[k])))
    if cap0:
        fs.append(bm.faces.new(list(reversed(vs[0]))))
    if cap1:
        fs.append(bm.faces.new(vs[-1]))
    return fw.faces_mat(fs, mat)


def cbox(bm, c, size, mat, b=0.01):
    """Kvádr se zkosenými hranami (vytažený podél Y)."""
    cx, cy, cz = c
    sx, sy, sz = (s / 2 for s in size)
    b = min(b, sx * 0.45, sy * 0.45, sz * 0.45)

    def prof(i):
        hx, hz = sx - i, sz - i
        return [(hx, -hz + b), (hx, hz - b), (hx - b, hz), (-hx + b, hz), (-hx, hz - b), (-hx, -hz + b), (-hx + b, -hz), (hx - b, -hz)]
    rings = [[(cx + x, cy + y, cz + z) for x, z in prof(i)] for y, i in ((-sy, b * 0.6), (-sy + b, 0), (sy - b, 0), (sy, b * 0.6))]
    return loft(bm, rings, mat)


def stroke(bm, a, b, w, mat, t=0.006):
    """Plochý tah (runa, stuha) z bodu a do b, šířka w, tloušťka t – leží v rovině XZ."""
    return tube(bm, [(a, w, t), (b, w, t)], sides=4, mat=mat, phase=math.pi / 4, up=(0, -1, 0))


def ring_y(bm, R, r, c, mat, n=20, sides=5, sz=1.0):
    """Prstenec ve svislé rovině XZ (kolem osy Y)."""
    pts = [((c[0] + math.cos(2 * math.pi * i / n) * R, c[1], c[2] + math.sin(2 * math.pi * i / n) * R * sz), r, r) for i in range(n + 1)]
    return tube(bm, pts, sides=sides, mat=mat, cap0=False, cap1=False, up=(0, 1, 0))


def dk(h, k):
    """Tmavší / světlejší odstín hex barvy."""
    return tohex(fw.mul(fw.hexcol(h), k))


# ---------------------------------------------------------------- lektvary a elixíry: jedna lahvička, liší se jen velikostí a barvou
POTION_SCALE = {"s": 0.8, "m": 1.0, "l": 1.2}   # výška 0,31 / 0,39 / 0,47 m; GroundItem je na zemi už nesrovnává


def potion(col, size):
    def build(bm):
        s = POTION_SCALE[size]
        glass, rim, cork, cord = C("B4D2DC"), C("8AAEBC"), C("8A5A2C"), C("4A2E1A")
        # tekutina je sytá barva (Col), září jen hladina – celá zářící baňka se v bloomu slévala do pastelu
        liq, deep, glow = C(col), C(dk(col, 0.55)), G(col)
        R = lambda rings: [(z * s, r * s) for z, r in rings]
        S = 14
        vt(bm, R([(0.0, 0.07), (0.006, 0.098), (0.02, 0.108)]), rim, sides=S, cap1=False)               # patka
        vt(bm, R([(0.02, 0.108), (0.03, 0.118)]), deep, sides=S, cap0=False, cap1=False)                   # usazenina
        vt(bm, R([(0.03, 0.118), (0.065, 0.136), (0.11, 0.14), (0.15, 0.128)]), liq, sides=S, cap0=False, cap1=False)
        vt(bm, R([(0.15, 0.128), (0.158, 0.123)]), glow, sides=S, cap0=False, cap1=False)                 # zářící hladina
        vt(bm, R([(0.158, 0.123), (0.195, 0.098), (0.228, 0.06), (0.245, 0.04)]), glass, sides=S, cap0=False, cap1=False)
        vt(bm, R([(0.245, 0.04), (0.3, 0.036), (0.306, 0.05), (0.322, 0.05), (0.328, 0.04)]), rim, sides=S, cap0=False)
        vt(bm, R([(0.31, 0.034), (0.36, 0.041), (0.372, 0.038), (0.378, 0.026)]), cork, sides=10)          # zátka
        vt(bm, R([(0.262, 0.042), (0.28, 0.042)]), cord, sides=S)                                          # šňůrka na hrdle
        tube(bm, [((0.03 * s, -0.03 * s, 0.27 * s), 0.006 * s, 0.006 * s), ((0.05 * s, -0.07 * s, 0.2 * s), 0.005 * s, 0.005 * s)], sides=4, mat=cord)
        cbox(bm, (0.052 * s, -0.075 * s, 0.18 * s), (0.04 * s, 0.008 * s, 0.05 * s), C("EEDDB0"), b=0.004 * s)  # visačka
        # štítek na baňce a odlesk skla
        cbox(bm, (0, -0.133 * s, 0.09 * s), (0.11 * s, 0.014 * s, 0.065 * s), C("EEDDB0"), b=0.004 * s)
        cbox(bm, (0, -0.139 * s, 0.09 * s), (0.08 * s, 0.006 * s, 0.012 * s), C(dk(col, 0.5)), b=0.002 * s)
        stroke(bm, (-0.075 * s, -0.115 * s, 0.07 * s), (-0.06 * s, -0.12 * s, 0.13 * s), 0.008 * s, C("F4FBFF"), t=0.004 * s)
    return build


def elixir(col, size):
    """Elixír má od v0.13.1 stejnou lahvičku jako lektvar (zadání: liší se jen velikostí a barvou)."""
    return potion(col, size)


# ---------------------------------------------------------------- materiály z monster
def claw(bm):
    fur, fur2, pad = C("5A4636"), C("7A6450"), C("2E2420")
    bone, root = C("EDE4CC"), C("9A8A70")
    rnd = random.Random(7)
    blob(bm, (0, 0.02, 0.05), 0.11, fur, sides=9, squash=0.55, rnd=rnd, jit=0.12)
    blob(bm, (0, -0.05, 0.035), 0.06, pad, sides=7, squash=0.5)
    for k in range(5):   # chomáče srsti vzadu
        a = math.radians(-60 + k * 30)
        tube(bm, [((math.sin(a) * 0.08, 0.06 + math.cos(a) * 0.04, 0.06), 0.025, 0.02), ((math.sin(a) * 0.13, 0.13 + math.cos(a) * 0.03, 0.05), 0, 0)], sides=4, mat=fur2)
    for i in (-1.5, -0.5, 0.5, 1.5):
        x = i * 0.045
        L = 0.26 - abs(i) * 0.03
        pts = []
        for k in range(8):   # drápy trčí dopředu a hákem se stáčejí k zemi
            t = k / 7
            a = t * math.radians(150)
            r = 0.026 * (1 - t) ** 0.8
            pts.append(((x * (1 + t * 0.4), -0.05 - math.sin(a * 0.7) * L * 0.7, 0.07 + math.sin(a) * L * 0.3 - t * t * 0.05), r, r * 0.8))
        fs = tube(bm, pts, sides=6, mat=bone, up=(1, 0, 0))
        for f in fs[:6]:
            f.material_index = root
        vt(bm, [(0.055, 0.03), (0.075, 0.028)], fur2, sides=6, x=x, y=-0.04)


def tusk(bm):
    ivory, ivory2, root = C("F2EAD2"), C("DCCFAE"), C("8A6A4A")
    wrap, cord = C("6A4426"), C("3A2616")
    pts = []
    for i in range(11):
        t = i / 10
        a = t * math.radians(115)
        r = 0.058 * (1 - t) ** 0.85 + 0.002
        pts.append(((-0.16 + math.sin(a) * 0.24, 0, 0.055 + math.sin(a * 0.9) * 0.17 - t * 0.02), r, r * 0.85))
    pts[-1] = (pts[-1][0], 0, 0)
    fs = tube(bm, pts, sides=9, mat=ivory, up=(0, 1, 0))
    for j, f in enumerate(fs):   # podélné pruhy skloviny
        if (j % 9) in (2, 6):
            f.material_index = ivory2
    vt(bm, [(0.0, 0.066), (0.02, 0.07), (0.055, 0.064)], root, sides=9, x=-0.16)                # odlomený kořen
    for z in (0.075, 0.1):
        tube(bm, [((-0.16, 0, z - 0.008), 0.066, 0.062), ((-0.16, 0, z + 0.008), 0.066, 0.062)], sides=9, mat=wrap)
    tube(bm, [((-0.16, -0.065, 0.09), 0.006, 0.006), ((-0.2, -0.09, 0.05), 0.006, 0.006), ((-0.22, -0.07, 0.0), 0.005, 0.005)], sides=4, mat=cord)
    gem(bm, (-0.16, -0.068, 0.088), 0.014, cord, axis=(0, -1, 0), sides=5)


def gall(bm):
    sack, sack2, vein = C("5E7A2E"), C("4A6224"), C("7E9A3E")
    twine, leaf, leaf2 = C("C8B48A"), C("3A5A26"), C("2A4418")
    rnd = random.Random(11)
    # list, na kterém žluč leží
    slab(bm, [(-0.2, 0), (-0.12, 0.08), (0.06, 0.1), (0.2, 0.0), (0.06, -0.1), (-0.12, -0.08)], 0.01, leaf, y=0)
    fs = blob(bm, (0, 0, 0.11), 0.115, sack, sides=12, squash=0.92, rnd=rnd, jit=0.07)
    for j, f in enumerate(fs):
        if j % 5 == 0:
            f.material_index = sack2
        elif j % 7 == 0:
            f.material_index = vein
    vt(bm, [(0.2, 0.045), (0.225, 0.032), (0.25, 0.03), (0.27, 0.04)], sack2, sides=10)       # stažené hrdlo
    for z in (0.222, 0.236):
        vt(bm, [(z - 0.006, 0.036), (z + 0.006, 0.036)], twine, sides=10)
    for sd in (-1, 1):   # mašle z provázku
        tube(bm, [((0, -0.035, 0.23), 0.006, 0.006), ((sd * 0.05, -0.05, 0.26), 0.006, 0.006), ((sd * 0.06, -0.04, 0.21), 0.006, 0.006), ((0, -0.035, 0.23), 0.006, 0.006)], sides=4, mat=twine)
        tube(bm, [((0, -0.036, 0.225), 0.005, 0.005), ((sd * 0.03, -0.06, 0.16), 0.005, 0.005)], sides=4, mat=twine)


def ore(bm):
    rnd = random.Random(3)
    rock, rock2 = C("3A363F"), C("2A2630")
    cry, cry_base = G("B48CFF"), C("5A3A8A")
    blob(bm, (0, 0, 0.09), 0.15, rock, sides=8, squash=0.7, rnd=rnd, jit=0.28)
    blob(bm, (0.13, 0.05, 0.06), 0.09, rock2, sides=7, squash=0.75, rnd=rnd, jit=0.3)
    blob(bm, (-0.12, 0.07, 0.05), 0.07, rock2, sides=6, squash=0.8, rnd=rnd, jit=0.3)
    for (x, y, z, ax, ay, az, L, r) in ((-0.05, -0.08, 0.12, -0.3, -0.6, 1, 0.14, 0.032), (0.04, -0.09, 0.1, 0.4, -0.7, 0.8, 0.11, 0.026),
                                        (0.0, -0.02, 0.17, 0.05, -0.2, 1, 0.16, 0.036), (0.13, -0.02, 0.1, 0.8, -0.4, 0.7, 0.09, 0.022),
                                        (-0.13, 0.02, 0.09, -0.8, -0.3, 0.6, 0.08, 0.02)):
        d = V((ax, ay, az)).normalized()
        b0 = V((x, y, z))
        tube(bm, [(b0 - d * 0.03, r, r), (b0 + d * L * 0.2, r, r)], sides=6, mat=cry_base, up=(1, 0, 0), cap1=False)
        tube(bm, [(b0 + d * L * 0.2, r, r), (b0 + d * L * 0.75, r * 0.9, r * 0.9), (b0 + d * L, 0, 0)], sides=6, mat=cry, up=(1, 0, 0), cap0=False)


# ---------------------------------------------------------------- svitky (Obchodnice)
def scroll(col):
    def build(bm):
        paper, paper2, rod = C("EEDDB0"), C("CDB98A"), C(col)
        wood, seal = C("6A4426"), C("A8261E")
        L, R = 0.13, 0.052
        tube(bm, [((-L, 0, 0.06), R, R), ((L, 0, 0.06), R, R)], sides=12, mat=paper, up=(0, 0, 1))
        for sd in (-1, 1):
            # spirála role na čele
            tube(bm, [((sd * (L + 0.001), 0, 0.06), R * 0.7, R * 0.7), ((sd * (L + 0.002), 0, 0.06), R * 0.7, R * 0.7)], sides=12, mat=paper2, up=(0, 0, 1))
            # soustružená hlavice tyčky
            tube(bm, [((sd * (L - 0.01), 0, 0.06), 0.014, 0.014), ((sd * (L + 0.012), 0, 0.06), 0.014, 0.014), ((sd * (L + 0.018), 0, 0.06), 0.03, 0.03),
                      ((sd * (L + 0.03), 0, 0.06), 0.034, 0.034), ((sd * (L + 0.042), 0, 0.06), 0.022, 0.022), ((sd * (L + 0.06), 0, 0.06), 0.012, 0.012),
                      ((sd * (L + 0.068), 0, 0.06), 0.0, 0.0)], sides=10, mat=rod, up=(0, 0, 1))
            tube(bm, [((sd * (L + 0.024), 0, 0.06), 0.036, 0.036), ((sd * (L + 0.03), 0, 0.06), 0.036, 0.036)], sides=10, mat=wood, up=(0, 0, 1))
        # rozvinutý jazyk papíru vpředu
        rings = []
        for k in range(5):
            t = k / 4
            a = math.radians(-90 - t * 70)
            y = math.cos(a) * R - t * 0.07
            z = 0.06 + math.sin(a) * R * (1 - t) - t * 0.0
            z = max(z, 0.004)
            rings.append([(-L * 0.92, y, z - 0.003), (L * 0.92, y, z - 0.003), (L * 0.92, y, z + 0.003), (-L * 0.92, y, z + 0.003)])
        loft(bm, rings, paper)
        for k in range(3):   # řádky písma
            yy = -0.035 - k * 0.022
            cbox(bm, (0, yy - 0.02, 0.009), (0.16 - k * 0.03, 0.006, 0.004), C("6A5A40"), b=0.001)
        # stuha s pečetí
        tube(bm, [((-0.02, 0, 0.06), R + 0.004, R + 0.004), ((0.02, 0, 0.06), R + 0.004, R + 0.004)], sides=12, mat=rod, up=(0, 0, 1))
        tube(bm, [((0, -0.055, 0.06), 0.03, 0.03), ((0, -0.068, 0.06), 0.03, 0.03)], sides=10, mat=seal, up=(0, 0, 1))
        gem(bm, (0, -0.07, 0.06), 0.016, C(dk("A8261E", 0.7)), axis=(0, -1, 0), sides=6)
        for sd in (-1, 1):
            stroke(bm, (sd * 0.01, -0.06, 0.04), (sd * 0.03, -0.085, 0.005), 0.009, rod)
    return build


# ---------------------------------------------------------------- runové kameny (Kámen kouzla / posílení)
def rune(col, kind=0):
    def build(bm):
        stone, stone2, base = C("7A7670"), C("605C56"), C("4E4A44")
        glow = G(col)
        rnd = random.Random(21 + kind)
        prof = [(0.11, 0.0), (0.08, 0.04), (0.0, 0.045), (-0.08, 0.04), (-0.11, 0.0), (-0.08, -0.04), (0.0, -0.045), (0.08, -0.04)]
        rings = []
        for z, k in ((0.03, 0.95), (0.05, 1.0), (0.17, 0.97), (0.24, 0.86), (0.285, 0.6), (0.305, 0.25)):
            rings.append([(x * k + rnd.uniform(-0.006, 0.006), y * min(1, k + 0.2) + rnd.uniform(-0.003, 0.003), z + rnd.uniform(-0.005, 0.005)) for x, y in prof])
        fs = loft(bm, rings, stone)
        for j, f in enumerate(fs):
            if j % 3 == 0:
                f.material_index = stone2
        cbox(bm, (0, 0, 0.018), (0.29, 0.13, 0.036), base, b=0.012)                # podstavec
        for (x, y, r) in ((0.15, -0.04, 0.03), (-0.16, 0.03, 0.025), (0.12, 0.06, 0.02)):
            blob(bm, (x, y, r * 0.6), r, stone2, sides=6, squash=0.6, rnd=rnd, jit=0.25)
        # zářící runa vytesaná na líci (y = -0.045)
        yf = -0.05
        if kind == 0:   # kouzlo: kříž s kosočtvercem
            stroke(bm, (0, yf, 0.08), (0, yf, 0.25), 0.011, glow)
            stroke(bm, (-0.055, yf, 0.18), (0.055, yf, 0.18), 0.011, glow)
            for a, b in (((0, 0.22), (0.035, 0.18)), ((0.035, 0.18), (0, 0.14)), ((0, 0.14), (-0.035, 0.18)), ((-0.035, 0.18), (0, 0.22))):
                stroke(bm, (a[0], yf, a[1]), (b[0], yf, b[1]), 0.007, glow)
        elif kind == 2:  # v0.25.0 zaostření: oko – kruh s tečkou a čtyřmi paprsky
            ring_y(bm, 0.045, 0.008, (0, yf, 0.17), glow, n=18, sides=4)
            gem(bm, (0, yf - 0.004, 0.17), 0.014, glow, axis=(0, -1, 0), sides=6)
            for a, b in (((0, 0.225), (0, 0.255)), ((0, 0.115), (0, 0.085)), ((-0.055, 0.17), (-0.08, 0.17)), ((0.055, 0.17), (0.08, 0.17))):
                stroke(bm, (a[0], yf, a[1]), (b[0], yf, b[1]), 0.008, glow)
        elif kind == 3:  # v0.25.0 prastará runa: hvězda ze 3 čar a zlatý prstenec kolem kamene
            for ang in (0, 60, 120):
                r = math.radians(ang); dx, dz = math.sin(r) * 0.075, math.cos(r) * 0.075
                stroke(bm, (-dx, yf, 0.17 - dz), (dx, yf, 0.17 + dz), 0.009, glow)
            ring_y(bm, 0.03, 0.006, (0, yf, 0.17), glow, n=14, sides=4)
            gold = C("D8B040")
            pts = [((math.cos(2 * math.pi * i / 16) * 0.125, math.sin(2 * math.pi * i / 16) * 0.062, 0.11), 0.01, 0.01) for i in range(17)]
            tube(bm, pts, sides=5, mat=gold, cap0=False, cap1=False)
        else:           # posílení: šíp nahoru s příčkami
            stroke(bm, (0, yf, 0.08), (0, yf, 0.25), 0.011, glow)
            stroke(bm, (0, yf, 0.25), (-0.05, yf, 0.2), 0.009, glow)
            stroke(bm, (0, yf, 0.25), (0.05, yf, 0.2), 0.009, glow)
            stroke(bm, (-0.045, yf, 0.12), (0.045, yf, 0.12), 0.008, glow)
            stroke(bm, (-0.03, yf, 0.15), (0.03, yf, 0.15), 0.008, glow)
        gem(bm, (0, yf - 0.004, 0.06), 0.013, glow, axis=(0, -1, 0), sides=6)
    return build


# ---------------------------------------------------------------- knihy dovedností / mistrovství
def book(col, gold=False):
    def build(bm):
        s = 1.12 if gold else 1.0
        cover, dark = C(col), C(dk(col, 0.6))
        pages, pg2 = C("F2E8CC"), C("D6C8A2")
        metal = C("D8B040") if gold else C("9A9AA4")
        W, D, H, t = 0.27 * s, 0.2 * s, 0.078 * s, 0.013 * s
        cbox(bm, (0.004, 0, t / 2), (W, D, t), cover, b=0.004)
        cbox(bm, (0.004, 0, H - t / 2), (W, D, t), cover, b=0.004)
        cbox(bm, (0.012, 0, H / 2), (W - 0.022 * s, D - 0.016 * s, H - 2 * t + 0.002), pages, b=0.003)
        for k in range(3):   # listy na ořízce
            zz = t + (H - 2 * t) * (k + 1) / 4
            cbox(bm, (W / 2 - 0.006 * s, 0, zz), (0.006, D - 0.02 * s, 0.002), pg2, b=0.0008)
        # oblý hřbet s vystouplými pruhy
        x0 = -W / 2 + 0.006 * s
        tube(bm, [((x0, -D / 2, H / 2), H / 2 * 0.55, H / 2), ((x0, D / 2, H / 2), H / 2 * 0.55, H / 2)], sides=10, mat=cover, up=(0, 0, 1))
        for y in (-0.6, 0.0, 0.6):
            yy = y * D / 2
            tube(bm, [((x0, yy - 0.007, H / 2), H / 2 * 0.62, H / 2 * 1.06), ((x0, yy + 0.007, H / 2), H / 2 * 0.62, H / 2 * 1.06)], sides=10, mat=metal if gold else dark, up=(0, 0, 1))
        # kování na rozích ořízky
        for sy in (-1, 1):
            for zz in (t / 2, H - t / 2):
                cbox(bm, (W / 2 - 0.014 * s, sy * (D / 2 - 0.014 * s), zz), (0.036 * s, 0.036 * s, t + 0.005), metal, b=0.004)
        # znak na desce
        cbox(bm, (0.01, 0, H + 0.002), (0.1 * s, 0.08 * s, 0.006), dark, b=0.003)
        cbox(bm, (0.01, 0, H + 0.004), (0.08 * s, 0.06 * s, 0.006), metal, b=0.003)
        gem(bm, (0.01, 0, H + 0.01), 0.022 * s, G("FF5A3A" if gold else "5AC8FF"), axis=(0, 0, 1), sides=6)
        if gold:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    gem(bm, (0.01 + sx * 0.03 * s, sy * 0.022 * s, H + 0.008), 0.006, metal, axis=(0, 0, 1), sides=4)
        # spona přes ořízku
        cbox(bm, (W / 2 - 0.03 * s, 0, H + 0.002), (0.06 * s, 0.035 * s, 0.006), dark, b=0.002)
        cbox(bm, (W / 2 + 0.003, 0, H / 2), (0.006, 0.035 * s, H + 0.006), dark, b=0.002)
        cbox(bm, (W / 2 + 0.006, 0, H * 0.62), (0.008, 0.045 * s, 0.03 * s), metal, b=0.003)
        # záložka
        stroke(bm, (0.06 * s, -D / 2 + 0.004, H * 0.5), (0.08 * s, -D / 2 - 0.02, 0.004), 0.009, C("B02A20"), t=0.002)
    return build


def precious_gem(bm):
    g, g2, g3 = C("4AD8FF"), G("7AE6FF"), C("2A8AB8")   # září jen část plošek korunky
    S = 12
    fs = tube(bm, [((0, 0, 0.02), 0.0, 0.0), ((0, 0, 0.08), 0.07, 0.07), ((0, 0, 0.125), 0.115, 0.115)], sides=S, mat=g3, up=(1, 0, 0), cap1=False)
    for j, f in enumerate(fs):
        if j % 2:
            f.material_index = g
    tube(bm, [((0, 0, 0.125), 0.115, 0.115), ((0, 0, 0.14), 0.115, 0.115)], sides=S, mat=g, up=(1, 0, 0), cap0=False, cap1=False)
    fs = tube(bm, [((0, 0, 0.14), 0.115, 0.115), ((0, 0, 0.17), 0.09, 0.09), ((0, 0, 0.185), 0.065, 0.065)], sides=S, mat=g, up=(1, 0, 0), phase=math.pi / S * 2, cap0=False)
    for j, f in enumerate(fs):
        if j >= 2 * S:
            f.material_index = g2
        elif j % 2 == 0:
            f.material_index = C("A6F2FF")


# ---------------------------------------------------------------- šperky (na postavě se nezobrazují, jen na zemi)
def necklace(col, pend):
    def build(bm):
        chain, chain2, p = C(col), C(dk(col, 0.7)), G(pend)
        n = 28
        pts = []
        for k in range(n + 1):
            a = math.pi * 2 * k / n
            yy = math.cos(a) * 0.13
            pts.append(((math.sin(a) * 0.15 * (1 - 0.15 * max(0, -math.cos(a))), yy - 0.03 * max(0, -math.cos(a)), 0.012), 0.009, 0.009))
        tube(bm, pts, sides=6, mat=chain, up=(0, 0, 1), cap0=False, cap1=False)
        for k in range(0, n, 2):   # korálky / články
            (x, y, z), _, _ = pts[k]
            if y > -0.14:
                gem(bm, (x, y, z), 0.016, chain2 if k % 4 else chain, axis=(0, 0, 1), sides=6)
        cbox(bm, (0, 0.13, 0.012), (0.03, 0.016, 0.016), chain2, b=0.004)   # zapínání
        py = -0.2
        ring_y(bm, 0.012, 0.004, (0, -0.172, 0.02), chain, n=10, sides=4)     # očko
        tube(bm, [((0, py, 0.004), 0.045, 0.045), ((0, py, 0.02), 0.045, 0.045), ((0, py, 0.026), 0.038, 0.038)], sides=12, mat=chain, up=(1, 0, 0))   # lůžko
        gem(bm, (0, py, 0.03), 0.034, p, axis=(0, 0, 1), sides=8)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            gem(bm, (math.cos(a) * 0.04, py + math.sin(a) * 0.04, 0.026), 0.007, chain2, axis=(0, 0, 1), sides=4)
    return build


def earrings(col, pend):
    def build(bm):
        m, m2, p = C(col), C(dk(col, 0.7)), G(pend)
        for sd in (-1, 1):
            x = sd * 0.075
            hook = [((x + math.sin(math.pi * 1.6 * k / 10 - 0.3) * 0.035, 0, 0.2 + math.cos(math.pi * 1.6 * k / 10 - 0.3) * 0.035), 0.006, 0.006) for k in range(11)]
            tube(bm, hook, sides=5, mat=m, up=(0, 1, 0))
            ring_y(bm, 0.022, 0.006, (x, 0, 0.145), m, n=14, sides=5)
            gem(bm, (x, 0, 0.116), 0.012, m2, axis=(0, 0, 1), sides=6)
            tube(bm, [((x, 0, 0.114), 0.004, 0.004), ((x, 0, 0.082), 0.004, 0.004)], sides=4, mat=m)
            tube(bm, [((x, 0, 0.088), 0.02, 0.02), ((x, 0, 0.078), 0.028, 0.028), ((x, 0, 0.03), 0.028, 0.028), ((x, 0, 0.018), 0.0, 0.0)], sides=8, mat=m, up=(0, -1, 0))
            for q in (-1, 1):   # kámen zasazený do stěny pouzdra, ne přes jeho hrany
                gem(bm, (x, q * 0.0262, 0.054), 0.0175, p, axis=(0, q, 0), sides=8)
    return build


PROPS = {
    "tree_conifer_a": conifer(0), "tree_conifer_b": conifer(1),
    "tree_broad_a": broadleaf(0), "tree_broad_b": broadleaf(1),
    "tree_dead_a": dead_tree(0), "tree_dead_b": dead_tree(1),
    "rock_a": rock(0), "rock_b": rock(1), "rock_spire": rock(2),
    "pillar_a": pillar(0), "pillar_b": pillar(1),
    "anvil": anvil, "forge": forge, "hay_bale": hay_bale, "barrel": barrel, "crate": crate, "sack": sack, "wall_torch": wall_torch,
}


# ================================================================== v0.29.0 LES ŠEPOTŮ
def flare(bm, c, r0, r1, h, mat, rnd, sides=10, roots=7, rl=2.2, lean=(0, 0)):
    """Kmen s kořenovými náběhy: r0 u země, r1 nahoře."""
    c = V(c)
    pts = []
    for t, k in ((0, 1.5), (0.04, 1.18), (0.12, 1.0), (0.35, 0.86), (0.65, 0.74), (1, r1 / r0)):
        o = V((lean[0] * t * h, lean[1] * t * h, t * h)) + V((math.sin(t * 5) * r0 * 0.12, math.cos(t * 4) * r0 * 0.1, 0))
        pts.append((c + o, r0 * k, r0 * k))
    fs = tube(bm, pts, sides=sides, mat=mat, up=(1, 0, 0))
    for v in {v for f in fs for v in f.verts}:
        v.co += V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * r0 * 0.07
    for k in range(roots):
        a = 2 * math.pi * k / roots + rnd.uniform(-0.2, 0.2)
        d = V((math.cos(a), math.sin(a), 0))
        s = V((-d.y, d.x, 0)) * rnd.uniform(-0.5, 0.5) * r0
        L = r0 * rl * rnd.uniform(0.75, 1.15)
        tube(bm, [(c + d * r0 * 0.7 + V((0, 0, r0 * 0.95)), r0 * 0.3, r0 * 0.36), (c + d * r0 * 1.25 + V((0, 0, r0 * 0.4)), r0 * 0.26, r0 * 0.3),
                  (c + d * (r0 + L * 0.5) + s + V((0, 0, r0 * 0.12)), r0 * 0.17, r0 * 0.18), (c + d * (r0 + L) + s * 1.6 + V((0, 0, -r0 * 0.12)), 0, 0)], sides=6, mat=mat, up=(0, 0, 1))
    return c + V((lean[0] * h, lean[1] * h, h))


def crown(bm, c, r, rnd, n, tones, squash=0.62):
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.4, 0.4)
        d = r * rnd.uniform(0.35, 0.8)
        blob(bm, V(c) + V((math.cos(a) * d, math.sin(a) * d, rnd.uniform(-0.25, 0.25) * r)), r * rnd.uniform(0.42, 0.62), T(rnd.choice(tones)), sides=8, squash=squash, rnd=rnd, jit=0.12)
    blob(bm, V(c) + V((0, 0, r * 0.28)), r * 0.62, T(tones[0]), sides=8, squash=squash, rnd=rnd, jit=0.12)
    blob(bm, c, r * 0.6, T(tones[1]), sides=8, squash=squash, rnd=rnd, jit=0.12)   # střed drží chomáče pohromadě


GREENS = ["FFFFFF", "E4EAE0", "D2DCCF"]


def giant_tree(variant):
    def build(bm):
        rnd = random.Random(301 + variant)
        bark = C("4A3A2A" if variant == 0 else "54483A")
        h, r = (17, 1.5) if variant == 0 else (21, 1.2)
        top = flare(bm, (0, 0, 0), r, r * 0.5, h, bark, rnd, roots=8, lean=(0.05, -0.03))
        for k in range(5):
            a = k * 1.32 + variant
            z = h * (0.58 + 0.08 * k)
            b = V((0.05 * z, -0.03 * z, z)); d = V((math.cos(a), math.sin(a), 0))
            e = b + d * (5.2 - k * 0.5) + V((0, 0, 2.6))
            tube(bm, [(b, r * 0.34, r * 0.34), (b + (e - b) * 0.5 + V((0, 0, -0.5)), r * 0.24, r * 0.24), (e, r * 0.08, r * 0.08)], sides=6, mat=bark, up=(0, 0, 1))
            crown(bm, e + V((0, 0, 0.8)), 3.6 - 0.25 * k, rnd, 4, GREENS)
        crown(bm, top + V((0, 0, 1.2)), 4.6, rnd, 6, GREENS)
        for k in range(5):   # mech na náběhu kmene
            a = k * 1.25 + 0.3
            blob(bm, (math.cos(a) * r * 1.05, math.sin(a) * r * 1.05, r * (0.4 + 0.3 * (k % 3))), r * 0.42, C("5E7F38"), sides=6, squash=0.6, rnd=rnd, jit=0.15)
    return build


def sleeper(variant):
    """Obyčejný sukovitý strom ve velikosti živého stromu – převlek spícího Živého stromu (a stovky neškodných kolem)."""
    def build(bm):
        rnd = random.Random(331 + variant)
        bark = C("6B5036")
        if variant == 0:
            top = flare(bm, (0, 0, 0), 0.44, 0.3, 2.3, bark, rnd, roots=6, rl=1.3, lean=(0.05, 0.04))
            for (a, l, z) in ((0.4, 1.3, 1.9), (2.4, 1.25, 2.1), (4.4, 1.1, 2.2), (5.6, 0.9, 2.3)):
                b = V((0.1, 0.08, z)); e = b + V((math.cos(a) * l, math.sin(a) * l, 1.0))
                tube(bm, [(b, 0.15, 0.15), (b + (e - b) * 0.5 + V((0, 0, -0.12)), 0.1, 0.1), (e, 0.04, 0.04)], sides=5, mat=bark, up=(0, 0, 1))
                crown(bm, e + V((0, 0, 0.2)), 0.8, rnd, 3, GREENS, 0.75)
            crown(bm, top + V((0, 0, 1.0)), 1.05, rnd, 4, GREENS, 0.75)
            q = fw.hit(bm, (0.03, 0, 1.35))   # dutina po větvi, zapuštěná do kůry
            tube(bm, [(q + V((0, 0.08, 0)), 0.13, 0.17), (q + V((0, -0.012, 0)), 0.12, 0.16), (q + V((0, -0.022, 0)), 0.095, 0.13)], sides=9, mat=C("241810"), up=(0, 0, 1))
        else:              # ulomený pařez s výhonky
            for k in range(6):   # kořenové náběhy plynule z kmene do země
                a = 2 * math.pi * k / 6 + rnd.uniform(-0.15, 0.15); d = V((math.cos(a), math.sin(a), 0)); L = rnd.uniform(0.85, 1.1)
                tube(bm, [(d * 0.27 + V((0, 0, 0.5)), 0.07, 0.09), (d * 0.37 + V((0, 0, 0.27)), 0.11, 0.12), (d * 0.55 + V((0, 0, 0.09)), 0.1, 0.09), (d * L + V((0, 0, -0.06)), 0.02, 0.02)], sides=7, mat=bark, up=(-d.y, d.x, 0))
            n = 18   # roztřepený lom: jeden souvislý prstenec z kůry, uvnitř světlé dřevo
            hs = [0.98 + (0.34 if k % 2 else 0.1) * rnd.uniform(0.6, 1.0) for k in range(n)]
            rows = []
            for r, f in ((0.5, lambda k: -0.05), (0.42, lambda k: 0.14), (0.365, lambda k: 0.5), (0.385, lambda k: hs[k]), (0.31, lambda k: hs[k] - 0.05), (0.29, lambda k: 0.94)):
                rows.append([bm.verts.new((math.cos(2 * math.pi * k / n) * r + 0.02, math.sin(2 * math.pi * k / n) * r, f(k))) for k in range(n)])
            wood = C("C8A878")
            for a, b, m in ((rows[0], rows[1], bark), (rows[1], rows[2], bark), (rows[2], rows[3], bark), (rows[3], rows[4], wood), (rows[4], rows[5], wood)):
                for k in range(n):
                    bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).material_index = m
            bm.faces.new(rows[5]).material_index = wood
            for a, z in ((0.9, 0.55), (3.9, 0.35)):   # mech na bocích
                q = fw.hit(bm, (0, 0, z), (math.cos(a), math.sin(a), 0))
                blob(bm, q - V((math.cos(a), math.sin(a), 0)) * 0.09, 0.16, C("5E7F38"), sides=8, squash=0.9, rnd=rnd, jit=0.1)
    return build


def shroom(bm, p, r, h, cap, glow, rnd, dots=True):
    p = V(p); l = V((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), 0)) * h
    q = p + l + V((0, 0, h))
    tube(bm, [(p - V((0, 0, 0.08)), r * 0.26, r * 0.26), (p + l * 0.4 + V((0, 0, h * 0.4)), r * 0.17, r * 0.17), (q, r * 0.2, r * 0.2)], sides=7, mat=C("D8CCB0"), up=(1, 0, 0))
    vt(bm, [(q.z - r * 0.06, r * 0.98), (q.z + r * 0.04, r * 1.04), (q.z + r * 0.3, r * 0.82), (q.z + r * 0.52, r * 0.4), (q.z + r * 0.58, 0)], C(cap), sides=11, x=q.x, y=q.y)
    vt(bm, [(q.z - r * 0.07, r * 0.9), (q.z - r * 0.16, r * 0.24)], G(glow), sides=11, x=q.x, y=q.y)
    if dots:
        for k in range(5):
            a = k * 1.256 + rnd.random()
            blob(bm, (q.x + math.cos(a) * r * 0.66, q.y + math.sin(a) * r * 0.66, q.z + r * 0.36), r * 0.13, G(glow), sides=6, squash=0.5)


def shrooms(variant):
    def build(bm):
        rnd = random.Random(351 + variant)
        if variant == 0:     # trs malých
            for (x, y, r, h) in ((0, 0, 0.3, 0.55), (0.42, 0.12, 0.2, 0.34), (-0.3, 0.28, 0.23, 0.42), (-0.2, -0.36, 0.17, 0.26), (0.28, -0.32, 0.13, 0.2)):
                shroom(bm, (x, y, 0), r, h, "4A6AA8" if r > 0.18 else "6A8AD0", "6CF0FF", rnd)
        elif variant == 1:   # vysoká a dvě menší
            shroom(bm, (0, 0, 0), 1.0, 2.3, "7A4AA8", "9DFFE0", rnd)
            shroom(bm, (0.95, 0.3, 0), 0.5, 1.1, "8A5AC0", "9DFFE0", rnd)
            shroom(bm, (-0.6, 0.65, 0), 0.38, 0.75, "8A5AC0", "9DFFE0", rnd)
        else:                # obří houba
            shroom(bm, (0, 0, 0), 2.7, 5.4, "A8503A", "FFC878", rnd)
            shroom(bm, (2.3, 0.6, 0), 1.1, 2.0, "B86A48", "FFC878", rnd)
    return build


def fern(bm):
    rnd = random.Random(371)
    for k in range(8):
        a = 2 * math.pi * k / 8 + rnd.uniform(-0.2, 0.2)
        d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0))
        L = rnd.uniform(0.7, 1.0)
        pts = [d * L * t + V((0, 0, 0.62 * L * math.sin(t * 2.4))) for t in (0, 0.35, 0.7, 1.0)]
        w = [0.03, 0.14, 0.12, 0.0]
        m = T("FFFFFF") if k % 2 else T("DDE6D8")
        L_ = [bm.verts.new(p + s * q) for p, q in zip(pts, w)]; R_ = [bm.verts.new(p - s * q) for p, q in zip(pts, w)]
        M_ = [bm.verts.new(p + V((0, 0, 0.03))) for p in pts]; B_ = [bm.verts.new(p - V((0, 0, 0.02))) for p in pts]
        for i in range(3):
            for A, B in ((L_, M_), (M_, R_), (R_, B_), (B_, L_)):
                bm.faces.new((A[i], A[i + 1], B[i + 1], B[i])).material_index = m


def root_arch(bm):
    rnd = random.Random(381)
    for (off, r) in ((0, 0.55), (0.7, 0.34), (-0.6, 0.28)):
        pts = []
        for i in range(9):
            t = i / 8
            pts.append(((-5 + 10 * t, off + math.sin(t * 7 + off) * 0.4, math.sin(t * math.pi) * (4.4 - abs(off)) - 0.5), r * (1.3 - 0.6 * math.sin(t * math.pi)), r * (1.3 - 0.6 * math.sin(t * math.pi))))
        tube(bm, pts, sides=8, mat=C("4A3A2A"), up=(0, 1, 0))
    for k in range(7):
        t = 0.2 + k * 0.1
        rr = 0.55 * (1.3 - 0.6 * math.sin(t * math.pi))   # mech sedí na kořeni
        blob(bm, (-5 + 10 * t, math.sin(t * 7) * 0.4, math.sin(t * math.pi) * 4.4 - 0.5 + rr * 0.6), rr * 1.15, C("5E7F38"), sides=8, squash=0.6, rnd=rnd, jit=0.1)
    for k in range(4):   # visící lišejník
        t = 0.32 + k * 0.12
        z = math.sin(t * math.pi) * 4.4 - 0.8
        lean_tube(bm, (-5 + 10 * t, 0, z), (-5 + 10 * t, 0.1, z - 1.2), [0.09, 0.0], 4, C("8FB85A"))


def wisp_lamp(bm):
    """Křivý kůl s klecí z proutí, ve které svítí bludička."""
    w = C("5A4028")
    tube(bm, [((0, 0, -0.3), 0.1, 0.1), ((0.05, 0, 1.2), 0.08, 0.08), ((-0.05, 0, 2.3), 0.07, 0.07), ((0.25, 0, 2.75), 0.055, 0.055), ((0.65, 0, 2.72), 0.03, 0.03)], sides=6, mat=w, up=(0, 1, 0))
    c = V((0.62, 0, 2.2))
    lean_tube(bm, c + V((0, 0, 0.5)), c + V((0, 0, 0.26)), [0.015, 0.015], 4, w)
    blob(bm, c, 0.13, G("8CFFE4"), sides=7)
    for k in range(6):
        a = k * math.pi / 3
        d = V((math.cos(a), math.sin(a), 0))
        tube(bm, [(c + V((0, 0, 0.27)), 0.015, 0.015), (c + d * 0.2, 0.015, 0.015), (c + V((0, 0, -0.27)), 0.015, 0.015)], sides=4, mat=w, up=(0, 0, 1))


def soul_tree(bm):
    """Strom duší uprostřed lesa: obří dutý kmen, svítící vchod vpředu (-Y), koruna přes 50 m."""
    rnd = random.Random(401)
    bark = C("4E4034"); glow = G("7CFFE0")
    flare(bm, (0, 0, 0), 9.5, 5.2, 34, bark, rnd, sides=18, roots=13, rl=1.5)
    # vchod: kořenová brána, tmavý otvor a záře
    for s in (-1, 1):
        tube(bm, [((s * 3.6, -14.4, -0.5), 1.0, 1.0), ((s * 3.3, -13.6, 3.2), 0.8, 0.8), ((s * 1.8, -13.0, 5.8), 0.65, 0.65), ((0, -12.6, 6.6), 0.55, 0.55)], sides=8, mat=bark, up=(0, 1, 0))
    slab_pts = [(-2.9, 0), (2.9, 0), (2.7, 3.4), (1.5, 5.4), (0, 6.1), (-1.5, 5.4), (-2.7, 3.4)]
    for y, k, m in ((-13.5, 1.0, C("10181A")), (-13.62, 0.62, glow)):
        vs = [bm.verts.new((x * k, y, z * k)) for x, z in slab_pts]
        bm.faces.new(list(reversed(vs))).material_index = m
        vb = [bm.verts.new((x * k, y + 6, z * k)) for x, z in slab_pts]
        for i in range(len(vs)):
            j = (i + 1) % len(vs)
            bm.faces.new((vs[i], vs[j], vb[j], vb[i])).material_index = m
    # žíly světla po kmeni
    tree = BVHTree.FromBMesh(bm)
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.35
        pts = []
        for i in range(19):
            t = i / 18
            r = (9.5 * (1.0 - 0.4 * t) + 0.25) if i else 10.6
            aa = a + math.sin(t * 5 + k) * 0.16
            q = tree.ray_cast(V((math.cos(aa) * 60, math.sin(aa) * 60, 2.5 + t * 27)), V((-math.cos(aa), -math.sin(aa), 0)))[0] or V((math.cos(aa) * r, math.sin(aa) * r, 2.5 + t * 27))
            pts.append((q, 0.24 * (1 - t) + 0.07, 0.24 * (1 - t) + 0.07))   # žíla leží v kůře
        tube(bm, pts, sides=5, mat=glow, up=(0, 0, 1))
    for k in range(9):
        a = k * 2.4
        z = 23 + k * 1.5
        d = V((math.cos(a), math.sin(a), 0))
        b = d * 3 + V((0, 0, z)); e = d * (22 - k * 1.1) + V((0, 0, z + 8))
        tube(bm, [(b, 2.0, 2.0), (b + (e - b) * 0.45 + V((0, 0, -1.4)), 1.4, 1.4), (e, 0.4, 0.4)], sides=8, mat=bark, up=(0, 0, 1))
        crown(bm, e + V((0, 0, 1.5)), 9.5 - 0.3 * k, rnd, 5, GREENS, 0.5)
        for q in range(3):   # visící svítící plody
            f = 0.5 + 0.2 * q; g = (f - 0.45) / 0.55   # stopka vychází přímo z větve
            c = b + (e - b) * f + V((0, 0, -1.4 * (1 - g)))
            p = c - V((0, 0, 1.4 + (1 - g) + 1.6 + q * 0.6))
            lean_tube(bm, c, p, [0.05, 0.05], 4, bark)
            blob(bm, p, 0.42, glow, sides=6, squash=1.3)
    crown(bm, (0, 0, 42), 14, rnd, 8, GREENS, 0.5)


def soul_trunk(bm):
    """Kmen Stromu duší v dungeonu: sloup přes celou výšku větví, žíly světla a koruna vysoko nahoře."""
    rnd = random.Random(431)
    bark = C("4E4034"); glow = G("7CFFE0")
    flare(bm, (0, 0, 0), 15.5, 11.5, 108, bark, rnd, sides=22, roots=11, rl=0.5)
    tree = BVHTree.FromBMesh(bm)
    for k in range(11):
        a = 2 * math.pi * k / 11 + 0.2
        pts = []
        for i in range(33):
            t = i / 32
            r = 15.5 + (11.5 - 15.5) * t + 0.35
            aa = a + math.sin(t * 9 + k) * 0.2
            q = tree.ray_cast(V((math.cos(aa) * 60, math.sin(aa) * 60, 6 + t * 96)), V((-math.cos(aa), -math.sin(aa), 0)))[0] or V((math.cos(aa) * r, math.sin(aa) * r, 6 + t * 96))
            pts.append((q, 0.4, 0.4))
        tube(bm, pts, sides=5, mat=glow, up=(0, 0, 1))
    for k in range(11):
        a = k * 2.4; z = 84 + k * 2.2
        d = V((math.cos(a), math.sin(a), 0))
        b = d * 6 + V((0, 0, z)); e = d * (52 - k * 1.8) + V((0, 0, z + 14))
        tube(bm, [(b, 3.6, 3.6), (b + (e - b) * 0.45 + V((0, 0, -2.4)), 2.4, 2.4), (e, 0.6, 0.6)], sides=8, mat=bark, up=(0, 0, 1))
        crown(bm, e + V((0, 0, 2)), 16, rnd, 5, GREENS, 0.5)
    crown(bm, (0, 0, 118), 26, rnd, 8, GREENS, 0.5)


def soul_leaves(bm):
    """Chomáč koruny kolem dungeonu (pod větvemi i nad nimi), s pár svítícími plody."""
    rnd = random.Random(411)
    crown(bm, (0, 0, 0), 6, rnd, 6, GREENS, 0.55)


def soul_fruit(bm):
    lean_tube(bm, (0, 0, 2.2), (0, 0, 0.4), [0.04, 0.04], 4, C("5A4028"))
    blob(bm, (0, 0, 0), 0.38, G("7CFFE0"), sides=8, squash=1.25)
    for k in range(5):
        a = k * 1.256
        lean_tube(bm, (0, 0, 0.5), (math.cos(a) * 0.36, math.sin(a) * 0.36, 0.2), [0.09, 0.0], 4, C("6E8F3C"))


PROPS.update({
    "forest_giant_a": giant_tree(0), "forest_giant_b": giant_tree(1), "forest_sleeper": sleeper(0), "forest_stump": sleeper(1),
    "shroom_a": shrooms(0), "shroom_b": shrooms(1), "shroom_c": shrooms(2), "forest_fern": fern, "root_arch": root_arch, "wisp_lamp": wisp_lamp,
    "soul_tree": soul_tree, "soul_trunk": soul_trunk, "soul_leaves": soul_leaves, "soul_fruit": soul_fruit,
})

ITEMS = {
    "red_potion_s": potion("E02828", "s"), "red_potion_m": potion("E02828", "m"), "red_potion_l": potion("E02828", "l"),
    "blue_potion_s": potion("2A6AF0", "s"), "blue_potion_m": potion("2A6AF0", "m"), "blue_potion_l": potion("2A6AF0", "l"),
    "green_potion_s": elixir("3AD24A", "s"), "green_potion_m": elixir("3AD24A", "m"), "green_potion_l": elixir("3AD24A", "l"),
    "purple_potion_s": elixir("A040E0", "s"), "purple_potion_m": elixir("A040E0", "m"), "purple_potion_l": elixir("A040E0", "l"),
    "mat_wolf_claw": claw, "mat_boar_tusk": tusk, "mat_bear_gall": gall, "mat_black_ore": ore,
    "town_scroll": scroll("3A6AC8"), "blessing_scroll": scroll("D8B040"),
    "enchant_item": rune("5AC8FF"), "reinforce_item": rune("FF8A3A", 1),
    "focus_rune": rune("FFD84A", 2), "ancient_rune": rune("FF5AD0", 3),
    "skill_book": book("2E5A9A"), "master_book": book("7A1E1E", gold=True), "precious_gem": precious_gem,
    "wood_necklace": necklace("8A5A2C", "C8E070"), "copper_necklace": necklace("C87A4A", "E06040"),
    "silver_necklace": necklace("C8CCD4", "70B8FF"), "gold_necklace": necklace("E0B840", "FF4A6A"),
    "wood_earrings": earrings("8A5A2C", "C8E070"), "copper_earrings": earrings("C87A4A", "E06040"),
    "silver_earrings": earrings("C8CCD4", "70B8FF"), "gold_earrings": earrings("E0B840", "FF4A6A"),
    "amber_necklace": necklace("8A6A42", "FFB030"), "amber_earrings": earrings("8A6A42", "FFB030"),   # v0.29.0
}

TINT_PREVIEW = {"forest": "3C6A3A", "soul": "3A7A62", "tree_conifer": "2E5A32", "tree_broad": "4A7A36", "tree_dead": "FFFFFF", "rock": "7A7672", "pillar": "A0705A"}


def preview_mats(ob, mid):
    """Pro náhled obarvit Tint_ materiály ukázkovou barvou."""
    tint = next((v for k, v in TINT_PREVIEW.items() if mid.startswith(k)), "FFFFFF")
    for m in ob.data.materials:
        if m.name.startswith("Tint_"):
            a, b = fw.hexcol(tint), fw.hexcol(m.name[5:11])
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*fw.lin(tuple(x * y for x, y in zip(a, b))), 1)


def build_materials_with_tint():
    """fw.build_materials neumí Tint_ (hexcol z druhé části jména) – funguje stejně, jen jméno zachová."""
    return fw.build_materials()


def render_row(entries, path, scale_items=1.0):
    fw.clear()
    x = 0.0
    obs = []
    for mid, build, folder in entries:
        MAT_ORDER.clear()
        ob = fw.make_object(mid, build)
        preview_mats(ob, mid)
        w = max(ob.dimensions.x, ob.dimensions.y, 0.3)
        ob.scale = (scale_items,) * 3
        ob.location = (x + w * scale_items / 2, 0, 0)
        x += w * scale_items + 0.35 * scale_items
        obs.append(ob)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 2400, 700
    w_ = bpy.data.worlds.new("W"); sc.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.42, 0.55, 1)
    w_.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(45), math.radians(10), math.radians(-30))
    sc.collection.objects.link(sun)
    hmax = max(o.dimensions.z * o.scale.z for o in obs)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(x * 1.05, hmax * 2400 / 700 * 1.15)
    cam.location = (x / 2, -30, hmax * 0.45 + 2.5)
    cam.rotation_euler = (math.radians(85), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def item_icons(sel):
    """Ikona = stejný model jako na zemi. Ploché předměty (náhrdelník, náušnice) se natočí shora, vysoké mírně z boku."""
    os.makedirs(OUT_ICONS, exist_ok=True)
    for mid, build in ITEMS.items():
        if sel and mid not in sel:
            continue
        fw.clear()
        MAT_ORDER.clear()
        ob = fw.make_object(mid, build)
        d = ob.dimensions
        flat = d.z < 0.45 * max(d.x, d.y)
        rot = (62, 0, -28) if flat else (14, 0, -24)
        ortho = None
        if "_potion_" in mid:   # lektvary S/M/L: stejný záběr jako pro velký → menší lahvička je na ikoně menší
            ob.rotation_euler = tuple(math.radians(a) for a in rot)
            bpy.context.view_layer.update()
            size = max(ob.dimensions.x, ob.dimensions.z)
            ortho = size * 1.12 * POTION_SCALE["l"] / POTION_SCALE[mid[-1]]
        fw.render_icon(ob, 1, os.path.join(OUT_ICONS, mid + ".png"), rot=rot, ortho=ortho)
        print("[Fuanoh] icon", mid, "flat" if flat else "")


def main():
    if ICONS:
        item_icons(ONLY.split(",") if ONLY else None)
        return
    os.makedirs(OUT_PROPS, exist_ok=True)
    os.makedirs(OUT_ITEMS, exist_ok=True)
    allv = [(k, v, OUT_PROPS) for k, v in PROPS.items()] + [(k, v, OUT_ITEMS) for k, v in ITEMS.items()]
    sel = ONLY.split(",") if ONLY else None
    for mid, build, folder in allv:
        if sel and mid not in sel:
            continue
        fw.clear()
        ob = fw.make_object(mid, build)
        fw.export(ob, os.path.join(folder, mid + ".fbx"))
        print("[Fuanoh] prop", mid, "verts=%d" % len(ob.data.vertices), "mats=%d" % len(MAT_ORDER))
    if RENDER:
        render_row([e for e in allv if e[2] == OUT_PROPS], os.path.join(fw.OUT_PREV, "fuanoh_props.png"))
        render_row([e for e in allv if e[2] == OUT_ITEMS], os.path.join(fw.OUT_PREV, "fuanoh_items.png"), scale_items=4.0)
        print("[Fuanoh] previews")


main()
