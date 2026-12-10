"""Original dramatic/epic brass fanfare, 13 s, 120 bpm. Writes a 48 kHz stereo WAV.
Usage: python3 fanfare.py out.wav"""
import sys, numpy as np, wave
SR = 48000; DUR = 13.0; BEAT = 0.5
N = int(SR * DUR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
def hz(n):  # note name like C5, F#4, Bb3
    names = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
    s = names[n[0]] + (1 if '#' in n else -1 if 'b' in n[1:] else 0)
    return 440 * 2 ** ((s + 12 * (int(n[-1]) + 1) - 69) / 12)
def add(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR); j = min(N, i + len(sig))
    if i >= N: return
    s = sig[:j - i] * gain
    L[i:j] += s * np.sqrt((1 - pan) / 2); R[i:j] += s * np.sqrt((1 + pan) / 2)
def brass(f, dur, vel=1.0, bright=1.0):
    n = int(SR * (dur + 0.25)); t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.25) / 0.3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    # brightness rises on attack then settles (brassy "blat")
    br = bright * (0.55 + 0.45 * np.exp(-t / 0.12))
    out = np.zeros(n)
    for k in range(1, 14):
        if f * k > 9000: break
        amp = (1 / k) * np.exp(-(k - 1) * (1.15 - br) * 0.55)
        out += amp * np.sin(k * ph + rng.random())
    att = np.clip(t / 0.035, 0, 1)
    rel = np.clip((dur + 0.25 - t) / 0.25, 0, 1)
    return out * att * rel * (0.85 + 0.15 * np.exp(-t / 0.2)) * vel
def timp(f, vel=1.0, dur=1.6):
    n = int(SR * dur); t = np.arange(n) / SR
    fr = f * (1 + 0.06 * np.exp(-t / 0.05))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    body = (np.sin(ph) + 0.4 * np.sin(1.5 * ph) + 0.2 * np.sin(2 * ph)) * np.exp(-t / 0.55)
    hit = rng.standard_normal(n) * np.exp(-t / 0.015) * 0.3
    return (body + hit) * vel
def snare(vel=1.0):
    n = int(SR * 0.25); t = np.arange(n) / SR
    noise = rng.standard_normal(n); noise = noise - np.convolve(noise, np.ones(6) / 6, 'same')
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.03)
    return (noise * np.exp(-t / 0.07) * 0.5 + tone * 0.5) * vel
def crash(vel=1.0, dur=3.0):
    n = int(SR * dur); t = np.arange(n) / SR
    x = rng.standard_normal(n); x = x - np.convolve(x, np.ones(3) / 3, 'same')
    return x * np.exp(-t / 1.1) * np.clip(t / 0.005, 0, 1) * 0.35 * vel
def boom(vel=1.0, dur=2.5):
    n = int(SR * dur); t = np.arange(n) / SR
    f = 38 + 60 * np.exp(-t / 0.06)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t / 0.7) + rng.standard_normal(n) * np.exp(-t / 0.02) * 0.4) * vel
def choir(f, dur, vel=1.0):
    n = int(SR * (dur + 0.6)); t = np.arange(n) / SR
    out = np.zeros(n)
    for dt in (-0.006, 0, 0.007):  # detuned voices
        ph = 2 * np.pi * np.cumsum(f * (1 + dt) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t + dt * 900))) / SR
        for k in range(1, 20):
            if f * k > 6000: break
            fk = f * k  # "ah" formants near 700 and 1150 Hz
            g = np.exp(-((fk - 700) / 250) ** 2) + 0.6 * np.exp(-((fk - 1150) / 300) ** 2) + 0.25 / k
            out += g * np.sin(k * ph)
    env = np.clip(t / 0.4, 0, 1) * np.clip((dur + 0.6 - t) / 0.6, 0, 1)
    return out * env * vel / 3
b = lambda beats: beats * BEAT
# --- intro: timpani roll on C building up, low brass pedal
for k in range(32):
    t = b(k * 0.125); v = 0.15 + 0.75 * (k / 31) ** 1.5
    add(timp(hz('C2'), v, 0.6), t, pan=rng.uniform(-.2, .2), gain=0.5)
for n in ('C2', 'C3', 'G3', 'Eb4'):
    add(brass(hz(n), b(1.8), 1.0, 1.1), 0, gain=0.3)
    add(brass(hz(n), b(1.8), 1.0, 1.1), b(2), gain=0.34)
for n in ('C3', 'G3', 'Eb4', 'G4'): add(choir(hz(n), b(3.6), 0.9), b(0.2), gain=0.18)
add(boom(1.0), 0, gain=0.9); add(boom(1.0), b(2), gain=0.9)
add(brass(hz('Ab2'), b(0.9), 1.0, 1.1), b(3), gain=0.3); add(brass(hz('Bb2'), b(0.6), 1.0, 1.1), b(3.4), gain=0.3)
# --- melody (original)
mel = [('G4',4,1/3),('G4',4+1/3,1/3),('G4',4+2/3,1/3),('C5',5,2),('E5',7,1),('G5',8,3),
       ('F5',11,1),('E5',12,1),('D5',13,1),('E5',14,2),('C5',16,2),
       ('Ab4',18,1),('C5',19,1),('Bb4',20,1),('D5',21,1),('G5',22.5,0.5),('C6',23,3.5),('C5',23,3.5)]
for n, s, d in mel:
    add(brass(hz(n), b(d) * 0.95, 1.0, 1.05), b(s), pan=0.1, gain=0.42)
    add(brass(hz(n) / 2, b(d) * 0.95, 0.8, 0.9), b(s), pan=-0.15, gain=0.22)  # horns an octave down
# --- harmony (brass section pads)
chords = [(5,3,['C4','E4','G4']),(8,3,['C4','E4','G4']),(11,2,['F3','A4','C4']),(13,1,['G3','B4','D4']),
          (14,2,['C4','E4','G4']),(16,2,['A3','C4','E4']),(18,2,['Ab3','C4','Eb4']),(20,2,['Bb3','D4','F4']),
          (23,3.5,['C4','E4','G4'])]
for s, d, ns in chords:
    for k, n in enumerate(ns):
        add(brass(hz(n), b(d) * 0.97, 0.7, 0.8), b(s), pan=[-0.5, 0.0, 0.5][k], gain=0.16)
for s_, d, ns in chords:
    for n in ns: add(choir(hz(n), b(d), 0.8), b(s_), gain=0.13)
for n in ('C5', 'E5', 'G5'): add(choir(hz(n), b(3.5), 1.0), b(23), gain=0.12)
bass = [(5,'C2',3),(8,'C2',3),(11,'F2',2),(13,'G2',1),(14,'C2',2),(16,'A2',2),(18,'Ab1',2),(20,'Bb1',2),(23,'C2',3.5)]
for s, n, d in bass:
    add(brass(hz(n), b(d) * 0.9, 0.9, 0.7), b(s), gain=0.3)
    add(timp(hz(n), 0.8), b(s), gain=0.55)
# --- drums: march snare from beat 8, crashes on big arrivals
for k in range(8 * 2, 22 * 2):
    beat = k / 2; v = 0.9 if k % 2 == 0 else 0.45
    add(snare(v), b(beat), pan=0.15, gain=0.35)
    if k % 4 == 3: add(snare(0.35), b(beat + 0.25), pan=0.15, gain=0.35)
for k in range(16):  # snare roll into the climax
    add(snare(0.3 + 0.6 * k / 15), b(20 + k * 0.125), pan=0.15, gain=0.35)
for s in (5, 8, 14, 23): add(crash(1.3), b(s), pan=-0.3); add(crash(1.0), b(s), pan=0.4)
for s_, _, _ in chords: add(boom(0.8), b(s_), gain=0.6)
add(boom(1.2, 3.5), b(23), gain=1.0)
for k in range(24):  # timpani crescendo in the pause before the climax
    add(timp(hz('G2'), 0.2 + 0.8 * k / 23, 0.5), b(22 + k / 24), gain=0.55)
# --- reverb (simple convolution with decaying noise)
ir_n = int(SR * 3.0); t = np.arange(ir_n) / SR
for ch in (0, 1):
    ir = rng.standard_normal(ir_n) * np.exp(-t / 0.9); ir[0] = 0; ir /= np.abs(ir).sum() / 6
    src = L if ch == 0 else R
    wet = np.fft.irfft(np.fft.rfft(src, N + ir_n) * np.fft.rfft(ir, N + ir_n))[:N]
    if ch == 0: Lw = src + 0.4 * wet
    else: Rw = src + 0.4 * wet
mix = np.stack([Lw, Rw], 1)
# fade with the video's burn-out at the end
tt = np.arange(N) / SR
mix *= np.clip((DUR - tt) / 1.2, 0, 1)[:, None]
mix = np.tanh(mix / np.abs(mix).max() * 2.6) * 0.89
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1])
