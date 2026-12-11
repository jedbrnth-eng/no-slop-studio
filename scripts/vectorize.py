#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""Raster sketch or generated logo draft -> clean starting SVG (one path per colour layer).

  uv run scripts/vectorize.py sketch.jpg --out mark.svg                 # 1 colour, Otsu threshold
  uv run scripts/vectorize.py draft.png --colors 3 --smooth --out mark.svg
  uv run scripts/vectorize.py draft.png --palette "#1f3a8a,#b5302a" --out mark.svg
  uv run --with vtracer scripts/vectorize.py sketch.png --engine vtracer --out mark.svg
  For the full sketch -> redrawn mark loop (extrema nodes, 0/90 handles, overshoot) use scripts/logo_lab.py.

IMPORTANT: an AI-drafted or traced logo is a starting vector, not a logo. A designer must redraw or refine
it on a construction grid (unit strokes, real optical corrections, clean node placement) before it ships.
Tracing copies the generator's wobble, uneven curves and accidental resemblance to other marks.

Pipeline:
  1. load; alpha is used as the mask when the image has transparency
  2. 1 colour: Otsu threshold on luminance (ink = the side that is not the border colour)
     k colours: k-means in RGB (deterministic), or snap to --palette; border-dominant cluster = background
  3. clean: 3x3 majority filter on the label map, then specks and holes under --turdsize px are dropped
  4. trace: potrace if installed (--engine auto), vtracer with --engine vtracer (MIT, pip), else built-in marching
     squares on a lightly blurred mask
     (sub-pixel edges), Ramer-Douglas-Peucker simplification (--epsilon px), corner recovery, and with
     --smooth a Catmull-Rom to cubic Bezier pass that keeps corners sharp (--corner-angle)
  5. layers are stacked (each lower layer also covers the area of the layers above it) so no hairline
     gaps show between colours; fill-rule evenodd handles counters
Reports layer colours, node counts and a polygon fidelity score (IoU of the traced shapes vs the mask).
"""
import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colorlib import hex_to_rgb, rgb_to_hex  # noqa: E402

# ---------------------------------------------------------------- segmentation


def otsu(values):
    hist, _ = np.histogram(values, bins=256, range=(0, 1))
    hist = hist.astype(np.float64)
    w = np.cumsum(hist)
    m = np.cumsum(hist * np.arange(256))
    total, mt = w[-1], m[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mt * w - m * total) ** 2 / (w * (total - w))
    between[~np.isfinite(between)] = 0
    return (int(np.argmax(between)) + 0.5) / 256


def border_pixels(arr):
    return np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])


def kmeans(pixels, k, iters=25, seed=3):
    rng = np.random.default_rng(seed)
    centers = [pixels[rng.integers(len(pixels))]]
    for _ in range(1, k):  # k-means++ seeding
        d = np.min([((pixels - c) ** 2).sum(1) for c in centers], axis=0)
        centers.append(pixels[rng.choice(len(pixels), p=d / d.sum()) if d.sum() > 0 else rng.integers(len(pixels))])
    centers = np.array(centers, np.float32)
    for _ in range(iters):
        lab = np.argmin(((pixels[:, None, :] - centers[None]) ** 2).sum(-1), axis=1)
        new = np.array([pixels[lab == i].mean(0) if (lab == i).any() else centers[i] for i in range(k)], np.float32)
        if np.abs(new - centers).max() < 0.5:
            centers = new
            break
        centers = new
    return centers


def majority3(labels, n):
    """3x3 mode filter: removes one-pixel anti-alias rings between colours."""
    h, w = labels.shape
    p = np.pad(labels, 1, mode="edge")
    votes = np.zeros((n, h, w), np.uint8)
    for dy in range(3):
        for dx in range(3):
            win = p[dy:dy + h, dx:dx + w]
            for i in range(n):
                votes[i] += win == i
    return np.argmax(votes, axis=0)


def segment(img, colors, palette=None, alpha_mask=None):
    """Return (layers, bg_hex): layers = [(hex, bool mask)], biggest first, background removed."""
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    if colors == 1 and not palette:
        if alpha_mask is not None:
            ink = alpha_mask
        else:
            L = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]) / 255
            t = otsu(L.ravel())
            dark = L < t
            ink = dark if np.median(border_pixels(L)) >= t else ~dark
        col = np.median(rgb[ink], axis=0) if ink.any() else np.array([0, 0, 0])
        bgcol = np.median(rgb[~ink], axis=0) if (~ink).any() else np.array([255, 255, 255])
        return [(rgb_to_hex(col), ink)], rgb_to_hex(bgcol)
    if palette:
        centers = np.array([hex_to_rgb(h) for h in palette], np.float32)
        if alpha_mask is None:  # the background needs its own cluster
            bg = np.median(border_pixels(rgb), axis=0)
            if min(((centers - bg) ** 2).sum(1)) > 400:
                centers = np.vstack([centers, bg[None]])
    else:
        sample = rgb[alpha_mask] if alpha_mask is not None else rgb.reshape(-1, 3)
        rng = np.random.default_rng(1)
        if len(sample) > 40000:
            sample = sample[rng.choice(len(sample), 40000, replace=False)]
        centers = kmeans(sample, colors + (0 if alpha_mask is not None else 1))
    flat = rgb.reshape(-1, 3)
    labels = np.empty(len(flat), np.int32)
    for i in range(0, len(flat), 262144):
        chunk = flat[i:i + 262144]
        labels[i:i + 262144] = np.argmin(((chunk[:, None, :] - centers[None]) ** 2).sum(-1), axis=1)
    labels = labels.reshape(rgb.shape[:2])
    n = len(centers)
    if alpha_mask is not None:
        labels = np.where(alpha_mask, labels, n)
        n += 1
        bg_label = n - 1
    else:
        bl = border_pixels(labels)
        bg_label = int(np.bincount(bl, minlength=n).argmax())
    labels = majority3(labels, n)
    layers = []
    for i in range(len(centers)):
        if i == bg_label:
            continue
        m = labels == i
        if m.sum() == 0:
            continue
        layers.append((rgb_to_hex(rgb[m].mean(0)) if not palette else rgb_to_hex(centers[i]), m))
    layers.sort(key=lambda x: -x[1].sum())
    bg_hex = "#ffffff" if alpha_mask is not None else rgb_to_hex(centers[bg_label])
    return layers, bg_hex


# ---------------------------------------------------------------- marching squares


def blur_field(mask, passes=2):
    f = mask.astype(np.float32)
    k = np.array([1, 2, 1], np.float32) / 4
    for _ in range(passes):
        p = np.pad(f, 1, mode="edge")
        f = p[:, :-2] * k[0] + p[:, 1:-1] * k[1] + p[:, 2:] * k[2]
        p = np.pad(f, ((1, 1), (0, 0)), mode="edge")
        f = p[:-2] * k[0] + p[1:-1] * k[1] + p[2:] * k[2]
    return f


def contours(field, level=0.5):
    """Closed iso-contours of `field` at `level` (marching squares with linear interpolation).

    Each loop is a list of (x, y) in pixel-centre coordinates, oriented with the inside on the left."""
    f = np.pad(field, 1, mode="constant", constant_values=0.0)
    h, w = f.shape
    tl, tr, br, bl = f[:-1, :-1], f[:-1, 1:], f[1:, 1:], f[1:, :-1]
    case = ((tl > level) * 8 + (tr > level) * 4 + (br > level) * 2 + (bl > level) * 1).astype(np.uint8)
    ys, xs = np.nonzero((case > 0) & (case < 15))
    # edge ids: top=(y,x,'h'), bottom=(y+1,x,'h'), left=(y,x,'v'), right=(y,x+1,'v')
    # segments go from edge a to edge b with the inside on the left (y axis points down)
    table = {1: [("L", "B")], 2: [("B", "R")], 3: [("L", "R")], 4: [("R", "T")], 6: [("B", "T")],
             7: [("L", "T")], 8: [("T", "L")], 9: [("T", "B")], 11: [("T", "R")], 12: [("R", "L")],
             13: [("R", "B")], 14: [("B", "L")]}
    nxt = {}
    pos = {}

    def edge_key(y, x, e):
        return {"T": (y, x, 0), "B": (y + 1, x, 0), "L": (y, x, 1), "R": (y, x + 1, 1)}[e]

    def edge_point(key):
        y, x, vert = key
        if vert == 0:  # horizontal edge between (y,x) and (y,x+1)
            a, b = f[y, x], f[y, x + 1]
            t = (level - a) / (b - a) if b != a else 0.5
            return (x + t - 1, y - 1)
        a, b = f[y, x], f[y + 1, x]
        t = (level - a) / (b - a) if b != a else 0.5
        return (x - 1, y + t - 1)

    for y, x in zip(ys.tolist(), xs.tolist()):
        c = int(case[y, x])
        if c in (5, 10):  # saddle: decide by the centre value
            centre = (tl[y, x] + tr[y, x] + br[y, x] + bl[y, x]) / 4 > level
            if c == 5:
                segs = [("L", "T"), ("R", "B")] if centre else [("R", "T"), ("L", "B")]
            else:
                segs = [("T", "R"), ("B", "L")] if centre else [("T", "L"), ("B", "R")]
        else:
            segs = table[c]
        for a, b in segs:
            ka, kb = edge_key(y, x, a), edge_key(y, x, b)
            nxt[ka] = kb
    loops = []
    seen = set()
    for start in list(nxt):
        if start in seen:
            continue
        loop = []
        k = start
        while k not in seen and k in nxt:
            seen.add(k)
            if k not in pos:
                pos[k] = edge_point(k)
            loop.append(pos[k])
            k = nxt[k]
        if len(loop) >= 3:
            loops.append(loop)
    return loops


def area(poly):
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2


# ---------------------------------------------------------------- simplification and smoothing


def rdp(points, eps):
    """Ramer-Douglas-Peucker on an open polyline (iterative)."""
    if len(points) < 3:
        return points
    pts = np.asarray(points, np.float64)
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        seg = pts[i + 1:j]
        ab = b - a
        n = math.hypot(*ab)
        if n < 1e-9:
            d = np.hypot(*(seg - a).T)
        else:
            d = np.abs(ab[0] * (seg[:, 1] - a[1]) - ab[1] * (seg[:, 0] - a[0])) / n
        k = int(np.argmax(d))
        if d[k] > eps:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return [tuple(p) for p in pts[keep]]


def presmooth(loop, radius=5, k=8, corner_deg=50.0):
    """Gaussian-smooth a dense closed contour along its length, leaving sharp corners alone.
    Removes stair-step and JPEG noise so the curve fit downstream sees the intended shape."""
    pts = np.asarray(loop, np.float64)
    n = len(pts)
    if n < 4 * k:
        return loop
    a = np.roll(pts, k, 0) - pts
    b = np.roll(pts, -k, 0) - pts
    cosang = (a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-9)
    corner = np.degrees(np.arccos(np.clip(cosang, -1, 1))) < 180 - corner_deg
    w = np.exp(-0.5 * (np.arange(-radius, radius + 1) / (radius / 2)) ** 2)
    w /= w.sum()
    sm = np.zeros_like(pts)
    for off, wt in zip(range(-radius, radius + 1), w):
        sm += np.roll(pts, off, 0) * wt
    near_corner = np.zeros(n, bool)
    for off in range(-radius, radius + 1):
        near_corner |= np.roll(corner, off)
    out = np.where(near_corner[:, None], pts, sm)
    return [tuple(p) for p in out]


def simplify_loop(loop, eps):
    if len(loop) < 8:
        return loop
    pts = np.asarray(loop)
    i0 = 0
    i1 = int(np.argmax(((pts - pts[0]) ** 2).sum(1)))
    a = rdp(loop[i0:i1 + 1], eps)
    b = rdp(loop[i1:] + [loop[0]], eps)
    out = a[:-1] + b[:-1]
    return out if len(out) >= 3 else loop


def turn(p0, p1, p2):
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    b = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    return abs((math.degrees(b - a) + 180) % 360 - 180)


def recover_corners(poly, eps):
    """A sharp corner traced through a blur comes out bevelled (two ~45 deg turns joined by a short edge).
    Replace such pairs with the intersection of the neighbouring edges."""
    changed = True
    while changed and len(poly) > 4:
        changed = False
        n = len(poly)
        for i in range(n):
            p0, p1, p2, p3 = poly[i - 1], poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
            if math.dist(p1, p2) > 3.5 * eps:
                continue
            t1, t2 = turn(p0, p1, p2), turn(p1, p2, p3)
            if t1 < 20 or t2 < 20 or t1 + t2 < 60 or t1 + t2 > 150:
                continue
            x = intersect(p0, p1, p2, p3)
            if x is None or math.dist(x, p1) > 4 * eps:
                continue
            j = (i + 1) % n
            poly = [p for k, p in enumerate(poly) if k not in (i, j)]
            poly.insert(i if j > i else i - 1, x)
            changed = True
            break
    return poly


def intersect(a, b, c, d):
    x1, y1 = a
    x2, y2 = b
    x3, y3 = c
    x4, y4 = d
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-9:
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))


def fmt(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def poly_path(poly, scale):
    pts = [(x * scale, y * scale) for x, y in poly]
    return "M" + " L".join(f"{fmt(x)} {fmt(y)}" for x, y in pts) + " Z"


def smooth_path(poly, scale, corner_angle, long_len):
    """Vertices -> cubic Beziers. Corners (turn >= corner_angle) stay sharp; segments longer than long_len stay
    straight lines and the curves next to them leave along the line (no bowed straight edges); everything
    else gets Catmull-Rom tangents (handle = 1/3 of the segment)."""
    n = len(poly)
    pts = [(x * scale, y * scale) for x, y in poly]
    long_len *= scale
    corner = [turn(pts[i - 1], pts[i], pts[(i + 1) % n]) >= corner_angle for i in range(n)]
    is_long = [math.dist(pts[i], pts[(i + 1) % n]) > long_len for i in range(n)]

    def unit(a, b):
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        return tx / ln, ty / ln

    def bessel(a, b, c):
        """Tangent at b weighted by the uneven spacing of its neighbours (kills lumps on arcs)."""
        d1, d2 = math.dist(a, b) or 1e-9, math.dist(b, c) or 1e-9
        tx = ((b[0] - a[0]) / d1 * d2 + (c[0] - b[0]) / d2 * d1) / (d1 + d2)
        ty = ((b[1] - a[1]) / d1 * d2 + (c[1] - b[1]) / d2 * d1) / (d1 + d2)
        ln = math.hypot(tx, ty) or 1.0
        return tx / ln, ty / ln

    out = [f"M{fmt(pts[0][0])} {fmt(pts[0][1])}"]
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if is_long[i] or (corner[i] and corner[(i + 1) % n]):
            out.append(f"L{fmt(p2[0])} {fmt(p2[1])}")
            continue
        h = math.dist(p1, p2) / 3
        if corner[i]:
            t1 = unit(p1, p2)
        elif is_long[i - 1]:
            t1 = unit(p0, p1)
        else:
            t1 = bessel(p0, p1, p2)
        if corner[(i + 1) % n]:
            t2 = unit(p1, p2)
        elif is_long[(i + 1) % n]:
            t2 = unit(p2, p3)
        else:
            t2 = bessel(p1, p2, p3)
        c1 = (p1[0] + t1[0] * h, p1[1] + t1[1] * h)
        c2 = (p2[0] - t2[0] * h, p2[1] - t2[1] * h)
        out.append(f"C{fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(p2[0])} {fmt(p2[1])}")
    return " ".join(out) + " Z"


def rasterize(polys, size):
    """Even-odd fill of polygons, for the fidelity score."""
    acc = np.zeros((size[1], size[0]), bool)
    for poly in polys:
        im = Image.new("1", size, 0)
        ImageDraw.Draw(im).polygon([(x + 0.5, y + 0.5) for x, y in poly], fill=1)
        acc ^= np.asarray(im, bool)
    return acc


# ---------------------------------------------------------------- engines


def trace_builtin(mask, turd, eps, smooth, corner_angle, scale):
    loops = contours(blur_field(mask))
    kept = []
    for lp in loops:
        if abs(area(lp)) < turd:
            continue
        s = simplify_loop(presmooth(lp) if smooth else lp, eps)
        s = recover_corners(s, eps) if len(s) > 4 else s
        if len(s) >= 3:
            kept.append(s)
    long_len = max(12.0, 0.025 * max(mask.shape))
    d = " ".join(smooth_path(p, scale, corner_angle, long_len) if smooth else poly_path(p, scale) for p in kept)
    nodes = sum(len(p) for p in kept)
    return d, nodes, kept


def trace_potrace(mask, turd, scale, alphamax, opttol):
    h, w = mask.shape
    with tempfile.TemporaryDirectory() as td:
        pbm, svg = os.path.join(td, "in.pbm"), os.path.join(td, "out.svg")
        Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).convert("1").save(pbm)
        subprocess.run(["potrace", pbm, "-s", "-o", svg, "-t", str(int(turd)), "-a", str(alphamax),
                        "-O", str(opttol), "--flat"], check=True, capture_output=True, timeout=120)
        text = open(svg).read()
    g = re.search(r'<g transform="([^"]+)"', text)
    ds = re.findall(r'\sd="([^"]+)"', text)
    nodes = sum(len(re.findall(r"[MLCmlcz]", x)) for x in ds)
    # potrace writes points in units of 0.1 px with a flipped y axis; wrap that transform in our scale
    transform = f"scale({fmt(scale)}) {g.group(1)}" if g else f"scale({fmt(scale)})"
    return " ".join(ds), nodes, transform


def trace_vtracer(mask, turd, scale):
    """vtracer (MIT, Rust; pip install vtracer) in binary spline mode. Better corners than the built-in tracer and
    licence-friendlier than potrace (GPL). Returns (path data, node count, transform)."""
    import io
    import vtracer
    buf = io.BytesIO()
    Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).convert("RGB").save(buf, "PNG")
    opts = dict(mode="spline", filter_speckle=max(1, min(128, int(math.sqrt(turd)))), corner_threshold=60,
                length_threshold=4.0, splice_threshold=45, path_precision=2)
    if hasattr(vtracer, "Config"):
        svg = vtracer.Config(clustering="binary", **opts).convert_bytes(buf.getvalue())
    else:  # vtracer 0.6 API
        svg = vtracer.convert_raw_image_to_svg(buf.getvalue(), img_format="png", colormode="binary", **opts)
    parts = []
    for m in re.finditer(r"<path\b[^>]*>", svg):
        tag = m.group(0)
        d = re.search(r'\sd="([^"]+)"', tag)
        if not d:
            continue
        t = re.search(r'transform="translate\(([-\d.]+)[ ,]+([-\d.]+)\)"', tag)
        parts.append((d.group(1), float(t.group(1)) if t else 0.0, float(t.group(2)) if t else 0.0))
    nodes = sum(len(re.findall(r"[MLCSQTAHVmlcsqtahv]", d)) for d, _, _ in parts)
    return parts, nodes


# ---------------------------------------------------------------- main


def vectorize(path, out, colors=1, palette=None, turdsize=None, epsilon=0.8, smooth=False, corner_angle=40.0,
              engine="auto", keep_bg=False, work=1024, alphamax=1.0, opttol=0.2):
    img = Image.open(path)
    has_alpha = img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA")
    W0, H0 = img.size
    k = max(1.0, work / max(W0, H0)) if max(W0, H0) < work else 1.0
    if k > 1:
        img = img.resize((round(W0 * k), round(H0 * k)), Image.LANCZOS)
    a = np.asarray(img)[..., 3]
    alpha_mask = (a > 127) if has_alpha and a.min() < 250 else None
    if alpha_mask is None:
        img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
    layers, bg_hex = segment(img, colors, palette, alpha_mask)
    W, H = img.size
    turd = turdsize if turdsize is not None else max(4.0, W * H * 0.0002)
    use_potrace = engine == "potrace" or (engine == "auto" and shutil.which("potrace"))
    if engine == "potrace" and not shutil.which("potrace"):
        raise SystemExit("vectorize: --engine potrace but potrace is not installed (brew/apt install potrace)")
    use_vtracer = engine == "vtracer"
    if use_vtracer:
        try:
            import vtracer  # noqa: F401
        except ImportError:
            raise SystemExit("vectorize: --engine vtracer needs `pip install vtracer` (MIT)")
        use_potrace = False
    scale = 1.0 / k
    parts, report, fid = [], [], []
    # stacking: layer i covers itself plus every layer drawn above it (smaller layers go on top)
    for i, (hx, m) in enumerate(layers):
        stacked = m.copy()
        for _, m2 in layers[i + 1:]:
            stacked |= m2
        if use_vtracer:
            vparts, nodes = trace_vtracer(stacked, turd, scale)
            for j, (d, tx, ty) in enumerate(vparts):
                parts.append(f'  <path id="layer-{i + 1}-{j + 1}" fill="{hx}" '
                             f'transform="scale({fmt(scale)}) translate({fmt(tx)} {fmt(ty)})" d="{d}"/>')
        elif use_potrace:
            d, nodes, transform = trace_potrace(stacked, turd, scale, alphamax, opttol)
            parts.append(f'  <g transform="{transform}"><path id="layer-{i + 1}" fill="{hx}" d="{d}"/></g>')
        else:
            d, nodes, polys = trace_builtin(stacked, turd, epsilon, smooth, corner_angle, scale)
            parts.append(f'  <path id="layer-{i + 1}" fill="{hx}" fill-rule="evenodd" d="{d}"/>')
            r = rasterize(polys, (W, H))
            inter, union = (r & stacked).sum(), (r | stacked).sum()
            fid.append(inter / union if union else 1.0)
        report.append((hx, nodes, int(m.sum())))
    vb_w, vb_h = fmt(W * scale), fmt(H * scale)
    bg = f'  <rect width="100%" height="100%" fill="{bg_hex}"/>\n' if keep_bg else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb_w} {vb_h}" width="{vb_w}" height="{vb_h}">\n'
           f"  <!-- traced by no-slop-studio vectorize.py: a starting vector; redraw on a grid before use -->\n"
           f"{bg}" + "\n".join(parts) + "\n</svg>\n")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w").write(svg)
    return {"engine": "vtracer" if use_vtracer else ("potrace" if use_potrace else "builtin"), "layers": report,
            "bg": bg_hex,
            "fidelity": fid, "bytes": len(svg), "work_size": (W, H)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--out", required=True, help="output .svg")
    ap.add_argument("--colors", type=int, default=1, help="ink colours to keep (background excluded). Default 1")
    ap.add_argument("--palette", help="comma-separated hexes to snap to instead of k-means")
    ap.add_argument("--turdsize", type=float, help="drop specks/holes smaller than this many px (default 0.02%% of area)")
    ap.add_argument("--epsilon", type=float, default=0.8, help="RDP tolerance in working px (higher = fewer nodes)")
    ap.add_argument("--smooth", action="store_true", help="fit cubic curves through the simplified points")
    ap.add_argument("--corner-angle", type=float, default=40.0, help="turns sharper than this stay corners (deg)")
    ap.add_argument("--engine", choices=["auto", "potrace", "vtracer", "builtin"], default="auto",
                    help="vtracer needs `pip install vtracer`; scripts/logo_lab.py adds a redraw pass on top")
    ap.add_argument("--keep-bg", action="store_true", help="add the background colour as a rect")
    ap.add_argument("--work", type=int, default=1024, help="small inputs are upscaled to this long side first")
    a = ap.parse_args(argv)
    pal = [p.strip() for p in a.palette.split(",")] if a.palette else None
    r = vectorize(a.image, a.out, a.colors if not pal else len(pal), pal, a.turdsize, a.epsilon, a.smooth,
                  a.corner_angle, a.engine, a.keep_bg, a.work)
    print(f"vectorize {a.image} -> {a.out}  engine={r['engine']}  work {r['work_size'][0]}x{r['work_size'][1]}  "
          f"bg {r['bg']}  {r['bytes']} bytes")
    total = 0
    for i, (hx, nodes, px) in enumerate(r["layers"]):
        fid = f"  fidelity IoU {r['fidelity'][i]:.3f}" if r["fidelity"] else ""
        print(f"  layer-{i + 1} {hx}  nodes {nodes}  area {px} px{fid}")
        total += nodes
    print(f"  total nodes {total}")
    print("  reminder: this is a starting vector. Redraw it on a construction grid before it ships.")
    return 0 if r["layers"] else 1


if __name__ == "__main__":
    sys.exit(main())
