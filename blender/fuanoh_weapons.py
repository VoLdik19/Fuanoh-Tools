"""Zbraně Fuanoh – low-poly modelů (meče, vějíře, zvonky, dýky, luky) + ikony do inventáře, Blender 5.3.

Spuštění (na pozadí):
    blender -b -P Tools/blender/fuanoh_weapons.py -- [--only dragon_sword] [--sheet]

Výstup:
    Unity/My project/Assets/_Project/Resources/Models/Weapons/<id>.fbx   (počátek = místo úchopu, ostří míří nahoru +Z)
    Unity/My project/Assets/_Project/Resources/Icons/Weapons/<id>.png    (průhledné pozadí, 128×256 nebo 128×128 podle velikosti v inventáři)
    Tools/blender/previews/fuanoh_weapons.png                            (s --sheet: všechny ikony vedle sebe)
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
RES = os.path.join(ROOT, "Unity", "My project", "Assets", "_Project", "Resources")
OUT_FBX = os.path.join(RES, "Models", "Weapons")
OUT_ICON = os.path.join(RES, "Icons", "Weapons")
OUT_PREV = os.path.join(HERE, "previews")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else None
SHEET = "--sheet" in ARGS


def lin(c):
    return tuple(x ** 2.2 for x in c)


def hexcol(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def tohex(c):
    return "".join("%02X" % max(0, min(255, int(round(x * 255)))) for x in c)


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def mul(a, k):
    return tuple(min(1, x * k) for x in a)


# ---------------------------------------------------------------- materiály
MAT_ORDER = []


def M(col, glow=False):
    """col = (r,g,b) nebo hex; vrací index materiálu. Jméno Col_RRGGBB / Glow_RRGGBB (stejně jako u postav)."""
    h = col if isinstance(col, str) else tohex(col)
    name = ("Glow_" if glow else "Col_") + h
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


def build_materials():
    mats = []
    for n in MAT_ORDER:
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        c = hexcol(n.split("_")[1])
        b.inputs["Base Color"].default_value = (*lin(c), 1)
        b.inputs["Roughness"].default_value = 0.45
        b.inputs["Metallic"].default_value = 0.0
        if n.startswith("Glow_"):
            b.inputs["Emission Color"].default_value = (*lin(c), 1)
            b.inputs["Emission Strength"].default_value = 2.5
        mats.append(m)
    return mats


# ---------------------------------------------------------------- geometrie
def faces_mat(fs, mat):
    for f in fs:
        f.material_index = mat
    return fs


def tube(bm, pts, sides=6, mat=0, phase=None, cap0=True, cap1=True, up=(0, -1, 0)):
    """Trubice po bodech [(pos, rx, ry)]; poloměr 0 = špička."""
    if phase is None:
        phase = math.pi / sides
    rings, n = [], len(pts)
    for i, (p, rx, ry) in enumerate(pts):
        p = V(p)
        t = (V(pts[min(i + 1, n - 1)][0]) - V(pts[max(i - 1, 0)][0])).normalized()
        ref = V(up) if abs(t.dot(V(up))) < 0.9 else V((0, 0, 1))
        u = t.cross(ref).normalized()
        v = u.cross(t).normalized()
        if rx <= 0 and ry <= 0:
            rings.append([bm.verts.new(p)])
        else:
            rings.append([bm.verts.new(p + u * math.cos(a) * rx + v * math.sin(a) * ry)
                          for a in (2 * math.pi * k / sides + phase for k in range(sides))])
    fs = []
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(sides):
            k1 = (k + 1) % sides
            if len(A) == 1:
                fs.append(bm.faces.new((A[0], B[k1], B[k])))
            elif len(B) == 1:
                fs.append(bm.faces.new((A[k], A[k1], B[0])))
            else:
                fs.append(bm.faces.new((A[k], A[k1], B[k1], B[k])))
    if len(rings[0]) > 1 and cap0:
        fs.append(bm.faces.new(list(reversed(rings[0]))))
    if len(rings[-1]) > 1 and cap1:
        fs.append(bm.faces.new(rings[-1]))
    return faces_mat(fs, mat)


def vt(bm, rings, mat, sides=8, x=0.0, y=0.0, cap0=True, cap1=True):
    """Svislá trubice (soustružený tvar): rings = [(z, r)]."""
    return tube(bm, [((x, y, z), r, r) for z, r in rings], sides=sides, mat=mat, cap0=cap0, cap1=cap1)


def blade(bm, spine, mat, edge_mat=None):
    """Čepel v rovině XZ s kosočtverečným průřezem. spine = [((x, z), w_left, w_right, thick)] zdola nahoru;
    šířka 0 a 0 = hrot. Levá/pravá šířka zvlášť → jednobřitá čepel."""
    rings = []
    n = len(spine)
    for i, ((x, z), wl, wr, th) in enumerate(spine):
        a = V(spine[max(i - 1, 0)][0]); b = V(spine[min(i + 1, n - 1)][0])
        t = (b - a).normalized()
        nx, nz = -t.y, t.x  # kolmice v rovině XZ (t.y je ve skutečnosti z)
        if wl <= 0 and wr <= 0:
            rings.append([bm.verts.new((x, 0, z))])
            continue
        rings.append([
            bm.verts.new((x - nx * wl, 0, z - nz * wl)),
            bm.verts.new((x, -th, z)),
            bm.verts.new((x + nx * wr, 0, z + nz * wr)),
            bm.verts.new((x, th, z)),
        ])
    fs = []
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(4):
            k1 = (k + 1) % 4
            if len(A) == 1:
                fs.append(bm.faces.new((A[0], B[k1], B[k])))
            elif len(B) == 1:
                fs.append(bm.faces.new((A[k], A[k1], B[0])))
            else:
                fs.append(bm.faces.new((A[k], A[k1], B[k1], B[k])))
    if len(rings[0]) > 1:
        fs.append(bm.faces.new(list(reversed(rings[0]))))
    if len(rings[-1]) > 1:
        fs.append(bm.faces.new(rings[-1]))
    return faces_mat(fs, mat)


def slab(bm, outline, t, mat, y=0.0):
    """Plochý dílec: obrys [(x, z)] vytažený do tloušťky t kolem roviny y."""
    f = [bm.verts.new((x, y - t / 2, z)) for x, z in outline]
    b = [bm.verts.new((x, y + t / 2, z)) for x, z in outline]
    fs = [bm.faces.new(list(reversed(f))), bm.faces.new(b)]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((f[i], f[j], b[j], b[i])))
    return faces_mat(fs, mat)


def box(bm, center, size, mat):
    c, s = V(center), V(size) / 2
    vs = [bm.verts.new(c + V((sx * s.x, sy * s.y, sz * s.z))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
        bm.faces.new([vs[i] for i in q]).material_index = mat


def hit(bm, p, d=(0, -1, 0)):
    """Povrch dosavadního modelu ve směru d od bodu p (paprsek zvenku) – na něj se posadí ozdoba, aby neodstávala."""
    from mathutils.bvhtree import BVHTree
    d = V(d).normalized(); p = V(p)
    h = BVHTree.FromBMesh(bm).ray_cast(p + d * 5, -d)
    return h[0] if h[0] is not None else p


def gem(bm, center, r, mat, axis=(0, -1, 0), sides=6):
    d = V(axis).normalized() * r * 0.8
    c = V(center)
    up = (0, 0, 1) if abs(d.normalized().z) < 0.9 else (0, 1, 0)  # pomocná osa nesmí být rovnoběžná s osou drahokamu
    return tube(bm, [(c - d, 0, 0), (c, r, r), (c + d, 0, 0)], sides=sides, mat=mat, up=up)


def disc(bm, center, r, t, mat, sides=10):
    """Placka kolmo k ose Y (např. ozdobná „oka“ na vějíři)."""
    c = V(center)
    return tube(bm, [(c + V((0, -t / 2, 0)), r, r), (c + V((0, t / 2, 0)), r, r)], sides=sides, mat=mat, up=(0, 0, 1))


def arc(cx, cz, r, a0, a1, n):
    """Body oblouku, úhly ve stupních od svislice (0 = nahoru, kladné doprava)."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((cx + math.sin(a) * r, cz + math.cos(a) * r))
    return out


# ---------------------------------------------------------------- společné díly
GOLD, DGOLD = "E0B84A", "9A7428"
WRAP_BROWN, WRAP_DARK, WRAP_RED = "5A3A22", "2A1E1A", "8A1F1F"
STEEL = (0.75, 0.78, 0.82)


def hilt(bm, grip_len, wrap, pommel, guard, guard_w, guard_kind="bar", pommel_kind="ball", z0=0.0):
    """Rukojeť od z0-grip_len do z0, záštita v z0. Vrací z, kde začíná čepel."""
    gm, pm, wm = M(guard), M(pommel), M(wrap)
    vt(bm, [(z0 - grip_len, 0.022), (z0 - grip_len * 0.5, 0.025), (z0, 0.022)], wm, sides=6)
    # omotávka
    for k in range(3):
        zz = z0 - grip_len * (0.25 + k * 0.25)
        vt(bm, [(zz - 0.008, 0.027), (zz + 0.008, 0.027)], M(mul(hexcol(wrap) if isinstance(wrap, str) else wrap, 0.7)), sides=6)
    zb = z0 - grip_len
    if pommel_kind == "ball":
        gem(bm, (0, 0, zb - 0.025), 0.035, pm, axis=(0, 0, 1), sides=7)
    elif pommel_kind == "ring":
        tube(bm, [((math.sin(a) * 0.035, 0, zb - 0.04 + math.cos(a) * 0.035), 0.009, 0.009) for a in [i * math.pi / 5 for i in range(11)]], sides=5, mat=pm, cap0=False, cap1=False)
    elif pommel_kind == "spike":
        vt(bm, [(zb, 0.03), (zb - 0.03, 0.025), (zb - 0.08, 0)], pm, sides=6)
    elif pommel_kind == "dragon":
        vt(bm, [(zb, 0.03), (zb - 0.04, 0.04), (zb - 0.07, 0)], pm, sides=6)
        for s in (-1, 1):
            tube(bm, [((s * 0.02, 0, zb - 0.02), 0.012, 0.012), ((s * 0.06, 0, zb - 0.07), 0, 0)], sides=4, mat=pm)
    zg = z0
    if guard_kind == "bar":
        box(bm, (0, 0, zg + 0.015), (guard_w, 0.05, 0.03), gm)
    elif guard_kind == "disc":  # tsuba
        vt(bm, [(zg, 0.0), (zg + 0.001, guard_w / 2), (zg + 0.02, guard_w / 2), (zg + 0.021, 0.0)], gm, sides=10)
    elif guard_kind == "wings":
        for s in (-1, 1):
            tube(bm, [((0, 0, zg + 0.015), 0.025, 0.02), ((s * guard_w * 0.3, 0, zg + 0.005), 0.025, 0.02), ((s * guard_w * 0.5, 0, zg + 0.06), 0.012, 0.012),
                      ((s * guard_w * 0.55, 0, zg + 0.1), 0, 0)], sides=5, mat=gm)
    elif guard_kind == "crescent":
        # rohy půlměsíce vyrůstají ze záštity nahoru do stran
        r = guard_w * 0.5
        for half in (arc(0, zg + r, r, 180, 95, 5), arc(0, zg + r, r, -180, -95, 5)):
            pts = [((x, 0, z), 0.018 * (1 - k / 6), 0.022 * (1 - k / 6)) for k, (x, z) in enumerate(half)]
            pts[-1] = (pts[-1][0], 0, 0)
            tube(bm, pts, sides=5, mat=gm)
        box(bm, (0, 0, zg + 0.015), (0.08, 0.05, 0.03), gm)
    elif guard_kind == "horns":
        box(bm, (0, 0, zg + 0.015), (0.12, 0.055, 0.035), gm)
        for s in (-1, 1):
            tube(bm, [((s * 0.05, 0, zg + 0.015), 0.022, 0.022), ((s * guard_w * 0.45, 0, zg + 0.03), 0.016, 0.016), ((s * guard_w * 0.55, 0, zg + 0.12), 0, 0)], sides=5, mat=gm)
    return zg + 0.03


def straight_blade(z0, length, w, tip=0.12, th=0.012, taper=0.85, x=0.0):
    return [((x, z0), w, w, th), ((x, z0 + length * (1 - tip) * 0.5), w * (0.5 + taper / 2), w * (0.5 + taper / 2), th),
            ((x, z0 + length * (1 - tip)), w * taper, w * taper, th), ((x, z0 + length), 0, 0, 0)]


# ---------------------------------------------------------------- meče
def sword(o):
    def build(bm):
        bc = o["blade"]
        zb = hilt(bm, o.get("grip", 0.24), o.get("wrap", WRAP_BROWN), o.get("pommel", GOLD), o.get("guard", GOLD), o.get("guard_w", 0.24),
                  o.get("guard_kind", "bar"), o.get("pommel_kind", "ball"))
        L, w = o.get("len", 0.95), o.get("w", 0.04)
        kind = o.get("kind", "straight")
        bm_ = M(bc)
        if kind == "straight":
            blade(bm, straight_blade(zb, L, w, tip=o.get("tip", 0.1), taper=o.get("taper", 0.85)), bm_)
        elif kind == "curved":  # šavle / katana – jednobřitá, prohnutá dozadu
            sp = []
            for i in range(9):
                t = i / 8
                x = -o.get("curve", 0.12) * t * t
                ww = w * (1 - 0.25 * t) if i < 8 else 0
                sp.append(((x, zb + L * t), ww * 0.35 if i < 8 else 0, ww * 1.3 if i < 8 else 0, 0.012 if i < 8 else 0))
            blade(bm, sp, bm_)
        elif kind == "broad":
            blade(bm, [((0, zb), w, w, 0.014), ((0, zb + L * 0.15), w * 1.15, w * 1.15, 0.014), ((0, zb + L * 0.8), w * 1.05, w * 1.05, 0.014),
                       ((0, zb + L * 0.93), w * 0.6, w * 0.6, 0.012), ((0, zb + L), 0, 0, 0)], bm_)
        elif kind == "flame":  # vlnitá „plamenná“ čepel
            sp = [((0, zb), w, w, 0.013)]
            for i in range(1, 10):
                t = i / 10
                wv = w * (1.0 + 0.35 * math.sin(t * math.pi * 5)) * (1 - 0.4 * t)
                sp.append(((0.012 * math.sin(t * math.pi * 5), zb + L * t), wv, wv, 0.013))
            sp.append(((0, zb + L), 0, 0, 0))
            blade(bm, sp, bm_)
        elif kind == "serrated":
            blade(bm, straight_blade(zb, L, w, tip=0.1, taper=0.95), bm_)
            for i in range(6):
                zz = zb + 0.12 + i * L * 0.12
                for s in (-1, 1):
                    tube(bm, [((s * w * 0.9, 0, zz), 0.012, 0.004), ((s * (w + 0.035), 0, zz + 0.03), 0, 0)], sides=4, mat=bm_)
        # žlábek (fuller) a ozdoby
        if o.get("fuller"):
            fc = M(o["fuller"], glow=o.get("fuller_glow", False))
            for s in (-1, 1):
                box(bm, (0, s * 0.012, zb + L * 0.42), (w * 0.35, 0.006, L * 0.62), fc)
        if o.get("gem"):
            gm = M(o["gem"], glow=True)
            for s in (-1, 1):
                gem(bm, (0, s * 0.018, zb + 0.03), 0.022, gm, axis=(0, s, 0), sides=6)
        if o.get("bamboo"):
            for i in range(4):
                zz = zb + 0.1 + i * L * 0.2
                box(bm, (0, 0, zz), (w * 2.1, 0.03, 0.018), M(o["bamboo"]))
        if o.get("moon"):
            disc(bm, (0, 0, zb + 0.06), 0.06, 0.045, M(o["moon"], glow=True), sides=12)
    return build


# ---------------------------------------------------------------- dýky
def dagger(o):
    def build(bm):
        bc = M(o["blade"])
        zb = hilt(bm, o.get("grip", 0.13), o.get("wrap", WRAP_DARK), o.get("pommel", GOLD), o.get("guard", GOLD), o.get("guard_w", 0.12),
                  o.get("guard_kind", "bar"), o.get("pommel_kind", "ball"))
        L, w = o.get("len", 0.34), o.get("w", 0.035)
        kind = o.get("kind", "straight")
        if kind == "straight":
            blade(bm, straight_blade(zb, L, w, tip=0.2, taper=0.8), bc)
        elif kind == "single":  # jednobřitý nůž
            blade(bm, [((0, zb), 0.01, w, 0.01), ((0, zb + L * 0.7), 0.01, w * 1.05, 0.01), ((0, zb + L * 0.88), 0.006, w * 0.6, 0.008), ((-0.005, zb + L), 0, 0, 0)], bc)
        elif kind == "curved":
            sp = []
            for i in range(7):
                t = i / 6
                ww = w * (1 - 0.3 * t) if i < 6 else 0
                sp.append(((o.get("curve", 0.08) * t * t, zb + L * t), ww, ww * 0.6 if i < 6 else 0, 0.01 if i < 6 else 0))
            blade(bm, sp, bc)
        elif kind == "wavy":  # kris
            sp = [((0, zb), w, w, 0.011)]
            for i in range(1, 8):
                t = i / 8
                sp.append(((0.02 * math.sin(t * math.pi * 3.5), zb + L * t), w * (1 - 0.35 * t), w * (1 - 0.35 * t), 0.011))
            sp.append(((0, zb + L), 0, 0, 0))
            blade(bm, sp, bc)
        elif kind == "leaf":
            blade(bm, [((0, zb), w * 0.8, w * 0.8, 0.012), ((0, zb + L * 0.4), w * 1.6, w * 1.6, 0.013), ((0, zb + L * 0.8), w * 0.8, w * 0.8, 0.011), ((0, zb + L), 0, 0, 0)], bc)
        elif kind == "crescent":
            # půlměsíc: čepel se vyboulí do strany a špička se stočí zpět nad rukojeť
            sp = []
            for i in range(9):
                t = i / 8
                x = 0.1 * math.sin(t * math.pi * 0.95)
                ww = w * (0.7 + 0.9 * math.sin(t * math.pi)) if i < 8 else 0
                sp.append(((x, zb + L * t), ww * 0.35 if i < 8 else 0, ww if i < 8 else 0, 0.01 if i < 8 else 0))
            blade(bm, sp, bc)
        elif kind == "jagged":
            blade(bm, straight_blade(zb, L, w, tip=0.18, taper=0.9), bc)
            for i in range(4):
                zz = zb + 0.05 + i * L * 0.18
                tube(bm, [((-w * 0.9, 0, zz), 0.012, 0.004), ((-(w + 0.03), 0, zz + 0.035), 0, 0)], sides=4, mat=bc)
        elif kind == "nine":  # devět malých hrotů
            blade(bm, straight_blade(zb, L, w * 0.8, tip=0.15, taper=0.9), bc)
            for i in range(4):
                zz = zb + 0.04 + i * L * 0.18
                for s in (-1, 1):
                    tube(bm, [((s * w * 0.6, 0, zz), 0.01, 0.004), ((s * (w + 0.04), 0, zz + 0.02), 0, 0)], sides=4, mat=bc)
        if o.get("fangs"):
            for s in (-1, 1):
                tube(bm, [((s * 0.04, 0, zb), 0.012, 0.012), ((s * 0.055, 0, zb + 0.07), 0, 0)], sides=4, mat=M(o["fangs"]))
        if o.get("gem"):
            gm = M(o["gem"], glow=True)
            for s in (-1, 1):
                gem(bm, (0, s * 0.016, zb + 0.02), 0.018, gm, axis=(0, s, 0))
        if o.get("fuller"):
            fc = M(o["fuller"], glow=o.get("fuller_glow", False))
            for s in (-1, 1):
                box(bm, (0, s * 0.01, zb + L * 0.38), (w * 0.4, 0.005, L * 0.5), fc)
    return build


# ---------------------------------------------------------------- vějíře
def fan(o):
    def build(bm):
        R0, R1, A = 0.06, o.get("r", 0.36), o.get("spread", 70)
        rib = M(o.get("rib", "3A2416"))
        mem = M(o["membrane"])
        z0 = 0.02
        # lamely
        n = o.get("ribs", 9)
        for i in range(n):
            a = math.radians(-A + 2 * A * i / (n - 1))
            tube(bm, [((0, 0.004, z0), 0.007, 0.004), ((math.sin(a) * (R1 + 0.004), 0.004, z0 + math.cos(a) * (R1 + 0.004)), 0.006, 0.004)], sides=4, mat=rib)
        # potah
        outer = arc(0, z0, R1, -A, A, 16)
        inner = arc(0, z0, R0 + 0.07, A, -A, 8)
        slab(bm, outer + inner, 0.006, mem)
        if o.get("tips"):  # tmavé konce (jeřáb)
            slab(bm, arc(0, z0, R1 + 0.002, -A, A, 16) + arc(0, z0, R1 - 0.06, A, -A, 16), 0.008, M(o["tips"]))
        if o.get("rim"):
            tube(bm, [((x, -0.004, z), 0.008, 0.006) for x, z in arc(0, z0, R1, -A, A, 16)], sides=4, mat=M(o["rim"], glow=o.get("rim_glow", False)))
        if o.get("eyes"):  # pávová oka
            for k, a in enumerate(range(-A + 15, A - 10, 22)):
                r = R1 * 0.72
                c = (math.sin(math.radians(a)) * r, -0.004, z0 + math.cos(math.radians(a)) * r)
                disc(bm, c, 0.04, 0.004, M(o["eyes"][0]))
                disc(bm, (c[0], c[1] - 0.003, c[2]), 0.022, 0.004, M(o["eyes"][1]))
                disc(bm, (c[0], c[1] - 0.006, c[2]), 0.01, 0.004, M(o["eyes"][2]))
        if o.get("flames"):  # plamenné jazyky přes okraj
            for a in range(-A, A + 1, 20):
                aa = math.radians(a)
                base = R1 - 0.02
                tube(bm, [((math.sin(aa) * base, -0.006, z0 + math.cos(aa) * base), 0.03, 0.004),
                          ((math.sin(aa) * (R1 + 0.09), -0.006, z0 + math.cos(aa) * (R1 + 0.09)), 0, 0)], sides=4, mat=M(o["flames"], glow=True))
        if o.get("cloud"):
            for (x, z, r) in [(-0.08, 0.24, 0.045), (-0.03, 0.27, 0.055), (0.03, 0.26, 0.05), (0.08, 0.23, 0.04)]:
                disc(bm, (x, -0.0045, z0 + z), r, 0.004, M(o["cloud"]))
        if o.get("symbol"):
            disc(bm, (0, -0.0045, z0 + R1 * 0.62), 0.05, 0.004, M(o["symbol"], glow=o.get("symbol_glow", False)), sides=12)
        # spodní kloub a střapec
        gem(bm, (0, 0, z0), 0.03, M(GOLD), axis=(0, 1, 0), sides=8)
        tube(bm, [((0, 0, z0 - 0.02), 0.012, 0.012), ((0, 0, z0 - 0.1), 0.02, 0.02), ((0, 0, z0 - 0.16), 0, 0)], sides=5, mat=M(o.get("tassel", "B31A1A")))
    return build


# ---------------------------------------------------------------- zvonky
def bell(o):
    def build(bm):
        bc = M(o["metal"])
        dark = M(mul(hexcol(o["metal"]) if isinstance(o["metal"], str) else o["metal"], 0.6))
        # rukojeť nahoře (z = 0 je úchop), zvon visí dolů
        vt(bm, [(-0.02, 0.02), (0.14, 0.022), (0.16, 0.03)], M(o.get("handle", "3A2416")), sides=6)
        gem(bm, (0, 0, 0.19), 0.035, M(o.get("knob", GOLD)), axis=(0, 0, 1), sides=7)
        vt(bm, [(-0.02, 0.035), (-0.045, 0.035)], M(GOLD), sides=8)
        s = o.get("size", 1.0)
        prof = [(-0.04, 0.0), (-0.05, 0.045 * s), (-0.1, 0.06 * s), (-0.17, 0.075 * s), (-0.22, 0.1 * s), (-0.245, 0.125 * s), (-0.255, 0.125 * s)]
        vt(bm, prof, bc, sides=12, cap1=False)
        vt(bm, [(-0.255, 0.125 * s), (-0.25, 0.105 * s), (-0.1, 0.04 * s)], dark, sides=12, cap0=False)  # vnitřek
        vt(bm, [(-0.215, 0.103 * s), (-0.235, 0.12 * s)], M(o.get("band", GOLD)), sides=12)
        gem(bm, (0, 0, -0.27 * s), 0.03, M(o.get("clapper", "3A3A3A")), axis=(0, 0, 1), sides=6)
        tube(bm, [((0.02, 0, 0.0), 0.008, 0.004), ((0.05, 0, -0.08), 0.012, 0.004), ((0.04, 0, -0.16), 0, 0)], sides=4, mat=M(o.get("ribbon", "B31A1A")))
        if o.get("bolts"):  # blesky
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                cx, cy = math.cos(a) * 0.09 * s, math.sin(a) * 0.09 * s
                tube(bm, [((cx, cy, -0.12), 0.01, 0.01), ((cx * 1.6, cy * 1.6, -0.1), 0.008, 0.008), ((cx * 1.5, cy * 1.5, -0.06), 0.008, 0.008), ((cx * 2.1, cy * 2.1, -0.03), 0, 0)],
                     sides=4, mat=M(o["bolts"], glow=True))
        if o.get("horns"):
            for k in (-1, 1):
                tube(bm, [((k * 0.06 * s, 0, -0.09), 0.02, 0.02), ((k * 0.13 * s, 0, -0.05), 0.014, 0.014), ((k * 0.16 * s, 0, 0.03), 0, 0)], sides=5, mat=M(o["horns"]))
        if o.get("gem"):
            for k in range(3):
                a = k * 2 * math.pi / 3 - math.pi / 2
                gem(bm, (math.cos(a) * 0.074 * s, math.sin(a) * 0.074 * s, -0.15), 0.018, M(o["gem"], glow=True), axis=(math.cos(a), math.sin(a), 0))
        if o.get("leaves"):
            for k in range(6):
                a = k * math.pi / 3
                tube(bm, [((math.cos(a) * 0.045, math.sin(a) * 0.045, -0.06), 0.018, 0.005), ((math.cos(a) * 0.08, math.sin(a) * 0.08, -0.11), 0, 0)], sides=4, mat=M(o["leaves"]))
    return build


# ---------------------------------------------------------------- luky
def bow(o):
    def build(bm):
        L = o.get("len", 1.0)
        depth = o.get("depth", 0.16)
        wood = M(o["wood"])
        rec = o.get("recurve", 0.0)
        pts = []
        N = 14
        for i in range(N + 1):
            t = -1 + 2 * i / N
            x = -depth * (1 - t * t) + rec * max(0, abs(t) - 0.7) ** 2 * 10
            r = 0.022 * (1.2 - 0.6 * abs(t))
            pts.append(((x, 0, t * L / 2), r, r * 0.8))
        tube(bm, pts, sides=6, mat=wood)
        tip_top, tip_bot = V(pts[-1][0]), V(pts[0][0])
        # tětiva
        tube(bm, [(tip_bot, 0.004, 0.004), (tip_top, 0.004, 0.004)], sides=4, mat=M(o.get("string", "EEEADC")))
        # rukojeť
        vt(bm, [(-0.07, 0.03), (0.07, 0.03)], M(o.get("grip", WRAP_RED)), sides=6, x=-depth)
        if o.get("tips"):
            for tip, sgn in ((tip_top, 1), (tip_bot, -1)):
                tube(bm, [(tip - V((0, 0, 0.06 * sgn)), 0.016, 0.016), (tip + V((0.01, 0, 0.03 * sgn)), 0, 0)], sides=5, mat=M(o["tips"], glow=o.get("tips_glow", False)))
        if o.get("bands"):
            for t in (-0.5, -0.25, 0.25, 0.5):
                z = t * L / 2
                x = -depth * (1 - t * t) + rec * max(0, abs(t) - 0.7) ** 2 * 10
                vt(bm, [(z - 0.012, 0.024), (z + 0.012, 0.024)], M(o["bands"], glow=o.get("bands_glow", False)), sides=6, x=x)
        if o.get("feathers"):
            for t in (-0.6, 0.6):
                z = t * L / 2
                x = -depth * (1 - t * t)
                for k in range(3):
                    tube(bm, [((x, 0, z), 0.015, 0.004), ((x - 0.08 - k * 0.02, 0, z + (0.05 - k * 0.05) * (1 if t > 0 else -1)), 0, 0)], sides=4, mat=M(o["feathers"]))
        if o.get("wings"):
            for sgn in (1, -1):
                z = sgn * L * 0.22
                x = -depth * (1 - 0.44 ** 2)
                slab(bm, [(x, z), (x - 0.16, z + sgn * 0.1), (x - 0.12, z + sgn * 0.02), (x - 0.15, z - sgn * 0.02), (x - 0.04, z - sgn * 0.04)], 0.012, M(o["wings"]))
        if o.get("bolt"):
            tube(bm, [((-depth - 0.03, 0, 0.18), 0.012, 0.006), ((-depth - 0.09, 0, 0.1), 0.01, 0.006), ((-depth - 0.05, 0, 0.06), 0.01, 0.006), ((-depth - 0.12, 0, -0.04), 0, 0)],
                 sides=4, mat=M(o["bolt"], glow=True))
        if o.get("dragon"):
            for tip, sgn in ((tip_top, 1), (tip_bot, -1)):
                gem(bm, tip + V((0.0, 0, 0.01 * sgn)), 0.03, M(o["dragon"]), axis=(1, 0, 0.3 * sgn), sides=5)
                tube(bm, [(tip + V((-0.01, 0, 0)), 0.01, 0.01), (tip + V((-0.06, 0, 0.05 * sgn)), 0, 0)], sides=4, mat=M(o["dragon"]))
        if o.get("gem"):
            gem(bm, (-depth - 0.032, 0, 0.0), 0.022, M(o["gem"], glow=True), axis=(-1, 0, 0))
    return build


# ---------------------------------------------------------------- katalog (barvy čepelí podle GameData.cs)
def gd(r, g, b):
    return tohex((r, g, b))


STEEL_H = gd(*STEEL)
BOW_WOOD = (0.5, 0.32, 0.16)
WEAPONS = {
    # meče (2 políčka)
    "sword": ("sword", 2, dict(blade=STEEL_H)),
    "long_sword": ("sword", 2, dict(blade=STEEL_H, len=1.12, w=0.034, grip=0.3, guard_w=0.28, pommel_kind="spike", guard="8A8A90", pommel="8A8A90", wrap="3A2A4A")),
    "crescent_sword": ("sword", 2, dict(blade=gd(0.85, 0.85, 0.7), kind="curved", curve=0.16, w=0.038, guard_kind="disc", guard_w=0.1, wrap="1A1A22", pommel_kind="ring")),
    "bamboo_sword": ("sword", 2, dict(blade=gd(0.6, 0.8, 0.45), bamboo="4F7A30", guard="6A8A3A", pommel="6A8A3A", wrap="3A5A22", guard_w=0.2)),
    "broad_sword": ("sword", 2, dict(blade=gd(0.7, 0.75, 0.9), kind="broad", w=0.065, len=0.9, guard_w=0.3, guard="5A5A66", pommel="5A5A66", fuller="5A6A8A")),
    "silver_sword": ("sword", 2, dict(blade=gd(0.9, 0.92, 1.0), w=0.042, guard_kind="wings", guard_w=0.3, guard="D8DCE8", pommel="D8DCE8", gem="4AA8FF", wrap="1F2A5A")),
    "full_moon_sword": ("sword", 2, dict(blade=gd(1.0, 0.85, 0.4), kind="curved", curve=0.1, w=0.045, guard_kind="crescent", guard_w=0.26, guard="E0B84A", moon="FFE9A0", wrap="5A1A1A")),
    "battle_sword": ("sword", 2, dict(blade=gd(0.75, 0.8, 0.95), kind="serrated", w=0.05, len=1.0, guard_w=0.34, guard="3A3A44", pommel="3A3A44", pommel_kind="spike", fuller="3A3A44")),
    "justice_sword": ("sword", 2, dict(blade=gd(0.95, 0.9, 0.6), w=0.045, len=1.05, guard_kind="wings", guard_w=0.36, guard=GOLD, gem="FFF2B0", fuller="FFF8D8", fuller_glow=True, wrap="EEEEEE")),
    "dragon_sword": ("sword", 2, dict(blade=gd(1.0, 0.55, 0.35), kind="flame", w=0.05, len=1.05, guard_kind="horns", guard_w=0.34, guard="6A1A10", pommel="6A1A10", pommel_kind="dragon",
                                      gem="FF5A1A", fuller="FFB050", fuller_glow=True, wrap="2A0A08")),
    # v0.10 – Zapečetěný chrám: obsidiánové (Lv 52) a pečetní (Lv 63) zbraně, rudé runy
    "obsidian_sword": ("sword", 2, dict(blade=gd(0.35, 0.3, 0.4), kind="serrated", w=0.052, len=1.02, guard_kind="horns", guard_w=0.34, guard="1A1418", pommel="1A1418",
                                        pommel_kind="spike", fuller="FF3A2A", fuller_glow=True, wrap="2A0A10")),
    "seal_sword": ("sword", 2, dict(blade=gd(0.9, 0.88, 0.95), w=0.048, len=1.1, guard_kind="wings", guard_w=0.38, guard="6A1A2A", pommel="6A1A2A",
                                    gem="FF3A5A", fuller="FF4A3A", fuller_glow=True, wrap="1A0A10")),
    # vějíře (1 políčko)
    "fan": ("fan", 1, dict(membrane=gd(0.85, 0.3, 0.25), ribs=7)),
    "crane_fan": ("fan", 1, dict(membrane=gd(0.92, 0.92, 0.88), tips="1A1A1A", symbol="C81E1E", rib="1A1A1A")),
    "peacock_fan": ("fan", 1, dict(membrane=gd(0.2, 0.6, 0.55), eyes=("1E8A5A", "1E3A8A", "E0B84A"), rim="1E3A6A", spread=75)),
    "phoenix_fan": ("fan", 1, dict(membrane=gd(1.0, 0.5, 0.2), flames="FFC040", rim="8A1F10", rib="5A1A10", tassel="E0B84A")),
    "heaven_fan": ("fan", 1, dict(membrane=gd(0.6, 0.85, 1.0), cloud="FFFFFF", rim=GOLD, rim_glow=True, symbol="FFF2B0", symbol_glow=True, rib="E8E0C8", tassel="3A6ACA", ribs=11)),
    # zvonky (1 políčko)
    "copper_bell": ("bell", 1, dict(metal=gd(0.8, 0.5, 0.25), band="6A3A1A")),
    "silver_bell": ("bell", 1, dict(metal=gd(0.85, 0.88, 0.95), band="6A7A9A", ribbon="3A6ACA", knob="D8DCE8")),
    "jade_bell": ("bell", 1, dict(metal=gd(0.35, 0.8, 0.5), leaves="2A6A3A", ribbon="E0B84A", gem="AAFFCC")),
    "thunder_bell": ("bell", 1, dict(metal=gd(0.6, 0.65, 1.0), bolts="E8F0FF", band="2A2A6A", ribbon="FFE04A", size=1.05)),
    "dragon_bell": ("bell", 1, dict(metal=gd(1.0, 0.55, 0.35), horns="3A1A10", gem="FF5A1A", band="6A1A10", ribbon="2A0A08", size=1.1)),
    # dýky (1 políčko)
    "rune_fan": ("fan", 1, dict(membrane=gd(0.3, 0.12, 0.14), symbol="FF4A2A", symbol_glow=True, rim="1A1418", rib="1A1418", tassel="C83A2A", ribs=9)),
    "seal_bell": ("bell", 1, dict(metal=gd(0.55, 0.5, 0.6), horns="1A1418", gem="FF3A2A", band="6A1A2A", ribbon="2A0A10", size=1.15)),
    "dagger": ("dagger", 1, dict(blade=STEEL_H)),
    "amija": ("dagger", 1, dict(blade=gd(0.8, 0.75, 0.6), kind="curved", curve=0.1, guard_kind="disc", guard_w=0.07, wrap="5A3A22")),
    "cobra_dagger": ("dagger", 1, dict(blade=gd(0.45, 0.7, 0.4), kind="wavy", guard="2A4A22", pommel="2A4A22", wrap="1A2A14", gem="CCFF4A")),
    "nine_blade": ("dagger", 1, dict(blade=gd(0.7, 0.72, 0.8), kind="nine", guard="4A4A55", pommel="4A4A55")),
    "short_knife": ("dagger", 1, dict(blade=gd(0.85, 0.85, 0.9), kind="single", len=0.28, guard_w=0.06, guard="3A2416", pommel="3A2416", wrap="6A4A2A", pommel_kind="ring")),
    "wide_dagger": ("dagger", 1, dict(blade=gd(0.75, 0.8, 0.95), kind="leaf", w=0.04, guard_w=0.15, guard="5A5A66", pommel="5A5A66", fuller="4A5A7A")),
    "moon_dagger": ("dagger", 1, dict(blade=gd(0.95, 0.9, 0.6), kind="crescent", guard_kind="crescent", guard_w=0.14, guard=GOLD, gem="FFF2B0")),
    "shadow_dagger": ("dagger", 1, dict(blade=gd(0.4, 0.35, 0.55), kind="jagged", guard="1A1422", pommel="6A3AAA", wrap="0E0A14", fuller="A07AFF", fuller_glow=True)),
    "viper_dagger": ("dagger", 1, dict(blade=gd(0.3, 0.75, 0.45), kind="curved", curve=-0.06, fangs="EEEADC", guard="1A3A22", pommel="1A3A22", gem="5AFF8A", pommel_kind="spike")),
    "dragon_dagger": ("dagger", 1, dict(blade=gd(1.0, 0.55, 0.35), kind="wavy", w=0.04, guard_kind="horns", guard_w=0.16, guard="6A1A10", pommel="6A1A10", pommel_kind="dragon",
                                        gem="FF5A1A", fuller="FFB050", fuller_glow=True)),
    # luky (2 políčka)
    "obsidian_dagger": ("dagger", 1, dict(blade=gd(0.32, 0.28, 0.38), kind="jagged", guard="1A1418", pommel="6A1A2A", wrap="0E0A0C", fuller="FF3A2A", fuller_glow=True)),
    "seal_dagger": ("dagger", 1, dict(blade=gd(0.9, 0.88, 0.95), kind="leaf", w=0.042, guard_kind="horns", guard_w=0.16, guard="6A1A2A", pommel="6A1A2A", gem="FF3A5A")),
    "short_bow": ("bow", 2, dict(wood=gd(*BOW_WOOD), len=0.85)),
    "long_bow": ("bow", 2, dict(wood=gd(*[x * 0.9 for x in BOW_WOOD]), len=1.15, depth=0.13, grip="3A2A1A")),
    "composite_bow": ("bow", 2, dict(wood=gd(0.6, 0.45, 0.25), recurve=0.05, bands="2A1A10", tips="EEEADC")),
    "battle_bow": ("bow", 2, dict(wood=gd(0.45, 0.4, 0.35), recurve=0.04, tips="8A8A90", bands="5A5A66", grip="1A1A1A")),
    "horn_bow": ("bow", 2, dict(wood=gd(0.85, 0.8, 0.65), recurve=0.09, depth=0.18, tips="3A2A1A", grip="5A3A22", bands="5A3A22")),
    "crow_bow": ("bow", 2, dict(wood=gd(0.2, 0.2, 0.25), recurve=0.05, feathers="101014", grip="5A1A2A", gem="C83A5A")),
    "eagle_bow": ("bow", 2, dict(wood=gd(0.8, 0.65, 0.35), recurve=0.04, wings="F0E6D0", tips=GOLD, grip="5A3A22")),
    "storm_bow": ("bow", 2, dict(wood=gd(0.55, 0.6, 0.9), recurve=0.05, bolt="E8F0FF", tips="2A2A6A", bands="E8F0FF", bands_glow=True, grip="1F2A5A")),
    "heaven_bow": ("bow", 2, dict(wood=gd(0.7, 0.9, 1.0), recurve=0.06, tips="FFF2B0", tips_glow=True, bands=GOLD, gem="FFFFFF", grip="E8E0C8")),
    "dragon_bow": ("bow", 2, dict(wood=gd(1.0, 0.55, 0.35), recurve=0.08, depth=0.18, dragon="6A1A10", bands="2A0A08", gem="FF5A1A", grip="2A0A08", len=1.05)),
    "obsidian_bow": ("bow", 2, dict(wood=gd(0.28, 0.24, 0.3), recurve=0.07, tips="FF3A2A", tips_glow=True, bands="1A1418", grip="6A1A2A")),
    "seal_bow": ("bow", 2, dict(wood=gd(0.85, 0.82, 0.9), recurve=0.08, depth=0.18, bands="6A1A2A", gem="FF3A5A", grip="2A0A10", tips="C8A050", len=1.1)),
}
# v0.28.0 – legendární zbraně od kováře: 3 stupně téže zbraně (větší, víc zlata a svítících run)
LEGEND = {
    # Úsvit (válečník) – široká zlatobílá čepel se sluncem v záštitě
    "legend_sword_1": ("sword", 2, dict(blade="C9BFA6", kind="broad", w=0.052, len=0.98, guard_kind="crescent", guard_w=0.26, guard="8A6A30", pommel="8A6A30", wrap="5A1F14", gem="FFB040")),
    "legend_sword_2": ("sword", 2, dict(blade="E6D9B4", kind="broad", w=0.058, len=1.06, guard_kind="wings", guard_w=0.38, guard="C8963A", pommel="C8963A", wrap="7A1F14", gem="FFB040",
                                        fuller="FFC860", fuller_glow=True, pommel_kind="spike")),
    "legend_sword_3": ("sword", 2, dict(blade="FFF3CF", kind="broad", w=0.066, len=1.16, guard_kind="wings", guard_w=0.48, guard="F0C050", pommel="F0C050", wrap="9A2414", gem="FFE080",
                                        fuller="FFD060", fuller_glow=True, pommel_kind="dragon", moon="FFD060")),
    # Popelavá přísaha (cromer) – vlnitá tmavá čepel s fialovým žárem
    "legend_blade_1": ("sword", 2, dict(blade="4A4450", kind="flame", w=0.044, len=1.0, guard_kind="horns", guard_w=0.28, guard="2A2430", pommel="2A2430", wrap="1A1020", gem="A050FF")),
    "legend_blade_2": ("sword", 2, dict(blade="3E3548", kind="flame", w=0.05, len=1.08, guard_kind="horns", guard_w=0.36, guard="5A4A6A", pommel="5A4A6A", wrap="1A1020", gem="B060FF",
                                        fuller="A050FF", fuller_glow=True, pommel_kind="spike")),
    "legend_blade_3": ("sword", 2, dict(blade="2C2436", kind="flame", w=0.058, len=1.18, guard_kind="horns", guard_w=0.46, guard="C8A0F0", pommel="C8A0F0", wrap="2A1040", gem="E0A0FF",
                                        fuller="C070FF", fuller_glow=True, pommel_kind="dragon", moon="B060FF")),
    # Půlnoční ostny (ninja, dýky)
    "legend_dagger_1": ("dagger", 1, dict(blade="8FA3B5", kind="jagged", len=0.34, w=0.034, guard="2A3A48", pommel="2A3A48", wrap="10161C", gem="50E0C0")),
    "legend_dagger_2": ("dagger", 1, dict(blade="A8C4D0", kind="jagged", len=0.38, w=0.038, guard_kind="horns", guard_w=0.15, guard="3A6A70", pommel="3A6A70", wrap="10161C", gem="50E0C0",
                                          fuller="50E0C0", fuller_glow=True)),
    "legend_dagger_3": ("dagger", 1, dict(blade="D0F0F0", kind="jagged", len=0.43, w=0.043, guard_kind="crescent", guard_w=0.2, guard="70C8B8", pommel="70C8B8", wrap="0A2024", gem="A0FFE8",
                                          fuller="70FFE0", fuller_glow=True, fangs="E8FFF8", pommel_kind="spike")),
    # Šeptající luk (ninja, luk)
    "legend_bow_1": ("bow", 2, dict(wood="5A6A5A", recurve=0.05, depth=0.16, len=1.0, tips="A8B8A0", grip="1A2A20", gem="60E090")),
    "legend_bow_2": ("bow", 2, dict(wood="4A7A62", recurve=0.07, depth=0.18, len=1.06, tips="C8E0B0", grip="1A2A20", gem="60E090", bands="60E090", bands_glow=True)),
    "legend_bow_3": ("bow", 2, dict(wood="3A9A78", recurve=0.09, depth=0.2, len=1.14, tips="B0FFD0", tips_glow=True, grip="102A20", gem="B0FFD0", bands="80FFB8", bands_glow=True, wings="D8F0D0")),
    # Hlas bouře (šaman, vějíř)
    "legend_fan_1": ("fan", 1, dict(membrane="4A6A9A", rib="22283A", r=0.35, tips="22283A", symbol="A0D0FF", symbol_glow=True, tassel="A0D0FF")),
    "legend_fan_2": ("fan", 1, dict(membrane="3A62B0", rib="1A2038", r=0.38, ribs=11, rim="80C0FF", rim_glow=True, symbol="C0E0FF", symbol_glow=True, cloud="C8D8F0", tassel="80C0FF")),
    "legend_fan_3": ("fan", 1, dict(membrane="2E50C8", rib="F0D080", r=0.41, ribs=11, spread=78, rim="A0E0FF", rim_glow=True, flames="80D0FF", symbol="FFFFFF", symbol_glow=True, cloud="E8F4FF", tassel="F0D080")),
}
WEAPONS.update(LEGEND)
# v0.29.0 – Les šepotů (Lv 70): živé dřevo, mech a jantar, šepot duší svítí tyrkysově
WEAPONS.update({
    "whisper_sword": ("sword", 2, dict(blade=gd(0.72, 0.86, 0.8), kind="flame", w=0.052, len=1.12, guard_kind="horns", guard_w=0.42, guard="5A4028", pommel="5A4028", pommel_kind="spike",
                                       gem="FFC24A", fuller="7CFFD8", fuller_glow=True, wrap="3A5A2A")),
    "whisper_fan": ("fan", 1, dict(membrane=gd(0.3, 0.52, 0.32), rib="5A4028", r=0.37, ribs=11, rim="7CFFD8", rim_glow=True, eyes=("8FC47A", "2E5E4C", "FFC24A"), tassel="FFC24A", spread=76)),
    "whisper_dagger": ("dagger", 1, dict(blade=gd(0.72, 0.86, 0.8), kind="leaf", w=0.044, len=0.38, guard_kind="horns", guard_w=0.17, guard="5A4028", pommel="FFC24A", wrap="3A5A2A", fuller="7CFFD8", fuller_glow=True)),
    "whisper_bow": ("bow", 2, dict(wood=gd(0.42, 0.3, 0.18), recurve=0.09, depth=0.19, len=1.12, tips="7CFFD8", tips_glow=True, bands="6E8F3C", grip="3A5A2A", gem="FFC24A", feathers="6E8F3C")),
})
BUILDERS = {"sword": sword, "dagger": dagger, "fan": fan, "bell": bell, "bow": bow}


# ---------------------------------------------------------------- scéna, export, ikona
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MAT_ORDER.clear()


def make_object(name, build):
    bm = bmesh.new()
    build(bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bm.faces.ensure_lookup_table()
    idx = [f.material_index for f in bm.faces]
    me = bpy.data.meshes.new(name)
    for m in build_materials():
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("material_index", idx)
    for p in me.polygons:
        p.use_smooth = False
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(ob, path):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE", add_leaf_bones=False)


def render_icon(ob, cells, path, rot=(8, 0, -22), ortho=None):
    """ortho = pevná velikost záběru (předmět stojí dole) – varianty jedné věci pak mají na ikoně různou velikost."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = 128
    sc.render.resolution_y = 128 * cells
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.55, 0.6, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-35))
    sc.collection.objects.link(sun)
    # mírné natočení, ať je vidět i tloušťka
    ob.rotation_euler = tuple(math.radians(a) for a in rot)
    bpy.context.view_layer.update()
    pts = [ob.matrix_world @ V(c) for c in ob.bound_box]
    xs, zs = [p.x for p in pts], [p.z for p in pts]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    wx, wz = max(xs) - min(xs), max(zs) - min(zs)
    aspect = 1.0 / cells  # šířka / výška
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(wz, wx / aspect) * 1.1
    if ortho:
        cam.data.ortho_scale = ortho
        cz = min(zs) + ortho * cells * 0.5 - ortho * 0.06
    cam.location = (cx, -5, cz)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def sheet(ids):
    """Všechny ikony na jeden obrázek (náhled pro kontrolu)."""
    W = 128
    cols = 10
    rows = math.ceil(len(ids) / cols)
    H = rows * 256
    img = bpy.data.images.new("sheet", W * cols, H, alpha=True)
    buf = [0.18, 0.16, 0.14, 1.0] * (W * cols * H)
    for i, mid in enumerate(ids):
        src = bpy.data.images.load(os.path.join(OUT_ICON, mid + ".png"))
        sw, sh = src.size
        px = list(src.pixels)
        ox, oy = (i % cols) * W, H - (i // cols + 1) * 256 + (256 - sh)
        for y in range(sh):
            for x in range(sw):
                s = (y * sw + x) * 4
                a = px[s + 3]
                d = ((oy + y) * W * cols + ox + x) * 4
                for k in range(3):
                    buf[d + k] = buf[d + k] * (1 - a) + px[s + k] * a
    img.pixels = buf
    img.filepath_raw = os.path.join(OUT_PREV, "fuanoh_weapons.png")
    img.file_format = "PNG"
    img.save()


def main():
    os.makedirs(OUT_FBX, exist_ok=True)
    os.makedirs(OUT_ICON, exist_ok=True)
    os.makedirs(OUT_PREV, exist_ok=True)
    ids = ONLY.split(",") if ONLY else list(WEAPONS)
    for mid in ids:
        kind, cells, o = WEAPONS[mid]
        clear()
        ob = make_object("Weapon", BUILDERS[kind](o))
        export(ob, os.path.join(OUT_FBX, mid + ".fbx"))
        # dýky mají 1 políčko – ikona šikmo přes čtverec
        render_icon(ob, cells, os.path.join(OUT_ICON, mid + ".png"), rot=(8, -42, -18) if kind == "dagger" else (8, 0, -22))
        print("[Fuanoh] weapon", mid, "verts=%d" % len(ob.data.vertices), "mats=%d" % len(MAT_ORDER))
    if SHEET:
        clear()
        sheet(list(WEAPONS))
        print("[Fuanoh] sheet")


if __name__ == "__main__":
    main()
