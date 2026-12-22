"""Výbava Fuanoh – helmy, štíty, boty a náramky (12 low-poly modelů) + ikony do inventáře, Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_gear.py -- [--only lion_shield] [--sheet]

Výstup:
    Unity/My project/Assets/_Project/Resources/Models/Gear/<id>.fbx
    Unity/My project/Assets/_Project/Resources/Icons/Gear/<id>.png   (128×128, průhledné pozadí, všechno 1 políčko)
    Tools/blender/previews/fuanoh_gear.png                           (s --sheet)
Pomocné funkce (trubice, čepele, materiály, export, render ikony) sdílí se skriptem fuanoh_weapons.py.
"""
import bpy, math, os, sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw
from fuanoh_weapons import M, tube, vt, slab, box, gem, hit, disc, arc, gd, mul, hexcol, GOLD

OUT_FBX = os.path.join(fw.RES, "Models", "Gear")
OUT_ICON = os.path.join(fw.RES, "Icons", "Gear")
ARGS = fw.ARGS
ONLY = fw.ONLY
SHEET = fw.SHEET


def torus(bm, R, r, mat, z=0.0, n=18, sides=6, sx=1.0):
    """Prstenec ležící v rovině XY (náramek, lem). Uzavřený – první bod = poslední."""
    pts = [((math.cos(2 * math.pi * i / n) * R * sx, math.sin(2 * math.pi * i / n) * R, z), r, r) for i in range(n + 1)]
    tube(bm, pts, sides=sides, mat=mat, cap0=False, cap1=False, up=(0, 0, 1))


# ---------------------------------------------------------------- helmy (počátek = spodní okraj, střed hlavy)
def helmet(o):
    def build(bm):
        c = M(o["metal"])
        dark = M(mul(hexcol(o["metal"]), 0.6))
        R = 0.15
        # kopule
        vt(bm, [(0.0, R), (0.06, R * 1.02), (0.12, R * 0.92), (0.17, R * 0.7), (0.205, R * 0.38), (0.22, 0)], c, sides=12, cap0=False)
        vt(bm, [(0.0, R * 0.96), (0.2, 0.0)], dark, sides=12, cap0=False)  # vnitřek
        vt(bm, [(-0.005, R * 1.06), (0.035, R * 1.06)], M(o.get("rim", mul(hexcol(o["metal"]), 0.75))), sides=12)
        kind = o["kind"]
        if kind == "trad":  # kožená přilba s chrániči uší a knoflíkem
            for s in (-1, 1):
                box(bm, (s * 0.145, 0.0, -0.05), (0.025, 0.12, 0.12), c)
            vt(bm, [(0.2, 0.035), (0.25, 0.03), (0.27, 0)], M(o.get("knob", "3A2416")), sides=8)
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                tube(bm, [((math.cos(a) * R * 1.0, math.sin(a) * R * 1.0, 0.04), 0.012, 0.012), ((math.cos(a) * R * 0.45, math.sin(a) * R * 0.45, 0.2), 0.01, 0.01)], sides=4, mat=dark)
        if kind == "iron":  # nánosník, lícnice a červený chochol
            box(bm, (0, -R * 1.05, -0.05), (0.03, 0.02, 0.13), c)
            for s in (-1, 1):
                box(bm, (s * 0.11, -0.08, -0.06), (0.06, 0.02, 0.12), c)
            for k in range(7):
                y = -0.1 + k * 0.035
                tube(bm, [((0, y, 0.2 - abs(y) * 0.4), 0.018, 0.012), ((0, y + 0.02, 0.33 - abs(y) * 0.5), 0.014, 0.01), ((0, y + 0.06, 0.37 - abs(y) * 0.6), 0, 0)],
                     sides=4, mat=M(o["plume"]))
        if kind == "horned":  # rohy
            for s in (-1, 1):
                tube(bm, [((s * 0.105, 0, 0.115), 0.038, 0.038), ((s * 0.2, 0, 0.17), 0.028, 0.028), ((s * 0.25, 0, 0.27), 0.018, 0.018), ((s * 0.23, 0, 0.36), 0, 0)],
                     sides=6, mat=M(o["horns"]))
            # v0.23.0: bez obličejové masky (čistě přilba) – jen čelní kování se zářícím kamenem nad okrajem
            for s in (-1, 1):
                path = []
                for t in range(5):   # kování kopíruje kopuli
                    a = s * (0.12 + 0.15 * t); d = V((math.sin(a), -math.cos(a), 0)); z = 0.045 + 0.018 * t
                    path.append((hit(bm, (0, 0, z), d) + d * 0.001, 0.011 - 0.0015 * t, 0.007))
                tube(bm, path, sides=5, mat=dark, up=(0, 0, 1))
            gem(bm, hit(bm, (0, 0, 0.052)) + V((0, -0.004, 0)), 0.02, M(o["eyes"], glow=True))
            vt(bm, [(0.2, 0.04), (0.26, 0.0)], M(GOLD), sides=6)
    return build


# ---------------------------------------------------------------- štíty (počátek = střed, líc míří k -Y)
def shield(o):
    def build(bm):
        c = M(o["face"])
        kind = o["kind"]
        if kind == "wood":  # dřevěný štít z prken s kováním
            w, h = 0.26, 0.34
            out = [(-w, h), (w, h), (w, -h * 0.4), (0, -h), (-w, -h * 0.4)]
            slab(bm, out, 0.04, c)
            # v0.13.1: prkna ve dvou odstínech, kovový lem po obvodu, nýty a puklice – kvalitou jako ostatní štíty
            alt = M(mul(hexcol(o["face"]), 0.82))
            zb = lambda x: -h * 0.4 - h * 0.6 * (1 - abs(x) / w) + 0.03   # spodní hrana obrysu (s rezervou)
            for x0 in (-w / 2, w / 2):   # každé druhé prkno tmavší
                x1 = x0 + w / 2
                slab(bm, [(x0 + 0.004, h - 0.01), (x1 - 0.004, h - 0.01), (x1 - 0.004, zb(x1)), (x0 + 0.004, zb(x0))], 0.006, alt, y=-0.022)
            seam = M(mul(hexcol(o["face"]), 0.55))
            for k in (-1, 0, 1):
                box(bm, (k * w * 0.5, -0.022, 0.0), (0.006, 0.006, h * 1.5), seam)
            met = M(o["metal"])
            rim = [(x * 1.0, z * 1.0) for x, z in out] + [out[0]]
            tube(bm, [((x, 0, z), 0.026, 0.016) for x, z in rim], sides=5, mat=met, up=(0, 1, 0))
            for z in (h * 0.6, -h * 0.2):
                box(bm, (0, -0.026, z), (w * 1.96, 0.012, 0.045), met)
                for x in (-w * 0.8, -w * 0.3, w * 0.3, w * 0.8):
                    gem(bm, (x, -0.034, z), 0.012, M(mul(hexcol(o["metal"]), 1.4)), axis=(0, -1, 0), sides=6)
            tube(bm, [((0, -0.02, h * 0.2), 0.085, 0.085), ((0, -0.04, h * 0.2), 0.08, 0.08), ((0, -0.07, h * 0.2), 0.05, 0.05), ((0, -0.085, h * 0.2), 0.0, 0.0)],
                 sides=10, mat=met, up=(0, 0, 1))
        else:  # kulatý štít
            R = o.get("r", 0.3)
            vt_y = lambda rings, mat, sides=20: tube(bm, [((0, y, 0), r, r) for y, r in rings], sides=sides, mat=mat, up=(0, 0, 1))
            vt_y([(0.03, R * 0.98), (0.0, R), (-0.03, R * 0.92), (-0.05, R * 0.4), (-0.055, 0.0)], c)
            torus_y = [((math.cos(2 * math.pi * i / 24) * R, -0.005, math.sin(2 * math.pi * i / 24) * R), 0.022, 0.022) for i in range(25)]
            tube(bm, torus_y, sides=5, mat=M(o["rim"]), cap0=False, cap1=False, up=(0, 1, 0))
            if kind == "round":
                torus_y2 = [((math.cos(2 * math.pi * i / 24) * R * 0.6, -0.04, math.sin(2 * math.pi * i / 24) * R * 0.6), 0.01, 0.01) for i in range(25)]
                tube(bm, torus_y2, sides=4, mat=M(o["rim"]), cap0=False, cap1=False, up=(0, 1, 0))
                vt_y([(-0.04, 0.08), (-0.08, 0.06), (-0.1, 0.0)], M(o["rim"]), sides=10)
                for k in range(8):
                    a = k * math.pi / 4
                    gem(bm, (math.cos(a) * R * 0.82, -0.025, math.sin(a) * R * 0.82), 0.015, M(o["rim"]), axis=(0, -1, 0))
            if kind == "lion":  # lví hlava: hříva z paprsků, tvář, oči, tlama
                mane = M(o["mane"])
                for k in range(14):
                    a = 2 * math.pi * k / 14
                    tube(bm, [((math.cos(a) * 0.08, -0.05, math.sin(a) * 0.08 + 0.01), 0.03, 0.01), ((math.cos(a) * 0.19, -0.04, math.sin(a) * 0.19 + 0.01), 0, 0)], sides=4, mat=mane)
                vt_y([(-0.04, 0.11), (-0.07, 0.1), (-0.09, 0.0)], M(o["lion"]), sides=12)
                for s in (-1, 1):
                    gem(bm, hit(bm, (s * 0.04, 0, 0.035)) + V((0, -0.001, 0)), 0.015, M(o["eyes"], glow=True))
                nose = M("3A2416")
                gem(bm, hit(bm, (0, 0, -0.003)) + V((0, 0.004, 0)), 0.02, nose, axis=(0, -1, 0))
                # tlama: zahnutá linka přímo na tváři
                tube(bm, [(hit(bm, (x, 0, -0.045 - 0.012 * abs(x) / 0.04)) + V((0, 0.001, 0)), 0.007, 0.006) for x in (-0.04, -0.02, 0.0, 0.02, 0.04)], sides=5, mat=nose, up=(0, 1, 0))
    return build


# ---------------------------------------------------------------- boty (pár pro ikonu, špička míří k -X, aby byl vidět bok; _worn = jedna bota)
def boots(o, single=False):
    """single=True: jedna bota na nohu postavy (počátek pod podrážkou pod holení, špička k -X)."""
    def build(bm):
        c = M(o["main"])
        sole = M(o.get("sole", "2A1E16"))
        for k, dy in enumerate((0.0,) if single else (0.07, -0.07)):
            ox = 0.06 * k
            y = dy
            vt(bm, [(0.06, 0.055), (0.2, 0.05), (0.3, 0.056)], c, sides=8, x=ox, y=y)                 # holeň
            tube(bm, [((ox + 0.03, y, 0.06), 0.06, 0.05), ((ox - 0.06, y, 0.05), 0.055, 0.045), ((ox - 0.14, y, 0.04), 0.035, 0.03)], sides=8, mat=c, up=(0, 0, 1))  # nárt
            # podrážka podle obrysu boty (dřív obdélník, který kolem dokola přečníval)
            out = [(0.066, 0.02), (0.055, 0.044), (0.02, 0.053), (-0.05, 0.053), (-0.1, 0.048), (-0.135, 0.036), (-0.15, 0.016)]
            out = out + [(x, -w) for x, w in reversed(out)]
            lo = [bm.verts.new((ox + x, y + w, 0.0)) for x, w in out]; hi = [bm.verts.new((ox + x, y + w, 0.02)) for x, w in out]
            fs = [bm.faces.new(lo), bm.faces.new(hi[::-1])] + [bm.faces.new((lo[i], hi[i], hi[(i + 1) % len(out)], lo[(i + 1) % len(out)])) for i in range(len(out))]
            for f in fs:
                f.material_index = sole
            vt(bm, [(0.29, 0.062), (0.33, 0.062)], M(o.get("cuff", o["main"])), sides=8, x=ox, y=y)
            if o.get("laces"):
                for z in (0.1, 0.15, 0.2, 0.25):
                    box(bm, (ox - 0.05, y, z), (0.012, 0.07, 0.01), M(o["laces"]))
            if o.get("plates"):
                for z in (0.12, 0.2):
                    vt(bm, [(z - 0.025, 0.06), (z + 0.025, 0.06)], M(o["plates"]), sides=8, x=ox, y=y)
                tube(bm, [((ox - 0.03, y, 0.0555), 0.0595, 0.0495), ((ox - 0.06, y, 0.0535), 0.0585, 0.0485), ((ox - 0.105, y, 0.0485), 0.049, 0.0415), ((ox - 0.125, y, 0.045), 0.041, 0.035)], sides=8, mat=M(o["plates"]), up=(0, 0, 1))
            if o.get("wing"):
                slab(bm, [(ox + 0.035, 0.26), (ox + 0.15, 0.36), (ox + 0.11, 0.27), (ox + 0.16, 0.26), (ox + 0.045, 0.2)], 0.012, M(o["wing"]), y=y - 0.04 if dy < 0 else y + 0.04)
            if o.get("trim"):
                vt(bm, [(0.262, 0.0585), (0.278, 0.0585)], M(o["trim"]), sides=8, x=ox, y=y)
    return build


# ---------------------------------------------------------------- náramky (prstenec, ikona trochu z nadhledu)
def bracelet(o):
    def build(bm):
        c = M(o["main"])
        kind = o["kind"]
        if kind == "beads":
            n = 12
            for i in range(n):
                a = 2 * math.pi * i / n
                gem(bm, (math.cos(a) * 0.1, math.sin(a) * 0.1, 0), 0.03, c if i % 3 else M(o["accent"]), axis=(0, 0, 1), sides=7)
            torus(bm, 0.1, 0.006, M("3A2416"))
        else:
            for z in (-0.015, 0.0, 0.015):
                torus(bm, 0.1, 0.014, c, z=z, n=20)
            if kind == "copper":
                for i in range(8):
                    a = 2 * math.pi * i / 8
                    box(bm, (math.cos(a) * 0.114, math.sin(a) * 0.114, 0), (0.02, 0.02, 0.05), M(o["accent"]))
            if kind == "silver":
                for i in range(5):
                    a = 2 * math.pi * i / 5
                    gem(bm, (math.cos(a) * 0.117, math.sin(a) * 0.117, 0), 0.02, M(o["gem"], glow=True), axis=(math.cos(a), math.sin(a), 0))
                torus(bm, 0.1, 0.007, M(GOLD), z=0.03)
                torus(bm, 0.1, 0.007, M(GOLD), z=-0.03)
    return build



# ---------------------------------------------------------------- stříbrná medaile s koněm (vyvolá koně), líc míří k -Y
def medal(o):
    def build(bm):
        silver, dark = M(o["main"]), M(o["dark"])
        disc(bm, (0, 0, 0), 0.1, 0.022, silver, sides=24)
        torus_y = [((math.cos(2 * math.pi * i / 24) * 0.1, -0.012, math.sin(2 * math.pi * i / 24) * 0.1), 0.012, 0.012) for i in range(25)]
        tube(bm, torus_y, sides=6, mat=dark, cap0=False, cap1=False, up=(0, -1, 0))   # vroubkovaný okraj
        # koňská hlava z profilu (vystouplý reliéf)
        head = [(-0.045, -0.06), (-0.03, -0.01), (-0.05, 0.03), (-0.035, 0.065), (-0.01, 0.07), (0.0, 0.085), (0.012, 0.06),
                (0.045, 0.02), (0.06, -0.015), (0.05, -0.03), (0.02, -0.01), (0.02, -0.06)]
        slab(bm, head, 0.012, dark, y=-0.014)
        gem(bm, (0.018, -0.022, 0.035), 0.008, M("2A6ADA"), axis=(0, -1, 0))
        # stuha nahoře (modrá a červená)
        slab(bm, [(-0.05, 0.09), (-0.015, 0.09), (-0.03, 0.2), (-0.07, 0.2)], 0.01, M(o["ribbon1"]), y=0.004)
        slab(bm, [(0.015, 0.09), (0.05, 0.09), (0.07, 0.2), (0.03, 0.2)], 0.01, M(o["ribbon2"]), y=0.004)
        box(bm, (0, 0.0, 0.205), (0.15, 0.016, 0.022), M(GOLD))
    return build

LEATHER = (0.55, 0.38, 0.22)
STEEL = (0.75, 0.78, 0.82)
WOOD = (0.6, 0.42, 0.25)
GEAR = {
    "trad_helmet": ("helmet", (20, 0, -30), dict(kind="trad", metal=gd(0.5, 0.4, 0.3))),
    "iron_helmet": ("helmet", (20, 0, -30), dict(kind="iron", metal=gd(0.6, 0.62, 0.66), plume="C83A2A")),
    "horned_helmet": ("helmet", (20, 0, -30), dict(kind="horned", metal=gd(0.55, 0.45, 0.3), horns="E8E0C8", eyes="FF5A1A")),
    "horse_medal": ("medal", (0, 0, 0), dict(main=gd(0.82, 0.84, 0.9), dark="8A8E99", ribbon1="2A4AA8", ribbon2="A82A2A")),
    "battle_shield": ("shield", (0, 0, -20), dict(kind="wood", face=gd(0.5, 0.35, 0.2), metal="5A5A66")),
    "round_shield": ("shield", (0, 0, -20), dict(kind="round", face=gd(0.65, 0.65, 0.7), rim="4A4A55")),
    "lion_shield": ("shield", (0, 0, -20), dict(kind="lion", face=gd(0.85, 0.7, 0.3), rim="8A5A1A", mane="B8862E", lion="E8C060", eyes="FF3A1A")),
    "leather_shoes": ("boots", (10, 0, -15), dict(main=gd(*LEATHER), laces="E8DCC0")),
    "iron_shoes": ("boots", (10, 0, -15), dict(main=gd(*[x * 0.6 for x in STEEL]), plates=gd(*STEEL), cuff=gd(*STEEL), sole="1A1A1A")),
    "steel_shoes": ("boots", (10, 0, -15), dict(main=gd(0.7, 0.75, 0.8), plates="DDE4F0", trim=GOLD, cuff=GOLD, wing="F0F0F8", sole="1A1A22")),
    "wood_bracelet": ("bracelet", (55, 0, -10), dict(kind="beads", main=gd(*WOOD), accent="3A6A3A")),
    "copper_bracelet": ("bracelet", (55, 0, -10), dict(kind="copper", main=gd(0.85, 0.5, 0.3), accent="5A2A10")),
    "silver_bracelet": ("bracelet", (55, 0, -10), dict(kind="silver", main=gd(0.85, 0.88, 0.95), gem="4AA8FF")),
    # v0.10 – Zapečetěný chrám
    "rune_helmet": ("helmet", (20, 0, -30), dict(kind="horned", metal=gd(0.32, 0.28, 0.34), horns="2A2228", eyes="FF3A2A")),
    "temple_shield": ("shield", (0, 0, -20), dict(kind="lion", face=gd(0.4, 0.16, 0.14), rim="1A1418", mane="5A1A14", lion="8A8090", eyes="FF3A2A")),
    "rune_shoes": ("boots", (10, 0, -15), dict(main=gd(0.3, 0.27, 0.32), plates="4A4250", trim="C83A2A", cuff="1A1418", sole="0E0A0C")),
    "gold_bracelet": ("bracelet", (55, 0, -10), dict(kind="silver", main=gd(1.0, 0.8, 0.35), gem="FF3A2A")),
    # v0.29.0 – Les šepotů
    "whisper_helmet": ("helmet", (20, 0, -30), dict(kind="horned", metal=gd(0.36, 0.44, 0.26), horns="8A6A42", eyes="7CFFD8")),
    "whisper_shield": ("shield", (0, 0, -20), dict(kind="lion", face=gd(0.42, 0.3, 0.18), rim="6E8F3C", mane="4F7F35", lion="A88A5A", eyes="7CFFD8")),
    "whisper_shoes": ("boots", (10, 0, -15), dict(main=gd(0.4, 0.29, 0.18), plates="6E8F3C", trim="7CFFD8", cuff="4F7F35", sole="2A1C10")),
    "amber_bracelet": ("bracelet", (55, 0, -10), dict(kind="beads", main=gd(0.5, 0.35, 0.2), accent="FFB030")),
}
BUILDERS = {"helmet": helmet, "shield": shield, "boots": boots, "bracelet": bracelet, "medal": medal}


def sheet(ids):
    W, cols = 128, 6
    rows = math.ceil(len(ids) / cols)
    H = rows * W
    img = bpy.data.images.new("sheet", W * cols, H, alpha=True)
    buf = [0.18, 0.16, 0.14, 1.0] * (W * cols * H)
    for i, mid in enumerate(ids):
        src = bpy.data.images.load(os.path.join(OUT_ICON, mid + ".png"))
        sw, sh = src.size
        px = list(src.pixels)
        ox, oy = (i % cols) * W, H - (i // cols + 1) * W
        for y in range(sh):
            for x in range(sw):
                s = (y * sw + x) * 4
                a = px[s + 3]
                d = ((oy + y) * W * cols + ox + x) * 4
                for k in range(3):
                    buf[d + k] = buf[d + k] * (1 - a) + px[s + k] * a
    img.pixels = buf
    img.filepath_raw = os.path.join(fw.OUT_PREV, "fuanoh_gear.png")
    img.file_format = "PNG"
    img.save()


def main():
    os.makedirs(OUT_FBX, exist_ok=True)
    os.makedirs(OUT_ICON, exist_ok=True)
    ids = ONLY.split(",") if ONLY else list(GEAR)
    for mid in ids:
        kind, rot, o = GEAR[mid]
        fw.clear()
        ob = fw.make_object("Gear", BUILDERS[kind](o))
        fw.export(ob, os.path.join(OUT_FBX, mid + ".fbx"))
        fw.render_icon(ob, 1, os.path.join(OUT_ICON, mid + ".png"), rot=rot)
        print("[Fuanoh] gear", mid, "verts=%d" % len(ob.data.vertices))
        if kind == "boots":
            # obutá varianta: jedna bota, Rigs.cs ji dá na každou nohu
            fw.clear()
            ob = fw.make_object("Gear", boots(o, single=True))
            fw.export(ob, os.path.join(OUT_FBX, mid + "_worn.fbx"))
            print("[Fuanoh] gear", mid + "_worn", "verts=%d" % len(ob.data.vertices))
    if SHEET:
        fw.clear()
        sheet(list(GEAR))
        print("[Fuanoh] sheet")


main()
