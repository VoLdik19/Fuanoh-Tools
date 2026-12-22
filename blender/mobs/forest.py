"""v0.29.0: tvorové Lesa šepotů – živý strom, výtrusník (chodící houba), duch, strážce lesa.

    blender -b -P Tools/blender/mobs/forest.py -- [--only treant,ghost] [--game] [--norender]

treant, sporeling, boss_forest: díly jako golem (ApeRig: Body, Head, ArmL, ArmR, LegL, LegR).
ghost: FloatRig (Body, Head, ArmL, ArmR, Tail0..2) – vznáší se, místo nohou má tři vlnící se cípy.
Materiály: Fur / Dark / Light podle MobDef.color, Col_RRGGBB, Glow_RRGGBB. Tvor kouká do -Y, Z nahoru.

fuse() slije trubice a koule do jedné hladké plochy (nic se neprotíná ani netrčí), seat() najde povrch,
na který se posadí oči, houby a další drobnosti. Kontrola volných kusů: Tools/blender/check_model.py.
"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "chars"))
import bpy, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import noise
import beasts as bs
import chars_lib as L
from chars_lib import *

FUR, DARK, LIGHT = (lambda: M("Fur")), (lambda: M("Dark")), (lambda: M("Light"))
LEAF, LEAF2, MOSS = "4F7F35", "38622B", "6E8F3C"


# ---------------------------------------------------------------- slévání a usazování
def _tmp(name, build):
    b = bmesh.new(); build(b)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def ridge(p, f=(9, 9, 1.5)):
    """Podélná kůra: 1 = hřbet, -1 = rýha (šum protažený svisle)."""
    q = V((p.x * f[0], p.y * f[1], p.z * f[2]))
    return 1 - 3.2 * abs(noise.noise(q) + 0.35 * noise.noise(q * 2.3))


def fuse(bm, build, mat, voxel=0.03, faces=2500, cut=None, relax=6, flat=False, grain=0.0, gfreq=(9, 9, 1.5), lump=0.0):
    """Slije všechno z build(bm) do jedné uzavřené plochy; cut(bm) z ní vyřízne dutiny.
    mat = index materiálu nebo funkce (střed, normála) -> index; grain = hloubka kůry, lump = hrbolatost listí.
    Vrací BVH hotového povrchu pro seat()."""
    ob = _tmp("fuse", build)
    kill = [ob]
    m = ob.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel
    if cut:
        c = _tmp("cut", cut); kill.append(c)
        m = c.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel * 0.8
        m = ob.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = c; m.solver = "EXACT"
        m = ob.modifiers.new("r2", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel
    m = ob.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = relax
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    if grain or lump:
        ns = [V(n.vector) for n in me.vertex_normals]
        for v, n in zip(me.vertices, ns):
            p = V(v.co)
            v.co = p + n * (grain * max(-1.0, ridge(p, gfreq)) if grain else lump * noise.noise(p * 5.5))
    o2 = bpy.data.objects.new("fused", me); bpy.context.scene.collection.objects.link(o2); kill.append(o2)
    m = o2.modifiers.new("d", "DECIMATE")
    m.ratio = min(1.0, faces / max(1, len(me.polygons) * 2))
    dg.update()
    me = o2.evaluated_get(dg).data
    vs = [bm.verts.new(v.co) for v in me.vertices]
    for p in me.polygons:
        try:
            f = bm.faces.new([vs[i] for i in p.vertices])
        except ValueError:
            continue
        f.material_index = mat(V(p.center), V(p.normal)) if callable(mat) else mat
        f.smooth = not flat
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    for o in kill:
        d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    return tree


def within(p, c, r, k=1.08, n=None):
    """Leží bod v elipsoidu (zvětšeném k-krát)? Tím se dutiny obarví zevnitř; s normálou n jen stěny otočené dovnitř."""
    if n is not None and V([(c[i] - p[i]) / r[i] ** 2 for i in range(3)]).normalized().dot(n) < 0.35:
        return False
    return sum(((p[i] - c[i]) / r[i]) ** 2 for i in range(3)) < k * k


def seat(tree, p, d):
    """Povrch ve směru d od bodu p (paprsek zvenku dovnitř) -> (bod, normála)."""
    d = V(d).normalized(); p = V(p)
    h = tree.ray_cast(p + d * 4, -d)
    return (h[0], h[1]) if h[0] is not None else (p, d)


def facing(n):
    return V((0, 0, 1)).rotation_difference(V(n)).to_matrix()


def bark(rnd, n=5, amp=0.16):
    return [(rnd.uniform(0, 6.28), rnd.uniform(0.25, 0.4), rnd.uniform(0.5, 1) * amp) for _ in range(n)]


def limb(bm, pts, rnd, sides=16, amp=0.12):
    """Kmen / končetina: hladká křivka s podélnými hřbety kůry."""
    b = bark(rnd, 5, amp)
    sp = bs.spline([(p, r, r * 0.94) for p, r in pts], 4)
    tube(bm, [(q[0], q[1], q[2], [(a + i * 0.05, w, am) for a, w, am in b]) for i, q in enumerate(sp)], sides, 0, sm=True, ref=V((0, 1, 0)))


def rope(bm, pts, n=8):
    d = V(pts[-1][0]) - V(pts[0][0])
    tube(bm, bs.spline(pts, 4), n, 0, sm=True, ref=V((0, 1, 0)) if abs(d.z) > 0.5 * d.length else V((0, 0, 1)))


def bough(bm, p, d, ln, r, bend, twig=None):
    """Větev jako hladký oblouk, případně s jednou odnoží; vrací konce (sem patří koruna)."""
    p, d, bend = V(p), V(d).normalized(), V(bend)
    mid = p + d * ln * 0.5 + bend * ln * 0.18
    end = p + d * ln
    rope(bm, [(p - d * r * 1.5, r * 1.3, r * 1.3), (p + d * ln * 0.2 + bend * ln * 0.12, r, r), (mid, r * 0.72, r * 0.72), (end, r * 0.34, r * 0.34)])
    ends = [end]
    if twig is not None:
        e = mid + V(twig).normalized() * ln * 0.45
        rope(bm, [(mid - V(twig).normalized() * r * 0.4, r * 0.6, r * 0.6), (mid.lerp(e, 0.5) + bend * ln * 0.04, r * 0.45, r * 0.45), (e, r * 0.24, r * 0.24)])
        ends.append(e)
    return ends


def canopy(bm, balls, cols, seed, faces):
    """Koruna slitá z koulí do jednoho oblaku: světlejší nahoře, tmavší zespodu."""
    rnd = random.Random(seed)
    def build(b):
        for c, r in balls:
            ellipsoid(b, c, (r, r, r * 0.74), 0, 14, 9)
            for k in range(3):
                a = k * 2.09 + rnd.random()
                ellipsoid(b, V(c) + V((math.cos(a) * r * 0.6, math.sin(a) * r * 0.6, rnd.uniform(-0.12, 0.3) * r)), (r * 0.62, r * 0.62, r * 0.5), 0, 12, 8)
    top, mid, low = C(cols[2]), C(cols[0]), C(cols[1])
    fuse(bm, build, lambda c, n: top if n.z > 0.62 else mid if n.z > -0.1 else low, 0.06, faces, relax=3, flat=True, lump=0.1)


def mushroom(bm, tree, p, d, r, cap="E8C27A", glow="7CFFC8"):
    """Houba usazená na povrchu: noha zapuštěná, klobouk těsně nad kůrou."""
    q, n = seat(tree, p, d)
    n = (n + V((0, 0, 1.3))).normalized()
    tube(bm, [(q - n * r * 0.5, r * 0.3, r * 0.3), (q + n * r * 0.4, r * 0.24, r * 0.24)], 8, C("E6DCC4"), sm=True)
    q = q + n * r * 0.32
    tube(bm, [(q, r * 0.94, r * 0.94), (q + n * r * 0.12, r, r), (q + n * r * 0.34, r * 0.84, r * 0.84), (q + n * r * 0.52, r * 0.5, r * 0.5), (q + n * r * 0.6, 0, 0)], 14, C(cap), cap0=False, sm=True)
    tube(bm, [(q + n * r * 0.01, r * 0.94, r * 0.94), (q - n * r * 0.05, r * 0.2, r * 0.2)], 14, G(glow), sm=True)


# ================================================================ živý strom
def tree_body(boss=False):
    eyec = "9DFF5A" if not boss else "7CFFE0"
    O = V((0, 0, 1.05))
    H = O + V((0, -0.2, 1.12))
    leaves = [LEAF, LEAF2, MOSS] if not boss else ["3F7A5A", "2E5E4C", "8FC47A"]

    def body(bm):
        rnd = random.Random(5 + boss)
        def trunk(b):
            limb(b, [(O + V((0, 0.02, -0.4)), 0.2), (O + V((0, 0.02, -0.24)), 0.33), (O + V((0.01, 0.02, 0.08)), 0.34), (O + V((-0.02, 0.0, 0.42)), 0.38), (O + V((0.01, -0.01, 0.8)), 0.46), (O + V((0, 0.02, 1.02)), 0.36), (O + V((0, 0.05, 1.14)), 0.16)], rnd, 20, 0.12)
            for s in (-1, 1):
                # provazce kůry: vystupují z kmene a zase v něm mizí
                rope(b, [(O + V((s * 0.16, -0.24, -0.28)), 0.06, 0.05), (O + V((s * 0.24, -0.28, 0.2)), 0.085, 0.07), (O + V((s * 0.24, -0.34, 0.62)), 0.1, 0.08), (O + V((s * 0.42, -0.16, 0.96)), 0.11, 0.09)])
                rope(b, [(O + V((s * 0.12, 0.25, -0.26)), 0.06, 0.05), (O + V((s * 0.2, 0.33, 0.35)), 0.09, 0.07), (O + V((s * 0.4, 0.18, 0.95)), 0.11, 0.09)])
                ellipsoid(b, O + V((s * 0.5, 0.0, 0.93)), (0.25, 0.25, 0.22), 0, 14, 9)
        moss = C(MOSS); fur = FUR()
        def paint(c, n):   # mech roste přímo na ramenou a na hřbetě
            c = c - O
            if within(c, hc, hr): return hole
            if n.z > 0.45 and c.z > 0.9 and abs(c.x) > 0.24: return moss
            return dark if ridge(c + O) < -0.15 else fur
        hc, hr, hole, dark = V((0, -0.5, 0.52)), (0.12, 0.26, 0.19), C("1A120C"), DARK()
        t = fuse(bm, trunk, paint, 0.022, 5200, cut=lambda b: ellipsoid(b, O + hc, hr, 0, 20, 12), relax=4, grain=0.022)
        # v dutině v hrudi hoří světlo duše (celé uvnitř kmene)
        q, _ = seat(t, O + V((0, 0, 0.5)), (0, -1, 0))
        ellipsoid(bm, q + V((0, -0.01, 0)), (0.06, 0.05, 0.11), G(eyec), 14, 8, sm=True)
        # koruna ze zad
        big = 1.2 if boss else 1.0
        balls = []
        def boughs(b):
            for p, d, ln, bend, tw in [((-0.26, 0.2, 0.98), (-0.85, 0.4, 1.1), 0.95, (-0.2, 0, -0.6), (-0.1, -0.3, 1)), ((0.26, 0.2, 0.98), (0.85, 0.45, 1.1), 0.95, (0.2, 0, -0.6), (0.1, -0.3, 1)),
                                       ((0.02, 0.24, 1.0), (0.05, 0.6, 1.3), 1.05, (0, 0.6, 0), (0.35, 0.5, 1))] + ([((-0.38, 0.08, 0.95), (-1.3, 0.1, 0.55), 0.95, (0, 0, -0.5), None), ((0.38, 0.08, 0.95), (1.3, 0.1, 0.55), 0.95, (0, 0, -0.5), None)] if boss else []):
                es = bough(b, O + V(p), d, ln * big, 0.11 * big, bend, tw)
                balls.append((es[0], 0.42 * big if tw else 0.34 * big))
                if len(es) > 1:
                    balls.append((es[1], 0.34 * big))
        fuse(bm, boughs, DARK(), 0.024, 1900 if boss else 1300, relax=3, grain=0.01, gfreq=(12, 12, 3))
        canopy(bm, balls, leaves, 7 + boss, 2200 if boss else 1500)
        cap, glow = ("C88A4A", "FFC86A") if not boss else ("9A7AE0", "9DFFE8")
        for p, d, r in (((0, 0, 0.3), (0.75, 0.75, 0), 0.12), ((0, 0, 0.52), (-0.6, 0.8, 0), 0.1), ((0, 0, 0.0), (-0.9, 0.2, 0), 0.09)):
            mushroom(bm, t, O + V(p), d, r, cap, glow)

    def head(bm):
        rnd = random.Random(9 + boss)
        def skull(b):
            limb(b, [(H + V((0, 0.14, -0.2)), 0.14), (H + V((0, 0.03, -0.04)), 0.2), (H + V((0, -0.03, 0.17)), 0.22), (H + V((0, 0.0, 0.36)), 0.17), (H + V((0.01, 0.03, 0.46)), 0.07)], rnd, 16, 0.08)
            for s in (-1, 1):   # obočí a lícní hrany
                rope(b, [(H + V((s * 0.02, -0.225, 0.185)), 0.05, 0.045), (H + V((s * 0.11, -0.215, 0.22)), 0.055, 0.05), (H + V((s * 0.19, -0.11, 0.27)), 0.045, 0.045)])
                ellipsoid(b, H + V((s * 0.12, -0.16, 0.02)), (0.07, 0.06, 0.05), 0, 12, 8)
                if boss:   # čisté parohy, které vyrůstají z hlavy
                    bough(b, H + V((s * 0.1, 0.04, 0.32)), (s * 0.75, 0.05, 1.0), 0.75, 0.055, (s * 0.5, 0, -0.2), (s * -0.15, -0.1, 1))
            rope(b, [(H + V((0, -0.2, 0.2)), 0.045, 0.04), (H + V((0, -0.255, 0.09)), 0.05, 0.045), (H + V((0, -0.23, 0.03)), 0.04, 0.03)])
        mc, mr, hole, dark, fur = V((0, -0.24, -0.055)), (0.105, 0.09, 0.034), C("120C08"), DARK(), FUR()
        def paint(c, n):
            if within(c - H, mc, mr, 1.12): return hole
            return dark if ridge(c, (16, 16, 3)) < -0.3 or (boss and c.z > H.z + 0.52) else fur
        t = fuse(bm, skull, paint, 0.014, 3400 if boss else 2600, relax=3, cut=lambda b: ellipsoid(b, H + mc, mr, 0, 16, 9), grain=0.009, gfreq=(16, 16, 3))
        for s in (-1, 1):
            q, n = seat(t, H + V((s * 0.095, 0, 0.125)), (0, -1, 0))
            ellipsoid(bm, q + V((0, 0.018, 0)), (0.05, 0.03, 0.034), C("120C08"), 12, 7, sm=True)
            ellipsoid(bm, q + V((0, 0.002, 0)), (0.032, 0.022, 0.02), G(eyec), 10, 6, sm=True)
        def beard(b):   # jeden splývavý vous
            for x, ln in ((-0.09, 0.2), (-0.045, 0.3), (0.0, 0.36), (0.045, 0.29), (0.09, 0.19)):
                rope(b, [(H + V((x, -0.13, -0.11)), 0.045, 0.05), (H + V((x * 1.0, -0.27, -0.15 - ln * 0.35)), 0.042, 0.035), (H + V((x * 0.6, -0.33, -0.12 - ln)), 0.012, 0.012)])
        fuse(bm, beard, C(MOSS) if not boss else C("A8D8B8"), 0.016, 500, relax=3)
        if boss:   # jantarová koruna usazená na temeni
            for k in range(7):
                a = -1.35 + k * 2.7 / 6
                d = V((math.sin(a), -math.cos(a), 0))
                q, _ = seat(t, H + V((0, 0, 0.33)), d)
                up = (d * 0.3 + V((0, 0, 1))).normalized()
                tube(bm, [(q - d * 0.02 - up * 0.03, 0.028, 0.028), (q + up * 0.05, 0.026, 0.026), (q + up * (0.15 + 0.07 * math.cos(a)), 0, 0)], 6, G("FFC24A"), sm=False)

    part("Body", O, body)
    part("Head", H, head)
    for name, s in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s * 0.6, -0.03, 0.88))

        def arm(bm, A=A, s=s):
            rnd = random.Random(40 + s + boss * 7)
            def b_(b):
                ellipsoid(b, A + V((s * 0.0, 0, 0.0)), (0.18, 0.18, 0.18), 0, 14, 9)
                limb(b, [(A + V((0, 0, 0.04)), 0.15), (A + V((s * 0.09, 0.0, -0.28)), 0.13), (A + V((s * 0.13, -0.04, -0.55)), 0.125), (A + V((s * 0.12, -0.11, -0.84)), 0.15), (A + V((s * 0.11, -0.14, -1.02)), 0.11)], rnd, 14, 0.12)
                rope(b, [(A + V((s * 0.08, -0.1, 0.02)), 0.05, 0.05), (A + V((s * 0.19, -0.07, -0.42)), 0.055, 0.055), (A + V((s * 0.14, -0.2, -0.86)), 0.05, 0.05)])
                for k in range(4):   # prsty srostlé s dlaní
                    a = (k - 1.5) * 0.5
                    q = A + V((s * 0.11 + math.sin(a) * 0.11, -0.16 - math.cos(a) * 0.03, -0.98))
                    rope(b, [(q, 0.05, 0.05), (q + V((math.sin(a) * 0.06, -0.05, -0.15)), 0.042, 0.042), (q + V((math.sin(a) * 0.05, 0.0, -0.31)), 0.014, 0.014)])
            dark, fur = DARK(), FUR()
            fuse(bm, b_, lambda c, n: dark if ridge(c) < -0.15 else fur, 0.018, 2600, relax=3, grain=0.014)
        part(name, A, arm)
    for name, s in (("LegL", -1), ("LegR", 1)):
        Lg = O + V((s * 0.2, 0.02, -0.12))

        def leg(bm, Lg=Lg, s=s):
            rnd = random.Random(60 + s)
            def b_(b):
                ellipsoid(b, Lg + V((-s * 0.02, 0, -0.06)), (0.17, 0.18, 0.18), 0, 14, 9)
                limb(b, [(Lg + V((-s * 0.01, 0, -0.04)), 0.16), (Lg + V((s * 0.04, -0.03, -0.38)), 0.15), (Lg + V((s * 0.06, 0.0, -0.7)), 0.16), (Lg + V((s * 0.06, -0.02, -0.9)), 0.2)], rnd, 14, 0.12)
                for k in range(5):   # kořeny místo chodidel
                    a = k * 2 * math.pi / 5 - math.pi / 2
                    q = Lg + V((s * 0.06, -0.02, -0.78)); d = V((math.cos(a), math.sin(a), 0))
                    rope(b, [(q + d * 0.06, 0.09, 0.09), (q + d * 0.2 + V((0, 0, -0.08)), 0.07, 0.065), (q + d * 0.37 + V((0, 0, -0.125)), 0.02, 0.02)])
            dark, fur = DARK(), FUR()
            fuse(bm, b_, lambda c, n: dark if ridge(c) < -0.15 else fur, 0.02, 1900, relax=3, grain=0.016)
        part(name, Lg, leg)


# ================================================================ výtrusník
def sporeling():
    O = V((0, 0, 0.5))
    H = O + V((0, -0.02, 0.62))

    def body(bm):
        def trunk(b):
            tube(b, bs.spline([(O + V((0, 0, -0.33)), 0.1, 0.1), (O + V((0, 0, -0.24)), 0.25, 0.24), (O + V((0, 0, -0.04)), 0.33, 0.31), (O + V((0, 0, 0.22)), 0.3, 0.28), (O + V((0, 0, 0.48)), 0.21, 0.2), (O + V((0, 0, 0.7)), 0.19, 0.18)], 4), 20, 0, sm=True)
        mc, mr, hole, skin = V((0, -0.34, 0.07)), (0.14, 0.11, 0.07), C("3A1420"), LIGHT()
        t = fuse(bm, trunk, lambda c, n: hole if within(c - O, mc, mr, 1.08, n) else skin, 0.012, 2600, cut=lambda b: ellipsoid(b, O + mc, mr, 0, 20, 12), relax=14)
        for s in (-1, 1):
            q, n = seat(t, O + V((s * 0.115, 0, 0.26)), (0, -1, 0))
            ellipsoid(bm, q - n * 0.012, (0.058, 0.066, 0.032), C("1A1014"), 14, 8, sm=True, rot=facing(n))
            ellipsoid(bm, q + n * 0.01, (0.032, 0.04, 0.02), G("FFE07A"), 12, 7, sm=True, rot=facing(n))
        for x in (-0.066, -0.022, 0.022, 0.066):   # zoubky visí z horního rtu
            e, _ = seat(t, O + V((x, 0, 0.165 - abs(x) * 0.3)), (0, -1, 0))
            tube(bm, [(e + V((0, 0.02, 0.0)), 0.017, 0.014), (e + V((0, 0.012, -0.058)), 0, 0)], 6, C("F4EEDC"))
        # prstenec na noze
        tube(bm, bs.spline([(O + V((0, 0, 0.5)), 0.19, 0.18), (O + V((0, 0, 0.45)), 0.25, 0.24), (O + V((0, 0, 0.39)), 0.33, 0.32), (O + V((0, 0, 0.365)), 0.335, 0.325), (O + V((0, 0, 0.375)), 0.27, 0.26)], 3), 22, C("D8C8A8"), sm=True)
        for d, z, r in (((-0.55, 0.8, 0), 0.12, 0.11), ((0.5, 0.85, 0), 0.0, 0.085)):
            mushroom(bm, t, O + V((0, 0, z)), d, r, "8A5AC8", "9DFFE0")

    def head(bm):
        def cap(b):
            tube(b, bs.spline([(H + V((0, 0, -0.02)), 0.56, 0.54), (H + V((0, 0, 0.03)), 0.655, 0.635), (H + V((0, 0, 0.12)), 0.655, 0.635), (H + V((0, 0, 0.27)), 0.54, 0.52), (H + V((0, 0, 0.4)), 0.33, 0.32), (H + V((0, 0, 0.47)), 0.08, 0.08)], 4), 28, 0, sm=True)
        t = fuse(bm, cap, FUR(), 0.035, 1500, relax=4)
        # svítící spodek s mělkými lupeny
        n = 40
        tube(bm, [(H + V((0, 0, -0.005)), 0.57, 0.55, ()), (H + V((0, 0, -0.045)), 0.36, 0.35), (H + V((0, 0, -0.06)), 0.18, 0.17)], n, G("7CFFC8"), sm=False)
        for (a, z, r) in ((-1.2, 0.2, 0.1), (0.1, 0.2, 0.085), (1.3, 0.22, 0.11), (2.5, 0.18, 0.09), (3.7, 0.22, 0.1), (-0.5, 0.36, 0.075), (2.0, 0.37, 0.07)):
            q, nn = seat(t, H + V((0, 0, z)), (math.cos(a), math.sin(a), 0))
            ellipsoid(bm, q - nn * 0.004, (r, r, 0.022), C("F2E6C8"), 14, 6, sm=True, rot=facing(nn))

    part("Body", O, body)
    part("Head", H, head)
    for name, s in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s * 0.28, -0.04, 0.2))
        def arm(bm, A=A, s=s):
            def b_(b):
                ellipsoid(b, A, (0.075, 0.075, 0.075), 0, 12, 8)
                rope(b, [(A, 0.07, 0.07), (A + V((s * 0.12, -0.04, -0.14)), 0.06, 0.06), (A + V((s * 0.15, -0.08, -0.3)), 0.08, 0.08), (A + V((s * 0.15, -0.09, -0.37)), 0.05, 0.05)], 12)
                for k in range(3):   # tři oblé prsty
                    q = A + V((s * 0.15 + (k - 1) * 0.05, -0.1, -0.35))
                    rope(b, [(q, 0.03, 0.03), (q + V(((k - 1) * 0.012, -0.015, -0.06)), 0.026, 0.026), (q + V(((k - 1) * 0.015, -0.02, -0.1)), 0.012, 0.012)])
            fuse(bm, b_, LIGHT(), 0.014, 700, relax=3)
        part(name, A, arm)
    for name, s in (("LegL", -1), ("LegR", 1)):
        Lg = O + V((s * 0.15, 0.0, -0.2))
        def leg(bm, Lg=Lg, s=s):
            def b_(b):
                rope(b, [(Lg + V((0, 0, 0.06)), 0.1, 0.1), (Lg + V((s * 0.01, 0, -0.12)), 0.1, 0.1), (Lg + V((s * 0.02, 0, -0.24)), 0.1, 0.1)], 14)
                ellipsoid(b, Lg + V((s * 0.02, -0.05, -0.235)), (0.12, 0.17, 0.075), 0, 14, 9)
            fuse(bm, b_, DARK(), 0.018, 500, relax=5)
        part(name, Lg, leg)


# ================================================================ duch
def ghost():
    """Hladká splývavá silueta: roucho do ztracena, čistá kápě s temným obličejem, jeden límec, široké rukávy."""
    O = V((0, 0, 1.15))
    H = O + V((0, -0.03, 0.52))

    dark = "0B1618"

    def body(bm):
        def robe(b):   # štíhlý pas, dole se roucho rozplývá do ztracena
            pr = [(0.46, 0.09, 0.08), (0.38, 0.16, 0.115), (0.29, 0.215, 0.145), (0.12, 0.175, 0.135), (-0.04, 0.165, 0.135), (-0.22, 0.19, 0.16), (-0.38, 0.195, 0.165), (-0.52, 0.165, 0.14), (-0.64, 0.09, 0.08)]
            sp = bs.spline([(O + V((0, 0.02 + max(0, -z) ** 2 * 0.16, z)), x, y) for z, x, y in pr], 4)
            tube(b, [(q[0], q[1], q[2], [(0.2 + k * 2 * math.pi / 7 + 0.4 * (q[0].z - O.z), 0.3, 0.12 * min(1, max(0, (0.12 - q[0].z + O.z) / 0.35))) for k in range(7)]) for q in sp], 54, 0, sm=True, ref=V((0, 1, 0)))
        t = fuse(bm, robe, FUR(), 0.013, 3600, relax=3)
        def cape(b):   # krátký pláštík přes ramena, vpředu i vzadu do špičky
            n, rows = 40, []
            for z, x, y in ((0.44, 0.1, 0.1), (0.38, 0.18, 0.14), (0.32, 0.235, 0.165), (0.26, 0.262, 0.182), (0.2, 0.27, 0.19)):
                row = []
                for k in range(n):
                    a = 2 * math.pi * k / n
                    f = max(0.0, (0.38 - z) / 0.18)
                    drop = f * 0.13 * abs(math.cos(a)) ** 3
                    sq = 1 - 0.12 * drop / 0.13
                    row.append(b.verts.new(O + V((math.sin(a) * x, 0.01 - math.cos(a) * y * sq, z - drop))))
                rows.append(row)
            for A_, B_ in zip(rows, rows[1:]):
                for k in range(n):
                    b.faces.new((A_[k], B_[k], B_[(k + 1) % n], A_[(k + 1) % n]))
            for row, z in ((rows[0], 0.46), (rows[-1], 0.16)):   # víčka přes střed
                m = b.verts.new(O + V((0, 0.01, z)))
                for k in range(n):
                    b.faces.new((row[k], row[(k + 1) % n], m))
        fuse(bm, cape, LIGHT(), 0.011, 1800, relax=16)

    def head(bm):
        c, r = H + V((0, 0.02, 0.1)), (0.155, 0.18, 0.19)            # kápě
        cuts = [(H + V((0, -0.2, 0.06)), (0.098, 0.2, 0.135)), (H + V((0, -0.2, 0.14)), (0.062, 0.18, 0.115))]   # otvor nahoře do špičky
        def hood(b):
            ellipsoid(b, c, r, 0, 28, 18)
            rope(b, [(H + V((0, 0.03, 0.02)), 0.14, 0.15), (H + V((0, 0.03, -0.08)), 0.14, 0.13), (H + V((0, 0.035, -0.15)), 0.2, 0.155)], 28)   # splývá na ramena
            rope(b, [(H + V((0, 0.0, 0.2)), 0.1, 0.1), (H + V((0, 0.13, 0.25)), 0.075, 0.07), (H + V((0, 0.25, 0.21)), 0.035, 0.035), (H + V((0, 0.33, 0.12)), 0.008, 0.008)], 18)
        fur, hole = FUR(), C(dark)
        def cut(b):
            for q, e in cuts: ellipsoid(b, q, e, 0, 28, 18)
        fuse(bm, hood, lambda p, n: hole if any(within(p, q, e, 1.06, n) for q, e in cuts) else fur, 0.0095, 3400, relax=14, cut=cut)
        for s in (-1, 1):   # dvě oči ve tmě
            ellipsoid(bm, H + V((s * 0.04, -0.045, 0.085)), (0.024, 0.04, 0.012), G("CFFFF4"), 14, 8, sm=True, rot=roty(s * 20))

    part("Body", O, body)
    part("Head", H, head)
    for name, s in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s * 0.205, 0.0, 0.29))
        def arm(bm, A=A, s=s):
            e = A + V((s * 0.13, -0.14, -0.47))
            cc, cr = e + V((0, -0.01, -0.05)), (0.108, 0.1, 0.15)
            def sleeve(b):
                ellipsoid(b, A, (0.07, 0.07, 0.07), 0, 14, 9)
                rope(b, [(A, 0.066, 0.066), (A + V((s * 0.07, -0.02, -0.2)), 0.066, 0.066), (A + V((s * 0.105, -0.08, -0.36)), 0.09, 0.088), (e, 0.135, 0.125)], 24)
            fur, hole = FUR(), C(dark)
            fuse(bm, sleeve, lambda p, n: hole if within(p, cc, cr, 1.06, n) else fur, 0.0095, 1800, relax=12, cut=lambda b: ellipsoid(b, cc, cr, 0, 24, 16))
            def hand(b):   # štíhlá bledá ruka
                q = e + V((0, -0.005, 0.05))
                rope(b, [(q + V((0, 0, 0.05)), 0.02, 0.02), (q + V((0, -0.005, -0.06)), 0.024, 0.02), (q + V((0, -0.01, -0.12)), 0.036, 0.02), (q + V((0, -0.015, -0.16)), 0.028, 0.016)], 12)
                for k in range(4):
                    x = (k - 1.5) * 0.019
                    rope(b, [(q + V((x, -0.012, -0.14)), 0.011, 0.011), (q + V((x * 1.4, -0.035, -0.21)), 0.0095, 0.0095), (q + V((x * 1.5, -0.03, -0.275)), 0.004, 0.004)], 8)
            fuse(bm, hand, LIGHT(), 0.0055, 900, relax=2)
        part(name, A, arm)
    # tři hladké cípy, které vyrůstají z roucha a vlní se
    for k in range(3):
        s = k - 1
        T = O + V((s * 0.08, 0.055, -0.42))
        def tail(bm, T=T, s=s):
            ln = 0.68 if s == 0 else 0.5
            r = 0.15 if s == 0 else 0.105
            tube(bm, bs.spline([(T + V((0, 0, 0.1)), r * 0.7, r * 0.7), (T, r, r * 0.95), (T + V((s * 0.02, 0.03, -ln * 0.4)), r * 0.74, r * 0.62), (T + V((s * 0.05, 0.1, -ln * 0.75)), r * 0.34, r * 0.28), (T + V((s * 0.1, 0.2, -ln)), 0.004, 0.004)], 5), 18, FUR(), sm=True, ref=V((0, 1, 0)))
        part("Tail%d" % k, T, tail)


SPECIES = {"treant": lambda: tree_body(False), "boss_forest": lambda: tree_body(True), "sporeling": sporeling, "ghost": ghost}
FURC = {"treant": (0.42, 0.31, 0.21), "boss_forest": (0.36, 0.34, 0.3), "sporeling": (0.62, 0.2, 0.3), "ghost": (0.5, 0.78, 0.76)}


def main():
    out = bs.OUT_GAME if "--game" in sys.argv else bs.OUT_LOCAL
    os.makedirs(out, exist_ok=True)
    L.SMOOTH[0] = True
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    for name, fn in SPECIES.items():
        if only and name not in only:
            continue
        L.clear()
        L.PREVIEW["Fur"] = FURC[name]
        fn()
        L.assign(L.PARTS, bs.build_materials())
        L.export(os.path.join(out, name + ".fbx"))
        print("[Forest]", name, "verts=%d" % L.verts(), "parts=%d" % len(L.PARTS))
        if "--norender" not in sys.argv:
            bs.render(name)


main()
