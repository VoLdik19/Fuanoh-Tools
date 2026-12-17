"""v0.23.0: návrhy bossů – 3 varianty (A/B/C) pro každého, jen náhledy na výběr (do hry zatím nejdou).

    blender -b -P Tools/blender/mobs/bosses.py -- [--only boss_orc_warlord]
    python Tools/blender/mobs/boss_sheet.py      → previews/bosses/<boss>.png (A | B | C)
Základ = model frakce (humans.py) nebo zvířete (beasts.py), varianty přidávají výzdobu jako díly „Deco*“.
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import humans as hm
from humans import *
import beasts as bs

PREV = os.path.normpath(os.path.join(HERE, "..", "previews", "bosses", "tiles"))
_deco = [0]


def deco(build, origin=(0, 0, 0)):
    _deco[0] += 1
    part("Deco%d" % _deco[0], origin, build)


def horns(bm, base, s, mat, k=1.0, up=1.0):
    tube(bm, [(base, 0.05 * k, 0.05 * k), (base + V((s * 0.12, 0.02, 0.06 * up)) * k, 0.04 * k, 0.04 * k), (base + V((s * 0.2, 0.08, 0.18 * up)) * k, 0.028 * k, 0.028 * k),
              (base + V((s * 0.18, 0.14, 0.32 * up)) * k, 0.014 * k, 0.014 * k), (base + V((s * 0.12, 0.12, 0.4 * up)) * k, 0, 0)], 10, mat)


def cape(bm, mat, edge=None, w=0.3, low=0.2, rag=True):
    cp = Table([dict(z=1.38, w=w - 0.04, df=0.12, db=0.15), dict(z=0.9, w=w, df=0.14, db=0.22), dict(z=low, w=w + 0.05, df=0.16, db=0.3)])
    surface_panel(bm, cp, [1.38, 1.2, 1.0, 0.8, 0.6, 0.4, low], 1.15, 2 * math.pi - 1.15, 0.03, 0.012, mat, n=16, edge=edge)
    if rag:
        for k in range(7):
            a = 1.15 + (2 * math.pi - 2.3) * (k + 0.5) / 7
            p = surf(cp, low, a, 0.035)
            tube(bm, [(p + V((0, 0, 0.03)), 0.06, 0.012), (p + V((0, 0, -0.08 - (k % 2) * 0.06)), 0, 0)], 4, mat, ref=V((0, 0, 1)))


def skulls_belt(bm, n=5, z=0.9, r=0.22):
    for k in range(n):
        a = -1.0 + 2.0 * k / (n - 1)
        p = V((math.sin(a) * r, -math.cos(a) * r * 0.75, z - 0.06))
        ellipsoid(bm, p, (0.04, 0.04, 0.045), C(BONE), 10, 6)
        for s in (-1, 1):
            ellipsoid(bm, p + V((s * 0.014, -0.034, 0.006)), (0.01, 0.005, 0.01), C("140C0A"), 6, 4)


def flames(bm, c, col, n=7, r=0.1, h=0.22):
    for k in range(n):
        a = k * 2 * math.pi / n
        b = V(c) + V((math.cos(a) * r, math.sin(a) * r, 0))
        tube(bm, [(b, 0.035, 0.035), (b + V((math.cos(a) * 0.02, math.sin(a) * 0.02, h * (0.6 + 0.4 * ((k * 7) % 3) / 2))), 0, 0)], 6, G(col))


def crystal(bm, base, d, ln, w, col):
    d = V(d).normalized()
    tube(bm, [(V(base), w, w), (V(base) + d * ln * 0.75, w * 0.9, w * 0.9), (V(base) + d * ln, 0, 0)], 6, G(col) if col.startswith("G") is False and False else col, sm=False)


# ================================================================ varianty
def orc_warlord(v):
    hm.build("mob_orc")
    if v == "A":   # těžká železná zbroj, rohatá přilba, plášť s trofejemi
        def d(bm):
            hm.cap(bm, vb.head_table(False), 1.66, 0.035, C(IRON))
            for s in (-1, 1):
                horns(bm, V((s * 0.15, 0.0, 1.78)), s, C(BONE), 1.3)
            cape(bm, C("6A1410"), edge=C(GOLD))
            skulls_belt(bm, z=0.92, r=0.25)
        deco(d)
    elif v == "B":  # berserkr: válečné barvy, řetězy, obří číro, kostěné nárameníky
        def d(bm):
            for k in range(12):
                t = k / 11
                p = V((0, -0.14 + t * 0.32, 1.9 - (t - 0.35) ** 2 * 0.4))
                tube(bm, [(p, 0.03, 0.05), (p + V((0, 0.05, 0.14)), 0.02, 0.03), (p + V((0, 0.1, 0.22)), 0, 0)], 6, C("A82A20"), ref=V((0, 1, 0)))
            for s in (-1, 1):   # řetězy přes hruď
                for k in range(9):
                    t = k / 8
                    p = V((s * (0.25 - 0.5 * t), -0.2 + abs(0.5 - t) * 0.04, 1.32 - t * 0.38))
                    tube(bm, [(p, 0.018, 0.018), (p + V((0.015, -0.01, -0.02)), 0.018, 0.018)], 6, C(IRON))
                b = V((s * 0.34, 0.0, 1.38))
                for k in range(3):
                    tube(bm, [(b + V((0, (k - 1) * 0.07, 0)), 0.03, 0.03), (b + V((s * 0.08, (k - 1) * 0.08, 0.18)), 0, 0)], 6, C(BONE))
            for s in (-1, 1):   # rudé pruhy přes oči
                strand(bm, [V((s * 0.05, -0.17, 1.6)), V((s * 0.13, -0.15, 1.58)), V((s * 0.18, -0.1, 1.54))], 0.03, 0.006, G("FF3020"), n=4)
        deco(d)
    else:           # vojevůdce s praporem na zádech a lebkovou korunou
        def d(bm):
            tube(bm, [(V((0, 0.22, 0.9)), 0.02, 0.02), (V((0, 0.24, 2.45)), 0.02, 0.02)], 8, C("4A3020"))
            surface_panel(bm, Table([dict(z=2.4, w=0.25, df=0.02, db=0.02, cy=0.25), dict(z=1.75, w=0.25, df=0.02, db=0.02, cy=0.25)]), [2.4, 2.2, 2.0, 1.75], -0.5, 0.5, 0.0, 0.01, C("8A1810"), n=4)
            ellipsoid(bm, V((0, 0.22, 2.1)), (0.09, 0.03, 0.1), C(BONE), 10, 6)
            for k in range(7):
                a = (k - 3) * 0.42
                p = V((math.sin(a) * 0.16, -math.cos(a) * 0.15, 1.83))
                tube(bm, [(p, 0.025, 0.025), (p + V((math.sin(a) * 0.02, -math.cos(a) * 0.02, 0.12 - abs(k - 3) * 0.02)), 0, 0)], 6, C(BONE))
            skulls_belt(bm, n=3, z=1.42, r=0.16)
        deco(d)


def bestial_captain(v):
    hm.build("mob_bestial")
    if v == "A":   # lebka býka s obřími rohy, kožešinový plášť
        def d(bm):
            for s in (-1, 1):
                horns(bm, V((s * 0.18, 0.0, 1.76)), s, C("2A2420"), 1.7, up=0.6)
            cape(bm, C("5A4632"), w=0.33, low=0.3)
        deco(d)
    elif v == "B":  # vlčí kůže přes hlavu, svítící oči šelmy, drápy na ramenou
        def d(bm):
            ellipsoid(bm, V((0, 0.02, 1.78)), (0.2, 0.24, 0.12), C("4A4A50"), 16, 9)
            tube(bm, [(V((0, -0.14, 1.76)), 0.11, 0.08), (V((0, -0.28, 1.72)), 0.07, 0.05), (V((0, -0.34, 1.7)), 0, 0)], 12, C("4A4A50"))
            for s in (-1, 1):
                bs.eye(bm, V((s * 0.07, -0.22, 1.78)), s, r=0.025, glow="FFD020")
                tube(bm, [(V((s * 0.12, 0.0, 1.88)), 0.04, 0.02), (V((s * 0.15, 0.02, 1.98)), 0, 0)], 6, C("4A4A50"))
                for k in range(3):
                    b = V((s * 0.32, -0.04 + k * 0.05, 1.42))
                    tube(bm, [(b, 0.015, 0.015), (b + V((s * 0.03, -0.04, -0.05)), 0, 0)], 6, C(BONE))
            cape(bm, C("4A4A50"), w=0.32, low=0.35)
        deco(d)
    else:           # parohy, kostěné pláty, totem na zádech
        def d(bm):
            for s in (-1, 1):
                b = V((s * 0.14, 0.02, 1.8))
                tube(bm, [(b, 0.03, 0.03), (b + V((s * 0.12, 0.05, 0.2)), 0.022, 0.022), (b + V((s * 0.18, 0.1, 0.42)), 0, 0)], 8, C(BONE))
                for k in range(3):
                    q = b + V((s * (0.06 + k * 0.04), 0.03 + k * 0.025, 0.1 + k * 0.1))
                    tube(bm, [(q, 0.014, 0.014), (q + V((s * 0.06, -0.04, 0.08)), 0, 0)], 6, C(BONE))
            for k in range(5):
                p = V((0, 0.22, 1.0 + k * 0.22))
                ellipsoid(bm, p, (0.08, 0.06, 0.09), C(BONE) if k % 2 else C("8A2A1A"), 10, 6)
        deco(d)


def nevreth_lord(v):
    hm.build("mob_nevreth")
    if v == "A":   # koruna s fialovými plameny, roztrhaný plášť
        def d(bm):
            for k in range(8):
                a = k * math.pi / 4
                p = V((math.sin(a) * 0.19, -math.cos(a) * 0.19, 1.86))
                tube(bm, [(p, 0.025, 0.025), (p + V((0, 0, 0.1)), 0, 0)], 6, C(GOLD))
            flames(bm, (0, 0, 1.92), "B060FF", n=8, r=0.12, h=0.25)
            cape(bm, C("2A1A36"), edge=G("8A30D0"))
        deco(d)
    elif v == "B":  # kápě nad helmou, plovoucí runy kolem
        def d(bm):
            HH = scaled(vb.head_table(False), 1.3, 1.3)
            surface_panel(bm, HH, [1.46, 1.56, 1.66, 1.76, 1.86, 1.92], 0.8, 2 * math.pi - 0.8, 0.03, 0.012, C("1A1424"), n=22)
            for k in range(6):
                a = k * math.pi / 3
                p = V((math.cos(a) * 0.55, math.sin(a) * 0.55, 1.2 + 0.1 * math.sin(a * 2)))
                tube(bm, [(p + V((0, 0, -0.05)), 0.012, 0.012), (p + V((0, 0, 0.05)), 0.012, 0.012)], 6, G("C070FF"))
                tube(bm, [(p + V((-0.03, 0, 0.0)), 0.012, 0.012), (p + V((0.03, 0, 0.02)), 0.012, 0.012)], 6, G("C070FF"))
            cape(bm, C("1A1424"), w=0.34, low=0.08)
        deco(d)
    else:           # rytíř s obřími ostny a štítem z kostí
        def d(bm):
            for s in (-1, 1):
                for k in range(3):
                    b = V((s * 0.36, (k - 1) * 0.08, 1.45))
                    tube(bm, [(b, 0.035, 0.035), (b + V((s * 0.12, 0.02, 0.2 + (1 - abs(k - 1)) * 0.08)), 0, 0)], 8, C("2A2430"))
            for k in range(6):
                p = V((0, 0.22, 1.35 - k * 0.1))
                tube(bm, [(p, 0.03, 0.03), (p + V((0, 0.12, 0.04)), 0, 0)], 6, C("2A2430"))
            cape(bm, C("3A1A2A"), edge=C("1A161C"), rag=True)
        deco(d)


def mine_lord(v):
    hm.build("mob_miner")
    if v == "A":   # král dolů: zbroj obrostlá rudou, koruna s lampami
        def d(bm):
            for k in range(5):
                a = (k - 2) * 0.5
                p = V((math.sin(a) * 0.18, -math.cos(a) * 0.16, 1.85))
                tube(bm, [(p, 0.02, 0.02), (p + V((0, 0, 0.08)), 0.02, 0.02)], 6, C(IRON))
                ellipsoid(bm, p + V((0, 0, 0.1)), (0.025, 0.025, 0.03), G("FFD070"), 8, 5)
            for k in range(9):
                a = k * 0.7
                p = V((math.sin(a) * 0.24, -math.cos(a) * 0.17, 1.0 + (k % 3) * 0.12))
                hm_rock(bm, p, 0.05 + (k % 2) * 0.02, k)
        deco(d)
    elif v == "B":  # obr s krystaly rostoucími ze zad
        def d(bm):
            for k in range(7):
                a = (k - 3) * 0.35
                b = V((math.sin(a) * 0.15, 0.2, 1.1 + abs(k - 3) * 0.05))
                tube(bm, [(b, 0.05, 0.05), (b + V((math.sin(a) * 0.15, 0.18, 0.35 - abs(k - 3) * 0.05)) * 0.75, 0.045, 0.045), (b + V((math.sin(a) * 0.15, 0.18, 0.35 - abs(k - 3) * 0.05)), 0, 0)],
                     6, G("60D0FF") if k % 2 else G("B060FF"), sm=False)
        deco(d)
    else:           # dozorce s vrtákovou helmou a bičem
        def d(bm):
            tube(bm, [(V((0, -0.02, 1.8)), 0.17, 0.17), (V((0, -0.02, 1.9)), 0.12, 0.12), (V((0, -0.02, 2.05)), 0.05, 0.05), (V((0, -0.02, 2.15)), 0, 0)], 12, C(IRON))
            for k in range(4):
                z = 1.88 + k * 0.06
                tube(bm, [(V((0, -0.02, z)), 0.15 - k * 0.03, 0.15 - k * 0.03), (V((0, -0.02, z + 0.012)), 0.15 - k * 0.03, 0.15 - k * 0.03)], 12, C(GOLD))
            pts = [V((0.32, -0.1, 0.9)), V((0.4, -0.2, 0.6)), V((0.3, -0.3, 0.35)), V((0.15, -0.35, 0.2)), V((0.0, -0.3, 0.12))]
            strand(bm, pts, 0.02, 0.02, C(DLEATHER), n=5)
            cape(bm, C("4A2A1A"), w=0.3, low=0.5)
        deco(d)


def hm_rock(bm, p, r, seed):
    bs.rock(bm, p, (r, r * 0.8, r * 0.9), C("6A4A8A"), seed=seed, n=5)


def wolf_king(v):
    if v == "A":   # černý vůdce s ostnatou hřívou a žhnoucími runami
        L.PREVIEW["Fur"] = (0.14, 0.13, 0.15)
        bs.wolf()

        def d(bm):
            for k in range(9):
                t = k / 8
                p = V((0, -0.62 + t * 0.9, 1.08 - t * 0.2 - (0.1 if t > 0.5 else 0)))
                tube(bm, [(p, 0.03, 0.05), (p + V((0, 0.06, 0.16 - t * 0.08)), 0, 0)], 6, C("2A2A30"), ref=V((0, 1, 0)))
            for k in range(4):
                p = V((0.22, -0.3 + k * 0.2, 0.75))
                tube(bm, [(p + V((0, 0, -0.04)), 0.01, 0.01), (p + V((0, 0.03, 0.04)), 0.01, 0.01)], 5, G("40C0FF"))
                tube(bm, [(p * V((-1, 1, 1)) + V((0, 0, -0.04)), 0.01, 0.01), (p * V((-1, 1, 1)) + V((0, 0.03, 0.04)), 0.01, 0.01)], 5, G("40C0FF"))
        deco(d)
    elif v == "B":  # šedý vlk s kostěnou korunou a zbrojí z lebek
        L.PREVIEW["Fur"] = (0.58, 0.56, 0.54)
        bs.wolf()

        def d(bm):
            for k in range(5):
                a = (k - 2) * 0.45
                p = V((math.sin(a) * 0.12, -0.95 - math.cos(a) * 0.02, 1.12))
                tube(bm, [(p, 0.02, 0.02), (p + V((math.sin(a) * 0.03, 0.02, 0.12 - abs(k - 2) * 0.025)), 0, 0)], 6, C(BONE))
            bs.rock(bm, V((0, -0.1, 0.96)), (0.16, 0.24, 0.05), C(BONE), seed=3, n=6)
            for s in (-1, 1):
                ellipsoid(bm, V((s * 0.22, -0.45, 0.82)), (0.05, 0.07, 0.06), C(BONE), 10, 6)
        deco(d)
    else:           # přízračný vlk s plamennou hřívou
        L.PREVIEW["Fur"] = (0.3, 0.42, 0.58)
        bs.wolf()

        def d(bm):
            for k in range(10):
                t = k / 9
                p = V((0, -0.7 + t * 0.95, 1.0 - t * 0.15))
                for sx in (-1, 0, 1):
                    q = p + V((sx * 0.09, 0, -abs(sx) * 0.04))
                    tube(bm, [(q, 0.06, 0.05), (q + V((sx * 0.06, 0.1, 0.26 - t * 0.1)), 0, 0)], 6, G("60E0FF"), ref=V((0, 1, 0)))
            tube(bm, [(V((0, 1.05, 0.5)), 0.05, 0.05), (V((0, 1.15, 0.6)), 0, 0)], 6, G("60E0FF"))
        deco(d)


def rock_ape(v):
    L.PREVIEW["Fur"] = {"A": (0.45, 0.42, 0.4), "B": (0.32, 0.36, 0.26), "C": (0.18, 0.15, 0.15)}[v]
    bs.ape()
    if v == "A":   # krystalové hroty z ramen a hřbetu
        def d(bm):
            for k, (x, z, ln) in enumerate([(-0.4, 1.95, 0.45), (0.4, 1.95, 0.45), (-0.2, 1.75, 0.35), (0.2, 1.75, 0.35), (0, 1.55, 0.3), (-0.6, 1.7, 0.3), (0.6, 1.7, 0.3)]):
                b = V((x, 0.3, z))
                tube(bm, [(b, 0.06, 0.06), (b + V((x * 0.4, 0.25, ln)) * 0.75, 0.05, 0.05), (b + V((x * 0.4, 0.25, ln)), 0, 0)], 6, G("60D0FF"), sm=False)
        deco(d)
    elif v == "B":  # mechem obrostlý, na zádech roste strom
        def d(bm):
            tube(bm, [(V((0.1, 0.35, 1.7)), 0.06, 0.06), (V((0.15, 0.4, 2.2)), 0.04, 0.04), (V((0.1, 0.42, 2.5)), 0.03, 0.03)], 8, C("5A3A22"))
            for k in range(5):
                a = k * 1.25
                ellipsoid(bm, V((0.1 + math.cos(a) * 0.18, 0.42 + math.sin(a) * 0.12, 2.45 + (k % 2) * 0.1)), (0.2, 0.18, 0.15), C("3A7A2A"), 10, 6)
            for k in range(8):
                a = k * 0.8
                ellipsoid(bm, V((math.sin(a) * 0.45, 0.1 + math.cos(a) * 0.3, 1.5 + (k % 3) * 0.15)), (0.14, 0.1, 0.05), C("4A8A30"), 8, 5)
        deco(d)
    else:           # lávový: žhnoucí praskliny po celém těle
        def d(bm):
            for k in range(10):
                a = k * 0.63
                z = 1.1 + (k % 5) * 0.16
                b = V((math.sin(a) * 0.62, -math.cos(a) * 0.45, z))
                bs.crack(bm, [b, b + V((0.03, 0.0, 0.1)), b + V((-0.02, 0.0, 0.2))], "FF5010", 0.022)
            flames(bm, (0, -0.1, 2.15), "FF6A10", n=6, r=0.12, h=0.2)
        deco(d)


def temple_boss(v):
    L.PREVIEW["Fur"] = {"A": (0.22, 0.18, 0.22), "B": (0.5, 0.42, 0.3), "C": (0.16, 0.14, 0.2)}[v]
    bs.golem()
    if v == "A":   # rohatý kolos s runovou obručí kolem pasu
        def d(bm):
            for s in (-1, 1):
                horns(bm, V((s * 0.18, -0.14, 2.45)), s, C(BONE), 2.2)
            for k in range(10):
                a = k * 2 * math.pi / 10
                ellipsoid(bm, V((math.cos(a) * 0.62, math.sin(a) * 0.5 - 0.02, 1.15)), (0.05, 0.05, 0.05), G("FF3A10"), 8, 5)
        deco(d)
    elif v == "B":  # okřídlená chrámová socha se svatozáří
        def d(bm):
            for s in (-1, 1):
                for k in range(4):
                    b = V((s * 0.35, 0.4, 2.0 - k * 0.12))
                    tube(bm, [(b, 0.08, 0.02), (b + V((s * (0.5 + k * 0.1), 0.25, 0.35 - k * 0.2)), 0.06, 0.015), (b + V((s * (0.9 + k * 0.12), 0.3, 0.3 - k * 0.3)), 0, 0)], 4, C("8A7A5A"), ref=V((0, 1, 0)))
            tube(bm, [(V((0, 0.12, 2.75)), 0.42, 0.42), (V((0, 0.14, 2.75)), 0.42, 0.42)], 24, G("FFD060"), cap0=False, cap1=False, ref=V((0, 1, 0)))
            tube(bm, [(V((0, 0.12, 2.75)), 0.37, 0.37), (V((0, 0.14, 2.75)), 0.37, 0.37)], 24, G("FFD060"), cap0=False, cap1=False, ref=V((0, 1, 0)))
        deco(d)
    else:           # kápě a řetězy, plovoucí pečetní kameny
        def d(bm):
            HH = Table([dict(z=2.15, w=0.36, df=0.34, db=0.34), dict(z=2.5, w=0.36, df=0.34, db=0.36), dict(z=2.75, w=0.2, df=0.18, db=0.24), dict(z=2.85, w=0.05, df=0.05, db=0.08)])
            surface_panel(bm, HH, [2.15, 2.3, 2.45, 2.6, 2.75, 2.85], 0.75, 2 * math.pi - 0.75, 0.0, 0.02, C("2A1A2A"), n=20)
            for k in range(4):
                a = k * math.pi / 2 + 0.4
                p = V((math.cos(a) * 1.0, math.sin(a) * 0.8, 1.6 + 0.2 * math.sin(a * 3)))
                bs.rock(bm, p, (0.1, 0.1, 0.14), C("3A3040"), seed=k)
                ellipsoid(bm, p + V((0, -0.09, 0)), (0.03, 0.01, 0.04), G("FF3A10"), 6, 4)
            for s in (-1, 1):
                for k in range(8):
                    p = V((s * (0.6 - k * 0.07), -0.4 - k * 0.01, 1.85 - k * 0.11))
                    tube(bm, [(p, 0.022, 0.022), (p + V((0.02, -0.01, -0.03)), 0.022, 0.022)], 6, C(IRON))
        deco(d)


def sand_colossus(v):
    """v0.24.0: světový boss Přístavu Kaleth – písečný kolos (tělo golema z pískovce)."""
    L.PREVIEW["Fur"] = {"A": (0.78, 0.64, 0.42), "B": (0.7, 0.56, 0.38), "C": (0.66, 0.54, 0.36)}[v]
    bs.golem({"A": "40D8E8", "B": "FFB040", "C": "FFE070"}[v])
    H = V((0, -0.14, 2.15))
    if v == "A":   # pouštní faraon: pruhovaný šátek nemes, zlatý límec, z pěstí se sype písek
        def d(bm):
            for k in range(11):
                a = math.pi * 0.42 + k * math.pi * 1.16 / 10     # 0 = obličej (-Y), π = týl – předek zůstává volný
                c, sn = math.sin(a), -math.cos(a)
                p0 = H + V((c * 0.25, sn * 0.23 - 0.02, 0.4))
                p1 = H + V((c * 0.34, sn * 0.3, 0.05))
                p2 = H + V((c * 0.44, sn * 0.34 + 0.06, -0.3))
                tube(bm, [(p0, 0.07, 0.03), (p1, 0.09, 0.03), (p2, 0.1, 0.03)], 4, C("D8A830") if k % 2 else C("2A5A9A"), ref=V((0, 0, 1)))
            tube(bm, [(H + V((0, 0.0, 0.42)), 0.3, 0.28), (H + V((0, 0.0, 0.5)), 0.24, 0.22), (H + V((0, 0.02, 0.56)), 0.0, 0.0)], 12, C("D8A830"))
            ellipsoid(bm, H + V((0, -0.29, 0.44)), (0.05, 0.03, 0.08), G("40D8E8"), 8, 5)
            for k in range(14):
                a = k * 2 * math.pi / 14
                ellipsoid(bm, V((math.cos(a) * 0.62, math.sin(a) * 0.42 - 0.06, 1.98)), (0.1, 0.08, 0.05), C("D8A830") if k % 2 else C("2A5A9A"), 8, 4)
            ellipsoid(bm, V((0, -0.52, 1.9)), (0.14, 0.05, 0.11), C("D8A830"), 10, 6)
            for s in (-1, 1):
                for k in range(5):
                    p = V((s * 0.79 + (k - 2) * 0.03, -0.15 + (k % 2) * 0.05, 0.62))
                    tube(bm, [(p, 0.025, 0.025), (p + V((0.01 * k - 0.02, 0.0, -0.45 - (k % 3) * 0.12)), 0.0, 0.0)], 4, C("E0C890"))
        deco(d)
    elif v == "B":  # zasypaný strážce: písečné duny na ramenou a zádech, zlaté obruče, rozbitý sluneční kotouč
        def d(bm):
            for (x, y, z, rx, rz, sd) in [(-0.6, 0.1, 2.05, 0.32, 0.12, 1), (0.6, 0.1, 2.05, 0.32, 0.12, 2), (0, 0.42, 1.8, 0.5, 0.22, 3), (0.2, 0.45, 1.45, 0.3, 0.15, 4)]:
                bs.rock(bm, V((x, y, z)), (rx, rx * 0.8, rz), C("E0C690"), seed=sd, n=7)
            for s in (-1, 1):
                for z in (1.6, 1.25):
                    tube(bm, [(V((s * 0.79, -0.05, z - 0.04)), 0.25, 0.24), (V((s * 0.79, -0.05, z + 0.04)), 0.25, 0.24)], 10, C("C89830"), cap0=False, cap1=False)
            for k in range(9):
                a = math.pi * (0.1 + 0.8 * k / 8)
                p = H + V((math.cos(a) * 0.5, 0.2, 0.2 + math.sin(a) * 0.5))
                tube(bm, [(H + V((math.cos(a) * 0.2, 0.2, 0.2 + math.sin(a) * 0.2)), 0.04, 0.02), (p, 0.06, 0.02), (p + V((math.cos(a) * 0.12, 0, math.sin(a) * 0.12)), 0.0, 0.0)], 4, C("D8A830"), ref=V((0, 1, 0)))
            tube(bm, [(H + V((0, 0.19, 0.2)), 0.22, 0.22), (H + V((0, 0.23, 0.2)), 0.22, 0.22)], 16, G("FFB040"), ref=V((0, 1, 0)))
        deco(d)
    else:           # písečná bouře: prstence víření kolem trupu, prachové hroty na ramenou
        def d(bm):
            for k, (z, tilt, r) in enumerate(((1.35, 0.18, 0.95), (1.75, -0.22, 1.05), (2.15, 0.12, 0.85))):
                n = 18
                for i in range(n):
                    if i % 6 == 5:
                        continue
                    a0, a1 = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
                    def P(a):
                        return V((math.cos(a) * r, math.sin(a) * r * 0.85, z + math.sin(a) * tilt * r))
                    tube(bm, [(P(a0), 0.05, 0.03), (P(a1), 0.05, 0.03)], 4, C("D8BE8E") if i % 2 else C("C8A878"))
            for s in (-1, 1):
                for k in range(4):
                    b = V((s * (0.55 + k * 0.08), 0.05 + k * 0.05, 2.05))
                    tube(bm, [(b, 0.07, 0.07), (b + V((s * 0.18, 0.12, 0.35 - k * 0.05)), 0.0, 0.0)], 5, C("B89868"))
            flames(bm, (0, -0.1, 2.62), "FFE070", n=5, r=0.1, h=0.18)
        deco(d)


BOSSES = {"boss_orc_warlord": (orc_warlord, (0.25, 0.08, 0.05)), "boss_bestial_captain": (bestial_captain, (0.3, 0.12, 0.1)),
          "boss_nevreth": (nevreth_lord, (0.22, 0.18, 0.28)), "boss_mine": (mine_lord, (0.3, 0.2, 0.22)),
          "boss_wolf_king": (wolf_king, None), "boss_rock_ape": (rock_ape, None), "boss_temple": (temple_boss, None),
          "boss_sand_colossus": (sand_colossus, None)}


def render_beast(name):
    import beasts
    beasts.PREV = PREV
    beasts.render(name)


CHOSEN = {"boss_orc_warlord": "A", "boss_bestial_captain": "B", "boss_nevreth": "A", "boss_mine": "B",
          "boss_wolf_king": "A", "boss_rock_ape": "A", "boss_temple": "A",
          "boss_sand_colossus": "A"}   # v0.23.1: výběr uživatele; v0.24.0 písečný kolos zatím A (návrh), čeká na výběr

GAME_PATH = {"boss_wolf_king": ("Animals", "boss_wolf_king"), "boss_rock_ape": ("Animals", "boss_rock_ape"), "boss_temple": ("Animals", "temple_boss"),
             "boss_sand_colossus": ("Animals", "boss_sand_colossus")}
TARGETS = (("Head", "Torso"), ("Head", "Neck", "Body"), ("Head", "Body"))


def merge_decos():
    """Ozdoby (Deco*) se rozdělí na samostatné kusy a každý se připojí k nejbližšímu dílu z povolených cílů (hlava / krk / trup),
    takže se hýbe s animací a hra nepotřebuje žádné nové díly."""
    import bmesh as _bm
    from mathutils import kdtree
    decos = [o for o in PARTS if o.name.startswith("Deco")]
    keep = [o for o in PARTS if not o.name.startswith("Deco")]
    names = {o.name for o in PARTS}
    tg = next(t for t in TARGETS if all(n in names for n in t))
    targets = [o for o in PARTS if o.name in tg]
    trees = []
    for o in targets:
        kd = kdtree.KDTree(len(o.data.vertices))
        for i, v in enumerate(o.data.vertices):
            kd.insert(o.matrix_world @ v.co, i)
        kd.balance(); trees.append((o, kd))
    for d in decos:
        bpy.ops.object.select_all(action="DESELECT")
        d.select_set(True); bpy.context.view_layer.objects.active = d
        bpy.ops.mesh.separate(type="LOOSE")
        pieces = [o for o in bpy.context.selected_objects]
        for pc in pieces:
            c = sum((pc.matrix_world @ v.co for v in pc.data.vertices), V((0, 0, 0))) / max(1, len(pc.data.vertices))
            best = min(trees, key=lambda t: (t[1].find(c)[2]))[0]
            bpy.ops.object.select_all(action="DESELECT")
            pc.select_set(True); best.select_set(True); bpy.context.view_layer.objects.active = best
            bpy.ops.object.join()
    PARTS[:] = keep


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    if "--game" in argv:
        root = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Unity", "My project", "Assets", "_Project", "Resources", "Models"))
        for bid, v in CHOSEN.items():
            if only and bid not in only:
                continue
            fn, armor = BOSSES[bid]
            clear(); _deco[0] = 0
            fn(v)
            assign(PARTS, build_materials() if armor else bs.build_materials())
            merge_decos()
            sub, nm = GAME_PATH.get(bid, ("Mobs", bid))
            export(os.path.join(root, sub, nm + ".fbx"))
            print("[BossGame]", bid, v, "->", sub + "/" + nm, "parts=%s" % ",".join(o.name for o in PARTS), "verts=%d" % verts())
        return
    os.makedirs(PREV, exist_ok=True)
    for bid, (fn, armor) in BOSSES.items():
        if only and bid not in only:
            continue
        for v in "ABC":
            clear()
            _deco[0] = 0
            if armor:
                PREVIEW["Armor"] = armor
                PREVIEW["ArmorDark"] = None
            fn(v)
            name = "%s_%s" % (bid, v)
            if armor:
                assign(PARTS, build_materials())
                render_tiles(name, PREV, yaw_list=(("front", -28), ("back", 152)), face=False)
            else:
                assign(PARTS, bs.build_materials())
                render_beast(name)
            print("[Boss]", name, "verts=%d" % verts())


if __name__ == "__main__":
    main()
