#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""device_shot: put a real rendered screenshot into a device photo (laptop, phone, monitor, CRT, billboard).

  uv run scripts/device_shot.py photo.jpg shot.png out.jpg --corners 1148,413,1576,433,1581,710,1157,730
  uv run scripts/device_shot.py photo.jpg shot.png out.jpg --auto            # find a blank, near-uniform screen
  uv run scripts/device_shot.py photo.jpg shot.png out.jpg --auto --radius 44 --glare 0.25 --vignette 0.2

The photo should show the device with a blank screen (a generated scene with a flat grey screen, or a real
photo). Corners are TL,TR,BR,BL in photo pixels. --auto finds the largest low-saturation mid-grey region and
takes its extreme points along the diagonals; check the printed corners on the --overlay before shipping.

The screenshot is cropped from the top to the screen's aspect (--fit crop-top, or stretch), warped with a
perspective transform, and lit by the photo itself: the blank screen's own brightness falloff multiplies the
image (so it sits in that room), plus a faint copy of the blank's local reflections. --glare adds a soft
diagonal highlight, --vignette darkens towards the screen edge, --radius rounds the corners (screenshot px).
The pixels inside the screen are a real render, so type and UI stay crisp; never paint a UI with a generator.
"""
import argparse
import json
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def coeffs(src, dst):
    """PIL perspective coefficients mapping output (dst) coords -> input (src) coords."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def _erode(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def _dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def _largest_component(m):
    """Largest 4-connected True region (BFS; run on a downscaled mask so it stays fast)."""
    h, w = m.shape
    lab = np.zeros((h, w), np.int32)
    best, best_n, cur = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        cur += 1
        n = 0
        q = deque([(y0, x0)])
        lab[y0, x0] = cur
        while q:
            y, x = q.popleft()
            n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    q.append((yy, xx))
        if n > best_n:
            best, best_n = cur, n
    return lab == best if best else np.zeros_like(m)


def find_screen(photo, work=480, sat_max=0.10, lo=60, hi=225):
    """Corners [TL, TR, BR, BL] of the largest near-uniform, low-saturation mid-grey region, or None."""
    im = photo.convert("RGB")
    k = min(1.0, work / max(im.size))
    small = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
    a = np.asarray(small, np.float32)
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / (mx + 1e-3)
    # near-uniform: low local contrast (a blank screen, not a grey textured wall)
    lum = Image.fromarray(a.mean(-1).astype(np.uint8))
    local = np.abs(np.asarray(lum, np.float32) - np.asarray(lum.filter(ImageFilter.BoxBlur(3)), np.float32))
    m = (sat < sat_max) & (mx > lo) & (mx < hi) & (local < 6)
    m = _dilate(_erode(m, 2), 2)
    blob = _largest_component(m)
    if blob.sum() < 0.01 * blob.size:
        return None
    # refine at full size: the coarse blob (grown a little) bounds the search; inside it keep pixels that are
    # grey and close to the blank's own brightness, so the corners land on the screen edge, not inset
    region = Image.fromarray((_dilate(blob, 3) * 255).astype(np.uint8)).resize(im.size, Image.NEAREST)
    f = np.asarray(im, np.float32)
    fmx, fmn = f.max(-1), f.min(-1)
    flum = f.mean(-1)
    med = float(np.median(a.mean(-1)[blob]))
    fine = (np.asarray(region) > 0) & ((fmx - fmn) / (fmx + 1e-3) < sat_max) & (np.abs(flum - med) < 28)
    ys, xs = np.nonzero(fine)
    if len(xs) < 4:
        ys, xs = np.nonzero(blob)
        xs, ys = xs / k, ys / k
    pts = np.stack([xs, ys], 1).astype(np.float64)
    s, d = pts[:, 0] + pts[:, 1], pts[:, 0] - pts[:, 1]
    q = [pts[np.argmin(s)], pts[np.argmax(d)], pts[np.argmax(s)], pts[np.argmin(d)]]
    return [(round(float(x), 1), round(float(y), 1)) for x, y in q]


def quad_aspect(q):
    tl, tr, br, bl = (np.array(p, float) for p in q)
    w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2
    h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2
    return w / max(h, 1e-6)


def fit_shot(shot, aspect, mode="crop-top"):
    if mode == "stretch":
        return shot
    h = min(shot.height, round(shot.width / aspect))
    w = min(shot.width, round(h * aspect))
    return shot.crop((0, 0, w, h))


def _blur(arr, r):
    """Gaussian blur of a float HxW array in 0-255 via PIL."""
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32)


def composite(photo, shot, corners=None, radius=0, glare=0.0, vignette=0.0, fit="crop-top", feather=0.6):
    """-> (result image, corners). corners None = auto-detect."""
    P = photo.convert("RGB")
    q = corners or find_screen(P)
    if not q:
        raise ValueError("no blank screen found: pass --corners TLx,TLy,TRx,TRy,BRx,BRy,BLx,BLy")
    S = fit_shot(shot.convert("RGB"), quad_aspect(q), fit)
    sw, sh = S.size
    c = coeffs([(0, 0), (sw, 0), (sw, sh), (0, sh)], q)
    warped = np.asarray(S.transform(P.size, Image.PERSPECTIVE, c, Image.BICUBIC), np.float32)
    base = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(base).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=int(radius), fill=255)
    if vignette:
        yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
        e = np.minimum.reduce([xx / sw, 1 - xx / sw, yy / sh, 1 - yy / sh]) * 2  # 0 at edge, 1 at centre
        vig = 1 - vignette * (1 - np.clip(e * 3, 0, 1)) ** 2
    else:
        vig = None
    mask = base.transform(P.size, Image.PERSPECTIVE, c, Image.BICUBIC).filter(ImageFilter.GaussianBlur(feather))
    mk = np.asarray(mask, np.float32)[..., None] / 255.0
    a = np.asarray(P, np.float32)
    # the blank screen's own light, normalised around its median, smoothed
    lum = a.mean(-1)
    inside = mk[..., 0] > 0.5
    med = float(np.median(lum[inside])) if inside.any() else 128.0
    shade = np.clip(lum / (med + 1e-3), 0.75, 1.18)
    shade = _blur(shade * 100, 6) / 100
    lit = warped * (0.12 + 0.88 * shade[..., None])
    refl = a - np.stack([_blur(a[..., i], 25) for i in range(3)], -1)
    lit = lit + 0.35 * refl
    if vig is not None:
        vmap = Image.fromarray((vig * 255).astype(np.uint8)).transform(P.size, Image.PERSPECTIVE, c, Image.BILINEAR)
        lit = lit * (np.asarray(vmap, np.float32)[..., None] / 255.0)
    if glare:
        g = Image.new("L", (sw, sh), 0)
        gy, gx = np.mgrid[0:sh, 0:sw].astype(np.float32)
        band = np.clip(1 - np.abs((gx / sw + gy / sh) - 0.55) / 0.5, 0, 1) ** 3  # soft diagonal sheen
        g = Image.fromarray((band * 255).astype(np.uint8)).transform(P.size, Image.PERSPECTIVE, c, Image.BILINEAR)
        lit = lit + glare * 255 * (np.asarray(g, np.float32)[..., None] / 255.0) * (1 - lit / 255.0)
    res = a * (1 - mk) + np.clip(lit, 0, 255) * mk
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)), q


def overlay(photo, q, path):
    im = photo.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    d.polygon([tuple(p) for p in q], outline=(255, 40, 40), width=max(2, im.width // 600))
    im.save(path, quality=90)
    return path


def parse_corners(s):
    v = [float(x) for x in s.replace(" ", "").split(",")]
    if len(v) != 8:
        raise argparse.ArgumentTypeError("--corners needs 8 numbers: TLx,TLy,TRx,TRy,BRx,BRy,BLx,BLy")
    return [(v[0], v[1]), (v[2], v[3]), (v[4], v[5]), (v[6], v[7])]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo")
    ap.add_argument("shot")
    ap.add_argument("out")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--corners", type=parse_corners, help="TLx,TLy,TRx,TRy,BRx,BRy,BLx,BLy in photo pixels")
    g.add_argument("--auto", action="store_true", help="detect a blank near-uniform screen")
    ap.add_argument("--radius", type=float, default=0, help="screen corner radius in screenshot px")
    ap.add_argument("--glare", type=float, default=0.0, help="diagonal sheen strength 0-1 (0.15-0.3 reads real)")
    ap.add_argument("--vignette", type=float, default=0.0, help="edge darkening 0-1")
    ap.add_argument("--fit", choices=["crop-top", "stretch"], default="crop-top")
    ap.add_argument("--overlay", help="also save the photo with the screen quad drawn (check --auto by eye)")
    a = ap.parse_args(argv)
    photo, shot = Image.open(a.photo), Image.open(a.shot)
    try:
        res, q = composite(photo, shot, a.corners, a.radius, a.glare, a.vignette, a.fit)
    except ValueError as e:
        print(f"device_shot: {e}", file=sys.stderr)
        return 2
    res.save(a.out, quality=92)
    if a.overlay:
        overlay(photo, q, a.overlay)
    print(json.dumps({"out": a.out, "corners": q, "auto": bool(a.auto)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
