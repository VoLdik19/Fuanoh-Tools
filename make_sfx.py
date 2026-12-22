"""Vygeneruje zvukové efekty hry do Unity/My project/Assets/_Project/Resources/SFX/*.wav (44,1 kHz, mono, 16 bit).
Všechno je syntéza z kódu (šum, tóny, filtry) – žádné cizí nahrávky. Hra načte soubor podle jména SfxId,
když chybí, použije starší zvuk generovaný přímo v Sfx.cs.  Spuštění: python Tools/make_sfx.py [--only name]"""
import os, sys, wave
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "Unity", "My project", "Assets", "_Project", "Resources", "SFX")
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- nástroje
def t_(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.uniform(-1, 1, int(d * SR))
def adsr(n, a, d, s, r):
    e = np.ones(n) * s
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    A = max(1, min(A, n)); e[:A] = np.linspace(0, 1, A)
    D = max(1, min(D, n - A)); e[A:A + D] = np.linspace(1, s, D)
    if R > 0 and R < n: e[-R:] *= np.linspace(1, 0, R)
    return e
def lp(x, f, o=2): b, a = butter(o, min(f / (SR / 2), 0.99), "low"); return lfilter(b, a, x)
def hp(x, f, o=2): b, a = butter(o, min(f / (SR / 2), 0.99), "high"); return lfilter(b, a, x)
def bp(x, f1, f2, o=2): b, a = butter(o, [f1 / (SR / 2), min(f2 / (SR / 2), 0.99)], "band"); return lfilter(b, a, x)
def sweep(f0, f1, d, kind="exp"):
    n = int(d * SR)
    f = np.geomspace(f0, f1, n) if kind == "exp" else np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def tone(f, d, harm=(1.0,), detune=0.0):
    t = t_(d); s = np.zeros_like(t)
    for i, h in enumerate(harm): s += h * np.sin(2 * np.pi * f * (i + 1) * (1 + detune * i) * t)
    return s
def bell(f, d, bright=1.0):
    t = t_(d)
    parts = [(1, 1, 1.0), (2.76, 0.5 * bright, 0.6), (5.4, 0.25 * bright, 0.35), (8.93, 0.12 * bright, 0.2)]
    s = np.zeros_like(t)
    for m, amp, dec in parts: s += amp * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (d * dec))
    return s
def mix(*parts):
    n = max(len(p) for p in parts); out = np.zeros(n)
    for p in parts: out[:len(p)] += p
    return out
def at(x, sec, total=None):
    pad = np.zeros(int(sec * SR)); y = np.concatenate([pad, x])
    if total: y = np.pad(y, (0, max(0, int(total * SR) - len(y))))[:int(total * SR)]
    return y
def reverb(x, room=0.25, wet=0.25):
    out = np.copy(x)
    for dl, g in [(0.029, 0.5), (0.037, 0.42), (0.053, 0.34), (0.071, 0.27), (0.097, 0.2)]:
        d = int(dl * SR * (1 + room)); y = np.zeros(len(x) + d); y[d:] = x * g
        out = mix(out, lp(y, 4000) * wet)
    return out
def norm(x, peak=0.85):
    m = np.max(np.abs(x)) or 1.0
    x = x / m * peak
    fade = min(len(x), int(0.006 * SR)); x[-fade:] *= np.linspace(1, 0, fade)
    return x
def save(name, x, peak=0.85):
    os.makedirs(OUT, exist_ok=True)
    x = norm(np.asarray(x, dtype=float), peak)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def whoosh(d, f0=400, f1=2500, q=1.0):
    n = noise(d); out = np.zeros_like(n); seg = 256
    fs = np.geomspace(f0, f1, len(n) // seg + 1)
    for i, f in enumerate(fs):
        a, b = i * seg, min(len(n), (i + 1) * seg)
        if a >= b: break
        out[a:b] = bp(n[max(0, a - 512):b], f * 0.7, f * 1.3 * q)[-(b - a):]
    return out * np.sin(np.linspace(0, np.pi, len(out))) ** 1.5

# ---------------------------------------------------------------- zvuky
S = {}
def sfx(f): S[f.__name__] = f; return f

# --- dovednosti
@sfx
def skill_slash():   # ostrý švih + kovové zazvonění
    d = 0.45
    w = whoosh(0.3, 600, 4000) * 0.9
    ring = mix(bell(1850, 0.4, 0.6), 0.5 * bell(2470, 0.3, 0.4)) * 0.35
    return reverb(mix(w, at(ring, 0.08)), wet=0.2)
@sfx
def skill_spin():    # několik švihů za sebou kolem dokola
    parts = [at(whoosh(0.22, 500 + i * 80, 3000) * (0.9 - i * 0.12), i * 0.11) for i in range(5)]
    return reverb(mix(*parts), wet=0.25)
@sfx
def skill_dash():    # rychlý výpad: nízký ráz + krátký švih
    d = 0.35; t = t_(d)
    thump = np.sin(2 * np.pi * np.cumsum(np.geomspace(160, 50, len(t))) / SR) * np.exp(-t / 0.08)
    return mix(thump * 0.8, at(whoosh(0.22, 900, 5000) * 0.8, 0.03))
@sfx
def skill_earth():   # úder do země: hluboký dunivý ráz, drť kamení
    d = 0.9; t = t_(d)
    boom = np.sin(2 * np.pi * np.cumsum(np.geomspace(110, 32, len(t))) / SR) * np.exp(-t / 0.22)
    crunch = lp(noise(d), 1800) * np.exp(-t / 0.12)
    rocks = mix(*[at(bp(noise(0.05), 800, 3000) * np.exp(-t_(0.05) / 0.015) * 0.5, 0.1 + rng.uniform(0, 0.4)) for _ in range(9)])
    return reverb(mix(boom * 1.0, crunch * 0.6, rocks), room=0.5, wet=0.3)
@sfx
def skill_buff():    # posílení: stoupající zářivý akord
    d = 0.9; t = t_(d)
    s = np.zeros_like(t)
    for i, f in enumerate([392, 494, 587, 784]):
        s += at(tone(f, d - i * 0.08, (1, 0.4, 0.2)) * adsr(int((d - i * 0.08) * SR), 0.02, 0.2, 0.5, 0.4), i * 0.08, d) * 0.25
    shimmer = bp(noise(d), 4000, 9000) * adsr(len(t), 0.2, 0.3, 0.3, 0.3) * 0.05
    swell = sweep(200, 900, d) * adsr(len(t), 0.5, 0.2, 0.3, 0.2) * 0.2
    return reverb(mix(s, shimmer, swell), wet=0.35)
@sfx
def skill_heal():    # léčení: měkké zvonky nahoru
    parts = [at(bell(f, 0.9, 0.5) * 0.4, i * 0.09) for i, f in enumerate([784, 988, 1175, 1568])]
    pad = tone(523, 1.1, (1, 0.3)) * adsr(int(1.1 * SR), 0.3, 0.2, 0.6, 0.5) * 0.2
    return reverb(mix(*parts, pad), room=0.6, wet=0.45)
@sfx
def skill_fire():    # oheň: zážeh + praskání plamene
    d = 0.8; t = t_(d)
    roar = lp(noise(d), 900) * adsr(len(t), 0.04, 0.2, 0.6, 0.4)
    swoosh = whoosh(0.5, 300, 2000) * 0.7
    crackle = np.zeros(len(t))
    for _ in range(40):
        i = rng.integers(0, len(t) - 300); crackle[i:i + 300] += bp(noise(300 / SR), 900, 3500) * np.exp(-np.arange(300) / 40) * rng.uniform(0.2, 0.6)
    return reverb(mix(roar * 0.9, swoosh, crackle * 0.6), wet=0.2)
@sfx
def skill_lightning():  # blesk: elektrické zapraskání a hrom
    d = 0.9; t = t_(d)
    zap = np.sign(np.sin(2 * np.pi * np.cumsum(np.geomspace(1800, 300, len(t))) / SR)) * np.exp(-t / 0.1) * 0.5
    crack = bp(noise(d), 700, 4500) * np.exp(-t / 0.05)
    thunder = lp(noise(d), 400) * adsr(len(t), 0.05, 0.3, 0.4, 0.4) * 0.9
    buzz = np.sin(2 * np.pi * 120 * t) * np.sign(np.sin(2 * np.pi * 7 * t)) * np.exp(-t / 0.3) * 0.15
    return reverb(mix(lp(zap, 3500), crack * 0.7, thunder, buzz), room=0.5, wet=0.3)
@sfx
def skill_poison():  # jed: bublání a syčení
    d = 0.9; t = t_(d)
    hiss = bp(noise(d), 2500, 7000) * adsr(len(t), 0.1, 0.3, 0.5, 0.3) * 0.4
    bubbles = mix(*[at(sweep(rng.uniform(250, 500), rng.uniform(700, 1200), 0.06) * np.exp(-t_(0.06) / 0.02) * 0.5, rng.uniform(0, 0.8)) for _ in range(18)])
    return reverb(mix(hiss, bubbles[:len(t)]), wet=0.25)
@sfx
def skill_arrow():   # lukostřelba: brnknutí tětivy + svist šípu
    d = 0.6; t = t_(d)
    twang = (sweep(180, 140, d) + 0.4 * sweep(360, 280, d)) * np.exp(-t / 0.08) * 0.7
    whiz = mix(*[at(whoosh(0.2, 2000, 6000) * 0.5, 0.04 + i * 0.07) for i in range(3)])
    return mix(twang, whiz)
@sfx
def skill_dark():    # temná magie: nízký dron, zpětný šum
    d = 0.9; t = t_(d)
    drone = (tone(65, d, (1, 0.6, 0.3), 0.003) + tone(98, d, (1, 0.4))) * adsr(len(t), 0.15, 0.3, 0.6, 0.35) * 0.4
    rev = whoosh(d, 3000, 300)[::1] * 0.7
    growl = lp(noise(d), 300) * np.sin(2 * np.pi * 6 * t) ** 2 * 0.4
    return reverb(mix(drone, rev, growl), room=0.7, wet=0.4)
@sfx
def skill_stealth():  # kamufláž: tichý vzdušný zášumek dolů
    d = 0.6; t = t_(d)
    return reverb(whoosh(d, 4000, 600) * 0.6 + sweep(900, 300, d) * np.exp(-t / 0.2) * 0.15, wet=0.4)

# --- úkoly a postup
@sfx
def exp_quarter():   # čtvrtina EXP lišty (mince se naplní): cinknutí mince + třpyt
    c = mix(bell(1568, 0.35, 0.7) * 0.6, at(bell(2093, 0.4, 0.6) * 0.5, 0.07))
    sparkle = mix(*[at(bell(rng.uniform(3000, 5000), 0.12, 0.2) * 0.12, 0.05 + i * 0.03) for i in range(6)])
    return reverb(mix(c, sparkle), wet=0.25)
@sfx
def quest_new():     # nový úkol: dvě jasné noty jako zvonek
    return reverb(mix(bell(880, 0.6) * 0.5, at(bell(1318, 0.8) * 0.55, 0.14)), wet=0.35)
@sfx
def quest_accept():  # přijetí: šustnutí pergamenu + krátký tón
    d = 0.35; t = t_(d)
    paper = bp(noise(d), 1500, 6000) * (np.sin(np.linspace(0, np.pi, len(t))) ** 2) * 0.5
    return mix(paper, at(tone(659, 0.3, (1, 0.3)) * np.exp(-t_(0.3) / 0.12) * 0.3, 0.12))
@sfx
def quest_objective():  # cíl splněn: krátký vzestup dvou tónů
    parts = [at(tone(f, 0.35, (1, 0.4, 0.15)) * np.exp(-t_(0.35) / 0.15) * 0.4, i * 0.1) for i, f in enumerate([659, 988])]
    return reverb(mix(*parts), wet=0.3)
@sfx
def quest_complete():  # úkol odevzdán: malá fanfára
    notes = [(523, 0.0, 0.18), (659, 0.15, 0.18), (784, 0.3, 0.18), (1047, 0.45, 0.6)]
    parts = []
    for f, st, du in notes:
        n = int(du * SR)
        brass = tone(f, du, (1, 0.7, 0.5, 0.3, 0.2)) * adsr(n, 0.02, 0.1, 0.7, 0.15)
        parts.append(at(lp(brass, 3500) * 0.3, st))
    parts.append(at(bell(2093, 0.8, 0.5) * 0.2, 0.45))
    return reverb(mix(*parts), room=0.5, wet=0.35)

# --- kroky a kůň
def step(base_lp, grit, d=0.12, low=0.0):
    t = t_(d)
    x = lp(noise(d), base_lp, 4) * np.exp(-t / 0.03)
    g = bp(noise(d), 1500, 4000) * np.exp(-t / 0.012) * grit * 0.4
    th = np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.03) * low
    return mix(x, g, th)
@sfx
def tree_wake():     # v0.29.0: spící strom se zvedá – praskání dřeva, vrzání a šustot listí
    d = 1.7; t = t_(d)
    creak = np.sin(2 * np.pi * np.cumsum(70 + 55 * np.sin(2 * np.pi * 1.1 * t) + rng.uniform(-14, 14, len(t))) / SR)
    creak = bp(np.sign(creak) * np.abs(creak) ** 0.4, 120, 900) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7 * 0.7
    rustle = bp(noise(d), 1800, 6500) * np.exp(-((t - 0.45) / 0.4) ** 2) * 0.5
    x = creak + rustle
    for k in range(9):
        i = int((0.04 + k * 0.11 + rng.uniform(0, 0.05)) * SR); c = noise(0.05) * np.exp(-t_(0.05) / 0.007)
        x[i:i + len(c)] += bp(c, 500, 3500) * rng.uniform(0.5, 1.1)
    th = np.sin(2 * np.pi * np.cumsum(75 * np.exp(-t / 0.25) + 34) / SR) * np.exp(-t / 0.3)
    return reverb(x + th * 0.8, 0.3, 0.2)
@sfx
def step_grass(): return step(1100, 0.35)
@sfx
def step_dirt():  return step(700, 0.2, low=0.5)
@sfx
def step_stone(): return mix(step(1600, 0.5, low=0.3), bp(noise(0.05), 1500, 3500) * np.exp(-t_(0.05) / 0.008) * 0.25)
@sfx
def hoof():       # kopyto: tvrdý klapot
    t = t_(0.14)
    k = bp(noise(0.14), 300, 2500) * np.exp(-t / 0.02)
    th = np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.03) * 0.6
    return mix(k, th, at(bp(noise(0.05), 600, 3000) * np.exp(-t_(0.05) / 0.01) * 0.4, 0.045))
@sfx
def horse_neigh():   # v0.12: vyvolání koně – krátké měkké zafrkání a dvě klapnutí kopyt (0,55 s, bez ostrého řehtání)
    d = 0.38; t = t_(d)
    f = 300 + 90 * np.sin(np.pi * np.minimum(1, t / 0.3)) - 120 * np.maximum(0, t - 0.22)
    f = f * (1 + 0.035 * np.sin(2 * np.pi * 17 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    voice = lp(bp(src, 250, 1600), 2200) * adsr(len(t), 0.04, 0.08, 0.75, 0.16) * 0.5
    breath = lp(bp(noise(d), 400, 2500), 3000) * adsr(len(t), 0.03, 0.1, 0.4, 0.2) * 0.12
    snort = at(lp(bp(noise(0.14), 250, 1200), 1500) * np.exp(-t_(0.14) / 0.05) * 0.35, 0.36)
    clop1 = at(hoof() * 0.45, 0.02)
    clop2 = at(hoof() * 0.35, 0.16)
    return reverb(mix(voice, breath, snort, clop1, clop2), wet=0.15)

# --- svět a UI
@sfx
def chest_open():    # skřípnutí víka + cinkot pokladu
    d = 0.6; t = t_(d)
    creak = bp(np.sign(np.sin(2 * np.pi * np.cumsum(180 + 60 * np.sin(2 * np.pi * 3 * t)) / SR)), 300, 1800) * np.sin(np.linspace(0, np.pi, len(t))) * 0.35
    thud = at(lp(noise(0.12), 400) * np.exp(-t_(0.12) / 0.03) * 0.8, 0.55)
    coins = mix(*[at(bell(rng.uniform(2200, 3600), 0.2, 0.4) * 0.25, 0.65 + i * 0.05 + rng.uniform(0, 0.03)) for i in range(10)])
    return reverb(mix(creak, thud, coins), wet=0.3)
@sfx
def duel_start():    # gong
    d = 2.0; t = t_(d)
    g = (np.sin(2 * np.pi * 98 * t) + 0.6 * np.sin(2 * np.pi * 98 * 2.1 * t) + 0.4 * np.sin(2 * np.pi * 98 * 3.3 * t) * np.exp(-t / 0.4)) * np.exp(-t / 0.9)
    hit = lp(noise(0.05), 2000) * np.exp(-t_(0.05) / 0.01) * 0.6
    return reverb(mix(g * 0.6, hit), room=0.8, wet=0.4)
@sfx
def duel_win():
    parts = [at(lp(tone(f, 0.25, (1, 0.6, 0.4, 0.2)) * adsr(int(0.25 * SR), 0.01, 0.05, 0.7, 0.1), 3000) * 0.3, st) for f, st in [(587, 0), (784, 0.12), (988, 0.24)]]
    parts.append(at(lp(tone(1175, 0.7, (1, 0.6, 0.4, 0.2)) * adsr(int(0.7 * SR), 0.01, 0.1, 0.6, 0.4), 3000) * 0.35, 0.36))
    return reverb(mix(*parts), wet=0.35)
@sfx
def duel_lose():
    parts = [at(tone(f, 0.45, (1, 0.5, 0.2)) * adsr(int(0.45 * SR), 0.01, 0.1, 0.6, 0.25) * 0.3, st) for f, st in [(392, 0), (349, 0.25), (294, 0.5)]]
    return reverb(mix(*parts), wet=0.35)
@sfx
def party_join():
    return reverb(mix(bell(1046, 0.5, 0.5) * 0.4, at(bell(1318, 0.5, 0.5) * 0.4, 0.09), at(bell(1568, 0.7, 0.5) * 0.4, 0.18)), wet=0.3)
@sfx
def teleport():      # teleport: stoupající vír + třpyt
    d = 1.1; t = t_(d)
    swirl = whoosh(d, 200, 5000) * 0.8
    tone_up = sweep(300, 1800, d) * adsr(len(t), 0.3, 0.3, 0.4, 0.3) * 0.25 * (1 + 0.3 * np.sin(2 * np.pi * 12 * t))
    sparkle = mix(*[at(bell(rng.uniform(2500, 5000), 0.15, 0.2) * 0.1, 0.4 + rng.uniform(0, 0.6)) for _ in range(14)])
    return reverb(mix(swirl, tone_up, sparkle[:len(t) + 1]), room=0.6, wet=0.4)
@sfx
def window_open():   # otevření okna: měkké šustnutí
    d = 0.12; t = t_(d)
    return bp(noise(d), 1200, 5000) * np.sin(np.linspace(0, np.pi, len(t))) ** 2 * 0.6
@sfx
def equip():         # nasazení výbavy: kovové cvaknutí + látka
    d = 0.25; t = t_(d)
    clank = mix(bell(1200, 0.2, 1.2) * 0.5, bp(noise(d), 2000, 6000) * np.exp(-t / 0.02) * 0.5)
    cloth = at(bp(noise(0.12), 500, 3000) * np.sin(np.linspace(0, np.pi, int(0.12 * SR))) * 0.4, 0.03)
    return mix(clank, cloth)
@sfx
def potion():        # vypití lektvaru: dva hlty + bublinka
    def gulp(f): t = t_(0.12); return sweep(f, f * 0.6, 0.12) * np.exp(-t / 0.04) * 0.6 + lp(noise(0.12), 600) * np.exp(-t / 0.03) * 0.3
    return mix(gulp(420), at(gulp(380), 0.16), at(bell(1400, 0.25, 0.3) * 0.15, 0.32))
@sfx
def player_die():    # porážka: klesající tón a dunění
    d = 1.4; t = t_(d)
    fall = (sweep(440, 110, d) + 0.5 * sweep(660, 165, d)) * adsr(len(t), 0.02, 0.3, 0.6, 0.6) * 0.35
    rumble = lp(noise(d), 200) * np.exp(-t / 0.5) * 0.5
    return reverb(mix(fall, rumble), room=0.6, wet=0.4)

@sfx
def splash():        # v0.16.0: šplouchnutí při chůzi vodou – mokrý plesk, bublinky a dozvuk kapek
    d = 0.45; t = t_(d)
    slap = bp(noise(d), 300, 2600) * np.exp(-t / 0.035) * 0.8
    wash = bp(noise(d), 900, 5000) * np.exp(-t / 0.12) * 0.35
    def bub(f, s): tt = t_(0.05); return at(np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.6, len(tt))) / SR) * np.exp(-tt / 0.015) * 0.18, s, d)
    drops = mix(bub(900, 0.09), bub(1300, 0.16), bub(1100, 0.24), bub(1600, 0.31))
    return reverb(mix(slap, wash, drops), room=0.15, wet=0.15)

# --- v0.18.0 (U1, U9): zásahy podle cíle, kroky po dřevě, zvuky UI
def thud(d, f, dec):
    t = t_(d); return sweep(f, f * 0.55, d) * np.exp(-t / dec)
@sfx
def hit_flesh():     # zásah zvířete: tupý mokrý úder
    d = 0.22; t = t_(d)
    return mix(thud(d, 140, 0.05) * 0.9, lp(noise(d), 900) * np.exp(-t / 0.03) * 0.7, bp(noise(d), 1500, 3500) * np.exp(-t / 0.01) * 0.2)
@sfx
def hit_metal():     # zásah obrněného (ork, voják): kovové cinknutí + ráz
    d = 0.4; t = t_(d)
    ring = mix(bell(1250, 0.22, 0.9) * 0.35, bell(1870, 0.14, 0.6) * 0.2)
    return mix(thud(d, 180, 0.04) * 0.6, bp(noise(d), 2000, 7000) * np.exp(-t / 0.012) * 0.5, ring)
@sfx
def hit_stone():     # zásah kamene / golema: tvrdé klepnutí a drť
    d = 0.35; t = t_(d)
    grit = mix(*[at(bp(noise(0.03), 1800, 6000) * np.exp(-t_(0.03) / 0.006) * 0.25, k * 0.03 + 0.02, d) for k in range(5)])
    return mix(thud(d, 110, 0.05) * 0.8, bp(noise(d), 600, 3000) * np.exp(-t / 0.02) * 0.6, grit)
@sfx
def step_wood():     # krok po dřevěných prknech: dutý ťuk
    d = 0.14; t = t_(d)
    return mix(tone(190, d, (1, 0.5, 0.25)) * np.exp(-t / 0.025) * 0.5, step(1400, 0.25) * 0.6)
@sfx
def ui_click():      # klik na tlačítko: krátké dřevěné cvaknutí
    d = 0.06; t = t_(d)
    return mix(bp(noise(d), 1500, 5000) * np.exp(-t / 0.006) * 0.6, tone(900, d) * np.exp(-t / 0.012) * 0.3)
@sfx
def ui_close():      # zavření okna: měkké šustnutí dolů
    d = 0.16; t = t_(d)
    return bp(noise(d), 500, 2500) * np.sin(np.linspace(0, np.pi, len(t))) ** 2 * 0.5
@sfx
def banner():        # velký nápis (level, dovednost, kapitola): zvonivý akord
    d = 1.2
    return reverb(mix(bell(523, 1.0, 0.7) * 0.4, at(bell(659, 0.9, 0.6) * 0.35, 0.08), at(bell(784, 0.8, 0.6) * 0.35, 0.16), at(bell(1047, 0.7, 0.5) * 0.3, 0.24)), room=0.5, wet=0.35)
@sfx
def anvil():         # v0.27.1: úder kladiva do kovadliny – hraje přesně při dopadu kovářova kladiva (Village.cs)
    d = 1.0; t = t_(d)
    f = 1010.0
    parts = [(1, 1.0, 0.32), (2.71, 0.6, 0.2), (4.16, 0.45, 0.14), (5.93, 0.3, 0.09), (8.1, 0.18, 0.05)]
    ring = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / dec) for m, a, dec in parts)
    hit = mix(hp(noise(0.03), 1500) * np.exp(-t_(0.03) / 0.006) * 1.5, tone(180, 0.08) * np.exp(-t_(0.08) / 0.015) * 0.5)
    return reverb(mix(ring * 0.7, hit), room=0.2, wet=0.2)

if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    n = 0
    for name, f in S.items():
        if only and name != only: continue
        save(name, f()); n += 1
    print(n, "zvuků ->", os.path.normpath(OUT))
