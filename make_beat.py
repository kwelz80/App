"""Original 128 BPM beat for the media center promo. No samples, all synthesized."""
import numpy as np, wave, sys

SR = 44100
BPM = 128
B = 60 / BPM
# usage: make_beat.py out.wav [total_beats build_beat end_beat]
TOTAL_BEATS = int(sys.argv[2]) if len(sys.argv) > 2 else 56
TAIL = 1.5
N = int((TOTAL_BEATS * B + TAIL) * SR)
out = np.zeros((N, 2))
rng = np.random.default_rng(7)

def add(sig, t, pan=0.0, gain=1.0):
    i = int(t * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    l = np.sqrt(0.5 * (1 - pan)); r = np.sqrt(0.5 * (1 + pan))
    out[i:i + len(sig), 0] += sig * l
    out[i:i + len(sig), 1] += sig * r

def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    ai = int(a * SR)
    if ai: e[:ai] *= np.linspace(0, 1, ai)
    return e

def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t / 0.03)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / 0.18)
    s += 0.3 * np.sin(ph) * np.exp(-t / 0.01)
    return np.tanh(s * 1.6)

def clap():
    n = int(0.25 * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    # band-ish: diff of noise
    nz = np.diff(np.concatenate([[0], nz]))
    e = np.exp(-t / 0.07)
    for off in (0.0, 0.011, 0.022):
        k = int(off * SR); e[k:k + 80] += 0.6
    return nz * e * 0.35

def hat(open_=False):
    n = int((0.25 if open_ else 0.05) * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n); nz = np.diff(np.concatenate([[0], nz]))
    nz = np.diff(np.concatenate([[0], nz]))
    return nz * np.exp(-t / (0.08 if open_ else 0.012)) * 0.12

def saw(freq, dur, detune=(0,), cutoff_decay=0.15, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for d in detune:
        f = freq * 2 ** (d / 1200)
        s += 2 * ((t * f + rng.random()) % 1) - 1
    s /= len(detune)
    # cheap one-pole lowpass with decaying cutoff
    cut = 300 + 4000 * np.exp(-t / cutoff_decay)
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.zeros(n); prev = 0.0
    for i in range(n):
        prev = (1 - a[i]) * s[i] + a[i] * prev
        y[i] = prev
    e = np.minimum(1, t / 0.004) * np.exp(-t / (dur * 0.6))
    return y * e * amp

def midi(m): return 440 * 2 ** ((m - 69) / 12)

# C - G - Am - F  (one chord per bar of 4 beats)
chords = [[60, 64, 67], [55, 59, 62, 67], [57, 60, 64], [53, 57, 60, 65]]
bass_roots = [36, 43, 45, 41]
lead = [72, 76, 79, 76, 74, 71, 74, 79, 72, 76, 81, 76, 77, 72, 77, 81]  # 8ths per bar pattern idx

BUILD = int(sys.argv[3]) if len(sys.argv) > 3 else 36  # rapid-cut section starts
END = int(sys.argv[4]) if len(sys.argv) > 4 else 40    # end card starts

for beat in range(TOTAL_BEATS):
    t = beat * B
    bar = beat // 4
    ch = chords[bar % 4]
    root = bass_roots[bar % 4]
    drop_out = BUILD <= beat < END
    endcard = beat >= END
    # drums
    if not drop_out:
        add(kick(), t, gain=0.9 if not endcard else 0.75)
        if beat % 2 == 1: add(clap(), t, pan=0.0, gain=1.0)
        add(hat(), t + B / 2, pan=0.3)
        if beat % 4 == 3: add(hat(True), t + B / 2, pan=-0.3)
        add(hat(), t + B / 4, pan=-0.2, gain=0.5)
        add(hat(), t + 3 * B / 4, pan=0.2, gain=0.5)
    # bass: pumping 8ths
    if not drop_out:
        for k in range(2):
            add(saw(midi(root), B / 2 * 0.9, detune=(0, 7), cutoff_decay=0.06, amp=0.35), t + k * B / 2)
    # chord stabs on offbeats
    if not drop_out:
        for m in ch:
            add(saw(midi(m), B * 0.45, detune=(-12, 0, 12), cutoff_decay=0.08, amp=0.09), t + B / 2, pan=rng.uniform(-0.5, 0.5))
    # lead pluck arp (after the hook)
    if beat >= 8 and not drop_out:
        for k in range(2):
            idx = (beat % 8) * 2 + k
            n_ = lead[idx % len(lead)] + (0 if bar % 4 in (0, 2) else -2 if bar % 4 == 1 else 1)
            add(saw(midi(n_), B / 2, detune=(0, 5), cutoff_decay=0.05, amp=0.12), t + k * B / 2, pan=0.25 if k else -0.25)

# build section: snare roll + riser + filtered chords
for i in range(16):
    tt = BUILD * B + i * B / 4
    add(clap(), tt, gain=0.4 + 0.6 * i / 15)
rn = int(4 * B * SR); tr = np.arange(rn) / SR
f = 200 + 3000 * (tr / tr[-1]) ** 2
riser = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.06 * (tr / tr[-1]) + rng.standard_normal(rn) * 0.04 * (tr / tr[-1]) ** 2
add(riser, BUILD * B)
for m in chords[0]:
    add(saw(midi(m + 12), 4 * B, detune=(-10, 10), cutoff_decay=0.6, amp=0.05), BUILD * B)

# impact at end card
add(kick(), END * B, gain=1.2)
nz = rng.standard_normal(int(1.2 * SR)); add(nz * np.exp(-np.arange(len(nz)) / SR / 0.3) * 0.12, END * B)
# final chord ring-out
for m in chords[0] + [72]:
    add(saw(midi(m), 1.6, detune=(-12, 0, 12), cutoff_decay=0.4, amp=0.07), TOTAL_BEATS * B)
add(kick(), TOTAL_BEATS * B)

# cut ticks (the "thumb" tap) every 2 beats during body
for beat in range(0, BUILD, 2):
    n = int(0.03 * SR); t = np.arange(n) / SR
    add(np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.006) * 0.15, beat * B)

# glue: soft clip + normalize
out = np.tanh(out * 1.4)
out /= np.abs(out).max() / 0.89
fade = int(0.8 * SR); out[-fade:] *= np.linspace(1, 0, fade)[:, None]
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", len(pcm) / SR, "s")
