"""Procedurální skladatel hudby pro hru Fuanoh.
Vše je syntetizováno od nuly (žádné samply, žádné cizí melodie): pentatonické melodie
generované z náhodných motivů, nástroje z aditivní syntézy, Schroederův dozvuk.
Výstup: mono 16bit WAV, smyčka bez švu (dozvuk z konce se přičte na začátek)."""
import sys, os
import numpy as np
from scipy.signal import lfilter, butter
import wave

SR = 24000
OUT = sys.argv[1] if len(sys.argv) > 1 else "bgm"
os.makedirs(OUT, exist_ok=True)

def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)

def env_adsr(n, a, d, s, r):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    e = np.ones(n) * s
    a = max(1, min(a, n)); e[:a] = np.linspace(0, 1, a)
    d2 = max(0, min(d, n - a))
    if d2: e[a:a + d2] = np.linspace(1, s, d2)
    r = min(r, n)
    if r: e[n - r:] *= np.linspace(1, 0, r)
    return e

def phase_of(freq_curve):
    return 2 * np.pi * np.cumsum(freq_curve) / SR

# ---------------- nástroje ----------------
def pluck(f, dur, bright=1.0, rng=None):
    """Drnkaný strunný nástroj (citera/guzheng): harmonické s různým útlumem, lehký pokles ladění při úderu."""
    n = int((dur + 1.2) * SR)
    t = np.arange(n) / SR
    bend = 1 + 0.012 * np.exp(-t * 40)
    ph = phase_of(f * bend)
    out = np.zeros(n)
    for h in range(1, 13):
        amp = (1.0 / h ** 1.25) * (bright if h > 3 else 1)
        if h * f > SR / 2.2: break
        inh = 1 + 0.0004 * h * h
        out += amp * np.sin(ph * h * inh) * np.exp(-t * (1.6 + 0.75 * h))
    out *= np.minimum(1, t / 0.003)
    return out * 0.5

def flute(f, dur, rng):
    n = int((dur + 0.25) * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.005 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.35)
    ph = phase_of(f * vib)
    tone = np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.07 * np.sin(3 * ph)
    noise = rng.standard_normal(n)
    b, a = butter(2, [max(50, f * 0.7) / (SR / 2), min(0.95, f * 2.5 / (SR / 2))], btype="band")
    breath = lfilter(b, a, noise) * 0.18
    e = env_adsr(n, 0.06, 0.1, 0.85, 0.18)
    return (tone + breath) * e * 0.35

def erhu(f, dur, rng):
    n = int((dur + 0.2) * SR)
    t = np.arange(n) / SR
    slide = 1 - 0.03 * np.exp(-t * 25)
    vib = 1 + 0.009 * np.sin(2 * np.pi * 6.0 * t + 0.5) * np.minimum(1, t / 0.25)
    ph = phase_of(f * slide * vib)
    out = np.zeros(n)
    for h in range(1, 11):
        if h * f > SR / 2.2: break
        out += (1.0 / h) * np.sin(ph * h) * (0.9 ** h)
    b, a = butter(2, min(0.95, 3200 / (SR / 2)))
    out = lfilter(b, a, out)
    e = env_adsr(n, 0.09, 0.15, 0.8, 0.15)
    bow = 1 + 0.08 * np.sin(2 * np.pi * 2.3 * t)
    return out * e * bow * 0.3

def pad(freqs, dur):
    n = int((dur + 0.8) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.0, 0.0045):
            ph = 2 * np.pi * f * (1 + det) * t
            for h in range(1, 6):
                out += np.sin(ph * h) / (h * 1.6)
    b, a = butter(2, 1500 / (SR / 2))
    out = lfilter(b, a, out)
    e = env_adsr(n, 0.6, 0.3, 0.8, 0.8)
    return out * e * 0.045 / max(1, len(freqs) / 3)

def bass(f, dur):
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * f * t
    out = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)
    e = np.exp(-t * 2.2) * np.minimum(1, t / 0.008)
    e[int(dur * SR):] *= np.linspace(1, 0, n - int(dur * SR))
    return out * e * 0.4

def taiko(big=True, rng=None):
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    f0 = 62 if big else 150
    f = f0 * (1 + 0.6 * np.exp(-t * 30))
    body = np.sin(phase_of(f)) * np.exp(-t * (5 if big else 11))
    noise = rng.standard_normal(n) * np.exp(-t * 60)
    b, a = butter(2, 900 / (SR / 2))
    return (body + 0.5 * lfilter(b, a, noise)) * (0.75 if big else 0.4)

def woodblock(rng):
    n = int(0.15 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 950 * t) + 0.5 * np.sin(2 * np.pi * 1630 * t)) * np.exp(-t * 55) * 0.18

def shaker(rng):
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    b, a = butter(2, 5000 / (SR / 2), btype="high")
    return lfilter(b, a, rng.standard_normal(n)) * np.exp(-t * 60) * 0.06

def gong(rng):
    n = int(4.5 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for p, a_ in [(1, 1), (1.47, 0.6), (2.09, 0.45), (2.83, 0.3), (3.6, 0.2)]:
        out += a_ * np.sin(2 * np.pi * 110 * p * t * (1 + 0.002 * np.sin(2 * np.pi * 0.7 * t))) * np.exp(-t * (0.8 + p * 0.3))
    return out * np.minimum(1, t / 0.02) * 0.25

# ---------------- v0.12: rock a tajemno ----------------
def guitar_chord(freqs, dur, mute=False, rng=None):
    """Zkreslená kytara (power chord): rozladěné pily přes tanh, zaoblená ozvučnice. mute = dušené chugy."""
    n = int((dur + (0.08 if mute else 0.35)) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.003, 0.003):
            ph = 2 * np.pi * f * (1 + det) * t
            out += ((ph / (2 * np.pi)) % 1.0) * 2 - 1
    out = np.tanh(out * (5.0 if not mute else 4.0))
    b, a = butter(2, [90 / (SR / 2), (1800 if mute else 3200) / (SR / 2)], btype="band")
    out = lfilter(b, a, out)
    if mute:
        e = np.exp(-t * 18) * np.minimum(1, t / 0.004)
    else:
        e = env_adsr(n, 0.005, 0.2, 0.7, 0.25)
    return out * e * 0.32

def guitar_lead(f, dur, rng):
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.008 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, np.maximum(0, t - 0.15) / 0.3)
    ph = phase_of(f * vib)
    saw = ((ph / (2 * np.pi)) % 1.0) * 2 - 1
    out = np.tanh(saw * 3.5 + 0.4 * np.sin(ph * 0.5))
    b, a = butter(2, [200 / (SR / 2), 3600 / (SR / 2)], btype="band")
    return lfilter(b, a, out) * env_adsr(n, 0.01, 0.15, 0.85, 0.2) * 0.22

def kick(rng):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 48 * (1 + 2.5 * np.exp(-t * 35))
    click = rng.standard_normal(n) * np.exp(-t * 300) * 0.3
    return (np.sin(phase_of(f)) * np.exp(-t * 7) + click) * 0.9

def snare(rng):
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    b, a = butter(2, [1200 / (SR / 2), 7000 / (SR / 2)], btype="band")
    nz = lfilter(b, a, rng.standard_normal(n)) * np.exp(-t * 16)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    return (nz * 0.9 + tone * 0.5) * 0.55

def hat(rng, open_=False):
    n = int((0.25 if open_ else 0.06) * SR)
    t = np.arange(n) / SR
    b, a = butter(2, 7000 / (SR / 2), btype="high")
    return lfilter(b, a, rng.standard_normal(n)) * np.exp(-t * (14 if open_ else 70)) * 0.14

def bell(f, dur, rng):
    """Skleněný zvon / hrací strojek: neharmonické alikvoty, dlouhý dozvuk."""
    n = int((dur + 2.5) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for p, a_, d in [(1, 1, 1.2), (2.76, 0.45, 2.2), (5.4, 0.25, 3.5), (8.93, 0.12, 5)]:
        if f * p > SR / 2.2: break
        out += a_ * np.sin(2 * np.pi * f * p * t) * np.exp(-t * d)
    return out * np.minimum(1, t / 0.003) * 0.28

def drone(f, dur):
    n = int((dur + 1.0) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for mul, a_ in ((0.5, 0.6), (1, 1.0), (1.5, 0.35), (2.01, 0.25)):
        out += a_ * np.sin(2 * np.pi * f * mul * t + 0.7 * np.sin(2 * np.pi * 0.11 * mul * t))
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * t / max(dur, 1) - np.pi / 2) ** 2
    return out * swell * env_adsr(n, 1.5, 0.5, 1.0, 1.0) * 0.12

def reverb(x, wet=0.25):
    out = np.zeros_like(x)
    for d, g in [(1117, 0.80), (1189, 0.79), (1277, 0.78), (1356, 0.77)]:
        a = np.zeros(d + 1); a[0] = 1; a[d] = -g
        out += lfilter([1.0], a, x)
    out /= 4
    for d, g in [(225, 0.7), (556, 0.7)]:
        b = np.zeros(d + 1); b[0] = -g; b[d] = 1
        a = np.zeros(d + 1); a[0] = 1; a[d] = -g
        out = lfilter(b, a, out)
    return x * (1 - wet) + out * wet * 1.6

# ---------------- skladba ----------------
SCALES = {
    "minor_pent": [0, 3, 5, 7, 10],
    "major_pent": [0, 2, 4, 7, 9],
    "egyptian": [0, 2, 5, 7, 10],
    "hirajoshi": [0, 2, 3, 7, 8],      # tajemná japonská pentatonika
    "phrygian_pent": [0, 1, 5, 7, 8],  # temná, orientální
    "hijaz": [0, 1, 4, 5, 7, 8, 10],   # v0.24.0 Kaleth: pouštní, „arabská“ stupnice
}

class Track:
    def __init__(self, name, seed, bpm, root, scale, bars, chords, style):
        self.name, self.bpm, self.root, self.bars, self.chords, self.style = name, bpm, root, bars, chords, style
        self.rng = np.random.default_rng(seed)
        self.scale = SCALES[scale]
        self.beat = 60.0 / bpm
        self.length = bars * 4 * self.beat
        self.n = int(self.length * SR)
        self.buf = {k: np.zeros(self.n + int(6 * SR)) for k in ("lead", "pluck", "pad", "bass", "drum", "gtr")}

    def add(self, layer, t, sig, gain=1.0):
        i = int(t * SR)
        if i >= len(self.buf[layer]): return
        j = min(len(self.buf[layer]), i + len(sig))
        self.buf[layer][i:j] += sig[: j - i] * gain

    def degree_to_midi(self, deg, octave_base):
        o, d = divmod(deg, len(self.scale))
        return self.root + octave_base + 12 * o + self.scale[d]

    def chord_midis(self, bar):
        ch = self.chords[bar % len(self.chords)]  # (offset od rootu, minor?)
        off, minor = ch
        third = 3 if minor else 4
        base = self.root - 12 + off
        return [base, base + third, base + 7]

    # --- melodie: motiv A, variace A', kontrast B, návrat A ---
    RHYTHMS = [
        [1, 1, 1, 1], [1.5, 0.5, 1, 1], [2, 1, 1], [1, 0.5, 0.5, 2], [0.5, 0.5, 1, 2],
        [3, 1], [1, 1, 2], [2, 2], [0.5, 0.5, 0.5, 0.5, 2], [1.5, 0.5, 2],
    ]

    def make_phrase(self, bars, start_deg, calm):
        notes = []
        deg = start_deg
        pool = self.RHYTHMS[2:8] if calm else self.RHYTHMS
        if calm == "long":   # táhlé dlouhé tóny (klidná Reeka, tajemný Nevreth)
            pool = [[4], [2, 2], [3, 1], [2, 1, 1], [4]]
        for b in range(bars):
            r = pool[self.rng.integers(len(pool))]
            for k, d in enumerate(r):
                step = self.rng.choice([-2, -1, -1, 0, 1, 1, 2, 3, -3], p=[.08, .2, .12, .08, .2, .12, .1, .05, .05])
                deg = int(np.clip(deg + step, 2, 10))
                notes.append([deg, d])
        notes[-1][0] = start_deg if self.rng.random() < 0.6 else start_deg + 2
        notes[-1][1] = max(notes[-1][1], 1.5)
        return notes

    def vary(self, phrase):
        p = [list(n) for n in phrase]
        for i in range(len(p) // 2, len(p)):
            if self.rng.random() < 0.5: p[i][0] = int(np.clip(p[i][0] + self.rng.choice([-1, 1, 2]), 2, 10))
        p[-1][0] = phrase[0][0]
        return p

    def melody(self, calm):
        A = self.make_phrase(2, 5, calm)
        A2 = self.vary(A)
        B = self.make_phrase(2, 7, calm)
        B2 = self.vary(B)
        return [A, A2, B, B2, A, A2, B2, A]  # 16 taktů

    def render(self):
        st, rng, beat = self.style, self.rng, self.beat
        mel = self.melody(st.get("calm", False))
        leads = st["leads"]
        # melodie – sekce po 16 taktech, nástroj se střídá
        t_bar = 0
        bar = 0
        sec = 0
        while bar < self.bars:
            inst = leads[sec % len(leads)]
            rest_first = st.get("intro_bars", 0) if sec == 0 else 0
            for pi, phrase in enumerate(mel):
                if bar >= self.bars: break
                t = bar * 4 * beat
                if bar >= rest_first:
                    for deg, d in phrase:
                        f = mtof(self.degree_to_midi(deg, st.get("lead_oct", 0)))
                        dur = d * beat * 0.95
                        if inst == "flute": sig = flute(f, dur, rng)
                        elif inst == "erhu": sig = erhu(f, dur, rng)
                        elif inst == "guitar": sig = guitar_lead(f, dur, rng)
                        elif inst == "bell": sig = bell(f, dur, rng)
                        else: sig = pluck(f, dur, 1.2, rng)
                        self.add("lead", t, sig, st.get("lead_gain", 1.0))
                        t += d * beat
                bar += 2
            sec += 1
        # doprovod
        for b in range(self.bars):
            t0 = b * 4 * beat
            ch = self.chord_midis(b)
            if st.get("drone"):
                if b % 2 == 0: self.add("pad", t0, drone(mtof(ch[0] - 12), 8 * beat), st.get("drone_gain", 1.0))
            gtr = st.get("gtr")
            if gtr:
                pc = [mtof(ch[0]), mtof(ch[0] + 7), mtof(ch[0] + 12)]
                g = st.get("gtr_gain", 1.0)
                if gtr == "chug":        # dušené osminy, na „jedna“ plný akord
                    self.add("gtr", t0, guitar_chord(pc, beat * 1.5, False, rng), g)
                    for k in range(3, 8): self.add("gtr", t0 + k * beat / 2, guitar_chord(pc[:2], beat / 2, True, rng), g * 0.8)
                elif gtr == "gallop":    # cval (intenzivní): ta-ta-tá
                    for k in range(4):
                        for o in (0, 0.25, 0.5): self.add("gtr", t0 + (k + o) * beat, guitar_chord(pc[:2], beat / 4, True, rng), g * (1.0 if o == 0 else 0.75))
                    if b % 2 == 0: self.add("gtr", t0, guitar_chord(pc, beat * 2, False, rng), g * 0.7)
                elif gtr == "hold":      # dlouhé ležící akordy (mix s klidnou hudbou)
                    self.add("gtr", t0, guitar_chord(pc, beat * 3.6, False, rng), g)
            if st.get("pad", True):
                self.add("pad", t0, pad([mtof(m + 12) for m in ch], 4 * beat), st.get("pad_gain", 1.0))
            arp = st.get("arp", "eighth")
            if arp:
                pattern = [0, 1, 2, 1, 0 + 12, 2, 1, 2] if arp == "eighth" else [0, 2, 12, 2]
                step = beat / 2 if arp == "eighth" else beat
                for k, iv in enumerate(pattern):
                    m = ch[iv % 12 if iv < 12 else 0] + (12 if iv >= 12 else 0) + 12
                    if iv < 12: m = ch[iv] + 12
                    self.add("pluck", t0 + k * step, pluck(mtof(m), step * 1.5, 0.8, rng), 0.55 * st.get("arp_gain", 1.0))
            if st.get("bass", True):
                bp = st.get("bass_pattern", [0, 2.5])
                for bt in bp:
                    self.add("bass", t0 + bt * beat, bass(mtof(ch[0] - 12 + 12), beat * 1.2))
            drums = st.get("drums")
            if drums == "march":
                for k in range(4):
                    self.add("drum", t0 + k * beat, taiko(k % 2 == 0, rng), 1.0 if k == 0 else 0.7)
                self.add("drum", t0 + 3.5 * beat, taiko(False, rng), 0.6)
            elif drums == "battle":
                for k in range(8):
                    self.add("drum", t0 + k * beat / 2, taiko(k % 4 == 0, rng), 0.9 if k % 2 == 0 else 0.5)
                for k in range(16):
                    self.add("drum", t0 + k * beat / 4, shaker(rng), 1.0)
            elif drums == "light":
                self.add("drum", t0, taiko(True, rng), 0.5)
                for k in range(4): self.add("drum", t0 + k * beat + beat / 2, woodblock(rng), 0.8)
            elif drums == "village":
                for k in range(4): self.add("drum", t0 + k * beat, woodblock(rng), 1.0 if k % 2 == 0 else 0.6)
                for k in range(8): self.add("drum", t0 + k * beat / 2, shaker(rng), 0.7)
                if b % 4 == 0: self.add("drum", t0, taiko(True, rng), 0.45)
            elif drums == "rock":
                for k in range(8): self.add("drum", t0 + k * beat / 2, hat(rng, k == 7), 1.0)
                for kb in (0, 1.5, 2): self.add("drum", t0 + kb * beat, kick(rng), 1.0)
                for sb in (1, 3): self.add("drum", t0 + sb * beat, snare(rng), 1.0)
            elif drums == "rock_soft":   # half-time: kopák na 1, virbl na 3
                for k in range(4): self.add("drum", t0 + k * beat, hat(rng), 0.8)
                self.add("drum", t0, kick(rng), 0.8)
                self.add("drum", t0 + 2 * beat, snare(rng), 0.7)
                if b % 4 == 0: self.add("drum", t0, taiko(True, rng), 0.4)
            elif drums == "rock_intense":
                for k in range(16): self.add("drum", t0 + k * beat / 4, kick(rng), 0.75 if k % 2 == 0 else 0.5)
                for sb in (1, 3): self.add("drum", t0 + sb * beat, snare(rng), 1.1)
                for k in range(8): self.add("drum", t0 + k * beat / 2, hat(rng, k % 4 == 3), 1.0)
                if b % 8 == 0: self.add("drum", t0, taiko(True, rng), 0.8)
            elif drums == "heartbeat":   # tlukot ze tmy
                if b % 2 == 0:
                    self.add("drum", t0, taiko(True, rng), 0.35)
                    self.add("drum", t0 + 0.35 * beat, taiko(True, rng), 0.22)
                if b % 4 == 2: self.add("drum", t0 + 2.5 * beat, woodblock(rng), 0.35)
            elif drums == "sparse":
                if b % 4 == 0: self.add("drum", t0, taiko(True, rng), 0.4)
        if st.get("gong"): self.add("drum", 0.0, gong(rng), 1.0)

        mix = (self.buf["lead"] * 1.0 + self.buf["pluck"] * 0.8 + self.buf["pad"] * 1.0 + self.buf["bass"] * 0.7 + self.buf["drum"] * 0.9 + self.buf["gtr"] * 0.85)
        mix = reverb(mix, st.get("reverb", 0.28))
        # smyčka bez švu: konec za hranicí smyčky přičíst na začátek
        tail = mix[self.n:]
        out = mix[: self.n].copy()
        out[: len(tail)] += tail[: self.n]
        out = np.tanh(out * 1.2) / np.tanh(1.2)
        peak = np.max(np.abs(out))
        out = out / peak * 0.85
        return out

def write_wav(path, x):
    data = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())

D, E, F, G, A, Bb, C = 62, 64, 65, 67, 69, 70, 60
# (offset akordu od tóniny v půltónech, moll?)
m_prog1 = [(0, True), (-4, False), (-2, False), (-5, True)]      # i – VI – VII – v
m_prog2 = [(0, True), (5, True), (-2, False), (0, True)]          # i – iv – VII – i
M_prog1 = [(0, False), (-3, True), (5, False), (7, False)]        # I – vi – IV – V
M_prog2 = [(0, False), (5, False), (-3, True), (7, False)]        # I – IV – vi – V

TRACKS = [
    Track("fuanoh_title", 11, 72, D, "minor_pent", 16, m_prog1, dict(leads=["flute"], arp="quarter", drums="sparse", calm=True, intro_bars=2, reverb=0.35)),
    Track("fuanoh_heroes", 23, 84, A - 12, "minor_pent", 16, m_prog2, dict(leads=["erhu"], arp="eighth", drums="sparse", calm=True, reverb=0.32, lead_oct=12)),
    Track("reeka_village", 37, 96, G, "major_pent", 32, M_prog1, dict(leads=["pluck", "flute"], arp="quarter", drums="village", bass_pattern=[0, 2], reverb=0.22, lead_oct=-12)),
    Track("reeka_meadows", 41, 88, C, "major_pent", 32, M_prog2, dict(leads=["flute", "erhu"], arp="eighth", drums="light", reverb=0.28)),
    Track("reeka_forest", 53, 70, E, "minor_pent", 16, m_prog2, dict(leads=["flute", "pluck"], arp="quarter", drums=None, bass=False, calm=True, reverb=0.4, pad_gain=1.3)),
    Track("mountain_march", 67, 104, D, "minor_pent", 32, m_prog1, dict(leads=["erhu", "flute"], arp="eighth", drums="march", bass_pattern=[0, 1, 2, 3], reverb=0.25)),
    Track("soden_village", 71, 92, F, "egyptian", 32, M_prog1, dict(leads=["erhu", "pluck"], arp="quarter", drums="village", reverb=0.24)),
    Track("soden_plains", 83, 100, A - 12, "minor_pent", 32, m_prog1, dict(leads=["flute", "erhu"], arp="eighth", drums="light", reverb=0.26, lead_oct=12)),
    Track("soden_canyon", 97, 112, E, "minor_pent", 32, m_prog2, dict(leads=["erhu", "pluck"], arp="eighth", drums="march", bass_pattern=[0, 1.5, 2, 3.5], reverb=0.24)),
    Track("boss_battle", 101, 132, D, "minor_pent", 32, m_prog2, dict(leads=["erhu", "flute"], arp="eighth", drums="battle", bass_pattern=[0, 0.5, 1.5, 2, 3, 3.5], gong=True, reverb=0.2)),
    # v0.10 Zapečetěný chrám: pomalý, temný motiv – erhu a drnkání nad tichým pochodem, gong na začátku frází
    Track("temple_depths", 113, 76, C, "egyptian", 32, m_prog1, dict(leads=["erhu", "pluck"], arp="quarter", drums="sparse", bass_pattern=[0, 2.5], gong=True, calm=True, reverb=0.35, pad_gain=1.25, lead_oct=-12)),
]

# ---------------- v0.12: nová hudba pro každou mapu ----------------
TRACKS += [
    # Reeka: klidná, táhlá – dlouhé tóny flétny a erhu nad měkkým padem, skoro bez bicích
    Track("reeka_calm_village", 131, 66, G, "major_pent", 32, M_prog2, dict(leads=["flute", "erhu"], arp="quarter", drums=None, calm="long", bass_pattern=[0], reverb=0.38, pad_gain=1.3, arp_gain=0.6, lead_oct=-12)),
    Track("reeka_calm_fields", 137, 62, C, "major_pent", 32, M_prog1, dict(leads=["erhu", "flute"], arp="quarter", drums="sparse", calm="long", bass_pattern=[0], reverb=0.4, pad_gain=1.35, arp_gain=0.5)),
    # Soden: rockovější – kytarové chugy, rockové bicí, erhu / kytara vede melodii
    Track("soden_rock_village", 149, 100, E, "minor_pent", 32, m_prog1, dict(leads=["erhu", "guitar"], arp=None, drums="rock", gtr="chug", gtr_gain=0.8, bass_pattern=[0, 1.5, 2], reverb=0.2, pad_gain=0.6)),
    Track("soden_rock_steppe", 151, 108, A - 12, "egyptian", 32, m_prog2, dict(leads=["guitar", "erhu"], arp=None, drums="rock", gtr="chug", gtr_gain=0.9, bass_pattern=[0, 1.5, 2, 3.5], reverb=0.2, pad_gain=0.5, lead_oct=12)),
    # Údolí orků: mix – ležící kytary a polovičné rockové bicí pod flétnou / erhu
    Track("valley_mix_camp", 163, 84, D, "minor_pent", 32, m_prog1, dict(leads=["flute", "guitar"], arp="quarter", drums="rock_soft", gtr="hold", gtr_gain=0.55, calm=True, bass_pattern=[0, 2], reverb=0.3, arp_gain=0.6)),
    Track("valley_mix_war", 167, 96, E, "egyptian", 32, m_prog2, dict(leads=["erhu", "guitar"], arp="eighth", drums="rock_soft", gtr="chug", gtr_gain=0.65, bass_pattern=[0, 1.5, 2], reverb=0.26, arp_gain=0.5)),
    # Nevreth: tajemná – dron, skleněné zvony, hirajoshi, tlukot ze tmy
    Track("nevreth_mystery", 179, 58, D, "hirajoshi", 32, m_prog2, dict(leads=["bell", "flute"], arp=None, drums="heartbeat", drone=True, calm="long", bass=False, reverb=0.48, pad_gain=0.9, lead_oct=12)),
    # Zapečetěný chrám: intenzivní rock – cval kytar, dvojkopák; boss ještě rychlejší s gongem
    Track("temple_rock", 191, 138, D, "phrygian_pent", 32, m_prog1, dict(leads=["guitar", "erhu"], arp=None, drums="rock_intense", gtr="gallop", gtr_gain=0.85, bass_pattern=[0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5], reverb=0.18, pad_gain=0.5, gong=True)),
    Track("temple_boss", 193, 156, C, "phrygian_pent", 32, m_prog2, dict(leads=["guitar", "guitar", "erhu"], arp=None, drums="rock_intense", gtr="gallop", gtr_gain=1.0, bass_pattern=[0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5], reverb=0.16, pad_gain=0.6, gong=True, lead_gain=1.15)),
]

# ---------------- v0.24.0: Přístav Kaleth ----------------
TRACKS += [
    # přístav: živý trh – drnkání a flétna na stupnici hidžáz, lehké bubínky
    Track("kaleth_harbour", 211, 94, D, "hijaz", 32, M_prog1, dict(leads=["pluck", "flute"], arp="eighth", drums="village", bass_pattern=[0, 1.5, 2], reverb=0.3, arp_gain=0.55)),
    # duny: táhlý dron a erhu, horký vítr
    Track("kaleth_dunes", 223, 70, E, "hijaz", 32, m_prog1, dict(leads=["erhu", "flute"], arp="quarter", drums="sparse", drone=True, calm="long", bass_pattern=[0], reverb=0.42, pad_gain=1.1, arp_gain=0.45)),
    # písečný kolos: těžký rock s gongem
    Track("kaleth_colossus", 227, 128, D, "hijaz", 32, m_prog2, dict(leads=["guitar", "erhu"], arp=None, drums="rock_intense", gtr="chug", gtr_gain=0.9, bass_pattern=[0, 0.5, 1.5, 2, 3, 3.5], reverb=0.2, pad_gain=0.55, gong=True)),
]

# ---------------- v0.29.0: Les šepotů a Strom duší ----------------
TRACKS += [
    # tábořiště hajných: tiché drnkání u ohně a flétna
    Track("forest_camp", 241, 72, A - 12, "minor_pent", 32, M_prog1, dict(leads=["flute", "pluck"], arp="quarter", drums=None, calm="long", bass_pattern=[0], reverb=0.42, pad_gain=1.2, arp_gain=0.55)),
    # les: skleněné zvony a flétna nad dronem, tlukot z hloubky
    Track("forest_whispers", 251, 60, E, "hirajoshi", 32, m_prog1, dict(leads=["bell", "erhu", "flute"], arp="quarter", drums="heartbeat", drone=True, calm="long", bass_pattern=[0], reverb=0.5, pad_gain=1.0, arp_gain=0.3, drone_gain=0.7)),
    # Strom duší: vznosnější – zvony, osminové arpeggio, bubny
    Track("soul_tree", 257, 84, D, "minor_pent", 32, m_prog2, dict(leads=["bell", "flute"], arp="eighth", drums="light", drone=True, calm=True, bass_pattern=[0, 2.5], reverb=0.44, pad_gain=1.1, arp_gain=0.55, lead_oct=12)),
    # Eldrun: těžké bubny, erhu a kytara
    Track("forest_boss", 263, 134, E, "hirajoshi", 32, m_prog2, dict(leads=["erhu", "guitar"], arp="eighth", drums="rock_intense", gtr="chug", gtr_gain=0.85, bass_pattern=[0, 0.5, 1.5, 2, 3, 3.5], reverb=0.22, pad_gain=0.7, gong=True, arp_gain=0.4)),
]

only = sys.argv[2:] if len(sys.argv) > 2 else None
for tr in TRACKS:
    if only and tr.name not in only: continue
    x = tr.render()
    write_wav(os.path.join(OUT, tr.name + ".wav"), x)
    print(f"{tr.name}: {len(x)/SR:.1f} s, rms={np.sqrt(np.mean(x**2)):.3f}")
