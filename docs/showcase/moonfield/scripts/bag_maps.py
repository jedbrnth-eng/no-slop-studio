# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Bump map for the pouch film, in the same bleed-box space as the art (146 x 236 mm): heat-seal ridges on the
top and side seals and the round-bottom corners, the zipper track, and (front only) the one-way valve ring."""
import os, math
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
W, H, B = 146.0, 236.0, 3.0
PX = 2048
s = PX / W
h_px = round(H * s)
yy, xx = np.mgrid[0:h_px, 0:PX].astype(np.float32)
X = xx / s - B   # trim mm
Y = yy / s - B


def make(face):
    hgt = np.full(X.shape, 0.5, np.float32)
    ridges_h = 0.5 + 0.5 * np.sin(Y / 0.8 * 2 * math.pi)
    ridges_v = 0.5 + 0.5 * np.sin(X / 0.8 * 2 * math.pi)
    top = (Y < 12)
    side = (X < 8) | (X > 132)
    hgt = np.where(top, 0.45 + 0.12 * ridges_h, hgt)
    hgt = np.where(side & ~top, 0.45 + 0.12 * ridges_v, hgt)
    # round-bottom corner seals (r 30 mm arcs, 4 mm band)
    for cx in (30.0, 110.0):
        d = np.hypot(X - cx, Y - 200.0)
        band = (np.abs(d - 30) < 2.0) & (Y > 200) & (((X < 30) & (cx == 30)) | ((X > 110) & (cx == 110)))
        hgt = np.where(band, 0.45 + 0.12 * (0.5 + 0.5 * np.sin(d / 0.8 * 2 * math.pi)), hgt)
    # zipper: two tracks
    for y0, a in ((30.0, 0.32), (33.2, 0.18)):
        hgt += a * np.exp(-((Y - y0) / 1.1) ** 2) * ((X > 8) & (X < 132))
    if face == "front":
        cx, cy = 70.0, 50.0
        d = np.hypot(X - cx, Y - cy)
        hgt += 0.22 * np.exp(-((d - 9.0) / 0.7) ** 2)          # valve flange edge
        hgt += 0.12 * (d < 8.6) * (1 - d / 8.6)                 # slight dome
        for k in range(5):
            a = k / 5 * 2 * math.pi
            hx, hy = cx + 2.3 * math.cos(a), cy + 2.3 * math.sin(a)
            hgt -= 0.35 * np.exp(-((np.hypot(X - hx, Y - hy)) / 0.35) ** 2)
    Image.fromarray(np.clip(hgt * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT, f"{face}_bump.png"))
    # roughness: seals are glossier (heat-pressed), print area soft-touch matte
    rough = np.where(top | side, 0.28, 0.5).astype(np.float32)
    Image.fromarray((rough * 255).astype(np.uint8)).save(os.path.join(OUT, f"{face}_rough.png"))


for f in ("front", "back"):
    make(f)
print("bump maps written")
