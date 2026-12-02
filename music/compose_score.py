# 38.2s score for the kitten rescue video. 80 BPM: 1 beat = 0.75 s.
import sys, wave
import numpy as np

SR = 44100
DUR = 38.208
BEAT = 0.75
N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def hz(n):  # midi -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def m(s):  # "A4", "Bb3", "F#5"
    acc = 1 if "#" in s else -1 if (len(s) > 2 and s[1] == "b") else 0
    return 12 * (int(s[-1]) + 1) + NOTE[s[0]] + acc

def add(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))

def env(n, a, r, total):
    e = np.ones(n); na = max(1, int(a * SR)); nr = max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    if nr < n: e[-nr:] *= np.linspace(1, 0, nr)
    return e

def piano(note, t0, dur=2.5, vel=0.5, pan=0.0):
    n = int((dur + 1.5) * SR); t = np.arange(n) / SR; f = hz(note)
    s = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * (1 + 0.0004 * k * k)  # slight inharmonicity
        if fk > 16000: break
        s += np.sin(2 * np.pi * fk * t) * (0.6 ** (k - 1)) * np.exp(-t * (1.2 + 0.9 * k) * (f / 440) ** 0.3)
    s *= np.minimum(1, t / 0.004) * np.where(t > dur, np.exp(-(t - dur) * 6), 1)
    add(s, t0, pan, vel * 0.35)

def strings(note, t0, dur, vel=0.3, a=0.6, r=0.8, pan=0.0, bright=6):
    n = int((dur + r) * SR); t = np.arange(n) / SR; f = hz(note)
    s = np.zeros(n)
    for det, p in ((-0.06, -1), (0.0, 0), (0.07, 1)):
        vib = 1 + 0.003 * np.sin(2 * np.pi * (5.2 + det) * t + p)
        ph = 2 * np.pi * np.cumsum(f * (1 + det / 100) * vib) / SR
        for k in range(1, bright + 1):
            if f * k > 14000: break
            s += np.sin(k * ph + p * k) / k
    e = env(n, a, r, dur)
    add(s * e / 3, t0, pan, vel * 0.12)

def pizz(note, t0, vel=0.4, pan=0.0):
    n = int(0.6 * SR); t = np.arange(n) / SR; f = hz(note)
    s = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 for k in range(1, 5)) * np.exp(-t * 9)
    add(s * np.minimum(1, t / 0.003), t0, pan, vel * 0.3)

def sub_hit(t0, f=45, vel=1.0):
    n = int(2.5 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (f + 40 * np.exp(-t * 20)) * t) * np.exp(-t * 1.8)
    add(s, t0, 0, vel * 0.55)

def boom(t0, vel=1.0):  # cinematic hit: sub + filtered noise burst
    sub_hit(t0, 42, vel)
    n = int(2.0 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = np.convolve(noise, np.ones(30) / 30, mode="same")  # crude low-pass
    add(noise * np.exp(-t * 3.5) * 0.5, t0, -0.2, vel * 0.5)
    add(noise[::-1][:n] * np.exp(-t * 3.5) * 0.5, t0, 0.2, vel * 0.5)

def heartbeat(t0, vel=0.6):
    for dt, v in ((0, 1.0), (0.22, 0.7)):
        n = int(0.5 * SR); t = np.arange(n) / SR
        s = np.sin(2 * np.pi * (55 + 30 * np.exp(-t * 30)) * t) * np.exp(-t * 12)
        add(s, t0 + dt, 0, vel * v * 0.6)

def swell(t0, dur, vel=0.4, reverse=True, hi=False):  # noise riser
    n = int(dur * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    k = 6 if hi else 40
    noise = noise - np.convolve(noise, np.ones(k) / k, mode="same") if hi else np.convolve(noise, np.ones(k) / k, mode="same")
    e = (t / dur) ** 3 if reverse else np.exp(-t * 2)
    add(noise * e, t0, -0.3, vel * 0.25); add(np.roll(noise, 999) * e, t0, 0.3, vel * 0.25)

def chime(note, t0, vel=0.3, pan=0.0):  # glassy bell for the flash / rescue
    n = int(3 * SR); t = np.arange(n) / SR; f = hz(note)
    s = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 3)
         + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 6)) * np.exp(-t * 1.5)
    add(s * np.minimum(1, t / 0.002), t0, pan, vel * 0.25)

def rain(t0, dur, vel=0.08):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n); noise -= np.convolve(noise, np.ones(4) / 4, mode="same")
    e = np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.5)
    add(noise * e, t0, -0.5, vel); add(np.roll(noise, 5000) * e, t0, 0.5, vel)

def B(b): return b * BEAT  # beats -> seconds

# ---- A 0-4.5s (beats 0-6): rainy night, lonely piano in A minor
rain(0, 9.5, 0.05)
strings(m("A2"), 0, B(6), 0.25, a=1.5, r=1.0, bright=4)
strings(m("E3"), 0, B(6), 0.18, a=1.5, r=1.0, bright=4)
for b, n in ((0, "E5"), (1, "C5"), (2, "B4"), (3, "A4"), (4, "C5"), (5, "A4")):
    piano(m(n), B(b), 1.6, 0.45, 0.15)
piano(m("A3"), 0, 3, 0.3, -0.2); piano(m("F3"), B(4), 2, 0.3, -0.2)

# ---- B 4.5-9s (beats 6-12): danger, car and truck; pulse accelerates into hit at 9.0
strings(m("E2"), B(6), B(6), 0.35, a=2.0, r=0.3, bright=5)
strings(m("F3"), B(6), B(6), 0.15, a=3.0, r=0.3, bright=5)  # E-F minor second rub
for b in (6, 7, 8, 9, 10, 10.5, 11, 11.5):
    heartbeat(B(b), 0.4 + 0.05 * (b - 6))
swell(B(8), B(4), 0.9)
boom(B(12), 0.7)  # truck lights, 9.0 s

# ---- C 9-17.25s (beats 12-23): walking on, small hope (Am F C G Am Esus)
prog = [(12, ["A2", "A3", "C4", "E4"]), (14, ["F2", "F3", "A3", "C4"]), (16, ["C3", "G3", "C4", "E4"]),
        (18, ["G2", "G3", "B3", "D4"]), (20, ["A2", "A3", "C4", "E4"]), (22, ["E2", "B3", "E4", "A4"])]
for i, (b, ch) in enumerate(prog):
    for n in ch[1:]:
        strings(m(n), B(b), B(2) + (B(1) if b == 22 else 0), 0.16, a=0.5, r=0.6)
    for k in range(4):  # walking eighth-note pizzicato
        pizz(m(ch[0]) + (12 if k % 2 else 0), B(b + k * 0.5), 0.5, -0.3)
mel = [(12.5, "E5"), (13, "D5"), (13.5, "C5"), (14, "C5"), (15, "A4"), (16, "G4"), (16.5, "C5"), (17, "E5"),
       (18, "D5"), (19, "B4"), (20, "C5"), (20.5, "B4"), (21, "A4")]
for b, n in mel:
    piano(m(n), B(b), 1.0, 0.42, 0.2)

# ---- D 17.25-19.5s (beats 23-26): white flash
swell(B(21), B(2), 0.8, hi=True)
sub_hit(B(23), 50, 0.5)
for i, n in enumerate(("C6", "E6", "G6", "B6", "E7")):
    chime(m(n), B(23) + i * 0.09, 0.35, -0.6 + 0.3 * i)
for n in ("F3", "C4", "E4", "A4"):
    strings(m(n), B(23), B(3), 0.14, a=0.3, r=1.2)

# ---- E 19.5-28.5s (beats 26-38): river crossing, driving ostinato, crescendo
riv = [(26, "D", ["D3", "A3", "F4"]), (28, "Bb", ["Bb2", "F3", "D4"]), (30, "F", ["F2", "C4", "A4"]),
       (32, "C", ["C3", "G3", "E4"]), (34, "D", ["D3", "A3", "F4"]), (36, "Bb", ["Bb2", "F3", "D4"])]
for i, (b, root, ch) in enumerate(riv):
    g = 1.4 + 0.45 * i  # crescendo across the crossing
    for n in ch:
        strings(m(n), B(b), B(2), 0.22 * g, a=0.15, r=0.3, bright=7)
    r0 = m(ch[0])
    for k in range(8):  # sixteenth-ish ostinato on root/fifth
        strings(r0 + (0, 12, 7, 12)[k % 4], B(b + k * 0.25), B(0.22), 0.45 * g, a=0.01, r=0.06, pan=0.4, bright=6)
    heartbeat(B(b), 0.25 * g); heartbeat(B(b + 1), 0.2 * g)
for b, n in ((26, "A5"), (27, "F5"), (28, "F5"), (29, "D5"), (30, "C5"), (31, "A5"), (32, "G5"), (33, "E5"),
             (34, "A5"), (35, "D6"), (36, "D6"), (36.5, "C6"), (37, "Bb5")):
    strings(m(n), B(b), B(1.0), 0.32 + 0.05 * (b - 26), a=0.08, r=0.25, pan=-0.2)
swell(B(35), B(3), 0.9)
sub_hit(B(26), 48, 0.6)
boom(B(36), 0.7)  # crest just before the dark cut

# ---- F 28.5-31.5s (beats 38-42): darkness, hiding in the hollow
strings(m("A1"), B(38), B(4), 0.2, a=0.8, r=0.5, bright=3)
piano(m("E4"), B(38.5), 2, 0.3, 0.1); piano(m("C4"), B(40), 2, 0.28, -0.1); piano(m("B3"), B(41), 1.5, 0.25)

# ---- G 31.5-38.25s (beats 42-51): the hand, rescue, warm C major resolution
chime(m("G5"), B(41.8), 0.3, 0.3)
end = [(42, ["F2", "F3", "A3", "C4", "E4"]), (44, ["C3", "G3", "C4", "E4", "G4"]),
       (46, ["G2", "G3", "B3", "D4", "F4"]), (48, ["C2", "C3", "G3", "C4", "E4", "G4"])]
for b, ch in end:
    last = b == 48
    for n in ch:
        strings(m(n), B(b), B(2) if not last else 2.3, 0.2 if not last else 0.24, a=0.6, r=1.5 if not last else 2.0)
    piano(m(ch[0]), B(b), 2.5, 0.4, -0.3)
for b, n in ((42, "C5"), (42.5, "A4"), (43, "C5"), (43.5, "F5"), (44, "E5"), (45, "G5"), (46, "F5"), (46.5, "E5"),
             (47, "D5"), (48, "E5"), (48, "C5")):
    piano(m(n), B(b), 1.6, 0.5, 0.2)
for i, n in enumerate(("C6", "G6", "E6", "C7")):
    chime(m(n), B(48) + i * 0.18, 0.25, -0.4 + 0.27 * i)

# ---- simple stereo reverb (FFT convolution with decaying noise IR) and master
ir_n = int(2.2 * SR); t = np.arange(ir_n) / SR
def conv(x, ir):
    n = len(x) + len(ir); f = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, f) * np.fft.rfft(ir, f), f)[: len(x)]
irL = rng.standard_normal(ir_n) * np.exp(-t * 3.2); irR = rng.standard_normal(ir_n) * np.exp(-t * 3.2)
irL[: int(0.02 * SR)] = 0; irR[: int(0.027 * SR)] = 0
irL /= np.sqrt(np.sum(irL ** 2)); irR /= np.sqrt(np.sum(irR ** 2))
wet = 0.32
Lo = L + wet * conv(L, irL); Ro = R + wet * conv(R, irR)
st = np.stack([Lo, Ro], 1)
st = np.tanh(st / (np.max(np.abs(st)) * 0.9) * 1.2) / np.tanh(1.2 / 0.9)  # gentle limiting
fade = np.ones(N); nf = int(0.9 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
st *= fade[:, None] * 0.89
st[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("peak", float(np.max(np.abs(st))), "seconds", N / SR)
