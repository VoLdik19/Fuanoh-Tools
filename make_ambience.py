"""Zvuky prostředí (S5, v0.14.0): bezešvé smyčky do Unity/My project/Assets/_Project/Resources/Ambience/*.wav
(22,05 kHz, mono, 16 bit). Všechno syntéza z kódu – žádné cizí nahrávky. Hra (Ambience.cs) je míchá podle místa:
vítr a ptáci venku, ruch ve vesnici, kovárna u kováře, kapání vody v podzemí Nevreth a v chrámu.
Spuštění: python Tools/make_ambience.py [--only name]"""
import os, sys, wave
import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "Unity", "My project", "Assets", "_Project", "Resources", "Ambience")
rng = np.random.default_rng(14)
XF = 1.5   # délka prolnutí konce do začátku (bezešvá smyčka)

def n_(d): return int(d * SR)
def t_(d): return np.arange(n_(d)) / SR
def noise(d): return rng.uniform(-1, 1, n_(d))
def lp(x, f, o=2): return sosfilt(butter(o, min(f / (SR / 2), 0.99), "low", output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, min(f / (SR / 2), 0.99), "high", output="sos"), x)
def bp(x, f1, f2, o=2): return sosfilt(butter(o, [f1 / (SR / 2), min(f2 / (SR / 2), 0.99)], "band", output="sos"), x)
def smooth_rand(d, rate, lo=0.0, hi=1.0):
    """Pomalu se měnící náhodná křivka (rate = změn za sekundu)."""
    k = max(2, int(d * rate) + 2)
    pts = rng.uniform(lo, hi, k)
    return np.interp(np.linspace(0, k - 1, n_(d)), np.arange(k), pts)
def place(buf, x, sec, gain=1.0):
    i = n_(sec)
    if i >= len(buf): return
    m = min(len(x), len(buf) - i)
    buf[i:i + m] += x[:m] * gain
def echo(x, taps, damp=3000):
    """Jednoduchý dozvuk z několika odrazů (taps = [(zpoždění s, zisk)])."""
    out = np.copy(x)
    for d, g in taps:
        k = n_(d)
        y = np.zeros(len(x)); y[k:] = x[:len(x) - k] * g
        out += lp(y, damp)
    return out
def loop(x, length):
    """Udělá z x (délka length + XF) bezešvou smyčku délky length."""
    L, X = n_(length), n_(XF)
    out = np.copy(x[:L])
    fade = np.linspace(0, 1, X)
    out[:X] = out[:X] * np.sqrt(fade) + x[L:L + X] * np.sqrt(1 - fade)
    return out
def save(name, x, peak=0.7):
    os.makedirs(OUT, exist_ok=True)
    x = np.asarray(x, float)
    x = x - np.mean(x)
    x = x / (np.max(np.abs(x)) or 1) * peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

S = {}
def amb(f): S[f.__name__] = f; return f

# ---------------------------------------------------------------- smyčky
@amb
def wind():      # vítr: šum s pomalu se měnící barvou a sílou, občas silnější poryv
    L = 24; d = L + XF
    x = noise(d)
    low = lp(x, 380, 2) * smooth_rand(d, 0.25, 0.35, 1.0)
    whistle = bp(x, 650, 1300, 2) * smooth_rand(d, 0.4, 0.0, 0.45) ** 2
    out = low + whistle * 0.6
    for _ in range(3):   # poryvy
        s = rng.uniform(0, L - 4); g = np.hanning(n_(rng.uniform(2.5, 4.5)))
        place(out, bp(noise(len(g) / SR), 300, 900) * g * 0.8, s)
    return loop(out, L)

def chirp(f0, f1, d, harm=0.25):
    t = t_(d); f = np.geomspace(f0, f1, len(t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.sin(np.pi * np.linspace(0, 1, len(t))) ** 1.5
    return (np.sin(ph) + harm * np.sin(2 * ph)) * env

@amb
def birds():     # ptáci: tichý vzduch a několik druhů zpěvu v různé vzdálenosti
    L = 24; d = L + XF
    out = lp(noise(d), 500) * 0.05
    s = 0.3
    while s < L:
        kind = rng.integers(0, 4)
        far = rng.uniform(0.25, 1.0)
        if kind == 0:   # trylek: rychlé opakování krátkých tónů
            f = rng.uniform(3200, 4800); call = np.concatenate([np.concatenate([chirp(f, f * 1.15, 0.035), np.zeros(n_(0.02))]) for _ in range(rng.integers(5, 12))])
        elif kind == 1:   # dvoutón (jako sýkora)
            f = rng.uniform(2600, 3600); call = np.concatenate([chirp(f * 1.3, f * 1.25, 0.12), np.zeros(n_(0.06)), chirp(f, f * 0.95, 0.14)] * int(rng.integers(2, 4)))
        elif kind == 2:   # klouzavé hvízdnutí
            f = rng.uniform(1800, 2600); call = chirp(f, f * rng.uniform(1.4, 1.8), rng.uniform(0.25, 0.4), 0.1)
        else:             # švitoření: pár náhodných krátkých tónů
            call = np.concatenate([np.concatenate([chirp(g, g * rng.uniform(0.8, 1.3), rng.uniform(0.04, 0.09)), np.zeros(n_(rng.uniform(0.02, 0.08)))]) for g in rng.uniform(3000, 6000, rng.integers(4, 9))])
        call = lp(call, 7000 - 3000 * (1 - far)) * far
        place(out, echo(call, [(0.07, 0.25), (0.13, 0.15)], 5000) * 0.6, s)
        s += rng.uniform(0.6, 2.4)
    return loop(out, L)

def anvil(strength=1.0):
    d = 1.1; t = t_(d)
    parts = [(1, 1.0, 0.35), (2.71, 0.6, 0.22), (4.16, 0.45, 0.15), (5.93, 0.3, 0.1), (8.1, 0.18, 0.06)]
    f = rng.uniform(980, 1060)
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / dec) for m, a, dec in parts)
    hit = hp(noise(0.03), 1500) * np.exp(-t_(0.03) / 0.006)
    s[:len(hit)] += hit * 1.5
    return s * strength

@amb
def forge():     # kovárna: hučení výhně, praskání uhlíků, měch
    L = 12; d = L + XF
    roar = lp(noise(d), 160, 2) * 1.4 * smooth_rand(d, 0.5, 0.7, 1.0)
    out = roar
    for _ in range(int(d * 9)):   # uhlíky
        c = hp(noise(0.012), 1800) * np.exp(-t_(0.012) / 0.002) * rng.uniform(0.05, 0.35)
        place(out, c, rng.uniform(0, d))
    # v0.27.1: údery kladiva už ve smyčce nejsou – hraje je kovář sám přesně při dopadu (SFX/anvil.wav)
    b = n_(1.6); g = np.hanning(b)   # měch
    place(out, bp(noise(1.6), 200, 700) * g * 0.6, L * 0.62)
    return loop(out, L)

@amb
def village():   # ruch vesnice: vzdálené hlasy (šum přes formanty po slabikách), kroky, ťukání dřeva, slepice
    L = 20; d = L + XF
    out = lp(noise(d), 300) * 0.08
    for v in range(7):   # hlasy
        base = rng.uniform(0.8, 1.25)
        talk = np.zeros(n_(d)); s = rng.uniform(0, 3)
        while s < d - 1:
            phrase = rng.uniform(1.0, 3.0)
            syl = smooth_rand(phrase, rng.uniform(4, 6), 0, 1) ** 2
            src = noise(phrase)
            formants = bp(src, 450 * base, 900 * base) + 0.6 * bp(src, 1300 * base, 2200 * base)
            place(talk, formants * syl * np.hanning(len(syl)), s)
            s += phrase + rng.uniform(0.8, 4.0)
        out += lp(talk, 2400) * rng.uniform(0.25, 0.5)
    for _ in range(10):   # ťuknutí dřeva / kroky
        k = bp(noise(0.06), 300, 1100) * np.exp(-t_(0.06) / 0.012)
        place(out, k * rng.uniform(0.15, 0.4), rng.uniform(0, L))
    for _ in range(2):    # slepice
        s = rng.uniform(1, L - 2)
        for i in range(rng.integers(3, 6)):
            f = rng.uniform(600, 750); c = chirp(f, f * 0.85, 0.09, 0.8)
            place(out, bp(c, 400, 3000) * 0.25, s + i * 0.17)
    return loop(out, L)

@amb
def whisper():   # v0.29.0: Les šepotů – nesrozumitelný šepot z více stran, šumění listí a vzdálené dřevěné vrzání
    d = 24 + XF
    x = bp(noise(d), 900, 4200) * smooth_rand(d, 0.5, 0.02, 0.12)
    for _ in range(26):
        s0 = rng.uniform(0, d - 3); g = rng.uniform(0.12, 0.4)
        for k in range(rng.integers(4, 10)):   # slabiky: krátké šumy přes „formanty“
            L = rng.uniform(0.07, 0.2); f = rng.choice([700, 1100, 1700, 2400])
            y = bp(noise(L), f * 0.8, f * 1.5) + 0.6 * bp(noise(L), 3200, 5600)
            place(x, y * np.sin(np.pi * np.linspace(0, 1, len(y))) ** 1.5, s0 + k * 0.19 + rng.uniform(0, 0.05), g)
    for _ in range(5):
        L = rng.uniform(0.6, 1.2); t = t_(L); f = rng.uniform(90, 160)
        y = bp(np.sign(np.sin(2 * np.pi * f * t * (1 + 0.2 * np.sin(2 * np.pi * 0.9 * t)))), 150, 700) * np.sin(np.pi * t / L) ** 2
        place(x, y, rng.uniform(0, d - 2), 0.05)
    return loop(echo(x, [(0.23, 0.3), (0.41, 0.22), (0.67, 0.14)]), 24)

def plink():
    d = 0.35; t = t_(d)
    f0 = rng.uniform(700, 1400)
    f = f0 * (1 + 1.2 * (1 - np.exp(-t / 0.02)))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)

@amb
def drip():      # podzemí: hluboké dunění jeskyně a kapky vody s dozvukem
    L = 20; d = L + XF
    out = hp(lp(np.cumsum(noise(d)) * 0.02, 120, 2), 25) * 0.12 + lp(noise(d), 240) * 0.08 * smooth_rand(d, 0.2, 0.5, 1)
    drops = np.zeros(n_(d))
    s = 0.2
    while s < L:
        place(drops, plink() * rng.uniform(0.3, 1.0), s)
        if rng.uniform() < 0.3: place(drops, plink() * 0.4, s + rng.uniform(0.08, 0.2))
        s += rng.uniform(0.5, 2.2)
    out += echo(drops, [(0.11, 0.45), (0.23, 0.35), (0.37, 0.25), (0.53, 0.18), (0.79, 0.1)], 2500) * 0.7
    return loop(out, L)

if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    n = 0
    for name, f in S.items():
        if only and name != only: continue
        save(name, f()); n += 1
    print(n, "smyček ->", os.path.normpath(OUT))
