"""v0.23.0: lidská a orčí monstra (dříve kostky z primitiv) – stejné tělo a klouby jako postavy hráčů varianty B,
takže používají stejné animace (HumanoidRig.UseModel). Každá frakce má vlastní výstroj; obličej kryje maska, helma
nebo kápě se svítícíma očima, ať ladí se zvířaty a ostatními monstry.

    blender -b -P Tools/blender/mobs/humans.py -- [--only mob_orc,mob_oath] [--game] [--norender]
    --game  FBX do Resources/Models/Mobs/, jinak mobs/out/; náhledy do previews/mobs/humans/

Materiály: Armor / ArmorDark (hra přebarví podle MobDef.color), Col_RRGGBB, Glow_RRGGBB.
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chars"))
import variant_b as vb
from chars_lib import *
import chars_lib as L

J, surf, nrm, NT, NL = vb.J, vb.surf, vb.nrm, vb.NT, vb.NL
ZS = [0.7, 0.76, 0.82, 0.88, 0.94, 1.0, 1.06, 1.12, 1.17, 1.22, 1.27, 1.31, 1.35, 1.38]
GOLD, LEATHER, DLEATHER, STEEL, BONE, IRON = "D8A840", "6A4226", "3A2616", "A8ACB6", "E4DCC4", "4A4C54"
OUT_GAME = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Mobs"))
PREV = os.path.normpath(os.path.join(HERE, "..", "previews", "mobs", "humans"))


# ---------------------------------------------------------------- společné kusy
def scaled(T, k=1.0, kd=None):
    kd = k if kd is None else kd
    return Table([dict(r, w=r["w"] * k, df=r["df"] * kd, db=r["db"] * kd) for r in T.rows])


def chest_table(B, extra=0.1):
    return Table([dict(r, b={k: (a, w + (0.25 if k[0] in "bp" else extra), amp * 0.85) for k, (a, w, amp) in r.get("b", {}).items() if amp > 0}) for r in B.rows])


def neck(bm, skin, fem, k=1.0):
    tube(bm, [(V((0, 0.01, 1.33)), (0.05 if fem else 0.068) * k, (0.05 if fem else 0.065) * k), (V((0, 0.01, 1.46)), (0.046 if fem else 0.062) * k, (0.046 if fem else 0.06) * k)], NL, skin)


def base_head(bm, H, skin):
    H.loft(bm, [r["z"] for r in H.rows], 28, skin, tip=(0, 0.0, H.rows[-1]["z"] + 0.005))


def glow_eyes(bm, H, col, z=1.59, a=0.37, rx=0.03, rz=0.013, off=0.006, tilt=16):
    """Svítící „zlé“ oči: šikmé mandle (vnitřní koutek níž)."""
    for s in (-1, 1):
        n = nrm(H, z, s * a)
        p = surf(H, z, s * a, off)
        rot = rotz(math.degrees(math.atan2(n.x, -n.y))) @ roty(s * tilt)
        ellipsoid(bm, p, (rx, 0.01, rz), G(col), 12, 6, rot=rot)


def eye_slit(bm, H, off=0.004, z0=1.565, z1=1.615, a=0.75):
    surface_panel(bm, H, [z0, (z0 + z1) / 2, z1], -a, a, off, 0.004, C("0C0A0C"), n=10)


def cap(bm, H, z0, off, mat, th=0.008, n=28):
    """Přilba / kápě přes temeno od výšky z0."""
    top = H.rows[-1]["z"]
    zs = [z0 + (top - z0) * (i / 6) for i in range(7)]
    surface_panel(bm, H, zs, 0, 2 * math.pi, off, th, mat, n=n)
    w, df, db, cx, cy, b, sq = H(top - 0.02)
    ellipsoid(bm, (cx, cy + (db - df) * 0.5, top - 0.015), (w + off + 0.004, (df + db) * 0.5 + off + 0.004, 0.035), mat, 20, 8)


def pauldron(bm, S, s, mat, edge=None, k=1.0, spikes=0, spike_mat=None):
    dome(bm, S + V((s * 0.005, 0, 0.03)), (0.13 * k, 0.12 * k, 0.08 * k), mat, rot=roty(-s * 28), frac=0.42, th=0.012, flare=0.12, edge=edge)
    dome(bm, S + V((s * 0.035, 0, -0.035)), (0.12 * k, 0.11 * k, 0.065 * k), mat, rot=roty(-s * 34), frac=0.3, th=0.01, flare=0.12, edge=edge)
    for i in range(spikes):
        b = S + V((s * 0.07 * k, (i - (spikes - 1) / 2) * 0.06, 0.075 * k))
        tube(bm, [(b, 0.024, 0.024), (b + V((s * 0.05, 0, 0.05)), 0.014, 0.014), (b + V((s * 0.07, 0, 0.11)), 0, 0)], 8, spike_mat)


def skirt(bm, z0, z1, w0, w1, a0, a1, mat, edge=None, n=5, off=0.03):
    sk = Table([dict(z=z0, w=w0, df=0.13, db=0.14), dict(z=z1, w=w1, df=0.17, db=0.18)])
    surface_panel(bm, sk, [z0 + (z1 - z0) * t for t in (0, 0.33, 0.66, 1.0)], a0, a1, off, 0.012, mat, n=n, edge=edge)


def belt(bm, B, mat, buckle=None, z0=0.88, z1=0.95):
    B.loft(bm, [z0, z1], NT, mat, off=0.04)
    if buckle:
        box(bm, surf(B, (z0 + z1) / 2, 0, 0.045), (0.075, 0.02, 0.06), buckle)


def fur_mantle(bm, CT, mat, n=16, z=1.35, ln=0.13):
    for k in range(n):
        a = k * 2 * math.pi / n
        b = surf(CT, z, a, 0.01)
        o = V((math.sin(a), -math.cos(a), 0))
        tip = b + o * ln * 0.6 + V((0, 0, -ln))
        tube(bm, [(b + V((0, 0, 0.03)), 0.055, 0.03), (b.lerp(tip, 0.5) + o * 0.02, 0.045, 0.025), (tip, 0, 0)], 6, mat, ref=V((0, 0, 1)))


def necklace(bm, CT, mat, accent=None, n=11, z=1.28, off=0.03, r=0.02):
    for i in range(n):
        a = -1.3 + 2.6 * i / (n - 1)
        p = surf(CT, z - 0.1 * math.cos(a * 1.1) ** 2, a, off)
        if accent and i == n // 2:
            tube(bm, [(p + V((0, 0, 0.02)), 0.018, 0.014), (p + V((0, -0.01, -0.06)), 0, 0)], 6, accent)
        else:
            ellipsoid(bm, p, (r, r * 0.8, r), mat, 8, 5)


def markers(H, j):
    top = H.rows[-1]["z"]
    rim = j["neck"] + 0.6 * (top - j["neck"])
    wmax = max(r["w"] for r in H.rows)
    marker("HelmetBase", (0, 0, rim))
    marker("HelmetEdge", (0.2 * (2 * wmax) / 0.278, 0, rim))


# ================================================================ frakce
def build(mid, fem=False):
    j = J[fem]
    B = vb.body_table(fem)
    H = vb.head_table(fem)
    armor, armd = M("Armor"), M("ArmorDark")
    skin = C("D8A080")
    ex = {}
    sleeve, fore_m, hand, pants, boot = C("3A3030"), C("3A3030"), C(LEATHER), C("3A3030"), C(DLEATHER)
    torso_fn = head_fn = None
    orcish = mid.startswith("mob_orc")
    if orcish:
        skin = C("6E8A3E")
        B = scaled(B, 1.12, 1.1)

    # ------------------------------------------------ Zlomená pečeť: lamelová zbroj, přilba s půlměsícem, kovová maska
    if mid == "mob_oath":
        def torso_fn(bm):
            neck(bm, skin, fem)
            B.loft(bm, ZS[:6], NT, C("2E2A2A"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, armor, off=0.028)
            for zz in (1.02, 1.1, 1.18, 1.26):   # lamely
                CT.loft(bm, [zz, zz + 0.012], NT, armd, off=0.033)
            belt(bm, B, C(DLEATHER), C(GOLD))
            for s in (-1, 1):
                skirt(bm, 0.9, 0.56, 0.19, 0.25, s * 0.95 - 0.55, s * 0.95 + 0.55, armor, edge=armd)
            skirt(bm, 0.9, 0.6, 0.19, 0.24, -0.35, 0.35, C("8A2420"), edge=C(GOLD), n=4, off=0.038)

        def head_fn(bm):
            base_head(bm, H, C("3A3034"))
            cap(bm, H, 1.63, 0.03, armor)
            surface_panel(bm, H, [1.63, 1.655], 0, 2 * math.pi, 0.04, 0.01, C(GOLD), n=28)
            # chránič týlu (tři pláty)
            for k in range(3):
                zz = 1.6 - k * 0.05
                surface_panel(bm, scaled(H, 1.0 + k * 0.12), [zz, zz - 0.055], 1.4, 2 * math.pi - 1.4, 0.045 + k * 0.02, 0.008, armd, n=14)
            # půlměsíc na čele
            c = surf(H, 1.71, 0, 0.05)
            for s in (-1, 1):
                tube(bm, [(c, 0.02, 0.01), (c + V((s * 0.07, -0.01, 0.06)), 0.016, 0.008), (c + V((s * 0.12, 0.0, 0.16)), 0, 0)], 6, C(GOLD), ref=V((0, -1, 0)))
            # tmavá kovová maska přes spodní půlku obličeje
            vb.MASK[0] = 3
            vb.mask(bm, H, fem, 1.555, 0.014, C(IRON))
            eye_slit(bm, H)
            glow_eyes(bm, H, "9AD8FF", off=0.01)

        def upper(bm, S, E, d, s):
            pauldron(bm, S, s, armor, edge=C(GOLD))

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.05, 0.062, 0.062), (W - d * 0.01, 0.054, 0.052), (W + d * 0.015, 0.058, 0.056)], NL, armd)

        def shin(bm, K, A, s):
            tube(bm, [(K + V((0, -0.01, -0.03)), 0.074, 0.078), (A + V((0, -0.01, 0.17)), 0.07, 0.074)], NL, armd, cap0=False, cap1=False)
        ex = dict(upper=upper, fore=fore, shin=shin, cuff=C(GOLD))
        hand, boot = C(DLEATHER), C("2A2224")

    # ------------------------------------------------ Rudé tesáky: lupiči – kožich přes rameno, holé paže s malováním, šátek přes obličej
    elif mid == "mob_savage":
        def torso_fn(bm):
            neck(bm, skin, fem)
            B.loft(bm, ZS[:6], NT, C("4A3424"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, armor, off=0.012)
            # křížové řemeny s kostěnými tesáky
            for s in (-1, 1):
                pts = [surf(CT, 1.36 - t * 0.42, s * (0.9 - 1.8 * t), 0.02) for t in [i / 8 for i in range(9)]]
                strand(bm, pts, 0.035, 0.012, C(DLEATHER), n=4, taper=False)
            for i in range(5):
                p = surf(CT, 1.15 + i * 0.035, -0.25 + i * 0.12, 0.035)
                tube(bm, [(p, 0.012, 0.012), (p + V((0, -0.01, -0.05)), 0, 0)], 6, C(BONE))
            belt(bm, B, C(DLEATHER), C(IRON))
            for s in (-1, 1):
                skirt(bm, 0.9, 0.58, 0.19, 0.26, s * 1.1 - 0.7, s * 1.1 + 0.7, C("5A4030"), n=5)
            # kožešina přes levé rameno
            for k in range(9):
                a = 0.4 + k * 0.28
                b = surf(CT, 1.35 - abs(k - 4) * 0.015, a, 0.01)
                o = V((math.sin(a), -math.cos(a), 0))
                tube(bm, [(b + V((0, 0, 0.04)), 0.06, 0.035), (b + o * 0.05 + V((0, 0, -0.06)), 0.05, 0.03), (b + o * 0.06 + V((0, 0, -0.15)), 0, 0)], 6, C("6A5440"), ref=V((0, 0, 1)))

        def head_fn(bm):
            base_head(bm, H, skin)
            hair = C("2A1A12")
            vb.scalp(bm, H, hair, 1.74, 1.5, off=0.014, th=0.03)
            for k in range(9):   # rozcuchané prameny vzadu a po stranách
                a = math.pi + (k - 4) * 0.36
                r = surf(H, 1.66, a, 0.02)
                n = nrm(H, 1.66, a)
                vb.lock(bm, r, r + n * 0.05 + V((0, 0, -0.06)), r + n * 0.07 + V((0, 0.01, -0.15)), r + n * 0.05 + V((0, 0.02, -0.22 + abs(k - 4) * 0.02)), hair, 0.07, 0.03)
            for k in range(5):   # trčící vlasy na temeni
                a = (k - 2) * 0.5
                r = surf(H, 1.8, a, 0.01)
                tube(bm, [(r, 0.04, 0.03), (r + V((math.sin(a) * 0.04, -0.03, 0.06)), 0.02, 0.015), (r + V((math.sin(a) * 0.06, -0.05, 0.09)), 0, 0)], 6, hair)
            surface_panel(bm, H, [1.66, 1.71], 0, 2 * math.pi, 0.03, 0.008, C("A8241E"), n=28)   # čelenka
            kn = surf(H, 1.685, math.pi, 0.04)
            for k in (-1, 1):
                vb.lock(bm, kn, kn + V((k * 0.03, 0.05, -0.02)), kn + V((k * 0.06, 0.1, -0.08)), kn + V((k * 0.07, 0.13, -0.16)), C("A8241E"), 0.035, 0.007)
            vb.MASK[0] = 1
            vb.mask(bm, H, fem, 1.555, 0.012, C("A8241E"))
            # válečné barvy přes oči
            for s in (-1, 1):
                strand(bm, [surf(H, 1.6, s * a, 0.004) for a in (0.15, 0.45, 0.75)], 0.03, 0.004, C("1A1010"), n=4, taper=False)
            glow_eyes(bm, H, "FFB040", off=0.009)

        def fore(bm, E, W, d, s):
            for k in range(2):   # kožené chrániče
                tube(bm, [(E + d * (0.06 + k * 0.06), 0.056, 0.056), (E + d * (0.1 + k * 0.06), 0.054, 0.054)], NL, C(DLEATHER))
        ex = dict(fore=fore, cuff=C("5A4030"))
        sleeve, fore_m, hand = skin, skin, skin
        pants, boot = C("4A3424"), C("3A2A1C")

    # ------------------------------------------------ Popelavá mlha: kápě, dlouhý plášť, látková maska
    elif mid == "mob_blackwind":
        def torso_fn(bm):
            neck(bm, skin, fem)
            B.loft(bm, ZS[:6], NT, C("2A2A30"))
            CT = chest_table(B, 0.0)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, C("3A3A42"), off=0.01)
            # zkřížený kabátek v barvě frakce
            for s in (-1, 1):
                pts = [surf(CT, 1.37 - t * 0.4, s * (0.6 - 0.6 * t), 0.014) for t in [i / 8 for i in range(9)]]
                strand(bm, pts, 0.05, 0.01, armor, n=4, taper=False)
            B.loft(bm, [0.88, 0.94, 0.99], NT, armd, off=0.026)
            # plášť od ramen po kolena, roztřepený okraj
            cape = Table([dict(z=1.36, w=0.25 if not fem else 0.2, df=0.12, db=0.14), dict(z=0.9, w=0.27, df=0.14, db=0.2), dict(z=0.35, w=0.31, df=0.16, db=0.27)])
            surface_panel(bm, cape, [1.36, 1.2, 1.0, 0.8, 0.6, 0.45], 1.1, 2 * math.pi - 1.1, 0.02, 0.012, armor, n=14)
            for k in range(6):
                a = 1.1 + (2 * math.pi - 2.2) * (k + 0.5) / 6
                p = surf(cape, 0.45, a, 0.03)
                tube(bm, [(p + V((0, 0, 0.03)), 0.065, 0.012), (p + V((0, 0, -0.1 - (k % 2) * 0.05)), 0, 0)], 4, armor, ref=V((0, 0, 1)))
            for s in (-1, 1):   # dýky na stehnech
                p = surf(B, 0.82, s * 1.5, 0.05)
                tube(bm, [(p + V((0, 0, 0.06)), 0.018, 0.012), (p, 0.02, 0.014), (p + V((0, 0, -0.16)), 0, 0)], 6, C(STEEL))

        def head_fn(bm):
            base_head(bm, H, C("2A2228"))
            vb.MASK[0] = 1
            vb.mask(bm, H, fem, 1.56, 0.012, C("22222A"))
            eye_slit(bm, H, z0=1.56, z1=1.62)
            glow_eyes(bm, H, "B8F0FF", off=0.009)
            # kápě: přes temeno a do stran, špička vzadu, spadá na ramena
            HH = scaled(H, 1.12, 1.12)
            surface_panel(bm, HH, [1.44, 1.5, 1.56, 1.62, 1.68, 1.74, 1.8, 1.84], 0.7, 2 * math.pi - 0.7, 0.02, 0.01, armor, n=22)
            surface_panel(bm, HH, [1.64, 1.7, 1.76, 1.82, 1.85], -0.7, 0.7, 0.02, 0.01, armor, n=10)
            tube(bm, [(V((0, 0.13, 1.8)), 0.06, 0.05), (V((0, 0.2, 1.74)), 0.03, 0.025), (V((0, 0.24, 1.66)), 0, 0)], 8, armor)
            surface_panel(bm, HH, [1.62, 1.64], -0.7, 0.7, 0.03, 0.01, armd, n=10)

        def fore(bm, E, W, d, s):
            for k in range(3):
                tube(bm, [(E + d * (0.04 + k * 0.045), 0.055, 0.055), (E + d * (0.07 + k * 0.045), 0.053, 0.053)], NL, C("5A5A66"))
        ex = dict(fore=fore, cuff=armd)
        sleeve, fore_m, hand, pants, boot = C("2A2A30"), C("2A2A30"), C("1A1A20"), C("2A2A30"), C("1A1A20")

    # ------------------------------------------------ Kostěný klan: lebka šelmy jako helma, rohy, kožešina, kostěné šperky
    elif mid == "mob_bestial":
        def torso_fn(bm):
            neck(bm, skin, fem, 1.1)
            B.loft(bm, ZS[:6], NT, C("3A2A20"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, armor, off=0.014)
            # kostěná žebra na hrudi
            for k in range(4):
                zz = 1.08 + k * 0.055
                for s in (-1, 1):
                    strand(bm, [surf(CT, zz, s * a, 0.025) for a in (0.08, 0.35, 0.65, 0.9)], 0.022, 0.012, C(BONE), n=4, taper=True)
            tube(bm, [(surf(CT, 1.3, 0, 0.03), 0.02, 0.016), (surf(CT, 1.04, 0, 0.03), 0.018, 0.014)], 6, C(BONE))
            fur_mantle(bm, CT, C("5A4632"), n=18)
            belt(bm, B, C(DLEATHER), C(BONE))
            for k in range(7):   # bederní rouška z kožešinových pruhů
                a = -1.2 + k * 0.4
                skirt(bm, 0.9, 0.6 - (k % 2) * 0.05, 0.19, 0.25, a - 0.17, a + 0.17, C("4A3A2A") if k % 2 else armd, n=2)

        def head_fn(bm):
            base_head(bm, H, C("5A4434"))   # tmavě pomalovaná tvář
            glow_eyes(bm, H, "FF4020", off=0.006)
            # lebka: protáhlá lebeční klenba přes temeno a čelo, čenich vpředu nad očima
            sk = V((0, 0.0, 1.705))
            ellipsoid(bm, sk, (0.19, 0.2, 0.13), C(BONE), 18, 10)
            sn = V((0, -0.2, 1.665))
            tube(bm, [(sk + V((0, -0.08, -0.01)), 0.14, 0.1), (sn, 0.1, 0.07), (sn + V((0, -0.09, -0.02)), 0.07, 0.05), (sn + V((0, -0.12, -0.03)), 0, 0)], 14, C(BONE))
            for s in (-1, 1):
                ellipsoid(bm, sk + V((s * 0.08, -0.17, -0.0)), (0.035, 0.02, 0.03), C("140C0A"), 10, 6)   # očnice lebky
                for k in range(3):   # zuby horní čelisti
                    t0 = sn + V((s * (0.02 + k * 0.025), -0.07 + k * 0.03, -0.06))
                    tube(bm, [(t0, 0.01, 0.01), (t0 + V((0, 0, -0.05)), 0, 0)], 5, C(BONE))
                # zahnuté rohy
                r = sk + V((s * 0.15, 0.02, 0.05))
                tube(bm, [(r, 0.04, 0.04), (r + V((s * 0.09, 0.03, 0.06)), 0.032, 0.032), (r + V((s * 0.15, 0.1, 0.12)), 0.022, 0.022),
                          (r + V((s * 0.14, 0.17, 0.2)), 0.012, 0.012), (r + V((s * 0.1, 0.18, 0.25)), 0, 0)], 10, C("3A3028"))
            # kožešina pod lebkou dozadu
            surface_panel(bm, scaled(H, 1.1), [1.48, 1.56, 1.64, 1.7], 1.3, 2 * math.pi - 1.3, 0.03, 0.012, C("5A4632"), n=14)

        def upper(bm, S, E, d, s):
            if s < 0:   # lebka zvířete na levém rameni
                c = S + V((s * 0.03, 0, 0.06))
                ellipsoid(bm, c, (0.09, 0.1, 0.07), C(BONE), 12, 7)
                for k in (-1, 1):
                    ellipsoid(bm, c + V((k * 0.035, -0.08, 0.01)), (0.02, 0.012, 0.018), C("140C0A"), 8, 5)
                    tube(bm, [(c + V((k * 0.06, 0, 0.04)), 0.02, 0.02), (c + V((k * 0.1, 0.02, 0.13)), 0, 0)], 6, C(BONE))

        def fore(bm, E, W, d, s):
            for k in range(3):
                tube(bm, [(E + d * (0.05 + k * 0.05), 0.058, 0.058), (E + d * (0.075 + k * 0.05), 0.056, 0.056)], NL, C(BONE) if k == 1 else C(DLEATHER))
        ex = dict(upper=upper, fore=fore, cuff=C("5A4632"))
        sleeve, fore_m, hand, pants, boot = C("6A4A36"), C("6A4A36"), C("6A4A36"), C("3A2A20"), C("2A1E16")
        skin = C("6A4A36")

    # ------------------------------------------------ Nevreth: uzavřená helma se svítícím průzorem, ostnatá plátová zbroj
    elif mid == "mob_nevreth":
        def torso_fn(bm):
            neck(bm, C(IRON), fem)
            B.loft(bm, ZS[:6], NT, C("24202A"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, armor, off=0.03)
            c = surf(CT, 1.2, 0, 0.034)
            tube(bm, [(c, 0.05, 0.05), (c + V((0, -0.01, 0)), 0.05, 0.05)], 6, armd, ref=V((0, -1, 0)))   # kosočtverec se znakem
            tube(bm, [(c + V((0, -0.012, 0)), 0.022, 0.022), (c + V((0, -0.02, 0)), 0, 0)], 6, G("B060FF"), ref=V((0, -1, 0)))
            belt(bm, B, C("1A161C"), armd)
            for k in range(6):
                a = -1.3 + k * 0.52
                skirt(bm, 0.9, 0.55, 0.19, 0.25, a - 0.24, a + 0.24, armor if k % 2 == 0 else armd, edge=C("1A161C"), n=3)

        def head_fn(bm):
            base_head(bm, H, C("2A2430"))
            HH = scaled(H, 1.0)
            rows = [dict(r, w=r["w"] + 0.025, df=r["df"] + 0.028, db=r["db"] + 0.025, sq=1.25) for r in H.rows]
            rows[0] = dict(rows[0], w=0.11, df=0.11, db=0.11)
            Hm = Table(rows)
            Hm.loft(bm, [r["z"] for r in rows], 28, armor, tip=(0, 0.0, rows[-1]["z"] + 0.03))
            surface_panel(bm, Hm, [1.57, 1.595, 1.61], -0.8, 0.8, 0.003, 0.004, C("0A080C"), n=10)   # průzor
            surface_panel(bm, Hm, [1.578, 1.6], -0.7, 0.7, 0.004, 0.003, G("C070FF"), n=10)
            strand(bm, [surf(Hm, z, 0, 0.006) for z in (1.57, 1.53, 1.49, 1.46)], 0.02, 0.008, armd, n=4, taper=False)
            # hřeben ostnů přes temeno
            for k in range(5):
                a = math.pi * (k / 4) - 0.0
                z = 1.86 - abs(k - 2) * 0.03
                p = V((0, -0.12 + k * 0.06, z))
                tube(bm, [(p, 0.02, 0.025), (p + V((0, 0.02, 0.08 - abs(k - 2) * 0.015)), 0, 0)], 6, armd)
            for s in (-1, 1):   # rohy do stran
                r = surf(Hm, 1.72, s * 1.4, 0.0)
                tube(bm, [(r, 0.025, 0.025), (r + V((s * 0.08, 0.02, 0.04)), 0.016, 0.016), (r + V((s * 0.12, 0.05, 0.12)), 0, 0)], 8, armd)

        def upper(bm, S, E, d, s):
            pauldron(bm, S, s, armor, edge=armd, k=1.1, spikes=3, spike_mat=armd)

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.04, 0.066, 0.066), (W - d * 0.01, 0.056, 0.054), (W + d * 0.02, 0.064, 0.062)], NL, armor)
            for k in range(2):
                b = E + d * (0.06 + k * 0.06) + V((s * 0.05, 0.02, 0))
                tube(bm, [(b, 0.014, 0.014), (b + V((s * 0.05, 0.02, 0.01)), 0, 0)], 6, armd)

        def shin(bm, K, A, s):
            tube(bm, [(K + V((0, -0.01, -0.02)), 0.076, 0.08), (A + V((0, -0.01, 0.16)), 0.072, 0.076)], NL, armor, cap0=False, cap1=False)
            dome(bm, K + V((0, -0.065, 0.0)), (0.065, 0.05, 0.055), armd, rot=rotx(90), frac=0.3, th=0.01)
        ex = dict(upper=upper, fore=fore, shin=shin, cuff=armd)
        sleeve, fore_m, hand, pants, boot = C("24202A"), C("24202A"), C("2A2430"), C("24202A"), C("1A161C")

    # ------------------------------------------------ Doly: kožená čepice s lampou, brýle, šátek, zástěra, krumpáč na zádech
    elif mid == "mob_miner":
        def torso_fn(bm):
            neck(bm, skin, fem)
            B.loft(bm, ZS[:6], NT, C("4A3E30"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, C("6A5A48"), off=0.012)
            # kožená zástěra v barvě frakce přes hruď a stehna
            ap = Table([dict(z=1.32, w=0.16, df=0.15, db=0.14), dict(z=1.0, w=0.19, df=0.15, db=0.14), dict(z=0.5, w=0.24, df=0.18, db=0.18)])
            surface_panel(bm, ap, [1.32, 1.2, 1.05, 0.9, 0.75, 0.6, 0.5], -0.75, 0.75, 0.03, 0.012, armor, n=8, edge=armd)
            for s in (-1, 1):
                strand(bm, [surf(CT, 1.32, s * 0.5, 0.025), surf(CT, 1.38, s * 1.4, 0.02), surf(CT, 1.32, s * 2.5, 0.02)], 0.03, 0.008, armd, n=4, taper=False)
            belt(bm, B, C(DLEATHER), C(IRON))
            for s in (-1, 1):   # váčky
                p = surf(B, 0.88, s * 1.35, 0.06)
                ellipsoid(bm, p, (0.04, 0.035, 0.05), C(LEATHER), 10, 6)
            # krumpáč na zádech
            b = V((0, 0.2, 0.9))
            tube(bm, [(b, 0.02, 0.02), (b + V((0.18, 0.02, 0.5)), 0.02, 0.02)], 8, C("6A4A2A"))
            h = b + V((0.18, 0.02, 0.5))
            tube(bm, [(h + V((-0.16, 0, -0.06)), 0, 0), (h + V((-0.08, 0, -0.01)), 0.02, 0.016), (h, 0.028, 0.024), (h + V((0.08, 0, 0.0)), 0.02, 0.016), (h + V((0.16, 0, -0.06)), 0, 0)], 6, C(IRON))

        def head_fn(bm):
            base_head(bm, H, skin)
            cap(bm, H, 1.67, 0.022, C("5A4030"))
            surface_panel(bm, H, [1.66, 1.69], 0, 2 * math.pi, 0.03, 0.01, armd, n=28)
            # brýle na čele a lampa
            for s in (-1, 1):
                p = surf(H, 1.72, s * 0.35, 0.03)
                tube(bm, [(p, 0.035, 0.035), (p + V((0, -0.02, 0)), 0.035, 0.035)], 12, C(IRON), ref=V((0, -1, 0)))
                tube(bm, [(p + V((0, -0.021, 0)), 0.026, 0.026), (p + V((0, -0.022, 0)), 0, 0)], 12, C("6AA8B8"), ref=V((0, -1, 0)))
            lp = surf(H, 1.78, 0, 0.03)
            tube(bm, [(lp + V((0, 0.01, 0)), 0.03, 0.03), (lp + V((0, -0.04, 0)), 0.035, 0.035)], 12, C(IRON), ref=V((0, -1, 0)))
            tube(bm, [(lp + V((0, -0.041, 0)), 0.028, 0.028), (lp + V((0, -0.045, 0)), 0, 0)], 12, G("FFD070"), ref=V((0, -1, 0)))
            vb.MASK[0] = 1
            vb.mask(bm, H, fem, 1.55, 0.012, C("6A3A2A"))
            glow_eyes(bm, H, "FFD070", off=0.006, rx=0.026)
            for s in (-1, 1):   # husté obočí
                strand(bm, [surf(H, 1.625 + 0.012 * t, s * (0.18 + t * 0.35), 0.01) for t in (0, 0.5, 1)], 0.022, 0.012, C("2A1A12"), n=4, taper=False)

        def fore(bm, E, W, d, s):
            tube(bm, [(W - d * 0.08, 0.05, 0.05), (W + d * 0.02, 0.062, 0.06)], NL, C(LEATHER))
        ex = dict(fore=fore, cuff=C("3A2A1C"))
        sleeve, fore_m, hand, pants, boot = C("6A5A48"), skin, C(LEATHER), C("4A3E30"), C("3A2A1C")

    # ------------------------------------------------ Orkové: mohutní, zelená kůže, kly, číro, ostnaté nárameníky
    elif mid in ("mob_orc", "mob_orc_shaman"):
        shaman = mid == "mob_orc_shaman"

        def torso_fn(bm):
            neck(bm, skin, fem, 1.3)
            B.loft(bm, ZS[:6], NT, C("3A2C22"))
            CT = chest_table(B)
            if shaman:
                CT.loft(bm, [z for z in ZS if z >= 0.88] + [1.39], NT, armor, off=0.016)
                rob = Table([dict(z=0.92, w=0.21, df=0.14, db=0.155), dict(z=0.6, w=0.27, df=0.2, db=0.22), dict(z=0.08, w=0.34, df=0.27, db=0.29)])
                rob.loft(bm, [0.92, 0.8, 0.65, 0.5, 0.35, 0.2, 0.08], NT, armor, cap0=False, cap1=False)
                for k in range(7):   # roztřepený lem
                    a = k * 2 * math.pi / 7
                    p = surf(rob, 0.1, a, 0.005)
                    tube(bm, [(p + V((0, 0, 0.03)), 0.08, 0.012), (p + V((0, 0, -0.06)), 0, 0)], 4, armor, ref=V((0, 0, 1)))
                surface_panel(bm, rob, [0.9, 0.7, 0.5, 0.3, 0.12], -0.15, 0.15, 0.004, 0.006, armd, n=3)
                necklace(bm, CT, C(BONE), accent=G("40E0A0"), n=13, z=1.3, r=0.024)
                B.loft(bm, [0.9, 0.97], NT, C(DLEATHER), off=0.04)
            else:
                CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, armor, off=0.022)
                for s in (-1, 1):   # řemen s plátem přes hruď
                    if s > 0:
                        pts = [surf(CT, 1.36 - t * 0.4, 0.9 - 1.8 * t, 0.03) for t in [i / 8 for i in range(9)]]
                        strand(bm, pts, 0.045, 0.014, C(DLEATHER), n=4, taper=False)
                c = surf(CT, 1.15, 0.0, 0.04)
                ellipsoid(bm, c, (0.06, 0.02, 0.06), C(IRON), 12, 6)
                tube(bm, [(c + V((0, -0.015, 0)), 0.018, 0.018), (c + V((0, -0.05, 0)), 0, 0)], 6, C(BONE), ref=V((0, -1, 0)))
                belt(bm, B, C(DLEATHER), C(BONE))
                for k in range(5):
                    a = -1.1 + k * 0.55
                    skirt(bm, 0.9, 0.56, 0.2, 0.27, a - 0.24, a + 0.24, armd if k % 2 else C("4A3A2A"), edge=C(DLEATHER), n=3)

        def head_fn(bm):
            # širší spodní čelist (podkus), nízké čelo
            rows = []
            for r in H.rows:
                k = 1.18 if r["z"] < 1.56 else (1.06 if r["z"] < 1.66 else 1.0)
                rows.append(dict(r, w=r["w"] * k, df=r["df"] * (1.12 if r["z"] < 1.56 else 1.0)))
            Ho = Table(rows)
            Ho.loft(bm, [r["z"] for r in rows], 28, skin, tip=(0, 0.0, rows[-1]["z"] + 0.005))
            # nadočnicový val a oči pod ním
            strand(bm, [surf(Ho, 1.625 - 0.012 * abs(t), t * 0.85, 0.008) for t in (-1, -0.5, 0, 0.5, 1)], 0.04, 0.025, skin, n=5, taper=False)
            glow_eyes(bm, Ho, "FFD020", z=1.592, a=0.34, rx=0.026, rz=0.011, off=0.0, tilt=20)
            # nos
            ellipsoid(bm, surf(Ho, 1.55, 0, 0.012), (0.04, 0.03, 0.035), skin, 10, 6)
            # tmavá tlama a kly z dolní čelisti
            surface_panel(bm, Ho, [1.495, 1.505], -0.45, 0.45, 0.002, 0.004, C("2A1214"), n=8)
            for s in (-1, 1):
                b = surf(Ho, 1.49, s * 0.3, 0.004)
                tube(bm, [(b, 0.018, 0.018), (b + V((s * 0.01, -0.02, 0.04)), 0.013, 0.013), (b + V((s * 0.0, -0.025, 0.075)), 0, 0)], 8, C(BONE))
                # špičaté uši
                e = surf(Ho, 1.6, s * 1.55, -0.005)
                tube(bm, [(e, 0.03, 0.045), (e + V((s * 0.07, 0.04, 0.03)), 0.015, 0.025), (e + V((s * 0.13, 0.07, 0.06)), 0, 0)], 6, skin, ref=V((0, 1, 0)))
                tube(bm, [(e + V((s * 0.03, 0.02, 0.0)), 0.008, 0.008), (e + V((s * 0.03, 0.02, -0.025)), 0.008, 0.008)], 6, C(GOLD))   # náušnice
            if shaman:
                # pokrývka hlavy: lebka s péry a svítícím kamenem
                sk = V((0, -0.02, 1.84))
                ellipsoid(bm, sk, (0.12, 0.13, 0.08), C(BONE), 14, 8)
                for s in (-1, 1):
                    ellipsoid(bm, sk + V((s * 0.045, -0.11, 0.0)), (0.022, 0.012, 0.02), C("140C0A"), 8, 5)
                for k in range(5):
                    a = (k - 2) * 0.35
                    p = sk + V((math.sin(a) * 0.08, 0.06, 0.02))
                    tube(bm, [(p, 0.025, 0.008), (p + V((math.sin(a) * 0.1, 0.08, 0.18 - abs(k - 2) * 0.03)), 0.03, 0.008), (p + V((math.sin(a) * 0.14, 0.12, 0.3 - abs(k - 2) * 0.05)), 0, 0)],
                         5, C("A82A20") if k % 2 else C("2A2A30"), ref=V((0, 1, 0)))
                ellipsoid(bm, sk + V((0, -0.13, 0.05)), (0.025, 0.014, 0.025), G("40E0A0"), 10, 6)
            else:
                # číro
                for k in range(9):
                    t = k / 8
                    p = V((0, -0.12 + t * 0.28, 1.86 - (t - 0.35) ** 2 * 0.35))
                    tube(bm, [(p + V((0, 0, -0.03)), 0.025, 0.04), (p + V((0, 0.03, 0.06)), 0.015, 0.025), (p + V((0, 0.06, 0.1)), 0, 0)], 6, C("1A1210"), ref=V((0, 1, 0)))

        def gem(p):
            pass

        def upper(bm, S, E, d, s):
            if shaman:
                if s < 0:
                    ellipsoid(bm, S + V((s * 0.04, 0, 0.06)), (0.1, 0.1, 0.07), C(BONE), 12, 7)
            else:
                pauldron(bm, S, s, C(IRON), edge=C(DLEATHER), k=1.18, spikes=2, spike_mat=C(BONE))

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.06, 0.062, 0.062), (W, 0.058, 0.056), (W + d * 0.02, 0.064, 0.062)], NL, C(DLEATHER))
            for k in range(2):
                b = E + d * (0.08 + k * 0.05) + V((s * 0.055, 0.0, 0))
                tube(bm, [(b, 0.012, 0.012), (b + V((s * 0.04, 0, 0.01)), 0, 0)], 6, C(BONE))
        ex = dict(upper=upper, fore=fore, cuff=C(DLEATHER))
        sleeve, fore_m, hand, pants, boot = skin, skin, skin, C("3A2C22"), C("2A1E16")

    # ------------------------------------------------ Chrám: hluboká kápě, zlatá maska, roucho
    elif mid == "mob_temple":
        def torso_fn(bm):
            neck(bm, skin, fem)
            B.loft(bm, ZS[:6], NT, C("2A1A1E"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.88] + [1.39], NT, armor, off=0.016)
            rob = Table([dict(z=0.92, w=0.2, df=0.13, db=0.145), dict(z=0.6, w=0.26, df=0.19, db=0.21), dict(z=0.05, w=0.33, df=0.26, db=0.28)])
            rob.loft(bm, [0.92, 0.8, 0.65, 0.5, 0.35, 0.2, 0.06], NT, armor, cap0=False, cap1=False)
            rob.loft(bm, [0.11, 0.06], NT, C(GOLD), off=0.006, cap0=False, cap1=False)
            surface_panel(bm, rob, [0.9, 0.7, 0.5, 0.3, 0.1], -0.17, 0.17, 0.004, 0.006, armd, n=3, edge=C(GOLD))
            for zz in (0.78, 0.55, 0.32):   # runy na předku
                c = surf(rob, zz, 0, 0.012)
                tube(bm, [(c + V((0, 0, 0.03)), 0.008, 0.008), (c + V((0, 0, -0.03)), 0.008, 0.008)], 6, G("FF6A20"))
                tube(bm, [(c + V((-0.025, 0, 0.0)), 0.008, 0.008), (c + V((0.025, 0, 0.0)), 0.008, 0.008)], 6, G("FF6A20"))
            B.loft(bm, [0.9, 0.97], NT, C(GOLD), off=0.034)
            # štola přes ramena
            for s in (-1, 1):
                pts = [surf(CT, 1.37, s * 0.9, 0.02), surf(CT, 1.3, s * 0.3, 0.025), surf(rob, 1.0, s * 0.22, 0.02), surf(rob, 0.7, s * 0.25, 0.015)]
                strand(bm, pts, 0.05, 0.008, armd, n=4, taper=False)

        def head_fn(bm):
            base_head(bm, H, C("3A2A2A"))
            # zlatá maska s rohatým čelem
            rows = [dict(r, w=r["w"] + 0.012, df=r["df"] + 0.016, db=r["db"] + 0.012) for r in H.rows]
            Hm = Table(rows)
            surface_panel(bm, Hm, [1.46, 1.5, 1.55, 1.6, 1.65, 1.7], -1.0, 1.0, 0.0, 0.008, C(GOLD), n=12)
            surface_panel(bm, Hm, [1.575, 1.6], -0.65, 0.65, 0.004, 0.004, C("0A0808"), n=8)
            glow_eyes(bm, Hm, "FF3A10", z=1.588, off=0.007, rz=0.011)
            strand(bm, [surf(Hm, z, 0, 0.008) for z in (1.69, 1.64, 1.59, 1.54)], 0.014, 0.008, C("B88A2A"), n=4, taper=False)
            # hluboká kápě
            HH = scaled(H, 1.18, 1.16)
            surface_panel(bm, HH, [1.42, 1.48, 1.54, 1.6, 1.66, 1.72, 1.78, 1.83, 1.86], 0.9, 2 * math.pi - 0.9, 0.03, 0.012, armor, n=22, edge=C(GOLD))
            surface_panel(bm, HH, [1.72, 1.78, 1.83, 1.86], -0.9, 0.9, 0.03, 0.012, armor, n=10, edge=C(GOLD))
            tube(bm, [(V((0, 0.16, 1.82)), 0.07, 0.06), (V((0, 0.24, 1.72)), 0.035, 0.03), (V((0, 0.27, 1.62)), 0, 0)], 8, armor)

        def fore(bm, E, W, d, s):
            tube(bm, [(E - d * 0.06, 0.07, 0.07), (E + d * 0.06, 0.095, 0.095), (W, 0.135, 0.13)], NL, armor, cap0=False, cap1=False)
            tube(bm, [(W - d * 0.005, 0.137, 0.132), (W + d * 0.015, 0.137, 0.132)], NL, C(GOLD), cap0=False, cap1=False)
        ex = dict(fore=fore, cuff=C(GOLD))
        sleeve, fore_m, hand, pants, boot = armor, armor, C("3A2A2A"), C("2A1A1E"), C("1A1214")

    part("Torso", (0, 0, j["hip"]), torso_fn)
    part("Head", (0, 0, j["neck"]), head_fn)
    markers(H, j)
    vb.limbs(fem, sleeve, fore_m, hand, pants, boot, ex)


MODELS = [("mob_oath", False, (0.88, 0.86, 0.8)), ("mob_savage", False, (0.55, 0.28, 0.18)), ("mob_blackwind", False, (0.36, 0.36, 0.42)),
          ("mob_blackwind_f", True, (0.45, 0.45, 0.52)), ("mob_bestial", False, (0.42, 0.3, 0.2)), ("mob_nevreth", False, (0.32, 0.26, 0.4)),
          ("mob_miner", False, (0.45, 0.3, 0.2)), ("mob_orc", False, (0.4, 0.34, 0.26)), ("mob_orc_shaman", False, (0.22, 0.3, 0.36)),
          ("mob_temple", False, (0.5, 0.08, 0.1))]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    out = OUT_GAME if "--game" in argv else os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    for mid, fem, prev in MODELS:
        if only and mid not in only:
            continue
        clear()
        PREVIEW["Armor"] = prev
        PREVIEW["ArmorDark"] = None
        build(mid.replace("_f", "") if mid.endswith("_f") else mid, fem)
        if fem:
            fs = FEM_SCALE[0]
            for ob in PARTS:
                ob.location = ob.location * fs
                ob.data.transform(Matrix.Scale(fs, 4))
            for ob in MARKERS:
                ob.location = ob.location * fs
        assign(PARTS, build_materials())
        export(os.path.join(out, mid + ".fbx"))
        print("[Mobs]", mid, "verts=%d" % verts(), "parts=%d" % len(PARTS))
        if "--norender" not in argv:
            render_tiles(mid, PREV)


if __name__ == "__main__":
    main()
