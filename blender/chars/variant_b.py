"""Varianta B – „Stylizovaná“: zvětšené hlavy (~4,5 hlavy na výšku), velké výrazné oči, velké dlaně a boty,
zaoblené tvary jako z animáku. Muž: obrácený trojúhelník (mohutná hruď, úzké boky), hranatá čelist, husté obočí,
menší oči. Žena: přesýpací hodiny (úzký pas, široké boky, prsa), kulatá tvář, velké oči s řasami, ruměnec, menší ruce.

    blender -b -P Tools/blender/chars/variant_b.py -- [--only player_ninja_f] [--norender]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars_lib import *

SMOOTH[0] = True
FACE_K[0] = 1.25
NT, NL = 26, 14


def _stretch(co):
    # nohy prodloužit (0..0.76 -> 0..0.86), zbytek posunout o 0.1 nahoru: boky ~0.92, temeno ~1.95 jako originál
    z = co.z * (0.86 / 0.76) if co.z < 0.76 else co.z + 0.1
    # celé o 3 % větší: boky muže přesně ve výšce 0.95 jako u původních modelů (stejná délka nohou pro animace)
    return V((co.x, co.y, z)) * (0.95 / 0.92)


GLOBAL_POST[0] = _stretch
GOLD, LEATHER, DLEATHER, STEEL = "E8B84A", "6A4226", "3A2616", "B4B8C2"

# klouby (Z nahoru)
J = {
    False: dict(hip=0.82, leg=0.76, knee=0.4, ankle=0.1, sh=V((0.3, 0.0, 1.3)), neck=1.4, legx=0.1),
    True: dict(hip=0.82, leg=0.77, knee=0.41, ankle=0.1, sh=V((0.24, 0.0, 1.28)), neck=1.39, legx=0.108),
}


def body_table(fem):
    if not fem:
        pec = lambda a: {"pl": (0.6, 0.45, a), "pr": (-0.6, 0.45, a)}
        return Table([
            dict(z=0.7, w=0.15, df=0.11, db=0.12),
            dict(z=0.8, w=0.168, df=0.115, db=0.13),
            dict(z=0.9, w=0.165, df=0.112, db=0.12),
            dict(z=1.0, w=0.18, df=0.12, db=0.12),
            dict(z=1.1, w=0.205, df=0.13, db=0.125, b=pec(0.04)),
            dict(z=1.19, w=0.232, df=0.14, db=0.13, b=pec(0.1)),
            dict(z=1.27, w=0.245, df=0.135, db=0.13, b=pec(0.07)),
            dict(z=1.32, w=0.238, df=0.12, db=0.122),
            dict(z=1.355, w=0.205, df=0.1, db=0.108),
            dict(z=1.385, w=0.14, df=0.082, db=0.09),
            dict(z=1.41, w=0.07, df=0.06, db=0.065),
        ])
    bust = lambda a: {"bl": (0.5, 0.42, a), "br": (-0.5, 0.42, a)}
    hips = lambda a: {"hl": (math.pi / 2, 0.7, a), "hr": (-math.pi / 2, 0.7, a), "gl": (math.pi - 0.5, 0.45, a * 1.4), "gr": (math.pi + 0.5, 0.45, a * 1.4)}
    return Table([
        dict(z=0.7, w=0.16, df=0.11, db=0.13),
        dict(z=0.79, w=0.19, df=0.115, db=0.14, b=hips(0.06)),
        dict(z=0.87, w=0.185, df=0.11, db=0.13, b=hips(0.05)),
        dict(z=0.95, w=0.14, df=0.095, db=0.1),
        dict(z=1.02, w=0.125, df=0.09, db=0.09),
        dict(z=1.08, w=0.135, df=0.095, db=0.09, b=bust(0.08)),
        dict(z=1.14, w=0.148, df=0.1, db=0.092, b=bust(0.38)),
        dict(z=1.19, w=0.155, df=0.1, db=0.095, b=bust(0.42)),
        dict(z=1.24, w=0.16, df=0.095, db=0.096, b=bust(0.2)),
        dict(z=1.29, w=0.172, df=0.086, db=0.095),
        dict(z=1.33, w=0.15, df=0.078, db=0.084),
        dict(z=1.36, w=0.105, df=0.064, db=0.07),
        dict(z=1.385, w=0.055, df=0.05, db=0.055),
    ])


def head_table(fem):
    if not fem:
        return Table([
            dict(z=1.43, w=0.05, df=0.05, db=0.05, cy=0.01),
            dict(z=1.455, w=0.115, df=0.12, db=0.09, cy=-0.005, sq=1.35),
            dict(z=1.5, w=0.15, df=0.145, db=0.125, sq=1.25),
            dict(z=1.56, w=0.165, df=0.152, db=0.155, sq=1.1),
            dict(z=1.63, w=0.172, df=0.152, db=0.168),
            dict(z=1.7, w=0.168, df=0.145, db=0.165),
            dict(z=1.77, w=0.148, df=0.122, db=0.145),
            dict(z=1.82, w=0.1, df=0.08, db=0.1),
            dict(z=1.845, w=0.03, df=0.025, db=0.03),
        ])
    return Table([
        dict(z=1.44, w=0.035, df=0.035, db=0.04, cy=0.0),
        dict(z=1.46, w=0.085, df=0.11, db=0.08, cy=-0.008),
        dict(z=1.5, w=0.135, df=0.14, db=0.12),
        dict(z=1.56, w=0.158, df=0.148, db=0.152),
        dict(z=1.63, w=0.166, df=0.148, db=0.165),
        dict(z=1.7, w=0.162, df=0.142, db=0.162),
        dict(z=1.77, w=0.142, df=0.12, db=0.142),
        dict(z=1.82, w=0.094, df=0.078, db=0.095),
        dict(z=1.842, w=0.03, df=0.025, db=0.03),
    ])


def surf(T, z, a, off=0.0):
    w, df, db, cx, cy, b, sq = T(z)
    r = bump(a, b)
    s, c = math.sin(a), math.cos(a)
    e = 1.0 / sq
    sx = math.copysign(abs(s) ** e, s)
    cy_ = math.copysign(abs(c) ** e, c)
    return V((cx + sx * (w + off) * r, cy - cy_ * ((df if c > 0 else db) + off) * r, z))


def nrm(T, z, a):
    p = surf(T, z, a)
    q = surf(T, z, a, 0.01)
    return (q - p).normalized()


# ================================================================ obličej
def eyes(bm, H, fem, iris_hex, glow=False, real=False, masked=False):
    ez = 1.585 if fem else 1.59
    for s in (-1, 1):
        a = s * (0.4 if fem else 0.37)
        n = nrm(H, ez, a)
        p = surf(H, ez, a, -0.004)
        rot = rotz(math.degrees(math.atan2(n.x, -n.y)))
        rx, rz = (0.038, 0.05) if fem else (0.033, 0.034)
        if real:
            rx, rz = (0.035, 0.044) if fem else (0.031, 0.03)
        ellipsoid(bm, p, (rx, 0.014, rz), C("FAF6EE"), 14, 8, rot=rot)
        ip = p + n * 0.009
        irc = G(iris_hex) if glow else C(iris_hex)
        ellipsoid(bm, ip, (rx * 0.72, 0.008, rz * 0.78), irc, 14, 7, rot=rot)
        ellipsoid(bm, ip + n * 0.004 + V((0, 0, -0.002)), (rx * 0.38, 0.006, rz * 0.42), C("120E10") if not glow else G("FFFFFF"), 12, 6, rot=rot)
        if True:
            ellipsoid(bm, ip + n * 0.008 + V((s * rx * 0.25, 0, rz * 0.35)), (rx * 0.2, 0.004, rz * 0.2), C("FFFFFF"), 8, 5, rot=rot)
            ellipsoid(bm, ip + n * 0.008 + V((-s * rx * 0.25, 0, -rz * 0.3)), (rx * 0.1, 0.003, rz * 0.1), C("FFFFFF"), 6, 4, rot=rot)
        else:
            ellipsoid(bm, ip + n * 0.008 + V((s * rx * 0.2, 0, rz * 0.3)), (rx * 0.1, 0.003, rz * 0.12), C("FFFFFF"), 6, 4, rot=rot)
        # horní víčko / linka
        lid = []
        for k in range(7):
            t = (k / 6.0) * 2 - 1
            ang = a + t * (rx / 0.15) * 1.05
            z = ez + rz * (0.95 - 0.35 * t * t) + (0.006 * t * s if fem else 0)
            lid.append(surf(H, z, ang, 0.006))
        if fem:
            strand(bm, lid, 0.008, 0.006, C("1A1214"), n=5, taper=False)
            o = lid[-1] if s > 0 else lid[0]
            for k, (dx, dz) in enumerate(((0.02, 0.012), (0.024, 0.0)) if not real else ((0.018, 0.01),)):
                strand(bm, [o, o + V((s * dx * 0.5, -0.004, dz * 0.6 + 0.004)), o + V((s * dx, 0.0, dz + 0.002))], 0.007, 0.004, C("1A1214"), n=4)
            # ruměnec
            for zz in ((1.535,) if not real else ()):
                c = surf(H, zz, s * 0.62, -0.006)
                ellipsoid(bm, c, (0.026, 0.008, 0.014), C("F08A8A"), 10, 5, rot=rot)
        else:
            strand(bm, lid, 0.006, 0.005, C("3A2418"), n=4, taper=False)
        # obočí
        bz = ez + rz + (0.026 if fem else 0.016)
        brow = []
        for k in range(5):
            t = k / 4.0
            ang = a + (t - 0.5) * (0.38 if fem else 0.42) * s
            if fem:
                z = bz + 0.012 * math.sin(t * math.pi)
            elif real:   # válečník: rázné obočí – u kořene nosu níž, ke spánkům stoupá
                z = bz - 0.006 + 0.016 * math.sin(t * math.pi * 0.62)
            else:
                z = bz + 0.006 - 0.01 * t
            brow.append(surf(H, z, ang, 0.004))
        if s < 0:
            brow.reverse()
        strand(bm, brow if s > 0 else brow, 0.007 if fem else (0.014 if real else 0.016), 0.005 if fem else 0.008, C("3A2418") if fem else C("1E140E"), n=5, taper=fem)
    # nos, ústa (pod maskou se nekreslí – tvar nosu dělá hrbol masky)
    nz = 1.535
    if not masked:
        tip = surf(H, nz, 0, 0.012 if not fem else 0.008)
        ellipsoid(bm, tip, (0.016 if not fem else 0.011, 0.012, 0.012 if not fem else 0.009), C("E0A888") if not fem else C("F0B898"), 10, 6)
    mz = 1.49 if not fem else 1.492
    if masked:
        pass
    elif fem:
        m = surf(H, mz, 0, 0.0)
        strand(bm, [m + V((-0.022, 0.004, 0.006)), m + V((-0.01, -0.002, -0.001)), m + V((0.0, -0.002, -0.002)), m + V((0.01, -0.002, -0.001)), m + V((0.022, 0.004, 0.006))],
               0.007, 0.004, C("C2404A"), n=4, taper=False)
    elif real:   # válečník: sebevědomý pousmát koutkem, jizva přes tvář
        m = surf(H, mz, 0, 0.0)
        strand(bm, [m + V((-0.03, 0.006, 0.002)), m + V((-0.012, -0.002, -0.002)), m + V((0.01, -0.002, 0.0)), m + V((0.03, 0.006, 0.011))], 0.006, 0.004, C("6A3A2A"), n=4, taper=False)
        strand(bm, [surf(H, 1.555, -0.62, 0.003), surf(H, 1.535, -0.7, 0.004), surf(H, 1.515, -0.76, 0.003)], 0.006, 0.003, C("C47A68"), n=4, taper=False)
    else:
        m = surf(H, mz, 0, 0.0)
        strand(bm, [m + V((-0.03, 0.006, 0.0)), m + V((0, -0.002, -0.002)), m + V((0.03, 0.006, 0.0))], 0.006, 0.004, C("6A3A2A"), n=4, taper=False)
    # uši
    for s in (-1, 1):
        p = surf(H, 1.57, s * math.pi / 2, -0.01)
        ellipsoid(bm, p + V((0, 0.01, 0)), (0.02, 0.035 if not fem else 0.03, 0.045 if not fem else 0.04), C("E0A888") if not fem else C("F0B898"), 10, 6, rot=rotz(-15 * s))


# ================================================================ maska (ninja)
MASK = [int(os.environ.get("NINJA_MASK", "1"))]   # vybraná: 1 (černá látková)


def mask(bm, H, fem, top, off, mat):
    """Uzavřená skořepina dolní půlky obličeje: zespodu pod bradou až po `top`, s hrbolem pro nos.
    Styl MASK: 1 = látková maska, 2 = šátek se cípem na hruď a uzlem vzadu, 3 = kovová maska (mempo)."""
    style = MASK[0]
    z0 = H.rows[0]["z"]
    zs = [z0 - 0.02, z0, z0 + 0.02, 1.47, 1.49, 1.51, 1.525, 1.54, top]
    rows = []
    for z in zs:
        # spodek pod bradou držet dost široký, ať jím neprojde krk
        w, df, db, cx, cy, b, sq = H(max(z, z0 + 0.03))
        k = 0.8 if z < z0 else (0.92 if z < z0 + 0.03 else 1.0)
        amp = 0.2 * math.exp(-((z - 1.535) / 0.024) ** 2)
        rows.append(dict(z=z, w=(w + off) * k, df=(df + off) * k, db=(db + off) * k, cx=cx, cy=cy, sq=max(sq, 1.15) if style == 3 else sq,
                         b={"nos": (0.0, 0.2, amp)} if amp > 0.01 else {}))
    MT = Table(rows)
    mmat = {1: mat, 2: C("C02A2A"), 3: C("4A4E58")}[style]
    MT.loft(bm, zs, 28, mmat, cap0=True, cap1=True)
    if style == 2:   # cíp šátku vpředu přes hruď + uzel s konci vzadu
        c = surf(MT, z0 + 0.01, 0, 0.0)
        tube(bm, [(c + V((0, 0.0, 0.02)), 0.09 if not fem else 0.075, 0.012), (c + V((0, -0.03, -0.06)), 0.06, 0.01), (c + V((0, -0.035, -0.13)), 0, 0)], 6, mmat, ref=V((0, -1, 0)))
        kn = surf(MT, 1.5, math.pi, 0.01)
        ellipsoid(bm, kn, (0.03, 0.022, 0.025), mmat, 10, 6)
        for k in (-1, 1):
            lock(bm, kn, kn + V((k * 0.03, 0.03, -0.03)), kn + V((k * 0.05, 0.06, -0.1)), kn + V((k * 0.06, 0.07, -0.18)), mmat, 0.035, 0.007)
    elif style == 3:   # mempo: hřbet nosu, průduchy na tvářích, červené šňůrky k uším
        strand(bm, [surf(MT, z, 0, 0.004) for z in (1.548, 1.53, 1.5, 1.47, 1.445)], 0.01, 0.008, C("6A6E78"), n=5, taper=False)
        for sd in (-1, 1):
            for k in range(3):
                zz = 1.5 - k * 0.018
                strand(bm, [surf(MT, zz, sd * a, 0.003) for a in (0.45, 0.62, 0.78)], 0.006, 0.004, C("16161C"), n=4, taper=False)
            strand(bm, [surf(MT, top - 0.01, sd * 1.2, 0.004), surf(H, 1.57, sd * 1.45, 0.01)], 0.008, 0.006, C("C02A2A"), n=4, taper=False)


# ================================================================ vlasy
# Návrh (zatím jen náhledy, chars/walk_demo.py): kulové klouby v kyčli a koleni, roucho šamana rozdělené na přední a zadní díl
OPT = {"hipball": False, "robe_split": False}
HX = 0.0   # o kolik se oddálí šosy a sukně od plnějších stehen (nastaví build podle OPT)
MHAIR = [int(os.environ.get("MHAIR", "3"))]   # účes sury (muž): vybrán 3
WHAIR = [int(os.environ.get("WHAIR", "5"))]   # účes válečníka (muž): jednoduché návrhy 1–3


def clump(bm, H, mat, z0, a0, z1, a1, w, out=0.03, off0=0.004, off1=0.02, push=None):
    """Oblý zúžený pramen po povrchu hlavy: kořen (z0, a0) -> špička (z1, a1), vyboulený o `out` od hlavy."""
    r = surf(H, z0, a0, off0)
    t = surf(H, max(z1, H.rows[0]["z"]), a1, off1) if push is None else push
    zm = (z0 + z1) * 0.5
    m1 = surf(H, min(z0, max(zm + 0.03, H.rows[0]["z"])), a0 + (a1 - a0) * 0.35, out + off0)
    m2 = surf(H, max(zm - 0.02, H.rows[0]["z"]), a0 + (a1 - a0) * 0.7, out * 0.8 + off1)
    path = bezier(r, m1, m2, t, 8)
    prof = [w * 0.8, w, w * 1.0, w * 0.92, w * 0.8, w * 0.62, w * 0.42, w * 0.22, 0.0]
    tube(bm, [(q, rr, rr * 0.55) if rr else (q, 0, 0) for q, rr in zip(path, prof)], 10, mat)


def sculpt_head(bm, H, skin, hair, style):
    """Hlava, ze které vlasy „vyrůstají“: jedna souvislá plocha, nad linií vlasů vystouplá a obarvená.
    style 4 = krátký hladký střih, 5 = o kus delší s měkkou ofinou a plnějším temenem."""
    z0, top = H.rows[0]["z"], H.rows[-1]["z"]
    NZ, NA = 46, 44
    zs = [z0 + (top - z0) * (i / (NZ - 1)) ** 0.85 for i in range(NZ)]

    def line(a):   # výška linie vlasů podle úhlu (0 = čelo, pi = zátylek)
        c = (1 - math.cos(a)) / 2
        h = 1.716 - 0.15 * c ** 1.1
        if style == 5:
            h -= 0.022 * math.exp(-(a / 0.55) ** 2) - 0.004 * math.exp(-((abs(a) - 0.75) / 0.2) ** 2)
        return h

    def hair_t(z, a, f):   # tloušťka vlasů: u linie tenká hrana, nahoru plnější
        t = 0.01 + (0.012 if style == 4 else 0.02) * min(1.0, f * 1.6)
        if style == 5:
            t += 0.014 * math.exp(-((z - 1.79) / 0.05) ** 2) * math.exp(-(a / 0.9) ** 2)
        return t * (1 - 0.5 * f ** 3)

    def thick(z, a):
        d = z - line(a)
        w = min(1.0, max(0.0, d / 0.014))
        w = w * w * (3 - 2 * w)
        t = 0.012 + (0.012 if style == 4 else 0.02) * min(1.0, max(0.0, (z - 1.7) / 0.1))
        if style == 5:
            t += 0.012 * math.exp(-((z - 1.79) / 0.05) ** 2) * math.exp(-(a / 0.9) ** 2)
        return w, w * t

    # každý sloupec má vlastní řady: kůže od krku po linii vlasů, pak vlasy až k temeni -> hladká, ostrá linie
    N1, N2 = 22, 18
    cols_s, cols_h = [], []
    for i in range(NA):
        a = 2 * math.pi * i / NA
        L = line(a)
        cs = [surf(H, z0 + (L - z0) * (k / (N1 - 1)), a, 0.0) for k in range(N1)]
        ch = []
        for k in range(N2):
            f = k / (N2 - 1)
            z = L + (top - 0.002 - L) * (1 - (1 - f) ** 1.5)
            ch.append(surf(H, z, a, thick(z, a)[1] * 0 + hair_t(z, a, f)))
        cols_s.append(cs)
        cols_h.append(ch)
    rings_s = [[cols_s[i][k] for i in range(NA)] for k in range(N1)]
    rings_h = [[cols_h[i][k] for i in range(NA)] for k in range(N2)]
    loft(bm, rings_s, skin, cap0=True, cap1=False)
    lip = [[cols_s[i][-1] for i in range(NA)], rings_h[0]]
    loft(bm, lip, hair, cap0=False, cap1=False)
    capz = max(p.z for p in rings_h[-1])
    tip = V((sum(p.x for p in rings_h[-1]) / NA, sum(p.y for p in rings_h[-1]) / NA, capz + 0.004))
    loft(bm, rings_h + [[tip]], hair, cap0=False)


def male_hair(bm, H, mat, kind):
    """Mužské účesy (válečník = kind 'w', sura = kind 's'). Nižší linie vlasů, ofina a prameny rámují tvář."""
    st = MHAIR[0]
    if kind == "w":
        wt = WHAIR[0]
        if wt >= 4:
            return
        if wt == 1:      # čistý krátký střih: hladká čepice vlasů s nízkou linií, jemně zvlněný okraj u čela
            scalp(bm, H, mat, 1.7, 1.55, off=0.012, th=0.024)
            for k in range(5):
                a = -0.6 + k * 0.3
                clump(bm, H, mat, 1.78, a, 1.69, a, 0.05, out=0.012, off0=0.02, off1=0.022)
        elif wt == 2:    # krátké strany, nahoře vlna sčesaná na stranu (jeden široký pramen)
            scalp(bm, H, mat, 1.7, 1.55, off=0.01, th=0.018)
            for k in range(3):
                a = -0.45 + k * 0.32
                clump(bm, H, mat, 1.84, a + 0.5, 1.72, a - 0.25, 0.06, out=0.03, off0=0.016, off1=0.026)
        else:            # vojenský střih nakrátko: tenká vrstva vlasů, nahoře o kousek delší
            scalp(bm, H, mat, 1.71, 1.56, off=0.004, th=0.01)
            w, df, db, cx, cy, b, sq = H(1.8)
            ellipsoid(bm, (cx, cy + (db - df) * 0.3, 1.8), (w + 0.006, (df + db) * 0.5 + 0.004, 0.05), mat, 20, 9)
        return
    if False:
        if st == 1:      # krátký rozcuch s ofinou do čela
            scalp(bm, H, mat, 1.7, 1.54, off=0.012, th=0.022)
            for k in range(9):
                a = -0.95 + k * 0.2375
                clump(bm, H, mat, 1.83, a * 0.4, 1.675 - 0.012 * (k % 2), a + 0.12, 0.034, out=0.035)
            for sd in (-1, 1):
                clump(bm, H, mat, 1.76, sd * 1.15, 1.6, sd * 1.3, 0.03, out=0.02)
                clump(bm, H, mat, 1.78, sd * 1.7, 1.56, sd * 1.9, 0.034, out=0.025)
        elif st == 2:    # delší vlasy s pěšinkou uprostřed, ofina rozdělená do stran, k ramenům
            scalp(bm, H, mat, 1.71, 1.5, off=0.012, th=0.022)
            for sd in (-1, 1):
                for k in range(4):
                    a = sd * (0.08 + k * 0.22)
                    clump(bm, H, mat, 1.84, sd * 0.05, 1.66 - k * 0.03, a + sd * 0.35, 0.036, out=0.04)
                for k in range(3):
                    a = sd * (1.4 + k * 0.4)
                    clump(bm, H, mat, 1.74, a, 1.44, a + sd * 0.1, 0.045, out=0.03, off1=0.04)
            for k in range(3):
                a = math.pi + (k - 1) * 0.4
                clump(bm, H, mat, 1.72, a, 1.42, a, 0.05, out=0.03, off1=0.05)
        else:            # sčesané dozadu do krátkého culíku, dva prameny do čela
            scalp(bm, H, mat, 1.71, 1.55, off=0.012, th=0.02)
            for k in range(6):
                a = -0.7 + k * 0.28
                clump(bm, H, mat, 1.7, a, 1.83, a * 0.3, 0.03, out=0.02, off0=0.012, off1=0.016)
            k0 = surf(H, 1.74, math.pi, 0.02)
            tube(bm, [(k0, 0.035, 0.035), (k0 + V((0, 0.025, 0.0)), 0.035, 0.035)], 12, C("3A2616"))
            path = bezier(k0 + V((0, 0.02, 0.0)), k0 + V((0, 0.07, -0.02)), k0 + V((0, 0.09, -0.1)), k0 + V((0, 0.07, -0.2)), 8)
            prof = [0.04, 0.05, 0.052, 0.05, 0.045, 0.036, 0.025, 0.012, 0.0]
            tube(bm, [(q, rr, rr * 0.8) if rr else (q, 0, 0) for q, rr in zip(path, prof)], 12, mat)
            for sd in (-1, 1):
                clump(bm, H, mat, 1.79, sd * 0.25, 1.62, sd * 0.55, 0.022, out=0.04, off1=0.03)
                clump(bm, H, mat, 1.74, sd * 1.2, 1.6, sd * 1.3, 0.026, out=0.015)
    else:
        if st == 1:      # dlouhé sčesané dozadu, dva dlouhé prameny kolem tváře
            scalp(bm, H, mat, 1.71, 1.5, off=0.012, th=0.022)
            for k in range(7):
                a = -0.8 + k * 0.267
                clump(bm, H, mat, 1.7, a, 1.84, a * 0.3, 0.032, out=0.02, off0=0.012, off1=0.016)
            for k in range(7):
                a = math.pi + (k - 3) * 0.32
                clump(bm, H, mat, 1.74, a, 1.4, a, 0.05, out=0.04, off1=0.05)
            for sd in (-1, 1):
                clump(bm, H, mat, 1.8, sd * 0.3, 1.47, sd * 0.85, 0.028, out=0.05, off1=0.04)
        elif st == 2:    # rozcuchaná ofina přes čelo, hroty dolů
            scalp(bm, H, mat, 1.7, 1.52, off=0.012, th=0.022)
            for k in range(8):
                a = -0.9 + k * 0.257
                clump(bm, H, mat, 1.84, a * 0.5, 1.64 - 0.03 * (k % 3), a - 0.1 * (1 if k % 2 else -1), 0.036, out=0.045)
            for sd in (-1, 1):
                for k in range(3):
                    a = sd * (1.25 + k * 0.45)
                    clump(bm, H, mat, 1.78, a, 1.52 - 0.03 * k, a + sd * 0.15, 0.04, out=0.03, off1=0.035)
            clump(bm, H, mat, 1.76, math.pi, 1.5, math.pi, 0.05, out=0.03, off1=0.05)
        else:            # ofina na stranu přes oko, vzadu svázaný dlouhý cop
            scalp(bm, H, mat, 1.71, 1.52, off=0.012, th=0.022, part_a=0.4)
            for k in range(5):
                a = 0.45 - k * 0.2
                clump(bm, H, mat, 1.84, 0.4, 1.6 - 0.02 * k, a - 0.45, 0.036, out=0.05, off1=0.03)
            for sd in (-1, 1):
                clump(bm, H, mat, 1.76, sd * 1.25, 1.56, sd * 1.35, 0.03, out=0.02)
            tie = surf(H, 1.6, math.pi, 0.05)
            ellipsoid(bm, V((0, 0.12, 1.64)), (0.12, 0.07, 0.1), mat, 16, 9)
            tube(bm, [(tie + V((0, 0, 0.02)), 0.04, 0.034), (tie + V((0, 0, -0.012)), 0.04, 0.034)], 12, C("6A2090"))
            path = bezier(tie + V((0, 0, 0.0)), tie + V((0, 0.05, -0.1)), tie + V((0, 0.05, -0.3)), tie + V((0, 0.02, -0.5)), 10)
            prof = [0.05, 0.065, 0.075, 0.078, 0.074, 0.066, 0.055, 0.042, 0.028, 0.013, 0.0]
            tube(bm, [(q, rr, rr * 0.75) if rr else (q, 0, 0) for q, rr in zip(path, prof)], 14, mat)


def scalp(bm, H, mat, front_z, nape_z, off=0.012, th=0.018, part_a=0.0):
    top = H.rows[-1]["z"]
    zs = [nape_z + (top - 0.01 - nape_z) * (i / 10) for i in range(11)]

    def a0(z):
        if z >= front_z:
            return part_a
        f = min(1.0, (front_z - z) / max(0.01, front_z - nape_z))
        return math.pi * (0.33 + 0.5 * f ** 0.8)
    surface_panel(bm, H, zs, a0, lambda z: 2 * math.pi - a0(z) + 2 * part_a, off, th, mat, n=30)
    w, df, db, cx, cy, b, sq = H(top - 0.03)
    ellipsoid(bm, (cx, cy + (db - df) * 0.4, top - 0.03), (w + off + th * 0.5, (df + db) * 0.5 + off + th * 0.5, 0.05), mat, 18, 7)


def lock(bm, root, c1, c2, tip, mat, w, t=None):
    pts = bezier(root, c1, c2, tip, 8)
    strand(bm, pts, w, t if t else w * 0.6, mat, n=8)


def bangs(bm, H, mat, n, z_top, z_tip, spread, w, sweep=0.0, off=0.02):
    for i in range(n):
        a = -spread + 2 * spread * i / max(1, n - 1)
        r = surf(H, z_top, a, off)
        tz = z_tip - (0.025 if i % 2 else 0.0)
        tip = surf(H, tz, a + sweep, off + 0.012)
        lock(bm, r, r + V((0, -0.05, 0.01)), tip + V((0, -0.03, 0.06)), tip, mat, w)


def braid(bm, pts, r, mat, tie):
    """Cop: řada překrývajících se oválků podél cesty, na konci gumička a střapec."""
    path = bezier(*pts, 10)
    for i, p in enumerate(path[:-1]):
        q = path[i + 1]
        d = (q - p)
        rr = r * (1 - 0.35 * i / len(path))
        ellipsoid(bm, p.lerp(q, 0.5) + V(((-1) ** i * rr * 0.25, 0, 0)), (rr, rr * 0.85, d.length * 0.75), mat, 10, 6,
                  rot=Matrix.Rotation(math.atan2(d.x, -d.z) if abs(d.z) > 1e-4 else 0, 3, "Y"))
    e = path[-1]
    tube(bm, [(e + V((0, 0, 0.012)), r * 0.6, r * 0.6), (e - V((0, 0, 0.01)), r * 0.6, r * 0.6)], 10, C(tie))
    tube(bm, [(e - V((0, 0, 0.008)), r * 0.55, r * 0.55), (e - V((0, 0, 0.05)), r * 0.75, r * 0.7), (e - V((0, 0, 0.09)), 0, 0)], 10, mat)


# ================================================================ končetiny
def limbs(fem, sleeve, fore_mat, hand, pants, boot, extras):
    j = J[fem]
    k = 0.85 if fem else 1.0
    for side, s in (("L", -1), ("R", 1)):
        S = V((s * j["sh"].x, 0, j["sh"].z))
        d = V((s * math.sin(math.radians(9)), 0, -math.cos(math.radians(9))))
        # v0.22.0: ramena dál od hrudi a paže o kus delší – ruce se při dovednostech vejdou kolem těla (jako původní postavy)
        E = S + d * 0.245
        W = E + d * 0.2

        def upper(bm, S=S, E=E, d=d, s=s):
            ellipsoid(bm, S + V((-s * 0.02, 0, -0.005)), (0.085 * k, 0.076 * k, 0.085 * k), sleeve, 16, 10)
            tube(bm, [(S, 0.07 * k, 0.072 * k), (S + d * 0.1, 0.066 * k, 0.068 * k, [(math.pi / 2, 0.8, 0.0 if fem else 0.1)]), (E, 0.052 * k, 0.054 * k),
                      (E + d * 0.04, 0.045 * k, 0.046 * k)], NL, sleeve)
            if "upper" in extras:
                extras["upper"](bm, S, E, d, s)
        part("Arm" + side, S, upper)

        def fore(bm, S=S, E=E, W=W, d=d, s=s):
            tube(bm, [(E - d * 0.04, 0.046 * k, 0.047 * k), (E + d * 0.04, 0.054 * k, 0.054 * k), (E + d * 0.11, 0.05 * k, 0.05 * k), (W, 0.04 * k, 0.038 * k)], NL, fore_mat)
            # velká dlaň (palčák) + palec
            hk = 0.85 if fem else 1.0
            hc = W + d * 0.06 * hk
            ellipsoid(bm, hc, (0.04 * hk, 0.055 * hk, 0.065 * hk), hand, 12, 8)
            for f in range(3):   # náznak prstů
                ellipsoid(bm, hc + d * 0.035 * hk + V((-s * 0.02 * hk, (-0.028 + f * 0.028) * hk, 0)), (0.026 * hk, 0.02 * hk, 0.03 * hk), hand, 8, 5)
            t0 = hc + V((-s * 0.02, -0.045, 0.02)) * hk
            tube(bm, [(t0, 0.017 * hk, 0.017 * hk), (t0 + V((-s * 0.012, -0.022, -0.02)) * hk, 0.016 * hk, 0.016 * hk), (t0 + V((-s * 0.012, -0.03, -0.045)) * hk, 0, 0)], 8, hand)
            if "fore" in extras:
                extras["fore"](bm, E, W, d, s)
        part("Fore" + side, E, fore)
        marker("Hand" + side, W + d * 0.06 * (0.85 if fem else 1.0))   # střed dlaně = úchop zbraně

        P = V((s * j["legx"], 0, j["leg"]))
        K = V((s * (j["legx"] - 0.005), -0.005, j["knee"]))
        A = V((s * (j["legx"] - 0.008), 0.0, j["ankle"]))

        def thigh(bm, P=P, K=K, s=s):
            if fem:
                rs = [(P + V((0, 0, 0.07)), 0.105, 0.11), (P, 0.108, 0.112, [(math.pi / 2 * s, 0.9, 0.08)]), (P.lerp(K, 0.5), 0.09, 0.092), (K, 0.065, 0.066), (K - V((0, 0, 0.04)), 0.055, 0.056)]
            else:
                rs = [(P + V((0, 0, 0.07)), 0.1, 0.105), (P, 0.1, 0.105), (P.lerp(K, 0.5), 0.088, 0.092), (K, 0.07, 0.072), (K - V((0, 0, 0.04)), 0.06, 0.062)]
            if OPT["hipball"]:   # tvarované stehno: plný vršek s hýždí vzadu, zúžení ke kolenu
                f = 1.06 if fem else 1.0
                rs = [(P + V((-s * 0.006, 0.008, 0.07)), 0.112 * f, 0.122 * f), (P + V((-s * 0.004, 0.012, 0.0)), 0.115 * f, 0.126 * f, [(math.pi, 0.9, 0.1), (math.pi / 2 * s, 0.9, 0.05)]),
                      (P.lerp(K, 0.3), 0.1 * f, 0.104 * f), (P.lerp(K, 0.65), 0.084 * f, 0.088 * f), (K, 0.068, 0.07), (K - V((0, 0, 0.04)), 0.06, 0.062)]
            tube(bm, rs, NL, pants)
            if OPT["hipball"]:   # koule se středem v kloubu – při otočení stehna nevznikne schod ani mezera
                ellipsoid(bm, P + V((-s * 0.004, 0.004, 0.012)), (0.108 if fem else 0.103, 0.112 if fem else 0.106, 0.112 if fem else 0.106), pants, 18, 12)
            if "thigh" in extras:
                extras["thigh"](bm, P, K, s)
        part("Leg" + side, P, thigh)

        def shin(bm, K=K, A=A, s=s):
            tube(bm, [(K + V((0, 0, 0.04)), 0.062, 0.064), (K, 0.068, 0.07), (K.lerp(A, 0.35), 0.064, 0.072, [(math.pi, 0.8, 0.12)]), (A + V((0, 0, 0.06)), 0.05, 0.052)], NL, pants)
            if OPT["hipball"]:   # koleno jako koule – ohyb bez zubu mezi stehnem a holení
                ellipsoid(bm, K + V((0, -0.004, 0.0)), (0.066 if fem else 0.07, 0.068 if fem else 0.072, 0.066 if fem else 0.07), pants, 16, 10)
            bk = 0.9 if fem else 1.0
            # velká kulatá bota
            tube(bm, [(A + V((0, 0, 0.14 if not fem else 0.18)), 0.066 * bk, 0.07 * bk), (A + V((0, 0, 0.04)), 0.064 * bk, 0.068 * bk), (A + V((0, 0, -0.04)), 0.07 * bk, 0.075 * bk)], NL, boot)
            ellipsoid(bm, V((A.x, A.y - 0.06 * bk, 0.055)), (0.072 * bk, 0.12 * bk, 0.06), boot, 14, 8)
            tube(bm, [(V((A.x, A.y + 0.06, 0.012)), 0.07 * bk, 0.012), (V((A.x, A.y - 0.17 * bk, 0.012)), 0.06 * bk, 0.012)], 10, C("2A1E18"), ref=V((0, 0, 1)))
            tube(bm, [(A + V((0, 0, 0.13 if not fem else 0.17)), 0.072 * bk, 0.076 * bk), (A + V((0, 0, 0.155 if not fem else 0.195)), 0.072 * bk, 0.076 * bk)], NL,
                 C("2A1E18") if "cuff" not in extras else extras["cuff"])
            if "shin" in extras:
                extras["shin"](bm, K, A, s)
        part("Shin" + side, K, shin)


# ================================================================ stavba postavy
def build(cls, fem):
    global HX
    HX = 0.035 if OPT["hipball"] else 0.0
    j = J[fem]
    B = body_table(fem)
    H = head_table(fem)
    skin = C("F0B898" if fem else "E0A888")
    armor, armd = M("Armor"), M("ArmorDark")
    hair = C({("warrior", 0): "6A3A1E", ("warrior", 1): "E8C060", ("shaman", 0): "2A2A30", ("shaman", 1): "1E1A2A",
              ("ninja", 0): "1A1A22", ("ninja", 1): "2A2238", ("cromer", 0): "D8D8E0", ("cromer", 1): "B8A8D8"}[(cls, int(fem))])
    iris = {"warrior": "3A7AC8", "shaman": "8A5A2A", "ninja": "4A4A5A", "cromer": "D040FF"}[cls]
    zs = [0.7, 0.76, 0.82, 0.88, 0.94, 1.0, 1.06, 1.12, 1.17, 1.22, 1.27, 1.31, 1.35, 1.38]
    ex = {}

    def neck(bm):
        tube(bm, [(V((0, 0.01, 1.33)), 0.068 if not fem else 0.05, 0.065 if not fem else 0.05), (V((0, 0.01, 1.46)), 0.062 if not fem else 0.046, 0.06 if not fem else 0.046)], NL, skin)

    # ------------------------------------------------------------ trup
    def torso(bm):
        neck(bm)
        if cls == "warrior":
            B.loft(bm, zs[:5], NT, C("4A3A2E"))
            CT = Table([dict(r, b={k: (a, w + (0.25 if k[0] == "b" else 0.1), amp * 0.85) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in B.rows])
            CT.loft(bm, [z for z in zs if z >= 0.94] + [1.39], NT, armor, off=0.028)
            # znak na hrudi
            c = surf(CT, 1.2 if not fem else 1.27, 0, 0.034 + (0.0 if not fem else 0.0))
            tube(bm, [(c + V((0, 0.006, 0)), 0.045, 0.045), (c + V((0, -0.004, 0)), 0.045, 0.045), (c + V((0, -0.008, 0)), 0.034, 0.034)], 16, C(GOLD), ref=V((0, -1, 0)))
            tube(bm, [(c + V((0, -0.008, 0)), 0.02, 0.02), (c + V((0, -0.014, 0)), 0.0, 0.0)], 8, G("E84A3A"), ref=V((0, -1, 0)))
            # pás + přezka
            B.loft(bm, [0.88, 0.95], NT, C(LEATHER), off=0.04)
            box(bm, surf(B, 0.915, 0, 0.045), (0.07, 0.02, 0.06), C(GOLD))
            # tabard vpředu a vzadu (červené sukno se zlatým lemem)
            for ang in (0, math.pi):
                sk = Table([dict(z=0.9, w=0.19 + HX * 0.4 if not fem else 0.21, df=0.13 + HX * 0.4, db=0.14 + HX * 0.4), dict(z=0.5, w=0.24 + HX, df=0.17 + HX, db=0.18 + HX)])
                surface_panel(bm, sk, [0.9, 0.8, 0.7, 0.6, 0.52], ang - 0.42, ang + 0.42, 0.04, 0.01, C("9A2A22"), n=6, edge=C(GOLD))
            if fem:   # plátová sukně kolem boků (krátká, rozevřená)
                sk = Table([dict(z=0.9, w=0.205 + HX * 0.4, df=0.13 + HX * 0.4, db=0.15 + HX * 0.4), dict(z=0.66, w=0.27 + HX, df=0.2 + HX, db=0.22 + HX)])
                for k in range(8):
                    a0 = k * math.pi / 4 + 0.45
                    if abs(math.atan2(math.sin(a0 + 0.2), math.cos(a0 + 0.2))) < 0.6 or abs(math.atan2(math.sin(a0 + 0.2 - math.pi), math.cos(a0 + 0.2 - math.pi))) < 0.6:
                        continue
                    surface_panel(bm, sk, [0.9, 0.8, 0.7], a0, a0 + 0.42, 0.02, 0.01, armor, n=4, edge=C(GOLD))
            else:
                sk = Table([dict(z=0.9, w=0.19 + HX * 0.4, df=0.13 + HX * 0.4, db=0.14 + HX * 0.4), dict(z=0.64, w=0.24 + HX, df=0.17 + HX, db=0.18 + HX)])
                for a0 in (0.5, math.pi + 0.5 - 0.0):
                    pass
                for s in (-1, 1):
                    surface_panel(bm, sk, [0.9, 0.8, 0.68], s * 1.2 - 0.38, s * 1.2 + 0.38, 0.03, 0.012, armd, n=4, edge=C(GOLD))
        elif cls == "shaman":
            CT = Table([dict(r, b={k: (a, w + (0.3 if k[0] == "b" else 0.1), amp * 0.8) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in B.rows])
            CT.loft(bm, [z for z in zs if z >= 0.88] + [1.39], NT, armor, off=0.016)
            rob = Table([dict(z=0.92, w=0.19 if not fem else 0.205, df=0.125, db=0.14), dict(z=0.6, w=0.25, df=0.19, db=0.2), dict(z=0.05, w=0.33, df=0.26, db=0.28)])
            if OPT["robe_split"]:   # jen horní část roucha na trupu, spodek nesou díly RobeF / RobeB
                rob.loft(bm, [0.92, 0.8, 0.7], NT, armor, cap0=False, cap1=False)
                surface_panel(bm, rob, [0.9, 0.8, 0.7], -0.16, 0.16, 0.004, 0.006, C("F2E6C8"), n=3, edge=C(GOLD))
            else:
                rob.loft(bm, [0.92, 0.8, 0.65, 0.5, 0.35, 0.2, 0.06], NT, armor, cap0=False, cap1=False)
                rob.loft(bm, [0.11, 0.06], NT, C(GOLD), off=0.006, cap0=False, cap1=False)
                # předek roucha – zlatý pruh s ornamenty
                surface_panel(bm, rob, [0.9, 0.7, 0.5, 0.3, 0.1], -0.16, 0.16, 0.004, 0.006, C("F2E6C8"), n=3, edge=C(GOLD))
            for zz in ((0.75,) if OPT["robe_split"] else (0.75, 0.5, 0.25)):
                gem_c = surf(rob, zz, 0, 0.014)
                ellipsoid(bm, gem_c, (0.018, 0.008, 0.018), C(GOLD), 10, 5)
            # široká šerpa (obi) a mašle vzadu
            B.loft(bm, [0.9, 0.96, 1.02], NT, armd, off=0.036 if not fem else 0.034)
            bow = surf(B, 0.96, math.pi, 0.05)
            for s in (-1, 1):
                ellipsoid(bm, bow + V((s * 0.06, 0.01, 0)), (0.06, 0.025, 0.04), armd, 12, 6, rot=roty(s * 20))
                strand(bm, [bow, bow + V((s * 0.03, 0.02, -0.1)), bow + V((s * 0.05, 0.02, -0.24))], 0.04, 0.008, armd, n=4)
            ellipsoid(bm, bow, (0.03, 0.03, 0.03), C(GOLD), 10, 6)
            # vysoký límec
            tube(bm, [(V((0, 0.01, 1.35)), 0.11 if not fem else 0.1, 0.1 if not fem else 0.09), (V((0, 0.012, 1.42)), 0.1 if not fem else 0.09, 0.09 if not fem else 0.08)], NT, C(GOLD), cap0=False, cap1=False)
            # korále
            for i in range(14):
                a = -1.4 + 2.8 * i / 13
                p = surf(CT, 1.3 - 0.12 * math.cos(a * 1.1) ** 2 * (1 if not fem else 0.6), a, 0.03)
                ellipsoid(bm, p, (0.018, 0.018, 0.018), C("5A2A1A") if i != 7 else G("4AD0A0"), 10, 6)
        elif cls == "ninja":
            B.loft(bm, zs[:6], NT, armd)
            CT = Table([dict(r, b={k: (a, w + (0.22 if k[0] == "b" else 0.0), amp * 0.92) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in B.rows])
            CT.loft(bm, [z for z in zs if z >= 0.94] + [1.39], NT, armd, off=0.01)
            # zkřížený límec kabátku
            for s in (-1, 1):
                pts = [surf(CT, 1.37 - t * 0.38, s * (0.55 - 0.55 * t), 0.014) for t in [i / 8 for i in range(9)]]
                strand(bm, pts, 0.03, 0.01, armor, n=4, taper=False)
            # červená šerpa s uzlem a dlouhými konci
            B.loft(bm, [0.9, 0.95, 1.0], NT, C("C02A2A"), off=0.024)
            kn = surf(B, 0.95, 1.1, 0.04)
            ellipsoid(bm, kn, (0.035, 0.03, 0.035), C("C02A2A"), 10, 6)
            for k in range(2):
                lock(bm, kn, kn + V((0.03, -0.01, -0.06)), kn + V((0.04 + k * 0.02, 0.0, -0.16)), kn + V((0.03 + k * 0.03, 0.01, -0.28 + k * 0.05)), C("C02A2A"), 0.035, 0.008)
            # šála kolem krku s cípy vlajícími dozadu
            tube(bm, [(V((0, 0.012, 1.34)), 0.12 if not fem else 0.1, 0.11 if not fem else 0.095), (V((0, 0.012, 1.4)), 0.105 if not fem else 0.088, 0.1 if not fem else 0.085)], NT, C("C02A2A"))
            r0 = V((0.03, 0.1, 1.37))
            for k in range(2):
                lock(bm, r0 + V((k * 0.03, 0, 0)), r0 + V((0.03 + k * 0.02, 0.1, -0.03)), r0 + V((0.05 + k * 0.03, 0.2, -0.16)), r0 + V((0.06 + k * 0.05, 0.24, -0.36 - k * 0.06)),
                     C("C02A2A"), 0.06, 0.01)
            if fem:   # krátká sukénka přes legíny
                sk = Table([dict(z=0.9, w=0.205 + HX * 0.4, df=0.125 + HX * 0.4, db=0.15 + HX * 0.4), dict(z=0.7, w=0.25 + HX, df=0.18 + HX, db=0.2 + HX)])
                sk.loft(bm, [0.92, 0.82, 0.7], NT, armor, cap0=False, cap1=False)
            else:
                for s in (-1, 1):
                    sk = Table([dict(z=0.9, w=0.185 + HX * 0.4, df=0.125 + HX * 0.4, db=0.135 + HX * 0.4), dict(z=0.66, w=0.22 + HX, df=0.16 + HX, db=0.17 + HX)])
                    surface_panel(bm, sk, [0.9, 0.78, 0.66], s * math.pi / 2 - 0.5, s * math.pi / 2 + 0.5, 0.01, 0.01, armor, n=4)
        else:   # sura
            B.loft(bm, zs[:6], NT, C("2A2030"))
            CT = Table([dict(r, b={k: (a, w + (0.25 if k[0] == "b" else 0.1), amp * 0.9) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in B.rows])
            CT.loft(bm, [z for z in zs if z >= 0.94] + [1.39], NT, armor, off=0.02)
            # svítící runy na hrudi
            for s in (-1, 1):
                pts = [surf(CT, 1.0 + t * 0.3, s * (0.15 + 0.25 * t + 0.08 * math.sin(t * 9)), 0.032 if not fem else 0.034) for t in [i / 8 for i in range(9)]]
                strand(bm, pts, 0.01, 0.006, G("C040FF"), n=4, taper=False)
            # vysoký límec za hlavou (vějíř)
            for k in range(7):
                a = math.pi + (k - 3) * 0.32
                b0 = surf(CT, 1.34, a, 0.02)
                tip = b0 + V((math.sin(a) * 0.06, -math.cos(a) * 0.08 + 0.03, 0.2 - abs(k - 3) * 0.03))
                tube(bm, [(b0, 0.045, 0.012), (b0.lerp(tip, 0.5), 0.04, 0.01), (tip, 0, 0)], 6, armd, ref=V((0, 1, 0)))
            # plášť od ramen
            cape = Table([dict(z=1.36, w=0.24 if not fem else 0.2, df=0.12, db=0.14), dict(z=0.9, w=0.26, df=0.14, db=0.2), dict(z=0.3, w=0.3, df=0.16, db=0.28)])
            surface_panel(bm, cape, [1.36, 1.2, 1.0, 0.8, 0.6, 0.45, 0.32], 1.2, 2 * math.pi - 1.2, 0.02, 0.012, C("2A1420"), n=14, edge=G("8A20C0"))
            for k in range(5):   # zubatý okraj
                a = 1.2 + (2 * math.pi - 2.4) * (k + 0.5) / 5
                p = surf(cape, 0.32, a, 0.03)
                tube(bm, [(p + V((0, 0, 0.02)), 0.06, 0.012), (p + V((0, 0, -0.09)), 0, 0)], 4, C("2A1420"), ref=V((0, 0, 1)))
            # opasek s lebkou
            B.loft(bm, [0.88, 0.94], NT, C("1A1418"), off=0.03)
            sk = surf(B, 0.91, 0, 0.05)
            ellipsoid(bm, sk, (0.035, 0.03, 0.035), C("E8E0D0"), 12, 7)
            for s in (-1, 1):
                ellipsoid(bm, sk + V((s * 0.012, -0.026, 0.004)), (0.008, 0.004, 0.009), G("C040FF"), 8, 4)
            sk2 = Table([dict(z=0.9, w=0.19 + HX * 0.4 if not fem else 0.205, df=0.125 + HX * 0.4, db=0.14 + HX * 0.4), dict(z=0.62, w=0.23 + HX, df=0.16 + HX, db=0.18 + HX)])
            for s in (-1, 1):
                surface_panel(bm, sk2, [0.9, 0.78, 0.64], s * 0.3, s * 1.25 if s > 0 else -0.3, 0.012, 0.01, armd, n=5) if s > 0 else \
                    surface_panel(bm, sk2, [0.9, 0.78, 0.64], -1.25, -0.3, 0.012, 0.01, armd, n=5)

    part("Torso", (0, 0, j["hip"]), torso)
    if cls == "shaman" and OPT["robe_split"]:
        # spodek roucha: přední a zadní díl s kloubem v kyčlích. Ve hře by přední díl sledoval stehno, které je víc vpředu,
        # zadní to, které je víc vzadu; boky se překrývají, takže se při kroku jen pootevřou
        rob2 = Table([dict(z=0.92, w=0.19 if not fem else 0.205, df=0.125, db=0.14), dict(z=0.6, w=0.25, df=0.19, db=0.2), dict(z=0.05, w=0.33, df=0.26, db=0.28)])
        zs2 = [0.76, 0.65, 0.5, 0.35, 0.2, 0.06]

        def robe_f(bm):
            surface_panel(bm, rob2, zs2, -1.9, 1.9, 0.0, 0.014, armor, n=14, edge=C(GOLD))
            surface_panel(bm, rob2, [0.76, 0.6, 0.45, 0.3, 0.1], -0.16, 0.16, 0.016, 0.006, C("F2E6C8"), n=3, edge=C(GOLD))
            for zz in (0.5, 0.25):
                ellipsoid(bm, surf(rob2, zz, 0, 0.028), (0.018, 0.008, 0.018), C(GOLD), 10, 5)

        def robe_b(bm):
            surface_panel(bm, rob2, zs2, math.pi - 1.6, math.pi + 1.6, 0.008, 0.014, armor, n=14, edge=C(GOLD))
        part("RobeF", (0, 0, j["leg"]), robe_f)
        part("RobeB", (0, 0, j["leg"]), robe_b)

    # ------------------------------------------------------------ hlava
    def head(bm):
        H.loft(bm, [r["z"] for r in H.rows], 28, skin, tip=(0, 0.0, H.rows[-1]["z"] + 0.005))
        if cls == "warrior" and not fem and WHAIR[0] >= 4:
            bm.clear()
            sculpt_head(bm, H, skin, hair, WHAIR[0])
        eyes(bm, H, fem, iris, glow=(cls == "cromer"), real=(cls == "warrior"), masked=(cls == "ninja"))
        if cls == "warrior":
            if not fem:
                male_hair(bm, H, hair, "w")
            else:
                scalp(bm, H, hair, 1.72, 1.56)
                bangs(bm, H, hair, 6, 1.8, 1.67, 0.75, 0.05, sweep=0.3)
                for s in (-1, 1):   # dva copy
                    r = surf(H, 1.6, s * 1.9, 0.02)
                    braid(bm, [r, r + V((s * 0.04, 0.0, -0.1)), r + V((s * 0.04, -0.06, -0.25)), r + V((s * 0.02, -0.09, -0.42))], 0.038, hair, "9A2A22")
        elif cls == "shaman":
            if not fem:
                scalp(bm, H, hair, 1.72, 1.55)
                top = V((0, 0.03, 1.86))
                ellipsoid(bm, top, (0.055, 0.055, 0.05), hair, 12, 7)
                tube(bm, [(top + V((0, 0, -0.04)), 0.06, 0.06), (top + V((0, 0, -0.025)), 0.06, 0.06)], 12, C(GOLD))
                tube(bm, [(top + V((0, 0, 0.01)), 0.012, 0.012), (top + V((0, 0, 0.09)), 0.009, 0.009)], 6, C(GOLD))
                # dlouhá bradka s kroužkem
                c0 = surf(H, 1.45, 0, 0.0)
                lock(bm, c0 + V((0, 0.02, 0.02)), c0 + V((0, -0.02, -0.04)), c0 + V((0, -0.03, -0.1)), c0 + V((0, -0.02, -0.17)), hair, 0.045, 0.03)
                tube(bm, [(c0 + V((0, -0.026, -0.1)), 0.02, 0.02), (c0 + V((0, -0.026, -0.12)), 0.02, 0.02)], 10, C(GOLD))
                for s in (-1, 1):   # knír
                    m = surf(H, 1.505, s * 0.05, 0.01)
                    lock(bm, m, m + V((s * 0.04, -0.01, -0.005)), m + V((s * 0.07, -0.0, -0.03)), m + V((s * 0.08, 0.01, -0.08)), hair, 0.02, 0.012)
            else:
                scalp(bm, H, hair, 1.73, 1.52, part_a=0.25)
                bangs(bm, H, hair, 5, 1.8, 1.66, 0.6, 0.055, sweep=0.35)
                # vlasy sčesané do nízkého culíku: objem v zátylku, stuha, hladký dlouhý cop až do půli zad
                ellipsoid(bm, V((0, 0.13, 1.6)), (0.125, 0.07, 0.1), hair, 18, 10)
                tie = V((0, 0.2, 1.54))
                path = bezier(tie + V((0, -0.02, 0.03)), tie + V((0, 0.05, -0.1)), tie + V((0, 0.06, -0.32)), tie + V((0, 0.02, -0.56)), 12)
                prof = [0.06, 0.08, 0.095, 0.104, 0.106, 0.102, 0.094, 0.082, 0.068, 0.052, 0.034, 0.016, 0.0]
                tube(bm, [(p, r, r * 0.8) if r else (p, 0, 0) for p, r in zip(path, prof)], 18, hair)
                for k in (-1, 1):   # jemné prameny na povrchu copu
                    pts = [q + V((k * r * 0.55, r * 0.45, 0)) for q, r in zip(path[1:-2], prof[1:-2])]
                    strand(bm, pts, 0.022, 0.012, hair, n=6)
                tube(bm, [(tie + V((0, 0, 0.022)), 0.046, 0.036), (tie + V((0, 0.0, -0.012)), 0.05, 0.04)], 14, C("C02A2A"))
                bw = tie + V((0, 0.045, 0.005))
                for k in (-1, 1):   # mašle: dvě smyčky a dva cípy dolů
                    ellipsoid(bm, bw + V((k * 0.04, 0, 0.012)), (0.035, 0.014, 0.022), C("C02A2A"), 12, 6, rot=roty(k * 25))
                    strand(bm, [bw + V((k * 0.01, 0.004, -0.01)), bw + V((k * 0.025, 0.012, -0.08)), bw + V((k * 0.035, 0.016, -0.15))], 0.026, 0.006, C("C02A2A"), n=4)
                ellipsoid(bm, bw, (0.016, 0.014, 0.016), C(GOLD), 10, 6)
                for s in (-1, 1):   # prameny kolem tváře – oblé, zúžené
                    r = surf(H, 1.66, s * 1.3, 0.01)
                    pth = bezier(r, r + V((s * 0.025, -0.015, -0.1)), r + V((s * 0.03, -0.03, -0.2)), r + V((s * 0.02, -0.035, -0.3)), 8)
                    pr = [0.03, 0.034, 0.034, 0.032, 0.028, 0.022, 0.015, 0.008, 0.0]
                    tube(bm, [(q, rr, rr * 0.75) if rr else (q, 0, 0) for q, rr in zip(pth, pr)], 12, hair)
                # květiny ve vlasech
                for k, (a, z) in enumerate(((1.05, 1.76), (1.3, 1.7), (1.2, 1.64))):
                    c = surf(H, z, a, 0.035)
                    for p in range(5):
                        ang = p * 2 * math.pi / 5
                        ellipsoid(bm, c + V((0.0, math.cos(ang) * 0.016, math.sin(ang) * 0.016)) + V((0.006, 0, 0)), (0.008, 0.014, 0.014), C("F2A0C0") if k != 1 else C("FFFFFF"), 8, 5)
                    ellipsoid(bm, c + V((0.012, 0, 0)), (0.008, 0.008, 0.008), C(GOLD), 8, 5)
        elif cls == "ninja":
            if not fem:
                hood = C("24222C")   # černá látka (ne barva zbroje – ta se ve hře přebarvuje)
                # kukla celou hlavu, odkryté jen oči
                Hh = Table([dict(r, w=r["w"] + 0.014, df=r["df"] + 0.014, db=r["db"] + 0.014) for r in H.rows])
                mask(bm, H, fem, 1.556, 0.014, hood)
                w, df, db, cx, cy, b, sq = H(1.825)   # uzavřít temeno kukly
                ellipsoid(bm, (cx, cy + (db - df) * 0.5, 1.828), (w + 0.016, (df + db) * 0.5 + 0.016, 0.03), hood, 20, 8)
                surface_panel(bm, H, [1.66, 1.7, 1.74, 1.78, 1.82, 1.843], 0, 2 * math.pi, 0.014, 0.006, hood, n=28)
                surface_panel(bm, H, [1.555, 1.6, 1.66], 0.85, 2 * math.pi - 0.85, 0.014, 0.006, hood, n=24)
                surface_panel(bm, H, [1.655, 1.69], 0, 2 * math.pi, 0.022, 0.006, C("C02A2A"), n=28)
                kn = surf(H, 1.672, math.pi, 0.03)
                ellipsoid(bm, kn, (0.03, 0.02, 0.025), C("C02A2A"), 8, 5)
                for k in range(2):
                    lock(bm, kn, kn + V(((k - 0.5) * 0.06, 0.05, -0.02)), kn + V(((k - 0.5) * 0.12, 0.12, -0.08)), kn + V(((k - 0.5) * 0.16, 0.18, -0.15)), C("C02A2A"), 0.04, 0.008)
            else:
                scalp(bm, H, hair, 1.73, 1.5)
                bangs(bm, H, hair, 5, 1.8, 1.62, 0.55, 0.05, sweep=-0.3)
                k0 = surf(H, 1.8, math.pi, 0.02)
                tube(bm, [(k0, 0.04, 0.04), (k0 + V((0, 0.03, 0.02)), 0.04, 0.04)], 10, C("C02A2A"))
                path = bezier(k0 + V((0, 0.02, 0.02)), k0 + V((0, 0.14, 0.12)), k0 + V((0, 0.24, -0.1)), k0 + V((0, 0.2, -0.55)), 10)
                prof = [0.045, 0.07, 0.08, 0.08, 0.075, 0.068, 0.058, 0.046, 0.034, 0.02, 0.0]
                tube(bm, [(p, r, r * 0.8) if r else (p, 0, 0) for p, r in zip(path, prof)], 14, hair)
                # spodní polovina obličeje zakrytá šátkem
                mask(bm, H, fem, 1.55, 0.01, C("2A2238"))
        else:
            if not fem:
                male_hair(bm, H, hair, "s")
            else:
                scalp(bm, H, hair, 1.74, 1.5, part_a=-0.3)
                # dlouhá ofina přes jedno oko
                for k in range(4):
                    a = -0.1 + k * 0.17
                    r = surf(H, 1.8, a, 0.02)
                    tip = surf(H, 1.56 - k * 0.02, a + 0.25, 0.03)
                    lock(bm, r, r + V((0, -0.06, -0.02)), tip + V((0, -0.03, 0.08)), tip, hair, 0.065, 0.03)
                for k in range(11):
                    a = math.pi + (k - 5) * 0.27
                    r = surf(H, 1.64, a, 0.015)
                    n = nrm(H, 1.64, a)
                    lock(bm, r, r + n * 0.08 + V((0, 0, -0.1)), r + n * 0.12 + V((0, 0.02, -0.35)), r + n * 0.09 + V((0, 0.05, -0.55)), hair, 0.075, 0.03)
            # zahnuté rohy
            for s in (-1, 1):
                r = surf(H, 1.76, s * 0.75, 0.0)
                tube(bm, [(r, 0.03, 0.03), (r + V((s * 0.05, 0.03, 0.06)), 0.024, 0.024), (r + V((s * 0.07, 0.1, 0.1)), 0.016, 0.016), (r + V((s * 0.06, 0.16, 0.08)), 0, 0)], 10, C("2A1A2A"))
    part("Head", (0, 0, j["neck"]), head)
    # helma: okraj nad obočím (60 % výšky hlavy nad krkem), poloměr podle šířky lebky
    top = H.rows[-1]["z"]
    rim = j["neck"] + 0.6 * (top - j["neck"])
    wmax = max(r["w"] for r in H.rows)
    marker("HelmetBase", (0, 0, rim))
    marker("HelmetEdge", (0.2 * (2 * wmax) / 0.278, 0, rim))

    # ------------------------------------------------------------ končetiny
    if cls == "warrior":
        def upper(bm, S, E, d, s):
            kk = 1.0 if not fem else 0.85
            dome(bm, S + V((s * 0.005, 0, 0.03)), (0.125 * kk, 0.115 * kk, 0.075 * kk), armor, rot=roty(-s * 28), frac=0.42, th=0.012, flare=0.12, edge=C(GOLD))
            dome(bm, S + V((s * 0.03, 0, -0.03)), (0.115 * kk, 0.105 * kk, 0.06 * kk), armd, rot=roty(-s * 34), frac=0.3, th=0.01, flare=0.12, edge=C(GOLD))

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.05, 0.065, 0.064), (W - d * 0.01, 0.055, 0.052), (W + d * 0.015, 0.06, 0.058)], NL, armor)
            tube(bm, [(W - d * 0.005, 0.062, 0.06), (W + d * 0.012, 0.062, 0.06)], NL, C(GOLD))

        def shin(bm, K, A, s):
            dome(bm, K + V((0, -0.06, 0.0)), (0.06, 0.05, 0.05), armor, rot=rotx(90), frac=0.25, th=0.01, edge=C(GOLD))
        limbs(fem, C("4A3A2E"), C("4A3A2E"), C(LEATHER), C("4A3A2E"), armd, dict(upper=upper, fore=fore, shin=shin, cuff=C(GOLD)))
    elif cls == "shaman":
        def fore(bm, E, W, d, s):
            tube(bm, [(E - d * 0.06, 0.07, 0.07), (E + d * 0.06, 0.1, 0.1), (W, 0.15 if not fem else 0.13, 0.14 if not fem else 0.12)], NL, armor, cap0=False, cap1=False)
            tube(bm, [(W - d * 0.005, 0.152 if not fem else 0.132, 0.142 if not fem else 0.122), (W + d * 0.015, 0.152 if not fem else 0.132, 0.142 if not fem else 0.122)], NL, C(GOLD), cap0=False, cap1=False)
            if fem and s > 0:
                for k in range(3):
                    tube(bm, [(W + d * (0.03 + k * 0.012), 0.044, 0.044), (W + d * (0.036 + k * 0.012), 0.044, 0.044)], 12, C(GOLD))
        limbs(fem, armor, armor, C("E0A888") if not fem else C("F0B898"), C("3A2E26"), C("5A3A22"), dict(fore=fore))
    elif cls == "ninja":
        def upper(bm, S, E, d, s):
            if s < 0:
                dome(bm, S + V((s * 0.02, 0, 0.04)), (0.1, 0.1, 0.075), C(DLEATHER), rot=roty(-s * 25), frac=0.35, th=0.012, flare=0.1)

        def fore(bm, E, W, d, s):
            for k in range(4):
                z = 0.03 + k * 0.035
                tube(bm, [(E + d * z, 0.058 - k * 0.003, 0.058 - k * 0.003), (E + d * (z + 0.024), 0.056 - k * 0.003, 0.056 - k * 0.003)], NL, C("8A8A96"))
            tube(bm, [(W - d * 0.005, 0.05, 0.048), (W + d * 0.02, 0.05, 0.048)], NL, C("C02A2A"))

        def shin(bm, K, A, s):
            for k in range(4):
                z = K.z - 0.08 - k * 0.04
                tube(bm, [(V((K.x, K.y, z)), 0.07, 0.074), (V((K.x, K.y, z - 0.025)), 0.068, 0.072)], NL, C("8A8A96"))
        limbs(fem, armd, armd, C("1A1A22"), armd, C("1A1A22"), dict(upper=upper, fore=fore, shin=shin, cuff=C("C02A2A")))
    else:
        def upper(bm, S, E, d, s):
            if s < 0:
                c = S + V((s * 0.03, 0, 0.05))
                dome(bm, c, (0.13, 0.12, 0.1), armor, rot=roty(-s * 20), frac=0.5, th=0.014, flare=0.12, edge=G("8A20C0"))
                for k in range(3):
                    b = c + V((s * 0.05, (k - 1) * 0.06, 0.07))
                    tube(bm, [(b, 0.022, 0.022), (b + V((s * 0.05, 0, 0.06)), 0.014, 0.014), (b + V((s * 0.06, 0.0, 0.14 - abs(k - 1) * 0.04)), 0, 0)], 8, C("E8E0D0"))

        def fore(bm, E, W, d, s):
            if s < 0:   # démonská paže: tmavá, svítící žíly, drápy
                tube(bm, [(E + d * 0.02, 0.06, 0.06), (W - d * 0.02, 0.052, 0.05), (W + d * 0.02, 0.06, 0.058)], NL, C("2A1A30"))
                for k in range(3):
                    ang = k * 2.1
                    pts = [E + d * (0.03 + t * 0.15) + V((math.cos(ang + t * 2) * 0.062 * s, math.sin(ang + t * 2) * 0.062, 0)) for t in [i / 6 for i in range(7)]]
                    strand(bm, pts, 0.008, 0.005, G("C040FF"), n=4, taper=False)
                hc = W + d * 0.1
                for f in range(4):
                    b = hc + V((-s * 0.02, -0.03 + f * 0.022, 0))
                    tube(bm, [(b, 0.008, 0.008), (b + d * 0.04 + V((-s * 0.02, -0.01, 0)), 0.005, 0.005), (b + d * 0.06 + V((-s * 0.04, -0.012, 0)), 0, 0)], 6, C("E8E0D0"))
            else:
                for k in range(4):
                    z = 0.03 + k * 0.038
                    tube(bm, [(E + d * z, 0.058, 0.058), (E + d * (z + 0.025), 0.056, 0.056)], NL, C(DLEATHER))

        def shin(bm, K, A, s):
            dome(bm, K + V((0, -0.06, 0.0)), (0.06, 0.05, 0.05), armd, rot=rotx(90), frac=0.25, th=0.01)
            tube(bm, [(K + V((0, -0.1, 0.01)), 0.015, 0.015), (K + V((0, -0.16, 0.06)), 0, 0)], 8, C("E8E0D0"))
        limbs(fem, C("2A2030"), C("2A2030"), C("1A1418"), C("2A2030"), C("1A1418"), dict(upper=upper, fore=fore, shin=shin, cuff=G("8A20C0")))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    tag = "B"
    if "NINJA_MASK" in os.environ:
        tag = "B_mask%d" % MASK[0]
    if "MHAIR" in os.environ:
        tag = "B_hair%d" % MHAIR[0]
    if "WHAIR" in os.environ:
        tag = "B_whair%d" % WHAIR[0]
    # v0.23.2: kulové klouby a tvarovaná stehna u všech postav, dělené roucho šamana (vypnout: --old-legs)
    if "--old-legs" not in argv:
        OPT["hipball"] = OPT["robe_split"] = True
    run_variant(tag, build, argv)
