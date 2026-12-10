"""Rekvizity a prostředí Fuanoh (v0.11) – low-poly, Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_props.py -- [--only id1,id2] [--render]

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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw
from fuanoh_weapons import tube, vt, box, gem, MAT_ORDER, tohex

OUT_PROPS = os.path.join(fw.RES, "Models", "Props")
OUT_ITEMS = os.path.join(fw.RES, "Models", "Items")
ARGS = fw.ARGS
ONLY = fw.ONLY
RENDER = "--render" in ARGS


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
def potion(col, size):
    def build(bm):
        s = {"s": 1.0, "m": 1.12, "l": 1.28}[size]
        glass, cork = C("D8EAF0"), C("8A5A2C")
        liq = G(col)
        if size == "m":   # hranatá lahvička
            box(bm, (0, 0, 0.1 * s), (0.16 * s, 0.1 * s, 0.2 * s), liq)
        else:             # baňka
            tube(bm, [((0, 0, 0), 0.06 * s, 0.06 * s), ((0, 0, 0.04 * s), 0.11 * s, 0.11 * s), ((0, 0, 0.12 * s), 0.12 * s, 0.12 * s),
                      ((0, 0, 0.2 * s), 0.08 * s, 0.08 * s)], sides=10, mat=liq, up=(1, 0, 0))
        vt(bm, [(0.2 * s, 0.035 * s), (0.28 * s, 0.032 * s), (0.3 * s, 0.045 * s)], glass, sides=8)
        vt(bm, [(0.3 * s, 0.03 * s), (0.35 * s, 0.034 * s)], cork, sides=8)
        if size == "l":
            for sd in (-1, 1):
                tube(bm, [((sd * 0.1, 0, 0.17), 0.015, 0.015), ((sd * 0.16, 0, 0.2), 0.02, 0.02), ((sd * 0.15, 0, 0.12), 0.015, 0.015)], sides=5, mat=glass)
    return build


def elixir(col, size):
    """v0.12: elixír = lektvar se zlatým kroužkem na hrdle a zlatou pečetí (kapka) na baňce."""
    base = potion(col, size)

    def build(bm):
        base(bm)
        s = {"s": 1.0, "m": 1.12, "l": 1.28}[size]
        gold = C("E0B840")
        vt(bm, [(0.255 * s, 0.05 * s), (0.275 * s, 0.05 * s)], gold, sides=8)
        y = -(0.055 if size == "m" else 0.12) * s
        gem(bm, (0, y, 0.12 * s), 0.035 * s, G("FFE27A"), axis=(0, -1, 0), sides=6)
    return build


def claw(bm):
    bone, base = C("E8DFC8"), C("5A4636")
    blob(bm, (0, 0, 0.05), 0.1, base, sides=6, squash=0.6)
    for i in (-1, 0, 1):
        tube(bm, [((i * 0.06, 0, 0.06), 0.03, 0.025), ((i * 0.075, -0.06, 0.16), 0.022, 0.018), ((i * 0.08, -0.15, 0.2), 0.012, 0.01), ((i * 0.08, -0.22, 0.17), 0, 0)],
             sides=5, mat=bone, up=(1, 0, 0))


def tusk(bm):
    ivory = C("F0E8D0")
    pts = []
    for i in range(7):
        t = i / 6
        a = t * math.radians(110)
        r = 0.055 * (1 - t) + 0.004
        pts.append(((math.sin(a) * 0.22 - 0.1, 0, 0.04 + (1 - math.cos(a)) * 0.0 + math.sin(a * 0.9) * 0.16), r, r * 0.9))
    pts[-1] = (pts[-1][0], 0, 0)
    tube(bm, pts, sides=7, mat=ivory, up=(0, 1, 0))
    vt(bm, [(0.0, 0.065), (0.05, 0.06)], C("8A6A4A"), sides=7, x=-0.1)


def gall(bm):
    blob(bm, (0, 0, 0.12), 0.12, C("5E7A2E"), sides=8, squash=0.95)
    vt(bm, [(0.22, 0.03), (0.27, 0.035)], C("8A5A2C"), sides=6)
    tube(bm, [((0, 0, 0.27), 0.012, 0.012), ((0.06, 0, 0.31), 0.01, 0.01)], sides=4, mat=C("C8B48A"))


def ore(bm):
    rnd = random.Random(3)
    blob(bm, (0, 0, 0.1), 0.15, C("3A363F"), sides=6, squash=0.75, rnd=rnd, jit=0.3)
    blob(bm, (0.12, 0.05, 0.07), 0.09, C("2E2A33"), sides=5, squash=0.8, rnd=rnd, jit=0.3)
    for (x, y, z) in ((-0.06, -0.1, 0.16), (0.03, -0.11, 0.08), (0.14, -0.04, 0.12)):
        gem(bm, (x, y, z), 0.035, G("B48CFF"), axis=(0.3, -1, 0.4), sides=4)


def scroll(col):
    def build(bm):
        paper, rod = C("EEDDB0"), C(col)
        tube(bm, [((-0.13, 0, 0.06), 0.055, 0.055), ((0.13, 0, 0.06), 0.055, 0.055)], sides=8, mat=paper, up=(0, 0, 1))
        for sd in (-1, 1):
            tube(bm, [((sd * 0.13, 0, 0.06), 0.07, 0.07), ((sd * 0.15, 0, 0.06), 0.07, 0.07)], sides=8, mat=rod, up=(0, 0, 1))
            tube(bm, [((sd * 0.15, 0, 0.06), 0.025, 0.025), ((sd * 0.19, 0, 0.06), 0.02, 0.02)], sides=6, mat=rod, up=(0, 0, 1))
        box(bm, (0, -0.055, 0.06), (0.04, 0.012, 0.115), C("B02A20"))   # pečeť / stuha
    return build


def rune(col):
    def build(bm):
        stone, glow = C("7A7670"), G(col)
        tube(bm, [((0, 0, 0), 0.11, 0.035), ((0, 0, 0.22), 0.1, 0.03), ((0, 0, 0.27), 0.0, 0.0)], sides=6, mat=stone, up=(0, -1, 0))
        box(bm, (0, -0.033, 0.12), (0.025, 0.012, 0.14), glow)
        box(bm, (0, -0.033, 0.14), (0.1, 0.012, 0.022), glow)
    return build


def book(col, gold=False):
    def build(bm):
        cover, pages = C(col), C("F2E8CC")
        box(bm, (0, 0, 0.035), (0.26, 0.2, 0.07), cover)
        box(bm, (0.008, 0, 0.035), (0.25, 0.185, 0.05), pages)
        box(bm, (-0.128, 0, 0.035), (0.02, 0.205, 0.075), cover)
        if gold:
            box(bm, (0, 0, 0.072), (0.12, 0.1, 0.006), C("D8B040"))
            gem(bm, (0, 0, 0.078), 0.03, G("FF5A3A"), axis=(0, 0, 1), sides=6)
    return build


def precious_gem(bm):
    g = G("4AD8FF")
    tube(bm, [((0, 0, 0.02), 0.0, 0.0), ((0, 0, 0.12), 0.1, 0.1), ((0, 0, 0.16), 0.08, 0.08), ((0, 0, 0.17), 0.0, 0.0)], sides=8, mat=g, up=(1, 0, 0))


def necklace(col, pend):
    def build(bm):
        chain, p = C(col), G(pend)
        n = 16
        pts = []
        for k in range(n + 1):
            a = math.pi * 2 * k / n
            pts.append(((math.sin(a) * 0.16, math.cos(a) * 0.13, 0.015), 0.012, 0.012))
        tube(bm, pts, sides=4, mat=chain, up=(0, 0, 1), cap0=False, cap1=False)
        gem(bm, (0, -0.16, 0.025), 0.045, p, axis=(0, 0, 1), sides=6)
    return build


def earrings(col, pend):
    def build(bm):
        m, p = C(col), G(pend)
        for sd in (-1, 1):
            x = sd * 0.07
            pts = [((x + math.sin(math.pi * 2 * k / 10) * 0.04, 0, 0.16 + math.cos(math.pi * 2 * k / 10) * 0.04), 0.009, 0.009) for k in range(11)]
            tube(bm, pts, sides=4, mat=m, up=(0, 1, 0), cap0=False, cap1=False)
            tube(bm, [((x, 0, 0.12), 0.008, 0.008), ((x, 0, 0.08), 0.008, 0.008)], sides=4, mat=m)
            gem(bm, (x, 0, 0.05), 0.035, p, axis=(0, 0, 1), sides=6)
    return build


PROPS = {
    "tree_conifer_a": conifer(0), "tree_conifer_b": conifer(1),
    "tree_broad_a": broadleaf(0), "tree_broad_b": broadleaf(1),
    "tree_dead_a": dead_tree(0), "tree_dead_b": dead_tree(1),
    "rock_a": rock(0), "rock_b": rock(1), "rock_spire": rock(2),
    "pillar_a": pillar(0), "pillar_b": pillar(1),
    "anvil": anvil, "hay_bale": hay_bale, "barrel": barrel, "crate": crate, "sack": sack, "wall_torch": wall_torch,
}

ITEMS = {
    "red_potion_s": potion("E02828", "s"), "red_potion_m": potion("E02828", "m"), "red_potion_l": potion("E02828", "l"),
    "blue_potion_s": potion("2A6AF0", "s"), "blue_potion_m": potion("2A6AF0", "m"), "blue_potion_l": potion("2A6AF0", "l"),
    "green_potion_s": elixir("3AD24A", "s"), "green_potion_m": elixir("3AD24A", "m"), "green_potion_l": elixir("3AD24A", "l"),
    "purple_potion_s": elixir("A040E0", "s"), "purple_potion_m": elixir("A040E0", "m"), "purple_potion_l": elixir("A040E0", "l"),
    "mat_wolf_claw": claw, "mat_boar_tusk": tusk, "mat_bear_gall": gall, "mat_black_ore": ore,
    "town_scroll": scroll("3A6AC8"), "blessing_scroll": scroll("D8B040"),
    "enchant_item": rune("5AC8FF"), "reinforce_item": rune("FF8A3A"),
    "skill_book": book("2E5A9A"), "master_book": book("7A1E1E", gold=True), "precious_gem": precious_gem,
    "wood_necklace": necklace("8A5A2C", "C8E070"), "copper_necklace": necklace("C87A4A", "E06040"),
    "silver_necklace": necklace("C8CCD4", "70B8FF"), "gold_necklace": necklace("E0B840", "FF4A6A"),
    "wood_earrings": earrings("8A5A2C", "C8E070"), "copper_earrings": earrings("C87A4A", "E06040"),
    "silver_earrings": earrings("C8CCD4", "70B8FF"), "gold_earrings": earrings("E0B840", "FF4A6A"),
}

TINT_PREVIEW = {"tree_conifer": "2E5A32", "tree_broad": "4A7A36", "tree_dead": "FFFFFF", "rock": "7A7672", "pillar": "A0705A"}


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


def main():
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
