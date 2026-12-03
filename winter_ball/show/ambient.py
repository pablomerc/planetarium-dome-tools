"""Generate a quiet, slowly evolving ambient pad for the dome show (no samples, no licences).
usage: ambient.py DURATION_S OUT.wav [--seed N]
Chords drift every ~20 s; soft sine/triangle partials with slow vibrato, filtered-noise 'air',
a long synthetic reverb, gentle fades at both ends so the loop point is silent.
"""
import sys, numpy as np, wave
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100
dur = float(sys.argv[1]); out = sys.argv[2]
rng = np.random.default_rng(int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 7)
N = int(dur * SR); t = np.arange(N) / SR

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
# D dorian-ish progression of open voicings (MIDI), each held ~20 s with 8 s crossfades
CH = [[38, 50, 57, 62, 69], [41, 53, 60, 64, 72], [43, 55, 62, 67, 71], [36, 48, 55, 64, 67],
      [38, 50, 57, 64, 69], [34, 46, 53, 62, 65], [36, 48, 55, 62, 67], [41, 53, 57, 64, 72]]
SEG, XF = 20.0, 8.0
L = np.zeros(N); R = np.zeros(N)
nseg = int(np.ceil(dur / SEG)) + 1
for k in range(nseg):
    t0 = k * SEG - XF / 2
    a = np.clip((t - t0) / XF, 0, 1); b = np.clip((t0 + SEG + XF - t) / XF, 0, 1)
    env = np.sin(np.pi / 2 * a) ** 2 * np.sin(np.pi / 2 * b) ** 2
    idx = np.nonzero(env > 0)[0]
    if len(idx) == 0: continue
    tt = t[idx]
    for j, m in enumerate(CH[k % len(CH)]):
        f = hz(m); amp = 0.16 / (1 + 0.35 * j) * (0.6 if m < 45 else 1.0)
        vib = 1 + 0.0025 * np.sin(2 * np.pi * (0.07 + 0.03 * rng.random()) * tt + rng.random() * 6)
        ph = 2 * np.pi * f * np.cumsum(vib) / SR + rng.random() * 6
        tone = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
        trem = 0.75 + 0.25 * np.sin(2 * np.pi * (0.05 + 0.04 * rng.random()) * tt + rng.random() * 6)
        pan = 0.5 + 0.35 * np.sin(j * 1.7 + k)
        s = amp * env[idx] * trem * tone
        L[idx] += s * np.sqrt(1 - pan); R[idx] += s * np.sqrt(pan)
# airy filtered noise, slowly breathing
sos = butter(2, [300, 2500], btype='band', fs=SR, output='sos')
for ch in (L, R):
    n = sosfilt(sos, rng.standard_normal(N)) * 0.012
    ch += n * (0.6 + 0.4 * np.sin(2 * np.pi * t / 37.0 + rng.random() * 6))
# long reverb (exponentially decaying stereo noise IR, 6 s)
ir_t = np.arange(int(6 * SR)) / SR
for i, ch in enumerate((L, R)):
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 1.6); ir = sosfilt(butter(1, 3000, fs=SR, output='sos'), ir)
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(ch, ir)[:N]
    ch[:] = 0.45 * ch + 0.55 * wet
# gentle low-pass for warmth, fades, normalise to -3 dBFS peak (playback level is set at the venue)
lp = butter(2, 5000, fs=SR, output='sos')
L = sosfilt(lp, L); R = sosfilt(lp, R)
fade = np.minimum(1, np.minimum(t / 6.0, (dur - t) / 6.0))
L *= fade; R *= fade
pk = max(np.abs(L).max(), np.abs(R).max()); g = 10 ** (-3 / 20) / pk
x = (np.stack([L, R], 1) * g * 32767).astype(np.int16)
w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close()
print("wrote", out, f"{dur:.1f} s")
