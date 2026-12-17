"""Společná knihovna pro varianty postav hráčů (návrhy, zatím NEjdou do hry).

Obsahuje jen obecné tvary (loft prstenců, trubice podél cesty, elipsoidy, panely na povrchu trupu, prameny vlasů),
registr materiálů ve stejném formátu jako fuanoh_humans.py (Armor / ArmorDark / Col_RRGGBB / Glow_RRGGBB),
díly na kloubech (Torso, Head, ArmL/R, ForeL/R, LegL/R, ShinL/R) a vykreslení náhledů.
Souřadnice: Z nahoru, postava kouká do -Y, chodidla na Z = 0, +X = levá strana postavy.
"""
import bpy, bmesh, math, os
from mathutils import Vector as V, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.normpath(os.path.join(HERE, "..", "previews", "chars"))

# ---------------------------------------------------------------- materiály
MAT_ORDER, PARTS, MAT_IDX, SMOOTH_IDX = [], [], {}, {}
PREVIEW = {"Armor": (0.5, 0.45, 0.4), "ArmorDark": None}
SMOOTH = [True]
FEM_SCALE = [0.95]
GLOBAL_POST = [None]   # volitelná transformace celé postavy (vrcholy i počátky dílů)
FACE_K = [1.0]       # velikost výřezu tváře (B má větší hlavu)          # výchozí stínování nových ploch (varianta si nastaví)


def lin(c):
    return tuple(max(0.0, x) ** 2.2 for x in c)


def hexcol(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def M(name):
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


def C(hexs):
    return M("Col_" + hexs.upper())


def G(hexs):
    return M("Glow_" + hexs.upper())


def build_materials(suffix=""):
    mats = []
    for n in MAT_ORDER:
        m = bpy.data.materials.new(n + suffix)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        if n == "Armor":
            c = PREVIEW["Armor"]
        elif n == "ArmorDark":
            c = PREVIEW["ArmorDark"] or tuple(x * 0.68 for x in PREVIEW["Armor"])
        else:
            c = hexcol(n.split("_")[1])
        b.inputs["Base Color"].default_value = (*lin(c), 1)
        b.inputs["Roughness"].default_value = 0.72
        if n.startswith("Glow_"):
            b.inputs["Emission Color"].default_value = (*lin(c), 1)
            b.inputs["Emission Strength"].default_value = 3.0
        mats.append(m)
    return mats


# ---------------------------------------------------------------- základní tvary
def _sm(faces, sm, mat):
    s = SMOOTH[0] if sm is None else sm
    for f in faces:
        f.material_index = mat
        f.smooth = s
    return faces


def loft(bm, rings, mat, cap0=True, cap1=True, sm=None, closed=True):
    """Spojí prstence vrcholů (seznamy V, stejný počet). Prstenec o 1 bodu = špička."""
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    faces = []
    for A, B in zip(vr, vr[1:]):
        n = max(len(A), len(B))
        rng = range(n) if closed else range(n - 1)
        for k in rng:
            k1 = (k + 1) % n
            if len(A) == 1:
                faces.append(bm.faces.new((A[0], B[k1], B[k])))
            elif len(B) == 1:
                faces.append(bm.faces.new((A[k], A[k1], B[0])))
            else:
                faces.append(bm.faces.new((A[k], A[k1], B[k1], B[k])))
    if closed:
        if cap0 and len(vr[0]) > 2:
            faces.append(bm.faces.new(list(reversed(vr[0]))))
        if cap1 and len(vr[-1]) > 2:
            faces.append(bm.faces.new(vr[-1]))
    return _sm(faces, sm, mat)


def bump(a, bumps):
    """Radiální hrboly: bumps = [(úhel, šířka, amplituda)], úhel se porovnává kruhově."""
    r = 1.0
    for (ac, w, amp) in bumps:
        d = math.atan2(math.sin(a - ac), math.cos(a - ac))
        r += amp * math.exp(-(d / w) ** 2)
    return r


def hsec(z, n, w, df, db, cx=0.0, cy=0.0, bumps=(), sq=1.0, a0=0.0, a1=None):
    """Vodorovný řez trupem: úhel 0 = vpředu (-Y), +pi/2 = +X. w = poloviční šířka, df/db = hloubka vpředu/vzadu.
    sq > 1 = hranatější (superelipsa). a0..a1 = jen oblouk (pro otevřené panely)."""
    pts = []
    full = a1 is None
    cnt = n if full else n + 1
    for k in range(cnt):
        a = (2 * math.pi * k / n) if full else a0 + (a1 - a0) * k / n
        s, c = math.sin(a), math.cos(a)
        e = 1.0 / sq
        sx = math.copysign(abs(s) ** e, s)
        cy_ = math.copysign(abs(c) ** e, c)
        r = bump(a, bumps)
        x = sx * w * r
        y = -cy_ * (df if c > 0 else db) * r
        pts.append(V((cx + x, cy + y, z)))
    return pts


class Table:
    """Tabulka řezů: řádky = dict(z, w, df, db, cx=0, cy=0, sq=1, b={jméno: (úhel, šířka, amp)}).
    __call__(z) vrací interpolovaný řez (w, df, db, cx, cy, bumps, sq) – pro hsec a surface_panel."""

    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda r: r["z"])

    def row(self, z):
        rs = self.rows
        if z <= rs[0]["z"]:
            a = b = rs[0]; f = 0.0
        elif z >= rs[-1]["z"]:
            a = b = rs[-1]; f = 0.0
        else:
            for a, b in zip(rs, rs[1:]):
                if a["z"] <= z <= b["z"]:
                    break
            f = (z - a["z"]) / max(1e-6, b["z"] - a["z"])
            f = f * f * (3 - 2 * f) * 0.5 + f * 0.5          # mírně vyhlazené
        out = {}
        for k in ("w", "df", "db", "cx", "cy", "sq"):
            dv = 1.0 if k == "sq" else 0.0
            out[k] = a.get(k, dv) + (b.get(k, dv) - a.get(k, dv)) * f
        names = set(a.get("b", {})) | set(b.get("b", {}))
        bumps = []
        for nm in sorted(names):
            ba, bb = a.get("b", {}).get(nm), b.get("b", {}).get(nm)
            ref = ba or bb
            amp_a = ba[2] if ba else 0.0
            amp_b = bb[2] if bb else 0.0
            ang = (ba or bb)[0] if not (ba and bb) else ba[0] + (bb[0] - ba[0]) * f
            wid = (ba or bb)[1] if not (ba and bb) else ba[1] + (bb[1] - ba[1]) * f
            bumps.append((ang, wid, amp_a + (amp_b - amp_a) * f))
        out["b"] = bumps
        return out

    def __call__(self, z):
        r = self.row(z)
        return r["w"], r["df"], r["db"], r["cx"], r["cy"], r["b"], r["sq"]

    def ring(self, z, n, off=0.0, scale=1.0, bump_mul=1.0):
        w, df, db, cx, cy, b, sq = self(z)
        b = [(a, wd, amp * bump_mul) for (a, wd, amp) in b]
        return hsec(z, n, (w + off) * scale, (df + off) * scale, (db + off) * scale, cx, cy, b, sq)

    def loft(self, bm, zs, n, mat, off=0.0, cap0=True, cap1=True, sm=None, bump_mul=1.0, tip=None):
        rings = [self.ring(z, n, off, 1.0, bump_mul) for z in zs]
        if tip is not None:
            rings.append([V(tip)])
        return loft(bm, rings, mat, cap0, cap1, sm)


def frame(t, ref=V((0, 0, 1))):
    t = t.normalized()
    if abs(t.dot(ref)) > 0.95:
        ref = V((0, -1, 0))
    u = t.cross(ref).normalized()
    v = u.cross(t).normalized()
    return u, v


def tube(bm, pts, n, mat, cap0=True, cap1=True, sm=None, ref=V((0, 0, 1)), rot=0.0):
    """Trubice podél cesty: pts = [(bod, rx, ry) nebo (bod, rx, ry, bumps)]; rx podél u (vodorovně), ry podél v.
    rx = ry = 0 → špička."""
    rings = []
    m = len(pts)
    for i, p in enumerate(pts):
        c = V(p[0])
        t = V(pts[min(i + 1, m - 1)][0]) - V(pts[max(i - 1, 0)][0])
        u, v = frame(t, ref)
        rx, ry = p[1], p[2]
        bumps = p[3] if len(p) > 3 else ()
        if rx <= 0 and ry <= 0:
            rings.append([c])
            continue
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n + rot
            r = bump(a, bumps)
            ring.append(c + u * math.cos(a) * rx * r + v * math.sin(a) * ry * r)
        rings.append(ring)
    return loft(bm, rings, mat, cap0, cap1, sm)


def ellipsoid(bm, c, r, mat, nu=10, nv=7, sm=None, rot=None):
    """Elipsoid se středem c a poloosami r = (rx, ry, rz); rot = Matrix 3x3 natočení."""
    c = V(c)
    rings = []
    for j in range(nv + 1):
        th = math.pi * j / nv
        z, rr = -math.cos(th), math.sin(th)
        if j in (0, nv):
            p = V((0, 0, z * r[2]))
            rings.append([c + (rot @ p if rot else p)])
            continue
        ring = []
        for k in range(nu):
            a = 2 * math.pi * k / nu
            p = V((math.cos(a) * rr * r[0], math.sin(a) * rr * r[1], z * r[2]))
            ring.append(c + (rot @ p if rot else p))
        rings.append(ring)
    return loft(bm, rings, mat, True, True, sm)


def box(bm, c, size, mat, rot=None, sm=False):
    c, s = V(c), V(size) / 2
    vs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                p = V((sx * s.x, sy * s.y, sz * s.z))
                vs.append(bm.verts.new(c + (rot @ p if rot else p)))
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return _sm([bm.faces.new([vs[i] for i in q]) for q in idx], sm, mat)


def rotz(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z")


def rotx(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


def roty(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Y")


def surface_panel(bm, secfn, zs, a0, a1, off, th, mat, n=8, sm=None, edge=None):
    """Zakřivený panel na povrchu: secfn(z) -> (w, df, db, cx, cy, bumps, sq). zs = výšky řádků, a0..a1 = úhly.
    off = odstup od povrchu, th = tloušťka (dovnitř k povrchu). Vrací plochy."""
    outer, inner = [], []
    for z in zs:
        w, df, db, cx, cy, bumps, sq = secfn(z)
        A0 = a0(z) if callable(a0) else a0
        A1 = a1(z) if callable(a1) else a1
        offz = off(z) if callable(off) else off
        o = hsec(z, n, w + offz + th, df + offz + th, db + offz + th, cx, cy, bumps, sq, A0, A1)
        i = hsec(z, n, w + offz, df + offz, db + offz, cx, cy, bumps, sq, A0, A1)
        outer.append(o); inner.append(i)
    faces = []
    vo = [[bm.verts.new(p) for p in r] for r in outer]
    vi = [[bm.verts.new(p) for p in r] for r in inner]
    rows, cols = len(zs), n + 1
    for r in range(rows - 1):
        for k in range(cols - 1):
            faces.append(bm.faces.new((vo[r][k], vo[r][k + 1], vo[r + 1][k + 1], vo[r + 1][k])))
            faces.append(bm.faces.new((vi[r][k + 1], vi[r][k], vi[r + 1][k], vi[r + 1][k + 1])))
    for r in range(rows - 1):   # boční hrany
        faces.append(bm.faces.new((vo[r][0], vo[r + 1][0], vi[r + 1][0], vi[r][0])))
        faces.append(bm.faces.new((vi[r][-1], vi[r + 1][-1], vo[r + 1][-1], vo[r][-1])))
    for k in range(cols - 1):   # horní a spodní hrana
        faces.append(bm.faces.new((vo[0][k + 1], vo[0][k], vi[0][k], vi[0][k + 1])))
        faces.append(bm.faces.new((vo[-1][k], vo[-1][k + 1], vi[-1][k + 1], vi[-1][k])))
    _sm(faces, sm, mat)
    if edge is not None:   # hrana panelu jiným materiálem (lem)
        for f in faces[2 * (rows - 1) * (cols - 1):]:
            f.material_index = edge
    return faces


def dome(bm, c, r, mat, rot=None, frac=0.55, th=0.012, nu=14, nv=6, sm=None, edge=None, flare=0.0):
    """Skořepina horní části elipsoidu (nárameník, přilba, kápě): frac = jak hluboko dolů (0..1 z výšky), th = tloušťka,
    flare = rozšíření spodního okraje (nárameník se rozevírá)."""
    c = V(c)
    outer, inner = [], []
    for j in range(nv + 1):
        t = j / nv
        th_ = math.pi * 0.5 * t * (1 + frac)          # od vrcholu dolů za rovník podle frac
        z = math.cos(th_)
        rr = math.sin(th_) * (1 + flare * t * t)
        ro, ri = [], []
        for k in range(nu):
            a = 2 * math.pi * k / nu
            po = V((math.cos(a) * rr * r[0], math.sin(a) * rr * r[1], z * r[2]))
            pi_ = V((math.cos(a) * rr * (r[0] - th), math.sin(a) * rr * (r[1] - th), z * (r[2] - th)))
            ro.append(c + (rot @ po if rot else po))
            ri.append(c + (rot @ pi_ if rot else pi_))
        outer.append(ro); inner.append(ri)
    outer[0] = [outer[0][0]]; inner[0] = [inner[0][0]]
    faces = loft(bm, outer, mat, False, False, sm)
    faces += loft(bm, list(reversed(inner)) if False else inner, mat, False, False, sm)
    # spodní lem
    vo = [bm.verts.new(p) for p in outer[-1]]
    vi = [bm.verts.new(p) for p in inner[-1]]
    rim = []
    for k in range(nu):
        k1 = (k + 1) % nu
        rim.append(bm.faces.new((vo[k], vo[k1], vi[k1], vi[k])))
    _sm(rim, sm, mat if edge is None else edge)
    return faces + rim


def strand(bm, pts, w, t, mat, n=6, sm=None, ref=V((0, 0, 1)), taper=True):
    """Pramen vlasů / stuha: zploštělá trubice podél cesty, šířka w, tloušťka t, zužuje se do špičky."""
    m = len(pts)
    out = []
    for i, p in enumerate(pts):
        f = 1 - (i / (m - 1)) ** 1.6 if taper else 1.0
        if i == m - 1 and taper:
            out.append((p, 0, 0))
        else:
            out.append((p, w * max(f, 0.08), t * max(f, 0.15)))
    return tube(bm, out, n, mat, sm=sm, ref=ref)


def bezier(p0, p1, p2, p3, n=6):
    p0, p1, p2, p3 = V(p0), V(p1), V(p2), V(p3)
    res = []
    for i in range(n + 1):
        t = i / n
        res.append(p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3)
    return res


def mirror_x(pts):
    return [V((-p.x, p.y, p.z)) for p in pts]


# ---------------------------------------------------------------- díly
def part(name, origin, build, post=None):
    """post(co) -> co: dodatečná transformace vrcholů (před odečtením počátku)."""
    bm = bmesh.new()
    build(bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # ostré hrany (lemy panelů, víčka trubic) – rozdělit, ať hladké stínování nedělá tmavé skvrny
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(58)]
    if sharp:
        bmesh.ops.split_edges(bm, edges=sharp)
    if post:
        for v in bm.verts:
            v.co = post(v.co)
    o = V(origin)
    if GLOBAL_POST[0]:
        for v in bm.verts:
            v.co = GLOBAL_POST[0](V(v.co))
        o = GLOBAL_POST[0](o)
    bm.faces.ensure_lookup_table()
    mat_idx = [f.material_index for f in bm.faces]
    smooth = [f.smooth for f in bm.faces]
    for v in bm.verts:
        v.co -= o
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = o
    bpy.context.scene.collection.objects.link(ob)
    MAT_IDX[ob.name] = mat_idx
    SMOOTH_IDX[ob.name] = smooth
    PARTS.append(ob)
    return ob


MARKERS = []   # prázdné objekty pro hru: HandL/HandR (úchop zbraně), HelmetBase/HelmetEdge (okraj helmy a její poloměr)


def marker(name, pos):
    p = V(pos)
    if GLOBAL_POST[0]:
        p = GLOBAL_POST[0](p)
    ob = bpy.data.objects.new(name, None)
    ob.location = p
    bpy.context.scene.collection.objects.link(ob)
    MARKERS.append(ob)
    return ob


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear(); MAT_ORDER.clear(); MAT_IDX.clear(); SMOOTH_IDX.clear(); MARKERS.clear()


def assign(objs, mats):
    for ob in objs:
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
        idx = MAT_IDX.get(ob.name)
        if idx and len(idx) == len(ob.data.polygons):
            ob.data.polygons.foreach_set("material_index", idx)
        sm = SMOOTH_IDX.get(ob.name)
        if sm and len(sm) == len(ob.data.polygons):
            ob.data.polygons.foreach_set("use_smooth", sm)
        ob.data.update()


def export(path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in PARTS + MARKERS:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE",
                             add_leaf_bones=False, embed_textures=False)


def verts():
    return sum(len(o.data.vertices) for o in PARTS)


# ---------------------------------------------------------------- náhledy (dlaždice jedné postavy)
def _scene_setup(res_x, res_y, samples=28):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res_x, res_y
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.36, 0.44, 0.56, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin((0.45, 0.5, 0.36)), 1)
    g.data.materials.append(gm)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-28))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    fill.data.energy = 0.8
    fill.rotation_euler = (math.radians(70), 0, math.radians(150))
    sc.collection.objects.link(fill)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def render_tiles(name, out_dir, yaw_list=(("front", -28), ("back", 152)), face=True):
    """Vykreslí dlaždice jedné postavy (celá postava zepředu a zezadu + detail hlavy)."""
    os.makedirs(out_dir, exist_ok=True)
    piv = bpy.data.objects.new("Piv", None)
    bpy.context.scene.collection.objects.link(piv)
    for ob in PARTS:
        ob.parent = piv
    sc, cam = _scene_setup(420, 900)
    for tag, yaw in yaw_list:
        piv.rotation_euler = (0, 0, math.radians(yaw))
        cam.data.ortho_scale = 2.35
        cam.location = (0, -12, 1.02)
        cam.rotation_euler = (math.radians(90), 0, 0)
        sc.render.resolution_x, sc.render.resolution_y = 420, 900
        sc.render.filepath = os.path.join(out_dir, "%s_%s.png" % (name, tag))
        bpy.ops.render.render(write_still=True)
    if face:
        piv.rotation_euler = (0, 0, math.radians(-22))
        cam.data.ortho_scale = 0.62 * FACE_K[0]
        hz = 1.75
        for ob in PARTS:
            if ob.name == "Head":
                bpy.context.view_layer.update()
                zs = [(ob.matrix_world @ V(c)).z for c in ob.bound_box]
                hz = max(zs) - 0.15 * FACE_K[0]
        cam.location = (0, -12, hz)
        cam.rotation_euler = (math.radians(90), 0, 0)
        sc.render.resolution_x, sc.render.resolution_y = 420, 420
        sc.render.filepath = os.path.join(out_dir, "%s_face.png" % name)
        bpy.ops.render.render(write_still=True)


CLASSES = ["warrior", "shaman", "ninja", "cromer"]
CLASS_CZ = {"warrior": "Válečník", "shaman": "Šaman", "ninja": "Ninja", "cromer": "Sura"}
PREVIEW_ARMOR = {"warrior": (0.55, 0.5, 0.45), "shaman": (0.55, 0.15, 0.2), "ninja": (0.25, 0.25, 0.3), "cromer": (0.3, 0.22, 0.28)}


def run_variant(tag, build_fn, argv):
    """build_fn(cls, fem) postaví díly. Exportuje FBX do chars/out_<tag>/ a dlaždice do previews/chars/<tag>/."""
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    no_render = "--norender" in argv
    out_fbx = os.path.join(HERE, "out_" + tag)
    if "--game" in argv:   # rovnou do hry (Resources/Models/Humans)
        out_fbx = os.path.join(HERE, "..", "..", "..", "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Humans")
    os.makedirs(out_fbx, exist_ok=True)
    for cls in CLASSES:
        for fem in (False, True):
            mid = "player_%s_%s" % (cls, "f" if fem else "m")
            if only and mid not in only and cls not in only:
                continue
            clear()
            PREVIEW["Armor"] = PREVIEW_ARMOR[cls]
            PREVIEW["ArmorDark"] = None
            build_fn(cls, fem)
            fs = FEM_SCALE[0] if fem else 1.0
            if fs != 1.0:   # žena o kus menší (kosti se v Unity berou z polohy dílů, takže to rig unese)
                for ob in PARTS:
                    ob.location = ob.location * fs
                    ob.data.transform(Matrix.Scale(fs, 4))
                for ob in MARKERS:
                    ob.location = ob.location * fs
            assign(PARTS, build_materials())
            export(os.path.join(out_fbx, mid + ".fbx"))
            print("[Chars]", tag, mid, "verts=%d" % verts(), "mats=%d" % len(MAT_ORDER), "parts=%d" % len(PARTS))
            if not no_render:
                render_tiles(mid, os.path.join(PREV, tag))
