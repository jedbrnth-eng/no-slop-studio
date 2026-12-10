# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Tote: per-ink renders -> 1-bit film positives (600 ppi TIFF, G4) + an RGBA composite (300 ppi) for mockups.

Ink order on press: ink 2 young-rice first (band + wordmark moon + label tag), ink 1 terrace-night on top (all line
work and type; it overprints ink 2 inside the band, so a registration slip reads as a riso-style shift, never a gap).
Films go to <job>/print/ (production files, checked with print_check.py --process screen); the composite goes to
out/ (what the mockup and the image gate see).
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MAKE = os.path.abspath(os.path.join(HERE, ".."))
JOB = os.path.abspath(os.path.join(MAKE, ".."))
PACK = os.path.join(MAKE, "pack")
INK = {"i1": ("ink1_terrace-night", (0x14, 0x1A, 0x0C)), "i2": ("ink2_young-rice", (0xBA, 0xDE, 0x09))}
os.makedirs(os.path.join(JOB, "print"), exist_ok=True)

cov = {}
for k, (name, rgb) in INK.items():
    a = np.asarray(Image.open(os.path.join(PACK, f"tote_{k}.png")).convert("RGB")).astype(np.float32) / 255
    ink = np.array(rgb, np.float32) / 255
    # coverage = projection of (white - pixel) onto (white - ink)
    c = np.clip(((1 - a) * (1 - ink)).sum(-1) / ((1 - ink) ** 2).sum(), 0, 1)
    cov[k] = (c >= 0.5).astype(np.float32)   # what the film will print: solids only (riso grain drops out)
    # bilevel film stored as 8-bit greyscale (0 = ink, 255 = clear); LZW keeps it small
    film = Image.fromarray(np.where(c >= 0.5, 0, 255).astype(np.uint8), "L")
    p = os.path.join(JOB, "print", f"tote_{name}_film.tif")
    film.save(p, compression="tiff_lzw", dpi=(600, 600))
    print(name, f"coverage {c.mean():.1%}", film.size, "->", p)

def half(x):  # 600 -> 300 ppi, box filter on coverage (not on premultiplied RGBA)
    h, w = x.shape[0] // 2 * 2, x.shape[1] // 2 * 2
    return x[:h, :w].reshape(h // 2, 2, w // 2, 2).mean((1, 3))
c1, c2 = half(cov["i1"]), half(cov["i2"])
alpha = np.clip(np.maximum(c1, c2), 0, 1)
col1, col2 = (np.array(INK[k][1], np.float32) / 255 for k in ("i1", "i2"))
rgb = c1[..., None] * col1 + (1 - c1[..., None]) * col2          # ink 1 on top of ink 2
rgb = np.where(alpha[..., None] > 0.004, rgb, 1.0)                # transparent pixels carry white, not black
comp = Image.fromarray((np.dstack([rgb, alpha[..., None]]) * 255).round().astype(np.uint8), "RGBA")
comp.save(os.path.join(JOB, "out", "tote_2spot.png"), dpi=(300, 300))
print("composite", comp.size, "300 ppi at 260 x 180 mm")
