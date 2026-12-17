"""Varianta D – „Elegantní štíhlá“: vysoké štíhlé postavy (~8 hlav), dlouhé končetiny, malá protáhlá hlava, splývavé
látky (dlouhé kabáty, široké rukávy, stuhy), styl wuxia / fantasy. Muž: dlouhý trup, rovná ramena, výrazná čelist,
dlouhé vlasy do culíku nebo s korunkou. Žena: dlouhý krk, útlý pas, boky, splývavé šaty, propracované účesy se sponami.

    blender -b -P Tools/blender/chars/variant_d.py -- [--only player_cromer_f] [--norender]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars_lib import *

SMOOTH[0] = True
FACE_K[0] = 0.95
NT, NL = 28, 14
GOLD, JADE, LEATHER, DLEATHER, SILK = "E2C06A", "4AB89A", "6A4428", "3A2616", "F2ECDF"

J = {
    False: dict(hip=1.0, leg=0.93, knee=0.52, ankle=0.08, sh=V((0.212, 0.0, 1.53)), neck=1.63, legx=0.095, k=1.0),
    True: dict(hip=1.0, leg=0.94, knee=0.53, ankle=0.08, sh=V((0.175, 0.0, 1.5)), neck=1.6, legx=0.094, k=0.84),
}


def body(fem):
    if not fem:
        pec = lambda a: {"pl": (0.6, 0.4, a), "pr": (-0.6, 0.4, a)}
        return Table([
            dict(z=0.9, w=0.135, df=0.09, db=0.1),
            dict(z=1.0, w=0.148, df=0.095, db=0.105),
            dict(z=1.1, w=0.142, df=0.09, db=0.095),
            dict(z=1.2, w=0.15, df=0.095, db=0.095),
            dict(z=1.32, w=0.175, df=0.108, db=0.1, b=pec(0.06)),
            dict(z=1.42, w=0.19, df=0.11, db=0.105, b=pec(0.05)),
            dict(z=1.5, w=0.19, df=0.096, db=0.1),
            dict(z=1.56, w=0.14, df=0.075, db=0.085),
            dict(z=1.62, w=0.058, df=0.054, db=0.056),
        ])
    bust = lambda a: {"bl": (0.5, 0.42, a), "br": (-0.5, 0.42, a)}
    return Table([
        dict(z=0.9, w=0.15, df=0.09, db=0.11),
        dict(z=0.98, w=0.172, df=0.096, db=0.122, b={"gl": (math.pi - 0.45, 0.45, 0.1), "gr": (math.pi + 0.45, 0.45, 0.1)}),
        dict(z=1.07, w=0.15, df=0.088, db=0.1),
        dict(z=1.16, w=0.112, df=0.076, db=0.076),
        dict(z=1.25, w=0.12, df=0.08, db=0.078, b=bust(0.06)),
        dict(z=1.31, w=0.13, df=0.085, db=0.08, b=bust(0.32)),
        dict(z=1.36, w=0.135, df=0.085, db=0.082, b=bust(0.32)),
        dict(z=1.41, w=0.138, df=0.08, db=0.084, b=bust(0.12)),
        dict(z=1.47, w=0.14, df=0.072, db=0.08),
        dict(z=1.53, w=0.1, df=0.058, db=0.062),
        dict(z=1.59, w=0.046, df=0.042, db=0.044),
    ])


def headt(fem):
    if not fem:
        return Table([
            dict(z=1.63, w=0.044, df=0.044, db=0.048, cy=0.008),
            dict(z=1.665, w=0.06, df=0.078, db=0.056, cy=-0.004, b={"ch": (0, 0.25, 0.06)}),
            dict(z=1.69, w=0.074, df=0.09, db=0.075, b={"jl": (1.2, 0.35, 0.06), "jr": (-1.2, 0.35, 0.06)}),
            dict(z=1.72, w=0.079, df=0.094, db=0.088, b={"cl": (0.9, 0.35, 0.03), "cr": (-0.9, 0.35, 0.03)}),
            dict(z=1.75, w=0.081, df=0.09, db=0.094, b={"el": (0.4, 0.2, -0.03), "er": (-0.4, 0.2, -0.03)}),
            dict(z=1.775, w=0.081, df=0.09, db=0.096, b={"bl": (0.4, 0.4, 0.02), "br": (-0.4, 0.4, 0.02)}),
            dict(z=1.81, w=0.078, df=0.085, db=0.094),
            dict(z=1.84, w=0.066, df=0.07, db=0.082),
            dict(z=1.865, w=0.038, df=0.04, db=0.05),
        ])
    return Table([
        dict(z=1.6, w=0.036, df=0.036, db=0.04, cy=0.006),
        dict(z=1.64, w=0.045, df=0.068, db=0.046, cy=-0.004, b={"ch": (0, 0.22, 0.06)}),
        dict(z=1.665, w=0.062, df=0.083, db=0.066),
        dict(z=1.695, w=0.073, df=0.088, db=0.082, b={"cl": (0.85, 0.4, 0.05), "cr": (-0.85, 0.4, 0.05)}),
        dict(z=1.722, w=0.076, df=0.085, db=0.088, b={"el": (0.4, 0.22, -0.025), "er": (-0.4, 0.22, -0.025)}),
        dict(z=1.748, w=0.077, df=0.085, db=0.091),
        dict(z=1.78, w=0.074, df=0.08, db=0.09),
        dict(z=1.81, w=0.062, df=0.066, db=0.078),
        dict(z=1.832, w=0.034, df=0.036, db=0.046),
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
    return (surf(T, z, a, 0.01) - surf(T, z, a)).normalized()


def ribbon(bm, pts, w, mat, t=0.006, n=6, taper=False):
    strand(bm, bezier(*pts, n) if len(pts) == 4 else pts, w, t, mat, n=4, taper=taper)


def lock(bm, root, c1, c2, tip, mat, w, t=None):
    strand(bm, bezier(root, c1, c2, tip, 9), w, t if t else w * 0.5, mat, n=8)


# ================================================================ obličej
def face(bm, H, fem, skin, hair, iris, glow=False):
    ez = 1.748 if not fem else 1.72
    for s in (-1, 1):
        a = s * (0.37 if not fem else 0.39)
        n = nrm(H, ez, a)
        p = surf(H, ez, a, -0.002)
        rot = rotz(math.degrees(math.atan2(n.x, -n.y))) @ roty(s * (-8 if fem else -4))
        rx, rz = (0.017, 0.0075) if not fem else (0.019, 0.0095)
        ellipsoid(bm, p, (rx, 0.007, rz), C("F6F2EA"), 12, 6, rot=rot)
        ip = p + n * 0.0055
        ellipsoid(bm, ip, (rx * 0.5, 0.004, rz * 0.95), G(iris) if glow else C(iris), 10, 5, rot=rot)
        ellipsoid(bm, ip + n * 0.0025, (rx * 0.24, 0.003, rz * 0.5), C("0E0A0A") if not glow else G("FFFFFF"), 8, 4, rot=rot)
        ellipsoid(bm, ip + n * 0.004 + V((s * 0.002, 0, 0.003)), (0.0018, 0.001, 0.0018), C("FFFFFF"), 6, 3)
        # linka s „křídlem“ (žena) / spodní stín (muž)
        lid = [p + rot @ V((x, -0.006, rz * (1.0 - (x / rx) ** 2 * 0.55))) for x in (-rx * 1.05, -rx * 0.5, 0.0, rx * 0.5, rx * 1.05)]
        if s < 0:
            lid.reverse()
        if fem:
            lid.append(lid[-1] + V((s * 0.011, 0.003, 0.006)))
        strand(bm, lid, 0.004 if fem else 0.0035, 0.0025, C("140E0E") if fem else C("4A2E22"), n=4, taper=fem)
        # obočí – tenké, protáhlé, u muže rovnější a šikmé
        bz = ez + (0.022 if fem else 0.016)
        br = [surf(H, bz + (0.006 * math.sin(t * math.pi) if fem else 0.004 * t), a + (t - 0.4) * 0.42 * s, 0.003) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        strand(bm, br, 0.005 if fem else 0.008, 0.003 if fem else 0.0045, hair, n=4, taper=True)
        # uši (u ženy mírně špičaté – elfí nádech)
        e = surf(H, 1.735 if not fem else 1.71, s * math.pi / 2, -0.004)
        ellipsoid(bm, e + V((0, 0.012, 0.0)), (0.01, 0.022, 0.03), skin, 8, 6, rot=rotz(-12 * s))
        if fem:
            tube(bm, [(e + V((s * 0.002, 0.018, 0.02)), 0.006, 0.01), (e + V((s * 0.012, 0.03, 0.045)), 0, 0)], 6, skin)
            ellipsoid(bm, e + V((s * 0.004, 0.008, -0.036)), (0.004, 0.004, 0.004), C(GOLD), 6, 4)
            tube(bm, [(e + V((s * 0.004, 0.008, -0.04)), 0.0015, 0.0015), (e + V((s * 0.004, 0.008, -0.07)), 0.0015, 0.0015)], 4, C(GOLD))
            ellipsoid(bm, e + V((s * 0.004, 0.008, -0.078)), (0.006, 0.006, 0.01), C(JADE) if not glow else G("C040FF"), 8, 5)
    # nos – úzký a rovný
    nz0, nz1 = (1.765, 1.71) if not fem else (1.738, 1.69)
    top = surf(H, nz0, 0, -0.002)
    tip = surf(H, nz1, 0, 0.02 if not fem else 0.014)
    tube(bm, [(top, 0.006, 0.005), (top.lerp(tip, 0.6), 0.008 if not fem else 0.006, 0.008), (tip, 0.01 if not fem else 0.007, 0.009), (tip + V((0, 0.012, -0.009)), 0.007, 0.004)], 8, skin)
    mz = 1.685 if not fem else 1.66
    m = surf(H, mz, 0, 0.0)
    if fem:
        lc = C("B8303A")
        ellipsoid(bm, m + V((0, 0.004, 0.003)), (0.014, 0.0045, 0.0035), lc, 10, 5)
        ellipsoid(bm, m + V((0, 0.0035, -0.0035)), (0.012, 0.005, 0.0045), lc, 10, 5)
    else:
        strand(bm, [m + V((-0.017, 0.004, 0.001)), m + V((0, -0.001, 0)), m + V((0.017, 0.004, 0.001))], 0.0025, 0.0018, C("8A4E40"), n=4, taper=False)


def scalp(bm, H, mat, front_z, nape_z, off=0.006, th=0.012, part_a=0.0, crown=True):
    top = H.rows[-1]["z"]
    zs = [nape_z + (top - 0.004 - nape_z) * (i / 10) for i in range(11)]

    def a0(z):
        if z >= front_z:
            return part_a
        f = min(1.0, (front_z - z) / max(0.01, front_z - nape_z))
        return math.pi * (0.33 + 0.52 * f ** 0.75)
    surface_panel(bm, H, zs, a0, lambda z: 2 * math.pi - a0(z) + 2 * part_a, off, th, mat, n=30)
    if crown:
        w, df, db, cx, cy, b, sq = H(top - 0.018)
        ellipsoid(bm, (cx, cy + (db - df) * 0.4, top - 0.018), (w + off + th * 0.5, (df + db) * 0.5 + off + th * 0.5, 0.03), mat, 18, 7)


def long_back(bm, H, mat, n, spread, z, length, w=0.05, sway=0.0):
    for k in range(n):
        a = math.pi + (k - (n - 1) / 2) * spread
        r = surf(H, z, a, 0.01)
        nn = nrm(H, z, a)
        L = length * (1 - 0.12 * abs(k - (n - 1) / 2) / max(1, (n - 1) / 2))
        lock(bm, r + V((0, 0, 0.04)), r + nn * 0.04 + V((0, 0, -0.08)), r + nn * 0.06 + V((sway, 0.03, -L * 0.6)), r + nn * 0.05 + V((sway * 1.5, 0.05, -L)), mat, w, w * 0.4)


def side_locks(bm, H, mat, z, length, w=0.035, ang=1.25):
    for s in (-1, 1):
        r = surf(H, z, s * ang, 0.01)
        lock(bm, r, r + V((s * 0.012, -0.012, -0.06)), r + V((s * 0.022, -0.02, -length * 0.6)), r + V((s * 0.018, -0.02, -length)), mat, w, w * 0.45)


def hairpin(bm, p, d, mat, gem):
    tube(bm, [(p - d * 0.06, 0.004, 0.004), (p + d * 0.1, 0.0035, 0.0035)], 6, mat)
    ellipsoid(bm, p + d * 0.105, (0.012, 0.012, 0.012), gem, 8, 5)
    for k in range(3):
        q = p + d * 0.1 + V((0, 0.0, -0.02 - k * 0.012))
        ellipsoid(bm, q, (0.004, 0.004, 0.005), mat, 6, 3)


# ================================================================ končetiny
def limbs(fem, sleeve, fore_mat, hand, pants, boot, ex):
    j = J[fem]
    k = j["k"]
    for side, s in (("L", -1), ("R", 1)):
        S = V((s * j["sh"].x, 0, j["sh"].z))
        d = V((s * math.sin(math.radians(7)), 0, -math.cos(math.radians(7))))
        E = S + d * (0.31 if not fem else 0.29)
        W = E + d * (0.25 if not fem else 0.235)

        def upper(bm, S=S, E=E, d=d, s=s):
            ellipsoid(bm, S + V((s * 0.008, 0, 0.012)), (0.055 * k, 0.06 * k, 0.06 * k), sleeve, 12, 7)
            tube(bm, [(S, 0.054 * k, 0.057 * k), (S + d * 0.12, 0.05 * k, 0.054 * k, [(math.pi / 2, 0.7, 0.0 if fem else 0.08)]), (E, 0.04 * k, 0.042 * k),
                      (E + d * 0.035, 0.034 * k, 0.036 * k)], NL, sleeve)
            if "upper" in ex:
                ex["upper"](bm, S, E, d, s)
        part("Arm" + side, S, upper)

        def fore(bm, E=E, W=W, d=d, s=s):
            tube(bm, [(E - d * 0.03, 0.035 * k, 0.037 * k), (E + d * 0.06, 0.042 * k, 0.04 * k), (W - d * 0.02, 0.027 * k, 0.023 * k), (W, 0.026 * k, 0.022 * k)], NL, fore_mat)
            # štíhlá ruka s nataženými prsty (otevřená dlaň podél těla)
            hk = 0.86 if fem else 1.0
            pal = [(W + d * 0.0, 0.016 * hk, 0.028 * hk), (W + d * 0.04 * hk, 0.017 * hk, 0.04 * hk), (W + d * 0.085 * hk, 0.014 * hk, 0.038 * hk)]
            tube(bm, pal, 10, hand, ref=V((0, -1, 0)))
            for f in range(4):
                y = (-0.026 + f * 0.017) * hk
                L = (0.07, 0.08, 0.075, 0.06)[f] * hk
                b = W + d * 0.085 * hk + V((0, y, 0))
                tube(bm, [(b, 0.008 * hk, 0.008 * hk), (b + d * L * 0.55 + V((-s * 0.006, 0, 0)), 0.0075 * hk, 0.0075 * hk), (b + d * L + V((-s * 0.016, 0, 0)), 0.006 * hk, 0.006 * hk),
                          (b + d * (L + 0.008) + V((-s * 0.02, 0, 0)), 0, 0)], 6, hand)
            t0 = W + d * 0.02 * hk + V((-s * 0.012, -0.03 * hk, 0))
            tube(bm, [(t0, 0.01 * hk, 0.01 * hk), (t0 + d * 0.035 * hk + V((-s * 0.012, -0.012, 0)), 0.008 * hk, 0.008 * hk), (t0 + d * 0.06 * hk + V((-s * 0.02, -0.012, 0)), 0, 0)], 6, hand)
            if "fore" in ex:
                ex["fore"](bm, E, W, d, s)
        part("Fore" + side, E, fore)

        P = V((s * j["legx"], 0, j["leg"]))
        K = V((s * (j["legx"] - 0.012), -0.004, j["knee"]))
        A = V((s * (j["legx"] - 0.018), 0.01, j["ankle"]))

        def thigh(bm, P=P, K=K, s=s):
            if fem:
                rs = [(P + V((0, 0, 0.07)), 0.088, 0.092), (P + V((s * 0.005, 0, -0.02)), 0.09, 0.09), (P.lerp(K, 0.5), 0.07, 0.072), (K, 0.05, 0.052), (K - V((0, 0, 0.04)), 0.044, 0.046)]
            else:
                rs = [(P + V((0, 0, 0.07)), 0.085, 0.09), (P, 0.086, 0.09), (P.lerp(K, 0.5), 0.074, 0.078), (K, 0.056, 0.058), (K - V((0, 0, 0.04)), 0.05, 0.052)]
            tube(bm, rs, NL, pants)
            if "thigh" in ex:
                ex["thigh"](bm, P, K, s)
        part("Leg" + side, P, thigh)

        def shin(bm, K=K, A=A, s=s):
            tube(bm, [(K + V((0, 0, 0.035)), 0.048, 0.05), (K - V((0, 0, 0.02)), 0.052, 0.055), (K.lerp(A, 0.3), 0.048, 0.056, [(math.pi, 0.8, 0.1)]), (A + V((0, 0, 0.07)), 0.032, 0.034)], NL, pants)
            bk = 0.88 if fem else 1.0
            top = ex.get("boot_top", 0.32)
            tube(bm, [(V((A.x, A.y, top)), 0.05 * bk, 0.054 * bk), (V((A.x, A.y, top - 0.02)), 0.048 * bk, 0.052 * bk), (A + V((0, 0, 0.02)), 0.038 * bk, 0.04 * bk),
                      (A + V((0, 0, -0.03)), 0.04 * bk, 0.044 * bk)], NL, boot)
            foot = [(V((A.x, A.y + 0.05, 0.04)), 0.038 * bk, 0.04), (V((A.x, A.y - 0.02, 0.045)), 0.042 * bk, 0.045), (V((A.x, A.y - 0.1 * bk, 0.035)), 0.042 * bk, 0.032),
                    (V((A.x, A.y - 0.19 * bk, 0.022)), 0.03 * bk, 0.02), (V((A.x, A.y - 0.235 * bk, 0.02)), 0.0, 0.0)]
            tube(bm, foot, 12, boot)
            tube(bm, [(V((A.x, A.y + 0.06, 0.008)), 0.04 * bk, 0.008), (V((A.x, A.y - 0.2 * bk, 0.008)), 0.03 * bk, 0.008)], 8, C("1E1612"))
            if "shin" in ex:
                ex["shin"](bm, K, A, s)
        part("Shin" + side, K, shin)


# ================================================================ stavba
def build(cls, fem):
    j = J[fem]
    Bt = body(fem)
    H = headt(fem)
    skin = C("F2CDB0" if fem else "E2B494")
    armor, armd = M("Armor"), M("ArmorDark")
    hair = C({("warrior", 0): "1A1414", ("warrior", 1): "2A1A1A", ("shaman", 0): "E8E8EC", ("shaman", 1): "1A1418",
              ("ninja", 0): "1A1A20", ("ninja", 1): "3A2A4A", ("cromer", 0): "0E0C12", ("cromer", 1): "D8D4E8"}[(cls, int(fem))])
    iris = {"warrior": "6A4A2A", "shaman": "4A8AB8", "ninja": "5A5A68", "cromer": "D040FF"}[cls]
    zs = [r["z"] for r in Bt.rows]

    def neck(bm):
        tube(bm, [(V((0, 0.006, 1.5)), 0.054 if not fem else 0.04, 0.052 if not fem else 0.039), (V((0, 0.008, 1.69 if not fem else 1.66)), 0.048 if not fem else 0.035, 0.046 if not fem else 0.034)], NL, skin)

    def cloth(T, grow=0.3, keep=0.85):
        return Table([dict(r, b={k: (a, w + grow, amp * keep) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in T.rows])

    def torso(bm):
        neck(bm)
        if cls == "warrior":
            CT = cloth(Bt, 0.2)
            # dlouhý kabát (spodní vrstva) – rozparky vpředu a vzadu, lem zlatý
            coat = Table([dict(z=1.12, w=0.15 if not fem else 0.14, df=0.098, db=0.1), dict(z=1.0, w=0.165 if not fem else 0.185, df=0.11, db=0.13), dict(z=0.35, w=0.25, df=0.17, db=0.2)])
            for (a0, a1) in ((0.18, math.pi - 0.14), (math.pi + 0.14, 2 * math.pi - 0.18)):
                surface_panel(bm, coat, [1.12, 1.0, 0.85, 0.7, 0.55, 0.42 if not fem else 0.3], a0, a1, 0.012, 0.01, C("7A1E24") if not fem else C("2A3A6A"), n=10, edge=C(GOLD))
            CT.loft(bm, [z for z in zs if z >= 1.07] + [1.6], NT, C("7A1E24") if not fem else C("2A3A6A"), off=0.012)
            # hladký tvarovaný kyrys: hrudní plát se zlatým lemem, pod ním dva břišní pláty
            z0, z1 = (1.22, 1.565) if not fem else (1.2, 1.525)
            CT.loft(bm, [z0] + [z for z in zs if z0 < z < z1] + [z1], NT, armor, off=0.026)
            CT.loft(bm, [z1 - 0.012, z1 + 0.006], NT, C(GOLD), off=0.03)
            CT.loft(bm, [z0 - 0.004, z0 + 0.012], NT, C(GOLD), off=0.03)
            for i, zz in enumerate((z0 - 0.05, z0 - 0.1) if not fem else (z0 - 0.05,)):
                CT.loft(bm, [zz - 0.022, zz + 0.022], NT, armd, off=0.03 - i * 0.003)
            # medailon uprostřed hrudi
            mc = surf(CT, z1 - 0.16 if not fem else z1 - 0.1, 0, 0.032)
            tube(bm, [(mc + V((0, 0.006, 0)), 0.028, 0.028), (mc + V((0, -0.004, 0)), 0.028, 0.028), (mc + V((0, -0.008, 0)), 0.018, 0.018)], 16, C(GOLD), ref=V((0, -1, 0)))
            ellipsoid(bm, mc + V((0, -0.008, 0)), (0.012, 0.005, 0.012), C(JADE), 10, 5)
            # vysoký límec se zlatým lemem
            tube(bm, [(V((0, 0.01, 1.53 if not fem else 1.5)), 0.1 if not fem else 0.082, 0.085 if not fem else 0.07), (V((0, 0.012, 1.63 if not fem else 1.6)), 0.075 if not fem else 0.06, 0.07 if not fem else 0.055)],
                 NT, armd, cap0=False, cap1=False)
            tube(bm, [(V((0, 0.012, 1.625 if not fem else 1.595)), 0.077 if not fem else 0.062, 0.072 if not fem else 0.057), (V((0, 0.012, 1.64 if not fem else 1.61)), 0.077 if not fem else 0.062, 0.072 if not fem else 0.057)],
                 NT, C(GOLD), cap0=False, cap1=False)
            # pás s nefritovou sponou + plátek v klíně
            Bt.loft(bm, [1.06, 1.11] if not fem else [1.12, 1.18], NT, C(DLEATHER), off=0.04 if not fem else 0.035)
            ellipsoid(bm, surf(Bt, 1.085 if not fem else 1.15, 0, 0.05), (0.03, 0.012, 0.024), C(JADE), 10, 6)
            sk = Table([dict(z=1.06, w=0.17 if not fem else 0.19, df=0.11, db=0.13), dict(z=0.8, w=0.2, df=0.14, db=0.15)])
            surface_panel(bm, sk, [1.06, 0.96, 0.88], -0.36, 0.36, 0.035, 0.01, armd, n=4, edge=C(GOLD))
            Bt.loft(bm, zs[:2] + [1.05], NT, C("2A2020"))
        elif cls == "shaman":
            CT = cloth(Bt, 0.35)
            CT.loft(bm, [z for z in zs if z >= 1.0] + [1.6], NT, C(SILK), off=0.01)
            # svrchní roucho (Armor) zavinuté – dvě poloviny přes sebe, dlouhé do země
            rob = Table([dict(z=1.58, w=0.13 if not fem else 0.11, df=0.07, db=0.08), dict(z=1.4, w=0.2 if not fem else 0.17, df=0.11 if not fem else 0.125, db=0.11),
                         dict(z=1.12, w=0.16 if not fem else 0.13, df=0.1 if not fem else 0.09, db=0.1), dict(z=0.98, w=0.18 if not fem else 0.19, df=0.11, db=0.13),
                         dict(z=0.04, w=0.32 if not fem else 0.3, df=0.24, db=0.3)])
            surface_panel(bm, rob, [1.58, 1.5, 1.4, 1.3, 1.2, 1.1, 1.0, 0.8, 0.6, 0.4, 0.2, 0.04], lambda z: 0.2 if z > 1.15 else 0.1, lambda z: 2 * math.pi - (0.55 if z > 1.15 else 0.2),
                          0.022, 0.01, armor, n=22, edge=C(GOLD))
            # dlouhý přední pruh (zlatě vyšívaný)
            surface_panel(bm, rob, [1.08, 0.85, 0.6, 0.35, 0.1], -0.16, 0.16, 0.034, 0.006, C(SILK), n=3, edge=C(GOLD))
            for zz in (0.9, 0.62, 0.34):
                ellipsoid(bm, surf(rob, zz, 0, 0.043), (0.02, 0.006, 0.026), C(JADE), 8, 5)
            # široký pás s vlajícími stuhami
            Bt.loft(bm, [1.08, 1.13, 1.18] if not fem else [1.12, 1.16, 1.2], NT, armd, off=0.05 if not fem else 0.045)
            for s in (-1, 1):
                b0 = surf(Bt, 1.13 if not fem else 1.16, math.pi + s * 0.45, 0.06)
                ribbon(bm, [b0, b0 + V((s * 0.06, 0.12, -0.15)), b0 + V((s * 0.02, 0.2, -0.45)), b0 + V((s * 0.1, 0.26, -0.8))], 0.05, armd, t=0.006, n=8)
            # stuha přes ramena (pibo) – plující oblouk za zády
            pts = [V((-0.34, 0.06, 0.95)), V((-0.3, 0.12, 1.35)), V((-0.2, 0.16, 1.55)), V((0, 0.18, 1.58)), V((0.2, 0.16, 1.55)), V((0.3, 0.12, 1.35)), V((0.36, 0.06, 0.95)), V((0.4, 0.02, 0.7))]
            strand(bm, pts, 0.045, 0.005, C("E8C8D8") if fem else C("B8D8E8"), n=4, taper=False)
        elif cls == "ninja":
            CT = cloth(Bt, 0.25, 0.95)
            Bt.loft(bm, zs[:3], NT, armd)
            CT.loft(bm, [z for z in zs if z >= 1.07] + [1.6], NT, armd, off=0.008)
            # křížové popruhy přes hruď s kovovými kroužky
            for s in (-1, 1):
                pts = [surf(CT, 1.52 - t * 0.38, s * (0.75 - 1.5 * t), 0.022) for t in [i / 10 for i in range(11)]]
                strand(bm, pts, 0.018, 0.006, C(DLEATHER), n=4, taper=False)
            ring = surf(CT, 1.33 if not fem else 1.31, 0, 0.03)
            tube(bm, [(ring + V((0, 0.004, 0)), 0.018, 0.018), (ring + V((0, -0.004, 0)), 0.018, 0.018)], 12, C("9AA0AA"), ref=V((0, -1, 0)))
            # šála: dlouhý jeden cíp přes rameno dozadu
            tube(bm, [(V((0, 0.01, 1.52 if not fem else 1.49)), 0.095 if not fem else 0.08, 0.085 if not fem else 0.072), (V((0, 0.01, 1.6 if not fem else 1.57)), 0.08 if not fem else 0.066, 0.074 if not fem else 0.062)],
                 NT, C("7A1A2A"))
            b0 = V((0.06, 0.07, 1.55 if not fem else 1.52))
            ribbon(bm, [b0, b0 + V((0.02, 0.1, -0.04)), b0 + V((0.03, 0.16, -0.3)), b0 + V((0.05, 0.17, -0.75))], 0.06, C("7A1A2A"), t=0.008, n=9)
            # obi + krátké šosy po stranách
            Bt.loft(bm, [1.04, 1.09, 1.14] if not fem else [1.1, 1.15, 1.2], NT, C("7A1A2A"), off=0.024)
            sk = Table([dict(z=1.06, w=0.165 if not fem else 0.185, df=0.11, db=0.125), dict(z=0.75, w=0.2 if not fem else 0.23, df=0.14, db=0.16)])
            for s in (-1, 1):
                surface_panel(bm, sk, [1.06, 0.94, 0.8 if not fem else 0.86], s * math.pi / 2 - 0.65, s * math.pi / 2 + 0.65, 0.01, 0.008, armd, n=5, edge=C("7A1A2A"))
            # malé vrhací hvězdice u pasu
            p = surf(Bt, 1.09 if not fem else 1.15, 1.0, 0.04)
            for k in range(4):
                a = k * math.pi / 2
                tube(bm, [(p, 0.006, 0.004), (p + V((math.cos(a) * 0.004, -0.0, math.sin(a) * 0.03)) + V((0.02 * math.cos(a) * 0, 0, 0)), 0, 0)], 4, C("9AA0AA"))
        else:
            CT = cloth(Bt, 0.22)
            Bt.loft(bm, zs[:3], NT, C("1A141E"))
            CT.loft(bm, [z for z in zs if z >= 1.07] + [1.6], NT, armor, off=0.016)
            # svítící vzor na hrudi (oblouky)
            for s in (-1, 1):
                pts = [surf(CT, 1.2 + 0.25 * t, s * (0.05 + 0.6 * math.sin(t * 2.4)), 0.022) for t in [i / 10 for i in range(11)]]
                strand(bm, pts, 0.008, 0.005, G("C040FF"), n=4, taper=False)
            # dlouhý kabát – vzadu až po kotníky, vpředu otevřený, asymetrický přehoz přes levé rameno
            coat = Table([dict(z=1.55, w=0.2 if not fem else 0.165, df=0.105, db=0.11), dict(z=1.12, w=0.165 if not fem else 0.145, df=0.105, db=0.11),
                          dict(z=0.98, w=0.18 if not fem else 0.19, df=0.12, db=0.14), dict(z=0.1, w=0.3, df=0.2, db=0.28)])
            surface_panel(bm, coat, [1.55, 1.4, 1.25, 1.12, 0.98, 0.75, 0.5, 0.28, 0.1], lambda z: 0.65 if z > 1.0 else 0.5, lambda z: 2 * math.pi - (0.65 if z > 1.0 else 0.5),
                          0.03, 0.01, C("24141E"), n=20, edge=G("8A20C0"))
            # přehoz přes levé rameno – splývá po zádech šikmo dolů
            b0 = V((0.17 if not fem else 0.14, 0.02, 1.58 if not fem else 1.55))
            for k in range(3):
                o = V((-k * 0.07, 0.03 * k, -0.02 * k))
                ribbon(bm, [b0 + o, b0 + o + V((-0.02, 0.1, -0.05)), b0 + o + V((-0.06, 0.16, -0.4)), b0 + o + V((-0.1 - k * 0.03, 0.18, -0.75 + k * 0.08))], 0.09, armd, t=0.008, n=9)
            Bt.loft(bm, [1.05, 1.1] if not fem else [1.12, 1.17], NT, C("0E0A10"), off=0.035)
            ellipsoid(bm, surf(Bt, 1.075 if not fem else 1.145, 0, 0.045), (0.026, 0.012, 0.03), G("C040FF"), 8, 5)
            tube(bm, [(V((0, 0.01, 1.53 if not fem else 1.5)), 0.12 if not fem else 0.1, 0.1 if not fem else 0.085), (V((0, 0.04, 1.62 if not fem else 1.59)), 0.14 if not fem else 0.12, 0.12 if not fem else 0.1)],
                 NT, C("24141E"), cap0=False, cap1=False)

    part("Torso", (0, 0, j["hip"]), torso)

    def head(bm):
        H.loft(bm, [r["z"] for r in H.rows], 28, skin, tip=(0, 0.006, H.rows[-1]["z"] + 0.01))
        face(bm, H, fem, skin, hair, iris, glow=(cls == "cromer"))
        top = H.rows[-1]["z"]
        if cls == "warrior":
            if not fem:   # vysoký culík se zlatou korunkou, dva prameny kolem tváře
                scalp(bm, H, hair, 1.8, 1.69, off=0.005, th=0.01)
                k0 = V((0, 0.02, top + 0.02))
                tube(bm, [(k0 + V((0, 0, -0.01)), 0.032, 0.03), (k0 + V((0, 0, 0.04)), 0.028, 0.026)], 12, hair)
                tube(bm, [(k0 + V((0, 0, 0.0)), 0.036, 0.034), (k0 + V((0, 0, 0.03)), 0.036, 0.034), (k0 + V((0, 0, 0.045)), 0.02, 0.02)], 12, C(GOLD))
                tube(bm, [(k0 + V((-0.06, 0, 0.025)), 0.004, 0.004), (k0 + V((0.06, 0, 0.025)), 0.004, 0.004)], 6, C(GOLD))
                lock(bm, k0 + V((0, 0.02, 0.03)), k0 + V((0, 0.12, 0.06)), k0 + V((0, 0.18, -0.2)), k0 + V((0, 0.16, -0.55)), hair, 0.05, 0.025)
                side_locks(bm, H, hair, 1.8, 0.2, 0.02, 1.0)
            else:         # polorozpuštěné dlouhé vlasy se sponou
                scalp(bm, H, hair, 1.8, 1.62, part_a=0.12)
                long_back(bm, H, hair, 9, 0.32, 1.7, 0.6, 0.06)
                side_locks(bm, H, hair, 1.78, 0.32, 0.03, 1.05)
                k0 = surf(H, 1.79, math.pi, 0.02)
                ellipsoid(bm, k0 + V((0, 0.02, 0.0)), (0.045, 0.03, 0.035), hair, 12, 7)
                hairpin(bm, k0 + V((0.0, 0.03, 0.01)), V((0.8, 0.2, 0.5)).normalized(), C(GOLD), C("C02A3A"))
        elif cls == "shaman":
            if not fem:   # bílé dlouhé vlasy, vysoká čapka (guan) a dlouhý knír s bradkou
                scalp(bm, H, hair, 1.8, 1.62)
                long_back(bm, H, hair, 7, 0.4, 1.7, 0.45, 0.06)
                g0 = V((0, 0.015, top - 0.0))
                tube(bm, [(g0 + V((0, 0, -0.01)), 0.045, 0.06), (g0 + V((0, 0, 0.08)), 0.04, 0.07), (g0 + V((0, 0, 0.1)), 0.0, 0.0)], 12, armd, ref=V((0, 0, 1)))
                tube(bm, [(g0 + V((-0.09, 0, 0.05)), 0.005, 0.005), (g0 + V((0.09, 0, 0.05)), 0.005, 0.005)], 6, C(GOLD))
                ellipsoid(bm, g0 + V((0, -0.06, 0.04)), (0.012, 0.008, 0.014), C(JADE), 8, 5)
                for s in (-1, 1):
                    m = surf(H, 1.695, s * 0.06, 0.008)
                    lock(bm, m, m + V((s * 0.03, -0.01, -0.01)), m + V((s * 0.05, -0.005, -0.06)), m + V((s * 0.055, 0.0, -0.14)), hair, 0.01, 0.006)
                c0 = surf(H, 1.65, 0, 0.004)
                lock(bm, c0 + V((0, 0.01, 0.015)), c0 + V((0, -0.01, -0.04)), c0 + V((0, -0.01, -0.12)), c0 + V((0, 0.0, -0.2)), hair, 0.03, 0.016)
            else:         # vysoký drdol s jehlicemi a dlouhé splývavé prameny
                scalp(bm, H, hair, 1.8, 1.62, part_a=0.0)
                b0 = V((0, 0.05, top + 0.04))
                ellipsoid(bm, b0, (0.07, 0.06, 0.055), hair, 16, 8)
                ellipsoid(bm, b0 + V((0, 0.02, 0.06)), (0.05, 0.045, 0.04), hair, 14, 7)
                for s in (-1, 1):
                    hairpin(bm, b0 + V((s * 0.04, 0, 0.02)), V((s * 0.9, -0.1, 0.4)).normalized(), C(GOLD), C(JADE))
                tube(bm, [(b0 + V((0, 0, -0.035)), 0.072, 0.062), (b0 + V((0, 0, -0.02)), 0.072, 0.062)], 14, C(GOLD))
                long_back(bm, H, hair, 5, 0.35, 1.7, 0.5, 0.05)
                side_locks(bm, H, hair, 1.79, 0.3, 0.024, 1.1)
                # závoj ze zadu – průsvitná stuha
                ribbon(bm, [b0 + V((0, 0.05, -0.02)), b0 + V((0, 0.12, -0.15)), b0 + V((0.02, 0.16, -0.5)), b0 + V((0.04, 0.18, -0.9))], 0.09, C("E8C8D8"), t=0.004, n=8)
        elif cls == "ninja":
            if not fem:   # kápě s dlouhými cípy, maska přes nos
                surface_panel(bm, H, [1.6 + i * 0.03 for i in range(9)] + [1.865], lambda z: 0.0 if z > 1.79 else (0.75 if z > 1.7 else 0.0),
                              lambda z: 2 * math.pi - (0.0 if z > 1.79 else (0.75 if z > 1.7 else 0.0)), 0.012, 0.008, armd, n=28)
                w, df, db, cx, cy, b, sq = H(top - 0.02)
                ellipsoid(bm, (cx, cy + 0.004, top - 0.02), (w + 0.018, (df + db) / 2 + 0.018, 0.035), armd, 16, 7)
                k0 = surf(H, 1.74, math.pi, 0.02)
                for t in range(2):
                    ribbon(bm, [k0, k0 + V(((t - 0.5) * 0.05, 0.08, -0.02)), k0 + V(((t - 0.5) * 0.12, 0.18, -0.12)), k0 + V(((t - 0.5) * 0.16, 0.24, -0.35))], 0.04, C("7A1A2A"), t=0.006, n=8)
                surface_panel(bm, H, [1.79, 1.81], 0, 2 * math.pi, 0.02, 0.006, C("7A1A2A"), n=28)
            else:         # dlouhý cop omotaný stuhou, ofina přes čelo
                scalp(bm, H, hair, 1.8, 1.64)
                for k in range(5):
                    a = -0.55 + k * 0.27
                    r = surf(H, 1.835, a, 0.012)
                    tip = surf(H, 1.755 - (k % 2) * 0.012, a + 0.2, 0.02)
                    lock(bm, r, r + V((0, -0.03, 0.0)), tip + V((0, -0.01, 0.03)), tip, hair, 0.024, 0.01)
                r = surf(H, 1.72, math.pi, 0.02)
                path = bezier(r, r + V((0, 0.06, -0.1)), r + V((0.02, 0.08, -0.4)), r + V((0.03, 0.06, -0.8)), 16)
                for i, p in enumerate(path[:-1]):
                    q = path[i + 1]
                    rr = 0.03 * (1 - 0.5 * i / 16)
                    ellipsoid(bm, p.lerp(q, 0.5) + V(((-1) ** i * rr * 0.3, 0, 0)), (rr, rr * 0.85, (q - p).length * 0.8), hair, 10, 6)
                    if i % 4 == 2:
                        tube(bm, [(p + V((0, 0, 0.004)), rr * 1.05, rr * 0.95), (p - V((0, 0, 0.008)), rr * 1.05, rr * 0.95)], 10, C("7A1A2A"))
                surface_panel(bm, H, [1.79, 1.805], 0, 2 * math.pi, 0.018, 0.005, C("7A1A2A"), n=28)
                surface_panel(bm, H, [1.62, 1.645, 1.67, 1.695, 1.71], -1.7, 1.7, 0.008, 0.006, armd, n=18)
        else:
            if not fem:   # dlouhé černé vlasy rozpuštěné, korunka z rohů
                scalp(bm, H, hair, 1.8, 1.6, part_a=0.0)
                long_back(bm, H, hair, 9, 0.33, 1.72, 0.55, 0.06)
                side_locks(bm, H, hair, 1.8, 0.32, 0.03, 0.95)
            else:         # stříbrné vlasy s ofinou přes oko, velmi dlouhé
                scalp(bm, H, hair, 1.8, 1.58, part_a=-0.35)
                for k in range(4):
                    a = -0.05 + k * 0.16
                    r = surf(H, 1.83, a, 0.012)
                    tip = surf(H, 1.69 - k * 0.012, a + 0.28, 0.022)
                    lock(bm, r, r + V((0, -0.05, -0.01)), tip + V((0, -0.02, 0.06)), tip, hair, 0.035, 0.014)
                long_back(bm, H, hair, 11, 0.27, 1.7, 0.8, 0.06)
                side_locks(bm, H, hair, 1.78, 0.42, 0.03, 1.1)
                for s in (-1, 1):   # svítící znaky pod očima
                    p = surf(H, 1.695, s * 0.5, 0.002)
                    strand(bm, [p + V((0, 0, 0.012)), p, p + V((s * 0.006, 0.002, -0.014))], 0.004, 0.002, G("C040FF"), n=4, taper=False)
            # koruna: dva dlouhé zahnuté rohy dozadu
            for s in (-1, 1):
                r = surf(H, 1.82, s * 0.6, 0.0)
                tube(bm, [(r, 0.018, 0.018), (r + V((s * 0.02, 0.04, 0.06)), 0.015, 0.015), (r + V((s * 0.03, 0.12, 0.1)), 0.011, 0.011), (r + V((s * 0.035, 0.22, 0.09)), 0.006, 0.006),
                          (r + V((s * 0.04, 0.28, 0.05)), 0, 0)], 10, C("1E141E"))
    part("Head", (0, 0, j["neck"]), head)

    # ------------------------------------------------------------ končetiny
    if cls == "warrior":
        def upper(bm, S, E, d, s):
            kk = 1.0 if not fem else 0.86   # dva hladké překrývající se ramenní pláty se zlatým lemem
            dome(bm, S + V((s * 0.012, 0, 0.03)), (0.092 * kk, 0.085 * kk, 0.06 * kk), armor, rot=roty(-s * 22), frac=0.4, th=0.009, flare=0.1, edge=C(GOLD))
            dome(bm, S + V((s * 0.03, 0, -0.03)), (0.086 * kk, 0.08 * kk, 0.05 * kk), armd, rot=roty(-s * 30), frac=0.3, th=0.008, flare=0.12, edge=C(GOLD))

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.06, 0.048, 0.046), (W - d * 0.01, 0.036, 0.032), (W + d * 0.012, 0.042, 0.038)], NL, armor)
            tube(bm, [(W - d * 0.012, 0.044, 0.04), (W + d * 0.004, 0.044, 0.04)], NL, C(GOLD))

        def shin(bm, K, A, s):
            dome(bm, K + V((0, -0.05, 0.0)), (0.045, 0.035, 0.04), armor, rot=rotx(90), frac=0.2, th=0.007, edge=C(GOLD))
        limbs(fem, C("7A1E24") if not fem else C("2A3A6A"), C("7A1E24") if not fem else C("2A3A6A"), skin, C("2A2020"), armd, dict(upper=upper, fore=fore, shin=shin, boot_top=0.4))
    elif cls == "shaman":
        def fore(bm, E, W, d, s):
            # velmi široké a dlouhé rukávy (visí pod ruku)
            tube(bm, [(E - d * 0.06, 0.058, 0.058), (E + d * 0.08, 0.09, 0.1), (W + d * 0.0, 0.13 if not fem else 0.115, 0.17 if not fem else 0.15),
                      (W + d * 0.06 + V((0, 0.04, 0)), 0.12 if not fem else 0.105, 0.17 if not fem else 0.15)], NL, armor, cap0=False, cap1=False)
            tube(bm, [(W + d * 0.055 + V((0, 0.04, 0)), 0.122 if not fem else 0.107, 0.172 if not fem else 0.152), (W + d * 0.07 + V((0, 0.04, 0)), 0.122 if not fem else 0.107, 0.172 if not fem else 0.152)],
                 NL, C(GOLD), cap0=False, cap1=False)
            if s > 0:   # růženec z nefritu na zápěstí
                for k in range(8):
                    a = k * math.pi / 4
                    ellipsoid(bm, W + d * 0.01 + V((math.cos(a) * 0.032, math.sin(a) * 0.028, 0)), (0.008, 0.008, 0.008), C(JADE), 6, 4)
        limbs(fem, armor, armor, skin, C(SILK), C("3A2A22"), dict(fore=fore, boot_top=0.2))
    elif cls == "ninja":
        def upper(bm, S, E, d, s):
            if s > 0:
                dome(bm, S + V((s * 0.02, 0, 0.035)), (0.075, 0.07, 0.05), C(DLEATHER), rot=roty(-s * 28), frac=0.3, th=0.008, flare=0.1)

        def fore(bm, E, W, d, s):
            for k in range(5):
                z = 0.02 + k * 0.042
                tube(bm, [(E + d * z, 0.044 - k * 0.003, 0.043 - k * 0.003), (E + d * (z + 0.028), 0.043 - k * 0.003, 0.042 - k * 0.003)], NL, C("B8B2A4"))

        def thigh(bm, P, K, s):
            if fem:   # popruh s pouzdrem na stehně
                z = P.lerp(K, 0.45).z
                tube(bm, [(V((P.x, P.y, z + 0.015)), 0.078, 0.08), (V((P.x, P.y, z - 0.01)), 0.077, 0.079)], NL, C(DLEATHER))
                box(bm, V((P.x + s * 0.06, P.y - 0.03, z - 0.02)), (0.02, 0.04, 0.08), C(DLEATHER), rot=rotz(-s * 30))

        def shin(bm, K, A, s):
            for k in range(5):
                z = K.z - 0.1 - k * 0.045
                tube(bm, [(V((K.x, K.y, z)), 0.056, 0.06), (V((K.x, K.y, z - 0.028)), 0.054, 0.058)], NL, C("B8B2A4"))
        limbs(fem, armd, armd, C("1A1A22"), armd, C("1A1A22"), dict(upper=upper, fore=fore, thigh=thigh, shin=shin, boot_top=0.16))
    else:
        def upper(bm, S, E, d, s):
            if s < 0:
                dome(bm, S + V((s * 0.03, 0, 0.05)), (0.1 if not fem else 0.085, 0.095 if not fem else 0.08, 0.07), armor, rot=roty(-s * 25), frac=0.35, th=0.01, flare=0.15, edge=G("8A20C0"))
                for k in range(2):
                    b = S + V((s * (0.05 + k * 0.035), (k - 0.5) * 0.06, 0.09))
                    tube(bm, [(b, 0.014, 0.014), (b + V((s * 0.05, 0.02, 0.05)), 0.01, 0.01), (b + V((s * 0.08, 0.06, 0.06)), 0, 0)], 8, C("1E141E"))

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.05, 0.05, 0.048), (W - d * 0.01, 0.036, 0.032), (W + d * 0.015, 0.044, 0.04)], NL, armd if s > 0 else armor)
            if s < 0:
                for k in range(3):
                    p = E + d * (0.08 + k * 0.045)
                    tube(bm, [(p, 0.045, 0.043), (p + d * 0.006, 0.045, 0.043)], NL, G("C040FF"))
        limbs(fem, C("1A141E"), C("1A141E"), C("120E14"), C("1A141E"), C("120E14"), dict(upper=upper, fore=fore, boot_top=0.44))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    run_variant("D", build, argv)
