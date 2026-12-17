"""v0.23.0: NPC z Reeky a Sodenu ve stylu postav hráčů varianty B (stejné tělo, klouby a značky HandL/HandR).
Přepíše Resources/Models/Humans/npc_*.fbx (staré verze dělal Tools/blender/fuanoh_humans.py).

    blender -b -P Tools/blender/mobs/npcs.py -- [--only npc_blacksmith] [--game] [--norender]
Materiál Armor = hlavní oděv (hra přebarví barvou NPC z Village/Bakra), ArmorDark = doplňky.
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import humans as hm
from humans import *

OUT_GAME = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Unity", "My project", "Assets", "_Project", "Resources", "Models", "Humans"))
PREV = os.path.normpath(os.path.join(HERE, "..", "previews", "mobs", "npcs"))

NPCS = {
    "npc_blacksmith": dict(fem=0, hair="bald", beard="short", hcol="6A3A1E", outfit="apron", prev=(0.45, 0.3, 0.2)),
    "npc_weapon_merchant": dict(fem=0, hair="short", hcol="3A2418", outfit="tunic", hat="cap", prev=(0.6, 0.2, 0.18)),
    "npc_armor_merchant": dict(fem=0, hair="short", hcol="4A3420", beard="short", outfit="armor", prev=(0.25, 0.35, 0.55)),
    "npc_general_store": dict(fem=1, hair="bun", hcol="3A2214", outfit="dress", prev=(0.65, 0.5, 0.6)),
    "npc_guard": dict(fem=0, hair="short", hcol="2A1A12", outfit="armor", prev=(0.5, 0.15, 0.12)),
    "npc_teleporter": dict(fem=0, hair="short", hcol="8A8A90", beard="short", outfit="robe", hat="hood", prev=(0.25, 0.3, 0.6)),
    "npc_skill_master": dict(fem=0, hair="bald", beard="long", hcol="EEEEEE", outfit="robe", trim=True, prev=(0.55, 0.45, 0.2)),
    "npc_old_woman": dict(fem=1, hair="bun", hcol="BFBEBA", outfit="robe", shawl=True, prev=(0.35, 0.3, 0.4)),
    "npc_villager": dict(fem=0, hair="short", hcol="4A2E1A", outfit="tunic", hat="straw", prev=(0.5, 0.55, 0.4)),
    "npc_storekeeper": dict(fem=0, hair="short", hcol="8A8580", beard="short", outfit="tunic", apron=True, prev=(0.4, 0.32, 0.22)),
    "npc_stablemaster": dict(fem=0, hair="short", hcol="5A3A22", beard="short", outfit="tunic", vest=True, prev=(0.45, 0.4, 0.3)),
    "npc_soden_blacksmith": dict(fem=0, hair="topknot", hcol="2A1A12", beard="long", outfit="apron", prev=(0.45, 0.3, 0.2)),
    "npc_soden_weapon_master": dict(fem=0, hair="short", hcol="2A1A12", beard="short", outfit="armor", prev=(0.55, 0.35, 0.12)),
    "npc_soden_armorer": dict(fem=0, hair="short", hcol="6A6A6A", beard="long", outfit="armor", prev=(0.2, 0.3, 0.55)),
    "npc_soden_merchant": dict(fem=1, hair="long", hcol="1A1411", outfit="dress", prev=(0.6, 0.45, 0.55)),
    "npc_soden_guard": dict(fem=0, hair="short", hcol="2A1A12", outfit="armor", cape=True, prev=(0.2, 0.28, 0.5)),
    "npc_soden_resident": dict(fem=0, hair="short", hcol="3A2618", beard="short", outfit="tunic", prev=(0.6, 0.55, 0.35)),
    # v0.24.0: Přístav Kaleth – opálená kůže, turbany a šátky, rybář, horník a mistr arény
    "npc_fisherman": dict(fem=0, hair="short", hcol="8A8580", beard="long", outfit="tunic", vest=True, hat="fisher", skin="C08A62", prev=(0.35, 0.5, 0.6)),
    "npc_miner": dict(fem=0, hair="bald", hcol="2A1A12", beard="short", outfit="tunic", apron=True, hat="miner", skin="B88460", prev=(0.5, 0.42, 0.3)),
    "npc_arena_master": dict(fem=0, hair="bald", hcol="1A1411", beard="short", outfit="armor", cape=True, skin="A87250", prev=(0.6, 0.15, 0.12)),
    "npc_kaleth_trader": dict(fem=0, hair="bald", hcol="1A1411", beard="short", outfit="robe", hat="turban", skin="B88460", prev=(0.25, 0.4, 0.6)),
    "npc_kaleth_merchant": dict(fem=1, hair="long", hcol="1A1411", outfit="dress", hat="scarf", skin="C89470", prev=(0.6, 0.3, 0.45)),
    "npc_kaleth_smith": dict(fem=0, hair="bald", beard="long", hcol="2A2420", outfit="apron", hat="headband", skin="A87250", prev=(0.45, 0.3, 0.2)),
    "npc_kaleth_guard": dict(fem=0, hair="bald", hcol="1A1411", beard="short", outfit="armor", cape=True, hat="turban", skin="B88460", prev=(0.7, 0.6, 0.35)),
}


def build_npc(mid, o):
    fem = bool(o["fem"])
    j = J[fem]
    B = vb.body_table(fem)
    H = vb.head_table(fem)
    armor, armd = M("Armor"), M("ArmorDark")
    skin = C(o.get("skin", "F0B898" if fem else "E0A888"))
    hair = C(o["hcol"])
    outfit = o["outfit"]
    ex = {}

    def torso(bm):
        neck(bm, skin, fem)
        if outfit == "apron":   # kovář: holý trup pod koženou zástěrou
            B.loft(bm, ZS[:6], NT, C("4A3A2E"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, skin, off=0.0)
            ap = Table([dict(z=1.3, w=0.17, df=0.15, db=0.14), dict(z=1.0, w=0.2, df=0.15, db=0.14), dict(z=0.45, w=0.25, df=0.18, db=0.18)])
            surface_panel(bm, ap, [1.3, 1.18, 1.05, 0.9, 0.75, 0.6, 0.45], -0.85, 0.85, 0.035, 0.012, armor, n=8, edge=armd)
            for s in (-1, 1):
                strand(bm, [surf(CT, 1.29, s * 0.55, 0.03), surf(CT, 1.38, s * 1.3, 0.015), surf(CT, 1.3, s * 2.4, 0.015), surf(CT, 1.0, s * 2.9, 0.035)], 0.03, 0.008, armd, n=4, taper=False)
            belt(bm, B, C(DLEATHER), C(IRON))
            tube(bm, [(surf(ap, 0.82, 0.35, 0.05), 0.02, 0.02), (surf(ap, 0.82, 0.35, 0.05) + V((0, -0.01, -0.12)), 0.02, 0.02)], 6, C(IRON))   # kladívko za zástěrou
            return
        if outfit in ("robe", "dress"):
            B.loft(bm, ZS[:6], NT, C("3A2E26"))
            CT = chest_table(B, 0.05)
            CT.loft(bm, [z for z in ZS if z >= 0.88] + [1.39], NT, armor, off=0.016)
            rob = Table([dict(z=0.92, w=0.2 if not fem else 0.21, df=0.13, db=0.145), dict(z=0.6, w=0.25, df=0.19, db=0.2), dict(z=0.05, w=0.31, df=0.24, db=0.26)])
            rob.loft(bm, [0.92, 0.8, 0.65, 0.5, 0.35, 0.2, 0.06], NT, armor, cap0=False, cap1=False)
            rob.loft(bm, [0.1, 0.06], NT, C(GOLD) if o.get("trim") else armd, off=0.006, cap0=False, cap1=False)
            if outfit == "dress":   # zástěra a šněrovačka
                surface_panel(bm, rob, [0.9, 0.7, 0.5, 0.32], -0.55, 0.55, 0.008, 0.006, C("EEE4CC"), n=5)
                for k in range(4):
                    c = surf(CT, 1.0 + k * 0.05, 0, 0.022)
                    tube(bm, [(c + V((-0.03, 0, 0)), 0.006, 0.006), (c + V((0.03, 0, 0.02)), 0.006, 0.006)], 5, armd)
                B.loft(bm, [0.92, 0.98], NT, armd, off=0.035)
            else:
                surface_panel(bm, rob, [0.9, 0.7, 0.5, 0.3, 0.1], -0.16, 0.16, 0.004, 0.006, armd, n=3, edge=C(GOLD) if o.get("trim") else None)
                B.loft(bm, [0.9, 0.96, 1.02], NT, armd, off=0.034)
            if o.get("shawl"):
                fur = C("6A5A6A")
                cape = Table([dict(z=1.38, w=0.2, df=0.12, db=0.13), dict(z=1.1, w=0.25, df=0.15, db=0.17)])
                surface_panel(bm, cape, [1.38, 1.3, 1.2, 1.1, 1.02], 0, 2 * math.pi, 0.025, 0.012, fur, n=24)
            return
        if outfit == "armor":   # strážný, zbrojíř: plátová kyrys, tasety, nárameníky
            B.loft(bm, ZS[:6], NT, C("3A3030"))
            CT = chest_table(B)
            CT.loft(bm, [z for z in ZS if z >= 0.94] + [1.39], NT, armor, off=0.028)
            c = surf(CT, 1.2, 0, 0.034)
            tube(bm, [(c + V((0, 0.006, 0)), 0.04, 0.04), (c + V((0, -0.006, 0)), 0.04, 0.04)], 12, C(GOLD), ref=V((0, -1, 0)))
            belt(bm, B, C(DLEATHER), C(GOLD))
            for k in range(5):
                a = -1.1 + k * 0.55
                skirt(bm, 0.9, 0.6, 0.19, 0.25, a - 0.25, a + 0.25, armd, edge=C(GOLD), n=3)
            if o.get("cape"):
                cape = Table([dict(z=1.36, w=0.25, df=0.12, db=0.14), dict(z=0.9, w=0.27, df=0.14, db=0.2), dict(z=0.3, w=0.31, df=0.16, db=0.28)])
                surface_panel(bm, cape, [1.36, 1.2, 1.0, 0.8, 0.6, 0.42, 0.3], 1.25, 2 * math.pi - 1.25, 0.03, 0.012, armor, n=14, edge=C(GOLD))
            return
        # tunika (obyvatel, obchodník, skladník, štolba)
        B.loft(bm, ZS[:6], NT, C("4A3A2E"))
        CT = chest_table(B, 0.05)
        CT.loft(bm, [z for z in ZS if z >= 0.88] + [1.39], NT, armor, off=0.014)
        tun = Table([dict(z=0.92, w=0.19, df=0.125, db=0.135), dict(z=0.62, w=0.23, df=0.16, db=0.17)])
        tun.loft(bm, [0.92, 0.8, 0.68, 0.6], NT, armor, cap0=False, cap1=False)
        for s in (-1, 1):   # překřížený límec
            pts = [surf(CT, 1.37 - t * 0.3, s * (0.5 - 0.5 * t), 0.012) for t in [i / 6 for i in range(7)]]
            strand(bm, pts, 0.03, 0.008, armd, n=4, taper=False)
        belt(bm, B, C(LEATHER), C(GOLD) if mid.endswith("merchant") else C(IRON))
        if o.get("apron"):
            surface_panel(bm, tun, [0.9, 0.78, 0.66], -0.6, 0.6, 0.01, 0.008, C("D8CCB0"), n=5)
        if o.get("vest"):
            for s in (-1, 1):
                surface_panel(bm, CT, [0.98, 1.1, 1.22, 1.34], s * 0.25 if s > 0 else -2.6, 2.6 if s > 0 else -0.25, 0.022, 0.01, C(LEATHER), n=7)

    def head(bm):
        base_head(bm, H, skin)
        vb.eyes(bm, H, fem, "5A3A22" if not mid.endswith("teleporter") else "4A80D0", real=True)
        # obočí a ústa – přátelský výraz
        for s in (-1, 1):
            strand(bm, [surf(H, 1.632 + 0.006 * math.sin(t * math.pi), s * (0.2 + t * 0.32), 0.006) for t in (0, 0.5, 1)], 0.016 if fem else 0.02, 0.008, hair, n=4, taper=False)
        strand(bm, [surf(H, 1.502 + 0.004 * abs(t), t * 0.16, 0.004) for t in (-1, -0.5, 0, 0.5, 1)], 0.008, 0.004, C("8A4A3A"), n=4, taper=False)
        ellipsoid(bm, surf(H, 1.545, 0, 0.006), (0.022, 0.02, 0.026), skin, 8, 5)   # nos
        hs = o["hair"]
        if hs == "short":
            vb.WHAIR[0] = 1
            vb.male_hair(bm, H, hair, "w")
        elif hs == "topknot":
            vb.scalp(bm, H, hair, 1.72, 1.55, off=0.008, th=0.014)
            top = V((0, 0.04, 1.86))
            ellipsoid(bm, top, (0.05, 0.05, 0.05), hair, 12, 7)
            tube(bm, [(top + V((0, 0, -0.035)), 0.04, 0.04), (top + V((0, 0, -0.02)), 0.04, 0.04)], 10, C("A8241E"))
        elif hs == "bun":
            vb.scalp(bm, H, hair, 1.73, 1.52, part_a=0.25)
            vb.bangs(bm, H, hair, 5, 1.8, 1.67, 0.6, 0.05, sweep=0.3)
            ellipsoid(bm, V((0, 0.17, 1.72)), (0.08, 0.07, 0.07), hair, 14, 8)
            tube(bm, [(V((-0.07, 0.17, 1.74)), 0.006, 0.006), (V((0.09, 0.18, 1.77)), 0.006, 0.006)], 5, C(GOLD))
        elif hs == "long":
            vb.scalp(bm, H, hair, 1.73, 1.5, part_a=-0.2)
            vb.bangs(bm, H, hair, 6, 1.8, 1.66, 0.7, 0.05, sweep=-0.25)
            for k in range(9):
                a = math.pi + (k - 4) * 0.3
                r = surf(H, 1.64, a, 0.012)
                n = nrm(H, 1.64, a)
                vb.lock(bm, r, r + n * 0.06 + V((0, 0, -0.1)), r + n * 0.08 + V((0, 0.02, -0.3)), r + n * 0.05 + V((0, 0.04, -0.48)), hair, 0.07, 0.03)
        if o.get("beard") == "short":
            surface_panel(bm, H, [1.44, 1.47, 1.5, 1.525], -1.25, 1.25, 0.006, 0.012, hair, n=14)
            for s in (-1, 1):
                strand(bm, [surf(H, 1.515, s * a, 0.012) for a in (0.03, 0.12, 0.2)], 0.016, 0.01, hair, n=4)
        elif o.get("beard") == "long":
            surface_panel(bm, H, [1.44, 1.47, 1.5, 1.525], -1.25, 1.25, 0.006, 0.012, hair, n=14)
            c0 = surf(H, 1.45, 0, 0.0)
            vb.lock(bm, c0 + V((0, 0.02, 0.02)), c0 + V((0, -0.03, -0.06)), c0 + V((0, -0.04, -0.16)), c0 + V((0, -0.03, -0.27)), hair, 0.09, 0.04)
            for s in (-1, 1):
                m = surf(H, 1.512, s * 0.05, 0.012)
                vb.lock(bm, m, m + V((s * 0.04, -0.01, -0.005)), m + V((s * 0.07, 0.0, -0.04)), m + V((s * 0.08, 0.01, -0.1)), hair, 0.022, 0.014)
        hat = o.get("hat")
        if hat == "cap":
            cap(bm, H, 1.71, 0.02, armd)
            surface_panel(bm, H, [1.7, 1.73], 0, 2 * math.pi, 0.028, 0.01, C(GOLD), n=28)
        elif hat == "straw":
            top = H.rows[-1]["z"]
            tube(bm, [(V((0, 0.01, 1.73)), 0.3, 0.3), (V((0, 0.01, 1.76)), 0.22, 0.22), (V((0, 0.01, top + 0.09)), 0.05, 0.05), (V((0, 0.01, top + 0.11)), 0, 0)], 24, C("D8BC70"))
            tube(bm, [(V((0, 0.01, 1.76)), 0.205, 0.205), (V((0, 0.01, 1.8)), 0.17, 0.17)], 24, C("8A3A2A"), cap0=False, cap1=False)
        elif hat == "fisher":   # široký slaměný klobouk rybáře se šňůrkou
            top = H.rows[-1]["z"]
            tube(bm, [(V((0, 0.01, 1.7)), 0.38, 0.38), (V((0, 0.01, 1.73)), 0.36, 0.36), (V((0, 0.01, 1.76)), 0.2, 0.2), (V((0, 0.01, top + 0.06)), 0.16, 0.16), (V((0, 0.01, top + 0.08)), 0, 0)], 24, C("D8BC70"))
            tube(bm, [(V((0, 0.01, 1.765)), 0.19, 0.19), (V((0, 0.01, 1.8)), 0.175, 0.175)], 24, C("3A5A7A"), cap0=False, cap1=False)
        elif hat == "miner":    # kožená přilba s lampičkou
            top = H.rows[-1]["z"]
            tube(bm, [(V((0, 0.012, 1.66)), 0.172, 0.172), (V((0, 0.012, 1.69)), 0.182, 0.182), (V((0, 0.012, 1.8)), 0.17, 0.17), (V((0, 0.012, top + 0.05)), 0.1, 0.1), (V((0, 0.012, top + 0.07)), 0, 0)], 18, C("5A4030"))
            tube(bm, [(V((0, -0.16, 1.76)), 0.03, 0.03), (V((0, -0.2, 1.76)), 0.035, 0.035)], 8, C(IRON), ref=V((0, 0, 1)))
            ellipsoid(bm, V((0, -0.205, 1.76)), (0.025, 0.012, 0.025), G("FFD070"), 8, 4)
        elif hat == "turban":   # turban: navinuté pruhy látky a drahokam vpředu
            for k, (z, r) in enumerate(((1.64, 0.168), (1.7, 0.182), (1.76, 0.182), (1.82, 0.165), (1.87, 0.13))):
                tube(bm, [(V((0, 0.012 + 0.004 * (k % 2), z - 0.03)), r, r * 1.02), (V((0, 0.012 + 0.004 * (k % 2), z + 0.03)), r * 0.98, r)], 16, armor if k % 2 == 0 else armd)
            ellipsoid(bm, V((0, 0.012, 1.9)), (0.11, 0.11, 0.05), armor, 12, 6)
            ellipsoid(bm, V((0, -0.172, 1.74)), (0.024, 0.014, 0.03), C("40A0C0"), 8, 4)
        elif hat == "scarf":    # šátek přes vlasy a ramena
            HH = scaled(H, 1.12, 1.12)
            surface_panel(bm, HH, [1.46, 1.52, 1.58, 1.64, 1.7, 1.76, 1.82, 1.86], 0.9, 2 * math.pi - 0.9, 0.02, 0.01, armd, n=22, edge=C(GOLD))
            surface_panel(bm, HH, [1.74, 1.8, 1.85, 1.87], -0.9, 0.9, 0.02, 0.01, armd, n=10, edge=C(GOLD))
        elif hat == "headband":
            surface_panel(bm, H, [1.68, 1.72], 0, 2 * math.pi, 0.02, 0.01, C("A82A20"), n=28)
        elif hat == "hood":
            HH = scaled(H, 1.14, 1.14)
            surface_panel(bm, HH, [1.44, 1.5, 1.56, 1.62, 1.68, 1.74, 1.8, 1.84], 0.85, 2 * math.pi - 0.85, 0.02, 0.01, armor, n=22, edge=C(GOLD))
            surface_panel(bm, HH, [1.72, 1.78, 1.83, 1.85], -0.85, 0.85, 0.02, 0.01, armor, n=10, edge=C(GOLD))

    sleeve, fore_m, hand, pants, boot = armor, armor, skin, C("4A3E30"), C(DLEATHER)
    if outfit == "apron":
        sleeve, fore_m = skin, skin

        def fore(bm, E, W, d, s):
            tube(bm, [(W - d * 0.08, 0.05, 0.05), (W + d * 0.015, 0.06, 0.058)], NL, C(LEATHER))
        ex = dict(fore=fore)
    elif outfit == "armor":
        def upper(bm, S, E, d, s):
            pauldron(bm, S, s, armor, edge=C(GOLD))

        def fore(bm, E, W, d, s):
            tube(bm, [(E + d * 0.05, 0.062, 0.062), (W - d * 0.01, 0.054, 0.052), (W + d * 0.015, 0.058, 0.056)], NL, armd)

        def shin(bm, K, A, s):
            dome(bm, K + V((0, -0.06, 0.0)), (0.06, 0.05, 0.05), armd, rot=rotx(90), frac=0.25, th=0.01, edge=C(GOLD))
        sleeve, fore_m, hand, pants = C("3A3030"), C("3A3030"), C(DLEATHER), C("3A3030")
        ex = dict(upper=upper, fore=fore, shin=shin, cuff=C(GOLD))
    elif outfit in ("robe", "dress"):
        def fore(bm, E, W, d, s):
            wide = outfit == "robe"
            tube(bm, [(E - d * 0.06, 0.07, 0.07), (E + d * 0.06, 0.09 if wide else 0.06, 0.09 if wide else 0.06), (W, 0.13 if wide else 0.055, 0.12 if wide else 0.052)], NL, armor, cap0=False, cap1=False)
            tube(bm, [(W - d * 0.005, 0.132 if wide else 0.058, 0.122 if wide else 0.055), (W + d * 0.015, 0.132 if wide else 0.058, 0.122 if wide else 0.055)], NL, C(GOLD) if o.get("trim") else armd, cap0=False, cap1=False)
        ex = dict(fore=fore)
        boot = C("4A3424")
    else:
        def fore(bm, E, W, d, s):
            tube(bm, [(W - d * 0.04, 0.05, 0.05), (W + d * 0.012, 0.054, 0.052)], NL, armd)
        ex = dict(fore=fore)

    part("Torso", (0, 0, j["hip"]), torso)
    part("Head", (0, 0, j["neck"]), head)
    hm.markers(H, j)
    vb.limbs(fem, sleeve, fore_m, hand, pants, boot, ex)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    out = OUT_GAME if "--game" in argv else os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    for mid, o in NPCS.items():
        if only and mid not in only:
            continue
        clear()
        PREVIEW["Armor"] = o["prev"]
        PREVIEW["ArmorDark"] = None
        build_npc(mid, o)
        if o["fem"]:
            fs = FEM_SCALE[0]
            for ob in PARTS:
                ob.location = ob.location * fs
                ob.data.transform(Matrix.Scale(fs, 4))
            for ob in MARKERS:
                ob.location = ob.location * fs
        assign(PARTS, build_materials())
        export(os.path.join(out, mid + ".fbx"))
        print("[Npcs]", mid, "verts=%d" % verts())
        if "--norender" not in argv:
            render_tiles(mid, PREV, yaw_list=(("front", -28),), face=False)


if __name__ == "__main__":
    main()
