"""Listy bossů na výběr: previews/bosses/<boss>.png (varianty A | B | C) a přehled all_bosses.png."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.normpath(os.path.join(HERE, "..", "previews", "bosses", "tiles"))
O = os.path.dirname(T)
NAMES = {"boss_orc_warlord": "Gorthak, vojevůdce orků", "boss_bestial_captain": "Náčelník Kostěného klanu", "boss_nevreth": "Morvak, pán Nevrethu",
         "boss_mine": "Hrudar, pán Černé rudy", "boss_wolf_king": "Vlčí král", "boss_rock_ape": "Skalní kolos", "boss_temple": "Kharzul, strážce pečeti"}
try:
    F = ImageFont.truetype("arial.ttf", 30); FS = ImageFont.truetype("arial.ttf", 44)
except Exception:
    F = FS = ImageFont.load_default()
CH = {"boss_orc_warlord": "A", "boss_bestial_captain": "B", "boss_nevreth": "A", "boss_mine": "B", "boss_wolf_king": "A", "boss_rock_ape": "A", "boss_temple": "A"}   # v0.23.1: vybrané varianty
rows = []
for b, nm in NAMES.items():
    tiles = []
    for v in CH[b]:
        p = os.path.join(T, "%s_%s_front.png" % (b, v))
        im = Image.open(p).convert("RGB")
        pb = p.replace("_front", "_back")
        if os.path.exists(pb):   # postavy: zepředu + zezadu vedle sebe
            bk = Image.open(pb).convert("RGB")
            both = Image.new("RGB", (im.width * 2, im.height)); both.paste(im, (0, 0)); both.paste(bk, (im.width, 0)); im = both
        im = im.resize((int(im.width * 560 / im.height), 560))
        tiles.append(im)
    W = sum(t.width for t in tiles) + 40
    sh = Image.new("RGB", (W, 640), (40, 44, 52))
    d = ImageDraw.Draw(sh)
    d.text((16, 8), nm, fill=(240, 230, 210), font=F)
    x = 10
    for v, t in zip(CH[b], tiles):
        sh.paste(t, (x, 70)); d.text((x + 12, 76), v, fill=(255, 210, 90), font=FS); x += t.width + 10
    sh.save(os.path.join(O, b + ".png")); rows.append(sh)
W = max(r.width for r in rows)
allim = Image.new("RGB", (W, 640 * len(rows)), (40, 44, 52))
for i, r in enumerate(rows):
    allim.paste(r, (0, 640 * i))
allim.save(os.path.join(O, "all_bosses.png"))
allim.resize((W // 3, 640 * len(rows) // 3)).save(os.path.join(O, "_small.png"))
print("ok", len(rows))
