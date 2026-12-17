"""Složí dlaždice varianty do jednoho listu: řádky = povolání, sloupce = muž (zepředu, zezadu, tvář) | žena (...).
    python sheet.py A            -> previews/players_vA.png
    python sheet.py compare      -> previews/players_compare.png (originál + A..D, jen pohled zepředu)
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.normpath(os.path.join(HERE, "..", "previews"))
CL = ["warrior", "shaman", "ninja", "cromer"]
CZ = {"warrior": "Válečník", "shaman": "Šaman", "ninja": "Ninja", "cromer": "Sura"}
NAMES = {"A": "A – Hrdinská klasika", "B": "B – Stylizovaná", "C": "C – Hranatý low-poly", "D": "D – Elegantní štíhlá"}


def font(sz):
    for f in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def variant(tag):
    d = os.path.join(PREV, "chars", tag)
    fw, fh, face = 420, 900, 420
    colw = fw * 2 + face
    head = 120
    W = 160 + colw * 2 + 40
    H = head + len(CL) * fh
    out = Image.new("RGB", (W, H), (30, 32, 38))
    dr = ImageDraw.Draw(out)
    dr.text((20, 20), "Varianta " + NAMES.get(tag, tag), fill=(235, 225, 200), font=font(44))
    for c, txt in enumerate(("MUŽ", "ŽENA")):
        dr.text((160 + c * (colw + 40) + colw // 2 - 40, 72), txt, fill=(200, 200, 210), font=font(36))
    for r, cl in enumerate(CL):
        y = head + r * fh
        dr.text((14, y + fh // 2 - 20), CZ[cl], fill=(235, 225, 200), font=font(34))
        for c, g in enumerate("mf"):
            x = 160 + c * (colw + 40)
            mid = "player_%s_%s" % (cl, g)
            for k, t in enumerate(("front", "back")):
                p = os.path.join(d, "%s_%s.png" % (mid, t))
                if os.path.exists(p):
                    out.paste(Image.open(p).convert("RGB"), (x + k * fw, y))
            p = os.path.join(d, "%s_face.png" % mid)
            if os.path.exists(p):
                out.paste(Image.open(p).convert("RGB"), (x + 2 * fw, y + (fh - face) // 2))
    path = os.path.join(PREV, "players_v%s.png" % tag)
    out.save(path)
    print(path)


def compare():
    """Všechny varianty vedle sebe: každý řádek = jedna varianta, 8 postav zepředu (zmenšeno)."""
    rows = [("Originál (současný)", None)] + [(NAMES[t], t) for t in "ABCD" if os.path.isdir(os.path.join(PREV, "chars", t))]
    tw, th = 210, 450
    W = 330 + 8 * tw
    H = 70 + len(rows) * th
    out = Image.new("RGB", (W, H), (30, 32, 38))
    dr = ImageDraw.Draw(out)
    for i, cl in enumerate(CL):
        for j, g in enumerate("mf"):
            dr.text((330 + (i * 2 + j) * tw + 20, 18), "%s %s" % (CZ[cl], "muž" if g == "m" else "žena"), fill=(220, 220, 225), font=font(24))
    for r, (name, tag) in enumerate(rows):
        y = 70 + r * th
        dr.text((14, y + th // 2 - 30), name.replace(" – ", "\n"), fill=(235, 225, 200), font=font(28))
        if tag is None:
            orig = Image.open(os.path.join(PREV, "fuanoh_players.png")).convert("RGB")
            # originální náhled: 8 postav v řadě, rovnoměrně
            ow, oh = orig.size
            cw = ow / 8.0
            for k in range(8):
                crop = orig.crop((int(k * cw), 0, int((k + 1) * cw), oh))
                crop = crop.resize((tw, int(oh * tw / crop.width)))
                if crop.height > th:
                    crop = crop.crop((0, crop.height - th, tw, crop.height))
                out.paste(crop, (330 + k * tw, y + th - crop.height))
            continue
        for i, cl in enumerate(CL):
            for j, g in enumerate("mf"):
                p = os.path.join(PREV, "chars", tag, "player_%s_%s_front.png" % (cl, g))
                if os.path.exists(p):
                    im = Image.open(p).convert("RGB").resize((tw, th))
                    out.paste(im, (330 + (i * 2 + j) * tw, y))
    path = os.path.join(PREV, "players_compare.png")
    out.save(path)
    print(path)


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "A"
    compare() if a == "compare" else variant(a)
