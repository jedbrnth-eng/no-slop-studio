# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "soundfile"]
# ///
"""SOUR SOI sound bed v5 (early burst), cut to the music's measured beat grid (same --ev as build_scene.py).

Public cut (default, `--music cc0`): josefpres "Disco funk loops 001 remix 1 long loop 120 bpm" (Freesound 572781,
CC0). `music.py analyze` puts its downbeats at 1.997 + 2.0k s and the louder bar of each 2-bar pair on the odd
bars, so the loop plays from 0 and the hit lands on its downbeat at 2.0 s. Arc: hook bar low-passed (900 Hz) and
rising -9 -> -5 dB; a half-beat stop (1.75-2.0 s) under the squeeze; 2.0 s HIT = full band + the paper rip (the
loudest moment); filter closes from the seam wipe so the end flows into frame 0.
Owner draft (`--music <audio> --start <s>`): a song section with its own build; the SFX bed sits under it. The song
is unlicensed, so that export is a DRAFT (music.py mark) and never goes in the repo.
SFX (all CC0 Freesound, see CREDITS.md): onsets measured (half local peak) and placed on the contact frame.
usage: uv run mix.py [--ev '{json}'] [--music cc0|<file> --start <s>] [--out audio/mix.wav] [--sfx-only]
"""
import subprocess, numpy as np, soundfile as sf, os
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "audio")
SR = 48000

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

import json, sys
argv = sys.argv[1:]
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
EV = dict(beat=0.5, burst=2.0, A=4.0, B=6.0, C=10.0, H=12.0, D=13.0, end=14.0)
EV.update(json.loads(arg("--ev", "{}")))
DUR = EV["end"]; N = int(round(SR * DUR)); TB = EV["burst"]; BEAT = EV["beat"]
MUSIC = arg("--music", "cc0"); OUT = arg("--out", os.path.join(A, "mix.wav"))
t = np.arange(N) / SR

def song_section(path, start):
    wav = os.path.join(A, "song_section.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", path, "-t", f"{DUR + 0.05:.3f}",
                    "-ar", str(SR), "-ac", "2", wav], check=True)
    a, _ = sf.read(wav, always_2d=True); a = a[:N]
    if len(a) < N: a = np.vstack([a, np.zeros((N - len(a), 2))])
    return a

if MUSIC == "cc0":
    music = load("572781")[:N]
    music_lp = lowpass("572781", 900)[:N]
    full = ramp(t, [(0, 0), (TB - 0.02, 0), (TB, 1), (EV["D"], 1), (DUR - 0.1, 0), (DUR, 0)])
    level_db = ramp(t, [(0, -9), (TB - 0.27, -5), (TB - 0.25, -60), (TB - 0.02, -60), (TB, 0), (EV["D"], 0), (DUR, -7)])
    g = 10 ** (level_db / 20)
    mus = (music * full[:, None] + music_lp * (1 - full[:, None])) * g[:, None]
    sfx_rel = 1.25
else:
    mus = song_section(MUSIC, float(arg("--start", "0")))
    r_ = int(0.004 * SR); mus[:r_] *= np.linspace(0, 1, r_)[:, None]
    fo = int(0.25 * SR); mus[-fo:] *= np.linspace(1, 0.3, fo)[:, None]
    sfx_rel = 0.55            # the song carries the edit; paper sits under it

sfx = np.zeros((N, 2))
paper = load("244100"); rip = load("349702"); snap = load("140461")
NB = max(1, int(round(TB / BEAT)))
takes = ((5.7, -8), (9.1, -6), (16.75, -4), (5.7, -3), (9.1, -2))
for k in range(NB - 1):        # a paper tug on every beat of the hook, rising
    src_t, gdb = takes[min(k, len(takes) - 1)]
    x, o = clip(paper, src_t, min(0.38, BEAT * 0.85)); place(sfx, x, o, max(0.0, k * BEAT), gdb)
x, o = clip(paper, 27.5, BEAT * 0.85, fade_out=0.15); place(sfx, x, o, TB - BEAT, -4)   # the crack opens
x, o = clip(snap, 0.0, 0.10, fade_out=0.04); place(sfx, x, o, TB - 0.10, -6)           # squeeze
x, o = clip(rip, 0.4, 1.15, fade_out=0.35); place(sfx, x, o, TB, 0)                    # HIT: the pod tears open
for (src_t, tt, gdb) in ((5.7, EV["B"] - 0.12, -8), (16.75, EV["C"] - 0.12, -9), (9.1, EV["D"] + 0.05, -10)):
    x, o = clip(paper, src_t, 0.34, fade_in=0.03, fade_out=0.12); place(sfx, x, o, tt, gdb)   # 2 wipe slides + the pull-back
x, o = clip(paper, 42.95, 0.22, fade_out=0.1); place(sfx, x, o, DUR - 0.10, -9)        # halves meet (loop)
if "--sfx-only" in argv:
    mus = mus * 0.0
    mpk = 0.5
else:
    mpk = np.abs(mus[int(TB * SR):int(min(DUR, TB + 6) * SR)]).max()
sfx *= (mpk * sfx_rel) / max(1e-9, np.abs(sfx).max())
mix = mus + sfx
r = int(0.003 * SR); mix[:r] *= np.linspace(0.2, 1, r)[:, None]; mix[-r:] *= np.linspace(1, 0.2, r)[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.89)
sf.write(OUT, mix.astype(np.float32), SR)
print("wrote", OUT, mix.shape, "peak", round(float(np.abs(mix).max()), 3))
