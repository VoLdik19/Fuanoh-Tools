"""v0.27.0: jezdecký kůň – 5 návrhů (A–E) ve stylu remasteru zvířat (beasts.py), každý s plnohodnotným sedlem.

Spuštění:  blender -b -P Tools/blender/mobs/horses.py -- [--only A,C] [--game] [--norender]
  --game     FBX do Unity (Resources/Models/Animals/horse_<x>.fbx), jinak do mobs/out/
  bez --norender vykreslí dlaždice do previews/horses/ (list: python mobs/horse_sheet.py)

Díly jako u starého koně (čte je QuadrupedRig.Build, ModelKind.Horse): Body, Neck, Head, Tail, Leg0..3, Shin0..3
(0/1 přední, 2/3 zadní, 0/2 strana -X). Barvy jsou pevné (Col_RRGGBB) – každá varianta má vlastní srst.
Souřadnice: Z nahoru, kůň kouká do -Y. Sedlo nahoře ~1,6 m (jezdec sedí jako dřív, SaddleLift).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import beasts as B
import chars_lib as L
from chars_lib import tube, ellipsoid, part, C, loft
from beasts import spline, clumps

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None
GAME = "--game" in ARGS
NORENDER = "--norender" in ARGS
PREV = os.path.normpath(os.path.join(HERE, "..", "previews", "horses"))


def mix(h, k):
    """Ztmavení (k < 1) nebo zesvětlení (k > 1) barvy v hex."""
    c = L.hexcol(h)
    if k <= 1:
        c = tuple(x * k for x in c)
    else:
        c = tuple(x + (1 - x) * (k - 1) for x in c)
    return "".join("%02X" % int(max(0, min(1, x)) * 255) for x in c)


VARIANTS = {
    # A: hnědák z Reeky – vyvážená stavba, černé konce nohou, hříva a ocas; klasické sedlo, červená deka se zlatým lemem
    "A": dict(name="Hnědák z Reeky", coat="7A4A28", mane="1E1612", points="2A1E18", socks=(2,), blaze=True,
              cloth="A8342A", trim="D8B048", leather="5A3820", metal="D8B048", bw=1.0, lw=1.0),
    # B: stříbrný bělouš – tmavší nohy, bílá hříva, modrá deka se stříbrem
    "B": dict(name="Stříbrný bělouš", coat="A8ACB0", mane="F0F0EA", points="5A5C62", socks=(0, 1, 2, 3), sock_col="7A7C82", blaze=False,
              cloth="2E4E8A", trim="E8E8E8", leather="3A2A20", metal="C8CCD0", bw=0.98, lw=1.0),
    # C: válečný oř – vraník těžší stavby, rousy, čelní a hrudní plát, chocholka
    "C": dict(name="Válečný oř", coat="26221F", mane="141210", points="1A1715", socks=(0, 1, 2, 3), sock_col="E8E2D6", feather="E8E2D6",
              blaze=True, cloth="5A1A1E", trim="C9A23C", leather="2A1E16", metal="8E9298", armor=True, bw=1.12, lw=1.22),
    # D: pouštní plavák z Kalethu – štíhlý, vysoko nesený ocas, prohnutý profil, pestrá deka se střapci
    "D": dict(name="Pouštní plavák", coat="D4A45A", mane="F4EAD0", points="B08040", blaze=True, socks=(0, 3),
              cloth="1E7A7A", trim="E07A2A", leather="6A4228", metal="E0B850", tassels=True, desert=True, bw=0.88, lw=0.86),
    # E: horský fjord – plavý se zebrováním, krátká stojící dvoubarevná hříva, brašny a deka na cesty
    "E": dict(name="Horský fjord", coat="C8A472", mane="F0E2C0", mane_core="2A2018", points="5A4632", dorsal=True, fjord=True,
              feather="C8A472", cloth="4A6A3A", trim="D8C8A0", leather="4A3020", metal="A8A8A0", bags=True, bw=1.08, lw=1.12),
}

ZC = 1.17                      # střed trupu (výška)
W0 = V((0, -0.6, 1.38))         # kloub krku (kohoutek)


def body_rings(P):
    bw = P["bw"]
    return [(0.74, ZC + 0.04, 0.09, 0.09), (0.66, ZC + 0.08, 0.24 * bw, 0.28), (0.46, ZC + 0.07, 0.31 * bw, 0.35),
            (0.16, ZC + 0.0, 0.31 * bw, 0.36), (-0.18, ZC - 0.01, 0.32 * bw, 0.37), (-0.46, ZC + 0.04, 0.29 * bw, 0.35),
            (-0.62, ZC + 0.12, 0.22 * bw, 0.29), (-0.7, ZC + 0.18, 0.1, 0.13)]


def body_sp(P):
    return spline([((0, y, z), rx, ry) for (y, z, rx, ry) in body_rings(P)], 4)


def section(sp, y):
    pts = [(V(p[0]), p[1], p[2]) for p in sp]
    for a, b in zip(pts, pts[1:]):
        if (a[0].y - y) * (b[0].y - y) <= 0 and a[0].y != b[0].y:
            t = (y - a[0].y) / (b[0].y - a[0].y)
            return a[0].lerp(b[0], t), a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return min(pts, key=lambda p: abs(p[0].y - y))


def arc(sp, y, a, off, lift=0.0):
    c, rx, ry = section(sp, y)
    return c + V((math.sin(a) * (rx + off), 0, math.cos(a) * (ry + off) + lift))


def drape(bm, sp, ys, a0, a1, off, th, mat, n=14, lift=None):
    """Plocha s tloušťkou th těsně nad trupem (deka, sedlo, plát): oblouk a0..a1 (0 = hřbet) v každém y."""
    rings = []
    for y in ys:
        lf = lift(y) if lift else 0.0
        outer = [arc(sp, y, a0 + (a1 - a0) * k / n, off + th, lf) for k in range(n + 1)]
        inner = [arc(sp, y, a0 + (a1 - a0) * k / n, off, lf) for k in range(n + 1)]
        rings.append(outer + inner[::-1])
    loft(bm, rings, C(mat), sm=True)


def lin_ys(y0, y1, n):
    return [y0 + (y1 - y0) * k / n for k in range(n + 1)]


def coat_shade(bm, P, belly=-0.55, blaze_zone=None, dorsal=True):
    """Srst: břicho světlejší, hřbet tmavší, grošák skvrny, fjord pruh na hřbetu, lysina na hlavě."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    coat = C(P["coat"])
    light, dark = C(mix(P["coat"], 1.25)), C(mix(P["coat"], 0.78))
    spot = C(mix(P["coat"], 1.45))
    for f in bm.faces:
        if f.material_index != coat:
            continue
        n, c = f.normal, f.calc_center_median()
        if blaze_zone and blaze_zone(c, n):
            f.material_index = C("EFEAE0")
        elif dorsal and P.get("dorsal") and abs(c.x) < 0.035 and n.z > 0.75:
            f.material_index = C(P.get("points", "2A2018"))
        elif n.z < belly:
            f.material_index = light
        elif P.get("dapple") and (math.sin(c.x * 31 + c.y * 7) + math.sin(c.y * 27 - c.z * 13) + math.sin(c.z * 23 + c.x * 5)) > 1.2:
            f.material_index = spot


STIRRUP = 0.13   # třmen pod osou trupu


# ---------------------------------------------------------------- díly
def build(P):
    sp = body_sp(P)
    bw, lw = P["bw"], P["lw"]
    coat, mane, leather, metal, cloth, trim = P["coat"], P["mane"], P["leather"], P["metal"], P["cloth"], P["trim"]
    desert = P.get("desert")
    N = W0 + V((0, -0.34, 0.6)) + (V((0, -0.04, 0.06)) if desert else V((0, 0, 0)))   # zátylek (kloub hlavy)
    top = section(sp, -0.05)[0].z + section(sp, -0.05)[2]                          # hřbet pod sedlem
    # hlava: kratší (podél osy týl→pysk) a plnější (napříč) – méně „koňská lebka“, víc stylizovaná hlava
    HA = V((0, -0.5, -0.3)).normalized()
    HL, HW = 0.76, 1.27
    def HX(p):
        d = V(p) - N
        t = d.dot(HA)
        return N + HA * (t * HL) + (d - HA * t) * HW

    def body(bm):
        tube(bm, sp, 20, C(coat), sm=True)
        for s in (-1, 1):   # svaly plece a zadku
            ellipsoid(bm, (s * 0.19 * bw, -0.42, ZC + 0.02), (0.13 * bw, 0.2, 0.24), C(coat), 14, 9, sm=True)
            ellipsoid(bm, (s * 0.2 * bw, 0.44, ZC + 0.05), (0.13 * bw, 0.24, 0.25), C(coat), 14, 9, sm=True)
        coat_shade(bm, P)
        # --- deka pod sedlem (lem dole, vpředu a vzadu)
        ys = lin_ys(-0.34, 0.3, 8)
        drape(bm, sp, ys, -1.12, 1.12, 0.004, 0.02, cloth)
        for s in (-1, 1):
            drape(bm, sp, ys, s * 1.06, s * 1.17, 0.012, 0.016, trim, n=3)
        for y0, y1 in ((-0.36, -0.32), (0.28, 0.32)):
            drape(bm, sp, lin_ys(y0, y1, 1), -1.15, 1.15, 0.01, 0.018, trim)
        if P.get("tassels"):   # střapce po spodním lemu deky
            for s in (-1, 1):
                for k in range(7):
                    y = -0.3 + k * 0.095
                    p = arc(sp, y, s * 1.17, 0.03)
                    tube(bm, [(p, 0.008, 0.008), (p + V((s * 0.01, 0, -0.07)), 0.006, 0.006)], 4, C(trim), sm=True)
                    ellipsoid(bm, p + V((s * 0.012, 0, -0.09)), (0.018, 0.018, 0.026), C(metal), 8, 5, sm=True)
        # --- sedlo: sedák s prohlubní, hruška vpředu, zadní oblouk, šosy po stranách
        seat = lambda y: -0.025 * math.cos((y + 0.05) / 0.22 * math.pi / 2) ** 2 if abs(y + 0.05) < 0.22 else 0.0
        drape(bm, sp, lin_ys(-0.27, 0.17, 8), -0.78, 0.78, 0.026, 0.045, leather, lift=seat)
        drape(bm, sp, lin_ys(-0.2, 0.1, 4), -0.62, 0.62, 0.07, 0.008, mix(leather, 1.15), lift=seat)   # vycpaný sedák
        for s in (-1, 1):
            drape(bm, sp, lin_ys(-0.2, 0.08, 4), s * 0.74, s * 1.32, 0.03, 0.016, mix(leather, 0.8))      # šos
        # zadní oblouk (vysoký, zaoblený) a hruška vpředu: desky kůže, které stoupají od sedáku
        drape(bm, sp, lin_ys(0.13, 0.21, 4), -0.7, 0.7, 0.07, 0.03, leather, n=12,
              lift=lambda y: 0.02 + 0.085 * math.sin(min(1.0, (y - 0.13) / 0.06) * math.pi / 2) - (0.06 if y > 0.2 else 0.0))
        drape(bm, sp, lin_ys(-0.3, -0.23, 3), -0.55, 0.55, 0.07, 0.03, leather, n=12,
              lift=lambda y: 0.02 + 0.07 * math.sin(min(1.0, (-0.23 - y) / 0.05) * math.pi / 2) - (0.04 if y < -0.29 else 0.0))
        ph = arc(sp, -0.28, 0, 0.12, 0.08)
        tube(bm, [(ph - V((0, 0, 0.03)), 0.028, 0.028), (ph + V((0, -0.01, 0.03)), 0.024, 0.024), (ph + V((0, -0.02, 0.06)), 0.036, 0.036), (ph + V((0, -0.02, 0.08)), 0, 0)], 10, C(metal), sm=True)
        for y in (-0.255, 0.19):   # kovové kování na hrušce a oblouku
            ellipsoid(bm, arc(sp, y, 0, 0.12, 0.1 if y > 0 else 0.06), (0.022, 0.012, 0.022), C(metal), 8, 5, sm=True)
        # --- podbřišník, poprsní řemen, třmeny
        g = [(arc(sp, -0.12, a * math.pi / 8, 0.03), 0.014, 0.014) for a in range(-8, 9)]
        tube(bm, g, 5, C(mix(leather, 0.8)), sm=True)
        # poprsní řemen těsně po povrchu hrudi a plecí (paprsky zvenku na trup s krkem) – dřív se zanořoval do krku a lámal
        tmp = bmesh.new()
        tube(tmp, sp, 20, 0)
        for s in (-1, 1):
            ellipsoid(tmp, (s * 0.19 * bw, -0.42, ZC + 0.02), (0.13 * bw, 0.2, 0.24), 0, 14, 9)
        neck(tmp)
        tree = BVHTree.FromBMesh(tmp)
        brest = []
        for k in range(-13, 14):
            a = k * math.radians(7.2)
            d = V((math.sin(a), -math.cos(a), 0))
            o = V((0, -0.3, ZC + 0.02 + 0.07 * (abs(k) / 13) ** 2))
            hit = tree.ray_cast(o + d * 2, -d)[0]
            brest.append(hit + d * 0.008)
        front = brest[13].copy()
        tmp.free()
        brest = [arc(sp, -0.27, -1.2, 0.02)] + brest + [arc(sp, -0.27, 1.2, 0.02)]
        tube(bm, [(p, 0.016, 0.016) for p in brest], 6, C(leather), sm=True)
        ellipsoid(bm, front + V((0, -0.01, 0)), (0.035, 0.015, 0.035), C(metal), 10, 6, sm=True)
        for s in (-1, 1):
            a0 = arc(sp, -0.06, s * 0.95, 0.06)
            foot = V((s * (0.3 * bw + 0.1), -0.06, ZC - STIRRUP))   # výška chodidla jezdce (v0.29.1)
            tube(bm, [(a0, 0.012, 0.012), (a0.lerp(foot, 0.5) + V((s * 0.03, 0, 0)), 0.012, 0.012), (foot + V((0, 0, 0.045)), 0.012, 0.012)], 4, C(leather), sm=True)
            # třmen visí přímo na řemeni (dřív byla mezi nimi mezera 6 cm)
            loop = [foot + V((math.sin(k / 10 * 2 * math.pi) * 0.06, 0, 0.05 - 0.065 * (1 - math.cos(k / 10 * 2 * math.pi)))) for k in range(11)]
            tube(bm, [(p, 0.008, 0.008) for p in loop], 5, C(metal), sm=True)
            ellipsoid(bm, foot + V((0, 0, -0.08)), (0.05, 0.03, 0.009), C(metal), 8, 4, sm=True)
        if P.get("bags"):   # brašny za sedlem a srolovaná deka
            for s in (-1, 1):
                p = arc(sp, 0.32, s * 1.15, 0.08)
                ellipsoid(bm, p, (0.07, 0.14, 0.11), C(mix(leather, 1.1)), 12, 8, sm=True)
                ellipsoid(bm, p + V((s * 0.04, 0, 0.06)), (0.05, 0.13, 0.05), C(leather), 10, 6, sm=True)
                ellipsoid(bm, p + V((s * 0.075, 0, 0.0)), (0.008, 0.016, 0.02), C(metal), 6, 4, sm=True)
            r0 = arc(sp, 0.3, 0, 0.1, 0.03)
            tube(bm, [(r0 + V((-0.3 * bw, 0, 0)), 0.065, 0.065), (r0 + V((0.3 * bw, 0, 0)), 0.065, 0.065)], 12, C(mix(cloth, 0.8)), sm=True, ref=V((0, 1, 0)))
            for x in (-0.18, 0.18):
                tube(bm, [(r0 + V((x * bw, 0, 0)), 0.07, 0.07), (r0 + V((x * bw + 0.02, 0, 0)), 0.07, 0.07)], 12, C(leather), sm=True, ref=V((0, 1, 0)))
        if P.get("armor"):   # hladký hrudní plát pod poprsním řemenem (v0.29.1: bez lemu, který trčel do stran)
            ellipsoid(bm, front + V((0, 0.05, -0.1)), (0.25 * bw, 0.085, 0.17), C(metal), 22, 12, sm=True)
            for x in (-0.12, 0, 0.12):
                ellipsoid(bm, front + V((x, -0.032 + abs(x) * 0.1, -0.11)), (0.014, 0.01, 0.014), C(trim), 8, 5, sm=True)

    def neck(bm):
        d = N - W0
        pts = [(W0 + V((0, 0.12, -0.16)), 0.2 * bw, 0.31), (W0 + V((0, 0.0, -0.02)), 0.17 * bw, 0.27),
               (W0 + d * 0.5 + V((0, 0.05 if desert else 0.03, 0.03)), 0.125 * bw, 0.19), (N + V((0, 0.04, -0.04)), 0.1, 0.13)]
        tube(bm, spline(pts, 3), 16, C(coat), sm=True)
        coat_shade(bm, P, belly=-0.5)
        # hříva podél hřebene krku
        items = []
        nm = 12
        for i in range(nm):
            t = i / (nm - 1)
            c = N.lerp(W0, t) + V((0, 0.04, 0))
            rz = 0.13 + (0.27 - 0.13) * t
            base = c + V((0, 0.02, rz * 0.88))
            if P.get("fjord"):   # krátká stojící hříva, uprostřed tmavý pruh
                items.append((base, (0, 0.15, 1), 0.1, 0.055))
            else:
                items.append((base + V((0.02, 0, 0)), (0.7, 0.25, -0.55), 0.26 - 0.08 * (1 - t), 0.055))
                items.append((base + V((-0.01, 0.03, 0.01)), (0.35, 0.4, 0.2), 0.13, 0.045))
        clumps(bm, items, C(mane))
        if P.get("fjord"):
            clumps(bm, [(N.lerp(W0, i / 11) + V((0, 0.05, (0.13 + 0.14 * i / 11) * 0.88 + 0.02)), (0, 0.15, 1), 0.11, 0.02) for i in range(12)], C(P["mane_core"]))
        if P.get("armor"):   # krční pláty (krinet)
            for i in range(5):
                t = 0.1 + i * 0.18
                c = N.lerp(W0, t)
                rz = 0.13 + (0.27 - 0.13) * t
                ellipsoid(bm, c + V((0, 0.02, rz * 0.8)), (0.11 * bw, 0.09, 0.05), C(metal), 12, 6, sm=True)
        # otěže: od udidla k rukám jezdce nad kohoutkem
        for s in (-1, 1):
            bit = HX(N + V((s * 0.078, -0.45, -0.29)))
            hand = arc(sp, -0.3, s * 0.35, 0.09, 0.07)
            tube(bm, [(bit, 0.009, 0.009), (W0 + V((s * 0.13, -0.52, 0.17)), 0.009, 0.009), (W0 + V((s * (0.17 * bw + 0.015), -0.2, 0.14)), 0.009, 0.009), (W0 + V((s * (0.17 * bw + 0.02), 0.02, 0.2)), 0.009, 0.009), (hand, 0.009, 0.009)], 4, C(leather), sm=True)

    def head(bm):
        dish = -0.025 if desert else 0.0
        hk = 0.93 if desert else 1.0
        HC = [(N + V((0, 0.04, 0.0)), 0.095, 0.11), (N + V((0, -0.1, -0.03)), 0.11 * hk, 0.13), (N + V((0, -0.28, -0.15 + dish)), 0.085 * hk, 0.1),
              (N + V((0, -0.42, -0.25)), 0.074 * hk, 0.08), (N + V((0, -0.5, -0.3)), 0.07 * hk, 0.068)]
        tube(bm, spline(HC, 3), 16, C(coat), sm=True)
        ellipsoid(bm, N + V((0, -0.51, -0.31)), (0.074 * hk, 0.06, 0.07), C(coat), 14, 8, sm=True)     # pysk
        for s in (-1, 1):
            ellipsoid(bm, N + V((s * 0.05, -0.1, -0.12)), (0.07, 0.1, 0.1), C(coat), 12, 8, sm=True)   # líce
        blz = (lambda c, n: P.get("blaze") and not P.get("armor") and abs(c.x) < 0.03 and n.y < -0.1 and n.z > -0.3 and c.y < N.y - 0.08 and c.y > N.y - 0.48)
        coat_shade(bm, P, belly=-0.6, blaze_zone=blz, dorsal=False)
        for f in bm.faces:   # tmavý pysk a nozdry
            c = f.calc_center_median()
            if c.y < N.y - 0.49 and c.z < N.z - 0.29:
                f.material_index = C(mix(P["coat"], 0.55))
        for s in (-1, 1):
            rot = L.rotz(s * 65)
            e = N + V((s * 0.098, -0.15, 0.0))
            ellipsoid(bm, e, (0.03, 0.022, 0.024), C("1A120E"), 10, 6, sm=True, rot=rot)
            ellipsoid(bm, e + V((s * 0.012, -0.012, 0.01)), (0.007, 0.006, 0.006), C("F4F0E8"), 6, 4, sm=True)
            tube(bm, [(e + V((-s * 0.02, 0.0, 0.02)), 0.02, 0.01), (e + V((s * 0.005, -0.01, 0.03)), 0.024, 0.01), (e + V((s * 0.02, -0.02, 0.02)), 0, 0)], 6, C(coat), sm=True)   # víčko
            ellipsoid(bm, N + V((s * 0.04, -0.555, -0.3)), (0.016, 0.012, 0.024), C("1A1410"), 8, 5, sm=True)   # nozdra
            e0 = N + V((s * 0.055, 0.02, 0.09))
            d = V((s * 0.18, 0.12, 1)).normalized()
            tube(bm, [(e0, 0.035, 0.026), (e0 + d * 0.08, 0.03, 0.02), (e0 + d * 0.15, 0, 0)], 8, C(coat), sm=True)   # ucho
            tube(bm, [(e0 + V((0, -0.012, 0.01)), 0.02, 0.01), (e0 + d * 0.11 + V((0, -0.012, 0)), 0, 0)], 6, C(mix(P["coat"], 0.6)), sm=True)
            # uzda: lícní řemen od týla k udidlu, udidlo
            tube(bm, [(N + V((s * 0.085, 0.03, 0.08)), 0.009, 0.009), (N + V((s * 0.105, -0.1, -0.02)), 0.009, 0.009), (N + V((s * 0.088, -0.3, -0.18)), 0.009, 0.009),
                      (N + V((s * 0.078, -0.45, -0.29)), 0.009, 0.009)], 4, C(leather), sm=True)
            ellipsoid(bm, N + V((s * 0.08, -0.45, -0.29)), (0.008, 0.022, 0.022), C(metal), 8, 5, sm=True)
        nb = N + V((0, -0.38, -0.23))
        tube(bm, [(nb + V((math.cos(a) * 0.088 * hk, 0, math.sin(a) * 0.09)), 0.01, 0.01) for a in [k * 2 * math.pi / 14 for k in range(15)]], 4, C(leather), sm=True)   # nánosník
        tube(bm, [(N + V((-0.085, -0.04, 0.09)), 0.01, 0.01), (N + V((0, -0.07, 0.115)), 0.01, 0.01), (N + V((0.085, -0.04, 0.09)), 0.01, 0.01)], 4, C(trim if P.get("tassels") else leather), sm=True)   # čelenka
        tube(bm, [(N + V((-0.085, 0.0, -0.06)), 0.01, 0.01), (N + V((0, 0.05, -0.14)), 0.01, 0.01), (N + V((0.085, 0.0, -0.06)), 0.01, 0.01)], 4, C(leather), sm=True)   # podhrdelník
        clumps(bm, [(N + V((0, 0.0, 0.11)), (0.1, -0.75, 0.25), 0.13 if not P.get("fjord") else 0.07, 0.05)], C(mane))   # ofina
        if P.get("tassels"):
            tube(bm, [(N + V((0, 0.05, -0.16)), 0.01, 0.01), (N + V((0, 0.05, -0.24)), 0.01, 0.01)], 4, C(trim), sm=True)
            ellipsoid(bm, N + V((0, 0.05, -0.27)), (0.025, 0.025, 0.04), C(trim), 8, 5, sm=True)
        if P.get("armor"):   # čelní plát: skořepina nad horní částí hlavy (o kus větší než hlava – nic neprosvítá), hřeben a chocholka
            before = set(bm.faces)
            shell = [(N + V((0, -0.02, 0.0)), 0.118, 0.135), (N + V((0, -0.12, -0.04)), 0.128, 0.148), (N + V((0, -0.28, -0.15)), 0.104, 0.12),
                     (N + V((0, -0.4, -0.235)), 0.092, 0.1)]
            tube(bm, spline(shell, 6), 36, C(metal), sm=True)
            new = [f for f in bm.faces if f not in before]
            cut = []
            for f in new:
                c = f.calc_center_median()
                ys = [q[0].y for q in shell]; zs = [q[0].z for q in shell]
                k = max(0, min(len(ys) - 2, sum(1 for y in ys[1:-1] if c.y < y)))
                t = (c.y - ys[k]) / (ys[k + 1] - ys[k])
                n = (c - V((N.x, c.y, zs[k] + (zs[k + 1] - zs[k]) * t))).normalized()   # směr od osy skořepiny
                if n.z < 0.2 or abs(n.x) > 0.7 or c.y > N.y + 0.0:
                    cut.append(f)
            bmesh.ops.delete(bm, geom=cut, context="FACES")
            ridge = [(N + V((0, -0.03, 0.145)), 0.012, 0.012), (N + V((0, -0.12, 0.118)), 0.012, 0.012), (N + V((0, -0.28, -0.022)), 0.011, 0.011), (N + V((0, -0.38, -0.13)), 0.01, 0.01)]
            tube(bm, ridge, 5, C(trim), sm=True)
            clumps(bm, [(N + V((0, 0.02, 0.15)), (0, 0.35, 1), 0.22, 0.05), (N + V((0, 0.04, 0.15)), (0, 0.7, 0.6), 0.2, 0.045)], C("A82222"))

    def tail(bm, T):
        up = 0.12 if desert else 0.0
        tube(bm, [(T, 0.06, 0.065), (T + V((0, 0.09, 0.0 + up)), 0.065, 0.06), (T + V((0, 0.16, -0.07 + up)), 0.055, 0.055), (T + V((0, 0.19, -0.14 + up)), 0, 0)], 10, C(coat), sm=True)
        items = []
        for k in range(9):
            x = (k % 3 - 1) * 0.03
            base = T + V((x, 0.1 + 0.03 * (k // 3), -0.02 + up - 0.03 * (k // 3)))
            ln = 0.7 if not P.get("fjord") else 0.6
            items.append((base, (x * 4, 0.35 if desert else 0.18, -1), ln - 0.08 * (k % 2), 0.075))
        clumps(bm, items, C(mane if not P.get("fjord") else mix(P["mane"], 0.85)))

    def leg_upper(bm, J, K, front, s):
        if front:
            pts = [(J + V((0, 0, 0.14)), 0.11 * lw, 0.16 * lw), (J, 0.1 * lw, 0.13 * lw), (J.lerp(K, 0.5), 0.075 * lw, 0.085 * lw), (K, 0.056 * lw, 0.062 * lw)]
        else:
            pts = [(J + V((0, -0.02, 0.12)), 0.13 * lw, 0.19 * lw), (J + V((0, 0.02, 0)), 0.12 * lw, 0.17 * lw), (J.lerp(K, 0.45) + V((0, 0.04, 0)), 0.085 * lw, 0.1 * lw), (K, 0.056 * lw, 0.064 * lw)]
        tube(bm, spline(pts, 3), 14, C(coat), sm=True, ref=V((0, -1, 0)))
        coat_shade(bm, P, belly=-0.7)

    def leg_lower(bm, K, front, s, i):
        pc = P.get("points", coat)
        sock = i in P.get("socks", ())
        sc = P.get("sock_col", "EFEAE0")
        F = V((K.x, K.y - (0.01 if front else 0.04), 0.17))
        Hf = V((K.x, F.y - 0.045, 0.075))
        ellipsoid(bm, K, (0.057 * lw, 0.063 * lw, 0.07 * lw), C(pc if front else coat), 14, 9, sm=True)
        tube(bm, spline([(K + V((0, 0, 0.03)), 0.056 * lw, 0.062 * lw), (K + V((0, 0, -0.04)), 0.048 * lw, 0.054 * lw), (K.lerp(F, 0.55), 0.042 * lw, 0.048 * lw), (F + V((0, 0, 0.02)), 0.045 * lw, 0.05 * lw)], 4), 14, C(pc), sm=True, ref=V((0, -1, 0)))
        ellipsoid(bm, F, (0.046 * lw, 0.051 * lw, 0.045 * lw), C(sc if sock else pc), 14, 8, sm=True)
        tube(bm, [(F + V((0, 0, 0.01)), 0.045 * lw, 0.049 * lw), (Hf + V((0, 0, 0.02)), 0.043 * lw, 0.047 * lw)], 14, C(sc if sock else pc), sm=True)
        if sock:
            tube(bm, [(F + V((0, 0, 0.07)), 0.045 * lw, 0.05 * lw), (F + V((0, 0, -0.01)), 0.047 * lw, 0.052 * lw)], 14, C(sc), sm=True)
        hoof = "5A5048" if sock else "2E2622"
        tube(bm, [(Hf + V((0, 0, 0.02)), 0.05 * lw, 0.055 * lw), (V((K.x, F.y - 0.075, 0.0)), 0.064 * lw, 0.074 * lw)], 12, C(hoof), sm=True)
        if P.get("feather"):   # rousy kolem spěnky
            items = []
            for k in range(8):
                a = k * math.pi / 4
                d = V((math.cos(a), math.sin(a), 0))
                items.append((F + d * 0.04 * lw + V((0, 0, 0.05)), (d.x * 0.45, d.y * 0.45, -1), 0.12 * lw, 0.035 * lw))
            clumps(bm, items, C(P["feather"]))

    part("Body", (0, 0, ZC), body)
    part("Neck", W0, neck)
    part("Head", N, head, post=HX)
    T = V((0, 0.74, ZC + 0.12))
    part("Tail", T, lambda bm: tail(bm, T))
    for i, (s, front) in enumerate([(-1, True), (1, True), (-1, False), (1, False)]):
        x = s * 0.17 * bw
        J = V((x, -0.48, 1.0)) if front else V((x, 0.5, 1.04))
        K = V((x, -0.46, 0.5)) if front else V((x, 0.62, 0.52))
        part("Leg%d" % i, J, lambda bm, J=J, K=K, front=front, s=s: leg_upper(bm, J, K, front, s))
        part("Shin%d" % i, K, lambda bm, K=K, front=front, s=s, i=i: leg_lower(bm, K, front, s, i))


def main():
    out = B.OUT_GAME if GAME else B.OUT_LOCAL
    os.makedirs(out, exist_ok=True)
    B.PREV = PREV
    L.SMOOTH[0] = True
    for key, P in VARIANTS.items():
        if ONLY and key not in ONLY:
            continue
        L.clear()
        L.PREVIEW["Fur"] = L.hexcol(P["coat"])
        build(P)
        L.assign(L.PARTS, B.build_materials())
        name = "horse_" + key.lower()
        L.export(os.path.join(out, name + ".fbx"))
        print("[Horses]", name, "verts=%d" % L.verts(), "parts=%d" % len(L.PARTS))
        if not NORENDER:
            B.render(name)


if __name__ == "__main__":
    main()
