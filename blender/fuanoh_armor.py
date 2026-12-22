"""Brnění Fuanoh – 6 low-poly zbrojí jen pro ikony do inventáře (1×2 políčka), Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_armor.py -- [--only lion_plate] [--sheet]

Výstup:
    Unity/My project/Assets/_Project/Resources/Icons/Armor/<id>.png   (128×256, průhledné pozadí)
Na postavě se zbroj dál kreslí barvou materiálu „Armor“ (Rigs.cs), model se tedy neexportuje.
Z nahoru, přední strana zbroje míří k -Y (ke kameře).
"""
import bpy, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw
from mathutils import Vector as V
from fuanoh_weapons import M, tube, box, gem, hit, mul, hexcol, GOLD

OUT_ICON = os.path.join(fw.RES, "Icons", "Armor")
ONLY = fw.ONLY


def ring(bm, z, rx, ry, mat, h=0.035, k=1.04, sides=12):
    """Vodorovný lem / pás kolem trupu."""
    tube(bm, [((0, 0, z - h / 2), rx * k, ry * k), ((0, 0, z + h / 2), rx * k, ry * k)], sides=sides, mat=mat, up=(0, -1, 0))


def cuirass(bm, mat, W=1.0, sides=12):
    """Kyrys: pas → hruď → ramena → límec."""
    tube(bm, [((0, 0, 0.5), 0.2 * W, 0.13), ((0, 0, 0.62), 0.22 * W, 0.15), ((0, 0, 0.8), 0.27 * W, 0.17),
              ((0, 0, 0.95), 0.28 * W, 0.16), ((0, 0, 1.02), 0.2 * W, 0.12), ((0, 0, 1.06), 0.1, 0.08)], sides=sides, mat=mat)


def skirt(bm, mat, top=0.52, bottom=0.12, w0=0.21, w1=0.3, sides=12):
    tube(bm, [((0, 0, top), w0, w0 * 0.68), ((0, 0, bottom), w1, w1 * 0.7)], sides=sides, mat=mat, cap0=False)


def panels(bm, mat, n, top, bottom, width, R0=0.22, R1=0.31, spread=70, trim=None):
    """Plátky šosů (tassety) – v0.29.0 přesně kopírují sukni (dřív to byla rovná prkna, která od ní odstávala)."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(bm)
    COLS, ROWS = 4, 6

    def at(a, z, off):
        d = V((math.sin(a), -math.cos(a), 0))
        h = tree.ray_cast(V((0, 0, z)) + d * 3, -d)
        q = h[0] if h[0] is not None else V((0, 0, z)) + d * R0
        return q + d * off

    def plate(a, w0, w1, z0, z1, off, m):
        out, inn = [], []
        for r in range(ROWS + 1):
            t = r / ROWS
            z = z0 + (z1 - z0) * t
            hw = w0 + (w1 - w0) * t
            A = [a + hw * (2 * c / COLS - 1) for c in range(COLS + 1)]
            out.append([bm.verts.new(at(x, z, off - (0.004 if k in (0, COLS) else 0))) for k, x in enumerate(A)])
            inn.append([bm.verts.new(at(x, z, -0.012)) for x in A])
        fs = []
        for r in range(ROWS):
            for c in range(COLS):
                fs.append((out[r][c], out[r + 1][c], out[r + 1][c + 1], out[r][c + 1]))
            fs.append((out[r][0], inn[r][0], inn[r + 1][0], out[r + 1][0]))
            fs.append((out[r][COLS], out[r + 1][COLS], inn[r + 1][COLS], inn[r][COLS]))
        for c in range(COLS):
            fs.append((out[0][c], out[0][c + 1], inn[0][c + 1], inn[0][c]))
            fs.append((out[ROWS][c], inn[ROWS][c], inn[ROWS][c + 1], out[ROWS][c + 1]))
        for f in fs:
            bm.faces.new(f).material_index = m

    for i in range(n):
        a = math.radians(-spread + 2 * spread * i / max(1, n - 1))
        w = width / 0.29 * 0.86
        plate(a, w, w * 0.97, top, bottom, 0.012, mat)
        if trim is not None:
            plate(a, w * 1.02, w * 1.02, bottom + 0.03, bottom + 0.004, 0.017, trim)


def pauldron(bm, s, mat, r=0.13, tiers=1, trim=None, z=0.97, x=0.3):
    for t in range(tiers):
        zz = z - t * 0.07
        rr = r * (1 + t * 0.12)
        tube(bm, [((s * (x + t * 0.02), 0, zz - 0.05), rr, rr * 0.95), ((s * (x + t * 0.02), 0, zz + 0.02), rr * 0.95, rr * 0.9),
                  ((s * (x + t * 0.01), 0, zz + 0.08), rr * 0.5, rr * 0.5), ((s * x, 0, zz + 0.1), 0, 0)], sides=10, mat=mat, up=(0, -1, 0), cap0=True)
        if trim is not None:
            tube(bm, [((s * (x + t * 0.02), 0, zz - 0.06), rr * 1.03, rr * 0.98), ((s * (x + t * 0.02), 0, zz - 0.035), rr * 1.03, rr * 0.98)], sides=10, mat=trim)


def armor(o):
    def build(bm):
        kind = o["kind"]
        main = M(o["main"])
        dark = M(mul(hexcol(o["main"]), 0.55))
        trim = M(o.get("trim", GOLD))
        if kind == "robe":  # Poutnická zbroj – plátěná róba s provazovým pásem
            cuirass(bm, main, 0.95)
            tube(bm, [((0, 0, 0.52), 0.2, 0.14), ((0, 0, 0.25), 0.27, 0.19), ((0, 0, 0.0), 0.33, 0.23)], sides=12, mat=main, cap0=False)
            ring(bm, 0.03, 0.33, 0.23, dark, h=0.05)
            ring(bm, 0.5, 0.2, 0.135, M(o["belt"]), h=0.06, k=1.1)
            # uzel pásu a visící konce
            gem(bm, (0.06, -0.16, 0.5), 0.035, M(o["belt"]), axis=(0, -1, 0))
            for dx in (0.04, 0.08):
                tube(bm, [((dx, -0.16, 0.48), 0.015, 0.015), ((dx + 0.01, -0.2, 0.25), 0.012, 0.012)], sides=4, mat=M(o["belt"]))
            # překřížené klopy
            for s in (-1, 1):
                tube(bm, [((s * 0.12, -0.15, 1.02), 0.05, 0.012), ((-s * 0.06, -0.19, 0.56), 0.05, 0.012)], sides=4, mat=dark, phase=math.pi / 4)
            # krátké široké rukávy
            for s in (-1, 1):
                tube(bm, [((s * 0.27, 0, 0.98), 0.09, 0.09), ((s * 0.36, 0, 0.72), 0.13, 0.12)], sides=8, mat=main, cap1=False)
        elif kind == "iron":  # Železná plátová – ocelové pásy a kožená sukně
            cuirass(bm, main)
            for z, rx, ry in ((0.62, 0.22, 0.15), (0.71, 0.245, 0.16), (0.8, 0.27, 0.17)):
                ring(bm, z, rx, ry, dark, h=0.022, k=1.03)
            skirt(bm, M(o["leather"]))
            panels(bm, main, 5, 0.5, 0.15, 0.045, spread=60)
            ring(bm, 0.5, 0.2, 0.135, M(o["leather"]), h=0.05, k=1.1)
            box(bm, (0, -0.165, 0.5), (0.06, 0.02, 0.05), trim)
            for s in (-1, 1):
                pauldron(bm, s, main, tiers=2)
        elif kind == "battle":  # Bojová plátová – červená lamelová, zlaté lemy, vrstvené chrániče ramen
            cuirass(bm, main)
            for k in range(6):
                ring(bm, 0.56 + k * 0.07, 0.21 + k * 0.012, 0.145 + k * 0.004, dark if k % 2 else main, h=0.018, k=1.02)
            tube(bm, [(hit(bm, (0, 0, z)), 0.03, 0.008) for z in (0.98, 0.9, 0.8, 0.7, 0.62, 0.56)], sides=4, mat=trim, phase=math.pi / 4)
            skirt(bm, dark)
            panels(bm, main, 5, 0.5, 0.125, 0.05, spread=65, trim=trim)
            ring(bm, 0.5, 0.2, 0.135, M("2A1E1A"), h=0.05, k=1.1)
            for s in (-1, 1):
                pauldron(bm, s, main, r=0.14, tiers=3, trim=trim)
        elif kind == "scale":  # Šupinová – bronzové šupiny, kožešinový límec
            cuirass(bm, dark)
            for row in range(8):
                z = 0.58 + row * 0.055
                n = 7
                for i in range(n):
                    a = math.radians(-60 + 120 * i / (n - 1) + (8 if row % 2 else 0))
                    rx = 0.22 + 0.06 * min(1, row / 5)
                    gem(bm, (math.sin(a) * rx, -math.cos(a) * rx * 0.6 + 0.002, z), 0.035, main if (row + i) % 3 else M(o["accent"]),
                        axis=(math.sin(a) * 0.3, -1, -0.4), sides=5)
            tube(bm, [((0, 0, 0.98), 0.25, 0.16), ((0, 0, 1.05), 0.22, 0.15), ((0, 0, 1.1), 0.14, 0.1)], sides=10, mat=M(o["fur"]))
            skirt(bm, M(o["leather"]))
            panels(bm, main, 4, 0.5, 0.125, 0.055, spread=55, trim=M(o["accent"]))
            ring(bm, 0.5, 0.2, 0.135, M(o["leather"]), h=0.05, k=1.1)
            for s in (-1, 1):
                pauldron(bm, s, main, r=0.13, tiers=2, trim=M(o["accent"]))
        elif kind == "lion":  # Strážcovská – zlatá zdobená, lví hlava na hrudi, červený plášť
            tube(bm, [((0, 0.163, 1.0), 0.3, 0.02), ((0, 0.2, 0.7), 0.31, 0.02), ((0, 0.2, 0.4), 0.33, 0.02), ((0, 0.25, 0.02), 0.36, 0.02)], sides=4, mat=M(o["cape"]), phase=math.pi / 4)
            cuirass(bm, main)
            ring(bm, 0.62, 0.22, 0.15, trim, h=0.025, k=1.03)
            ring(bm, 0.96, 0.28, 0.16, trim, h=0.025, k=1.02)
            # lví hlava: hříva, tvář, oči
            for k in range(10):
                a = 2 * math.pi * k / 10
                gem(bm, (math.cos(a) * 0.085, -0.19, 0.8 + math.sin(a) * 0.085), 0.04, M(o["mane"]), axis=(0, -1, 0), sides=5)
            tube(bm, [((0, -0.17, 0.8), 0.075, 0.075), ((0, -0.21, 0.8), 0.06, 0.06)], sides=10, mat=trim, up=(0, 0, 1))
            for s in (-1, 1):
                gem(bm, (s * 0.025, -0.215, 0.82), 0.012, M(o["eyes"], glow=True))
            box(bm, (0, -0.22, 0.77), (0.025, 0.02, 0.02), M(o["mane"]))
            skirt(bm, dark, bottom=0.08)
            panels(bm, main, 5, 0.5, 0.08, 0.05, spread=65, trim=trim)
            ring(bm, 0.5, 0.2, 0.135, trim, h=0.05, k=1.1)
            for s in (-1, 1):
                pauldron(bm, s, main, r=0.15, tiers=2, trim=trim)
                # lví hřívy na ramenou
                for k in range(3):
                    tube(bm, [((s * (0.26 + k * 0.04), -0.03, 1.02), 0.028, 0.028), ((s * (0.3 + k * 0.05), -0.02, 1.16), 0, 0)], sides=4, mat=M(o["mane"]))
        elif kind == "star":  # Hvězdná – tmavě modrá, stříbrné lemy, svítící hvězda a krystaly
            cuirass(bm, main)
            ring(bm, 0.62, 0.22, 0.15, trim, h=0.022, k=1.03)
            ring(bm, 0.96, 0.28, 0.16, trim, h=0.022, k=1.02)
            # hvězda na hrudi (pěticípá)
            glow = M(o["glow"], glow=True)
            chest = [(hit(bm, (0, 0, 0.8)), [(hit(bm, (math.cos(a) * q, 0, 0.8 + math.sin(a) * q))) for q in (0.06, 0.12)]) for a in [math.pi / 2 + 2 * math.pi * k / 5 for k in range(5)]]
            for c0, (c1, c2) in chest:   # cípy leží na kyrysu
                tube(bm, [(c0 + V((0, -0.002, 0)), 0.03, 0.01), (c1 + V((0, -0.001, 0)), 0.016, 0.007), (c2 + V((0, 0.002, 0)), 0, 0)], sides=4, mat=trim, up=(0, -1, 0))
            gem(bm, chest[0][0] + V((0, -0.006, 0)), 0.036, glow, axis=(0, -1, 0))
            skirt(bm, dark, bottom=0.06)
            panels(bm, main, 5, 0.5, 0.06, 0.05, spread=65, trim=trim)
            ring(bm, 0.5, 0.2, 0.135, trim, h=0.05, k=1.1)
            for x in (-0.13, 0.0, 0.13):
                gem(bm, hit(bm, (x, 0, 0.5)) + V((0, -0.002, 0)), 0.02, glow, axis=(0, -1, 0))
            for s in (-1, 1):
                pauldron(bm, s, main, r=0.15, tiers=2, trim=trim)
                # krystalové rohy na ramenou
                k = o.get("spike", 1.0)
                tube(bm, [((s * 0.3, 0, 1.02), 0.045, 0.045), ((s * (0.3 + 0.08 * k), 0, 1.06 + 0.14 * k), 0.028, 0.028), ((s * (0.3 + 0.12 * k), 0.02 * k, 1.06 + 0.21 * k), 0, 0)], sides=6, mat=glow)
    return build


ARMOR = {
    "monk_plate": (dict(kind="robe", main="735848", belt="C9A86A"), (6, 0, -18)),
    "iron_plate": (dict(kind="iron", main="9CA2AA", leather="5A3A22"), (6, 0, -18)),
    "battle_plate": (dict(kind="battle", main="A8382C", trim=GOLD), (6, 0, -18)),
    "tiger_plate": (dict(kind="scale", main="D98E2A", accent="5A2A10", fur="6A4A2A", leather="4A3020"), (6, 0, -18)),
    "lion_plate": (dict(kind="lion", main="D9B24A", trim="F0D27A", mane="9A6A1E", eyes="FF3A1A", cape="8A1F1F"), (6, 0, -18)),
    "dragon_plate": (dict(kind="star", main="2E4A8A", trim="DDE4F0", glow="6AC8FF"), (6, 0, -18)),
    # v0.10 – Zapečetěný chrám
    "obsidian_plate": (dict(kind="battle", main="3A3440", trim="C83A2A"), (6, 0, -18)),
    "seal_plate": (dict(kind="star", main="5A1A20", trim="C8A050", glow="FF4A3A"), (6, 0, -18)),
    # v0.29.0 – Les šepotů
    "whisper_plate": (dict(kind="star", main="3E5A32", trim="A8824A", glow="7CFFD8", spike=0.45), (6, 0, -18)),
}


def main():
    os.makedirs(OUT_ICON, exist_ok=True)
    ids = ONLY.split(",") if ONLY else list(ARMOR)
    for mid in ids:
        o, rot = ARMOR[mid]
        fw.clear()
        ob = fw.make_object("Armor", armor(o))
        fw.export(ob, os.path.join(fw.RES, "Models", "Items", mid + ".fbx"))   # v0.11: zbroj ležící na zemi
        fw.render_icon(ob, 2, os.path.join(OUT_ICON, mid + ".png"), rot=rot)
        print("[Fuanoh] armor", mid, "verts=%d" % len(ob.data.vertices))


main()
