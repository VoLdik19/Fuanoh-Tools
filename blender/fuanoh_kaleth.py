"""v0.24.0: Přístav Kaleth – pouštní přístavní město (L2). Low-poly modely ve stylu fuanoh_buildings / fuanoh_props, Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_kaleth.py -- [--only id1,id2] [--render] [--icons]

Výstup:
    Resources/Models/Props/<id>.fbx   – stavby a prostředí (domy, brána, stánek, palmy, molo, lodě, maják, aréna, štola, žíly rudy, ruiny)
    Resources/Models/Items/<id>.fbx   – předměty (prut, návnada, krumpáč, ryby, perla, rudy); prut a krumpáč drží hra i v ruce
    Resources/Icons/Items/<id>.png    – ikony předmětů (--icons)
    Tools/blender/previews/kaleth_props.png, kaleth_items.png  (--render)

Materiály: Col_RRGGBB pevná barva, Glow_RRGGBB svítí, Tint_RRGGBB = barva instance × odstín (plachty, markýzy, kopule, listí palem).
Osa Z nahoru, předek k -Y, počátek = střed spodku. Výjimky: molo a lodě mají počátek na horní hraně prken / na čáře ponoru,
prut a krumpáč v místě úchopu (násada míří k +Z).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw
from fuanoh_weapons import tube, vt, box, slab, gem, MAT_ORDER

OUT_PROPS = os.path.join(fw.RES, "Models", "Props")
OUT_ITEMS = os.path.join(fw.RES, "Models", "Items")
OUT_ICONS = os.path.join(fw.RES, "Icons", "Items")
ARGS = fw.ARGS
ONLY = fw.ONLY
RENDER = "--render" in ARGS
ICONS = "--icons" in ARGS


def C(h):
    return fw.M(h)


def G(h):
    return fw.M(h, glow=True)


def T(h="FFFFFF"):
    name = "Tint_" + h
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


# paleta pouštního města (stejné tóny používá hra pro terén a dlažbu)
SAND, STONE, STONE_D, PLASTER, PLASTER_D = "D8BE8E", "C4A574", "9E8058", "E8D7B4", "CDB892"
WOOD, DARK, ROPE, IRON = "6B452A", "47301C", "B89A64", "3A3A3E"


# ================================================================== pomocné tvary
def thin(bm, pts, t, mat):
    """Tenká uzavřená deska z mnohoúhelníku pts (3D body), tloušťka t proti normále – plachty, listy, prapory."""
    pts = [V(p) for p in pts]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    n = n.normalized() if n.length > 1e-9 else V((0, 0, 1))
    a = [bm.verts.new(p) for p in pts]
    b = [bm.verts.new(p - n * t) for p in pts]
    fs = [bm.faces.new(a), bm.faces.new(list(reversed(b)))]
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k
        fs.append(bm.faces.new((a[j], a[i], b[i], b[j])))
    for f in fs:
        f.material_index = mat
    return fs


def block(bm, c, W, D, H, mat, batter=0.0):
    """Kvádr se zešikmenými stěnami (hliněné zdi se ke střeše mírně zužují). c = střed spodku."""
    cx, cy, z0 = c
    b = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]
    k = batter
    t = [(x - math.copysign(k, x), y - math.copysign(k, y)) for x, y in b]
    vb = [bm.verts.new((cx + x, cy + y, z0)) for x, y in b]
    vtp = [bm.verts.new((cx + x, cy + y, z0 + H)) for x, y in t]
    fs = [bm.faces.new(list(reversed(vb))), bm.faces.new(vtp)]
    for i in range(4):
        j = (i + 1) % 4
        fs.append(bm.faces.new((vb[i], vb[j], vtp[j], vtp[i])))
    for f in fs:
        f.material_index = mat
    return fs


def arch_outline(w, h, n=6):
    """Obrys oblouku (dveře, okna) v rovině XZ: obdélník s půlkruhem nahoře, počátek = střed spodku."""
    r = w / 2
    pts = [(-r, 0.0), (r, 0.0)]
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((r * math.cos(a), h - r + r * math.sin(a)))
    return pts


def arch(bm, x, y, z, w, h, mat, t=0.06, face=-1, frame=None):
    """Obloukový otvor na stěně (tmavá výplň vystouplá o t), volitelně rám."""
    out = [(x + px, z + pz) for px, pz in arch_outline(w, h)]
    slab(bm, out, t, mat, y=y + face * t / 2)
    if frame is not None:
        fr = [(x + px * 1.18, z - 0.02 + pz * 1.06) for px, pz in arch_outline(w, h)]
        slab(bm, fr, t * 0.6, frame, y=y + face * t * 0.15)


def side_arch(bm, x, y, z, w, h, mat, t=0.06, face=1):
    """Oblouk na boční stěně (rovina YZ)."""
    out = arch_outline(w, h)
    f = [bm.verts.new((x + face * t, y + px, z + pz)) for px, pz in out]
    b = [bm.verts.new((x - face * 0.01, y + px, z + pz)) for px, pz in out]
    fs = [bm.faces.new(f), bm.faces.new(list(reversed(b)))]
    n = len(out)
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((f[i], b[i], b[j], f[j])))
    for q in fs:
        q.material_index = mat


def parapet(bm, cx, cy, z, W, D, mat, h=0.45, th=0.22, merlon=True):
    """Atika kolem ploché střechy, nahoře zubatá (střídá vyšší a nižší zuby)."""
    for sy in (-1, 1):
        box(bm, (cx, cy + sy * (D / 2 - th / 2), z + h / 2), (W, th, h), mat)
    for sx in (-1, 1):
        box(bm, (cx + sx * (W / 2 - th / 2), cy, z + h / 2), (th, D - 2 * th, h), mat)
    if merlon:
        n = max(2, int(W / 1.1))
        for i in range(n):
            x = cx - W / 2 + (i + 0.5) * W / n
            for sy in (-1, 1):
                vt(bm, [(z + h, 0.15), (z + h + 0.18, 0.15), (z + h + 0.3, 0.0)], mat, sides=4, x=x, y=cy + sy * (D / 2 - th / 2))


def vigas(bm, cx, y, z, W, n, mat, face=-1):
    """Trámy stropu vyčnívající ze zdi."""
    for i in range(n):
        x = cx - W / 2 + (i + 0.5) * W / n
        tube(bm, [((x, y - face * 0.1, z), 0.075, 0.075), ((x, y + face * 0.45, z - 0.02), 0.07, 0.07)], 6, mat)


def dome(bm, c, r, mat, h=None, sides=14, tip=True, rim=None):
    """Kopule (polokoule s cibulovou špičkou)."""
    h = h or r
    x, y, z = c
    rings = [(z, r), (z + h * 0.35, r * 0.97), (z + h * 0.65, r * 0.82), (z + h * 0.88, r * 0.5), (z + h, r * 0.12)]
    if tip:
        rings.append((z + h * 1.12, 0.0))
    vt(bm, rings, mat, sides=sides, x=x, y=y)
    if rim is not None:
        vt(bm, [(z - 0.12, r * 1.06), (z + 0.02, r * 1.06)], rim, sides=sides, x=x, y=y)


def awning(bm, x, y, z, w, depth, mat, face=-1, drop=0.35, poles=True):
    """Látková markýza nad vchodem: šikmá plachta s cípy, dvě tyčky."""
    y1 = y + face * depth
    v = [bm.verts.new(p) for p in ((x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y1, z - drop), (x - w / 2, y1, z - drop))]
    v2 = [bm.verts.new(V(p.co) + V((0, 0, 0.04))) for p in v]
    fs = [bm.faces.new(v), bm.faces.new(list(reversed(v2)))]
    for i in range(4):
        j = (i + 1) % 4
        fs.append(bm.faces.new((v[i], v[j], v2[j], v2[i])))
    for f in fs:
        f.material_index = mat
    # cípy na předním okraji
    n = max(3, int(w / 0.45))
    for i in range(n):
        a = x - w / 2 + i * w / n
        b = a + w / n
        tri = [(a, z - drop), (b, z - drop), ((a + b) / 2, z - drop - 0.2)]
        slab(bm, tri, 0.02, mat, y=y1)
    if poles:
        for sx in (-1, 1):
            tube(bm, [((x + sx * w / 2 * 0.95, y1, 0.0), 0.04, 0.04), ((x + sx * w / 2 * 0.95, y1, z - drop + 0.05), 0.035, 0.035)], 6, C(WOOD))


def pot(bm, x, y, z, s, mat):
    vt(bm, [(z, 0.1 * s), (z + 0.15 * s, 0.2 * s), (z + 0.32 * s, 0.17 * s), (z + 0.42 * s, 0.09 * s), (z + 0.48 * s, 0.11 * s)], mat, sides=8, x=x, y=y)


def basket(bm, x, y, z, r, mat, fill=None):
    vt(bm, [(z, r * 0.75), (z + r * 0.6, r), (z + r * 0.65, r * 1.04)], mat, sides=8, x=x, y=y)
    if fill is not None:
        rnd = random.Random(int(x * 100 + y * 37))
        for k in range(5):
            a = k * 1.3
            fw.tube(bm, [((x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45, z + r * 0.62), 0.0, 0.0),
                         ((x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45, z + r * 0.72), r * 0.32, r * 0.32),
                         ((x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45, z + r * 0.9), 0.0, 0.0)], 6, fill[k % len(fill)])


def rock_blob(bm, c, r, mat, seed, sides=7, squash=0.8, jit=0.22):
    rnd = random.Random(seed)
    c = V(c)
    rings = [(-1.0, 0.0), (-0.7, 0.7), (-0.2, 1.0), (0.35, 0.92), (0.75, 0.55), (1.0, 0.0)]
    pts = [(c + V((0, 0, z * r[2] if isinstance(r, tuple) else z * r * squash)), rr, rr) for z, rr in rings]
    rx = r[0] if isinstance(r, tuple) else r
    ry = r[1] if isinstance(r, tuple) else r
    fs = tube(bm, [(p, k * rx, k * ry) for p, k, _ in pts], sides=sides, mat=mat, up=(1, 0, 0))
    vs = {v for f in fs for v in f.verts}
    for v in vs:
        v.co += V((rnd.uniform(-jit, jit) * rx, rnd.uniform(-jit, jit) * ry, rnd.uniform(-jit, jit) * 0.5 * rx))
    return fs


# ================================================================== DOMY
def kaleth_house_a(bm):
    """Přízemní hliněný dům 7 × 6 m: plochá střecha se zubatou atikou, vyčnívající trámy, obloukové dveře a okna,
    látková markýza nad vchodem (Tint), schody na střechu po boku, hrnce a koberec na střeše."""
    W, D, H = 7.0, 6.0, 3.4
    wall, base, dark = C(PLASTER), C(STONE_D), C("2E241C")
    box(bm, (0, 0, 0.15), (W + 0.4, D + 0.4, 0.3), base)
    block(bm, (0, 0, 0.3), W, D, H, wall, batter=0.08)
    box(bm, (0, 0, 0.3 + H + 0.06), (W - 0.1, D - 0.1, 0.14), C(PLASTER_D))
    parapet(bm, 0, 0, 0.3 + H, W - 0.16, D - 0.16, wall)
    vigas(bm, 0, -D / 2, 0.3 + H - 0.35, W, 6, C(WOOD))
    vigas(bm, 0, D / 2, 0.3 + H - 0.35, W, 6, C(WOOD), face=1)
    arch(bm, -0.6, -D / 2 + 0.02, 0.3, 1.2, 2.2, dark, t=0.08, frame=C(STONE))
    for x in (1.8,):
        arch(bm, x, -D / 2 + 0.02, 1.5, 0.7, 1.0, dark, t=0.06, frame=C(STONE))
    arch(bm, -2.6, -D / 2 + 0.02, 1.6, 0.5, 0.8, dark, t=0.06)
    for sx in (-1, 1):
        side_arch(bm, sx * (W / 2 - 0.04), 0.6, 1.5, 0.7, 1.0, dark, face=sx)
    arch(bm, 1.2, D / 2 - 0.02, 1.5, 0.7, 1.0, dark, t=0.06, face=1)
    awning(bm, -0.6, -D / 2, 2.85, 2.0, 1.4, T("FFFFFF"))
    # venkovní schodiště na střechu (pravý bok)
    for i in range(9):
        z = 0.3 + (i + 1) * H / 9
        box(bm, (W / 2 + 0.55, -D / 2 + 0.9 + i * 0.5, z / 2), (1.0, 0.5, z), C(PLASTER_D))
    # na střeše: hrnce, koberec, sušené prádlo
    box(bm, (-1.4, 0.8, 0.3 + H + 0.14), (2.0, 1.3, 0.02), T("D8D8D8"))
    for k, (x, y) in enumerate(((2.3, 1.9), (2.0, 2.3), (2.6, 2.4))):
        pot(bm, x, y, 0.3 + H + 0.13, 1.4 - k * 0.2, C("B06A3C"))
    for sx in (-1, 1):
        tube(bm, [((sx * 2.6, -1.6, 0.3 + H), 0.03, 0.03), ((sx * 2.6, -1.6, 0.3 + H + 1.3), 0.03, 0.03)], 5, C(WOOD))
    tube(bm, [((-2.6, -1.6, 0.3 + H + 1.25), 0.01, 0.01), ((2.6, -1.6, 0.3 + H + 1.25), 0.01, 0.01)], 4, C(ROPE))
    for k, x in enumerate((-1.6, -0.3, 1.1)):
        box(bm, (x, -1.6, 0.3 + H + 0.85), (0.9, 0.02, 0.75), C(("E0DCD0", "B84A3A", "3A6A9A")[k]))
    # hrnce u zdi
    pot(bm, -W / 2 - 0.3, -D / 2 + 0.8, 0.0, 1.6, C("B06A3C"))
    pot(bm, -W / 2 - 0.35, -D / 2 + 1.5, 0.0, 1.2, C("9A5A30"))


def kaleth_house_b(bm):
    """Patrový dům 8 × 6 m: přízemí, ustoupené patro s terasou a malou kopulí (Tint), dřevěný balkon s mřížkou."""
    W, D, H1, H2 = 8.0, 6.0, 3.6, 3.0
    wall, wall2, base, dark = C(PLASTER), C("E2CFA6"), C(STONE_D), C("2E241C")
    box(bm, (0, 0, 0.15), (W + 0.4, D + 0.4, 0.3), base)
    block(bm, (0, 0, 0.3), W, D, H1, wall, batter=0.06)
    box(bm, (0, 0, 0.3 + H1 + 0.07), (W + 0.12, D + 0.12, 0.14), C(STONE))
    parapet(bm, 0, 0, 0.3 + H1 + 0.14, W, D, wall, h=0.55, merlon=False)
    z2 = 0.3 + H1 + 0.14
    W2, D2 = 5.0, 4.4
    block(bm, (0.9, 0.6, z2), W2, D2, H2, wall2, batter=0.05)
    parapet(bm, 0.9, 0.6, z2 + H2, W2, D2, wall2)
    dome(bm, (1.6, 1.0, z2 + H2), 1.25, T("FFFFFF"), rim=C(STONE))
    vigas(bm, 0, -D / 2, 0.3 + H1 - 0.4, W, 7, C(WOOD))
    vigas(bm, 0.9, 0.6 - D2 / 2, z2 + H2 - 0.35, W2, 4, C(WOOD))
    arch(bm, 0.0, -D / 2 + 0.02, 0.3, 1.4, 2.5, dark, t=0.08, frame=C(STONE))
    for x in (-2.6, 2.6):
        arch(bm, x, -D / 2 + 0.02, 1.5, 0.75, 1.1, dark, t=0.06, frame=C(STONE))
    for x in (0.0, 1.8):
        arch(bm, x, 0.6 - D2 / 2 + 0.02, z2 + 0.9, 0.7, 1.2, dark, t=0.06, frame=C(STONE))
    for sx in (-1, 1):
        side_arch(bm, sx * (W / 2 - 0.04), -1.0, 1.5, 0.75, 1.1, dark, face=sx)
    # balkon s dřevěnou mřížkou (mašrabíja) na levé straně patra
    bx, by = -2.0, 0.6 - D2 / 2 - 0.05
    box(bm, (bx, by - 0.45, z2 + 0.6), (1.8, 0.9, 0.12), C(WOOD))
    for i in range(7):
        box(bm, (bx - 0.85 + i * 0.283, by - 0.88, z2 + 1.2), (0.05, 0.05, 1.1), C(DARK))
    for k in range(3):
        box(bm, (bx, by - 0.88, z2 + 0.8 + k * 0.4), (1.8, 0.05, 0.05), C(DARK))
    box(bm, (bx, by - 0.45, z2 + 1.85), (2.0, 1.0, 0.08), T("D0D0D0"))
    awning(bm, 0.0, -D / 2, 3.1, 2.4, 1.5, T("FFFFFF"))
    for k, (x, y) in enumerate(((-3.2, 2.2), (-2.8, 2.5))):
        pot(bm, x, y, z2, 1.5 - k * 0.3, C("B06A3C"))


def kaleth_tower(bm):
    """Strážní věž 4,5 × 4,5 m, 12 m: kamenné pásy, obloukové okénko nahoře, ochoz s atikou a kopule (Tint)."""
    s, H = 4.5, 11.0
    wall, band, dark = C(STONE), C(STONE_D), C("2E241C")
    box(bm, (0, 0, 0.2), (s + 0.6, s + 0.6, 0.4), band)
    block(bm, (0, 0, 0.4), s, s, H, wall, batter=0.35)
    for z in (3.5, 7.0):
        box(bm, (0, 0, z), (s - 0.35 * z / H * 2 + 0.16, s - 0.35 * z / H * 2 + 0.16, 0.22), band)
    top = 0.4 + H
    st = s - 0.7
    box(bm, (0, 0, top + 0.1), (st + 0.8, st + 0.8, 0.2), band)
    parapet(bm, 0, 0, top + 0.2, st + 0.8, st + 0.8, wall, h=0.6)
    dome(bm, (0, 0, top + 0.2), 1.3, T("FFFFFF"), h=1.6, rim=C(STONE))
    arch(bm, 0, -s / 2 + 0.3, 0.4, 1.2, 2.2, dark, t=0.1, frame=C(STONE_D))
    for z in (4.6, 8.2):
        arch(bm, 0, -(s - 0.7 * z / H) / 2 + 0.02, z, 0.5, 1.0, dark, t=0.06)
        for sx in (-1, 1):
            side_arch(bm, sx * ((s - 0.7 * z / H) / 2 - 0.02), 0, z, 0.5, 1.0, dark, face=sx)
    # prapor na tyči
    tube(bm, [((0, 0, top + 1.8), 0.04, 0.04), ((0, 0, top + 3.6), 0.03, 0.03)], 6, C(WOOD))
    slab(bm, [(0.03, top + 3.5), (1.3, top + 3.3), (1.0, top + 3.05), (1.3, top + 2.8), (0.03, top + 2.85)], 0.02, T("B0B0B0"))


def kaleth_gate(bm):
    """Městská brána: dvě věže s kopulemi, mezi nimi oblouk (průchod 8 m, výška 6 m), nápisová deska a lucerny."""
    wall, band, dark = C(STONE), C(STONE_D), C("2E241C")
    for sx in (-1, 1):
        x = sx * 6.0
        box(bm, (x, 0, 0.25), (4.4, 4.4, 0.5), band)
        block(bm, (x, 0, 0.5), 4.0, 4.0, 9.0, wall, batter=0.2)
        box(bm, (x, 0, 9.6), (4.0, 4.0, 0.2), band)
        parapet(bm, x, 0, 9.7, 4.0, 4.0, wall, h=0.5)
        dome(bm, (x, 0, 9.7), 1.2, T("FFFFFF"), h=1.5, rim=C(STONE))
        arch(bm, x, -2.0, 5.0, 0.5, 1.1, dark, t=0.06)
        arch(bm, x, -1.85, 1.0, 0.6, 1.4, dark, t=0.06)
        for k in range(2):
            vt(bm, [(6.6 - k * 0.05, 0.1), (6.8, 0.14), (7.0, 0.14), (7.1, 0.05)], G("FFC060"), sides=6, x=x - sx * 2.2, y=-2.3)
    # oblouk nad průchodem (průchod 8 m, vrchol 6 m)
    pts = []
    n = 10
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((4.0 * math.cos(a), 2.0 + 4.0 * math.sin(a)))
    outline = [(4.0, 8.4), (-4.0, 8.4)] + list(reversed(pts))
    slab(bm, outline, 2.6, wall)
    box(bm, (0, 0, 8.55), (8.4, 2.9, 0.3), band)
    parapet(bm, 0, 0, 8.7, 8.0, 2.6, wall, h=0.45)
    box(bm, (0, -1.35, 7.2), (3.2, 0.12, 0.9), C("3A5A7A"))
    box(bm, (0, -1.42, 7.2), (2.8, 0.05, 0.55), C("E0B84A"))


def kaleth_fountain(bm):
    """Kašna na náměstí: osmiboká nádrž, uprostřed sloupek s miskou, voda (modrá) a dlaždicový lem."""
    stone, band = C(STONE), C(STONE_D)
    vt(bm, [(0.0, 3.0), (0.25, 3.0), (0.3, 3.1), (0.75, 3.1), (0.8, 2.85), (0.82, 2.85)], stone, sides=8)
    vt(bm, [(0.55, 2.8), (0.6, 2.8)], C("3F7FA0"), sides=8)
    vt(bm, [(0.6, 0.5), (1.5, 0.35), (1.6, 0.6), (1.75, 1.1), (1.85, 1.15), (1.9, 0.2), (2.4, 0.12), (2.5, 0.3), (2.6, 0.0)], band, sides=8)
    vt(bm, [(1.78, 1.05), (1.82, 1.05)], C("4A90B0"), sides=8)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        box(bm, (math.cos(a) * 3.05, math.sin(a) * 3.05, 0.86), (0.35, 0.35, 0.12), C("3A6A8A"))


# ================================================================== STÁNEK (remaster pro všechna města)
def market_stall(bm):
    """v0.24.0: stánek za obchodníkem. Pult z prken s police, čtyři sloupky, šikmá pruhovaná plachta (Tint = barva obchodu)
    s cípy, na pultu košíky s ovocem, hrnce a role látek, vedle bedna a pytel. Předek (k -Y) míří stejně jako obchodník."""
    wood, dark, cloth, cloth2 = C("7A5232"), C("4A3020"), T("FFFFFF"), T("B4B4B4")
    W, D = 3.0, 1.3
    # pult
    box(bm, (0, 0, 0.47), (W, D, 0.94), wood)
    for i in range(7):
        box(bm, (-W / 2 + 0.2 + i * (W - 0.4) / 6, -D / 2 - 0.02, 0.47), (0.12, 0.03, 0.9), dark)
    box(bm, (0, -D / 2 - 0.03, 0.12), (W, 0.04, 0.12), dark)
    box(bm, (0, 0, 0.97), (W + 0.16, D + 0.16, 0.07), C("8C6440"))
    box(bm, (0, -D / 2 - 0.03, 0.82), (W - 0.1, 0.03, 0.18), cloth)        # látkový pruh přes přední hranu
    # sloupky (zadní vyšší → plachta se svažuje dopředu)
    for sx in (-1, 1):
        for sy, h in ((-1, 2.45), (1, 2.9)):
            tube(bm, [((sx * (W / 2 + 0.02), sy * (D / 2 + 0.05), 0.0), 0.06, 0.06), ((sx * (W / 2 + 0.02), sy * (D / 2 + 0.05), h), 0.05, 0.05)], 6, dark)
    # plachta v pruzích
    n = 6
    y0, y1, z0, z1 = D / 2 + 0.25, -D / 2 - 0.45, 3.0, 2.42
    for i in range(n):
        x0 = -W / 2 - 0.25 + i * (W + 0.5) / n
        x1 = x0 + (W + 0.5) / n
        m = cloth if i % 2 == 0 else cloth2
        sag = 0.06
        ym, zm = (y0 + y1) / 2, (z0 + z1) / 2 - sag
        thin(bm, [(x0, y0, z0), (x1, y0, z0), (x1, ym, zm), (x0, ym, zm)], 0.03, m)
        thin(bm, [(x0, ym, zm), (x1, ym, zm), (x1, y1, z1), (x0, y1, z1)], 0.03, m)
        # cíp vpředu
        slab(bm, [(x0, z1), (x1, z1), ((x0 + x1) / 2, z1 - 0.28)], 0.02, m, y=y1)
    # zboží na pultu
    basket(bm, -1.0, -0.15, 1.0, 0.24, C("B08A50"), fill=[C("D84A2A"), C("E8A030"), C("C83A2A")])
    basket(bm, -0.35, 0.15, 1.0, 0.2, C("A07A44"), fill=[C("8AB040"), C("A0C050")])
    pot(bm, 0.35, -0.1, 1.0, 1.1, C("B06A3C"))
    pot(bm, 0.65, 0.2, 1.0, 0.8, C("3A6A9A"))
    for k, col in enumerate(("B83A2A", "3A5A9A", "D8B040")):
        tube(bm, [((1.0 + k * 0.17, -0.25, 1.09), 0.08, 0.08), ((1.0 + k * 0.17, 0.35, 1.09), 0.08, 0.08)], 8, C(col), up=(0, 0, 1))
    # police za pultem se džbány
    box(bm, (0, D / 2 + 0.05, 1.6), (W - 0.2, 0.3, 0.05), wood)
    for k in range(5):
        pot(bm, -1.1 + k * 0.55, D / 2 + 0.05, 1.63, 0.7, C(("B06A3C", "8A5A3A", "C88A4A")[k % 3]))
    # bedna a pytel vedle
    box(bm, (W / 2 + 0.55, 0.1, 0.3), (0.6, 0.6, 0.6), C("9A7448"))
    box(bm, (W / 2 + 0.55, 0.1, 0.62), (0.64, 0.64, 0.05), C("6B4B2B"))
    tube(bm, [((-W / 2 - 0.5, 0.0, 0.0), 0.2, 0.18), ((-W / 2 - 0.5, 0.0, 0.3), 0.24, 0.22), ((-W / 2 - 0.5, 0.0, 0.5), 0.12, 0.11), ((-W / 2 - 0.5, 0.0, 0.56), 0, 0)], 8, C("C2A878"), up=(1, 0, 0))
    # lucerna pod plachtou
    tube(bm, [((W / 2 - 0.2, -D / 2 - 0.2, 2.42), 0.01, 0.01), ((W / 2 - 0.2, -D / 2 - 0.2, 2.15), 0.01, 0.01)], 4, C(IRON))
    vt(bm, [(1.95, 0.07), (2.05, 0.1), (2.15, 0.06)], G("FFC060"), sides=6, x=W / 2 - 0.2, y=-D / 2 - 0.2)


# ================================================================== PALMY
def palm(variant):
    def build(bm):
        rnd = random.Random(variant * 17 + 3)
        H = (6.5, 8.0, 5.2)[variant]
        lean = (0.9, -0.6, 1.3)[variant]
        bark, ring = C("8A6A44"), C("6E5234")
        pts = []
        n = 9
        for i in range(n + 1):
            t = i / n
            pts.append((lean * t * t, 0.15 * math.sin(t * 3), H * t))
        for i in range(n):
            a, b = V(pts[i]), V(pts[i + 1])
            r0 = 0.24 - 0.09 * i / n
            tube(bm, [(a, r0 * 1.12, r0 * 1.12), (a + (b - a) * 0.2, r0, r0), (b, r0 * 0.95, r0 * 0.95)], 7, ring if i % 2 else bark, up=(1, 0, 0))
        top = V(pts[-1])
        leaf, leaf2 = T("FFFFFF"), T("C8C8C8")
        nl = 9
        for k in range(nl):
            a = k * 2 * math.pi / nl + rnd.uniform(-0.15, 0.15)
            d = V((math.cos(a), math.sin(a), 0))
            ln = 2.6 + rnd.uniform(-0.3, 0.4)
            rise = 0.55 + rnd.uniform(-0.1, 0.2)
            spine = []
            for j in range(7):
                t = j / 6
                p = top + d * ln * t + V((0, 0, rise * math.sin(t * math.pi * 0.85) * 1.4 - t * t * 1.6))
                w = 0.32 * math.sin(min(1.0, t * 1.15 + 0.08) * math.pi) + 0.02
                spine.append((p, w))
            m = leaf if k % 2 else leaf2
            side = V((-d.y, d.x, 0))
            for j in range(len(spine) - 1):
                (p0, w0), (p1, w1) = spine[j], spine[j + 1]
                droop = V((0, 0, -0.08))
                thin(bm, [p0, p1, p1 + side * w1 + droop, p0 + side * w0 + droop], 0.02, m)
                thin(bm, [p1, p0, p0 - side * w0 + droop, p1 - side * w1 + droop], 0.02, m)
        for k in range(4):
            a = k * 1.7
            vt(bm, [(top.z - 0.3, 0.0), (top.z - 0.24, 0.1), (top.z - 0.14, 0.09), (top.z - 0.08, 0.0)], C("6A4A22"), sides=6, x=top.x + math.cos(a) * 0.2, y=top.y + math.sin(a) * 0.2)
    return build


# ================================================================== PŘÍSTAV
def pier(bm):
    """Úsek mola 4 m (podél Y) × 3 m, horní hrana prken = počátek (z 0). Kůly sahají 5 m pod prkna."""
    L, Wd = 4.0, 3.0
    plank, plank2, beam, post = C("8A6A44"), C("7A5A38"), C("5A3E26"), C("4A3420")
    n = 12
    for i in range(n):
        y = -L / 2 + (i + 0.5) * L / n
        box(bm, (0.0 + (0.03 if i % 3 == 0 else 0.0), y, -0.05), (Wd + (0.06 if i % 2 else 0.0), L / n - 0.03, 0.1), plank if i % 2 else plank2)
    for sx in (-1, 1):
        box(bm, (sx * (Wd / 2 - 0.15), 0, -0.22), (0.2, L, 0.24), beam)
        for sy in (-1, 1):
            tube(bm, [((sx * (Wd / 2 + 0.05), sy * (L / 2 - 0.25), -5.0), 0.15, 0.15), ((sx * (Wd / 2 + 0.05), sy * (L / 2 - 0.25), 0.35), 0.14, 0.14)], 7, post)
            vt(bm, [(0.35, 0.14), (0.42, 0.1)], C("3A2A1A"), sides=7, x=sx * (Wd / 2 + 0.05), y=sy * (L / 2 - 0.25))
    box(bm, (0, 0, -0.42), (Wd, 0.2, 0.2), beam)


def pier_end(bm):
    """Konec mola: širší plošina 5 × 5 m se sloupky, lanem a lucernou na tyči."""
    plank, plank2, beam, post = C("8A6A44"), C("7A5A38"), C("5A3E26"), C("4A3420")
    n = 14
    for i in range(n):
        y = -2.5 + (i + 0.5) * 5.0 / n
        box(bm, (0, y, -0.05), (5.0, 5.0 / n - 0.03, 0.1), plank if i % 2 else plank2)
    for sx in (-1, 1):
        for sy in (-1, 0, 1):
            tube(bm, [((sx * 2.55, sy * 2.2, -5.0), 0.16, 0.16), ((sx * 2.55, sy * 2.2, 0.5), 0.15, 0.15)], 7, post)
            vt(bm, [(0.5, 0.15), (0.58, 0.11)], C("3A2A1A"), sides=7, x=sx * 2.55, y=sy * 2.2)
    for sx in (-1, 1):
        tube(bm, [((sx * 2.55, -2.2, 0.42), 0.03, 0.03), ((sx * 2.55, 0.0, 0.32), 0.03, 0.03), ((sx * 2.55, 2.2, 0.42), 0.03, 0.03)], 5, C(ROPE))
    tube(bm, [((-2.55, -2.2, 0.42), 0.03, 0.03), ((0, -2.2, 0.32), 0.03, 0.03), ((2.55, -2.2, 0.42), 0.03, 0.03)], 5, C(ROPE))
    tube(bm, [((2.1, -2.0, 0.0), 0.06, 0.06), ((2.1, -2.0, 2.8), 0.05, 0.05)], 6, C(DARK))
    tube(bm, [((2.1, -2.0, 2.75), 0.03, 0.03), ((1.6, -2.0, 2.75), 0.03, 0.03)], 4, C(DARK))
    vt(bm, [(2.35, 0.09), (2.5, 0.13), (2.62, 0.13), (2.7, 0.05)], G("FFC060"), sides=6, x=1.6, y=-2.0)
    # stočené lano a bedna
    for k in range(3):
        vt(bm, [(k * 0.06, 0.32 - k * 0.04), (k * 0.06 + 0.06, 0.32 - k * 0.04)], C(ROPE), sides=10, x=-1.6, y=1.4)
    box(bm, (-1.5, -1.6, 0.3), (0.6, 0.6, 0.6), C("9A7448"))


def bollard(bm):
    vt(bm, [(0.0, 0.16), (0.45, 0.14), (0.5, 0.18), (0.58, 0.18), (0.62, 0.1)], C(IRON), sides=8)


def hull(bm, sections, outer, inner, rim):
    """Trup lodi z příčných řezů [(y, šířka/2, hloubka, výška okraje)]: vnější a vnitřní plášť, lem nahoře, čela."""
    prof = [(-1.0, 0.0), (-0.92, -0.45), (-0.62, -0.85), (-0.2, -1.0), (0.0, -1.04)]
    def ring(y, w, d, top, k=1.0, lift=0.0):
        pts = []
        for x, z in prof + [(-a, b) for a, b in reversed(prof[:-1])]:
            pts.append(V((x * w * k, y, top + z * (d - lift))))
        return pts
    O = [ring(y, w, d, t) for y, w, d, t in sections]
    I = [ring(y, w, d, t, k=0.86, lift=0.12) for y, w, d, t in sections]
    m = len(O[0])
    OV = [[bm.verts.new(p) for p in r] for r in O]
    IV = [[bm.verts.new(p) for p in r] for r in I]
    for a in range(len(sections) - 1):
        for i in range(m - 1):
            bm.faces.new((OV[a][i], OV[a + 1][i], OV[a + 1][i + 1], OV[a][i + 1])).material_index = outer
            bm.faces.new((IV[a][i + 1], IV[a + 1][i + 1], IV[a + 1][i], IV[a][i])).material_index = inner
        # lem: horní okraj (první a poslední bod profilu)
        for i in (0, m - 1):
            q = (OV[a][i], IV[a][i], IV[a + 1][i], OV[a + 1][i]) if i == 0 else (OV[a + 1][i], IV[a + 1][i], IV[a][i], OV[a][i])
            bm.faces.new(q).material_index = rim
    for a, flip in ((0, False), (len(sections) - 1, True)):
        for i in range(m - 1):
            q = (OV[a][i], OV[a][i + 1], IV[a][i + 1], IV[a][i])
            bm.faces.new(tuple(reversed(q)) if flip else q).material_index = rim


def boat_row(bm):
    """Loďka na vesla 3,6 m, počátek = čára ponoru uprostřed. Dvě lavičky, vesla uvnitř."""
    out, inn, rim = C("7A5636"), C("5E4028"), C("4A3020")
    secs = [(-1.8, 0.12, 0.35, 0.55), (-1.5, 0.45, 0.55, 0.45), (-0.8, 0.68, 0.62, 0.38), (0.0, 0.72, 0.64, 0.36), (0.8, 0.66, 0.6, 0.38),
            (1.4, 0.42, 0.52, 0.45), (1.8, 0.1, 0.3, 0.62)]
    hull(bm, secs, out, inn, rim)
    box(bm, (0, 0.0, -0.05), (0.85, 0.12, 0.17), C("4A3020"))
    for y in (-0.6, 0.55):
        box(bm, (0, y, 0.18), (1.18, 0.26, 0.05), C("8A6A44"))
    for sx in (-1, 1):
        tube(bm, [((sx * 0.25, -1.3, 0.12), 0.025, 0.025), ((sx * 0.3, 1.2, 0.16), 0.025, 0.025)], 5, C("A07A50"))
        box(bm, (sx * 0.3, 1.35, 0.17), (0.1, 0.4, 0.02), C("A07A50"))
    for k in range(5):
        box(bm, (0, -1.8 + k * 0.03, 0.4 + k * 0.03), (0.05, 0.05, 0.05), C(ROPE))


def boat_fish(bm):
    """Rybářská loď 7 m: trup, paluba, malá kajuta na zádi, stěžeň s trojúhelníkovou plachtou (Tint), sítě a lucerna."""
    out, inn, rim = C("6E4A2C"), C("5A3C24"), C("3A2616")
    secs = [(-3.4, 0.15, 0.8, 1.15), (-3.0, 0.7, 1.05, 0.95), (-2.0, 1.2, 1.2, 0.8), (-0.5, 1.4, 1.25, 0.75), (1.0, 1.35, 1.2, 0.78),
            (2.2, 1.0, 1.05, 0.88), (3.0, 0.5, 0.9, 1.05), (3.5, 0.12, 0.7, 1.3)]
    hull(bm, secs, out, inn, rim)
    box(bm, (0, 0.2, 0.35), (2.2, 5.6, 0.08), C("8A6A44"))                       # paluba
    box(bm, (0, -2.0, 0.95), (1.5, 1.3, 1.1), C("8A6A44"))                       # kajuta
    box(bm, (0, -2.0, 1.55), (1.7, 1.5, 0.1), C("5A3E26"))
    arch(bm, 0, -1.33, 0.42, 0.5, 0.8, C("2E241C"), t=0.04, face=-1)
    tube(bm, [((0, 0.6, 0.35), 0.09, 0.09), ((0, 0.6, 6.5), 0.06, 0.06)], 7, C(WOOD))   # stěžeň
    tube(bm, [((0, 0.6, 1.4), 0.05, 0.05), ((0, 3.2, 1.6), 0.04, 0.04)], 6, C(WOOD))    # ráhno dole
    tube(bm, [((0, -1.6, 1.8), 0.045, 0.045), ((0, 2.8, 6.8), 0.04, 0.04)], 6, C(WOOD))   # šikmé ráhno latinské plachty
    sail = [(-1.55, 1.85), (2.75, 6.7), (3.1, 1.65)]
    thin(bm, [(0.02, y, z) for y, z in sail], 0.04, T("FFFFFF"))
    for k in range(3):
        vt(bm, [(0.42 + k * 0.08, 0.5 - k * 0.06), (0.48 + k * 0.08, 0.5 - k * 0.06)], C("5A6A5A"), sides=10, x=0.4, y=2.0)
    for sy in (-1, 1):
        box(bm, (0.55, 1.2 + sy * 0.4, 0.55), (0.5, 0.6, 0.4), C("9A7448"))
    vt(bm, [(1.65, 0.08), (1.78, 0.11), (1.88, 0.05)], G("FFC060"), sides=6, x=0.7, y=-2.6)


def ship(bm):
    """Obchodní plachetnice (dau) 14 m: vysoká záď s kajutou, dva stěžně s latinskými plachtami (Tint), zábradlí a lucerny."""
    out, inn, rim = C("6A4428"), C("54381F"), C("3A2616")
    secs = [(-7.0, 0.3, 1.6, 2.6), (-6.3, 1.6, 2.0, 2.2), (-4.5, 2.4, 2.3, 1.7), (-1.5, 2.8, 2.4, 1.45), (1.5, 2.7, 2.35, 1.45),
            (4.0, 2.1, 2.1, 1.65), (5.8, 1.1, 1.8, 2.0), (7.2, 0.2, 1.2, 2.6)]
    hull(bm, secs, out, inn, rim)
    box(bm, (0, 0, 1.05), (4.6, 12.4, 0.12), C("8A6A44"))                        # paluba
    box(bm, (0, -5.0, 2.1), (3.6, 3.2, 2.0), C("8A6A44"))                        # zadní nástavba
    box(bm, (0, -5.0, 3.15), (3.9, 3.5, 0.14), C("5A3E26"))
    for k in range(3):
        arch(bm, -1.0 + k * 1.0, -3.42, 1.4, 0.45, 0.8, C("2E241C"), t=0.04, face=1)
    # zábradlí na nástavbě
    for sx in (-1, 1):
        tube(bm, [((sx * 1.85, -6.6, 3.7), 0.03, 0.03), ((sx * 1.85, -3.4, 3.7), 0.03, 0.03)], 4, C(DARK))
        for k in range(5):
            tube(bm, [((sx * 1.85, -6.6 + k * 0.8, 3.2), 0.025, 0.025), ((sx * 1.85, -6.6 + k * 0.8, 3.7), 0.025, 0.025)], 4, C(DARK))
    for y, h, sw in ((-1.0, 11.0, 1.0), (3.6, 8.5, 0.75)):
        tube(bm, [((0, y, 1.0), 0.16, 0.16), ((0, y, h), 0.1, 0.1)], 8, C(WOOD))
        a0, a1 = (0, y - 4.2 * sw, 2.6), (0, y + 3.5 * sw, h + 0.6)
        tube(bm, [(a0, 0.07, 0.07), (a1, 0.05, 0.05)], 6, C(WOOD))
        tri = [(y - 4.0 * sw, 2.7), (y + 3.4 * sw, h + 0.5), (y + 3.9 * sw, 2.2)]
        v = [bm.verts.new((0.05, py, pz)) for py, pz in tri]
        v2 = [bm.verts.new((-0.05, py, pz)) for py, pz in tri]
        bm.faces.new(v).material_index = T("FFFFFF")
        bm.faces.new(list(reversed(v2))).material_index = T("FFFFFF")
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((v[i], v2[i], v2[j], v[j])).material_index = T("D0D0D0")
        # vlajka na špičce stěžně
        slab(bm, [(0.0, h + 0.3), (0.9, h + 0.15), (0.0, h - 0.15)], 0.02, C("A82A20"))
    for sy in (-1, 1):
        box(bm, (sy * 1.2, 2.0, 1.4), (0.7, 0.7, 0.7), C("9A7448"))
    for k in range(3):
        vt(bm, [(1.11, 0.32), (1.8, 0.36), (2.0, 0.3)], C("7A5230"), sides=10, x=-1.4 + k * 0.7, y=5.0)
    for y in (-6.9, 6.8):
        vt(bm, [(2.6, 0.1), (2.75, 0.14), (2.9, 0.06)], G("FFC060"), sides=6, x=0, y=y)


def lighthouse(bm):
    """Maják na konci vlnolamu: kulatá kamenná věž 15 m s pásy, ochoz, lucerna se žhnoucím ohněm a kopulka."""
    wall, band, dark = C("D8C8A8"), C("A84A30"), C("2E241C")
    vt(bm, [(0.0, 3.2), (0.8, 3.1), (0.8, 2.6)], C(STONE_D), sides=12)
    rings = [(0.8, 2.4), (5.0, 2.15), (10.0, 1.85), (13.5, 1.65)]
    vt(bm, rings, wall, sides=12)
    for z in (3.0, 7.0, 11.0):
        r = 2.4 - (z - 0.8) / 12.7 * 0.75
        vt(bm, [(z - 0.4, r + 0.04), (z + 0.4, r + 0.035)], band, sides=12)
    vt(bm, [(13.5, 2.3), (13.75, 2.3)], C(STONE_D), sides=12)
    for k in range(12):
        a = k * math.pi / 6
        tube(bm, [((math.cos(a) * 2.2, math.sin(a) * 2.2, 13.75), 0.04, 0.04), ((math.cos(a) * 2.2, math.sin(a) * 2.2, 14.6), 0.04, 0.04)], 4, C(IRON))
    vt(bm, [(14.55, 2.22), (14.62, 2.22)], C(IRON), sides=12, cap0=False)
    vt(bm, [(13.75, 1.2), (15.5, 1.2)], C(IRON), sides=8)
    vt(bm, [(13.9, 1.0), (15.3, 1.0)], G("FFC060"), sides=8)
    vt(bm, [(15.5, 1.45), (16.2, 1.1), (16.8, 0.4), (17.2, 0.0)], band, sides=8)
    arch(bm, 0, -2.38, 0.8, 1.0, 2.0, dark, t=0.08)
    for z in (5.2, 9.0):
        arch(bm, 0, -(2.4 - (z - 0.8) / 12.7 * 0.75) + 0.02, z, 0.45, 0.9, dark, t=0.06)


# ================================================================== ARÉNA
def arena(bm):
    """PvP aréna: kruh o vnitřním poloměru 16 m, tři stupně hlediště, vnější zeď s oblouky, dvě brány (k -Y a k +Y)
    s pylony, prapory (Tint) a ohněm. Písek uvnitř dává terén."""
    wall, band, seat, dark = C(STONE), C(STONE_D), C("C8AC80"), C("2E241C")
    R0 = 16.0
    nseg = 36
    gate_half = math.radians(9)
    def in_gate(a):
        for g in (-math.pi / 2, math.pi / 2):
            d = (a - g + math.pi) % (2 * math.pi) - math.pi
            if abs(d) < gate_half:
                return True
        return False
    for i in range(nseg):
        a0 = 2 * math.pi * i / nseg
        a1 = 2 * math.pi * (i + 1) / nseg
        am = (a0 + a1) / 2
        if in_gate(am):
            continue
        def ringseg(r0, r1, z0, z1, mat):
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            p = [(r0 * c0, r0 * s0), (r0 * c1, r0 * s1), (r1 * c1, r1 * s1), (r1 * c0, r1 * s0)]
            vb = [bm.verts.new((x, y, z0)) for x, y in p]
            vtp = [bm.verts.new((x, y, z1)) for x, y in p]
            fs = [bm.faces.new(list(reversed(vb))), bm.faces.new(vtp)]
            for k in range(4):
                j = (k + 1) % 4
                fs.append(bm.faces.new((vb[k], vb[j], vtp[j], vtp[k])))
            for f in fs:
                f.material_index = mat
        ringseg(R0, R0 + 0.6, 0.0, 1.3, band)                      # nízká zídka u písku
        for k in range(3):
            ringseg(R0 + 0.6 + k * 1.2, R0 + 1.8 + k * 1.2, 0.0, 1.3 + (k + 1) * 0.75, seat if k % 2 == 0 else C("BCA074"))
        ringseg(R0 + 4.2, R0 + 5.0, 0.0, 5.2, wall)                # vnější zeď
        if i % 2 == 0:
            ringseg(R0 + 4.2, R0 + 5.0, 5.2, 5.75, wall)           # zuby nahoře
        # oblouky na vnější straně zdi
        x, y = math.cos(am) * (R0 + 5.02), math.sin(am) * (R0 + 5.02)
        out = arch_outline(1.0, 2.2)
        tng = V((-math.sin(am), math.cos(am), 0))
        nrm = V((math.cos(am), math.sin(am), 0))
        f = [bm.verts.new(V((x, y, 0.4)) + tng * px + V((0, 0, pz)) + nrm * 0.06) for px, pz in out]
        b = [bm.verts.new(V((x, y, 0.4)) + tng * px + V((0, 0, pz)) - nrm * 0.02) for px, pz in out]
        bm.faces.new(f).material_index = dark
        bm.faces.new(list(reversed(b))).material_index = dark
        n = len(out)
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((f[k], b[k], b[j], f[j])).material_index = dark
    # brány: dva pylony na každé straně průchodu, nad nimi trám s praporem
    for g in (-1, 1):
        for s in (-1, 1):
            a = g * math.pi / 2 + s * gate_half * 1.08
            x, y = math.cos(a) * (R0 + 2.6), math.sin(a) * (R0 + 2.6)
            block(bm, (x, y, 0.0), 1.8, 1.8, 7.2, wall, batter=0.15)
            box(bm, (x, y, 7.3), (1.9, 1.9, 0.22), band)
            vt(bm, [(7.4, 0.45), (7.7, 0.55), (7.9, 0.35)], C(IRON), sides=8, x=x, y=y)
            for k in range(4):
                a2 = k * math.pi / 2
                tube(bm, [((x + math.cos(a2) * 0.18, y + math.sin(a2) * 0.18, 7.8), 0.12, 0.12), ((x + math.cos(a2) * 0.25, y + math.sin(a2) * 0.25, 8.4 + (k % 2) * 0.2), 0.0, 0.0)], 5, G("FF8A30"))
            # prapor na vnitřní straně pylonu
            px, py = math.cos(a) * (R0 + 1.65), math.sin(a) * (R0 + 1.65)
            ban = [(-0.45, 6.2), (0.45, 6.2), (0.45, 2.6), (0.0, 2.2), (-0.45, 2.6)]
            tng = V((-math.sin(a), math.cos(a), 0))
            fv = [bm.verts.new(V((px, py, 0)) + tng * bx + V((0, 0, bz))) for bx, bz in ban]
            bv = [bm.verts.new(V((px, py, 0)) + tng * bx + V((0, 0, bz)) + V((math.cos(a), math.sin(a), 0)) * 0.04) for bx, bz in ban]
            bm.faces.new(fv).material_index = T("FFFFFF")
            bm.faces.new(list(reversed(bv))).material_index = T("FFFFFF")
            for k in range(len(ban)):
                j = (k + 1) % len(ban)
                bm.faces.new((fv[k], bv[k], bv[j], fv[j])).material_index = T("FFFFFF")
        a = g * math.pi / 2
        cx, cy = math.cos(a) * (R0 + 2.6), math.sin(a) * (R0 + 2.6)
        w = 2 * (R0 + 2.6) * math.sin(gate_half * 1.08)
        tng = V((-math.sin(a), math.cos(a), 0))
        bx = abs(tng.x) * w + abs(tng.y) * 1.6
        by = abs(tng.y) * w + abs(tng.x) * 1.6
        box(bm, (cx, cy, 6.6), (bx + 0.2, by, 0.8), band)
        box(bm, (cx - math.cos(a) * 0.82, cy - math.sin(a) * 0.82, 6.2), (abs(tng.x) * 2.4 + 0.08, abs(tng.y) * 2.4 + 0.08, 0.7), C("E0B84A"))
    # čestná lóže (zvýšená plošina s baldachýnem) na boku
    a = 0.0
    x, y = R0 + 3.0, 0.0
    box(bm, (x, y, 3.6), (2.4, 4.0, 0.2), band)
    for sy in (-1, 1):
        for sx in (-1, 1):
            tube(bm, [((x + sx * 1.0, y + sy * 1.8, 3.6), 0.07, 0.07), ((x + sx * 1.0, y + sy * 1.8, 6.0), 0.06, 0.06)], 6, C(WOOD))
    box(bm, (x, y, 6.05), (2.4, 4.0, 0.08), T("FFFFFF"))


# ================================================================== DOLY
def mine_entrance(bm):
    """Vstup do štoly ve skalní stěně: skalisko 9 × 5 m, dřevěná výztuž, tmavý otvor, koleje ven, lucerna a cedule."""
    rock, rock2, dark = C("A88A62"), C("94784F"), C("15110E")
    rock_blob(bm, (0, 1.4, 0.0), (5.0, 2.6, 4.6), rock, 3, sides=9, jit=0.12)
    rock_blob(bm, (-3.6, 0.8, 0.0), (2.2, 2.0, 3.0), rock2, 5, sides=7)
    rock_blob(bm, (3.8, 0.9, 0.0), (2.0, 1.8, 2.6), rock2, 7, sides=7)
    box(bm, (0, -0.85, 1.4), (2.6, 0.6, 2.8), dark)
    for sx in (-1, 1):
        box(bm, (sx * 1.45, -1.05, 1.5), (0.3, 0.3, 3.0), C(WOOD))
        box(bm, (sx * 1.45, -1.05, 0.05), (0.4, 0.4, 0.1), C(STONE_D))
    box(bm, (0, -1.05, 3.1), (3.6, 0.36, 0.34), C(WOOD))
    for sx in (-1, 1):
        tube(bm, [((sx * 1.4, -1.1, 2.2), 0.08, 0.08), ((sx * 0.9, -1.1, 2.95), 0.08, 0.08)], 4, C(DARK), phase=math.pi / 4)
    box(bm, (0, -1.26, 3.55), (1.8, 0.06, 0.5), C("8A6A44"))
    box(bm, (0, -1.3, 3.55), (1.4, 0.03, 0.2), C("2E241C"))
    for sx in (-1, 1):
        box(bm, (sx * 0.45, -2.6, 0.04), (0.07, 4.2, 0.08), C(IRON))
    for k in range(8):
        box(bm, (0, -0.8 - k * 0.55, 0.02), (1.3, 0.16, 0.05), C(DARK))
    tube(bm, [((1.75, -1.2, 2.5), 0.03, 0.03), ((1.75, -1.55, 2.5), 0.03, 0.03)], 4, C(IRON))
    vt(bm, [(2.15, 0.09), (2.3, 0.12), (2.42, 0.06)], G("FFC060"), sides=6, x=1.75, y=-1.6)


def mine_cart(bm):
    """Důlní vozík s rudou na kolejích."""
    iron, wood = C(IRON), C("6A4A2C")
    vt(bm, [(0.25, 0.38), (0.85, 0.46)], wood, sides=4)
    for k, z in enumerate((0.3, 0.6, 0.84)):
        vt(bm, [(z - 0.03, 0.4 + k * 0.03), (z + 0.03, 0.4 + k * 0.03)], iron, sides=4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(bm, [((sx * 0.36, sy * 0.25, 0.16), 0.15, 0.15), ((sx * 0.44, sy * 0.25, 0.16), 0.15, 0.15)], 10, iron, up=(0, 0, 1))
    rnd = random.Random(4)
    for k in range(7):
        rock_blob(bm, (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.15, 0.15), 0.78), (0.14, 0.12, 0.1), C(("5A4A5A", "6A5A4A", "4A3A5A")[k % 3]), k)


def ore_vein(bm):
    """Žíla rudy: balvan s krystaly a kovovými žilkami (Tint – měď, stříbro, zlato podle hry)."""
    rock_blob(bm, (0, 0, 0.0), (0.9, 0.75, 0.75), C("8A7A62"), 11, sides=8, jit=0.18)
    rock_blob(bm, (0.55, 0.25, 0.0), (0.45, 0.4, 0.45), C("7A6A52"), 12, sides=6)
    rnd = random.Random(9)
    for k in range(7):
        a = k * 0.9 + rnd.uniform(-0.2, 0.2)
        b = V((math.cos(a) * 0.45, math.sin(a) * 0.38, 0.3 + rnd.uniform(0, 0.35)))
        d = (b + V((0, 0, 0.5))).normalized()
        ln = rnd.uniform(0.25, 0.45)
        tube(bm, [(b, 0.08, 0.08), (b + d * ln * 0.7, 0.07, 0.07), (b + d * ln, 0, 0)], 5, T("FFFFFF"))
    for k in range(5):
        a = k * 1.3
        box(bm, (math.cos(a) * 0.62, math.sin(a) * 0.52, 0.35), (0.16, 0.16, 0.08), T("D8D8D8"))


def ore_vein_black(bm):
    """Žíla Černé rudy: tmavý balvan s fialově žhnoucími krystaly (stejný tvar jako v Dolech Černé rudy)."""
    rock_blob(bm, (0, 0, 0.0), (0.95, 0.8, 0.8), C("3A3236"), 21, sides=8, jit=0.18)
    rock_blob(bm, (-0.5, 0.3, 0.0), (0.5, 0.45, 0.5), C("2E282C"), 22, sides=6)
    rnd = random.Random(19)
    for k in range(8):
        a = k * 0.8 + rnd.uniform(-0.2, 0.2)
        b = V((math.cos(a) * 0.45, math.sin(a) * 0.38, 0.3 + rnd.uniform(0, 0.4)))
        d = (b + V((0, 0, 0.5))).normalized()
        ln = rnd.uniform(0.3, 0.55)
        tube(bm, [(b, 0.08, 0.08), (b + d * ln * 0.7, 0.07, 0.07), (b + d * ln, 0, 0)], 5, G("9A5AE0"))


# ================================================================== RYBÁŘSKÉ DROBNOSTI
def fish_rack(bm):
    """Sušák ryb: dvě kozy, tyč s visícími rybami."""
    wood = C(WOOD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(bm, [((sx * 1.3, sy * 0.4, 0.0), 0.05, 0.05), ((sx * 1.3, 0.0, 1.8), 0.04, 0.04)], 5, wood)
    tube(bm, [((-1.4, 0, 1.75), 0.045, 0.045), ((1.4, 0, 1.75), 0.045, 0.045)], 6, wood)
    for k in range(7):
        x = -1.05 + k * 0.35
        tube(bm, [((x, 0, 1.72), 0.005, 0.005), ((x, 0, 1.55), 0.005, 0.005)], 3, C(ROPE))
        tube(bm, [((x, 0, 1.55), 0.0, 0.0), ((x, 0, 1.45), 0.07, 0.03), ((x, 0, 1.25), 0.06, 0.025), ((x, 0, 1.12), 0.0, 0.0)], 6, C(("B8C0C8", "A8B4A0", "C8B8A0")[k % 3]), up=(0, 1, 0))
        slab(bm, [(x - 0.06, 1.13), (x + 0.06, 1.13), (x, 1.05)], 0.01, C("8A949A"))


def net_rack(bm):
    """Rám se sítí na sušení a hromádka bójek."""
    wood = C(WOOD)
    for sx in (-1, 1):
        tube(bm, [((sx * 1.5, 0, 0.0), 0.06, 0.06), ((sx * 1.5, 0, 2.1), 0.05, 0.05)], 5, wood)
    tube(bm, [((-1.6, 0, 2.05), 0.04, 0.04), ((1.6, 0, 2.05), 0.04, 0.04)], 5, wood)
    for k in range(9):
        x = -1.4 + k * 0.35
        tube(bm, [((x, 0, 2.0), 0.008, 0.008), ((x + 0.08, 0, 0.55 + 0.1 * math.sin(k)), 0.008, 0.008)], 3, C("6A7A6A"))
    for k in range(6):
        z = 0.6 + k * 0.27
        tube(bm, [((-1.45, 0, z), 0.008, 0.008), ((1.45, 0, z + 0.05 * math.sin(k)), 0.008, 0.008)], 3, C("6A7A6A"))
    for k in range(4):
        vt(bm, [(0.0, 0.0), (0.06, 0.12), (0.18, 0.12), (0.24, 0.0)], C(("C83A2A", "E8C040")[k % 2]), sides=8, x=1.9 + (k % 2) * 0.25, y=0.2 - (k // 2) * 0.25)


# ================================================================== RUINY (doupě světového bosse)
def ruin_head(bm):
    """Obří hlava sochy napůl zasypaná pískem: čelenka s pruhy, nos, oči, ulomená brada."""
    st, st2 = C("C8A878"), C("B09060")
    rock_blob(bm, (0, 0, -0.6), (2.2, 2.0, 2.4), st, 31, sides=10, jit=0.06)
    for k in range(6):
        a = -0.9 + k * 0.36
        box(bm, (math.sin(a) * 2.05, -math.cos(a) * 1.85, 1.1), (0.35, 0.3, 1.6), C("3A5A8A") if k % 2 else C("D8B048"))
    box(bm, (0, -2.0, 0.8), (1.8, 0.3, 0.25), st2)
    for sx in (-1, 1):
        box(bm, (sx * 0.55, -1.95, 0.45), (0.5, 0.2, 0.18), C("5A4A3A"))
    tube(bm, [((0, -1.98, 0.4), 0.18, 0.12), ((0, -2.35, -0.1), 0.22, 0.14), ((0, -2.1, -0.3), 0.12, 0.08)], 5, st2)
    rock_blob(bm, (1.4, -1.6, -0.4), (0.6, 0.5, 0.5), st2, 32)


def ruin_hand(bm):
    """Obří kamenná ruka trčící z písku (prsty nahoru)."""
    st = C("C4A474")
    tube(bm, [((0, 0, -0.5), 0.9, 0.7), ((0.1, 0, 1.4), 0.75, 0.55), ((0.15, 0, 2.2), 0.85, 0.45)], 8, st)
    for k in range(4):
        x = -0.55 + k * 0.37
        h = (1.4, 1.75, 1.65, 1.3)[k]
        tube(bm, [((x, 0, 2.3), 0.17, 0.17), ((x + 0.05, -0.05, 2.3 + h * 0.55), 0.15, 0.15), ((x + 0.12, -0.2, 2.3 + h), 0.12, 0.12), ((x + 0.14, -0.25, 2.3 + h + 0.12), 0.0, 0.0)], 6, st)
    tube(bm, [((0.85, 0, 1.6), 0.2, 0.2), ((1.3, -0.1, 2.3), 0.16, 0.16), ((1.45, -0.2, 2.75), 0.0, 0.0)], 6, st)


def obelisk(bm):
    """Obelisk s modrými glyfy a žhnoucí runou nahoře."""
    st = C("C8A878")
    box(bm, (0, 0, 0.3), (2.0, 2.0, 0.6), C(STONE_D))
    vt(bm, [(0.6, 0.62), (8.0, 0.42), (8.6, 0.0)], st, sides=4)
    for k in range(5):
        box(bm, (0, -0.55 + k * 0.012, 1.6 + k * 1.2), (0.3, 0.04, 0.5), C("3A5A8A"))
    box(bm, (0, -0.47, 7.4), (0.22, 0.04, 0.4), G("60D0FF"))


def sand_dune_rock(bm):
    """Zvětralá pískovcová skála (houbovitý tvar vymletý větrem)."""
    rock_blob(bm, (0, 0, 0), (1.1, 0.9, 1.2), C("B89868"), 41, sides=8)
    rock_blob(bm, (0.2, 0.1, 2.1), (2.0, 1.6, 0.9), C("C8A878"), 42, sides=8)


# ================================================================== PŘEDMĚTY
def fishing_rod(bm):
    """Rybářský prut 1,9 m: korková rukojeť (úchop = počátek), naviják, vodítka, tenká špička. Míří k +Z."""
    cork, rod, reel = C("C89A60"), C("5A3A22"), C("8A8A90")
    tube(bm, [((0, 0, -0.32), 0.03, 0.03), ((0, 0, -0.3), 0.034, 0.034), ((0, 0, 0.18), 0.028, 0.028)], 8, cork)
    vt(bm, [(-0.36, 0.022), (-0.32, 0.035)], C(DARK), sides=8)
    tube(bm, [((0, 0, 0.18), 0.02, 0.02), ((0, 0, 0.9), 0.014, 0.014), ((0, 0, 1.6), 0.008, 0.008), ((0, 0, 1.92), 0.004, 0.004)], 6, rod)
    tube(bm, [((-0.035, 0, -0.08), 0.06, 0.06), ((-0.07, 0, -0.08), 0.06, 0.06)], 10, reel, up=(0, 0, 1))
    tube(bm, [((-0.07, 0, -0.08), 0.015, 0.015), ((-0.1, 0.04, -0.08), 0.012, 0.012)], 5, C(DARK))
    for k, z in enumerate((0.45, 0.85, 1.2, 1.52, 1.78)):
        tube(bm, [((-0.012, 0, z), 0.0, 0.0), ((-0.03, 0, z), 0.012 - k * 0.0015, 0.012 - k * 0.0015)], 6, reel, up=(0, 0, 1))
    for k in range(4):
        vt(bm, [(0.2 + k * 0.18, 0.024), (0.215 + k * 0.18, 0.024)], C("A82A20"), sides=6)


def bait(bm):
    """Plechovka s návnadou (červi)."""
    vt(bm, [(0.0, 0.07), (0.1, 0.07)], C("8A8A90"), sides=10)
    vt(bm, [(0.1, 0.066), (0.105, 0.066)], C("5A4030"), sides=10)
    for k in range(4):
        a = k * 1.6
        tube(bm, [((math.cos(a) * 0.03, math.sin(a) * 0.03, 0.1), 0.01, 0.01), ((math.cos(a) * 0.05, math.sin(a) * 0.04, 0.13), 0.009, 0.009),
                  ((math.cos(a + 1) * 0.06, math.sin(a + 1) * 0.05, 0.12), 0.0, 0.0)], 5, C("C87A7A"))
    box(bm, (0, -0.071, 0.05), (0.08, 0.005, 0.05), C("D8B040"))


def pickaxe(bm):
    """Krumpáč: násada 0,85 m (úchop = počátek), železná hlava napříč (X)."""
    tube(bm, [((0, 0, -0.3), 0.024, 0.024), ((0, 0, 0.55), 0.022, 0.022)], 7, C("7A5636"))
    vt(bm, [(-0.15, 0.03), (0.05, 0.03)], C(DARK), sides=7)
    tube(bm, [((-0.36, 0, 0.47), 0.0, 0.0), ((-0.2, 0, 0.53), 0.025, 0.02), ((0, 0, 0.56), 0.045, 0.04), ((0.2, 0, 0.53), 0.025, 0.02), ((0.36, 0, 0.47), 0.0, 0.0)], 6, C("6A6A72"), up=(0, 0, 1))
    box(bm, (0, 0, 0.56), (0.09, 0.07, 0.11), C(IRON))


def fish(colh, bellyh, finh, size=1.0, kind=0):
    """Ryba ležící na boku (délka po X, výška po Z, tloušťka po Y)."""
    def build(bm):
        col_, belly_, fin_ = C(colh), C(bellyh), C(finh)
        col, belly, fin = col_, belly_, fin_
        s = size
        if kind == 1:   # úhoř – dlouhý a tenký
            pts = [((-0.28 * s, 0, 0.05 * s), 0.0, 0.0), ((-0.24 * s, 0, 0.05 * s), 0.03 * s, 0.025 * s), ((-0.1 * s, 0, 0.05 * s), 0.035 * s, 0.03 * s),
                   ((0.08 * s, 0, 0.05 * s), 0.033 * s, 0.028 * s), ((0.24 * s, 0, 0.05 * s), 0.02 * s, 0.016 * s), ((0.3 * s, 0, 0.05 * s), 0.0, 0.0)]
        else:
            h = 0.075 if kind == 0 else 0.1
            pts = [((-0.17 * s, 0, 0.06 * s), 0.0, 0.0), ((-0.14 * s, 0, 0.06 * s), h * 0.55 * s, 0.03 * s), ((-0.06 * s, 0, 0.06 * s), h * s, 0.04 * s),
                   ((0.05 * s, 0, 0.06 * s), h * 0.85 * s, 0.035 * s), ((0.13 * s, 0, 0.06 * s), h * 0.35 * s, 0.018 * s), ((0.15 * s, 0, 0.06 * s), 0.012 * s, 0.01 * s)]
        tube(bm, pts, 8, col, up=(0, -1, 0))
        tx = pts[-1][0][0]
        zc = 0.06 * s if kind != 1 else 0.05 * s
        slab(bm, [(tx - 0.01 * s, zc), (tx + 0.08 * s, zc + 0.06 * s), (tx + 0.06 * s, zc), (tx + 0.08 * s, zc - 0.06 * s)], 0.008 * s, fin)
        if kind != 1:
            slab(bm, [(-0.07 * s, zc + 0.06 * s), (0.04 * s, zc + 0.07 * s), (0.08 * s, zc + 0.05 * s)], 0.008 * s, fin)
            box(bm, (-0.04 * s, 0, zc - 0.035 * s), (0.12 * s, 0.07 * s, 0.025 * s), belly)
        for sy in (-1, 1):
            gem(bm, (pts[1][0][0] + 0.02 * s, sy * 0.028 * s, zc + 0.01 * s), 0.012 * s, C("1A1A1A"), axis=(0, sy, 0))
    return build


def pearl(bm):
    """Perla v otevřené lastuře."""
    shell = C("D8C8B8")
    for sz, flip in ((0.0, 1), (0.02, -1)):
        pts = []
        for k in range(9):
            a = math.pi * (0.1 + 0.8 * k / 8)
            pts.append((math.cos(a) * 0.11, math.sin(a) * 0.09 - 0.02))
        pts = [(0.0, -0.045)] + pts
        v = [bm.verts.new((x, y, sz + (0.0 if flip > 0 else 0.0))) for x, y in pts]
        v2 = [bm.verts.new((x, y, sz + 0.018)) for x, y in pts]
        bm.faces.new(v).material_index = shell
        bm.faces.new(list(reversed(v2))).material_index = shell
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((v[i], v[j], v2[j], v2[i])).material_index = shell
        break
    tube(bm, [((0, 0.0, 0.03), 0.0, 0.0), ((0, 0.0, 0.05), 0.11, 0.09), ((0, 0.0, 0.065), 0.0, 0.0)], 10, C("C8B4A0"))
    vt(bm, [(0.06, 0.0), (0.075, 0.035), (0.11, 0.035), (0.13, 0.0)], C("F4F0F8"), sides=10)


def ore_chunk(col, glint):
    def build(bm):
        rock_blob(bm, (0, 0, 0.0), (0.12, 0.1, 0.1), C("6A5E52"), 51, sides=6)
        rnd = random.Random(7)
        for k in range(5):
            a = k * 1.25
            b = V((math.cos(a) * 0.06, math.sin(a) * 0.05, 0.07 + rnd.uniform(0, 0.04)))
            tube(bm, [(b, 0.03, 0.03), (b + V((math.cos(a) * 0.02, math.sin(a) * 0.02, 0.05)), 0.0, 0.0)], 5, C(col) if k % 2 else C(glint))
    return build


PROPS = {
    "market_stall": market_stall,
    "kaleth_house_a": kaleth_house_a, "kaleth_house_b": kaleth_house_b, "kaleth_tower": kaleth_tower, "kaleth_gate": kaleth_gate,
    "kaleth_fountain": kaleth_fountain,
    "palm_a": palm(0), "palm_b": palm(1), "palm_c": palm(2),
    "pier": pier, "pier_end": pier_end, "bollard": bollard, "boat_row": boat_row, "boat_fish": boat_fish, "ship": ship, "lighthouse": lighthouse,
    "arena": arena, "mine_entrance": mine_entrance, "mine_cart": mine_cart, "ore_vein": ore_vein, "ore_vein_black": ore_vein_black,
    "fish_rack": fish_rack, "net_rack": net_rack, "ruin_head": ruin_head, "ruin_hand": ruin_hand, "obelisk": obelisk, "sand_rock": sand_dune_rock,
}
ITEMS = {
    "fishing_rod": fishing_rod, "bait": bait, "pickaxe": pickaxe,
    "fish_sardine": fish("A8B8C8", "E8ECF0", "8A9AAA", 0.8, 0),
    "fish_mackerel": fish("3A6A7A", "D8E0E0", "2A4A5A", 1.0, 0),
    "fish_bass": fish("7A8A5A", "D8D0B0", "5A6A3A", 1.15, 2),
    "fish_eel": fish("4A4A3A", "8A8A6A", "3A3A2A", 1.2, 1),
    "fish_tuna": fish("2A3A5A", "C8D0D8", "D8B040", 1.45, 2),
    "fish_gold": fish("E8B030", "F8E080", "E87A20", 1.0, 2),
    "pearl": pearl,
    "ore_copper": ore_chunk("C8703A", "E89A5A"),
    "ore_silver": ore_chunk("B8C0C8", "E8EEF4"),
    "ore_gold": ore_chunk("D8A830", "F8D860"),
}
TINT_PREVIEW = {"market_stall": "C84A30", "kaleth_house": "3A7AA8", "kaleth_tower": "3A7AA8", "kaleth_gate": "3A7AA8", "palm": "4A8A3A",
                "boat_fish": "E8DCC0", "ship": "E8DCC0", "arena": "A82A20", "ore_vein": "C8703A"}


def preview_mats(ob, mid):
    tint = next((v for k, v in TINT_PREVIEW.items() if mid.startswith(k)), "FFFFFF")
    for m in ob.data.materials:
        if m.name.startswith("Tint_"):
            a, b = fw.hexcol(tint), fw.hexcol(m.name[5:11])
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*fw.lin(tuple(x * y for x, y in zip(a, b))), 1)


def render_row(entries, path, scale_items=1.0, cols=None):
    fw.clear()
    x = 0.0
    obs = []
    for mid, build in entries:
        MAT_ORDER.clear()
        ob = fw.make_object(mid, build)
        preview_mats(ob, mid)
        w = max(ob.dimensions.x, ob.dimensions.y, 0.3)
        ob.scale = (scale_items,) * 3
        ob.location = (x + w * scale_items / 2, 0, 0)
        ob.rotation_euler = (0, 0, math.radians(-25))
        x += w * scale_items + 0.8 * scale_items
        obs.append(ob)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.render.resolution_x, sc.render.resolution_y = 3200, 800
    w_ = bpy.data.worlds.new("W"); sc.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.72, 1)
    w_.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.4
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
    sc.collection.objects.link(sun)
    zmin = min(o.matrix_world.translation.z + min(v[2] for v in o.bound_box) * o.scale.z for o in obs)
    hmax = max(max(v[2] for v in o.bound_box) * o.scale.z for o in obs)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(x * 1.03, (hmax - zmin) * 3200 / 800 * 1.15)
    cam.location = (x / 2, -80, (hmax + zmin) * 0.5 + 6)
    cam.rotation_euler = (math.radians(85), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def item_icons(sel):
    os.makedirs(OUT_ICONS, exist_ok=True)
    for mid, build in ITEMS.items():
        if sel and mid not in sel:
            continue
        fw.clear()
        MAT_ORDER.clear()
        ob = fw.make_object(mid, build)
        long_ = mid in ("fishing_rod", "pickaxe")
        rot = (0, 40, -20) if long_ else (55, 0, -25)
        fw.render_icon(ob, 1, os.path.join(OUT_ICONS, mid + ".png"), rot=rot)
        print("[Kaleth] icon", mid)


def main():
    if ICONS:
        item_icons(ONLY.split(",") if ONLY else None)
        return
    os.makedirs(OUT_PROPS, exist_ok=True)
    os.makedirs(OUT_ITEMS, exist_ok=True)
    sel = ONLY.split(",") if ONLY else None
    allv = [(k, v, OUT_PROPS) for k, v in PROPS.items()] + [(k, v, OUT_ITEMS) for k, v in ITEMS.items()]
    if "--noexport" not in ARGS:
        for mid, build, folder in allv:
            if sel and mid not in sel:
                continue
            fw.clear()
            ob = fw.make_object(mid, build)
            fw.export(ob, os.path.join(folder, mid + ".fbx"))
            print("[Kaleth]", mid, "verts=%d" % len(ob.data.vertices), "tris=%d" % len(ob.data.polygons), "dims=%.2f,%.2f,%.2f" % tuple(ob.dimensions))
    if RENDER:
        groups = ARGS[ARGS.index("--render") + 1].split(",") if len(ARGS) > ARGS.index("--render") + 1 and not ARGS[ARGS.index("--render") + 1].startswith("--") else None
        props = [(k, v) for k, v in PROPS.items() if not sel or k in sel]
        items = [(k, v) for k, v in ITEMS.items() if not sel or k in sel]
        if props:
            render_row(props, os.path.join(fw.OUT_PREV, "kaleth_props.png"))
        if items:
            render_row(items, os.path.join(fw.OUT_PREV, "kaleth_items.png"), scale_items=6.0)
        print("[Kaleth] previews")


main()
