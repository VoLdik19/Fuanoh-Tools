"""Návrh úprav chůze (jen náhledy, nic do hry): současný stav vs. kulové klouby + dělené roucho.
    blender -b -P chars/walk_demo.py      → previews/chars/walk_demo/*.png, pak python chars/walk_sheet.py
Pózy podle hry (Rigs.cs): stehno ±35°, koleno 4 + 60·max(0, sin(fáze − 1,1)); roucho: kroky × 0,7."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import variant_b as vb
from chars_lib import *
from mathutils import Matrix, Vector as V

OUT = os.path.normpath(os.path.join(HERE, "..", "previews", "chars", "walk_demo"))


def obj(n):
    return next((o for o in PARTS if o.name == n), None)


def rot_about(o, pivot, ang):
    """Otočí díl kolem osy X v bodě pivot (díl má počátek v kloubu)."""
    o.location = pivot + Matrix.Rotation(ang, 3, "X") @ (o.location - pivot) if False else o.location
    o.rotation_euler = (ang, 0, 0)


def pose(phase, k=1.0):
    sw = math.sin(phase) * 35 * k
    kl = 4 + max(0, math.sin(phase - 1.1)) * 60 * k
    kr = 4 + max(0, math.sin(phase + math.pi - 1.1)) * 60 * k
    angs = {"L": math.radians(-sw), "R": math.radians(sw)}          # záporné = noha dopředu (model kouká na −Y)
    knees = {"L": math.radians(kl), "R": math.radians(kr)}
    for s in "LR":
        leg, shin = obj("Leg" + s), obj("Shin" + s)
        P = leg.location.copy()
        a = angs[s]
        leg.rotation_euler = (a, 0, 0)
        shin.location = P + Matrix.Rotation(a, 3, "X") @ (shin.location - P)
        shin.rotation_euler = (a + knees[s], 0, 0)
        arm, fore = obj("Arm" + s), obj("Fore" + s)
        b = -a * 0.6
        S = arm.location.copy()
        arm.rotation_euler = (b, 0, 0)
        fore.location = S + Matrix.Rotation(b, 3, "X") @ (fore.location - S)
        fore.rotation_euler = (b - math.radians(12), 0, 0)
    f, bk = obj("RobeF"), obj("RobeB")
    if f:
        f.rotation_euler = (min(angs.values()) * 0.9, 0, 0)
        bk.rotation_euler = (max(angs.values()) * 0.9, 0, 0)


def main():
    os.makedirs(OUT, exist_ok=True)
    for cls, fem in [tuple(x.split(":")) for x in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["shaman:0", "shaman:1", "ninja:0", "ninja:1"])]:
        fem = fem == "1"
        for opt in ((True,) if "NAVRH_ONLY" in os.environ else (False, True)):
            for ph, tag in ((math.pi / 2, "krok"), (1.1 + math.pi / 2, "svih")):
                clear()
                vb.OPT["hipball"] = opt
                vb.OPT["robe_split"] = opt
                PREVIEW["Armor"] = PREVIEW_ARMOR[cls]; PREVIEW["ArmorDark"] = None
                vb.build(cls, fem)
                fs = FEM_SCALE[0] if fem else 1.0
                if fs != 1.0:
                    for ob in PARTS:
                        ob.location = ob.location * fs
                        ob.data.transform(Matrix.Scale(fs, 4))
                k = 0.7 if (opt and cls == "shaman") else 1.0
                pose(ph, k)
                assign(PARTS, build_materials())
                name = "%s_%s_%s_%s" % (cls, "f" if fem else "m", "navrh" if opt else "ted", tag)
                render_tiles(name, OUT, yaw_list=(("bok", -90), ("predni", -35), ("zadni", 145)), face=False)
                print("[Walk]", name)


main()
