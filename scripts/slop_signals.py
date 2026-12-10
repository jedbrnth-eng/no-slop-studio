# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""Measurable 'looks AI-made / looks templated' signals for qa_gate.py.

Each signal returns a dict {signal, level, score, msg, fix}. level is PASS, WARN, FAIL or INFO. Everything is a
WARN by default because a human can choose any of these on purpose; the only FAIL is fake generated lettering
when the caller says the image is generated. Fixes come from references/anti-slop.md.

Speed: colour, composition and layout signals run on a <=512 px copy; grain, banding, JPEG blocks and sharpening
halos run on up to five 384 px tiles at native resolution, because resampling erases exactly the pixel-level
evidence they look for. A 2K image takes well under 2 s without OCR.

Thresholds were calibrated on 15 CC0 human images (Wikimedia Commons photos and UI screenshots, Met Open Access
posters) and 10 synthetic slop samples: 0 human false positives on every signal except pure-white, which fires on
real #fff web pages by design. Tune in THRESH, not inline, and add the false positive to your test set first.

Run standalone for a quick look:  uv run scripts/slop_signals.py image.png [--generated] [--ui]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

THRESH = {
    "gradient_cover": 0.30,     # share of frame that is smooth violet/blue/pink ramp
    "glow_width": 0.07,         # halo falloff width / short side
    "glow_contrast": 0.22,      # orb peak above background, 0-1 luminance
    "glow_frame_smooth": 0.75,  # share of frame with almost no fine texture before a bloom counts as an orb
    "grain_min": 0.55,          # robust sigma (8-bit DN) of fine texture in smooth mid-tone shading
    "band_cover": 0.08,         # share of frame that is stepped gradient with no dither
    "centre_tol": 0.02,         # subject centroid distance from centre, share of width/height
    "mirror_min": 0.85,         # left-right correlation
    "white_cover": 0.30,        # share of frame that is #fff-ish
    "block_ratio": 1.6,        # 8x8 boundary step / median step
    "halo_share": 0.33,         # strong edges with two-sided overshoot
    "halo_rel": 0.08,           # overshoot past both plateaus, as a share of the edge step
    "gib_words": 6,             # low-confidence word-like OCR tokens
    "house_field": 0.35,        # share of frame that is the warm oatmeal/parchment field
    "house_clay": 0.004,        # share of frame near the clay/terracotta accent family
}

# The 2024-26 "tasteful AI" default: Claude's own brand field and accent, and their near neighbours.
# Source for the first field and accent: prefetch.io/brands/claude (#F4F3EE, #D97757, checked 2026-12-11);
# the rest are the copies that show up in AI-made pages.
HOUSE_FIELDS = ["#F4F3EE", "#F0EEE6", "#FAF9F5", "#F5F1E8", "#EFE8D8", "#F3F0E8", "#F7F5F0", "#EDE6D6"]
HOUSE_CLAY = ["#D97757", "#C15F3C", "#CC785C", "#DA7756", "#C96442", "#BD5D3A"]

FIX = {
    "gradient": "Base colour pair + one accent taken from a real object in the brand's world.",
    "glow": "Remove the orb/glow, or replace it with a real object or photograph and a named light source.",
    "grain": "Add real grain or texture (film grain 2-4%, paper scan, natural skin texture) or use a real photo.",
    "banding": "Render or export at 16-bit, or add 1-2% noise/dither before the 8-bit export.",
    "centre": "Put the subject on a named grid; asymmetry with a reason.",
    "cards": "Show the feature working, with a real screenshot or a short loop, not a 3-card grid.",
    "white": "Tint the light and dark ends toward the brand hue (not the warm-cream default), not #fff / #000.",
    "jpeg": "Export from the master as PNG or JPEG quality 90+; never re-save a JPEG.",
    "sharpen": "Generate or shoot at size; sharpen at output size with radius under 1 px, or not at all.",
    "house": ("Oatmeal field + clay accent is the house look of AI-made 'tasteful' design (Claude's own brand). "
              "Sample the field and accent from a Steal ref of the subject's real world (palette.py from an image) "
              "and cite the ref per token in DIRECTIONS.md. If the atlas entry truly wants paper, name it and say why."),
    "lettering": "Fake lettering: regenerate without text, or crop and composite; set words in a real layout engine.",
}


# ---------------------------------------------------------------- numpy helpers

def box(a, r):
    """Mean filter of radius r (window 2r+1) with edge padding, via cumulative sums."""
    if r < 1:
        return a
    p = np.pad(a, r, mode="edge")
    c = np.cumsum(p, axis=0)
    c = np.vstack([np.zeros((1, c.shape[1])), c])
    p = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    c = np.cumsum(p, axis=1)
    c = np.hstack([np.zeros((c.shape[0], 1)), c])
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def gauss(a, sigma):
    """Gaussian approximation: three box passes."""
    r = max(1, int(round((np.sqrt(4 * sigma * sigma + 1) - 1) / 2)))
    for _ in range(3):
        a = box(a, r)
    return a


def grad_mag(a):
    gy, gx = np.gradient(a)
    return np.hypot(gx, gy)


def _resize(img, max_side):
    im = img.convert("RGB")
    if max(im.size) > max_side:
        s = max_side / max(im.size)
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BILINEAR, reducing_gap=2.0)
    return im


def native_tiles(img, size=384, n=5):
    """Up to n native-resolution gray tiles (centre + four quadrant centres), uint8."""
    g = np.asarray(img.convert("L"))
    h, w = g.shape
    if h <= size or w <= size:
        return [g]
    centres = [(h // 2, w // 2), (h // 4, w // 4), (h // 4, 3 * w // 4), (3 * h // 4, w // 4), (3 * h // 4, 3 * w // 4)]
    out = []
    for cy, cx in centres[:n]:
        y0 = min(max(0, cy - size // 2), h - size)
        x0 = min(max(0, cx - size // 2), w - size)
        out.append(g[y0:y0 + size, x0:x0 + size])
    return out


def _sig(name, level, score, msg, fix=None):
    d = {"signal": name, "level": level, "score": None if score is None else round(float(score), 3), "msg": msg}
    if fix and level in ("WARN", "FAIL"):
        d["fix"] = fix
    return d


# ---------------------------------------------------------------- (a) violet/blue/pink gradient background

def gradient_bg(small):
    im = small.copy()
    im.thumbnail((160, 160))
    hsv = np.asarray(im.convert("HSV"), dtype=np.float64)
    hue, sat, val = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    rgb = np.asarray(im, dtype=np.float64)
    texture = sum(grad_mag(rgb[..., c]) for c in range(3)) / 3
    smooth = texture < 4.0
    purple = (hue >= 220) & (hue <= 320) & (sat >= 0.25) & (val >= 0.12)
    m = purple & smooth
    cover = m.mean()
    if m.sum() < 30:
        return _sig("gradient-bg", "PASS", cover, "no smooth violet/blue/pink field")
    # a ramp, not a flat fill: hue spread of 15 deg or value spread of 0.10 between the 10th and 90th percentile
    ramp = max(np.ptp(np.percentile(hue[m], [10, 90])) / 15, np.ptp(np.percentile(val[m], [10, 90])) / 0.10)
    if cover >= THRESH["gradient_cover"] and ramp >= 1.0:
        return _sig("gradient-bg", "WARN", cover,
                    f"{cover:.0%} of the frame is a smooth violet/blue/pink ramp (AI-default background)", FIX["gradient"])
    return _sig("gradient-bg", "PASS", cover, f"smooth violet-range field {cover:.0%}")


# ---------------------------------------------------------------- (b) glow / halo orbs

def glow(small):
    im = small.copy()
    im.thumbnail((256, 256))
    L = np.asarray(im.convert("L"), dtype=np.float64) / 255
    h, w = L.shape
    short = min(h, w)
    Lb = gauss(L, short * 0.02)
    hf = L - gauss(L, 1.5)
    bg = np.percentile(Lb, 40)
    # AI orbs sit in mostly textureless frames; a real moon or sun has a textured world around it
    frame_smooth = float((np.abs(hf) < 0.01).mean())
    if frame_smooth < THRESH["glow_frame_smooth"]:
        return _sig("glow", "PASS", 0, f"textured frame ({frame_smooth:.0%} smooth): blooms read as real light")
    yy, xx = np.indices(L.shape)
    work = Lb.copy()
    best = 0.0
    found = None
    for _ in range(3):
        py, px = np.unravel_index(np.argmax(work), work.shape)
        peak = Lb[py, px]
        contrast = peak - bg
        if contrast < THRESH["glow_contrast"]:
            break
        r = np.hypot(yy - py, xx - px).astype(int)
        rmax = int(short * 0.45)
        sel = r <= rmax
        prof = np.bincount(r[sel], weights=L[sel]) / np.maximum(np.bincount(r[sel]), 1)
        rough = np.bincount(r[sel], weights=np.abs(hf[sel])) / np.maximum(np.bincount(r[sel]), 1)
        hi = bg + 0.8 * contrast
        lo = bg + 0.25 * contrast
        r_core = int(np.argmax(prof < hi)) if (prof < hi).any() else rmax
        r_out = int(np.argmax(prof < lo)) if (prof < lo).any() else rmax
        width = (r_out - r_core) / short
        seg = prof[r_core:r_out + 1]
        mono = (np.diff(seg) <= 0.002).mean() if len(seg) > 2 else 0
        smooth = rough[r_core:r_out + 1].mean() if r_out > r_core else 1
        if width >= THRESH["glow_width"] and mono >= 0.85 and smooth < 0.012:
            if width > best:
                best, found = width, (px / w, py / h, contrast)
        work[np.hypot(yy - py, xx - px) < max(r_out, short * 0.1)] = -1
    if found:
        return _sig("glow", "WARN", best,
                    f"soft glow/orb at ({found[0]:.0%}, {found[1]:.0%}): halo falls off smoothly over {best:.0%} "
                    "of the short side", FIX["glow"])
    return _sig("glow", "PASS", best, "no smooth bloom")


# ---------------------------------------------------------------- (c) grain / 'AI plastic'

def grain(tiles):
    vals, shading, edge = [], 0, []
    for t in tiles:
        L = t.astype(np.float64)
        hf = L - box(L, 1)
        lo = grad_mag(gauss(L, 2.0))
        m = (L > 40) & (L < 215) & (lo > 0.08) & (lo < 2.0)
        shading += m.sum()
        if m.sum() > 200:
            vals.append(hf[m])
        e = lo > 8
        if e.sum() > 50:
            edge.append(np.abs(hf[e]).mean())
    total = sum(t.size for t in tiles)
    if not vals or shading / total < 0.05:
        return _sig("grain", "INFO", None, "too little smooth mid-tone shading to judge grain (flat graphic or busy texture)")
    v = np.concatenate(vals)
    sigma = 1.4826 * np.median(np.abs(v - np.median(v))) * 1.5  # x1.5: box(1) residual keeps ~2/3 of white noise
    edge_e = float(np.mean(edge)) if edge else 0.0
    ratio = sigma / edge_e if edge_e else None
    tail = f"; edge energy {edge_e:.1f}" if edge_e else ""
    if sigma < THRESH["grain_min"]:
        return _sig("grain", "WARN", sigma, f"grain {sigma:.2f} DN in mid-tone shading (natural photo/print 0.8+){tail}: "
                    "reads as airbrushed 'AI plastic'", FIX["grain"])
    return _sig("grain", "PASS", sigma, f"grain {sigma:.2f} DN" + (f", grain/edge {ratio:.2f}" if ratio else ""))


# ---------------------------------------------------------------- (d) banding

def banding(tiles):
    banded = steps = 0
    total = 0
    for t in tiles:
        L = t.astype(np.int32)
        total += L.size
        Lf = L.astype(np.float64)
        slope = grad_mag(gauss(Lf, 6))
        fine = grad_mag(gauss(Lf, 1))
        near_edge = box((fine > 3).astype(np.float64), 12) > 0
        ramp = (slope > 0.03) & (slope < 1.0) & ~near_edge
        ch = np.zeros(L.shape, bool)
        dx = np.abs(np.diff(L, axis=1))
        dy = np.abs(np.diff(L, axis=0))
        ch[:, 1:] |= dx > 0
        ch[1:, :] |= dy > 0
        dens = box(ch.astype(np.float64), 7)
        b = ramp & (dens < 0.15)
        banded += b.sum()
        st = np.concatenate([dx[b[:, 1:] & (dx > 0)], dy[b[1:, :] & (dy > 0)]])
        if st.size:
            steps = max(steps, float(np.median(st)))
    cover = banded / max(total, 1)
    if cover >= THRESH["band_cover"]:
        return _sig("banding", "WARN", cover, f"{cover:.0%} of sampled area is a stepped gradient with no dither "
                    f"(median step {steps:.0f} DN, long flat runs)", FIX["banding"])
    return _sig("banding", "PASS", cover, f"stepped-gradient area {cover:.1%}")


# ---------------------------------------------------------------- (e) dead-centre symmetric composition

def centre_symmetry(small):
    im = small.copy()
    im.thumbnail((256, 256))
    rgb = np.asarray(im, dtype=np.float64)
    h, w, _ = rgb.shape
    border = np.concatenate([rgb[:3].reshape(-1, 3), rgb[-3:].reshape(-1, 3), rgb[:, :3].reshape(-1, 3), rgb[:, -3:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    wgt = np.clip(np.linalg.norm(rgb - bg, axis=2) - 25, 0, None)
    if wgt.sum() < 1e-6 or (wgt > 0).mean() < 0.02:
        return _sig("centre", "PASS", None, "no distinct subject mass")
    yy, xx = np.indices((h, w))
    cx, cy = (wgt * xx).sum() / wgt.sum() / (w - 1), (wgt * yy).sum() / wgt.sum() / (h - 1)
    off = max(abs(cx - 0.5), abs(cy - 0.5))
    g = rgb.mean(axis=2)
    a, b = g - g.mean(), g[:, ::-1] - g.mean()
    mirror = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))
    if off <= THRESH["centre_tol"] and mirror >= THRESH["mirror_min"]:
        return _sig("centre", "WARN", mirror, f"subject dead centre (off by {off:.1%}) and mirror-symmetric "
                    f"(L/R similarity {mirror:.2f})", FIX["centre"])
    return _sig("centre", "PASS", mirror, f"centroid off-centre {off:.1%}, L/R similarity {mirror:.2f}")


# ---------------------------------------------------------------- (f) three equal cards in a row

def _vertical_lines(g, min_len):
    """Column x -> list of (y0, y1) runs of strong horizontal gradient at least min_len long."""
    dx = np.abs(np.diff(g, axis=1)) > 10
    segs = []
    for x in range(dx.shape[1]):
        col = dx[:, x].astype(np.int8)
        if col.sum() < min_len:
            continue
        d = np.diff(np.concatenate([[0], col, [0]]))
        starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
        for s, e in zip(starts, ends):
            if e - s >= min_len:
                segs.append((x, s, e))
    return segs


def three_cards(small):
    g = np.asarray(_resize(small, 800).convert("L"), dtype=np.float64)
    h, w = g.shape
    segs = _vertical_lines(g, int(h * 0.12))
    if len(segs) < 6:
        return _sig("card-grid", "PASS", 0, "no repeated card edges")
    # group segments by vertical span, then merge neighbouring columns into one line
    groups = []
    for x, s, e in segs:
        for gp in groups:
            if abs(gp["s"] - s) < h * 0.03 and abs(gp["e"] - e) < h * 0.03:
                gp["xs"].append(x)
                break
        else:
            groups.append({"s": s, "e": e, "xs": [x]})
    tol = w * 0.015
    for gp in groups:
        xs = sorted(gp["xs"])
        lines = []
        for x in xs:
            if lines and x - lines[-1][-1] <= 2:
                lines[-1].append(x)
            else:
                lines.append([x])
        lx = [float(np.mean(l)) for l in lines]
        if len(lx) < 6:
            continue

        def has(v):
            return any(abs(v - x) <= tol for x in lx)
        for i in range(len(lx)):
            for j in range(i + 1, len(lx)):
                cw = lx[j] - lx[i]
                if not (0.12 * w <= cw <= 0.33 * w):
                    continue
                for k in range(j + 1, len(lx)):
                    gap = lx[k] - lx[j]
                    if gap > 0.5 * cw or gap < 0.005 * w:
                        continue
                    exp = [lx[k] + cw, lx[k] + cw + gap, lx[k] + 2 * cw + gap]
                    if all(has(v) for v in exp):
                        span = (gp["e"] - gp["s"]) / h
                        return _sig("card-grid", "WARN", span, f"3 equal cards in a row (each {cw / w:.0%} wide): "
                                    "median hero/feature grid", FIX["cards"])
    return _sig("card-grid", "PASS", 0, "no 3-up equal card row")


# ---------------------------------------------------------------- (g) pure white fields

def _oklab(rgb):
    """sRGB 0-255 array (..., 3) to OKLab."""
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    l = 0.4122214708 * c[..., 0] + 0.5363325363 * c[..., 1] + 0.0514459929 * c[..., 2]
    m = 0.2119034982 * c[..., 0] + 0.6806995451 * c[..., 1] + 0.1073969566 * c[..., 2]
    s_ = 0.0883024619 * c[..., 0] + 0.2817188376 * c[..., 1] + 0.6299787005 * c[..., 2]
    l, m, s_ = np.cbrt(l), np.cbrt(m), np.cbrt(s_)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s_,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s_,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s_], axis=-1)


def _hexes(hs):
    return np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hs], dtype=np.float64)


def house_default(small):
    """Warm oatmeal/parchment field (OKLCH L .86-.985, C .0045-.05, h 55-110: every HOUSE_FIELDS swatch) covering
    much of the frame, alone or with a clay/terracotta accent. WARN only: some atlas entries want paper on purpose."""
    im = small.copy()
    im.thumbnail((200, 200))
    lab = _oklab(np.asarray(im.convert("RGB"), dtype=np.float64))
    a, b = lab[..., 1], lab[..., 2]
    L, C = lab[..., 0], np.hypot(a, b)
    h = (np.degrees(np.arctan2(b, a)) + 360) % 360
    # The band covers every HOUSE_FIELDS swatch (C .005-.023, h 87-97) but not neutral white or grey (C < .0045).
    field = (L >= 0.86) * (L <= 0.985) * (C >= 0.0045) * (C <= 0.05) * (h >= 55) * (h <= 110)
    cover = float(field.mean())
    clay = np.zeros(field.shape, dtype=bool)
    for ref in _oklab(_hexes(HOUSE_CLAY)):
        clay = clay | (np.linalg.norm(lab - ref, axis=-1) < 0.06)
    clay_share = float(clay.mean())
    if cover >= THRESH["house_field"]:
        extra = f" + clay accent {clay_share:.1%}" if clay_share >= THRESH["house_clay"] else ""
        return _sig("house-default", "WARN", cover,
                    f"{cover:.0%} warm oatmeal/parchment field{extra} (the AI 'tasteful' default)", FIX["house"])
    return _sig("house-default", "PASS", cover, f"oatmeal field {cover:.0%}")


def pure_white(small):
    rgb = np.asarray(small, dtype=np.int16)
    white = (rgb.min(axis=2) >= 253).mean()
    if white >= THRESH["white_cover"]:
        return _sig("pure-white", "WARN", white, f"{white:.0%} pure #fff flat field", FIX["white"])
    return _sig("pure-white", "PASS", white, f"pure white {white:.0%}")


# ---------------------------------------------------------------- (h) JPEG blocks and sharpening halos

def blockiness(tiles):
    rx, ry = [], []
    for t in tiles:
        L = t.astype(np.float64)
        for arr, out in ((np.abs(np.diff(L, axis=1)).mean(axis=0), rx), (np.abs(np.diff(L, axis=0)).mean(axis=1), ry)):
            n = len(arr) // 8 * 8
            if n < 64:
                continue
            ph = arr[:n].reshape(-1, 8).mean(axis=0)
            out.append(ph.max() / (np.median(ph) + 1e-6))
    if not rx or not ry:
        return _sig("jpeg-blocks", "INFO", None, "too small to test")
    score = float(min(np.median(rx), np.median(ry)))
    if score >= THRESH["block_ratio"]:
        return _sig("jpeg-blocks", "WARN", score, f"8x8 block grid visible (boundary steps {score:.2f}x the median)", FIX["jpeg"])
    return _sig("jpeg-blocks", "PASS", score, f"block ratio {score:.2f}")


def _overshoot(L):
    """Over-sharpening rings at clean step edges, along rows. A clean edge has a flat plateau 6-10 px out on
    each side that differ by 30+ DN; unsharp masking pushes the pixels next to the edge past both plateaus.
    Texture is ignored because its plateaus are not flat. Returns (edges with rings, clean edges)."""
    d = L[:, 1:] - L[:, :-1]
    hits = n = 0
    for sign in (1, -1):
        E = sign * d
        ys, xs = np.where(E[:, 12:-12] > 20)
        xs = xs + 12
        if xs.size == 0:
            continue
        S = sign * L
        hi = np.stack([S[ys, xs + k] for k in range(6, 11)])
        lo = np.stack([S[ys, xs - k] for k in range(5, 10)])
        plat_hi, plat_lo = hi.mean(axis=0), lo.mean(axis=0)
        clean = (hi.std(axis=0) < 3) & (lo.std(axis=0) < 3) & (plat_hi - plat_lo >= 30)
        if not clean.any():
            continue
        ys, xs, plat_hi, plat_lo = ys[clean], xs[clean], plat_hi[clean], plat_lo[clean]
        step = plat_hi - plat_lo
        near_hi = np.max(np.stack([S[ys, xs + k] for k in (1, 2, 3, 4)]), axis=0)
        near_lo = np.min(np.stack([S[ys, xs - k] for k in (0, 1, 2, 3)]), axis=0)
        need = np.maximum(4, THRESH["halo_rel"] * step)
        hits += ((near_hi - plat_hi >= need) & (plat_lo - near_lo >= need)).sum()
        n += xs.size
    return hits, n


def sharpen_halo(tiles, half_tiles=()):
    """Score = worst of native scale (radius ~1 px sharpening) and half scale (radius 2-3 px)."""
    shares = []
    for group in (tiles, half_tiles):
        hits = n = 0
        for t in group:
            L = t.astype(np.float64)
            for arr in (L, L.T):
                a, b = _overshoot(arr)
                hits += a
                n += b
        if n >= 40:
            shares.append(hits / n)
    if not shares:
        return _sig("sharpen-halo", "INFO", None, "too few clean edges to judge sharpening")
    share = max(shares)
    if share >= THRESH["halo_share"]:
        return _sig("sharpen-halo", "WARN", share, f"{share:.0%} of strong edges have bright/dark rings on both sides "
                    "(over-sharpened)", FIX["sharpen"])
    return _sig("sharpen-halo", "PASS", share, f"edge overshoot {share:.0%}")


# ---------------------------------------------------------------- (i) OCR: readable vs gibberish lettering

_DICT = None


def _dictionary():
    global _DICT
    if _DICT is None:
        _DICT = set()
        for p in ("/usr/share/dict/words", "/usr/dict/words"):
            if os.path.exists(p):
                with open(p, encoding="utf-8", errors="ignore") as f:
                    _DICT = {w.strip().lower() for w in f if w.strip()}
                break
    return _DICT


def ocr_words(path_or_img, max_side=2000):
    """Run tesseract once. Returns list of (word, conf) or None when tesseract is missing or fails."""
    if not shutil.which("tesseract"):
        return None
    tmp = None
    try:
        img = path_or_img if isinstance(path_or_img, Image.Image) else Image.open(path_or_img)
        img = _resize(img, max_side)
        fd, tmp = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        img.save(tmp)
        out = subprocess.run(["tesseract", tmp, "-", "--psm", "11", "tsv"], capture_output=True, text=True, timeout=60)
        words = []
        for row in out.stdout.splitlines()[1:]:
            cols = row.split("\t")
            if len(cols) == 12 and cols[11].strip():
                try:
                    words.append((cols[11].strip(), float(cols[10])))
                except ValueError:
                    continue
        return words
    except Exception:
        return None
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def readable_words(words):
    return [w for w, c in words if c >= 85 and re.fullmatch(r"[A-Za-z]{4,}", w)]


def _unpronounceable(core):
    low = core.lower()
    vowels = sum(ch in "aeiouy" for ch in low)
    run = max((len(m) for m in re.findall(r"[^aeiouy]+", low)), default=0)
    return run >= 4 or vowels / len(low) < 0.25


def gibberish(words, generated=False):
    """Fake lettering reads as letters with fair OCR confidence but is not language. Photo texture also yields
    letter tokens, but at low confidence (<50), so those are ignored rather than counted."""
    if words is None:
        return _sig("gibberish", "INFO", None, "tesseract not installed; check lettering by eye at 100% crop")
    dic = _dictionary()
    gib, real = [], []
    for w, c in words:
        core = re.sub(r"[^A-Za-z]", "", w)
        if c < 50 or len(core) < 4 or len(core) / max(len(w), 1) < 0.85:
            continue
        if (core.lower() in dic) if dic else not _unpronounceable(core):
            real.append(w)
        elif _unpronounceable(core):  # unknown AND unpronounceable; unknown-but-pronounceable may be a name
            gib.append(w)
    n = len(gib)
    if n >= THRESH["gib_words"] and n >= len(real):
        level = "FAIL" if generated else "WARN"
        return _sig("gibberish", level, n, f"{n} confident letter strings that are not words "
                    f"({' '.join(gib[:6])}) vs {len(real)} word-like: looks like fake generated lettering", FIX["lettering"])
    return _sig("gibberish", "PASS", n, f"{n} non-word letter strings, {len(real)} word-like")


# ---------------------------------------------------------------- run all

def analyse(img, generated=False, ui=False, ocr=None):
    """Run every signal on a PIL image. ocr: an ocr_words() list; None means tesseract is missing (gibberish
    reports INFO); False skips the OCR signal entirely."""
    small = _resize(img, 512)
    tiles = native_tiles(img)
    half = img.convert("L").reduce(2) if min(img.size) >= 768 else None
    out = [gradient_bg(small), glow(small), banding(tiles), centre_symmetry(small),
           three_cards(img), pure_white(small), house_default(small), blockiness(tiles),
           sharpen_halo(tiles, native_tiles(half) if half is not None else ())]
    g = grain(tiles)
    if ui and g["level"] == "WARN":
        g = _sig("grain", "INFO", g["score"], g["msg"].split(":")[0] + " (UI screenshot: smooth is expected)")
    out.insert(2, g)
    if ocr is not False:
        out.append(gibberish(ocr, generated))
    return out


def main(argv=None):
    import argparse
    import time
    ap = argparse.ArgumentParser(description="Print slop signals for images as JSON.")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--generated", action="store_true")
    ap.add_argument("--ui", action="store_true")
    ap.add_argument("--no-ocr", action="store_true")
    a = ap.parse_args(argv)
    for p in a.paths:
        t = time.time()
        img = Image.open(p)
        img.load()
        ocr = False if a.no_ocr else ocr_words(p)
        res = analyse(img, a.generated, a.ui, ocr)
        print(json.dumps({"file": p, "seconds": round(time.time() - t, 2), "signals": res}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
