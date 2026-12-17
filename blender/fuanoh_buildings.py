"""Budovy Fuanoh (v0.12.3) – domy, brány, ohrada, hradby Sodenu. Low-poly, Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_buildings.py -- [--only id1,id2] [--render]

Výstup:
    Resources/Models/Props/<id>.fbx
    Tools/blender/previews/fuanoh_buildings.png  (s --render)

Materiály jako u fuanoh_props: Col_RRGGBB pevná barva, Tint_RRGGBB = barva instance (střechy, kámen hradeb) × odstín.
Osa Z nahoru, předek (dveře, průchod brány) k -Y, počátek = střed spodku (na zemi).
Rozměry:
    house_a, house_b – zdi 6 × 5 m (X × Y), hra je natáhne na skutečnou šířku a hloubku domu
    village_gate     – brána palisády Reeky, průchod 8 m
    fence_rail       – dílec ohrady 2,2 m dlouhý (od počátku k -Y), hra ho natáhne
    soden_wall       – dílec hradby Sodenu 4 m (X) × 1,4 m, výška 4 m + cimbuří
    soden_gate       – brána Sodenu, průchod 10 m
    soden_tower      – rohová věž 4 × 4 m se střechou
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuanoh_weapons as fw
from fuanoh_weapons import tube, vt, box, MAT_ORDER

OUT_PROPS = os.path.join(fw.RES, "Models", "Props")
ONLY = fw.ONLY
RENDER = "--render" in fw.ARGS


def C(h):
    return fw.M(h)


def G(h):
    return fw.M(h, glow=True)


def T(h="FFFFFF"):
    name = "Tint_" + h
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


# barvy shodné s hrou (Village.cs / Bakra.cs)
PLASTER, WOOD, DARK, STONE = "E0D6BF", "6B452A", "47301C", "8C8780"


def beam(bm, a, b, s, mat):
    """Hranol (trám) mezi body a, b o průřezu s × s."""
    tube(bm, [(a, s / 2, s / 2), (b, s / 2, s / 2)], sides=4, mat=mat, phase=math.pi / 4, up=(0, 0, 1) if abs(V(b).z - V(a).z) < 1e-4 else (0, -1, 0))


def roof(bm, cx, cy, z0, W, D, H, mat, edge, thick=0.14, horns=True):
    """Střecha ve stylu Metinu: zvednuté rohy okapu, nižší středy hran, krátký hřeben. Uzavřené těleso s tloušťkou."""
    hw, hd = W / 2, D / 2
    lift = 0.12 * H
    P = {
        "c00": (-hw, -hd, z0 + lift), "c10": (hw, -hd, z0 + lift), "c11": (hw, hd, z0 + lift), "c01": (-hw, hd, z0 + lift),
        "m0": (0, -hd, z0), "m1": (hw, 0, z0), "m2": (0, hd, z0), "m3": (-hw, 0, z0),
        "r0": (-0.22 * W, 0, z0 + H), "r1": (0.22 * W, 0, z0 + H),
    }
    top = {k: bm.verts.new(V((cx + x, cy + y, z))) for k, (x, y, z) in P.items()}
    bot = {k: bm.verts.new(V((cx + x, cy + y, z - thick))) for k, (x, y, z) in P.items()}
    tris = [("c00", "m0", "r0"), ("m0", "c10", "r1"), ("m0", "r1", "r0"),
            ("c01", "r0", "m2"), ("m2", "r1", "c11"), ("m2", "r0", "r1"),
            ("c00", "r0", "m3"), ("m3", "r0", "c01"),
            ("c10", "m1", "r1"), ("m1", "c11", "r1")]
    for a, b, c in tris:
        bm.faces.new([top[a], top[b], top[c]]).material_index = mat
        bm.faces.new([bot[c], bot[b], bot[a]]).material_index = edge
    loop = ["c00", "m0", "c10", "m1", "c11", "m2", "c01", "m3"]
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        bm.faces.new([top[a], top[b], bot[b], bot[a]]).material_index = edge
    # hřeben a ozdobné konce
    rz = z0 + H
    box(bm, (cx, cy, rz + 0.06), (0.44 * W + 0.3, 0.22, 0.16), edge)
    for sx in (-1, 1):
        tube(bm, [((cx + sx * (0.22 * W + 0.15), cy, rz), 0.1, 0.1), ((cx + sx * (0.22 * W + 0.32), cy, rz + 0.35), 0.0, 0.0)], sides=4, mat=edge)
    if horns:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y, z = cx + sx * hw, cy + sy * hd, z0 + lift
                tube(bm, [((x, y, z - 0.05), 0.09, 0.09), ((x + sx * 0.25, y + sy * 0.25, z + 0.3), 0.0, 0.0)], sides=4, mat=edge)


def timber_walls(bm, W, D, z0, h, plaster, wood, braces=True):
    """Omítnuté zdi s dřevěnou kostrou (sloupy v rozích, trámy nahoře, uprostřed a dole, šikmé vzpěry na bocích)."""
    box(bm, (0, 0, z0 + h / 2), (W, D, h), plaster)
    s = 0.24
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(bm, (sx * W / 2, sy * D / 2, z0 + h / 2), (s, s, h + 0.02), wood)
    for z in (z0 + 0.08, z0 + h * 0.42, z0 + h - 0.1):
        for sy in (-1, 1):
            box(bm, (0, sy * (D / 2 + 0.02), z), (W + 0.05, 0.1, 0.16), wood)
        for sx in (-1, 1):
            box(bm, (sx * (W / 2 + 0.02), 0, z), (0.1, D + 0.05, 0.16), wood)
    if braces:
        for sx in (-1, 1):
            x = sx * (W / 2 + 0.04)
            beam(bm, (x, -D / 2 + 0.2, z0 + h * 0.42), (x, -0.2, z0 + h - 0.12), 0.12, wood)
            beam(bm, (x, D / 2 - 0.2, z0 + h * 0.42), (x, 0.2, z0 + h - 0.12), 0.12, wood)
        # zadní stěna: sloupek uprostřed
        box(bm, (0, D / 2 + 0.03, z0 + h / 2), (0.14, 0.08, h), wood)


def window(bm, x, y, z, w, h, face_y, dark, wood):
    """Okno na stěně kolmé k Y: tmavá výplň, rám, mřížka a okenice. face_y = -1 přední stěna, +1 zadní."""
    yy = y + face_y * 0.03
    box(bm, (x, yy, z), (w, 0.06, h), dark)
    for dz in (-h / 2, h / 2):
        box(bm, (x, yy + face_y * 0.02, z + dz), (w + 0.16, 0.06, 0.08), wood)
    for dx in (-w / 2, w / 2):
        box(bm, (x + dx, yy + face_y * 0.02, z), (0.08, 0.06, h + 0.08), wood)
    box(bm, (x, yy + face_y * 0.025, z), (0.05, 0.05, h), wood)
    box(bm, (x, yy + face_y * 0.025, z), (w, 0.05, 0.05), wood)
    for sd in (-1, 1):   # okenice
        box(bm, (x + sd * (w / 2 + 0.2), yy + face_y * 0.03, z), (0.3, 0.05, h + 0.05), wood)


def side_window(bm, x, y, z, w, h, face_x, dark, wood):
    xx = x + face_x * 0.03
    box(bm, (xx, y, z), (0.06, w, h), dark)
    for dz in (-h / 2, h / 2):
        box(bm, (xx + face_x * 0.02, y, z + dz), (0.06, w + 0.16, 0.08), wood)
    box(bm, (xx + face_x * 0.025, y, z), (0.05, 0.05, h), wood)


def door(bm, y, z0, dark, wood, stone):
    box(bm, (0, y - 0.03, z0 + 1.0), (1.1, 0.08, 2.0), dark)
    for k in range(4):   # prkna
        box(bm, (-0.41 + k * 0.275, y - 0.075, z0 + 1.0), (0.03, 0.02, 1.95), wood)
    box(bm, (0, y - 0.06, z0 + 2.08), (1.4, 0.12, 0.16), wood)
    for sx in (-1, 1):
        box(bm, (sx * 0.62, y - 0.06, z0 + 1.0), (0.14, 0.12, 2.1), wood)
    box(bm, (0.38, y - 0.1, z0 + 1.0), (0.06, 0.06, 0.06), C("B8963E"))   # klika
    box(bm, (0, y - 0.45, z0 - 0.12), (1.6, 0.7, 0.24), stone)          # schod


def lantern(bm, x, y, z):
    box(bm, (x, y, z + 0.32), (0.06, 0.06, 0.3), C("2E2E33"))
    vt(bm, [(z - 0.12, 0.1), (z, 0.13), (z + 0.12, 0.13), (z + 0.18, 0.06)], C("8A2A1E"), sides=6, x=x, y=y)
    vt(bm, [(z - 0.06, 0.09), (z + 0.08, 0.09)], G("FFC060"), sides=6, x=x, y=y)


def chimney(bm, z_bottom, z_top, stone, dark):
    """v0.25.0 (X7): kamenný komín na hřebeni (x = 0, kousek dozadu), hra z něj pouští kouř (VillageBuilder.ChimneyTop)."""
    y = 0.6
    h = z_top - z_bottom
    box(bm, (0, y, z_bottom + h / 2), (0.72, 0.72, h), stone)
    box(bm, (0, y, z_top + 0.06), (0.92, 0.92, 0.14), dark)          # římsa
    box(bm, (0, y, z_top + 0.14), (0.5, 0.5, 0.04), C("1A1614"))    # tmavý otvor


# ================================================================== DOMY
def house_a(bm):
    """Reeka: přízemní dům s hrázděnými zdmi, dvěma okny vpředu, okny po stranách a střechou se zvednutými rohy."""
    W, D, z0, h = 6.0, 5.0, 0.4, 2.8
    plaster, wood, dark, stone = C(PLASTER), C(WOOD), C(DARK), C(STONE)
    box(bm, (0, 0, 0.15), (W + 0.6, D + 0.6, 0.5), stone)
    timber_walls(bm, W, D, z0, h, plaster, wood)
    door(bm, -D / 2, z0, dark, wood, stone)
    win = C("2A2420")
    for sx in (-1, 1):
        window(bm, sx * W / 3, -D / 2, z0 + 1.7, 0.75, 0.65, -1, win, wood)
        side_window(bm, sx * W / 2, 0, z0 + 1.7, 0.8, 0.6, sx, win, wood)
    window(bm, 0, D / 2, z0 + 1.7, 0.75, 0.65, 1, win, wood)
    roof(bm, 0, 0, z0 + h, W + 2.2, D + 2.2, 2.2, T("FFFFFF"), T("8C8C8C"))
    chimney(bm, z0 + h, z0 + h + 2.2 + 0.8, stone, dark)
    lantern(bm, 0.95, -D / 2 - 0.25, z0 + 2.05)
    # sud u zdi
    vt(bm, [(0.0, 0.26), (0.35, 0.3), (0.7, 0.26)], C("7A5230"), sides=8, x=-W / 2 - 0.5, y=-D / 2 + 0.6)


def house_b(bm):
    """Reeka: vyšší dům se zápražím (dva sloupky a stříška nad vchodem) a dvoustupňovou střechou."""
    W, D, z0, h = 6.0, 5.0, 0.4, 3.4
    plaster, wood, dark, stone = C(PLASTER), C(WOOD), C(DARK), C(STONE)
    box(bm, (0, 0, 0.15), (W + 0.6, D + 0.6, 0.5), stone)
    timber_walls(bm, W, D, z0, h, plaster, wood, braces=False)
    door(bm, -D / 2, z0, dark, wood, stone)
    win = C("2A2420")
    for sx in (-1, 1):
        window(bm, sx * W / 3, -D / 2, z0 + 1.6, 0.7, 0.6, -1, win, wood)
        window(bm, sx * W / 4, -D / 2, z0 + 2.8, 0.55, 0.45, -1, win, wood)
        side_window(bm, sx * W / 2, -0.8, z0 + 1.6, 0.7, 0.6, sx, win, wood)
        side_window(bm, sx * W / 2, 0.9, z0 + 2.8, 0.6, 0.45, sx, win, wood)
    # zápraží
    for sx in (-1, 1):
        box(bm, (sx * 1.0, -D / 2 - 1.1, z0 + 1.1), (0.16, 0.16, 2.2), wood)
    box(bm, (0, -D / 2 - 0.6, z0 - 0.15), (2.6, 1.4, 0.2), C("7A5634"))
    roof(bm, 0, -D / 2 - 0.65, z0 + 2.2, 2.8, 1.6, 0.5, T("FFFFFF"), T("8C8C8C"), thick=0.1, horns=False)
    # okapová stříška kolem domu a horní střecha
    roof(bm, 0, 0, z0 + h - 0.9, W + 1.6, D + 1.6, 0.25, T("FFFFFF"), T("8C8C8C"), thick=0.1, horns=False)
    roof(bm, 0, 0, z0 + h, W + 1.8, D + 1.8, 2.0, T("FFFFFF"), T("8C8C8C"))
    chimney(bm, z0 + h, z0 + h + 2.0 + 0.8, stone, dark)
    lantern(bm, -1.0, -D / 2 - 1.1, z0 + 2.0)
    lantern(bm, 1.0, -D / 2 - 1.1, z0 + 2.0)


# ================================================================== BRÁNY, OHRADA, HRADBY
def village_gate(bm):
    """Brána palisády Reeky: červené sloupy na kamenných patkách, dva trámy, střecha a deska s nápisem."""
    red, dark, stone = C("8C2619"), C(DARK), C(STONE)
    for sx in (-1, 1):
        x = sx * 4.2
        box(bm, (x, 0, 0.3), (1.0, 1.0, 0.6), stone)
        box(bm, (x, 0, 2.8), (0.6, 0.6, 4.6), red)
        box(bm, (x, 0, 5.05), (0.75, 0.75, 0.2), dark)
        beam(bm, (x - sx * 0.3, 0, 3.6), (x - sx * 1.2, 0, 4.25), 0.18, red)   # vzpěry pod trámem
    box(bm, (0, 0, 5.0), (10.0, 0.8, 0.5), red)
    box(bm, (0, 0, 4.3), (9.0, 0.5, 0.3), dark)
    box(bm, (0, -0.45, 4.65), (2.4, 0.06, 0.7), C("261A10"))
    box(bm, (0, -0.48, 4.65), (2.1, 0.03, 0.45), C("B8963E"))
    roof(bm, 0, 0, 5.25, 11.5, 2.2, 1.4, T("FFFFFF"), T("8C8C8C"))


def fence_rail(bm):
    """Dílec ohrady: sloupek na začátku i na konci, dvě latě (délka 2,2 m směrem k -Y)."""
    wood, dark = C("6B452A"), C("47301C")
    L = 2.2
    for y in (0.0, -L):
        box(bm, (0, y, 0.55), (0.18, 0.18, 1.3), dark)
        tube(bm, [((0, y, 1.2), 0.1, 0.1), ((0, y, 1.32), 0.0, 0.0)], sides=4, mat=dark, phase=math.pi / 4)
    for z in (0.55, 1.0):
        box(bm, (0.02, -L / 2, z), (0.08, L, 0.12), wood)
    beam(bm, (0.05, -0.1, 0.5), (0.05, -L + 0.1, 1.05), 0.07, wood)


def soden_wall(bm):
    """Dílec hradby Sodenu 4 m: kamenné kvádry (Tint = barva kamene ze hry), lemování a dva zuby cimbuří."""
    st, dk = T("FFFFFF"), T("B4B4B4")
    box(bm, (0, 0, 1.7), (4.05, 1.4, 4.0), st)
    for z in (0.9, 1.9, 2.9):   # spáry mezi řadami kvádrů
        for sy in (-1, 1):
            box(bm, (0, sy * 0.71, z), (4.06, 0.04, 0.06), dk)
    for k, z in enumerate((0.4, 1.4, 2.4, 3.4)):
        for sy in (-1, 1):
            x = -1.0 if k % 2 == 0 else 0.0
            box(bm, (x, sy * 0.71, z), (0.06, 0.04, 0.95), dk)
            box(bm, (x + 2.0, sy * 0.71, z), (0.06, 0.04, 0.95), dk)
    box(bm, (0, 0, 3.75), (4.1, 1.55, 0.18), dk)                   # římsa
    for x in (-1.0, 1.0):
        box(bm, (x, 0, 4.25), (1.0, 1.5, 0.8), dk)                 # zuby
        box(bm, (x, 0, 4.68), (1.1, 1.6, 0.08), st)
    box(bm, (0, 0, -0.15), (4.2, 1.7, 0.3), dk)                    # základ


def soden_gate(bm):
    """Brána Sodenu (průchod 10 m): kamenné pilíře, červené trámy a štít, modrá střecha (Tint)."""
    st, dk, red = C("9E8F7A"), C("736659"), C("99291A")
    for sx in (-1, 1):
        box(bm, (sx * 5.6, 0, 3.0), (2.0, 2.2, 6.0), dk)
        box(bm, (sx * 5.6, 0, 6.05), (2.3, 2.5, 0.1), st)
        box(bm, (sx * 4.4, 0, 4.6), (1.2, 1.6, 1.2), red)
        lantern(bm, sx * 4.2, -1.15, 3.2)
    box(bm, (0, 0, 6.0), (13.0, 2.4, 1.0), st)
    box(bm, (0, 0, 7.2), (10.0, 1.8, 1.6), red)
    for x in (-3.0, 0.0, 3.0):
        box(bm, (x, -0.92, 7.2), (0.2, 0.06, 1.5), C("6E1C12"))
    box(bm, (0, -1.22, 6.1), (3.0, 0.06, 0.8), C("261A10"))
    box(bm, (0, -1.25, 6.1), (2.6, 0.03, 0.5), C("C8A040"))
    roof(bm, 0, 0, 7.95, 14.0, 3.4, 1.6, T("FFFFFF"), T("8C8C8C"))


def soden_tower(bm):
    """Rohová věž Sodenu: hranolová věž s okny, ochozem a střechou (Tint)."""
    st, dk = C("9E8F7A"), C("736659")
    box(bm, (0, 0, 3.5), (4.0, 4.0, 7.0), dk)
    for z in (1.2, 2.6, 4.0, 5.4):
        for sx in (-1, 1):
            box(bm, (sx * 2.01, 0, z), (0.04, 4.02, 0.06), st)
        for sy in (-1, 1):
            box(bm, (0, sy * 2.01, z), (4.02, 0.04, 0.06), st)
    win = C("1E1A16")
    for ang in range(4):
        a = math.radians(ang * 90)
        d = V((math.sin(a), -math.cos(a), 0))
        c = d * 2.03 + V((0, 0, 4.8))
        sz = (0.5, 0.06, 1.0) if abs(d.y) > 0.5 else (0.06, 0.5, 1.0)
        box(bm, tuple(c), sz, win)
    box(bm, (0, 0, 7.3), (4.6, 4.6, 0.6), st)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(bm, (sx * 2.0, sy * 2.0, 7.5), (0.3, 0.3, 0.7), dk)
    roof(bm, 0, 0, 7.6, 5.6, 5.6, 2.2, T("FFFFFF"), T("8C8C8C"))


# ================================================================== DOUPATA BOSSŮ, ZLOMENÁ PEČEŤ (v0.12.4)
import random


def lair_menhir(bm):
    """Vztyčený kámen doupěte: nepravidelný zúžený hranol, stopy drápů a mech u paty (Tint = barva kamene)."""
    st, dk, moss = T("FFFFFF"), T("8C8C8C"), C("4A5A2E")
    rnd = random.Random(7)
    pts = []
    for k, (z, r) in enumerate(((0.0, 0.62), (0.5, 0.6), (1.3, 0.52), (2.1, 0.44), (2.7, 0.33), (3.15, 0.12))):
        pts.append(((0.06 * k * k * 0.1, 0.0, z), r * 1.15, r * 0.8))
    fs = tube(bm, pts, sides=7, mat=st, up=(1, 0, 0))
    for v in {v for f in fs for v in f.verts}:
        v.co.x += rnd.uniform(-0.05, 0.05); v.co.y += rnd.uniform(-0.04, 0.04)
    for k in range(3):   # škrábance drápů na přední straně
        z = 1.2 + k * 0.22
        beam(bm, (-0.25 + k * 0.08, -0.44 + k * 0.01, z), (0.2 + k * 0.08, -0.4, z + 0.55), 0.05, dk)
    for a in range(6):   # mech a kamínky u paty
        ang = a * math.pi / 3 + 0.4
        box(bm, (math.cos(ang) * 0.7, math.sin(ang) * 0.55, 0.06), (0.35, 0.3, 0.12), moss if a % 2 == 0 else dk)


def lair_totem(bm):
    """Totem doupěte: kůl s lebkou a rohy nahoře, příčka s visícími cáry látky a kroužky z tesáků."""
    wood, dark, bone, cloth = C("5A3B22"), C("3A2616"), C("D8D0B8"), C("8C2A1E")
    tube(bm, [((0, 0, 0.0), 0.14, 0.14), ((0, 0, 3.3), 0.11, 0.11)], sides=6, mat=wood)
    for z in (0.9, 1.7, 2.5):
        vt(bm, [(z - 0.06, 0.15), (z + 0.06, 0.15)], dark, sides=6)
    box(bm, (0, 0, 2.75), (1.5, 0.12, 0.12), wood)
    for k, x in enumerate((-0.6, -0.3, 0.3, 0.6)):
        box(bm, (x, -0.02, 2.4 - (k % 2) * 0.12), (0.18, 0.03, 0.62 + (k % 2) * 0.2), cloth)
    for x in (-0.72, 0.72):
        tube(bm, [((x, 0, 2.7), 0.04, 0.04), ((x, 0, 2.45), 0.035, 0.035), ((x, 0, 2.3), 0.0, 0.0)], sides=4, mat=bone)
    # lebka
    tube(bm, [((0, 0, 3.3), 0.16, 0.16), ((0, 0, 3.45), 0.22, 0.24), ((0, 0, 3.62), 0.2, 0.22), ((0, 0, 3.72), 0.0, 0.0)], sides=7, mat=bone, up=(1, 0, 0))
    box(bm, (0, -0.16, 3.32), (0.24, 0.16, 0.12), bone)
    for x in (-0.08, 0.08):
        box(bm, (x, -0.22, 3.48), (0.07, 0.04, 0.07), C("1A1410"))
    for sx in (-1, 1):
        tube(bm, [((sx * 0.18, 0, 3.55), 0.05, 0.05), ((sx * 0.42, 0, 3.7), 0.04, 0.04), ((sx * 0.52, 0, 3.98), 0.0, 0.0)], sides=5, mat=bone)


def lair_bones(bm):
    """Hromada kostí: hrudní koš, lebka, roztroušené dlouhé kosti."""
    bone, old = C("D6CDB4"), C("A89E84")
    for k in range(5):   # žebra
        y = -0.3 + k * 0.15
        pts = [((math.cos(a) * 0.45, y, 0.05 + math.sin(a) * 0.45), 0.03, 0.03) for a in (0.15, 0.7, 1.3, 1.9, 2.5, 3.0)]
        tube(bm, pts, sides=4, mat=bone if k % 2 else old, up=(0, 1, 0))
    tube(bm, [((0, -0.45, 0.05), 0.05, 0.05), ((0, 0.45, 0.05), 0.05, 0.05)], sides=5, mat=old)   # páteř
    tube(bm, [((0.8, 0.2, 0.0), 0.12, 0.12), ((0.8, 0.2, 0.14), 0.17, 0.18), ((0.8, 0.2, 0.28), 0.15, 0.16), ((0.8, 0.2, 0.34), 0.0, 0.0)], sides=7, mat=bone, up=(1, 0, 0))
    for x in (0.74, 0.86):
        box(bm, (x, 0.05, 0.2), (0.06, 0.04, 0.06), C("1A1410"))
    rnd = random.Random(3)
    for k in range(6):
        a = rnd.uniform(0, math.pi * 2); r = rnd.uniform(0.6, 1.2); l = rnd.uniform(0.35, 0.6); d = rnd.uniform(0, math.pi)
        c = V((math.cos(a) * r, math.sin(a) * r, 0.04))
        e = V((math.cos(d), math.sin(d), 0)) * l / 2
        tube(bm, [(c - e, 0.04, 0.04), (c - e * 0.8, 0.025, 0.025), (c + e * 0.8, 0.025, 0.025), (c + e, 0.04, 0.04)], sides=4, mat=bone if k % 2 else old, up=(0, 0, 1))


def lair_firepit(bm):
    """Ohniště: kruh kamenů, zkřížená polena a žhavé uhlíky (svítí)."""
    st, wood, ember = C("5E5A55"), C("3A2616"), G("FF6A1A")
    for k in range(9):
        a = k * math.pi * 2 / 9
        box(bm, (math.cos(a) * 0.85, math.sin(a) * 0.85, 0.12), (0.34, 0.28, 0.24), st)
    for k in range(4):
        a = k * math.pi / 4
        d = V((math.cos(a), math.sin(a), 0)) * 0.55
        tube(bm, [(tuple(-d + V((0, 0, 0.12))), 0.07, 0.07), (tuple(d + V((0, 0, 0.32))), 0.06, 0.06)], sides=5, mat=wood)
    vt(bm, [(0.02, 0.5), (0.1, 0.42), (0.14, 0.0)], ember, sides=8)


def broken_seal(bm):
    """Zlomená pečeť: dvoustupňová kruhová plošina, prasklý runový kruh, 8 sloupů (3 ulomené, úlomky na zemi),
    oltář roztržený vedví se zářící prasklinou a prasklá deska pečeti uprostřed. Fialová záře = Glow."""
    st, dk, edge = C("6B6873"), C("3E3C45"), C("8A8794")
    glow, glow2 = G("9A55FF"), G("C8A0FF")
    rnd = random.Random(11)
    vt(bm, [(0.0, 7.0), (0.22, 7.0)], dk, sides=24)
    vt(bm, [(0.22, 6.2), (0.24, 6.2)], edge, sides=24)
    vt(bm, [(0.22, 5.6), (0.42, 5.6)], st, sides=24)
    # runový kruh: segmenty po obvodu, dva chybí (pečeť je rozbitá)
    for k in range(24):
        if k in (5, 6, 17):
            continue
        a0, a1 = k * math.pi * 2 / 24, (k + 0.75) * math.pi * 2 / 24
        p0 = V((math.cos(a0) * 3.1, math.sin(a0) * 3.1, 0.43)); p1 = V((math.cos(a1) * 3.1, math.sin(a1) * 3.1, 0.43))
        tube(bm, [(tuple(p0), 0.06, 0.02), (tuple(p1), 0.06, 0.02)], sides=4, mat=glow, up=(0, 0, 1))
        if k % 3 == 0:   # runa
            c = V((math.cos(a0) * 2.7, math.sin(a0) * 2.7, 0.43))
            box(bm, tuple(c), (0.16, 0.16, 0.03), glow2)
    # sloupy
    for i in range(8):
        a = i * math.pi * 2 / 8
        c = V((math.cos(a) * 4.6, math.sin(a) * 4.6, 0.42))
        broken = i in (1, 4, 6)
        h = 0.9 + rnd.uniform(0, 0.3) if broken else 2.7
        box(bm, tuple(c + V((0, 0, 0.12))), (0.9, 0.9, 0.24), edge)
        tube(bm, [(tuple(c + V((0, 0, 0.24))), 0.32, 0.32), (tuple(c + V((0, 0, h))), 0.3, 0.3)], sides=8, mat=st)
        if broken:
            tube(bm, [(tuple(c + V((0, 0, h))), 0.3, 0.3), (tuple(c + V((0.1, 0.05, h + 0.25))), 0.0, 0.0)], sides=8, mat=dk)
            # ulomený kus leží vedle (směrem ven)
            d = V((math.cos(a), math.sin(a), 0))
            s = V((-d.y, d.x, 0))
            p = c + d * 1.2 + s * 0.3
            tube(bm, [(tuple(p + V((0, 0, 0.3))), 0.29, 0.29), (tuple(p + s * 1.4 + V((0, 0, 0.35))), 0.28, 0.28)], sides=8, mat=st, up=(0, 0, 1))
        else:
            box(bm, tuple(c + V((0, 0, h + 0.12))), (0.85, 0.85, 0.24), edge)
            vt(bm, [(h + 0.24, 0.12), (h + 0.36, 0.17), (h + 0.5, 0.0)], glow, sides=6, x=c.x, y=c.y)
    # oltář roztržený vedví
    for sx, tilt in ((-1, 0.18), (1, -0.22)):
        x0 = sx * 0.62
        zt = 1.25 + sx * tilt
        bm_pts = [((x0 - sx * 0.05, 0, 0.42), 0.5, 0.75), ((x0, 0, zt * 0.8), 0.48, 0.72), ((x0 + sx * 0.08, 0, zt), 0.44, 0.7)]
        tube(bm, bm_pts, sides=4, mat=st, phase=math.pi / 4, up=(0, 0, 1) if False else (0, -1, 0))
        box(bm, (x0 - sx * 0.47, 0, 0.42 + zt * 0.45), (0.04, 1.2, zt * 0.8), glow)   # zářící lom
    # prasklá deska pečeti
    for k in range(5):
        a0, a1 = k * math.pi * 2 / 5 + 0.2, (k + 1) * math.pi * 2 / 5 + 0.05
        z = 0.47 + (k % 2) * 0.05
        vs = [bm.verts.new(V((0, 0, z)))] + [bm.verts.new(V((math.cos(a0 + (a1 - a0) * j / 3) * 1.25, math.sin(a0 + (a1 - a0) * j / 3) * 1.25, z - 0.02 * j))) for j in range(4)]
        f = bm.faces.new(vs); f.material_index = dk
    for k in range(5):
        a = k * math.pi * 2 / 5 + 0.15
        tube(bm, [((0, 0, 0.5), 0.05, 0.01), ((math.cos(a) * 1.35, math.sin(a) * 1.35, 0.46), 0.03, 0.01)], sides=4, mat=glow2, up=(0, 0, 1))
    # vznášející se úlomky krystalu
    for k in range(6):
        a = k * math.pi / 3 + 0.5
        c = V((math.cos(a) * 1.6, math.sin(a) * 1.6, 1.6 + (k % 3) * 0.35))
        tube(bm, [(tuple(c - V((0, 0, 0.22))), 0.0, 0.0), (tuple(c), 0.08, 0.08), (tuple(c + V((0, 0, 0.28))), 0.0, 0.0)], sides=4, mat=glow2)


# ================================================================== v0.18.0: keře, platforma Teleportéra, orčí tábory
def clump(bm, c, r, mat, rnd, sides=6, squash=0.78, jit=0.2):
    """Hranatý chomáč listí: prstence po výšce s rozkmitanými vrcholy."""
    c = V(c)
    rings = [(-1.0, 0.0), (-0.6, 0.78), (0.0, 1.0), (0.55, 0.8), (1.0, 0.0)]
    pts = [(c + V((0, 0, z * r * squash)), rr * r, rr * r) for z, rr in rings]
    fs = tube(bm, pts, sides=sides, mat=mat, up=(1, 0, 0), phase=rnd.uniform(0, 1))
    for v in {v for f in fs for v in f.verts}:
        v.co += V((rnd.uniform(-jit, jit), rnd.uniform(-jit, jit), rnd.uniform(-jit, jit) * 0.6)) * r


def bush(variant):
    """Keř: několik větviček z jednoho místa a 7–11 chomáčů listí v nepravidelné kopuli (Tint = barva listí, suché keře žlutohnědé).
    variant 2 = suchý trnitý keř: méně listí, víc holých větviček s tenkými konci."""
    def build(bm):
        rnd = random.Random(70 + variant)
        twig = C("4A3826")
        n_tw = 5 if variant < 2 else 9
        for k in range(n_tw):
            a = k * 2 * math.pi / n_tw + rnd.uniform(-0.3, 0.3)
            l = rnd.uniform(0.55, 0.95) * (1.25 if variant == 2 else 1.0)
            end = V((math.cos(a) * l * 0.7, math.sin(a) * l * 0.7, l * rnd.uniform(0.7, 1.05)))
            tube(bm, [((0, 0, 0), 0.05, 0.05), (tuple(end * 0.55), 0.03, 0.03), (tuple(end), 0.008, 0.008)], sides=4, mat=twig)
            if variant == 2:   # rozvětvení na konci
                for s in (-1, 1):
                    e2 = end + V((math.cos(a + s * 0.9) * 0.25, math.sin(a + s * 0.9) * 0.25, 0.18))
                    tube(bm, [(tuple(end * 0.8), 0.015, 0.015), (tuple(e2), 0.004, 0.004)], sides=3, mat=twig)
        n = (9, 11, 5)[variant]
        tones = ("FFFFFF", "E4E4DA", "CACABC", "F2F2EA")
        for k in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            rr = rnd.uniform(0.15, 0.62) * (0.8 if variant == 2 else 1.0)
            z = rnd.uniform(0.32, 0.8) * (1.15 if variant == 1 else 1.0) - rr * 0.25
            r = rnd.uniform(0.26, 0.42) * (0.75 if variant == 2 else 1.0)
            clump(bm, (math.cos(a) * rr, math.sin(a) * rr * (1.25 if variant == 1 else 1.0), z + r * 0.4), r, T(tones[k % 4]), rnd)
    return build


def tele_dais(bm):
    """Platforma Teleportéra: osmiboká kamenná deska se schodem a obrubou, dlažba v kruzích, runový kruh a runy (modrá záře),
    uprostřed hvězdicová intarzie. Nízká (0,22 m), aby se na ni dalo vejít. Předek k -Y."""
    st, dk, edge, inlay = C("7A766F"), C("4C4944"), C("948F86"), C("5E5A54")
    glow, glow2 = G("5AA0FF"), G("9CC8FF")
    vt(bm, [(0.0, 4.75), (0.1, 4.75)], dk, sides=8)                      # podstava
    vt(bm, [(0.1, 4.45), (0.12, 4.45), (0.14, 4.4)], edge, sides=8)       # schod s okosením
    vt(bm, [(0.14, 4.05), (0.2, 4.05), (0.22, 3.98)], st, sides=8)        # horní deska
    # dlažba: spáry jako tmavé paprsky a soustředné kruhy
    for k in range(16):
        a = k * math.pi / 8 + math.pi / 16
        p0 = V((math.cos(a) * 1.9, math.sin(a) * 1.9, 0.222)); p1 = V((math.cos(a) * 3.9, math.sin(a) * 3.9, 0.222))
        tube(bm, [(tuple(p0), 0.03, 0.006), (tuple(p1), 0.03, 0.006)], sides=4, mat=dk, up=(0, 0, 1))
    for R in (3.25, 2.55):
        ring = []
        for k in range(33):
            a = k * 2 * math.pi / 32
            ring.append(((math.cos(a) * R, math.sin(a) * R, 0.222), 0.035, 0.006))
        tube(bm, ring, sides=4, mat=dk, up=(0, 0, 1), cap0=False, cap1=False)
    # runový kruh (souvislý) a 8 run
    ring = [((math.cos(k * 2 * math.pi / 40) * 2.2, math.sin(k * 2 * math.pi / 40) * 2.2, 0.226), 0.07, 0.012) for k in range(41)]
    tube(bm, ring, sides=4, mat=glow, up=(0, 0, 1), cap0=False, cap1=False)
    for k in range(8):
        a = k * math.pi / 4
        c = V((math.cos(a) * 2.9, math.sin(a) * 2.9, 0.226))
        t = V((-math.sin(a), math.cos(a), 0))
        d = V((math.cos(a), math.sin(a), 0))
        # runa: svislá čárka a dvě šikmé
        beam(bm, tuple(c - d * 0.2), tuple(c + d * 0.2), 0.05, glow2)
        beam(bm, tuple(c + d * 0.2), tuple(c + d * 0.02 + t * 0.16), 0.045, glow2)
        beam(bm, tuple(c - d * 0.05), tuple(c - d * 0.2 + t * 0.15), 0.045, glow2)
    # střed: tmavý kruh s osmicípou hvězdou (záře je v kódu – světlo + částice)
    vt(bm, [(0.2, 1.55), (0.228, 1.55)], inlay, sides=16)
    for k in range(8):
        a = k * math.pi / 4
        tip = V((math.cos(a) * 1.4, math.sin(a) * 1.4, 0.232))
        l = V((math.cos(a + 0.35) * 0.45, math.sin(a + 0.35) * 0.45, 0.232)); r = V((math.cos(a - 0.35) * 0.45, math.sin(a - 0.35) * 0.45, 0.232))
        vs = [bm.verts.new(l), bm.verts.new(tip), bm.verts.new(r), bm.verts.new(V((0, 0, 0.232)))]
        bm.faces.new((vs[3], vs[0], vs[1], vs[2])[::-1]).material_index = glow
    vt(bm, [(0.226, 0.42), (0.24, 0.42)], glow2, sides=12)


def tele_stone(bm):
    """Runový sloupek kolem platformy: zúžený kámen s hlavicí, svítící runa na vnitřní straně (-Y), mech u paty."""
    st, cap, moss, glow = C("8A857D"), C("6A665F"), C("4E5E34"), G("5AA0FF")
    box(bm, (0, 0, 0.08), (0.72, 0.72, 0.16), cap)
    tube(bm, [((0, 0, 0.16), 0.3, 0.3), ((0, 0, 1.25), 0.24, 0.24), ((0, 0, 1.38), 0.27, 0.27)], sides=4, mat=st, phase=math.pi / 4)
    tube(bm, [((0, 0, 1.38), 0.3, 0.3), ((0, 0, 1.5), 0.3, 0.3), ((0, 0, 1.68), 0.0, 0.0)], sides=4, mat=cap, phase=math.pi / 4)
    y = -0.215
    beam(bm, (0, y, 0.6), (0, y, 1.05), 0.06, glow)
    beam(bm, (0, y, 1.0), (0.13, y, 0.86), 0.05, glow)
    beam(bm, (0, y, 0.75), (-0.13, y, 0.62), 0.05, glow)
    for k in range(3):
        a = k * 2.1 + 0.6
        box(bm, (math.cos(a) * 0.38, math.sin(a) * 0.38, 0.05), (0.26, 0.22, 0.1), moss)


def tele_brazier(bm):
    """Kamenná mísa s ohněm na vyřezávaném podstavci (plamen = záře, světlo dodá hra)."""
    st, dk, ember, flame = C("6E6A63"), C("45423D"), G("FF6A1A"), G("FF9A30")
    vt(bm, [(0.0, 0.42), (0.12, 0.42), (0.16, 0.3), (0.62, 0.2), (0.7, 0.26), (0.78, 0.46), (0.9, 0.5), (0.94, 0.44)], st, sides=8)
    vt(bm, [(0.3, 0.215), (0.34, 0.215)], dk, sides=8)
    vt(bm, [(0.84, 0.4), (0.9, 0.36)], ember, sides=8)
    for k in range(5):
        a = k * 2 * math.pi / 5
        r = 0.12 + 0.08 * (k % 2)
        tube(bm, [((math.cos(a) * r, math.sin(a) * r, 0.88), 0.11, 0.11), ((math.cos(a) * r * 0.6, math.sin(a) * r * 0.6, 1.15 + 0.12 * (k % 2)), 0.06, 0.06),
                  ((math.cos(a) * r * 0.3, math.sin(a) * r * 0.3, 1.38 + 0.15 * (k % 3)), 0.0, 0.0)], sides=4, mat=flame)


def orc_tent(bm):
    """Orčí stan z kůží: šestiboký, stěny prověšené mezi tyčemi, tyče trčí nad vrchol, švy, vchod s odhrnutou chlopní, kameny na lemu.
    Tint = barva kůže. Vchod k -Y."""
    hide, dark = T("FFFFFF"), T("A8A8A8")
    wood, rope, stone = C("4E3622"), C("8A7350"), C("5E5A55")
    R, H = 1.85, 2.75
    n = 6
    apex = V((0, 0, H))
    base = [V((math.cos(k * 2 * math.pi / n + math.pi / 2), math.sin(k * 2 * math.pi / n + math.pi / 2), 0)) * R for k in range(n)]
    for k in range(n):
        a, b = base[k], base[(k + 1) % n]
        mid = (a + b) / 2
        inward = -mid.normalized() * 0.22
        door = k == 4 or k == 3   # strany kolem -Y
        if k == 4:
            # vchod: spodní půlka stěny chybí, je tam tmavý otvor a odhrnutá chlopeň
            m1 = a + (apex - a) * 0.45; m2 = b + (apex - b) * 0.45; mm = mid + inward + (apex - mid - inward) * 0.45
            for tri in ((m1, mm, apex), (mm, m2, apex)):
                bm.faces.new([bm.verts.new(p) for p in tri]).material_index = hide
            hole = [bm.verts.new(p) for p in (a * 0.98 + V((0, 0, 0.01)), b * 0.98 + V((0, 0, 0.01)), m2 * 0.98, mm * 0.98, m1 * 0.98)]
            bm.faces.new(hole).material_index = C("1A1410")
            fl = [bm.verts.new(p) for p in (m2, b + (m2 - b) * 0.05 + V((0.35, -0.35, 0)), b + V((0.55, -0.25, 0.02)))]
            bm.faces.new(fl).material_index = dark
            continue
        # dva trojúhelníky přes prověšený střed (stěna mezi tyčemi)
        mz = mid + inward + V((0, 0, 0.15))
        for tri in ((a, mz, apex), (mz, b, apex), (a, b, mz)):
            pass
        vs = [bm.verts.new(p) for p in (a, mz, apex)]; bm.faces.new(vs).material_index = hide if k % 2 else dark
        vs = [bm.verts.new(p) for p in (mz, b, apex)]; bm.faces.new(vs).material_index = hide
        vs = [bm.verts.new(p) for p in (a, b, mz)]; bm.faces.new(vs).material_index = hide
        # šev přes stěnu
        beam(bm, tuple(mid * 0.98 + V((0, 0, 0.05))), tuple(apex + (mid - apex) * 0.08), 0.035, C("3A2A1C"))
    for k in range(n):   # tyče: od lemu přes vrchol ven
        a = base[k]
        top = apex + (apex - a).normalized() * 0.0 + V((-a.x * 0.12, -a.y * 0.12, 0.55))
        tube(bm, [(tuple(a * 1.02), 0.05, 0.05), (tuple(top), 0.035, 0.035)], sides=5, mat=wood)
    for k in range(3):   # provaz kolem vrcholu
        vt(bm, [(H - 0.18 + k * 0.06, 0.12 - k * 0.02), (H - 0.15 + k * 0.06, 0.12 - k * 0.02)], rope, sides=6)
    rnd = random.Random(5)
    for k in range(n * 2):   # kameny přidržující lem
        a = k * math.pi / n + rnd.uniform(-0.1, 0.1)
        if -2.4 < a - math.pi * 1.5 < -1.5 and False:
            continue
        box(bm, (math.cos(a) * (R + 0.05), math.sin(a) * (R + 0.05), 0.07), (0.24, 0.2, 0.14), stone)


def orc_totem(bm):
    """Orčí totem: vyřezávaný kmen se třemi tvářemi nad sebou (obočí, oči, nos, kly), malované pruhy,
    nahoře roztažená křídla a lebka s rohy. Předek k -Y."""
    wood, dark, red, black, bone, ochre = C("6A4A2C"), C("3E2A18"), C("8E2A1C"), C("1E1814"), C("D8CFB4"), C("B07A2A")
    rnd = random.Random(9)
    vt(bm, [(0.0, 0.42), (0.25, 0.38), (0.3, 0.33)], dark, sides=8)
    z = 0.3
    paints = (red, ochre, black)
    for i in range(3):
        h = 0.95 - i * 0.08
        r = 0.34 - i * 0.03
        vt(bm, [(z, r), (z + h * 0.15, r * 1.04), (z + h * 0.85, r), (z + h, r * 0.9)], wood, sides=8)
        vt(bm, [(z + h * 0.02, r * 1.02), (z + h * 0.12, r * 1.02)], paints[i], sides=8)   # malovaný pás
        y = -r * 0.98
        box(bm, (0, y - 0.04, z + h * 0.72), (r * 1.5, 0.12, 0.1), dark)                    # obočí
        for sx in (-1, 1):
            box(bm, (sx * r * 0.38, y - 0.02, z + h * 0.6), (r * 0.36, 0.06, 0.12), black)  # oči
            box(bm, (sx * r * 0.38, y - 0.035, z + h * 0.6), (r * 0.14, 0.05, 0.06), red if i != 0 else ochre)
            tube(bm, [((sx * r * 0.42, y - 0.02, z + h * 0.22), 0.05, 0.05), ((sx * r * 0.5, y - 0.12, z + h * 0.42), 0.0, 0.0)], sides=4, mat=bone)   # kly
        tube(bm, [((0, y, z + h * 0.58), 0.07, 0.07), ((0, y - 0.16, z + h * 0.42), 0.05, 0.03), ((0, y - 0.02, z + h * 0.36), 0.04, 0.04)], sides=4, mat=wood)   # nos
        box(bm, (0, y - 0.03, z + h * 0.25), (r * 1.1, 0.06, 0.08), black)                  # ústa
        z += h
    # křídla
    for sx in (-1, 1):
        pts = [(0.0, z - 0.25), (sx * 0.9, z - 0.05), (sx * 1.25, z + 0.18), (sx * 1.0, z - 0.12), (sx * 0.75, z - 0.25), (sx * 0.45, z - 0.35)]
        f = [bm.verts.new((x, -0.05, zz)) for x, zz in pts]
        b = [bm.verts.new((x, 0.05, zz)) for x, zz in pts]
        fs = [bm.faces.new(f if sx < 0 else list(reversed(f))), bm.faces.new(b if sx > 0 else list(reversed(b)))]
        for k in range(len(pts)):
            j = (k + 1) % len(pts)
            fs.append(bm.faces.new((f[k], f[j], b[j], b[k]) if sx > 0 else (f[j], f[k], b[k], b[j])))
        for ff in fs: ff.material_index = red
        for k in range(3):   # pera
            x = sx * (0.55 + k * 0.25)
            tube(bm, [((x, -0.06, z - 0.18 - k * 0.04), 0.04, 0.015), ((x * 1.04, -0.08, z - 0.55 - k * 0.06), 0.0, 0.0)], sides=3, mat=black if k % 2 else ochre)
    # lebka s rohy
    tube(bm, [((0, 0, z), 0.18, 0.18), ((0, 0, z + 0.16), 0.24, 0.26), ((0, 0, z + 0.36), 0.22, 0.24), ((0, 0, z + 0.48), 0.0, 0.0)], sides=7, mat=bone, up=(1, 0, 0))
    box(bm, (0, -0.18, z + 0.08), (0.26, 0.18, 0.12), bone)
    for sx in (-0.09, 0.09):
        box(bm, (sx, -0.25, z + 0.24), (0.08, 0.05, 0.08), black)
    for sx in (-1, 1):
        tube(bm, [((sx * 0.2, 0, z + 0.3), 0.07, 0.07), ((sx * 0.48, -0.05, z + 0.45), 0.05, 0.05), ((sx * 0.62, -0.02, z + 0.8), 0.0, 0.0)], sides=5, mat=bone)


def spear_rack(bm):
    """Stojan na oštěpy: dvě kozy (X) spojené dvěma příčkami, 4 oštěpy opřené hroty nahoru – ratiště stojí na zemi
    a opírá se o horní příčku v zářezu. Štít opřený o bok. Předek k -Y."""
    wood, dark, iron, rope, hide = C("5E4028"), C("3E2A18"), C("6E6E72"), C("8A7350"), C("7A5A3A")
    for x in (-0.95, 0.95):
        beam(bm, (x, -0.45, 0.0), (x, 0.25, 1.35), 0.09, wood)
        beam(bm, (x, 0.45, 0.0), (x, -0.25, 1.35), 0.09, wood)
        vt(bm, [(1.0, 0.07), (1.08, 0.07)], rope, sides=6, x=x, y=0.0)
    beam(bm, (-1.05, 0.0, 1.12), (1.05, 0.0, 1.12), 0.1, dark)     # horní příčka (opěra)
    beam(bm, (-1.0, 0.25, 0.32), (1.0, 0.25, 0.32), 0.08, dark)    # spodní příčka (patky)
    for k in range(4):
        x = -0.6 + k * 0.4
        foot = V((x, 0.3, 0.0)); rest = V((x, -0.05, 1.12 + 0.06))
        d = (rest - foot).normalized()
        top = foot + d * 2.25
        tube(bm, [(tuple(foot), 0.03, 0.03), (tuple(top), 0.028, 0.028)], sides=5, mat=wood)
        # hrot: listový tvar navazující na ratiště
        b0 = top; b1 = top + d * 0.12; b2 = top + d * 0.32; b3 = top + d * 0.48
        tube(bm, [(tuple(b0), 0.04, 0.04), (tuple(b1), 0.075, 0.025), (tuple(b2), 0.06, 0.02), (tuple(b3), 0.0, 0.0)], sides=4, mat=iron, up=(1, 0, 0))
        tube(bm, [(tuple(top - d * 0.1), 0.04, 0.04), (tuple(top), 0.04, 0.04)], sides=5, mat=rope)
    # štít opřený o levou kozu
    c = V((-1.25, -0.15, 0.48))
    tube(bm, [(tuple(c + V((0.06, 0, 0))), 0.46, 0.46), (tuple(c - V((0.06, 0, 0))), 0.46, 0.46)], sides=10, mat=hide, up=(0, 0, 1))
    tube(bm, [(tuple(c - V((0.06, 0, 0))), 0.12, 0.12), (tuple(c - V((0.14, 0, 0))), 0.0, 0.0)], sides=6, mat=iron, up=(0, 0, 1))


def orc_palisade(bm):
    """Úsek orčí palisády (3,2 m): 7 osekaných kůlů s opálenými hroty, dvě vázané příčky vzadu, provazy, kly na dvou kůlech.
    Předek (líc) k -Y. Počátek = střed spodku."""
    wood, char, rope, bone, dark = C("6A4A2C"), C("2A1E16"), C("8A7350"), C("D8CFB4"), C("4A3420")
    rnd = random.Random(21)
    xs = [-1.4 + k * 0.47 for k in range(7)]
    for k, x in enumerate(xs):
        h = rnd.uniform(3.2, 3.9)
        r = rnd.uniform(0.17, 0.21)
        lean = rnd.uniform(-0.05, 0.05)
        tube(bm, [((x, 0, -0.3), r, r), ((x + lean * 0.5, 0, h * 0.5), r * 0.97, r * 0.97), ((x + lean, 0, h - 0.45), r * 0.92, r * 0.92)], sides=6, mat=wood)
        tube(bm, [((x + lean, 0, h - 0.45), r * 0.92, r * 0.92), ((x + lean, 0, h - 0.2), r * 0.6, r * 0.6), ((x + lean, 0, h), 0.0, 0.0)], sides=6, mat=char)
        for z in (1.0, 2.4):
            vt(bm, [(z - 0.05, r + 0.015), (z + 0.05, r + 0.015)], rope, sides=6, x=x, y=0.0)
        if k in (1, 5):   # kly zaražené do kůlu
            tube(bm, [((x - 0.1, -r, 2.75), 0.06, 0.06), ((x - 0.25, -r - 0.35, 3.05), 0.0, 0.0)], sides=4, mat=bone)
            tube(bm, [((x + 0.1, -r, 2.75), 0.06, 0.06), ((x + 0.25, -r - 0.35, 3.05), 0.0, 0.0)], sides=4, mat=bone)
    for z in (1.0, 2.4):
        beam(bm, (-1.65, 0.24, z), (1.65, 0.24, z), 0.14, dark)


BUILDINGS = {
    "house_a": house_a, "house_b": house_b, "village_gate": village_gate, "fence_rail": fence_rail,
    "soden_wall": soden_wall, "soden_gate": soden_gate, "soden_tower": soden_tower,
    "lair_menhir": lair_menhir, "lair_totem": lair_totem, "lair_bones": lair_bones, "lair_firepit": lair_firepit,
    "broken_seal": broken_seal,
    "bush_a": bush(0), "bush_b": bush(1), "bush_dry": bush(2),
    "tele_dais": tele_dais, "tele_stone": tele_stone, "tele_brazier": tele_brazier,
    "orc_tent": orc_tent, "orc_totem": orc_totem, "spear_rack": spear_rack, "orc_palisade": orc_palisade,
}

PREVIEW_TINT = {"house_a": "8C2E24", "house_b": "404D61", "village_gate": "404D61", "fence_rail": "FFFFFF",
                "soden_wall": "9E8F7A", "soden_gate": "33528C", "soden_tower": "C79A2E",
                "lair_menhir": "6E6A64", "lair_totem": "FFFFFF", "lair_bones": "FFFFFF", "lair_firepit": "FFFFFF", "broken_seal": "FFFFFF",
                "bush_a": "4E7A34", "bush_b": "5E8A3A", "bush_dry": "A08A48", "tele_dais": "FFFFFF", "tele_stone": "FFFFFF", "tele_brazier": "FFFFFF",
                "orc_tent": "8A6A48", "orc_totem": "FFFFFF", "spear_rack": "FFFFFF", "orc_palisade": "FFFFFF"}


def render(path):
    fw.clear()
    x = 0.0
    obs = []
    sel = ONLY.split(",") if ONLY else None
    for mid, build in BUILDINGS.items():
        if sel and mid not in sel:
            continue
        MAT_ORDER.clear()
        ob = fw.make_object(mid, build)
        tint = fw.hexcol(PREVIEW_TINT[mid])
        for m in ob.data.materials:
            if m.name.startswith("Tint_"):
                k = fw.hexcol(m.name[5:11])
                m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*fw.lin(tuple(a * b for a, b in zip(tint, k))), 1)
        w = ob.dimensions.x
        ob.location = (x + w / 2, 0, 0)
        ob.rotation_euler = (0, 0, math.radians(-25))
        x += w + 1.5
        obs.append(ob)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 2600, 700
    w_ = bpy.data.worlds.new("W"); sc.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.42, 0.55, 1)
    w_.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    sc.collection.objects.link(sun)
    hmax = max(o.dimensions.z for o in obs)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(x * 1.02, hmax * 2600 / 700 * 1.2)
    cam.location = (x / 2, -60, hmax * 0.45 + 6)
    cam.rotation_euler = (math.radians(84), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT_PROPS, exist_ok=True)
    sel = ONLY.split(",") if ONLY else None
    for mid, build in BUILDINGS.items():
        if sel and mid not in sel:
            continue
        fw.clear()
        MAT_ORDER.clear()
        ob = fw.make_object(mid, build)
        fw.export(ob, os.path.join(OUT_PROPS, mid + ".fbx"))
        print("[Fuanoh] building", mid, "verts=%d" % len(ob.data.vertices), "mats=%d" % len(MAT_ORDER), "dims=%.2f,%.2f,%.2f" % tuple(ob.dimensions))
    if RENDER:
        render(os.path.join(fw.OUT_PREV, "fuanoh_buildings.png"))
        print("[Fuanoh] preview")


main()
