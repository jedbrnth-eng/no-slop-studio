# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "soundfile"]
# ///
"""SOUR SOI sound bed: CC0 Freesound recordings only (see CREDITS.md), cut to the picture's cue times.

Music: josefpres "Disco funk loops 001 remix 1 long loop 120 bpm" (CC0). 120 BPM = the reel's grid (bar 2.0 s).
Arc: 0-4 s filtered (low-pass 900 Hz) and ~7 dB under the body; 4-5.5 s filtered; 5.5-6.0 s stop (silence
under the 'hold'); 6.0 s DROP = full band + the paper burst (loudest moment, 43% of runtime); 12.8-14 s filter
closes again so the end flows into frame 0. SFX onsets are measured (half local peak) and placed on the contact frame.
usage: uv run mix.py  -> audio/mix.wav (48 kHz stereo, pre-loudnorm)
"""
import subprocess, numpy as np, soundfile as sf, os
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "audio")
SR = 48000; DUR = 14.0; N = int(SR * DUR)

def load(name):
    p = os.path.join(A, name + ".wav")
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(A, name + ".mp3"), "-ar", str(SR), p], check=True)
    a, sr = sf.read(p, always_2d=True); assert sr == SR
    if a.shape[1] == 1: a = np.repeat(a, 2, axis=1)
    return a

def lowpass(name, hz):
    out = os.path.join(A, f"{name}_lp{hz}.wav")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(A, name + ".mp3"), "-ar", str(SR),
                        "-af", f"lowpass=f={hz}:p=2,lowpass=f={hz}:p=2", out], check=True)
    a, _ = sf.read(out, always_2d=True)
    return np.repeat(a, 2, axis=1) if a.shape[1] == 1 else a

def onset(a, start, win=0.25):
    """first sample after `start` where |x| crosses half the local peak (sound.md section 6)."""
    s0 = int(start * SR); seg = np.abs(a[s0:s0 + int(win * SR)].mean(axis=1))
    return s0 + int(np.argmax(seg >= 0.5 * seg.max()))

def clip(a, start_s, length, fade_in=0.004, fade_out=0.08, pre=0.012):
    """slice from (measured onset - pre) for `length` s with short fades. Returns (audio, offset of onset)."""
    o = onset(a, max(0.0, start_s - 0.1))
    s = max(0, o - int(pre * SR)); e = min(len(a), s + int(length * SR))
    x = a[s:e].copy(); fi = int(fade_in * SR); fo = int(fade_out * SR)
    x[:fi] *= np.linspace(0, 1, fi)[:, None]; x[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return x, (o - s)

def place(bus, x, onset_off, t, gain_db):
    s = int(t * SR) - onset_off; g = 10 ** (gain_db / 20)
    a0 = max(0, s); b0 = min(N, s + len(x))
    if b0 > a0: bus[a0:b0] += x[a0 - s:b0 - s] * g

def ramp(t, pts):
    """piecewise-linear envelope over sample times from [(time, value), ...]"""
    tt = [p[0] for p in pts]; vv = [p[1] for p in pts]
    return np.interp(t, tt, vv)

t = np.arange(N) / SR
music = load("572781")[:N]
music_lp = lowpass("572781", 900)[:N]
# blend: 1 = full band, 0 = low-passed
full = ramp(t, [(0, 0), (5.98, 0), (6.0, 1), (13.0, 1), (13.9, 0), (14, 0)])
level_db = ramp(t, [(0, -7), (3.9, -6), (4.0, -8), (5.45, -9), (5.5, -60), (5.98, -60), (6.0, 0), (13.0, 0), (14, -7)])
g = 10 ** (level_db / 20)
mus = (music * full[:, None] + music_lp * (1 - full[:, None])) * g[:, None]

sfx = np.zeros((N, 2))
paper = load("244100"); rip = load("349702"); snap = load("140461")
# tugs on beats 1.0 / 2.0 / 3.0: three different takes, rising level (one material: paper)
for (src_t, tt, gdb) in ((5.7, 1.0, -6), (9.1, 2.0, -4), (16.75, 3.0, -2)):
    x, o = clip(paper, src_t, 0.38); place(sfx, x, o, tt, gdb)
x, o = clip(paper, 27.5, 0.85, fade_out=0.25); place(sfx, x, o, 4.0, -5)     # the crack starts to open
x, o = clip(snap, 0.0, 0.36, fade_out=0.06); place(sfx, x, o, 5.0, -4)       # snaps shut (sticky)
x, o = clip(rip, 0.4, 1.15, fade_out=0.35); place(sfx, x, o, 6.0, 0)         # DROP: the pod tears open
x, o = clip(paper, 42.95, 0.22, fade_out=0.1); place(sfx, x, o, 13.86, -9)   # halves meet again (loop)
# v2: the three paper wipes (8.0 / 11.5 / 13.0) each get a short paper slide, peaking as the sheet covers the frame
for (src_t, tt, gdb) in ((9.1, 7.38, -8), (5.7, 10.88, -8), (16.75, 12.88, -10)):
    x, o = clip(paper, src_t, 0.34, fade_in=0.03, fade_out=0.12); place(sfx, x, o, tt, gdb)
# normalise SFX peak to the music's body so the burst is the loudest event
mpk = np.abs(mus[int(6 * SR):int(12 * SR)]).max()
sfx *= (mpk * 1.25) / max(1e-9, np.abs(sfx).max())
mix = mus + sfx
# no click on sample 0 / at the loop seam: 3 ms ramps
r = int(0.003 * SR); mix[:r] *= np.linspace(0.2, 1, r)[:, None]; mix[-r:] *= np.linspace(1, 0.2, r)[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.89)
sf.write(os.path.join(A, "mix.wav"), mix.astype(np.float32), SR)
print("wrote audio/mix.wav", mix.shape, "peak", round(float(np.abs(mix).max()), 3))
