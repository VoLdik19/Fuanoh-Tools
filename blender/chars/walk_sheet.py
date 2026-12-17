"""Složí náhledy walk_demo do porovnání: řádek = postava, sloupce = teď (krok, švih) | návrh (krok, švih)."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, "..", "previews", "chars", "walk_demo"))
F = ImageFont.truetype("arial.ttf", 28)
rows = []
for ch, nm in (("shaman_m", "Šaman"), ("shaman_f", "Šamanka"), ("ninja_m", "Ninja"), ("ninja_f", "Ninja žena")):
    tiles, labels = [], []
    for st, sl in (("ted", "TEĎ"), ("navrh", "NÁVRH")):
        for tg in ("krok", "svih"):
            for v in ("bok", "predni"):
                im = Image.open(os.path.join(D, "%s_%s_%s_%s.png" % (ch, st, tg, v))).convert("RGB")
                im = im.crop((60, 120, im.width - 60, im.height - 20)).resize((240, 480))
                tiles.append(im); labels.append("%s %s" % (sl, "krok" if tg == "krok" else "švih nohy"))
    W = 240 * len(tiles) + 30
    r = Image.new("RGB", (W, 540), (40, 44, 52)); d = ImageDraw.Draw(r)
    d.text((10, 6), nm, fill=(240, 230, 210), font=F)
    x = 0
    for i, (t, l) in enumerate(zip(tiles, labels)):
        if i == 4: x += 30
        r.paste(t, (x, 56)); 
        if i % 2 == 0: d.text((x + 8, 36), l, fill=(255, 210, 90) if "NÁVRH" in l else (200, 200, 210), font=ImageFont.truetype("arial.ttf", 20))
        x += 240
    rows.append(r)
out = Image.new("RGB", (rows[0].width, 540 * len(rows)))
for i, r in enumerate(rows): out.paste(r, (0, 540 * i))
p = os.path.join(os.path.dirname(D), "walk_navrh.png"); out.save(p); out.resize((out.width // 2, out.height // 2)).save(os.path.join(D, "_s.png")); print(p, out.size)
