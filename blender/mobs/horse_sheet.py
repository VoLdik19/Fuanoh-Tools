"""List koní na výběr: previews/horses/horses_sheet.png (A–E, z boku + detail hlavy)."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.normpath(os.path.join(HERE, "..", "previews", "horses"))
NAMES = {"a": "A – Hnědák z Reeky", "b": "B – Stříbrný bělouš", "c": "C – Válečný oř", "d": "D – Pouštní plavák", "e": "E – Horský fjord"}
try:
    F = ImageFont.truetype("arial.ttf", 30)
except Exception:
    F = ImageFont.load_default()
rows = []
for k, nm in NAMES.items():
    a = Image.open(os.path.join(P, "horse_%s_side.png" % k)).convert("RGB")
    b = Image.open(os.path.join(P, "horse_%s_front.png" % k)).convert("RGB")
    c = Image.open(os.path.join(P, "horse_%s_face.png" % k)).convert("RGB").crop((150, 60, 750, 640))
    c = c.resize((int(c.width * a.height / c.height), a.height))
    row = Image.new("RGB", (a.width + b.width + c.width, a.height + 50), (40, 44, 52))
    row.paste(a, (0, 50)); row.paste(b, (a.width, 50)); row.paste(c, (a.width + b.width, 50))
    ImageDraw.Draw(row).text((14, 8), nm, fill=(255, 210, 90), font=F)
    rows.append(row)
W = rows[0].width
sh = Image.new("RGB", (W, sum(r.height for r in rows)))
y = 0
for r in rows:
    sh.paste(r, (0, y)); y += r.height
sh = sh.resize((W // 2, sh.height // 2))
sh.save(os.path.join(P, "horses_sheet.png"))
print("ok", sh.size)
