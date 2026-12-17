"""v0.23.0: remaster zvířat (šakal, vlk, kanec, medvěd, tygr) ve stylu nových postav hráčů.

Spuštění:  blender -b -P Tools/blender/mobs/beasts.py -- [--only wolf,bear] [--game] [--norender]
  --game     FBX rovnou do Unity (Resources/Models/Animals/<druh>.fbx), jinak do mobs/out/
  bez --norender vykreslí dlaždice do previews/mobs/ (list: python mobs/sheet.py beasts)

Díly (počátek = kloub, čte je QuadrupedRig v Rigs.cs):
  Body (počátek v bocích – medvěd se zvedá na zadní), Neck, Head, Jaw (dolní čelist, kloub u ucha), Tail,
  Leg0..3 (rameno/kyčel → loket/koleno), Shin0..3 (loket/koleno → tlapa); 0/1 přední, 2/3 zadní, 0/2 strana -X.
Materiály: Fur / Dark / Light (přebarví hra podle MobDef.color), Col_RRGGBB (pevné), Glow_RRGGBB (svítí).
Souřadnice: Z nahoru, zvíře kouká do -Y, 1 jednotka = 1 m před MobDef.scale.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chars"))
import chars_lib as L
from chars_lib import tube, ellipsoid, part, C, G, M, loft

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None
GAME = "--game" in ARGS
NORENDER = "--norender" in ARGS
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT_GAME = os.path.join(ROOT, "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Animals")
OUT_LOCAL = os.path.join(HERE, "out")
PREV = os.path.normpath(os.path.join(HERE, "..", "previews", "mobs"))

FUR, DARK, LIGHT = (lambda: M("Fur")), (lambda: M("Dark")), (lambda: M("Light"))
NOSE, CLAW, TOOTH, MOUTH = "1A1414", "E8DFC8", "F4EEDC", "5A1E22"
EYE = "FF6A1A"
PREVIEW_FUR = {"dog": (0.62, 0.47, 0.32), "wolf": (0.52, 0.5, 0.47), "boar": (0.42, 0.31, 0.22),
               "bear": (0.38, 0.27, 0.19), "tiger": (0.92, 0.56, 0.16)}


def spline(pts, res=4):
    """Catmull-Rom přes body trubice [(bod, rx, ry)] – hladké tělo bez zlomů."""
    if len(pts) < 3:
        return pts
    P = [(V(p[0]), p[1], p[2]) for p in pts]
    out = []
    n = len(P)
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        tip = p2[1] <= 0 and p2[2] <= 0
        for k in range(res):
            t = k / res
            if tip and k > 0:
                break
            t2, t3 = t * t, t * t * t
            def cr(a, b, c, d):
                return 0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
            pos = cr(p0[0], p1[0], p2[0], p3[0])
            rx = max(0.002, cr(p0[1], p1[1], p2[1], p3[1])) if not tip else p1[1] * (1 - t)
            ry = max(0.002, cr(p0[2], p1[2], p2[2], p3[2])) if not tip else p1[2] * (1 - t)
            out.append((pos, rx, ry))
    out.append(pts[-1])
    return out


def clumps(bm, items, mat):
    """Oblé chomáče srsti: [(střed, směr, délka, šířka)] – protažené elipsoidy zúžené ke špičce."""
    for c, d, ln, w in items:
        d = V(d).normalized()
        c = V(c)
        tube(bm, spline([(c - d * ln * 0.15, w * 0.6, w * 0.5), (c + d * ln * 0.25, w, w * 0.8), (c + d * ln * 0.65, w * 0.6, w * 0.5), (c + d * ln, 0, 0)], 3), 8, mat, sm=True)


def bands(bm, sp, ys, w=0.035, a_max=1.75, mat=None):
    """Pruhy přes hřbet: tenké zúžené pásy těsně nad povrchem trubice sp v polohách ys (y)."""
    mat = C("1E1612") if mat is None else mat
    for yk, (y, amax) in enumerate(ys):
        # najdi kroužek na y
        best = min(range(len(sp) - 1), key=lambda i: abs(V(sp[i][0]).y - y))
        c, rx, ry = V(sp[best][0]), sp[best][1], sp[best][2]
        rings = []
        n = 12
        for k in range(n + 1):
            a = -amax + 2 * amax * k / n       # 0 = nahoře, ±pi/2 = boky
            taper = math.sin(math.pi * k / n) ** 0.6
            ww = w * (0.25 + 0.75 * taper)
            wob = 0.025 * math.sin(a * 3 + yk)
            ring = []
            for dy, off in ((-ww, 1.025), (ww, 1.025), (ww, 1.0), (-ww, 1.0)):
                ring.append(c + V((math.sin(a) * rx * off, dy + wob + 0.04 * math.sin(a * 1.5) * (1 if yk % 2 else -1), math.cos(a) * ry * off)))
            rings.append(ring)
        loft(bm, rings, mat, sm=True)


def shade(bm, mat_fur, belly=-0.45, back=None, stripes=None, light_front=None):
    """Fur plochy: břicho světlejší, hřbet tmavší, pruhy (freq, šířka) podle Y."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    fur, dark, light, stripe = M("Fur"), M("Dark"), M("Light"), C("1E1612")
    for f in bm.faces:
        if f.material_index != fur:
            continue
        n, c = f.normal, f.calc_center_median()
        if stripes:
            freq, width, axis = stripes
            co = c.y if axis == "y" else c.z
            wob = math.sin(c.z * 23 + c.x * 9) * 0.06
            if ((co + wob) * freq) % 1.0 < width and n.z > -0.4 and abs(c.x) > 0.02:
                f.material_index = stripe
                continue
        if belly is not None and n.z < belly:
            f.material_index = light
        elif back is not None and n.z > back:
            f.material_index = dark
        elif light_front is not None and n.y < light_front:
            f.material_index = light


def tufts(bm, base_pts, mat, length=0.07, width=0.03):
    """Chomáče srsti: [(bod, směr)] → zúžené trojboké hroty."""
    for p, d in base_pts:
        d = V(d).normalized()
        tube(bm, [(V(p) - d * 0.01, width, width * 0.7), (V(p) + d * length * 0.6, width * 0.6, width * 0.45), (V(p) + d * length, 0, 0)], 5, mat, sm=True)


def eye(bm, c, side, r=0.028, glow=EYE, brow=None, angry=0.4):
    """Svítící oko ve tvaru mandle (mírně šikmé, „zlé“), nad ním tmavé obočí."""
    c = V(c)
    rot = L.rotz(side * 70) @ L.rotx(-8) @ L.roty(side * angry * 30)
    ellipsoid(bm, c, (r * 1.25, r * 0.55, r * 0.75), G(glow), 10, 6, sm=True, rot=rot)
    ellipsoid(bm, c + V((side * r * 0.25, -r * 0.35, 0)), (r * 0.35, r * 0.3, r * 0.6), C("1A0A06"), 8, 5, sm=True, rot=rot)
    if brow is not None:
        b0 = c + V((-side * r * 0.9, -r * 0.3, r * 0.75))
        b1 = c + V((side * r * 1.3, r * 0.3, r * 1.15))
        tube(bm, [(b0, r * 0.35, r * 0.25), (b0.lerp(b1, 0.5) + V((0, -r * 0.2, r * 0.25)), r * 0.45, r * 0.32), (b1, r * 0.2, r * 0.15)], 6, brow, sm=True)


def claws(bm, c, fwd, n=3, spread=0.035, r=0.012, ln=0.045):
    for k in range(n):
        x = (k - (n - 1) / 2) * spread
        p = V(c) + V((x, 0, 0))
        tube(bm, [(p, r, r), (p + V(fwd) * ln * 0.6 + V((0, 0, -ln * 0.25)), r * 0.6, r * 0.6), (p + V(fwd) * ln + V((0, 0, -ln * 0.55)), 0, 0)], 5, C(CLAW), sm=True)


# ================================================================ obecný čtyřnožec
def quad(P):
    """P: slovník rozměrů a callbacků (viz jednotlivé druhy níže)."""
    hip = V((0, P["hy"], P["hz"] + 0.06))
    neck0, head0 = V(P["neck0"]), V(P["head0"])

    def body(bm):
        rings = P["body"]   # [(y, z, rx, ry, bumps?)]
        pts = [((0, y, z), rx, ry) + ((bp,) if bp else ()) for (y, z, rx, ry, *rest) in rings for bp in [rest[0] if rest else None]]
        sp = spline(pts, 4)
        tube(bm, sp, 18, FUR(), sm=True)
        if P.get("bands"):
            bands(bm, sp, P["bands"])
        if "body_extra" in P:
            P["body_extra"](bm)
        shade(bm, FUR(), belly=P.get("belly", -0.5), back=P.get("back"), stripes=P.get("stripes"))

    def neck(bm):
        d = head0 - neck0
        tube(bm, [(neck0 - d * 0.35, P["neck_r"][0] * 1.05, P["neck_r"][1] * 1.05), (neck0, P["neck_r"][0], P["neck_r"][1]),
                  (neck0 + d * 0.55, P["neck_r"][0] * 0.85, P["neck_r"][1] * 0.9), (head0 + d * 0.15, P["neck_r"][0] * 0.75, P["neck_r"][1] * 0.8)], 16, FUR(), sm=True)
        if "neck_extra" in P:
            P["neck_extra"](bm)
        shade(bm, FUR(), belly=P.get("belly", -0.5) + 0.1, stripes=P.get("stripes"))

    part("Body", hip, body)
    part("Neck", neck0, neck)
    part("Head", head0, P["head"])
    part("Jaw", P["jaw0"], P["jaw"])
    part("Tail", P["tail0"], P["tail"])
    for i in range(4):
        front = i < 2
        s = -1 if i % 2 == 0 else 1
        x = s * P["lx"]
        if front:
            J = V((x, P["fy"], P["sh"]))
            K = V((x * 0.97, P["fy"] + P.get("elbow_back", 0.04), P["sh"] * 0.5))
        else:
            J = V((x, P["hy"], P["hz"]))
            K = V((x * 0.97, P["hy"] - P.get("knee_fwd", 0.12), P["hz"] * 0.6))

        def leg(bm, J=J, K=K, front=front, s=s):
            P["leg"](bm, J, K, front, s)

        def shin(bm, K=K, front=front, s=s):
            P["shin"](bm, K, front, s)
        part("Leg%d" % i, J, leg)
        part("Shin%d" % i, K, shin)


# ---------------------------------------------------------------- nohy (šelmy)
def cat_leg(lw):
    def leg(bm, J, K, front, s):
        up = J + V((0, 0, 0.1))
        if front:
            tube(bm, spline([(up, 0.085 * lw, 0.11 * lw), (J, 0.082 * lw, 0.1 * lw), (J.lerp(K, 0.55), 0.06 * lw, 0.07 * lw), (K, 0.05 * lw, 0.055 * lw), (K - V((0, 0, 0.035)), 0.045 * lw, 0.05 * lw)], 3), 12, FUR(), sm=True)
        else:
            mid = J.lerp(K, 0.5) + V((0, -0.025, 0))
            tube(bm, spline([(up + V((0, 0.04, 0)), 0.1 * lw, 0.13 * lw), (J + V((0, 0.02, 0)), 0.105 * lw, 0.13 * lw), (mid, 0.08 * lw, 0.1 * lw), (K, 0.052 * lw, 0.058 * lw), (K - V((0, -0.015, 0.035)), 0.048 * lw, 0.052 * lw)], 3), 12, FUR(), sm=True)
        shade(bm, FUR(), belly=-0.75)

    def shin(bm, K, front, s):
        ellipsoid(bm, K, (0.056 * lw, 0.058 * lw, 0.058 * lw), FUR(), 12, 8, sm=True)   # kloub – zakryje spoj dílů
        if front:
            Wr = V((K.x, K.y - 0.01, 0.1))
            paw = V((K.x, K.y - 0.05, 0.035))
            tube(bm, spline([(K + V((0, 0, 0.025)), 0.05 * lw, 0.055 * lw), (K.lerp(Wr, 0.5), 0.04 * lw, 0.044 * lw), (Wr, 0.036 * lw, 0.04 * lw), (paw + V((0, 0.02, 0.015)), 0.045 * lw, 0.035 * lw)], 3), 12, FUR(), sm=True)
        else:
            Hk = V((K.x, K.y + 0.16, K.z * 0.55))
            paw = V((K.x, K.y + 0.12, 0.035))
            tube(bm, spline([(K + V((0, -0.01, 0.025)), 0.052 * lw, 0.058 * lw), (K.lerp(Hk, 0.5), 0.042 * lw, 0.05 * lw), (Hk, 0.034 * lw, 0.042 * lw), (Hk.lerp(paw, 0.55), 0.033 * lw, 0.036 * lw), (paw + V((0, 0.02, 0.015)), 0.042 * lw, 0.034 * lw)], 3), 12, FUR(), sm=True)
        ellipsoid(bm, paw, (0.055 * lw, 0.07 * lw, 0.035 * lw), M("Dark"), 12, 6, sm=True)
        claws(bm, paw + V((0, -0.06 * lw, 0.0)), (0, -1, 0), n=3, spread=0.028 * lw, r=0.009 * lw, ln=0.035 * lw)
    return leg, shin


# ---------------------------------------------------------------- hlava šelmy (pes, vlk, tygr)
def canine_head(H0, hd, snout=1.0, ear=1.0, cat=False, ruff=False):
    """H0 = kloub hlavy (týl). hd = velikost lebky. Vrací (head, jaw, jaw0)."""
    sk = H0 + V((0, -hd * 0.45, hd * 0.15))            # střed lebky
    m0 = sk + V((0, -hd * 0.55, -hd * 0.12))            # kořen čenichu
    tip = m0 + V((0, -hd * 0.95 * snout, -hd * 0.08))   # špička nosu
    J0 = sk + V((0, hd * 0.05, -hd * 0.38))             # kloub čelisti

    def head(bm):
        ellipsoid(bm, sk, (hd * 0.6, hd * 0.62, hd * 0.52), FUR(), 16, 10, sm=True)
        ellipsoid(bm, sk + V((0, hd * 0.25, -hd * 0.05)), (hd * 0.5, hd * 0.45, hd * 0.45), FUR(), 14, 8, sm=True)
        # horní čelist / čenich
        tube(bm, [(m0 + V((0, hd * 0.2, 0.0)), hd * 0.42, hd * 0.36), (m0, hd * 0.36, hd * 0.3), (m0.lerp(tip, 0.55), hd * 0.25 * (1.25 if cat else 1), hd * 0.2),
                  (tip + V((0, hd * 0.08, 0)), hd * 0.17 * (1.3 if cat else 1), hd * 0.14), (tip, 0, 0)], 14, FUR(), sm=True)
        # nos
        ellipsoid(bm, tip + V((0, hd * 0.03, hd * 0.03)), (hd * (0.12 if cat else 0.1), hd * 0.07, hd * 0.07), C(NOSE), 10, 6, sm=True)
        # horní tesáky (vyčnívají přes dolní čelist)
        for s in (-1, 1):
            t0 = m0.lerp(tip, 0.72) + V((s * hd * 0.13, 0, -hd * 0.16))
            tube(bm, [(t0, hd * 0.035, hd * 0.035), (t0 + V((0, -hd * 0.01, -hd * 0.13)), 0, 0)], 6, C(TOOTH), sm=True)
        # oči, obočí
        for s in (-1, 1):
            eye(bm, sk + V((s * hd * 0.34, -hd * 0.45, hd * 0.12)), s, r=hd * 0.12, brow=M("Dark"))
        # uši (zploštělé trojboké, vnitřek světlý)
        for s in (-1, 1):
            e0 = sk + V((s * hd * 0.32, hd * 0.05, hd * 0.38))
            if cat:
                tube(bm, [(e0, hd * 0.16, hd * 0.06), (e0 + V((s * hd * 0.06, hd * 0.02, hd * 0.14)), hd * 0.1, hd * 0.045), (e0 + V((s * hd * 0.08, hd * 0.03, hd * 0.22)), 0, 0)], 8, FUR(), sm=True)
                tube(bm, [(e0 + V((0, -hd * 0.045, 0.0)), hd * 0.1, hd * 0.02), (e0 + V((s * hd * 0.06, -hd * 0.03, hd * 0.15)), 0, 0)], 6, M("Light"), sm=True)
            else:
                d = V((s * 0.25, 0.12, 1)).normalized()
                tube(bm, [(e0, hd * 0.17 * ear, hd * 0.07), (e0 + d * hd * 0.3 * ear, hd * 0.09 * ear, hd * 0.04), (e0 + d * hd * 0.5 * ear, 0, 0)], 8, M("Dark"), sm=True)
                tube(bm, [(e0 + V((0, -hd * 0.05, 0.01)), hd * 0.11 * ear, hd * 0.02), (e0 + d * hd * 0.36 * ear + V((0, -hd * 0.04, 0)), 0, 0)], 6, M("Light"), sm=True)
        if ruff:   # hříva / límec srsti na lících
            items = []
            for s in (-1, 1):
                for k, (dz, dl) in enumerate(((-0.28, 0.5), (-0.05, 0.55), (0.18, 0.42))):
                    p = sk + V((s * hd * 0.42, hd * 0.1, hd * dz))
                    items.append((p, (s * 0.75, 0.6, -0.25 + k * 0.2), hd * dl, hd * 0.17))
            clumps(bm, items, FUR())
        if cat:   # vousky
            for s in (-1, 1):
                for k in range(3):
                    w0 = m0.lerp(tip, 0.7) + V((s * hd * 0.2, 0, -hd * 0.02 * k))
                    tube(bm, [(w0, hd * 0.012, hd * 0.012), (w0 + V((s * hd * 0.5, hd * 0.05, hd * (0.06 - 0.06 * k))), 0, 0)], 4, C("F0EAD8"), sm=True)
        if cat:   # pruhy na čele
            for k, dz in enumerate((0.25, 0.35, 0.45)):
                for s2 in (-1, 1):
                    p0 = sk + V((s2 * hd * 0.08, -hd * 0.5 + k * hd * 0.06, hd * dz))
                    tube(bm, [(p0, hd * 0.03, hd * 0.02), (p0 + V((s2 * hd * 0.15, hd * 0.05, hd * 0.02)), hd * 0.02, hd * 0.015), (p0 + V((s2 * hd * 0.25, hd * 0.12, 0)), 0, 0)], 6, C("1E1612"), sm=True)
                pc = sk + V((s2 * hd * 0.5, -hd * 0.1, hd * (0.05 - 0.12 * k)))
                for s3 in (-1, 1):
                    q = sk + V((s3 * hd * 0.56, -hd * 0.12 + k * hd * 0.1, hd * (0.08 - 0.12 * k)))
                    tube(bm, [(q, hd * 0.02, hd * 0.03), (q + V((-s3 * hd * 0.1, -hd * 0.1, hd * 0.02)), 0, 0)], 6, C("1E1612"), sm=True)
        shade(bm, FUR(), belly=-0.35)

    def jaw(bm):
        j1 = tip + V((0, hd * 0.12, -hd * 0.2))
        tube(bm, [(J0 + V((0, hd * 0.05, 0)), hd * 0.3, hd * 0.16), (J0.lerp(j1, 0.4) + V((0, 0, -hd * 0.04)), hd * 0.26, hd * 0.14), (j1 + V((0, hd * 0.05, 0)), hd * 0.15, hd * 0.08), (j1, 0, 0)], 12, M("Light"), sm=True)
        # tlama (vnitřek) a jazyk
        tube(bm, [(J0 + V((0, -hd * 0.05, hd * 0.1)), hd * 0.2, hd * 0.03), (j1 + V((0, hd * 0.12, hd * 0.07)), hd * 0.1, hd * 0.02), (j1 + V((0, hd * 0.05, hd * 0.07)), 0, 0)], 8, C(MOUTH), sm=True)
        for s in (-1, 1):
            t0 = J0.lerp(j1, 0.75) + V((s * hd * 0.12, 0, hd * 0.08))
            tube(bm, [(t0, hd * 0.03, hd * 0.03), (t0 + V((0, 0, hd * 0.1)), 0, 0)], 6, C(TOOTH), sm=True)
    return head, jaw, J0


def bushy_tail(T, dirs, r, mat_tip="Light", n=6):
    def tail(bm):
        pts = [(T, r * 0.45, r * 0.45)]
        p = V(T)
        for k, d in enumerate(dirs):
            p = p + V(d)
            f = (k + 1) / len(dirs)
            rr = r * (0.7 + 0.5 * math.sin(f * math.pi)) if f < 1 else 0
            pts.append((p, rr, rr))
        tube(bm, spline(pts[:-1], 3), 12, FUR(), sm=True, cap1=False)
        tube(bm, [(pts[-2][0], pts[-2][1], pts[-2][2]), (pts[-1][0], 0, 0)], 12, M(mat_tip), sm=True, cap0=False)
        shade(bm, FUR(), belly=None, back=0.6)
    return tail


# ================================================================ druhy
def wolf(k=1.0, saddle=True, ruff=True):
    lw = 1.0
    leg, shin = cat_leg(lw)
    hd = 0.34
    neck0 = V((0, -0.62, 0.86))
    head0 = V((0, -0.8, 0.98))
    head, jaw, J0 = canine_head(head0, hd, snout=1.0, ear=1.0, ruff=ruff)

    def neck_extra(bm):
        if ruff:   # hříva: vroubkovaný límec srsti kolem krku (hrboly po obvodu), směrem dozadu se rozšiřuje
            d = (head0 - neck0)
            sc = [(a, 0.32, 0.22) for a in [k * math.pi / 5 for k in range(10)]]
            tube(bm, [(neck0 + d * 0.75, 0.13, 0.15, sc), (neck0 + d * 0.35, 0.17, 0.19, sc), (neck0 - d * 0.1, 0.2, 0.22, sc), (neck0 - d * 0.35, 0.16, 0.18, sc)], 30, M("Dark"), sm=True, rot=0.15)

    P = dict(lx=0.13, fy=-0.42, hy=0.42, sh=0.56, hz=0.56, neck0=neck0, head0=head0, neck_r=(0.12, 0.14),
             body=[(0.7, 0.66, 0.07, 0.07), (0.62, 0.69, 0.16, 0.17), (0.4, 0.71, 0.2, 0.2), (0.05, 0.7, 0.19, 0.19),
                   (-0.3, 0.74, 0.22, 0.24), (-0.55, 0.78, 0.21, 0.24), (-0.7, 0.82, 0.15, 0.18), (-0.76, 0.85, 0.08, 0.1)],
             belly=-0.6, neck_extra=neck_extra,
             head=head, jaw=jaw, jaw0=J0, tail0=V((0, 0.66, 0.74)),
             tail=bushy_tail(V((0, 0.66, 0.74)), [(0, 0.12, 0.0), (0, 0.15, -0.07), (0, 0.13, -0.12), (0, 0.08, -0.13), (0, 0.04, -0.08)], 0.07),
             leg=leg, shin=shin)
    quad(P)


def dog():
    """Šakal: štíhlejší, větší uši, kratší srst, bez hřívy."""
    lw = 0.85
    leg, shin = cat_leg(lw)
    hd = 0.3
    neck0 = V((0, -0.52, 0.72))
    head0 = V((0, -0.68, 0.84))
    head, jaw, J0 = canine_head(head0, hd, snout=1.1, ear=1.45)
    P = dict(lx=0.1, fy=-0.35, hy=0.35, sh=0.47, hz=0.47, neck0=neck0, head0=head0, neck_r=(0.09, 0.11),
             body=[(0.58, 0.56, 0.05, 0.05), (0.52, 0.58, 0.13, 0.14), (0.32, 0.59, 0.16, 0.16), (0.0, 0.58, 0.15, 0.15),
                   (-0.28, 0.61, 0.17, 0.19), (-0.48, 0.65, 0.16, 0.19), (-0.6, 0.69, 0.11, 0.14), (-0.64, 0.71, 0.06, 0.07)],
             belly=-0.6, head=head, jaw=jaw, jaw0=J0, tail0=V((0, 0.56, 0.6)),
             tail=bushy_tail(V((0, 0.56, 0.6)), [(0, 0.1, -0.03), (0, 0.12, -0.08), (0, 0.1, -0.12), (0, 0.05, -0.12), (0, 0.02, -0.06)], 0.05, mat_tip="Dark"),
             leg=leg, shin=shin)
    quad(P)


def tiger():
    lw = 1.25
    leg, shin = cat_leg(lw)
    hd = 0.34
    neck0 = V((0, -0.78, 0.82))
    head0 = V((0, -0.95, 0.9))
    head, jaw, J0 = canine_head(head0, hd, snout=0.55, ear=1.0, cat=True)
    ST = (7.0, 0.3, "y")

    def body_extra(bm):
        pass

    def tail(bm):
        T = V((0, 0.86, 0.72))
        pts = [(T, 0.06, 0.06), (T + V((0, 0.2, -0.06)), 0.055, 0.055), (T + V((0, 0.42, -0.2)), 0.05, 0.05), (T + V((0, 0.62, -0.32)), 0.045, 0.045),
               (T + V((0, 0.82, -0.28)), 0.045, 0.045), (T + V((0, 0.95, -0.14)), 0.045, 0.045), (T + V((0, 1.0, 0.0)), 0.04, 0.04)]
        tube(bm, pts, 10, FUR(), sm=True)
        tube(bm, [(pts[-1][0], 0.04, 0.04), (pts[-1][0] + V((0, 0.03, 0.06)), 0.03, 0.03), (pts[-1][0] + V((0, 0.04, 0.09)), 0, 0)], 10, C("1E1612"), sm=True)
        for t in (0.25, 0.45, 0.62, 0.78, 0.9):   # kroužky na ocase
            i = int(t * (len(pts) - 1)); c0 = pts[i][0].lerp(pts[min(i + 1, len(pts) - 1)][0], t * (len(pts) - 1) - i)
            d = (pts[min(i + 1, len(pts) - 1)][0] - pts[i][0]).normalized()
            tube(bm, [(c0 - d * 0.018, 0.052, 0.052), (c0 + d * 0.018, 0.052, 0.052)], 10, C("1E1612"), sm=True)

    BANDS = [(y, 1.5 + 0.25 * math.sin(i * 1.7)) for i, y in enumerate([-0.62, -0.48, -0.33, -0.18, -0.04, 0.1, 0.24, 0.38, 0.52, 0.66])]
    P = dict(lx=0.15, fy=-0.55, hy=0.52, sh=0.55, hz=0.55, neck0=neck0, head0=head0, neck_r=(0.15, 0.16), bands=BANDS,
             body=[(0.92, 0.66, 0.07, 0.07), (0.84, 0.69, 0.19, 0.19), (0.55, 0.7, 0.22, 0.21), (0.1, 0.67, 0.2, 0.19),
                   (-0.35, 0.71, 0.24, 0.24), (-0.68, 0.76, 0.23, 0.24), (-0.86, 0.8, 0.17, 0.18), (-0.93, 0.82, 0.09, 0.1)],
             belly=-0.45, body_extra=body_extra,
             head=head, jaw=jaw, jaw0=J0, tail0=V((0, 0.86, 0.72)), tail=tail, leg=leg, shin=shin, elbow_back=0.05)
    quad(P)


def bear():
    lw = 1.75
    hd = 0.42

    def leg(bm, J, K, front, s):
        up = J + V((0, 0, 0.14))
        tube(bm, [(up, 0.15, 0.17), (J, 0.15, 0.17), (J.lerp(K, 0.55), 0.12, 0.13), (K, 0.1, 0.105), (K - V((0, 0, 0.04)), 0.095, 0.1)], 12, FUR(), sm=True)
        shade(bm, FUR(), belly=-0.8)

    def shin(bm, K, front, s):
        paw = V((K.x, K.y - 0.06, 0.06))
        tube(bm, [(K + V((0, 0, 0.03)), 0.1, 0.105), (K.lerp(paw, 0.6), 0.09, 0.095), (paw + V((0, 0.02, 0.04)), 0.1, 0.09)], 12, FUR(), sm=True)
        ellipsoid(bm, paw, (0.11, 0.13, 0.065), M("Dark"), 12, 7, sm=True)
        claws(bm, paw + V((0, -0.11, 0.01)), (0, -1, 0), n=4, spread=0.045, r=0.016, ln=0.075)

    neck0 = V((0, -0.72, 0.98))
    head0 = V((0, -0.9, 1.0))
    sk = head0 + V((0, -hd * 0.4, hd * 0.12))
    m0 = sk + V((0, -hd * 0.5, -hd * 0.15))
    tip = m0 + V((0, -hd * 0.55, -hd * 0.05))
    J0 = sk + V((0, hd * 0.05, -hd * 0.35))

    def head(bm):
        ellipsoid(bm, sk, (hd * 0.62, hd * 0.6, hd * 0.55), FUR(), 16, 10, sm=True)
        tube(bm, [(m0 + V((0, hd * 0.15, 0)), hd * 0.4, hd * 0.34), (m0, hd * 0.34, hd * 0.29), (tip + V((0, hd * 0.06, 0)), hd * 0.24, hd * 0.2), (tip, 0, 0)], 14, M("Light"), sm=True)
        ellipsoid(bm, tip + V((0, hd * 0.03, hd * 0.06)), (hd * 0.13, hd * 0.08, hd * 0.08), C(NOSE), 10, 6, sm=True)
        for s in (-1, 1):
            eye(bm, sk + V((s * hd * 0.3, -hd * 0.47, hd * 0.12)), s, r=hd * 0.09, brow=M("Dark"))
            ellipsoid(bm, sk + V((s * hd * 0.42, hd * 0.05, hd * 0.45)), (hd * 0.15, hd * 0.07, hd * 0.14), FUR(), 10, 6, sm=True)
            ellipsoid(bm, sk + V((s * hd * 0.42, hd * 0.0, hd * 0.45)), (hd * 0.09, hd * 0.03, hd * 0.08), M("Light"), 8, 5, sm=True)
            t0 = m0.lerp(tip, 0.7) + V((s * hd * 0.13, 0, -hd * 0.17))
            tube(bm, [(t0, hd * 0.035, hd * 0.035), (t0 + V((0, 0, -hd * 0.12)), 0, 0)], 6, C(TOOTH), sm=True)
        shade(bm, FUR(), belly=-0.4)

    def jaw(bm):
        j1 = tip + V((0, hd * 0.15, -hd * 0.2))
        tube(bm, [(J0 + V((0, hd * 0.05, 0)), hd * 0.32, hd * 0.15), (J0.lerp(j1, 0.45), hd * 0.27, hd * 0.13), (j1, hd * 0.16, hd * 0.08), (j1 + V((0, -hd * 0.06, 0)), 0, 0)], 12, M("Light"), sm=True)
        tube(bm, [(J0 + V((0, -hd * 0.04, hd * 0.09)), hd * 0.2, hd * 0.03), (j1 + V((0, hd * 0.08, hd * 0.07)), hd * 0.1, hd * 0.02), (j1 + V((0, 0, hd * 0.07)), 0, 0)], 8, C(MOUTH), sm=True)
        for s in (-1, 1):
            t0 = J0.lerp(j1, 0.78) + V((s * hd * 0.12, 0, hd * 0.08))
            tube(bm, [(t0, hd * 0.03, hd * 0.03), (t0 + V((0, 0, hd * 0.1)), 0, 0)], 6, C(TOOTH), sm=True)

    def body_extra(bm):
        # chomáče srsti na hrbu a bocích
        pts = []
        for k in range(10):
            y = -0.55 + k * 0.1
            pts.append((V((0, y, 1.2 - abs(y + 0.45) * 0.25)), (0, 0.6, 1), 0.16, 0.06))
        for s in (-1, 1):   # hustá srst za lopatkami a na plecích
            for k in range(4):
                pts.append((V((s * 0.33, -0.5 + k * 0.1, 0.98 - k * 0.04)), (s * 0.7, 0.6, 0.3), 0.18, 0.08))
        clumps(bm, pts, M("Fur"))

    def tail(bm):
        T = V((0, 0.86, 0.85))
        ellipsoid(bm, T + V((0, 0.05, 0)), (0.07, 0.07, 0.06), FUR(), 10, 6, sm=True)

    P = dict(lx=0.24, fy=-0.48, hy=0.5, sh=0.62, hz=0.62, neck0=neck0, head0=head0, neck_r=(0.25, 0.27),
             body=[(0.9, 0.8, 0.1, 0.1), (0.82, 0.83, 0.32, 0.32), (0.5, 0.86, 0.4, 0.4), (0.05, 0.9, 0.41, 0.42),
                   (-0.4, 0.98, 0.44, 0.48), (-0.65, 0.98, 0.38, 0.42), (-0.8, 0.98, 0.28, 0.3), (-0.86, 0.98, 0.15, 0.16)],
             belly=-0.6, body_extra=body_extra,
             head=head, jaw=jaw, jaw0=J0, tail0=V((0, 0.86, 0.85)), tail=tail, leg=leg, shin=shin, elbow_back=0.03, knee_fwd=0.1)
    quad(P)


def boar():
    lw = 1.3

    def leg(bm, J, K, front, s):
        up = J + V((0, 0, 0.12))
        tube(bm, [(up, 0.11, 0.13), (J, 0.11, 0.13), (J.lerp(K, 0.55), 0.08, 0.09), (K, 0.06, 0.065), (K - V((0, 0, 0.03)), 0.055, 0.06)], 12, FUR(), sm=True)
        shade(bm, FUR(), belly=-0.8)

    def shin(bm, K, front, s):
        hoof = V((K.x, K.y - 0.02, 0.0))
        tube(bm, [(K + V((0, 0, 0.02)), 0.06, 0.065), (K.lerp(hoof, 0.6), 0.048, 0.05), (hoof + V((0, 0, 0.07)), 0.05, 0.052)], 12, FUR(), sm=True)
        for t in (-1, 1):   # rozdělené kopýtko
            tube(bm, [(hoof + V((t * 0.022, 0, 0.07)), 0.026, 0.035), (hoof + V((t * 0.024, -0.02, 0.0)), 0.03, 0.04)], 8, C("2A2020"), sm=True)

    neck0 = V((0, -0.5, 0.66))
    head0 = V((0, -0.68, 0.62))
    sk = head0 + V((0, -0.12, 0.04))
    m0 = sk + V((0, -0.22, -0.06))
    tip = m0 + V((0, -0.26, -0.06))
    J0 = sk + V((0, 0.0, -0.14))

    def head(bm):
        ellipsoid(bm, sk, (0.22, 0.24, 0.22), FUR(), 16, 10, sm=True)
        tube(bm, [(m0 + V((0, 0.1, 0.02)), 0.19, 0.18), (m0, 0.16, 0.15), (tip + V((0, 0.04, 0)), 0.11, 0.1), (tip, 0.1, 0.09)], 14, FUR(), sm=True)
        # pyšťák
        tube(bm, [(tip, 0.1, 0.09), (tip + V((0, -0.025, 0)), 0.1, 0.09)], 14, C("C88878"), sm=True)
        for s in (-1, 1):
            ellipsoid(bm, tip + V((s * 0.035, -0.026, 0.0)), (0.018, 0.008, 0.024), C(NOSE), 8, 5, sm=True)
            eye(bm, sk + V((s * 0.15, -0.14, 0.07)), s, r=0.032, brow=M("Dark"))
            # uši (sklopené dopředu)
            e0 = sk + V((s * 0.13, 0.05, 0.17))
            tube(bm, [(e0, 0.06, 0.025), (e0 + V((s * 0.07, -0.06, 0.06)), 0.04, 0.018), (e0 + V((s * 0.1, -0.12, 0.05)), 0, 0)], 8, M("Dark"), sm=True)
            # velké zahnuté kly
            k0 = tip + V((s * 0.08, 0.08, -0.05))
            tube(bm, [(k0, 0.025, 0.025), (k0 + V((s * 0.05, -0.04, 0.02)), 0.022, 0.022), (k0 + V((s * 0.08, -0.04, 0.09)), 0.016, 0.016), (k0 + V((s * 0.06, 0.0, 0.16)), 0, 0)], 8, C(TOOTH), sm=True)
        shade(bm, FUR(), belly=-0.45)

    def jaw(bm):
        j1 = tip + V((0, 0.06, -0.08))
        tube(bm, [(J0 + V((0, 0.04, 0)), 0.15, 0.08), (J0.lerp(j1, 0.5), 0.12, 0.06), (j1, 0.08, 0.04), (j1 + V((0, -0.03, 0)), 0, 0)], 12, M("Light"), sm=True)
        tube(bm, [(J0 + V((0, -0.03, 0.04)), 0.1, 0.015), (j1 + V((0, 0.04, 0.03)), 0.05, 0.01), (j1 + V((0, 0, 0.03)), 0, 0)], 8, C(MOUTH), sm=True)

    def body_extra(bm):
        # hřbetní hřbet štětin
        pts = []
        for k in range(16):
            y = -0.58 + k * 0.075
            z = 0.98 - (abs(y + 0.4) ** 1.6) * 0.45
            for s in (-1, 0, 1):
                pts.append((V((s * 0.05, y, z + (0.0 if s else 0.03))), (s * 0.4, 0.55, 1)))
        tufts(bm, pts, M("Dark"), length=0.15, width=0.035)

    def tail(bm):
        T = V((0, 0.72, 0.68))
        tube(bm, [(T, 0.03, 0.03), (T + V((0, 0.07, -0.03)), 0.025, 0.025), (T + V((0, 0.1, -0.1)), 0.02, 0.02), (T + V((0, 0.08, -0.16)), 0.012, 0.012)], 8, FUR(), sm=True)
        tufts(bm, [(T + V((0, 0.08, -0.16)), (0, -0.2, -1))], M("Dark"), length=0.07, width=0.025)

    P = dict(lx=0.18, fy=-0.36, hy=0.4, sh=0.4, hz=0.4, neck0=neck0, head0=head0, neck_r=(0.24, 0.27),
             body=[(0.76, 0.6, 0.08, 0.08), (0.7, 0.63, 0.26, 0.27), (0.45, 0.66, 0.33, 0.33), (0.05, 0.68, 0.33, 0.34),
                   (-0.3, 0.72, 0.35, 0.38), (-0.5, 0.72, 0.3, 0.33), (-0.58, 0.7, 0.2, 0.22)],
             belly=-0.6, body_extra=body_extra,
             head=head, jaw=jaw, jaw0=J0, tail0=V((0, 0.72, 0.68)), tail=tail, leg=leg, shin=shin, elbow_back=0.02, knee_fwd=0.06)
    quad(P)


SPECIES = {"dog": dog, "wolf": wolf, "boar": boar, "bear": bear, "tiger": tiger}


# ================================================================ opice a golem (ApeRig: Body, Head, ArmL, ArmR, LegL, LegR – stejné klouby jako dřív)
def rock(bm, c, r, mat, seed=0, n=6):
    """Kámen: hrubý elipsoid s rozházenými vrcholy, ploché stínování."""
    import random
    rnd = random.Random(seed)
    fs = ellipsoid(bm, c, r, mat, n, max(3, n - 2), sm=False)
    vs = {v for f in fs for v in f.verts}
    for v in vs:
        d = v.co - V(c)
        v.co = V(c) + d * (0.85 + rnd.random() * 0.3)
    return fs


def crack(bm, pts, col="FF6A20", w=0.018):
    tube(bm, [(V(p), w, w) for p in pts[:-1]] + [(V(pts[-1]), 0, 0)], 5, G(col), sm=True)


def ape():
    O = V((0, 0, 1.0))
    H = O + V((0, -0.24, 1.0))

    def body(bm):
        tube(bm, spline([(O + V((0, 0.03, -0.14)), 0.36, 0.3), (O + V((0, 0.0, 0.25)), 0.5, 0.4), (O + V((0, -0.08, 0.62)), 0.64, 0.47),
                         (O + V((0, -0.14, 0.88)), 0.56, 0.4), (O + V((0, -0.18, 1.02)), 0.3, 0.26), (O + V((0, -0.2, 1.08)), 0, 0)], 3), 18, FUR(), sm=True)
        # světlá hruď
        # kamenné desky na hřbetě a ramenou
        for i, (x, y, z, rr) in enumerate([(-0.25, 0.32, 0.72, 0.17), (0.25, 0.32, 0.72, 0.17), (0.0, 0.36, 0.5, 0.18), (-0.18, 0.28, 0.92, 0.14), (0.18, 0.28, 0.92, 0.14), (0.0, 0.3, 0.3, 0.14)]):
            rock(bm, O + V((x, y, z)), (rr, rr * 0.7, rr * 0.8), C("5A5654"), seed=i)
        clumps(bm, [(O + V((sx * 0.5, 0.0, 0.55 + k * 0.1)), (sx, 0.3, -0.4), 0.2, 0.07) for sx in (-1, 1) for k in range(3)], M("Dark"))
        for sx in (-1, 1):   # prsní svaly a břišní srst
            ellipsoid(bm, O + V((sx * 0.2, -0.4, 0.72)), (0.24, 0.12, 0.17), FUR(), 12, 7, sm=True)
        clumps(bm, [(O + V((math.sin(a) * 0.38, -math.cos(a) * 0.3, -0.05)), (math.sin(a) * 0.4, -math.cos(a) * 0.4, -1), 0.18, 0.07)
                    for a in [k * 2 * math.pi / 14 for k in range(14)]], FUR())
        shade(bm, FUR(), belly=None, back=0.7)

    def head(bm):
        ellipsoid(bm, H + V((0, -0.08, 0.16)), (0.24, 0.22, 0.22), FUR(), 14, 9, sm=True)
        ellipsoid(bm, H + V((0, -0.24, 0.07)), (0.17, 0.13, 0.12), M("Light"), 12, 7, sm=True)     # čenich
        for s2 in (-1, 1):
            ellipsoid(bm, H + V((s2 * 0.05, -0.36, 0.1)), (0.025, 0.012, 0.018), C(NOSE), 8, 5, sm=True)
            eye(bm, H + V((s2 * 0.1, -0.27, 0.2)), s2, r=0.04, glow="FF5A1A")
            ellipsoid(bm, H + V((s2 * 0.23, -0.04, 0.17)), (0.04, 0.05, 0.06), M("Light"), 8, 5, sm=True)   # uši
            t0 = H + V((s2 * 0.08, -0.33, 0.0))
            tube(bm, [(t0, 0.02, 0.02), (t0 + V((0, -0.01, 0.07)), 0, 0)], 6, C(TOOTH), sm=True)
        tube(bm, [(H + V((-0.2, -0.27, 0.27)), 0.05, 0.04), (H + V((0, -0.31, 0.25)), 0.055, 0.045), (H + V((0.2, -0.27, 0.27)), 0.05, 0.04)], 8, M("Dark"), sm=True)   # obočí
        tube(bm, [(H + V((0, -0.33, 0.03)), 0.1, 0.012), (H + V((0, -0.34, 0.03)), 0.1, 0.012)], 8, C(MOUTH), sm=True)
        rock(bm, H + V((0, 0.02, 0.36)), (0.12, 0.1, 0.07), C("5A5654"), seed=9)

    part("Body", O, body)
    part("Head", H, head)
    for name, s2 in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s2 * 0.62, -0.1, 0.66))

        def arm(bm, A=A, s2=s2):
            tube(bm, spline([(A + V((0, 0, 0.08)), 0.2, 0.2), (A + V((s2 * 0.04, -0.03, -0.3)), 0.18, 0.18), (A + V((s2 * 0.05, -0.06, -0.55)), 0.13, 0.14),
                             (A + V((s2 * 0.06, -0.1, -0.85)), 0.15, 0.15), (A + V((s2 * 0.06, -0.1, -0.98)), 0.14, 0.13)], 3), 14, FUR(), sm=True)
            fist = A + V((s2 * 0.06, -0.1, -1.1))
            ellipsoid(bm, fist, (0.19, 0.17, 0.16), M("Dark"), 12, 8, sm=True)
            for k in range(4):   # klouby prstů
                ellipsoid(bm, fist + V(((k - 1.5) * 0.08, -0.12, -0.06)), (0.05, 0.05, 0.05), M("Dark"), 8, 5, sm=True)
            rock(bm, A + V((s2 * 0.12, 0.02, 0.12)), (0.16, 0.14, 0.11), C("5A5654"), seed=20 + s2)
            clumps(bm, [(A + V((s2 * 0.12, 0.05, -0.55 - k * 0.08)), (s2, 0.5, -0.5), 0.14, 0.05) for k in range(3)], FUR())
        part(name, A, arm)
    for name, s2 in (("LegL", -1), ("LegR", 1)):
        Lg = O + V((s2 * 0.3, 0.0, -0.1))

        def leg(bm, Lg=Lg):
            tube(bm, spline([(Lg + V((0, 0, 0.08)), 0.2, 0.2), (Lg + V((0, -0.05, -0.4)), 0.17, 0.17), (Lg + V((0, -0.07, -0.75)), 0.13, 0.13)], 3), 12, FUR(), sm=True)
            ellipsoid(bm, Lg + V((0, -0.14, -0.84)), (0.15, 0.2, 0.08), M("Dark"), 12, 6, sm=True)
        part(name, Lg, leg)


def golem(glow="FF6A20"):
    O = V((0, 0, 1.05))
    H = O + V((0, -0.14, 1.1))
    G1 = glow

    def body(bm):
        # trup z velkých balvanů (pánev, břicho, hrudník) – mezi nimi tmavá „malta“ se žhnoucí září
        rock(bm, O + V((0, 0.02, -0.05)), (0.42, 0.34, 0.24), FUR(), seed=1, n=7)
        rock(bm, O + V((0, -0.02, 0.32)), (0.5, 0.4, 0.26), FUR(), seed=2, n=7)
        rock(bm, O + V((0, -0.06, 0.74)), (0.74, 0.5, 0.36), FUR(), seed=3, n=8)
        ellipsoid(bm, O + V((0, -0.02, 0.4)), (0.4, 0.32, 0.55), M("Dark"), 10, 7, sm=True)
        ellipsoid(bm, O + V((0, -0.55, 0.74)), (0.11, 0.05, 0.11), G(G1), 10, 6, sm=True)   # žhnoucí jádro
        for k in range(5):
            a = k * 1.25 + 0.3
            crack(bm, [O + V((0, -0.56, 0.74)), O + V((math.cos(a) * 0.2, -0.56, 0.74 + math.sin(a) * 0.14)), O + V((math.cos(a) * 0.38, -0.48, 0.74 + math.sin(a) * 0.24))], G1)
        for (x, y, z, sd) in [(-0.22, 0.4, 0.95, 11), (0.22, 0.4, 0.95, 12), (0.0, 0.45, 0.72, 13)]:
            rock(bm, O + V((x, y, z)), (0.15, 0.12, 0.2), M("Dark"), seed=sd, n=5)
        for s2 in (-1, 1):   # ramena
            rock(bm, O + V((s2 * 0.6, -0.02, 0.98)), (0.26, 0.24, 0.18), FUR(), seed=14 + s2, n=6)

    def head(bm):
        rock(bm, H + V((0, -0.04, 0.16)), (0.22, 0.22, 0.2), FUR(), seed=30, n=6)
        tube(bm, [(H + V((-0.18, -0.2, 0.22)), 0.06, 0.05), (H + V((0.18, -0.2, 0.22)), 0.06, 0.05)], 5, M("Dark"), sm=False)
        for s2 in (-1, 1):
            eye(bm, H + V((s2 * 0.09, -0.23, 0.15)), s2, r=0.045, glow=G1)
        crack(bm, [H + V((0, -0.24, 0.36)), H + V((0.02, -0.25, 0.28)), H + V((-0.01, -0.25, 0.24))], G1, 0.014)

    part("Body", O, body)
    part("Head", H, head)
    for name, s2 in (("ArmL", -1), ("ArmR", 1)):
        A = O + V((s2 * 0.72, -0.05, 0.78))

        def arm(bm, A=A, s2=s2):
            rock(bm, A + V((s2 * 0.03, 0, -0.2)), (0.2, 0.19, 0.3), FUR(), seed=40 + s2, n=6)
            rock(bm, A + V((s2 * 0.06, -0.06, -0.66)), (0.17, 0.16, 0.26), FUR(), seed=42 + s2, n=6)
            rock(bm, A + V((s2 * 0.07, -0.1, -1.08)), (0.27, 0.24, 0.22), M("Dark"), seed=44 + s2, n=6)   # pěst
            ellipsoid(bm, A + V((s2 * 0.05, -0.04, -0.43)), (0.12, 0.12, 0.1), M("Dark"), 8, 5, sm=True)
            crack(bm, [A + V((s2 * 0.2, -0.08, -0.25)), A + V((s2 * 0.22, -0.1, -0.45)), A + V((s2 * 0.19, -0.12, -0.7))], G1, 0.014)
        part(name, A, arm)
    for name, s2 in (("LegL", -1), ("LegR", 1)):
        Lg = O + V((s2 * 0.32, 0.0, -0.12))

        def leg(bm, Lg=Lg, s2=s2):
            rock(bm, Lg + V((0, -0.02, -0.22)), (0.22, 0.21, 0.28), FUR(), seed=50 + s2, n=6)
            rock(bm, Lg + V((0, -0.06, -0.66)), (0.19, 0.19, 0.24), FUR(), seed=52 + s2, n=6)
            rock(bm, Lg + V((0, -0.14, -0.88)), (0.22, 0.27, 0.09), M("Dark"), seed=54 + s2, n=6)
        part(name, Lg, leg)


SPECIES.update({"ape": ape, "golem": golem})
PREVIEW_FUR.update({"ape": (0.45, 0.42, 0.4), "golem": (0.36, 0.34, 0.38)})


# ---------------------------------------------------------------- náhledy
def render(name):
    os.makedirs(PREV, exist_ok=True)
    piv = bpy.data.objects.new("Piv", None)
    bpy.context.scene.collection.objects.link(piv)
    for ob in L.PARTS:
        ob.parent = piv
    sc, cam = L._scene_setup(900, 640)
    bpy.context.view_layer.update()
    zs = [(ob.matrix_world @ V(c)).z for ob in L.PARTS for c in ob.bound_box]
    ys = [(ob.matrix_world @ V(c)).y for ob in L.PARTS for c in ob.bound_box]
    size = max(max(zs), (max(ys) - min(ys)) * 0.75)
    for tag, yaw, tilt in (("side", -62, 82), ("front", -28, 80), ("face", -18, 84)):
        piv.rotation_euler = (0, 0, math.radians(yaw))
        if tag == "face":
            hz = [(ob.matrix_world @ V(c)) for ob in L.PARTS if ob.name == "Head" for c in ob.bound_box]
            bpy.context.view_layer.update()
            hz = [(ob.matrix_world @ V(c)) for ob in L.PARTS if ob.name == "Head" for c in ob.bound_box]
            cz = sum(p.z for p in hz) / 8
            cam.data.ortho_scale = size * 0.55
            cam.location = (sum(p.x for p in hz) / 8, -12, cz)
        else:
            cam.data.ortho_scale = size * 1.55
            cam.location = (0, -12, size * 0.5)
        cam.rotation_euler = (math.radians(tilt), 0, 0)
        cam.location = (cam.location[0], -12, cam.location[2] + 12 * math.cos(math.radians(tilt)))
        sc.render.resolution_x, sc.render.resolution_y = 900, 640
        sc.render.filepath = os.path.join(PREV, "%s_%s.png" % (name, tag))
        bpy.ops.render.render(write_still=True)


def preview_fur(name):
    L.PREVIEW["Fur"] = PREVIEW_FUR[name]


_orig_build = L.build_materials


def build_materials(suffix=""):
    mats = []
    for n in L.MAT_ORDER:
        m = bpy.data.materials.new(n + suffix)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        fur = L.PREVIEW.get("Fur", (0.5, 0.45, 0.4))
        if n == "Fur":
            c = fur
        elif n == "Dark":
            c = tuple(x * 0.62 for x in fur)
        elif n == "Light":
            c = tuple(x + (y - x) * 0.5 for x, y in zip(fur, (0.92, 0.86, 0.74)))
        elif n in ("Armor", "ArmorDark"):
            c = L.PREVIEW["Armor"] if n == "Armor" else tuple(x * 0.68 for x in L.PREVIEW["Armor"])
        else:
            c = L.hexcol(n.split("_")[1])
        b.inputs["Base Color"].default_value = (*L.lin(c), 1)
        b.inputs["Roughness"].default_value = 0.8
        if n.startswith("Glow_"):
            b.inputs["Emission Color"].default_value = (*L.lin(c), 1)
            b.inputs["Emission Strength"].default_value = 4.0
        mats.append(m)
    return mats


def main():
    out = OUT_GAME if GAME else OUT_LOCAL
    os.makedirs(out, exist_ok=True)
    L.SMOOTH[0] = True
    for name, fn in SPECIES.items():
        if ONLY and name not in ONLY:
            continue
        L.clear()
        preview_fur(name)
        fn()
        L.assign(L.PARTS, build_materials())
        L.export(os.path.join(out, name + ".fbx"))
        print("[Beasts]", name, "verts=%d" % L.verts(), "parts=%d" % len(L.PARTS))
        if not NORENDER:
            render(name)


if __name__ == "__main__":
    main()
