# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""RGB card art -> CMYK TIFF through an ICC profile (relative colorimetric, BPC), 300 ppi.

Neutral dark type (grease ink, small) is rebuilt as K only, blended over the ground by its coverage,
so 8-10 pt type never prints as a 4-colour build (print-and-merch.md: small type = 100K overprint).
Generic CMYK is a stand-in: swap in the printer's profile (FOGRA51 / GRACoL) before a real run.
  uv run make/to_cmyk.py in.png out.tif
"""
import sys
import numpy as np
from PIL import Image, ImageCms

prof = "/System/Library/ColorSync/Profiles/Generic CMYK Profile.icc"
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB")
t = ImageCms.buildTransform(ImageCms.createProfile("sRGB"), prof, "RGB", "CMYK",
                            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                            flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
cmyk = np.asarray(ImageCms.applyTransform(im, t)).astype(np.float32)
W = np.array([0.2126, 0.7152, 0.0722], np.float32)
rgb = np.asarray(im).astype(np.float32) / 255
L = rgb @ W
sat = rgb.max(2) - rgb.min(2)
# ground = the most common light colour
vals, counts = np.unique((rgb * 255).astype(np.uint8).reshape(-1, 3), axis=0, return_counts=True)
vl = (vals.astype(np.float32) / 255) @ W
bg = vals[vl > 0.6][counts[vl > 0.6].argmax()] if (vl > 0.6).any() else np.array([255, 255, 255], np.uint8)
bgL = float((bg.astype(np.float32) / 255) @ W)
gL = float((np.array([0x16, 0x18, 0x1B], np.float32) / 255) @ W)
a = np.clip((bgL - L) / (bgL - gL), 0, 1)
neutral = (sat < 0.10) & (a > 0.02)          # grease type and its anti-aliasing, not the blue
bg_cmyk = np.asarray(ImageCms.applyTransform(Image.new("RGB", (1, 1), tuple(int(x) for x in bg)), t)).astype(np.float32)[0, 0]
k_only = np.broadcast_to(bg_cmyk, cmyk.shape) * (1 - a[..., None])
k_only = k_only.copy(); k_only[..., 3] = np.maximum(k_only[..., 3], 255 * a)
cmyk = np.where(neutral[..., None], k_only, cmyk)
out = Image.fromarray(np.clip(cmyk, 0, 255).astype(np.uint8), "CMYK")
out.save(dst, dpi=(300, 300), compression="tiff_lzw", icc_profile=open(prof, "rb").read())
print("wrote", dst, out.mode, out.size, "K-only px:", int(neutral.sum()), "ground", bg)
