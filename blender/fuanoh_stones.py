"""Kameny Fuanoh – procedurální low-poly modely (Blender 5.3), remaster v0.21.1.

Spuštění (Blender na pozadí, neruší otevřené okno Blenderu):
    blender -b -P Tools/blender/fuanoh_stones.py -- [--render] [--only id,id] [--out složka] [--prev soubor.png]

Každý kámen = jeden FBX v Unity/My project/Assets/_Project/Resources/Models/Stones/<id>.fbx
Náhled (--render) = Tools/blender/previews/fuanoh_stones.png (všechny kameny v jedné řadě).

Objekty v FBX:
    Stone       – kámen + podstavec, materiály (Unity je mapuje podle začátku jména):
                  Rock (barva kamene), Dark (tmavší kámen, rýhy run), Light (osekané hrany),
                  Glow (záře), Base (podstavec a suť), Metal, Wood, Bone
    Float_N     – plovoucí úlomky (Unity je nechává kroužit kolem kamene)
    Float_ring  – prstenec run kolem kamene (střed v ose, točí se na místě)
    Float_cap   – vznášející se vrchol (střed v ose)
Rozměry: výška ~4,5 m, 1 jednotka = 1 m, osa Y nahoru (pro Unity).
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--render" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else None
OUT_FBX = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else os.path.join(ROOT, "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Stones")
OUT_PREV = ARGS[ARGS.index("--prev") + 1] if "--prev" in ARGS else os.path.join(HERE, "previews", "fuanoh_stones.png")

STONES = {
    "metin_sorrow":    ((0.35, 0.35, 0.40), (0.35, 0.70, 1.00)),
    "metin_combat":    ((0.30, 0.32, 0.45), (1.00, 0.28, 0.08)),
    "metin_battle":    ((0.45, 0.28, 0.25), (0.45, 0.90, 1.00)),
    "metin_greed":     ((0.40, 0.38, 0.20), (1.00, 0.78, 0.15)),
    "metin_black":     ((0.12, 0.12, 0.14), (1.00, 0.42, 0.08)),
    "metin_darkness":  ((0.16, 0.10, 0.22), (0.72, 0.35, 1.00)),
    "metin_jealousy":  ((0.12, 0.25, 0.14), (0.40, 1.00, 0.30)),
    "metin_war":       ((0.30, 0.22, 0.16), (1.00, 0.55, 0.15)),
    "metin_blood":     ((0.32, 0.08, 0.08), (1.00, 0.12, 0.10)),
    "metin_ruin":      ((0.22, 0.24, 0.20), (0.70, 1.00, 0.20)),
    "metin_curse":     ((0.16, 0.08, 0.20), (0.85, 0.30, 1.00)),
    "metin_ash":       ((0.30, 0.18, 0.12), (1.00, 0.45, 0.10)),  # Spáleniště – lávová kůra, rozpukaná koruna
    "metin_temple":    ((0.35, 0.05, 0.08), (1.00, 0.62, 0.22)),  # Chrámu – vytesaný obelisk se zlatem a prstencem run
    "metin_whisper":   ((0.24, 0.30, 0.22), (0.45, 1.00, 0.80)),  # v0.29.0 Šepotu – prorostlý kořeny, tyrkysové runy
    "metin_roots":     ((0.26, 0.19, 0.13), (1.00, 0.72, 0.25)),  # v0.29.0 Kořenů – jantar ve zkamenělém dřevě
}

ROCK, DARK, LIGHT, GLOW, BASE, METAL, WOOD, BONE = range(8)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(c):
    return tuple(max(0.0, x) ** 2.2 for x in c)


CURRENT_MATS = []


def material(name, color, emit=0.0, metal=0.0, rough=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*color, 1)
    return m


def make_mats(sid, suffix=""):
    rock_c, glow_c = STONES[sid]
    dark = tuple(x * 0.5 for x in rock_c)
    light = tuple(min(1.0, x * 1.35 + 0.07) for x in rock_c)
    global CURRENT_MATS
    CURRENT_MATS = [
        material("Rock" + suffix, lin(rock_c)),
        material("Dark" + suffix, lin(dark)),
        material("Light" + suffix, lin(light)),
        material("Glow" + suffix, lin(glow_c), emit=4.0),
        material("Base" + suffix, lin((0.36, 0.34, 0.31))),
        material("Metal" + suffix, lin((0.42, 0.34, 0.24)), metal=0.7, rough=0.45),
        material("Wood" + suffix, lin((0.34, 0.23, 0.14))),
        material("Bone" + suffix, lin((0.84, 0.79, 0.66)), rough=0.6),
    ]


# ---------------------------------------------------------------- tvary
def column(bm, rng, sides, height, radius, taper=0.7, twist=0.0, jitter=0.12, rings=6,
           tip=0.6, lean=(0.0, 0.0), offset=(0.0, 0.0, 0.0), squash=(1.0, 1.0), bulge=0.0, flat_top=False,
           mat=ROCK, rot=0.0):
    ox, oy, oz = offset
    ring_verts = []
    for i in range(rings + 1):
        t = i / rings
        h = t * height
        r = radius * (1 - (1 - taper) * t) * (1 + bulge * math.sin(t * math.pi))
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + twist * t + rot + rng.uniform(-0.1, 0.1)
            rr = r * (1 + rng.uniform(-jitter, jitter))
            x = math.cos(a) * rr * squash[0] + lean[0] * t * t * height
            y = math.sin(a) * rr * squash[1] + lean[1] * t * t * height
            ring.append(bm.verts.new((x + ox, y + oy, h + oz + rng.uniform(-0.04, 0.04) * height * (0 < i < rings))))
        ring_verts.append(ring)
    side_faces = []
    for i in range(rings):
        row = []
        for k in range(sides):
            a, b = ring_verts[i][k], ring_verts[i][(k + 1) % sides]
            c, d = ring_verts[i + 1][(k + 1) % sides], ring_verts[i + 1][k]
            f = bm.faces.new((a, b, c, d))
            f.material_index = mat
            row.append(f)
        side_faces.append(row)
    top = ring_verts[-1]
    if flat_top:
        top_faces = [bm.faces.new(top)]
    else:
        cx = sum(v.co.x for v in top) / sides + rng.uniform(-0.06, 0.06) * radius
        cy = sum(v.co.y for v in top) / sides + rng.uniform(-0.06, 0.06) * radius
        apex = bm.verts.new((cx + lean[0] * tip, cy + lean[1] * tip, height + oz + tip))
        top_faces = [bm.faces.new((top[k], top[(k + 1) % sides], apex)) for k in range(sides)]
    for f in top_faces:
        f.material_index = mat
    bm.faces.new(list(reversed(ring_verts[0]))).material_index = mat
    return ring_verts, side_faces, top_faces


def bevel_vertical(bm, rings, offset=0.05):
    """Osekané svislé hrany (plošky v materiálu Light) – krystalický vzhled."""
    edges = set()
    for i in range(len(rings) - 1):
        for k in range(len(rings[i])):
            v1, v2 = rings[i][k], rings[i + 1][k]
            if v1.is_valid and v2.is_valid:
                e = bm.edges.get((v1, v2))
                if e:
                    edges.add(e)
    if not edges:
        return
    try:
        bmesh.ops.bevel(bm, geom=list(edges), offset=offset, offset_type='OFFSET', segments=1,
                        affect='EDGES', clamp_overlap=True, material=LIGHT, profile=0.5)
    except Exception as ex:
        print("[Fuanoh] bevel failed:", ex)


def prism(bm, corners, n, th, mat):
    """Tenký hranol z rovinného čtyř/více-úhelníku (runy, pukliny) – uzavřený, ať jdou přepočítat normály."""
    bot = [bm.verts.new(c) for c in corners]
    top = [bm.verts.new(c + n * th) for c in corners]
    m = len(corners)
    faces = [bm.faces.new(top), bm.faces.new(list(reversed(bot)))]
    for k in range(m):
        faces.append(bm.faces.new((bot[k], bot[(k + 1) % m], top[(k + 1) % m], top[k])))
    for f in faces:
        f.material_index = mat
    return faces


def stroke(bm, p0, p1, n, w, off, th, mat):
    d = p1 - p0
    if d.length < 1e-5:
        return
    d.normalize()
    side = n.cross(d).normalized() * (w * 0.5)
    e = d * (w * 0.5)
    base = n * off
    prism(bm, [p0 - e - side + base, p0 - e + side + base, p1 + e + side + base, p1 + e - side + base], n, th, mat)


GLYPHS = [
    [((0, -.5), (0, .5)), ((0, .5), (.34, .24)), ((0, .12), (.34, -.12))],
    [((0, -.5), (0, .5)), ((0, .5), (-.32, .18)), ((0, .5), (.32, .18))],
    [((-.3, -.45), (.3, .45)), ((.3, -.45), (-.3, .45)), ((-.3, 0), (.3, 0))],
    [((0, .48), (.3, 0)), ((.3, 0), (0, -.48)), ((0, -.48), (-.3, 0)), ((-.3, 0), (0, .48))],
    [((-.1, -.5), (-.1, .5)), ((-.1, .5), (.28, .28)), ((.28, .28), (-.1, .04))],
    [((0, -.5), (0, .18)), ((-.32, .5), (-.32, .18)), ((.32, .5), (.32, .18)), ((-.32, .18), (.32, .18))],
    [((-.3, -.5), (-.3, .5)), ((.3, -.5), (.3, .5)), ((-.3, .3), (.3, -.3))],
    [((0, -.5), (0, .5)), ((-.3, -.22), (.3, .22)), ((-.3, .22), (.3, -.22))],
    [((-.28, -.5), (0, .5)), ((0, .5), (.28, -.5)), ((-.16, -.08), (.16, -.08))],
]


def face_frame(f):
    c = f.calc_center_median()
    n = f.normal.copy()
    up = Vector((0, 0, 1))
    t = up - n * up.dot(n)
    if t.length < 1e-3:
        t = Vector((1, 0, 0)) - n * n.x
    t.normalize()
    s = t.cross(n).normalized()
    xs = [(v.co - c).dot(s) for v in f.verts]
    ys = [(v.co - c).dot(t) for v in f.verts]
    dev = max(abs((v.co - c).dot(n)) for v in f.verts)
    return c, n, s, t, max(xs) - min(xs), max(ys) - min(ys), dev


def glyph_at(bm, rng, c, n, s, t, size, gi=None, w=None, off=0.02):
    g = GLYPHS[gi if gi is not None else rng.randrange(len(GLYPHS))]
    w = w or max(0.045, size * 0.13)
    flip = -1 if rng.random() < 0.5 else 1
    for (x0, y0), (x1, y1) in g:
        p0 = c + s * (x0 * flip * size) + t * (y0 * size)
        p1 = c + s * (x1 * flip * size) + t * (y1 * size)
        stroke(bm, p0, p1, n, w * 1.9, off * 0.5, 0.006, DARK)    # vytesaná rýha
        stroke(bm, p0, p1, n, w, off, 0.012, GLOW)                # světlo v rýze


def glyphs(bm, rng, faces, fill=0.72, off=0.02, lift=1.1):
    bm.normal_update()
    for f in [f for f in faces if f.is_valid]:
        c, n, s, t, fw, fh, dev = face_frame(f)
        size = min(fw * fill, fh * 0.8)
        if size > 0.12:
            glyph_at(bm, rng, c, n, s, t, size, off=off + dev * lift)


def glow_slit(bm, rng, faces, width=0.2, zig=0.22):
    """Klikatá svítící puklina přes stěny pod sebou (každá stěna a,b dole, c,d nahoře)."""
    cache = {}

    def frac(v1, v2):
        key = frozenset((v1, v2))
        if key not in cache:
            cache[key] = 0.5 + rng.uniform(-zig, zig)
        return cache[key] if v1 == min((v1, v2), key=lambda v: v.index) else 1 - cache[key]

    bm.verts.index_update()
    for f in [f for f in faces if f.is_valid and len(f.verts) == 4]:
        a, b, c, d = f.verts
        fb, ft = frac(a, b), frac(d, c)
        hw = width * 0.5
        a2 = bm.verts.new(a.co.lerp(b.co, max(0.05, fb - hw)))
        b2 = bm.verts.new(a.co.lerp(b.co, min(0.95, fb + hw)))
        d2 = bm.verts.new(d.co.lerp(c.co, max(0.05, ft - hw)))
        c2 = bm.verts.new(d.co.lerp(c.co, min(0.95, ft + hw)))
        mat = f.material_index
        bm.faces.remove(f)
        bm.faces.new((a, a2, d2, d)).material_index = mat
        bm.faces.new((b2, b, c, c2)).material_index = mat
        bm.faces.new((a2, b2, c2, d2)).material_index = GLOW
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)


def inset_glow(bm, faces, shrink=0.45, depth=-0.05, rim=DARK):
    """Žhavé místo: zapuštěná ploška se září a tmavým lemem (uhlíky, jádro)."""
    bm.normal_update()
    for f in [f for f in faces if f.is_valid]:
        c = f.calc_center_median()
        n = f.normal.copy()
        outer = list(f.verts)
        inner = [bm.verts.new(v.co.lerp(c, shrink) + n * depth) for v in outer]
        bm.faces.remove(f)
        m = len(outer)
        for k in range(m):
            bm.faces.new((outer[k], outer[(k + 1) % m], inner[(k + 1) % m], inner[k])).material_index = rim
        bm.faces.new(inner).material_index = GLOW


def pedestal(bm, rng, radius=1.7, n=7, h=0.2, gap=0.1):
    """Rozlámané kamenné desky kolem paty; spárami prosvítá záře z disku pod nimi."""
    for i in range(n):
        a0 = 2 * math.pi * i / n + gap * 0.5 + rng.uniform(-0.04, 0.04)
        a1 = 2 * math.pi * (i + 1) / n - gap * 0.5 + rng.uniform(-0.04, 0.04)
        pts = [Vector((math.cos((a0 + a1) / 2) * 0.35, math.sin((a0 + a1) / 2) * 0.35, 0))]
        for j in range(4):
            a = a0 + (a1 - a0) * j / 3
            r = radius * rng.uniform(0.86, 1.04)
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0)))
        # zúžit spáru k okraji: posunout body o kousek ke středu výseče
        top_h = h * rng.uniform(0.7, 1.15)
        tilt = Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0))
        bot = [bm.verts.new(p) for p in pts]
        top = [bm.verts.new(p + Vector((0, 0, top_h + tilt.dot(p)))) for p in pts]
        m = len(pts)
        fs = [bm.faces.new(list(reversed(top))), bm.faces.new(bot)]
        for k in range(m):
            fs.append(bm.faces.new((bot[k], bot[(k + 1) % m], top[(k + 1) % m], top[k])))
        for f in fs:
            f.material_index = BASE
    # zářící disk pod deskami (vidět jen ve spárách)
    ring = [bm.verts.new((math.cos(2 * math.pi * k / 14) * radius * 0.9, math.sin(2 * math.pi * k / 14) * radius * 0.9, 0.0))
            for k in range(14)]
    top = [bm.verts.new(v.co + Vector((0, 0, h * 0.45))) for v in ring]
    fs = [bm.faces.new(top), bm.faces.new(list(reversed(ring)))]
    for k in range(14):
        fs.append(bm.faces.new((ring[k], ring[(k + 1) % 14], top[(k + 1) % 14], top[k])))
    for f in fs:
        f.material_index = GLOW


def fissures(bm, rng, count=3, r0=1.5, r1=2.4, w=0.08):
    """Svítící pukliny v zemi vybíhající od podstavce."""
    up = Vector((0, 0, 1))
    for i in range(count):
        a = 2 * math.pi * i / count + rng.uniform(-0.4, 0.4)
        segs = 4
        pts = []
        for j in range(segs + 1):
            r = r0 + (r1 - r0) * j / segs * rng.uniform(0.85, 1.1)
            aa = a + rng.uniform(-0.06, 0.06)
            pts.append(Vector((math.cos(aa) * r, math.sin(aa) * r, 0.0)))
        for j in range(segs):
            ww = w * (1 - j / (segs + 1))
            stroke(bm, pts[j], pts[j + 1], up, ww * 2.4, 0.0, 0.012, DARK)
            stroke(bm, pts[j], pts[j + 1], up, ww, 0.004, 0.014, GLOW)


def rubble(bm, rng, count=7, radius=2.0, size=0.26):
    for i in range(count):
        a = 2 * math.pi * i / count + rng.uniform(-0.3, 0.3)
        r = radius * rng.uniform(0.9, 1.25)
        s = size * rng.uniform(0.6, 1.3)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s,
                                         matrix=Matrix.Translation((math.cos(a) * r, math.sin(a) * r, s * 0.25)))
        for v in res["verts"]:
            v.co.x += rng.uniform(-0.2, 0.2) * s
            v.co.y += rng.uniform(-0.2, 0.2) * s
            v.co.z = max(0.0, (v.co.z - s * 0.25) * rng.uniform(0.45, 0.7) + s * 0.25)
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = BASE


def tusk(bm, rng, base, out_dir, length=1.8, radius=0.22, curl=0.6, segs=5, mat=BONE, tip_mat=GLOW):
    """Zahnutý kel/tesák z prstenců (zužuje se, stáčí ven a nahoru)."""
    rings = []
    d = Vector((out_dir[0], out_dir[1], 0)).normalized()
    side = Vector((0, 0, 1)).cross(d).normalized()
    pos = base.copy()
    for i in range(segs + 1):
        t = i / segs
        ang = t * curl
        fwd = (d * math.sin(ang * 1.2 + 0.25) + Vector((0, 0, math.cos(ang * 1.2 + 0.25)))).normalized()
        if i > 0:
            pos = pos + fwd * (length / segs)
        r = radius * (1 - t * 0.85)
        n1 = fwd.cross(side).normalized()
        ring = [bm.verts.new(pos + (side * math.cos(2 * math.pi * k / 5) + n1 * math.sin(2 * math.pi * k / 5)) * r) for k in range(5)]
        rings.append(ring)
    for i in range(segs):
        for k in range(5):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % 5], rings[i + 1][(k + 1) % 5], rings[i + 1][k]))
            f.material_index = mat if i < segs - 1 else tip_mat
    tip = bm.verts.new(pos + fwd * (length / segs * 0.6))
    for k in range(5):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % 5], tip)).material_index = tip_mat
    bm.faces.new(list(reversed(rings[0]))).material_index = mat


def band(bm, rng, rings, i, th=0.06, height=0.22, mat=METAL, studs=True):
    """Kovová obruč kolem prstence kamene i (sleduje jeho tvar)."""
    ring = rings[i]
    n = len(ring)
    cx = sum(v.co.x for v in ring) / n
    cy = sum(v.co.y for v in ring) / n
    lo, hi = [], []
    for v in ring:
        d = Vector((v.co.x - cx, v.co.y - cy, 0))
        o = d.normalized() * (d.length + th)
        lo.append(bm.verts.new((cx + o.x, cy + o.y, v.co.z - height / 2)))
        hi.append(bm.verts.new((cx + o.x, cy + o.y, v.co.z + height / 2)))
    lo_i = [bm.verts.new((cx + (v.co.x - cx) * 0.9, cy + (v.co.y - cy) * 0.9, v.co.z - height / 2)) for v in ring]
    hi_i = [bm.verts.new((cx + (v.co.x - cx) * 0.9, cy + (v.co.y - cy) * 0.9, v.co.z + height / 2)) for v in ring]
    for k in range(n):
        k2 = (k + 1) % n
        for quad in ((lo[k], lo[k2], hi[k2], hi[k]), (hi[k], hi[k2], hi_i[k2], hi_i[k]),
                     (lo_i[k], lo_i[k2], lo[k2], lo[k]), (hi_i[k], hi_i[k2], lo_i[k2], lo_i[k])):
            bm.faces.new(quad).material_index = mat
        if studs:
            p = (lo[k].co + hi[k].co) / 2
            d = Vector((p.x - cx, p.y - cy, 0)).normalized()
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.06, matrix=Matrix.Translation(p + d * 0.02))
            for f in {f for v in res["verts"] for f in v.link_faces}:
                f.material_index = mat


def chain(bm, rng, rings, i, links=16, th=0.035, size=0.2, sag=0.15, mat=METAL):
    """Řetěz ovinutý kolem kamene ve výšce prstence i (střídavě natočené články, mírně prověšený)."""
    ring = rings[i]
    n = len(ring)
    cx = sum(v.co.x for v in ring) / n
    cy = sum(v.co.y for v in ring) / n
    z0 = sum(v.co.z for v in ring) / n
    rad = max(Vector((v.co.x - cx, v.co.y - cy, 0)).length for v in ring) + 0.08
    for L in range(links):
        a = 2 * math.pi * L / links
        p = Vector((cx + math.cos(a) * rad, cy + math.sin(a) * rad, z0 - sag * (0.5 + 0.5 * math.sin(a * 2 + 1))))
        tang = Vector((-math.sin(a), math.cos(a), 0))
        outw = Vector((math.cos(a), math.sin(a), 0))
        ax2 = outw if L % 2 == 0 else Vector((0, 0, 1))
        # článek = osmiúhelníkový prstenec (tečna × ax2), průřez 4
        segs = 8
        cs = []
        for s_ in range(segs):
            u = 2 * math.pi * s_ / segs
            centre = p + tang * math.cos(u) * size * 0.55 + ax2 * math.sin(u) * size * 0.3
            radial = (tang * math.cos(u) * 0.55 + ax2 * math.sin(u) * 0.3).normalized()
            other = tang.cross(ax2).normalized()
            cs.append([bm.verts.new(centre + (radial * math.cos(2 * math.pi * q / 4) + other * math.sin(2 * math.pi * q / 4)) * th) for q in range(4)])
        for s_ in range(segs):
            for q in range(4):
                bm.faces.new((cs[s_][q], cs[s_][(q + 1) % 4], cs[(s_ + 1) % segs][(q + 1) % 4], cs[(s_ + 1) % segs][q])).material_index = mat


# ---------------------------------------------------------------- plovoucí části
def finish(bm, name):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    for m in CURRENT_MATS:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shard(rng, name, length=0.75, radius=0.17):
    """Plovoucí krystal: šestiboký dvojjehlan se zářícím pásem uprostřed."""
    bm = bmesh.new()
    sides = 6
    lo = [bm.verts.new((math.cos(2 * math.pi * k / sides) * radius * rng.uniform(0.85, 1.15),
                        math.sin(2 * math.pi * k / sides) * radius * rng.uniform(0.85, 1.15), -length * 0.05)) for k in range(sides)]
    hi = [bm.verts.new((v.co.x * 0.92, v.co.y * 0.92, length * 0.12)) for v in lo]
    top = bm.verts.new((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), length * 0.62))
    bot = bm.verts.new((0, 0, -length * 0.38))
    for k in range(sides):
        k2 = (k + 1) % sides
        bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = GLOW
        bm.faces.new((hi[k], hi[k2], top)).material_index = ROCK if k % 2 else LIGHT
        bm.faces.new((lo[k2], lo[k], bot)).material_index = DARK if k % 2 else ROCK
    return finish(bm, name)


def rune_ring(rng, name, radius=1.6, count=8):
    """Prstenec vznášejících se runových destiček (jeden objekt, točí se kolem osy kamene)."""
    bm = bmesh.new()
    for i in range(count):
        a = 2 * math.pi * i / count
        out = Vector((math.cos(a), math.sin(a), 0))
        tang = Vector((-math.sin(a), math.cos(a), 0))
        up = Vector((0, 0, 1))
        c = out * radius + up * (0.12 * math.sin(i * 1.7))
        w, h, th = 0.3, 0.42, 0.06
        corners = [c - tang * w / 2 - up * h / 2, c + tang * w / 2 - up * h / 2, c + tang * w / 2 + up * h / 2, c - tang * w / 2 + up * h / 2]
        # tilt: destička mírně nakloněná ke kameni
        fs = prism(bm, [p - out * th / 2 for p in corners], out, th, LIGHT)
        for f in fs[2:]:
            f.material_index = DARK
        glyph_at(bm, rng, c + out * th / 2, out, tang, up, h * 0.62, w=0.045, off=0.004)
        glyph_at(bm, rng, c - out * th / 2, -out, -tang, up, h * 0.62, w=0.045, off=0.004)
    return finish(bm, name)


def cap(rng, name, radius=0.42, height=1.1):
    """Vznášející se vrchol – obrácený krystal nad kamenem."""
    bm = bmesh.new()
    rings, sf, tp = column(bm, rng, 6, height * 0.35, radius, taper=1.0, jitter=0.04, rings=1, tip=height * 0.65)
    bot = bm.verts.new((0, 0, -height * 0.45))
    for k in range(6):
        bm.faces.new((rings[0][(k + 1) % 6], rings[0][k], bot)).material_index = GLOW if k % 2 == 0 else DARK
    # odstranit dno sloupce (nahradily ho stěny ke spodnímu hrotu)
    for f in list(bm.faces):
        if len(f.verts) == 6:
            bm.faces.remove(f)
    glyphs(bm, rng, sf[0][::2], fill=0.55, off=0.012)
    return finish(bm, name)


# ---------------------------------------------------------------- jednotlivé kameny
def build(sid, rng):
    bm = bmesh.new()
    floats, centred = [], []
    Z = 0.08  # pata kamene zapuštěná do podstavce
    if sid == "metin_sorrow":
        # Ozvěny: štíhlý šestiboký obelisk, dva pásy run, vrchol se vznáší, kolem prstenec run
        rings, sf, top = column(bm, rng, 6, 3.4, 0.85, taper=0.72, jitter=0.05, rings=6, tip=0.0, flat_top=True, offset=(0, 0, Z))
        glyphs(bm, rng, sf[1] + sf[4][1::2])
        inset_glow(bm, top, shrink=0.55, depth=-0.06)
        bevel_vertical(bm, rings, 0.07)
        centred.append((cap(rng, "Float_cap", radius=0.5, height=1.2), (0, 0, Z + 3.4 + 0.95)))
        centred.append((rune_ring(rng, "Float_ring", radius=1.7, count=8), (0, 0, 2.5)))
    elif sid == "metin_combat":
        # Hněv: rozeklaný nakloněný blok, klikaté rudé pukliny, ulomený kus vedle, pukliny v zemi
        rings, sf, top = column(bm, rng, 5, 3.5, 1.0, taper=0.55, jitter=0.2, rings=6, tip=1.0, lean=(0.06, 0.02), offset=(0, 0, Z))
        glow_slit(bm, rng, [sf[i][0] for i in range(0, 6)], width=0.14)
        glow_slit(bm, rng, [sf[i][3] for i in range(1, 5)], width=0.18)
        glyphs(bm, rng, [sf[1][1], sf[1][2], sf[3][1], sf[2][4], sf[4][2]])
        bevel_vertical(bm, rings, 0.06)
        r2, sf2, _ = column(bm, rng, 4, 1.5, 0.42, taper=0.45, jitter=0.25, rings=2, tip=0.45, lean=(-0.35, 0.15), offset=(-0.85, 0.55, 0.05))
        glow_slit(bm, rng, [sf2[0][1], sf2[1][1]], width=0.2)
        bevel_vertical(bm, r2, 0.04)
        fissures(bm, rng, 5)
    elif sid == "metin_battle":
        # Bouře: zkroucená čtyřboká věž, runy ve spirále, rozštěpený vrchol, kolem krystaly
        rings, sf, top = column(bm, rng, 4, 3.5, 0.95, taper=0.45, twist=math.pi * 0.6, jitter=0.05, rings=8, tip=0.9, offset=(0, 0, Z))
        for f in top[::2]:
            f.material_index = GLOW
        glyphs(bm, rng, [sf[i][i % 4] for i in range(0, 8)] + [sf[i][(i + 2) % 4] for i in range(1, 8, 2)], fill=0.75)
        glow_slit(bm, rng, [sf[i][(i + 1) % 4] for i in range(0, 8, 2)], width=0.1, zig=0.3)
        bevel_vertical(bm, rings, 0.06)
        for i in range(4):
            floats.append(shard(rng, "Float_%d" % i, length=0.85, radius=0.19))
    elif sid == "metin_greed":
        # Hlad: vyboulený kámen se zlatou obručí a tesáky z kosti kolem paty
        rings, sf, top = column(bm, rng, 6, 3.0, 1.0, taper=0.6, jitter=0.1, rings=5, tip=0.8, bulge=0.14, offset=(0, 0, Z))
        glyphs(bm, rng, sf[1] + sf[3][1::2])
        band(bm, rng, rings, 4, th=0.05, height=0.2)
        bevel_vertical(bm, rings, 0.07)
        for i in range(6):
            a = 2 * math.pi * i / 6 + 0.3
            d = (math.cos(a), math.sin(a))
            tusk(bm, rng, Vector((d[0] * 1.05, d[1] * 1.05, 0.12)), d, length=1.7 + 0.25 * (i % 2), radius=0.2, curl=0.9)
        fissures(bm, rng, 3)
    elif sid == "metin_black":
        # Popel: ohořelý blok s plochým vrškem, žhavé uhlíky a kráter na vrcholu, ze kterého sálá
        rings, sf, top = column(bm, rng, 7, 3.3, 1.05, taper=0.8, jitter=0.1, rings=6, flat_top=True, offset=(0, 0, Z))
        for row in sf:
            for f in row:
                if rng.random() < 0.3:
                    f.material_index = DARK
        embers = [f for row in sf[1:6] for f in row if rng.random() < 0.22]
        inset_glow(bm, embers, shrink=0.62, depth=-0.05)
        inset_glow(bm, top, shrink=0.32, depth=-0.25)
        bevel_vertical(bm, rings, 0.05)
        r2, _, tp2 = column(bm, rng, 5, 1.1, 0.5, taper=0.7, jitter=0.2, rings=2, flat_top=True, offset=(1.0, -0.7, 0.05))
        inset_glow(bm, tp2, shrink=0.5, depth=-0.1)
        fissures(bm, rng, 6, w=0.08)
    elif sid == "metin_darkness":
        # Soumrak: shluk fialových krystalů, hroty a vnitřní švy svítí
        rings, sf, tp = column(bm, rng, 6, 3.6, 0.7, taper=0.85, jitter=0.04, rings=4, tip=0.95, offset=(0, 0, Z))
        for f in tp[::2]:
            f.material_index = GLOW
        glow_slit(bm, rng, [sf[i][1] for i in range(4)], width=0.12, zig=0.08)
        glyphs(bm, rng, [sf[1][4]])
        bevel_vertical(bm, rings, 0.06)
        for i, (a, h, r) in enumerate([(0.4, 2.4, 0.45), (2.4, 1.9, 0.4), (4.2, 2.8, 0.5), (5.4, 1.4, 0.32), (3.3, 1.1, 0.26)]):
            d = (math.cos(a), math.sin(a))
            r2, sf2, tp2 = column(bm, rng, 5, h, r, taper=0.85, jitter=0.05, rings=2, tip=0.55,
                                  lean=(d[0] * 0.35, d[1] * 0.35), offset=(d[0] * 0.7, d[1] * 0.7, 0.0))
            for f in tp2[::2]:
                f.material_index = GLOW
            glow_slit(bm, rng, [sf2[0][2], sf2[1][2]], width=0.12, zig=0.05)
            bevel_vertical(bm, r2, 0.04)
        for i in range(3):
            floats.append(shard(rng, "Float_%d" % i, length=0.6, radius=0.14))
    elif sid == "metin_jealousy":
        # Šílenství: vyboulený zkroucený kámen se spirálou run a „okem“, kolem prstenec krystalů
        rings, sf, top = column(bm, rng, 6, 3.7, 0.9, taper=0.5, twist=-math.pi * 0.9, jitter=0.08, rings=8, tip=0.7, bulge=0.3, offset=(0, 0, Z))
        glyphs(bm, rng, [sf[i][i % 6] for i in range(0, 8)] + [sf[i][(i + 3) % 6] for i in range(1, 8)], fill=0.6)
        inset_glow(bm, [sf[4][2]], shrink=0.4, depth=-0.12)
        bevel_vertical(bm, rings, 0.06)
        for i in range(6):
            floats.append(shard(rng, "Float_%d" % i, length=0.55, radius=0.13))
    elif sid == "metin_war":
        # Válka: hranatý blok probodnutý kopími (dřevo + kovový hrot), kovová obruč, rudé pukliny
        rings, sf, top = column(bm, rng, 5, 3.5, 1.05, taper=0.62, jitter=0.14, rings=6, tip=0.7, lean=(0.03, -0.03), offset=(0, 0, Z))
        glow_slit(bm, rng, [sf[i][(i * 2) % 5] for i in range(1, 6)], width=0.16)
        glyphs(bm, rng, [sf[2][1], sf[3][3], sf[4][4], sf[3][0]])
        band(bm, rng, rings, 1, th=0.05, height=0.26)
        bevel_vertical(bm, rings, 0.06)
        for i in range(3):
            a = 2 * math.pi * i / 3 + 0.5
            d = Vector((math.cos(a), math.sin(a), 0))
            bz = 1.3 + 0.6 * i
            pitch = 0.3 + 0.12 * (i % 2)
            dirv = (d + Vector((0, 0, pitch))).normalized()
            start = d * 0.35 + Vector((0, 0, bz)) - dirv * 0.4
            L = 2.2
            end = start + dirv * L
            side = Vector((0, 0, 1)).cross(d).normalized()
            stroke(bm, start, end, side, 0.14, -0.07, 0.14, WOOD)           # násada
            hn = dirv * 0.75
            tipc = [end - side * 0.13, end + side * 0.13, end + hn]
            # hrot – dvojitý jehlan
            nrm = dirv.cross(side).normalized()
            v1 = bm.verts.new(end + dirv * 0.18 - side * 0.22); v2 = bm.verts.new(end + dirv * 0.18 + side * 0.22)
            v3 = bm.verts.new(end + dirv * 0.18 + nrm * 0.07); v4 = bm.verts.new(end + dirv * 0.18 - nrm * 0.07)
            vt = bm.verts.new(end + hn); vb = bm.verts.new(end - dirv * 0.05)
            # objímka hrotu
            stroke(bm, end - dirv * 0.12, end + dirv * 0.06, side, 0.2, -0.1, 0.2, METAL)
            for q in ((v1, v3, vt), (v3, v2, vt), (v2, v4, vt), (v4, v1, vt),
                      (v3, v1, vb), (v2, v3, vb), (v4, v2, vb), (v1, v4, vb)):
                bm.faces.new(q).material_index = METAL
            # žhnoucí místo, kde kopí vstupuje do kamene
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.13, matrix=Matrix.Translation(start + dirv * 0.35))
            for f in {f for v in res["verts"] for f in v.link_faces}:
                f.material_index = GLOW
        fissures(bm, rng, 4)
    elif sid == "metin_blood":
        # Krev: vyboulený rudý kámen, krvavé žíly, kly zahnuté dovnitř, rudé jezírko pod deskami
        rings, sf, top = column(bm, rng, 7, 3.3, 1.0, taper=0.55, jitter=0.1, rings=7, tip=0.9, bulge=0.25, offset=(0, 0, Z))
        glow_slit(bm, rng, [sf[i][i % 7] for i in range(1, 7)], width=0.12)
        glow_slit(bm, rng, [sf[i][(i + 3) % 7] for i in range(1, 7)], width=0.1)
        glyphs(bm, rng, [sf[3][5], sf[2][1], sf[4][3]])
        bevel_vertical(bm, rings, 0.06)
        for i in range(6):
            a = 2 * math.pi * i / 6
            d = (math.cos(a), math.sin(a))
            tusk(bm, rng, Vector((d[0] * 1.45, d[1] * 1.45, 0.1)), (-d[0], -d[1]), length=1.7, radius=0.2, curl=1.0)
        fissures(bm, rng, 6, w=0.07)
    elif sid == "metin_ruin":
        # Zkáza: kámen rozlomený na dvě půlky, mezi nimi jedovatě zelené jádro, úlomky kolem
        r1, sf1, tp1 = column(bm, rng, 6, 3.4, 0.72, taper=0.5, jitter=0.1, rings=5, tip=0.6, lean=(-0.28, 0.05), offset=(-0.58, 0.0, Z))
        r2, sf2, tp2 = column(bm, rng, 6, 3.0, 0.7, taper=0.5, jitter=0.1, rings=5, tip=0.5, lean=(0.3, -0.04), offset=(0.58, 0.0, Z))
        glyphs(bm, rng, [sf1[2][3], sf1[3][2], sf2[1][0], sf2[3][5]])
        glow_slit(bm, rng, [sf1[i][0] for i in range(4)], width=0.14)
        glow_slit(bm, rng, [sf2[i][3] for i in range(4)], width=0.14)
        bevel_vertical(bm, r1, 0.05)
        bevel_vertical(bm, r2, 0.05)
        rc, _, core = column(bm, rng, 6, 2.5, 0.3, taper=0.6, jitter=0.02, rings=2, tip=0.55, offset=(0.0, 0.0, 0.3), mat=GLOW)
        for i in range(4):
            floats.append(shard(rng, "Float_%d" % i, length=0.6, radius=0.15))
        fissures(bm, rng, 4)
    elif sid == "metin_curse":
        # Prokletí: vysoký čtyřboký obelisk spoutaný řetězy, koruna hrotů, kroužící runy
        rings, sf, top = column(bm, rng, 4, 4.4, 0.85, taper=0.55, jitter=0.03, rings=8, tip=0.0, flat_top=True, offset=(0, 0, Z))
        glyphs(bm, rng, [sf[i][k] for i in (1, 3, 6) for k in range(4)], fill=0.7)
        inset_glow(bm, top, shrink=0.45, depth=-0.1)
        chain(bm, rng, rings, 2, links=14, size=0.24)
        chain(bm, rng, rings, 5, links=11, size=0.22, sag=0.1)
        bevel_vertical(bm, rings, 0.05)
        for i in range(5):
            a = 2 * math.pi * i / 5
            d = (math.cos(a), math.sin(a))
            _, _, tp = column(bm, rng, 4, 0.9, 0.11, taper=0.15, jitter=0.0, rings=1, tip=0.45,
                              lean=(d[0] * 0.3, d[1] * 0.3), offset=(d[0] * 0.3, d[1] * 0.3, Z + 4.35))
            for f in tp:
                f.material_index = GLOW
        centred.append((rune_ring(rng, "Float_ring", radius=1.35, count=6), (0, 0, 3.0)))
    elif sid == "metin_ash":
        # Spáleniště: nakloněný kámen s lávovou kůrou, koruna ze tří rozpukaných hrotů, žhavé jádro mezi nimi
        rings, sf, top = column(bm, rng, 6, 2.7, 1.1, taper=0.7, jitter=0.14, rings=5, flat_top=True, lean=(0.04, 0.03), offset=(0, 0, Z))
        for row in sf:
            for f in row:
                if rng.random() < 0.35:
                    f.material_index = DARK
        glow_slit(bm, rng, [sf[i][1] for i in range(5)], width=0.16, zig=0.25)
        glow_slit(bm, rng, [sf[i][4] for i in range(5)], width=0.13, zig=0.25)
        glyphs(bm, rng, [sf[2][2], sf[3][3], sf[2][5]])
        inset_glow(bm, top, shrink=0.2, depth=-0.04)
        bevel_vertical(bm, rings, 0.06)
        ztop = Z + 2.7
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.4
            d = (math.cos(a), math.sin(a))
            r2, sf2, tp2 = column(bm, rng, 4, 1.2 + 0.35 * k, 0.3, taper=0.35, jitter=0.12, rings=2, tip=0.4,
                                  lean=(d[0] * 0.35, d[1] * 0.35), offset=(d[0] * 0.42, d[1] * 0.42, ztop - 0.25))
            glow_slit(bm, rng, [sf2[0][0], sf2[1][0]], width=0.18, zig=0.1)
            bevel_vertical(bm, r2, 0.035)
        _, _, core = column(bm, rng, 5, 0.6, 0.28, taper=0.6, jitter=0.05, rings=1, tip=0.35, offset=(0, 0, ztop - 0.1), mat=GLOW)
        for i in range(4):
            floats.append(shard(rng, "Float_%d" % i, length=0.45, radius=0.12))
        fissures(bm, rng, 6, w=0.09)
    elif sid == "metin_temple":
        # Chrámu: vytesaný čtyřboký obelisk se zlatými obručemi, runy na všech stěnách, žhavý jehlan nahoře a prstenec run
        rings, sf, top = column(bm, rng, 4, 3.8, 0.9, taper=0.68, jitter=0.02, rings=6, tip=0.0, flat_top=True, offset=(0, 0, Z), rot=math.pi / 4)
        glyphs(bm, rng, sf[1] + sf[3] + sf[5], fill=0.62)
        band(bm, rng, rings, 2, th=0.05, height=0.16)
        band(bm, rng, rings, 4, th=0.05, height=0.16)
        band(bm, rng, rings, 6, th=0.06, height=0.2)
        bevel_vertical(bm, rings, 0.05)
        _, sfp, tpp = column(bm, rng, 4, 0.12, 0.62, taper=1.0, jitter=0.0, rings=1, tip=0.75, offset=(0, 0, Z + 3.8), rot=math.pi / 4, mat=METAL)
        for f in tpp:
            f.material_index = GLOW
        # nízký stupňovitý oltář pod obeliskem
        for k, (rr, hh) in enumerate([(1.35, 0.32), (1.12, 0.5)]):
            column(bm, rng, 4, hh, rr, taper=0.97, jitter=0.0, rings=1, tip=0.0, flat_top=True, offset=(0, 0, 0.0), rot=math.pi / 4, mat=BASE if k == 0 else DARK)
        centred.append((rune_ring(rng, "Float_ring", radius=1.6, count=6), (0, 0, 2.6)))
    elif sid in ("metin_whisper", "metin_roots"):
        # Šepotu: štíhlý zkroucený menhir obrostlý kořeny; Kořenů: mohutný zkamenělý pařez s jantarovým jádrem
        slim = sid == "metin_whisper"
        rings, sf, top = column(bm, rng, 7 if slim else 8, 3.7 if slim else 2.6, 0.78 if slim else 1.15, taper=0.55 if slim else 0.78, jitter=0.05, rings=6, tip=0.7 if slim else 0.0, flat_top=not slim, lean=(0.1, -0.05), offset=(0, 0, Z))
        for k in ((1, 4) if slim else (0, 3, 6)):
            glow_slit(bm, rng, [sf[i][k] for i in range(5)], width=0.14, zig=0.3)
        glyphs(bm, rng, [sf[2][2], sf[3][5], sf[4][0]], fill=0.6, lift=0.35)
        if not slim:
            inset_glow(bm, top, shrink=0.25, depth=-0.08)
        bevel_vertical(bm, rings, 0.05)
        from mathutils.bvhtree import BVHTree
        bm.normal_update()
        tree = BVHTree.FromBMesh(bm)
        H_ = 3.7 if slim else 2.6
        n = 6
        for k in range(n):   # kořeny se ovíjejí kolem kamene a drží se jeho povrchu
            a0 = 2 * math.pi * k / n
            prev = None
            S_ = 6
            for i in range(17):
                t = i / 16
                a = a0 + t * (1.9 if slim else 0.7)
                r = (1.75 - 1.0 * min(1, t * 2.2)) if slim else (2.0 - 0.75 * min(1, t * 2))
                w = 0.17 * (1 - 0.85 * t)
                z = 0.08 + t * (2.8 if slim else 2.0)
                q_ = max(0.0, min(1.0, (z - Z) / H_)); ax = Vector((0.1 * q_ * q_ * H_, -0.05 * q_ * q_ * H_, z))   # osa kamene (naklání se)
                d = Vector((math.cos(a), math.sin(a), 0))
                h = tree.ray_cast(ax + d * 5, -d)[0]
                on = h + d * w * (0.45 - 0.7 * t) if h is not None else ax + d * r
                free = d * r + Vector((0, 0, z))
                m_ = min(1.0, t / 0.3); m_ = m_ * m_ * (3 - 2 * m_)
                p = free.lerp(on, m_)
                ring = [bm.verts.new(p + d * (math.cos(q * 2 * math.pi / S_) * w) + Vector((0, 0, math.sin(q * 2 * math.pi / S_) * w)) + Vector((-d.y, d.x, 0)) * (-0.6 * math.sin(q * 2 * math.pi / S_) * w)) for q in range(S_)]
                if prev:
                    for q in range(S_):
                        f = bm.faces.new((prev[q], prev[(q + 1) % S_], ring[(q + 1) % S_], ring[q])); f.material_index = WOOD
                else:
                    bm.faces.new(ring[::-1]).material_index = WOOD
                prev = ring
            bm.faces.new(prev).material_index = WOOD
        for i in range(5):
            floats.append(shard(rng, "Float_%d" % i, length=0.36, radius=0.1))
    pedestal(bm, rng)
    rubble(bm, rng, count=rng.randint(6, 9), radius=1.95)
    stone = finish(bm, "Stone")
    for ob, loc in centred:
        ob.location = loc
    return stone, floats, [o for o, _ in centred]


def place_floats(floats, rng):
    n = len(floats)
    for i, f in enumerate(floats):
        a = 2 * math.pi * i / max(1, n)
        f.location = (math.cos(a) * 1.65, math.sin(a) * 1.65, 2.3 + 0.6 * math.sin(i * 2.1))
        f.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28))


def export_fbx(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             add_leaf_bones=False, path_mode="AUTO", embed_textures=False)


def render_preview(path, ids, per_row=6, spacing=4.6):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    rows = (len(ids) + per_row - 1) // per_row
    sc.render.resolution_x, sc.render.resolution_y = 400 * per_row, 720
    world = bpy.data.worlds.new("W"); sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.22, 0.28, 0.38, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.data.materials.append(material("Ground", lin((0.36, 0.42, 0.27))))
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.6
    sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = per_row * spacing + 0.6
    span = (per_row - 1) * spacing
    cam.location = (span / 2, -60, 29.0)
    cam.rotation_euler = (math.radians(66), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT_FBX, exist_ok=True)
    ids = ONLY.split(",") if ONLY else list(STONES)
    for sid in ids:
        clear_scene()
        rng = random.Random(sid)
        make_mats(sid)
        stone, floats, centred = build(sid, rng)
        place_floats(floats, rng)
        objs = [stone] + floats + centred
        export_fbx(os.path.join(OUT_FBX, sid + ".fbx"), objs)
        nv = sum(len(o.data.vertices) for o in objs)
        print("[Fuanoh] export", sid, "verts=%d" % nv, "floats=%d" % (len(floats) + len(centred)))
    if RENDER:
        clear_scene()
        per_row = len(ids)
        sp = 4.6
        for i, sid in enumerate(ids):
            rng = random.Random(sid)
            make_mats(sid, "_" + sid)
            stone, floats, centred = build(sid, rng)
            place_floats(floats, rng)
            off = Vector((i * sp, 0, 0))
            for ob in [stone] + floats + centred:
                ob.name = sid + "_" + ob.name
                ob.location += off
        render_preview(OUT_PREV, ids, per_row, sp)
        print("[Fuanoh] preview ->", OUT_PREV)


main()
