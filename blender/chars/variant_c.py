"""Varianta C – „Hranatý low-poly“: ploché stínování, ostré fazety, málo stran, výrazná silueta (jako moderní stylizované
low-poly hry). Muž: mohutný klín horní části těla, krátký krk, široká hranatá čelist, výrazný nos. Žena: dlouhé nohy,
štíhlý pas, výrazné boky, prsa jako dvě šikmé fazety, špičatá brada, velké mandlové oči.

    blender -b -P Tools/blender/chars/variant_c.py -- [--only player_shaman_f] [--norender]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars_lib import *

SMOOTH[0] = False
FACE_K[0] = 1.05
NT, NL = 12, 6
GOLD, LEATHER, DLEATHER, STEEL, FUR = "D8A838", "7A4A28", "40281A", "9AA0AA", "8A7A62"

J = {
    False: dict(hip=0.98, leg=0.9, knee=0.5, ankle=0.09, sh=V((0.255, 0.0, 1.5)), neck=1.6, legx=0.105, k=1.0),
    True: dict(hip=0.98, leg=0.91, knee=0.51, ankle=0.09, sh=V((0.19, 0.0, 1.47)), neck=1.575, legx=0.1, k=0.82),
}


def body(fem):
    if not fem:
        return Table([
            dict(z=0.86, w=0.15, df=0.1, db=0.11, sq=1.4),
            dict(z=0.98, w=0.16, df=0.1, db=0.11, sq=1.4),
            dict(z=1.1, w=0.165, df=0.105, db=0.105, sq=1.4),
            dict(z=1.24, w=0.215, df=0.13, db=0.115, sq=1.5),
            dict(z=1.38, w=0.25, df=0.14, db=0.125, sq=1.6),
            dict(z=1.48, w=0.25, df=0.12, db=0.12, sq=1.6),
            dict(z=1.55, w=0.16, df=0.09, db=0.1, sq=1.4),
            dict(z=1.6, w=0.07, df=0.06, db=0.065, sq=1.2),
        ])
    bust = {"bl": (0.5, 0.35, 0.3), "br": (-0.5, 0.35, 0.3)}
    return Table([
        dict(z=0.86, w=0.16, df=0.1, db=0.12, sq=1.3),
        dict(z=0.94, w=0.19, df=0.105, db=0.135, sq=1.3),
        dict(z=1.04, w=0.155, df=0.095, db=0.11, sq=1.3),
        dict(z=1.13, w=0.12, df=0.085, db=0.085, sq=1.3),
        dict(z=1.24, w=0.14, df=0.09, db=0.09, sq=1.3),
        dict(z=1.31, w=0.15, df=0.095, db=0.09, sq=1.3, b=bust),
        dict(z=1.38, w=0.155, df=0.09, db=0.09, sq=1.3, b={"bl": (0.5, 0.35, 0.15), "br": (-0.5, 0.35, 0.15)}),
        dict(z=1.45, w=0.16, df=0.08, db=0.088, sq=1.3),
        dict(z=1.51, w=0.12, df=0.065, db=0.07, sq=1.2),
        dict(z=1.56, w=0.055, df=0.05, db=0.052, sq=1.1),
    ])


def headt(fem):
    if not fem:
        return Table([
            dict(z=1.6, w=0.06, df=0.06, db=0.06),
            dict(z=1.64, w=0.1, df=0.1, db=0.075, sq=1.7, cy=-0.01),
            dict(z=1.68, w=0.105, df=0.11, db=0.095, sq=1.6),
            dict(z=1.74, w=0.1, df=0.105, db=0.105, sq=1.3),
            dict(z=1.8, w=0.098, df=0.1, db=0.108, sq=1.2),
            dict(z=1.85, w=0.085, df=0.085, db=0.1, sq=1.1),
            dict(z=1.885, w=0.045, df=0.045, db=0.06),
        ])
    return Table([
        dict(z=1.575, w=0.045, df=0.045, db=0.045),
        dict(z=1.6, w=0.03, df=0.088, db=0.06, cy=-0.005),
        dict(z=1.64, w=0.072, df=0.098, db=0.085, sq=1.1),
        dict(z=1.7, w=0.09, df=0.1, db=0.1, sq=1.15),
        dict(z=1.76, w=0.092, df=0.095, db=0.104, sq=1.1),
        dict(z=1.81, w=0.08, df=0.08, db=0.095),
        dict(z=1.845, w=0.04, df=0.04, db=0.055),
    ])


def surf(T, z, a, off=0.0):
    w, df, db, cx, cy, b, sq = T(z)
    r = bump(a, b)
    s, c = math.sin(a), math.cos(a)
    e = 1.0 / sq
    sx = math.copysign(abs(s) ** e, s)
    cy_ = math.copysign(abs(c) ** e, c)
    return V((cx + sx * (w + off) * r, cy - cy_ * ((df if c > 0 else db) + off) * r, z))


def shard(bm, base, tip, w, mat, n=4, rot=math.pi / 4):
    tube(bm, [(base, w, w * 0.7), (tip, 0, 0)], n, mat, rot=rot)


def plate(bm, c, size, mat, rot=None, bevel=0.25):
    """Zkosený kvádr (8 stran v průřezu) – základní stavební prvek zbroje."""
    sx, sy, sz = size
    rings = []
    for z, k in ((-sz / 2, 1 - bevel), (-sz / 2 + sz * bevel * 0.5, 1), (sz / 2 - sz * bevel * 0.5, 1), (sz / 2, 1 - bevel)):
        ring = []
        for (x, y) in ((-1, -1 + bevel), (-1 + bevel, -1), (1 - bevel, -1), (1, -1 + bevel), (1, 1 - bevel), (1 - bevel, 1), (-1 + bevel, 1), (-1, 1 - bevel)):
            p = V((x * sx / 2 * k, y * sy / 2 * k, z))
            ring.append(V(c) + (rot @ p if rot else p))
        rings.append(ring)
    return loft(bm, rings, mat)


# ================================================================ hlava
def face(bm, H, fem, skin, hair, iris, glow=False):
    ez = 1.75 if not fem else 1.722
    for s in (-1, 1):
        a = s * 0.36
        p = surf(H, ez, a, -0.002)
        rot = rotz(s * 18)
        if fem:   # mandlové oko: bílá, duhovka, linka s „křídlem“
            ellipsoid(bm, p, (0.024, 0.008, 0.014), C("F4F0E8"), 8, 4, rot=rot)
            ellipsoid(bm, p + V((0, -0.006, 0)), (0.011, 0.005, 0.012), G(iris) if glow else C(iris), 6, 4, rot=rot)
            ellipsoid(bm, p + V((0, -0.0085, 0)), (0.005, 0.003, 0.006), C("100C0C"), 6, 3, rot=rot)
            q = [p + rot @ V((x, -0.009, 0.012 - (x / 0.026) ** 2 * 0.008)) for x in (-0.026, -0.012, 0.0, 0.012, 0.026)]
            if s < 0:
                q.reverse()
            q.append(q[-1] + V((s * 0.012, 0.002, 0.008)))
            strand(bm, q, 0.006, 0.004, C("1A1214"), n=4, taper=True)
            b = [surf(H, ez + 0.03 + 0.008 * math.sin(t * math.pi), a + (t - 0.5) * 0.4 * s, 0.003) for t in (0, 0.25, 0.5, 0.75, 1)]
            strand(bm, b, 0.006, 0.004, hair, n=4)
            ellipsoid(bm, surf(H, 1.65, s * 0.55, -0.004), (0.02, 0.008, 0.012), C("E88A80"), 6, 4, rot=rot)  # tvářenka
        else:     # úzké oko pod těžkým obočím
            ellipsoid(bm, p, (0.021, 0.007, 0.009), C("F4F0E8"), 8, 4, rot=rot)
            ellipsoid(bm, p + V((0, -0.006, 0)), (0.009, 0.004, 0.0085), G(iris) if glow else C(iris), 6, 4, rot=rot)
            ellipsoid(bm, p + V((0, -0.008, 0)), (0.004, 0.003, 0.005), C("100C0C"), 6, 3, rot=rot)
            bp = surf(H, ez + 0.018, a, 0.008)
            plate(bm, bp + V((0, 0, 0)), (0.05, 0.018, 0.014), hair, rot=rotz(s * 18) @ roty(-s * 8))
    # nos
    if fem:
        tube(bm, [(surf(H, ez - 0.005, 0, 0.0), 0.008, 0.006), (surf(H, 1.68, 0, 0.014), 0.012, 0.01), (surf(H, 1.67, 0, 0.002), 0.01, 0.004)], 4, skin, rot=math.pi / 4)
        m = surf(H, 1.635, 0, 0.0)
        tube(bm, [(m + V((-0.018, 0.004, 0.003)), 0.0, 0.0), (m + V((0, -0.004, 0.0)), 0.008, 0.007), (m + V((0.018, 0.004, 0.003)), 0, 0)], 4, C("C04050"), ref=V((0, -1, 0)))
        tube(bm, [(m + V((-0.014, 0.004, -0.006)), 0.0, 0.0), (m + V((0, -0.002, -0.008)), 0.008, 0.006), (m + V((0.014, 0.004, -0.006)), 0, 0)], 4, C("C04050"), ref=V((0, -1, 0)))
    else:
        tube(bm, [(surf(H, ez, 0, 0.0), 0.012, 0.01), (surf(H, 1.7, 0, 0.026), 0.017, 0.016), (surf(H, 1.69, 0, 0.004), 0.016, 0.006)], 4, skin, rot=math.pi / 4)
        m = surf(H, 1.66, 0, 0.0)
        plate(bm, m + V((0, 0.002, 0)), (0.05, 0.008, 0.008), C("8A4A3A"))
        plate(bm, surf(H, 1.625, 0, 0.004), (0.06, 0.02, 0.018), skin)   # bradový výstupek
    for s in (-1, 1):   # uši
        e = surf(H, 1.73 if not fem else 1.71, s * math.pi / 2, -0.004)
        plate(bm, e + V((s * 0.006, 0.008, 0)), (0.02, 0.035, 0.05 if not fem else 0.045), skin, rot=rotz(-s * 12))


def scalp(bm, H, mat, front_z, nape_z, off=0.008, th=0.016):
    top = H.rows[-1]["z"]
    zs = [nape_z + (top - 0.003 - nape_z) * (i / 6) for i in range(7)]

    def a0(z):
        if z >= front_z:
            return 0.0
        f = min(1.0, (front_z - z) / max(0.01, front_z - nape_z))
        return math.pi * (0.33 + 0.5 * f ** 0.8)
    surface_panel(bm, H, zs, a0, lambda z: 2 * math.pi - a0(z), off, th, mat, n=12)
    w, df, db, cx, cy, b, sq = H(top - 0.01)
    plate(bm, (cx, cy + 0.005, top + 0.004), ((w + off) * 1.7, (df + db) * 0.9 + off, 0.035), mat, bevel=0.45)


def spike_hair(bm, H, mat, z, angs, length, lift, back=0.0, w=0.03):
    for a in angs:
        r = surf(H, z, a, 0.0)
        n = (surf(H, z, a, 0.01) - r).normalized()
        tip = r + n * length + V((0, back, lift))
        shard(bm, r - n * 0.01, tip, w, mat)


# ================================================================ končetiny
def limbs(fem, sleeve, fore_mat, hand, pants, boot, ex):
    j = J[fem]
    k = j["k"]
    for side, s in (("L", -1), ("R", 1)):
        S = V((s * j["sh"].x, 0, j["sh"].z))
        d = V((s * math.sin(math.radians(9)), 0, -math.cos(math.radians(9))))
        E = S + d * (0.3 if not fem else 0.28)
        W = E + d * (0.24 if not fem else 0.22)

        def upper(bm, S=S, E=E, d=d, s=s):
            tube(bm, [(S + d * -0.04, 0.06 * k, 0.065 * k), (S + d * 0.03, 0.08 * k, 0.078 * k), (S + d * 0.14, 0.068 * k, 0.07 * k), (E, 0.052 * k, 0.054 * k),
                      (E + d * 0.04, 0.044 * k, 0.046 * k)], NL + 2, sleeve, rot=math.pi / 8)
            if "upper" in ex:
                ex["upper"](bm, S, E, d, s)
        part("Arm" + side, S, upper)

        def fore(bm, E=E, W=W, d=d, s=s):
            tube(bm, [(E - d * 0.03, 0.044 * k, 0.046 * k), (E + d * 0.06, 0.056 * k, 0.054 * k), (W - d * 0.03, 0.038 * k, 0.034 * k), (W, 0.034 * k, 0.03 * k)], NL + 2, fore_mat, rot=math.pi / 8)
            hk = 0.85 if fem else 1.05
            hc = W + d * 0.055 * hk
            plate(bm, hc, (0.045 * hk, 0.085 * hk, 0.1 * hk), hand, rot=rotz(0) @ roty(s * 9))
            plate(bm, hc + d * 0.045 * hk + V((-s * 0.012, 0, 0)), (0.04 * hk, 0.08 * hk, 0.035 * hk), hand, rot=roty(s * 9))
            plate(bm, hc + V((-s * 0.018, -0.045, 0.008)) * hk, (0.025 * hk, 0.025 * hk, 0.05 * hk), hand, rot=rotx(20))
            if "fore" in ex:
                ex["fore"](bm, E, W, d, s)
        part("Fore" + side, E, fore)

        P = V((s * j["legx"], 0, j["leg"]))
        K = V((s * (j["legx"] - 0.01), -0.005, j["knee"]))
        A = V((s * (j["legx"] - 0.015), 0.005, j["ankle"]))

        def thigh(bm, P=P, K=K, s=s):
            if fem:
                rs = [(P + V((0, 0, 0.07)), 0.1, 0.105), (P + V((s * 0.006, 0, -0.02)), 0.102, 0.1), (P.lerp(K, 0.5), 0.078, 0.08), (K, 0.058, 0.06), (K - V((0, 0, 0.04)), 0.05, 0.052)]
            else:
                rs = [(P + V((0, 0, 0.07)), 0.098, 0.1), (P, 0.1, 0.102), (P.lerp(K, 0.5), 0.088, 0.09), (K, 0.066, 0.068), (K - V((0, 0, 0.04)), 0.058, 0.06)]
            tube(bm, rs, NL + 2, pants, rot=math.pi / 8)
            if "thigh" in ex:
                ex["thigh"](bm, P, K, s)
        part("Leg" + side, P, thigh)

        def shin(bm, K=K, A=A, s=s):
            tube(bm, [(K + V((0, 0, 0.04)), 0.056, 0.058), (K - V((0, 0, 0.02)), 0.062, 0.066), (K.lerp(A, 0.35), 0.058 if fem else 0.066, 0.066 if fem else 0.074), (A + V((0, 0, 0.08)), 0.04, 0.042)],
                 NL + 2, pants, rot=math.pi / 8)
            bk = 0.88 if fem else 1.0
            top = ex.get("boot_top", 0.3)
            tube(bm, [(V((A.x, A.y, top)), 0.06 * bk, 0.064 * bk), (A + V((0, 0, 0.0)), 0.05 * bk, 0.054 * bk)], 8, boot, rot=math.pi / 8)
            rings = []
            for (y, z0, z1, w) in ((0.06, 0.0, 0.11, 0.05), (0.0, 0.0, 0.12, 0.055), (-0.1, 0.0, 0.07, 0.052), (-0.19, 0.0, 0.035, 0.04), (-0.22, 0.0, 0.02, 0.025)):
                y *= bk; w *= bk
                rings.append([V((A.x - w, A.y + y, z0)), V((A.x - w * 0.9, A.y + y, z1)), V((A.x + w * 0.9, A.y + y, z1)), V((A.x + w, A.y + y, z0))])
            loft(bm, rings, boot)
            plate(bm, V((A.x, A.y - 0.07 * bk, 0.008)), (0.1 * bk, 0.3 * bk, 0.016), C("241A14"), bevel=0.3)
            if "shin" in ex:
                ex["shin"](bm, K, A, s)
        part("Shin" + side, K, shin)


# ================================================================ stavba
def build(cls, fem):
    j = J[fem]
    Bt = body(fem)
    H = headt(fem)
    skin = C("E2AE88" if fem else "C98E68")
    armor, armd = M("Armor"), M("ArmorDark")
    hair = C({("warrior", 0): "2A1E16", ("warrior", 1): "C8462A", ("shaman", 0): "D8D2C8", ("shaman", 1): "2A1A14",
              ("ninja", 0): "141418", ("ninja", 1): "1E1E2A", ("cromer", 0): "1A1220", ("cromer", 1): "E8E4F0"}[(cls, int(fem))])
    iris = {"warrior": "3A6AA8", "shaman": "5A8A3A", "ninja": "6A6A7A", "cromer": "FF3A5A"}[cls]
    zs = [r["z"] for r in Bt.rows]
    ex = {}

    def neck(bm):
        tube(bm, [(V((0, 0.006, 1.52)), 0.07 if not fem else 0.048, 0.066 if not fem else 0.046), (V((0, 0.008, 1.66 if not fem else 1.64)), 0.064 if not fem else 0.042, 0.06 if not fem else 0.042)], 8, skin, rot=math.pi / 8)

    def cloth(T, grow=0.3):
        return Table([dict(r, b={k: (a, w + grow, amp * 0.85) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in T.rows])

    def torso(bm):
        neck(bm)
        if cls == "warrior":
            CT = cloth(Bt, 0.15)
            Bt.loft(bm, zs[:3], NT, C("3A2E24"))
            CT.loft(bm, [z for z in zs if z >= 1.04] + [1.58], NT, armor, off=0.03)
            # jeden spodní pás pancíře
            CT.loft(bm, [1.06, 1.1], NT, armd, off=0.036)
            # opasek, přezka
            Bt.loft(bm, [0.97, 1.03], NT, C(LEATHER), off=0.04)
            plate(bm, surf(Bt, 1.0, 0, 0.046), (0.08, 0.02, 0.06), C(GOLD), bevel=0.3)
            # šosy: muž – těžké lamelové pláty; žena – dlouhá sukně s rozparkem a plátovým zástěrkem
            if not fem:
                sk = Table([dict(z=0.98, w=0.2, df=0.13, db=0.14, sq=1.3), dict(z=0.7, w=0.25, df=0.17, db=0.18, sq=1.3)])
                for a in (0.0, -1.3, 1.3, math.pi):
                    surface_panel(bm, sk, [0.97, 0.84, 0.74], a - 0.5, a + 0.5, 0.014, 0.012, armd, n=2)
            else:
                sk = Table([dict(z=0.98, w=0.205, df=0.13, db=0.15, sq=1.2), dict(z=0.45, w=0.28, df=0.2, db=0.22, sq=1.2)])
                surface_panel(bm, sk, [0.98, 0.85, 0.7, 0.55, 0.42], 0.5, 2 * math.pi - 0.5, 0.012, 0.01, C("7A1E1E"), n=10, edge=C(GOLD))
                surface_panel(bm, sk, [0.98, 0.88, 0.76, 0.64], -0.38, 0.38, 0.03, 0.012, armd, n=3)
        elif cls == "shaman":
            CT = cloth(Bt, 0.32)
            CT.loft(bm, [z for z in zs if z >= 0.94] + [1.58], NT, armor, off=0.014)
            # kožešinový límec – zubatý prstenec
            n = 16
            for i in range(n):
                a = 2 * math.pi * i / n
                b0 = V((math.sin(a) * (0.2 if not fem else 0.16), -math.cos(a) * (0.13 if not fem else 0.11) + 0.01, 1.5 if not fem else 1.47))
                tip = b0 + V((math.sin(a) * 0.08, -math.cos(a) * 0.05, -0.06 + (i % 2) * 0.03))
                shard(bm, b0 + V((0, 0, 0.05)), tip, 0.05, C(FUR), n=4)
            tube(bm, [(V((0, 0.01, 1.47 if not fem else 1.44)), 0.21 if not fem else 0.17, 0.14 if not fem else 0.12), (V((0, 0.01, 1.56 if not fem else 1.53)), 0.14 if not fem else 0.11, 0.1 if not fem else 0.085)],
                 8, C(FUR), rot=math.pi / 8)
            rob = Table([dict(z=1.0, w=0.19 if not fem else 0.215, df=0.12, db=0.14, sq=1.2), dict(z=0.5, w=0.26 if not fem else 0.25, df=0.18, db=0.2, sq=1.2), dict(z=0.05, w=0.32 if not fem else 0.3, df=0.23, db=0.25, sq=1.2)])
            if not fem:
                rob.loft(bm, [1.0, 0.8, 0.6, 0.4, 0.2, 0.05], NT, armor, cap0=False, cap1=False)
            else:   # šaty s rozparky po stranách
                for s in (-1, 1):
                    surface_panel(bm, rob, [1.0, 0.8, 0.6, 0.4, 0.2, 0.05], s * 0.12 if s > 0 else -1.45, 1.45 if s > 0 else -0.12, 0.0, 0.01, armor, n=4)
                    surface_panel(bm, rob, [1.0, 0.8, 0.6, 0.4, 0.2, 0.05], math.pi + (s * 0.12 if s > 0 else -1.45), math.pi + (1.45 if s > 0 else -0.12), 0.0, 0.01, armor, n=4)
                surface_panel(bm, rob, [1.0, 0.85], 0, 2 * math.pi, 0.0, 0.01, armor, n=NT)
            # tabard s totemovým vzorem
            surface_panel(bm, rob, [0.98, 0.75, 0.5, 0.25], -0.24, 0.24, 0.012, 0.01, C("E6DAC0"), n=3, edge=C(LEATHER))
            for i, zz in enumerate((0.85, 0.65, 0.45)):
                p = surf(rob, zz, 0, 0.026)
                plate(bm, p, (0.06, 0.01, 0.06), C("3A7A5A") if i % 2 == 0 else C("A83A2A"), rot=roty(45), bevel=0.0)
            Bt.loft(bm, [0.96, 1.02], NT, C(LEATHER), off=0.035)
            for s in (-1, 1):   # váčky a pera u pasu
                p = surf(Bt, 0.97, s * 1.2, 0.06)
                plate(bm, p + V((0, 0, -0.04)), (0.06, 0.05, 0.07), C(LEATHER), bevel=0.35)
                for f in range(2):
                    q = p + V((s * 0.02 * f, 0, -0.06))
                    tube(bm, [(q, 0.004, 0.004), (q + V((s * 0.01, -0.01, -0.06)), 0.018, 0.004), (q + V((s * 0.02, -0.02, -0.14)), 0, 0)], 4, C("F0F0E8") if f else C("2A5A8A"), ref=V((0, -1, 0)))
        elif cls == "ninja":
            CT = cloth(Bt, 0.25)
            Bt.loft(bm, zs[:3], NT, armd)
            CT.loft(bm, [z for z in zs if z >= 1.0] + [1.58], NT, armd, off=0.012)
            for s in (-1, 1):
                pts = [surf(CT, 1.58 - t * 0.48, s * (0.6 - 0.6 * t), 0.03) for t in [i / 6 for i in range(7)]]
                strand(bm, pts, 0.03, 0.008, C("8A1A1A"), n=4, taper=False)
            Bt.loft(bm, [0.98, 1.04, 1.1], NT, C("8A1A1A"), off=0.026)
            kn = surf(Bt, 1.04, -1.3, 0.04)
            plate(bm, kn, (0.05, 0.04, 0.05), C("8A1A1A"), rot=rotz(45), bevel=0.4)
            for k in range(2):
                strand(bm, [kn, kn + V((-0.01, 0.0, -0.1 - 0.04 * k)), kn + V((0.01 - 0.02 * k, 0.01, -0.22 - 0.05 * k))], 0.04, 0.008, C("8A1A1A"), n=4)
            sk = Table([dict(z=0.98, w=0.18 if not fem else 0.205, df=0.12, db=0.14, sq=1.3), dict(z=0.66, w=0.22 if not fem else 0.26, df=0.16, db=0.18, sq=1.3)])
            for s in (-1, 1):
                surface_panel(bm, sk, [0.98, 0.84, 0.68 if not fem else 0.76], s * math.pi / 2 - 0.55, s * math.pi / 2 + 0.55, 0.01, 0.01, armd, n=3)
        else:
            CT = cloth(Bt, 0.18)
            Bt.loft(bm, zs[:3], NT, C("221A26"))
            CT.loft(bm, [z for z in zs if z >= 1.04] + [1.58], NT, armor, off=0.026)
            # zářící jádro v hrudi + rozbíhající se praskliny
            core = surf(CT, 1.36 if not fem else 1.27, 0, 0.03)
            plate(bm, core, (0.07, 0.03, 0.07), armd, rot=roty(45), bevel=0.2)
            ellipsoid(bm, core + V((0, -0.016, 0)), (0.024, 0.012, 0.024), G("FF2A4A"), 6, 4)
            for k in range(5):
                a = k * 2 * math.pi / 5 + 0.3
                pts = [core + V((math.cos(a) * r, -0.012, math.sin(a) * r)) for r in (0.04, 0.08, 0.12)]
                pts = [surf(CT, p.z, math.atan2(p.x, 0.14), 0.034) for p in pts]
                strand(bm, pts, 0.008, 0.004, G("FF2A4A"), n=4)
            # zubatý límec
            for i in range(9):
                a = math.pi + (i - 4) * 0.34
                b0 = surf(CT, 1.54 if not fem else 1.5, a, 0.02)
                shard(bm, b0, b0 + V((math.sin(a) * 0.08, 0.06, 0.16 - abs(i - 4) * 0.025)), 0.04, armd)
            # dlouhé šosy kabátu (vzadu a po stranách), zubatý okraj
            coat = Table([dict(z=1.02, w=0.17 if not fem else 0.19, df=0.12, db=0.13, sq=1.3), dict(z=0.25, w=0.3, df=0.18, db=0.24, sq=1.3)])
            surface_panel(bm, coat, [1.02, 0.85, 0.65, 0.45, 0.3], 0.62, 2 * math.pi - 0.62, 0.02, 0.012, C("3A1020"), n=10, edge=G("FF2A4A"))
            for k in range(7):
                a = 0.62 + (2 * math.pi - 1.24) * (k + 0.5) / 7
                p = surf(coat, 0.3, a, 0.03)
                shard(bm, p + V((0, 0, 0.04)), p + V((0, 0, -0.08 - 0.04 * (k % 2))), 0.05, C("3A1020"), n=3, rot=0)
            Bt.loft(bm, [0.97, 1.03], NT, C("1A1418"), off=0.035)
            for k in range(3):
                plate(bm, surf(Bt, 1.0, -0.5 + k * 0.5, 0.042), (0.035, 0.014, 0.045), C(STEEL), bevel=0.3)

    part("Torso", (0, 0, j["hip"]), torso)

    def head(bm):
        H.loft(bm, [r["z"] for r in H.rows], 12, skin, tip=(0, 0.004, H.rows[-1]["z"] + 0.012))
        face(bm, H, fem, skin, hair, iris, glow=(cls == "cromer"))
        top = H.rows[-1]["z"]
        if cls == "warrior":
            if not fem:   # krátký hranatý sestřih, oholená tvář
                scalp(bm, H, hair, 1.83, 1.7, off=0.006, th=0.014)
                for k in range(4):
                    a = -0.45 + k * 0.3
                    r = surf(H, 1.86, a, 0.01)
                    shard(bm, r, surf(H, 1.815, a - 0.2, 0.024), 0.045, hair)
            else:         # hranatý mikádo s dlouhým pramenem a ofinou
                scalp(bm, H, hair, 1.8, 1.64)
                for k in range(7):
                    a = math.pi + (k - 3) * 0.55
                    r = surf(H, 1.74, a, 0.012)
                    n = (surf(H, 1.74, a, 0.01) - r).normalized()
                    shard(bm, r + V((0, 0, 0.05)), r + n * 0.035 + V((0, 0, -0.12)), 0.06, hair)
                for k in range(5):
                    a = -0.55 + k * 0.27
                    r = surf(H, 1.84, a, 0.012)
                    shard(bm, r, surf(H, 1.765 - (k % 2) * 0.012, a - 0.1, 0.024), 0.04, hair)
        elif cls == "shaman":
            if not fem:   # šedé dlouhé vlasy, vousy s korálky, čelenka z peří
                scalp(bm, H, hair, 1.82, 1.66)
                for k in range(7):
                    a = math.pi + (k - 3) * 0.4
                    r = surf(H, 1.74, a, 0.012)
                    n = (surf(H, 1.74, a, 0.01) - r).normalized()
                    shard(bm, r + V((0, 0, 0.03)), r + n * 0.05 + V((0, 0.02, -0.24)), 0.05, hair)
                surface_panel(bm, H, [1.6, 1.63, 1.66, 1.69], -1.5, 1.5, 0.004, 0.014, hair, n=10)
                c0 = surf(H, 1.6, 0, 0.012)
                shard(bm, c0 + V((0, 0, 0.03)), c0 + V((0, -0.03, -0.2)), 0.05, hair)
                plate(bm, c0 + V((0, -0.022, -0.11)), (0.03, 0.03, 0.025), C("3A7A5A"))
                surface_panel(bm, H, [1.81, 1.835], 0, 2 * math.pi, 0.02, 0.008, C(LEATHER), n=12)
                for k in range(3):
                    p = surf(H, 1.83, math.pi + (k - 1) * 0.35, 0.03)
                    tube(bm, [(p, 0.004, 0.004), (p + V(((k - 1) * 0.04, 0.03, 0.08)), 0.024, 0.005), (p + V(((k - 1) * 0.07, 0.06, 0.2)), 0, 0)], 4,
                         C("F0F0E8") if k != 1 else C("A83A2A"), ref=V((0, -1, 0)))
            else:         # dlouhý cop, peříčka u ucha, korálková čelenka
                scalp(bm, H, hair, 1.8, 1.64)
                for k in range(5):
                    a = -0.6 + k * 0.3
                    r = surf(H, 1.835, a, 0.01)
                    shard(bm, r, surf(H, 1.775, a + 0.25, 0.022), 0.04, hair)
                r = surf(H, 1.7, math.pi, 0.02)
                for k in range(9):
                    p = r + V((((-1) ** k) * 0.012, 0.03 + k * 0.006, -k * 0.07))
                    plate(bm, p, (0.06 - k * 0.003, 0.05 - k * 0.003, 0.075), hair, rot=roty(((-1) ** k) * 20), bevel=0.45)
                tube(bm, [(r + V((0, 0.08, -0.66)), 0.024, 0.024), (r + V((0, 0.085, -0.69)), 0.024, 0.024)], 6, C("3A7A5A"))
                surface_panel(bm, H, [1.79, 1.81], 0, 2 * math.pi, 0.02, 0.006, C("3A7A5A"), n=12)
                p = surf(H, 1.74, 1.45, 0.02)
                for f in range(2):
                    tube(bm, [(p, 0.003, 0.003), (p + V((0.02, 0.01 + f * 0.02, -0.06)), 0.016, 0.004), (p + V((0.03, 0.02 + f * 0.03, -0.14)), 0, 0)], 4,
                         C("F0F0E8") if f else C("2A5A8A"), ref=V((-1, 0, 0)))
        elif cls == "ninja":
            if not fem:   # kukla, maska a široký kónický klobouk
                Hh = Table([dict(r, w=r["w"] + 0.012, df=r["df"] + 0.012, db=r["db"] + 0.012) for r in H.rows])
                Hh.loft(bm, [r["z"] for r in H.rows][:3] + [1.72], 12, armd, cap0=False, cap1=False)
                surface_panel(bm, H, [1.72, 1.76, 1.8, 1.85, 1.885], 0.0, 2 * math.pi, 0.012, 0.008, armd, n=12)
                surface_panel(bm, H, [1.72, 1.765], 0.9, 2 * math.pi - 0.9, 0.012, 0.008, armd, n=10)
                hat = [V((0, 0, top + 0.12))]
                loft(bm, [hat, [V((math.cos(a) * 0.3, math.sin(a) * 0.3, top - 0.0)) for a in [i * 2 * math.pi / 10 for i in range(10)]],
                          [V((math.cos(a) * 0.29, math.sin(a) * 0.29, top - 0.02)) for a in [i * 2 * math.pi / 10 for i in range(10)]]], C("B89A5A"))
                tube(bm, [(V((0, 0, top - 0.03)), 0.1, 0.11), (V((0, 0, top + 0.01)), 0.1, 0.11)], 10, C("8A1A1A"))
            else:         # vysoký culík z fazet, šátek přes ústa
                scalp(bm, H, hair, 1.8, 1.66)
                for k in range(4):
                    a = -0.6 + k * 0.4
                    r = surf(H, 1.835, a, 0.01)
                    shard(bm, r, surf(H, 1.76, a - 0.3, 0.024), 0.04, hair)
                k0 = V((0, 0.07, top + 0.0))
                tube(bm, [(k0, 0.03, 0.03), (k0 + V((0, 0.02, 0.025)), 0.03, 0.03)], 6, C("8A1A1A"))
                for k in range(6):
                    off = V((((k % 3) - 1) * 0.025, (k // 3) * 0.02, 0))
                    tube(bm, [(k0 + off + V((0, 0.03, 0.03)), 0.035, 0.03), (k0 + off + V((0, 0.12, 0.02)), 0.04, 0.034), (k0 + off + V((((k % 3) - 1) * 0.03, 0.17, -0.2)), 0.03, 0.025),
                              (k0 + off + V((((k % 3) - 1) * 0.04, 0.15, -0.45 + 0.04 * (k % 2))), 0, 0)], 4, hair, rot=math.pi / 4)
                surface_panel(bm, H, [1.6, 1.625, 1.65, 1.675, 1.7], -1.6, 1.6, 0.01, 0.008, C("8A1A1A"), n=10)
        else:
            if not fem:   # dlouhé černé vlasy dozadu, korunka rohů
                scalp(bm, H, hair, 1.82, 1.66)
                for k in range(7):
                    a = -1.0 + k * 0.33
                    r = surf(H, 1.84, a, 0.01)
                    shard(bm, r, r + V((math.sin(a) * 0.04, 0.2, -0.06)), 0.05, hair)
                for k in range(5):
                    a = math.pi + (k - 2) * 0.45
                    r = surf(H, 1.74, a, 0.012)
                    shard(bm, r + V((0, 0, 0.04)), r + V((math.sin(a) * 0.04, 0.06, -0.26)), 0.06, hair)
            else:         # bílé vlasy se šikmou ofinou, dlouhé hroty
                scalp(bm, H, hair, 1.8, 1.62)
                for k in range(5):
                    a = -0.3 + k * 0.25
                    r = surf(H, 1.84, a, 0.012)
                    shard(bm, r, surf(H, 1.7 - k * 0.012, a + 0.35, 0.026), 0.045, hair)
                for k in range(9):
                    a = math.pi + (k - 4) * 0.36
                    r = surf(H, 1.74, a, 0.012)
                    n = (surf(H, 1.74, a, 0.01) - r).normalized()
                    shard(bm, r + V((0, 0, 0.05)), r + n * 0.05 + V((0, 0.03, -0.42 + abs(k - 4) * 0.04)), 0.055, hair)
            for s in (-1, 1):   # rohy
                r = surf(H, 1.83, s * 0.7, 0.0)
                tube(bm, [(r, 0.024, 0.024), (r + V((s * 0.05, 0.02, 0.08)), 0.018, 0.018), (r + V((s * 0.06, 0.08, 0.16)), 0.01, 0.01), (r + V((s * 0.04, 0.14, 0.2)), 0, 0)], 5,
                     C("2A1A22"))
    part("Head", (0, 0, j["neck"]), head)

    # ------------------------------------------------------------ končetiny
    if cls == "warrior":
        def upper(bm, S, E, d, s):
            sz = 1.0 if not fem else 0.8
            plate(bm, S + V((s * 0.04, 0, 0.05)), (0.2 * sz, 0.19 * sz, 0.07), armor, rot=roty(-s * 25), bevel=0.35)
            plate(bm, S + V((s * 0.06, 0, -0.02)), (0.17 * sz, 0.17 * sz, 0.05), armd, rot=roty(-s * 32), bevel=0.35)

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.05, 0.065, 0.062), (W - d * 0.005, 0.05, 0.046), (W + d * 0.02, 0.058, 0.054)], 8, armor, rot=math.pi / 8)

        def shin(bm, K, A, s):
            plate(bm, K + V((0, -0.06, 0.0)), (0.09, 0.04, 0.09), armor, bevel=0.45)
            if fem:   # vysoké plátové boty až nad koleno
                tube(bm, [(K + V((0, -0.005, 0.12)), 0.072, 0.075), (K - V((0, 0, 0.1)), 0.07, 0.076), (V((A.x, A.y, 0.25)), 0.062, 0.066)], 8, armd, rot=math.pi / 8)
        limbs(fem, C("4A3A2E"), C("4A3A2E"), C(DLEATHER), C("3A2E24") if not fem else C("2A2420"), armd, dict(upper=upper, fore=fore, shin=shin, boot_top=0.34))
    elif cls == "shaman":
        def upper(bm, S, E, d, s):
            plate(bm, S + V((s * 0.03, 0, 0.04)), (0.14 if not fem else 0.11, 0.14 if not fem else 0.11, 0.05), C(FUR), rot=roty(-s * 25), bevel=0.45)

        def fore(bm, E, W, d, s):
            tube(bm, [(E - d * 0.05, 0.068, 0.068), (E + d * 0.05, 0.09, 0.09), (W, 0.12 if not fem else 0.11, 0.115 if not fem else 0.1)], 8, armor, cap0=False, cap1=False, rot=math.pi / 8)
            tube(bm, [(W - d * 0.01, 0.124 if not fem else 0.114, 0.118 if not fem else 0.104), (W + d * 0.01, 0.124 if not fem else 0.114, 0.118 if not fem else 0.104)], 8, C(LEATHER),
                 cap0=False, cap1=False, rot=math.pi / 8)
            for k in range(5 if s > 0 else 0):
                plate(bm, W + d * 0.02 + V((math.sin(k * 1.25) * 0.04, math.cos(k * 1.25) * 0.04, 0)), (0.018, 0.018, 0.018), C("3A7A5A") if k % 2 else C("E6DAC0"), bevel=0.4)
        limbs(fem, armor, armor, skin, C("3A2E24"), C(LEATHER), dict(upper=upper, fore=fore, boot_top=0.22))
    elif cls == "ninja":
        def upper(bm, S, E, d, s):
            if s < 0:   # jen jeden kožený chránič ramene
                plate(bm, S + V((s * 0.04, 0, 0.03)), (0.14 if not fem else 0.11, 0.13 if not fem else 0.1, 0.045), armor, rot=roty(-s * 30), bevel=0.3)

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.04, 0.058, 0.056), (W - d * 0.005, 0.044, 0.04), (W + d * 0.02, 0.05, 0.046)], 8, armor, rot=math.pi / 8)
            tube(bm, [(W - d * 0.04, 0.05, 0.047), (W - d * 0.015, 0.05, 0.047)], 8, C("8A1A1A"), rot=math.pi / 8)

        def shin(bm, K, A, s):
            for k in range(2):
                z = K.z - 0.12 - k * 0.09
                tube(bm, [(V((K.x, K.y, z)), 0.064, 0.07), (V((K.x, K.y, z - 0.03)), 0.062, 0.068)], 8, C("2A2A30"), rot=math.pi / 8)
        limbs(fem, armd, armd, C("1A1A22"), armd, C("1A1A22"), dict(upper=upper, fore=fore, shin=shin, boot_top=0.17))
    else:
        def upper(bm, S, E, d, s):
            sz = 1.0 if not fem else 0.82
            if s < 0:
                plate(bm, S + V((s * 0.05, 0, 0.06)), (0.22 * sz, 0.2 * sz, 0.1), armor, rot=roty(-s * 28), bevel=0.4)
                for k in range(3):
                    b = S + V((s * (0.06 + k * 0.04), (k - 1) * 0.06, 0.1))
                    shard(bm, b, b + V((s * 0.06, 0, 0.18 - abs(k - 1) * 0.05)) * sz, 0.03, C("D8D0C0"))
            else:
                plate(bm, S + V((s * 0.04, 0, 0.04)), (0.15 * sz, 0.15 * sz, 0.06), armd, rot=roty(-s * 28), bevel=0.4)

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.04, 0.064, 0.062), (W - d * 0.005, 0.05, 0.046), (W + d * 0.02, 0.06, 0.054)], 8, armor if s < 0 else armd, rot=math.pi / 8)
            for k in range(3):
                b = E + d * (0.06 + k * 0.05) + V((s * 0.05, 0.01, 0))
                shard(bm, b, b + V((s * 0.05, 0.03, 0.03)), 0.015, C("D8D0C0"))
            if s < 0:
                ellipsoid(bm, W + d * 0.0 + V((0, -0.05, 0)), (0.012, 0.01, 0.012), G("FF2A4A"), 6, 4)

        def shin(bm, K, A, s):
            plate(bm, K + V((0, -0.06, 0.0)), (0.09, 0.04, 0.09), armd, bevel=0.45)
            shard(bm, K + V((0, -0.08, 0.02)), K + V((0, -0.15, 0.08)), 0.02, C("D8D0C0"))
        limbs(fem, C("221A26"), C("221A26"), C("1A1418"), C("221A26"), armd, dict(upper=upper, fore=fore, shin=shin, boot_top=0.36))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    run_variant("C", build, argv)
