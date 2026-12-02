# Sound effects for the 38.2s kitten rescue video, timed to its shots.
# Usage: python3 compose_sfx.py out_sfx.wav
import sys, wave
import numpy as np

SR = 44100
DUR = 38.208
N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)

def add(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))

def band(x, lo, hi):  # static band-pass via FFT
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))

def noise(dur): return rng.standard_normal(int(dur * SR))

def fades(n, a, r):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

def sweep(dur, f0, f1, q=0.25):  # noise whose band moves f0 -> f1 (block-wise FFT filtering)
    n = int(dur * SR); out = np.zeros(n); blk = 2048; x = noise(dur + 0.1)
    win = np.hanning(blk)
    for s in range(0, n - blk, blk // 2):
        fc = f0 * (f1 / f0) ** (s / n)
        out[s:s + blk] += band(x[s:s + blk] * win, fc * (1 - q), fc * (1 + q))
    return out / (np.max(np.abs(out)) + 1e-9)

# --- rain on the road (0-14s), softer in the forest (13.5-19s)
r = band(noise(14.5), 2500, 12000) * 0.5 + band(noise(14.5), 400, 2500) * 0.25
add(r * fades(len(r), 0.4, 1.5), 0, -0.4, 0.22); add(np.roll(r, 7000) * fades(len(r), 0.4, 1.5), 0, 0.4, 0.22)
for t0 in rng.uniform(0, 14, 260):  # individual drops
    n = int(0.015 * SR); d = band(noise(0.015), 3000, 9000) * np.exp(-np.arange(n) / SR * 400)
    add(d, t0, rng.uniform(-0.8, 0.8), 0.08)
fr = band(noise(6), 1500, 8000); add(fr * fades(len(fr), 1.0, 1.5), 13.3, 0, 0.1)

# --- distant thunder on the first cut
th = band(noise(3.5), 25, 180); th *= np.exp(-np.arange(len(th)) / SR * 1.1) * fades(len(th), 0.15, 0.5)
add(th / np.max(np.abs(th)), 1.55, 0.2, 0.55)

def meow(t0, f0=780, dur=0.55, vel=0.25, pan=0.0):  # small kitten "mew": pitch arc + vowel-like formants
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    f = f0 * (1 + 0.35 * np.sin(np.pi * u) - 0.15 * u) * (1 + 0.01 * np.sin(2 * np.pi * 7 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.zeros(n)
    form = 1400 + 900 * np.sin(np.pi * np.clip(u * 1.3, 0, 1))  # "i -> a -> u"
    for k in range(1, 12):
        w = np.exp(-((f * k - form) / 700) ** 2) + 0.3 * np.exp(-((f * k - 3200) / 900) ** 2)
        s += np.sin(k * ph) * w / k ** 0.5
    s *= np.sin(np.pi * u) ** 0.6
    s += band(noise(dur), 2000, 6000)[:n] * 0.03 * np.sin(np.pi * u)
    add(s / (np.max(np.abs(s)) + 1e-9), t0, pan, vel)

# --- kittens on the road, car approaches and passes (3-5.3s)
meow(2.1, 820, 0.5, 0.18, 0.1)
def engine(t0, dur, f_from, f_to, vel, pan_from, pan_to, rumble=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    f = f_from * (f_to / f_from) ** u
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum(np.sin(k * ph) / k for k in range(1, 9)) * rumble
    s += band(noise(dur), 80, 900)[:n] * 0.6
    e = np.clip(u * 1.2, 0, 1) ** 2.2 * np.clip((1 - u) * 4, 0, 1)
    s = s * e / (np.max(np.abs(s * e)) + 1e-9)
    for i in range(0, n, 4410):  # moving pan
        p = pan_from + (pan_to - pan_from) * i / n
        add(s[i:i + 4410], t0 + i / SR, p, vel)
engine(2.9, 2.5, 70, 55, 0.5, -0.1, 0.7)
hiss = band(noise(2.2), 1500, 7000); hiss *= np.clip(np.linspace(0, 1, len(hiss)) * 1.3, 0, 1) ** 3 * fades(len(hiss), 0, 0.4)
add(hiss, 3.0, 0.3, 0.3)
add(sweep(1.0, 600, 2500) * fades(int(SR * 1.0), 0.05, 0.6), 4.5, 0.6, 0.35)  # pass-by whoosh
meow(5.45, 900, 0.45, 0.22, -0.2)  # frightened mew at the wall

# --- truck: rumble builds, spray, horn into the blinding lights (6-9.5s)
engine(5.6, 3.9, 38, 46, 0.85, 0.5, 0.0, rumble=1.4)
sp = band(noise(1.4), 700, 6000) * np.exp(-np.arange(int(1.4 * SR)) / SR * 2.5) * fades(int(1.4 * SR), 0.08, 0.2)
add(sp, 7.0, 0.6, 0.35)
def horn(t0, dur, vel=0.4):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in (311, 392):
        ph = 2 * np.pi * f * t * (1 - 0.004 * t)
        s += np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3
    s = band(s, 200, 4000) * fades(n, 0.03, 0.12)
    add(s / np.max(np.abs(s)), t0, 0, vel)
horn(7.6, 0.35, 0.28); horn(8.1, 1.3, 0.38)

# --- walking on along the road (10-13.5s): small wet paw steps, a mew
for i, t0 in enumerate(np.arange(10.2, 13.4, 0.28)):
    n = int(0.05 * SR); st = band(noise(0.05), 800, 5000) * np.exp(-np.arange(n) / SR * 90)
    add(st, t0 + rng.uniform(-0.03, 0.03), 0.2 * (-1) ** i, 0.12)
meow(12.0, 760, 0.6, 0.16, 0.1)

# --- forest stream (13.5-19s), a twig, fast whoosh into the bright flash at 17s
st = band(noise(5.8), 300, 4000); st *= (1 + 0.4 * np.sin(2 * np.pi * 0.7 * np.arange(len(st)) / SR))
add(st * fades(len(st), 1.0, 0.8), 13.5, -0.3, 0.14)
tw = band(noise(0.08), 1500, 7000) * np.exp(-np.arange(int(0.08 * SR)) / SR * 60); add(tw, 15.6, 0.5, 0.35)
add(sweep(1.3, 300, 5000) * fades(int(1.3 * SR), 0.9, 0.05), 15.95, 0, 0.45)
add(sweep(1.2, 4000, 500) * fades(int(1.2 * SR), 0.02, 0.8), 17.2, 0, 0.3)

# --- pond (18.8-23s): calm water laps and crickets
lap = band(noise(4.5), 100, 1200); lap *= (0.6 + 0.4 * np.sin(2 * np.pi * 0.45 * np.arange(len(lap)) / SR)) * fades(len(lap), 0.4, 0.8)
add(lap, 18.8, 0, 0.18)
for t0 in np.arange(18.9, 23.2, 0.42):
    n = int(0.06 * SR); tt = np.arange(n) / SR
    c = np.sin(2 * np.pi * 4700 * tt) * (np.sin(2 * np.pi * 60 * tt) > 0) * np.hanning(n)
    add(c, t0 + rng.uniform(0, 0.05), 0.7, 0.05)

# --- river crossing (23-27s): rushing water grows, splash, big wave at 27s
rv = band(noise(5.2), 120, 6000); rv *= np.linspace(0.5, 1.0, len(rv)) * fades(len(rv), 0.5, 0.15)
add(rv, 22.9, -0.3, 0.26); add(np.roll(rv, 9000), 22.9, 0.3, 0.26)
for t0 in rng.uniform(23, 27, 30):  # bubbles
    n = int(0.04 * SR); tt = np.arange(n) / SR; f = rng.uniform(500, 1400)
    add(np.sin(2 * np.pi * f * (1 + 6 * tt) * tt) * np.hanning(n), t0, rng.uniform(-0.7, 0.7), 0.05)
def splash(t0, dur, vel, pan=0.0):
    n = int(dur * SR); s = band(noise(dur), 150, 8000)
    s *= np.exp(-np.arange(n) / SR * (3.0 / dur)) * fades(n, 0.01, 0.2)
    add(s / np.max(np.abs(s)), t0, pan, vel)
splash(24.2, 0.5, 0.2, 0.3); splash(25.6, 0.5, 0.2, -0.2)
splash(26.9, 1.6, 0.6)
add(sweep(1.2, 2500, 200) * fades(int(1.2 * SR), 0.02, 0.6), 27.8, 0, 0.3)  # dark tumble

# --- hollow (29.8-31.5s): quiet drips and a soft purr
for t0 in (29.9, 30.5, 31.1):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    add(np.sin(2 * np.pi * (1600 - 4000 * tt) * tt) * np.exp(-tt * 40), t0, 0.4, 0.12)
pu = band(noise(1.8), 40, 400) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 26 * np.arange(int(1.8 * SR)) / SR)))
add(band(pu, 40, 500) * fades(len(pu), 0.3, 0.5), 29.9, -0.1, 0.18)

# --- rescue (31.5-38s): flashlight click, steps on leaves, cloth rustle, contented mews
def click(t0, vel=0.4):
    n = int(0.03 * SR); tt = np.arange(n) / SR
    add(band(noise(0.03), 1500, 9000) * np.exp(-tt * 300) + np.sin(2 * np.pi * 2500 * tt) * np.exp(-tt * 400), t0, 0.3, vel)
click(31.45)
for t0 in (31.7, 32.35):
    n = int(0.25 * SR); lv = band(noise(0.25), 600, 7000) * np.exp(-np.arange(n) / SR * 14)
    add(lv * (rng.random(n) > 0.6), t0, 0.5, 0.35)
meow(33.0, 840, 0.5, 0.16, -0.3)
for t0, d in ((34.6, 0.7), (35.6, 0.9)):
    cl = band(noise(d), 300, 3500) * fades(int(d * SR), 0.2, 0.3) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * np.arange(int(d * SR)) / SR))
    add(cl, t0, 0.4, 0.13)
meow(36.6, 700, 0.7, 0.18, 0.2)

# --- master
st = np.stack([L, R], 1)
st *= 0.9 / np.max(np.abs(st))
fn = int(0.5 * SR); st[-fn:] *= np.linspace(1, 0, fn)[:, None]
pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok", N / SR)
