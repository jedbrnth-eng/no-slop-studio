# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy", "pypdf"]
# ///
"""print_check: preflight a raster (PNG/JPG/TIFF/PSD-flattened) or PDF before it goes to a printer.

  uv run scripts/print_check.py art.tif --size "210x297 mm" --bleed 3
  uv run scripts/print_check.py chest.png --size "4x4 in" --process embroidery
  uv run scripts/print_check.py front.png --size "12x16 in" --process dtg --min-ppi 150
  uv run scripts/print_check.py box.pdf --size "90x60 mm" --bleed 3 --out qa/
  uv run scripts/print_check.py art.png --size "5x5 cm" --cmyk-profile ~/icc/PSOcoated_v3.icc

--size is the TRIM (finished) size: 'WxH in|mm|cm'. --bleed is per side in mm (default 3 for paper
processes, 0 for garment and embroidery processes). --process picks the rules:

  offset | digital | riso | letterpress | screen | sticker   paper/label rules: bleed, CMYK, ink limit
  dtg | dtf | sublimation                                    garment rules: no bleed, sRGB expected
  embroidery                                                 thread rules: 1.27 mm strokes, <= 6 colours

Checks (each PASS / WARN / FAIL / SKIP):
  ppi        effective ppi at final size. FAIL below --min-ppi (default 300; garment POD often accepts 150).
  bleed      raster: pixel aspect must match trim + bleed, not trim alone. PDF: BleedBox - TrimBox >= --bleed.
  colour     mode and embedded ICC. RGB WARN for offset/letterpress/screen (convert with the printer's profile);
             CMYK WARN for dtg/dtf/sublimation (POD printers such as Printful ask for sRGB).
  ink        CMYK files: total area coverage per pixel vs --ink-limit (default 300%). FAIL if >0.5% of pixels exceed it.
  gamut      RGB files: share of pixels that move more than --gamut-de (CIE76) on a round trip through a CMYK
             profile. Uses --cmyk-profile, env NO_SLOP_CMYK_ICC, or a system CMYK profile; else a chroma heuristic
             (labelled as such). WARN above 2% for paper processes.
  black      CMYK: small rich-black detail (registration risk) and flat 100K areas (look grey). RGB: thin pure-black
             detail that will convert to a 4-colour build.
  strokes    smallest stroke and gap in mm (morphological opening/closing at the print scale). FAIL for embroidery
             below 1.27 mm (Printful flat embroidery), WARN for dtf below 0.35 mm (1 pt), others below 0.09 mm (0.25 pt).
  colours    embroidery only: count of flat colours (Printful standard embroidery allows 6 thread colours).
  pdf        page boxes, fonts embedded, image ppi and colour space per placed image, PDF/X output intent.

Writes <out>/print_check_<name>.json and .md (default out: next to the input). Exit 1 on any FAIL, 2 on bad input.
pdfimages/pdfinfo (poppler) are not needed: pypdf reads the boxes and walks the content stream for placed images.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = 400_000_000

PAPER = {"offset", "digital", "riso", "letterpress", "screen", "sticker"}
GARMENT = {"dtg", "dtf", "sublimation"}
PROCESSES = sorted(PAPER | GARMENT | {"embroidery"})
MIN_STROKE_MM = {"embroidery": 1.27, "dtf": 0.35, "dtg": 0.35, "sublimation": 0.25, "screen": 0.25,
                 "offset": 0.09, "digital": 0.09, "riso": 0.25, "letterpress": 0.09, "sticker": 0.35}
MIN_GAP_MM = {"embroidery": 1.27, "letterpress": 0.25, "screen": 0.25, "dtf": 0.35}
CMYK_PATHS = [
    "/System/Library/ColorSync/Profiles/Generic CMYK Profile.icc",
    "/Library/ColorSync/Profiles/Generic CMYK Profile.icc",
    "/usr/share/color/icc/ghostscript/default_cmyk.icc",
    "/usr/share/ghostscript/iccprofiles/default_cmyk.icc",
    "/usr/share/color/icc/colord/FOGRA39L_coated.icc",
    "/usr/share/color/icc/colord/SWOP-Coated-20-16.icc",
    r"C:\Windows\System32\spool\drivers\color\RSWOP.icm",
]
MM_PER_IN = 25.4


# ---------------------------------------------------------------- helpers
def parse_size(s):
    m = re.match(r"^\s*([\d.]+)\s*[x×X*]\s*([\d.]+)\s*(in|inch|inches|\"|mm|cm)?\s*$", s or "")
    if not m:
        raise ValueError(f"bad --size {s!r}; use 'WxH in|mm|cm', e.g. '210x297 mm'")
    w, h, unit = float(m.group(1)), float(m.group(2)), (m.group(3) or "mm")
    f = {"in": 25.4, "inch": 25.4, "inches": 25.4, '"': 25.4, "mm": 1.0, "cm": 10.0}[unit]
    return w * f, h * f  # mm


def add(checks, cid, status, msg, **value):
    checks.append({"id": cid, "status": status, "msg": msg, **({"value": value} if value else {})})


def find_cmyk_profile(arg):
    if arg and arg.lower() == "none":  # force the heuristic
        return None
    for p in [arg, os.environ.get("NO_SLOP_CMYK_ICC")] + CMYK_PATHS:
        if p and os.path.isfile(os.path.expanduser(p)):
            return os.path.expanduser(p)
    return None


def srgb_to_lab(rgb):
    """rgb uint8 (...,3) -> CIELAB D65, numpy only."""
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16
    a = 500 * (f[..., 0] - f[..., 1])
    b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], -1)


def lab_from_pil_lab(img):
    """Pillow LAB mode image (L 0-255, a/b offset by 128) -> float Lab."""
    a = np.asarray(img)
    # Pillow stores a* and b* as signed bytes inside an unsigned buffer.
    return np.stack([a[..., 0].astype(np.float64) * 100 / 255, a[..., 1].view(np.int8).astype(np.float64),
                     a[..., 2].view(np.int8).astype(np.float64)], -1)


def working(img, max_side=1200):
    s = max(img.size)
    if s <= max_side:
        return img
    k = max_side / s
    return img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.Resampling.BILINEAR)


def _shift_reduce(m, r, axis, op):
    """Erode (op=all) or dilate (op=any) a bool array with a 1-D window of 2r+1 along axis."""
    if r <= 0:
        return m
    fill = op is np.logical_and  # erosion treats outside as ink so edges don't erode
    pad = [(0, 0), (0, 0)]
    pad[axis] = (r, r)
    p = np.pad(m, pad, constant_values=fill)
    out = m.copy()
    n = m.shape[axis]
    for k in range(2 * r + 1):
        sl = [slice(None), slice(None)]
        sl[axis] = slice(k, k + n)
        out = op(out, p[tuple(sl)])
    return out


def erode(m, size):
    r = (size - 1) // 2
    return _shift_reduce(_shift_reduce(m, r, 0, np.logical_and), r, 1, np.logical_and)


def dilate(m, size):
    r = (size - 1) // 2
    return _shift_reduce(_shift_reduce(m, r, 0, np.logical_or), r, 1, np.logical_or)


def opening(m, size):
    """Square opening of a bool mask: removes every part narrower than `size` px."""
    return dilate(erode(m, size), size)


def closing(m, size):
    """Square closing: fills every gap narrower than `size` px."""
    return erode(dilate(m, size), size)


def foreground_mask(img):
    """Ink/thread mask: alpha if present, else pixels that differ from the dominant border colour."""
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        a = np.asarray(img.convert("RGBA"))[..., 3]
        return a > 127
    rgb = np.asarray(img.convert("RGB")).astype(np.int16)
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    vals, counts = np.unique((border // 16), axis=0, return_counts=True)
    bg = vals[counts.argmax()] * 16 + 8
    d = np.abs(rgb - bg).sum(-1)
    return d > 60


# ---------------------------------------------------------------- raster
def check_raster(path, a, checks, info):
    img = Image.open(path)
    img.load()
    info.update({"type": "raster", "format": img.format, "mode": img.mode, "px": list(img.size),
                 "dpi_tag": [round(float(x), 1) for x in img.info.get("dpi", ())] or None,
                 "icc": None})
    icc = img.info.get("icc_profile")
    if icc:
        try:
            from PIL import ImageCms
            prof = ImageCms.ImageCmsProfile(__import__("io").BytesIO(icc))
            info["icc"] = ImageCms.getProfileDescription(prof).strip()
        except Exception:
            info["icc"] = "embedded (unreadable)"
    pw, ph = img.size
    bleed = a.bleed
    final_mm = None

    # ---- size, ppi, bleed
    if a.size:
        tw, th = parse_size(a.size)
        bw, bh = tw + 2 * bleed, th + 2 * bleed
        # Which physical size does the pixel grid describe? Pick the reading where x and y ppi agree.
        cands = [("trim+bleed", bw, bh), ("trim", tw, th)] if bleed > 0 else [("trim", tw, th)]
        best = None
        for name, w, h in cands:
            for rot in (False, True):
                ww, hh = (h, w) if rot else (w, h)
                px_x, px_y = pw / (ww / MM_PER_IN), ph / (hh / MM_PER_IN)
                err = abs(px_x - px_y) / max(px_x, px_y)
                if best is None or err < best[0] - 1e-4:
                    best = (err, name, ww, hh, px_x, px_y, rot)
        err, name, ww, hh, px_x, px_y, rot = best
        ppi = min(px_x, px_y)
        final_mm = (ww, hh)
        info.update({"trim_mm": [round(tw, 2), round(th, 2)], "reads_as": name, "rotated": rot,
                     "ppi_xy": [round(px_x, 1), round(px_y, 1)], "aspect_error": round(err, 4)})
        if err > 0.02:
            add(checks, "size", "FAIL", f"pixel aspect {pw}x{ph} does not match {a.size} (with or without "
                f"{bleed} mm bleed): off by {err:.1%}. The art will be cropped or distorted.", aspect_error=err)
        st = "PASS" if ppi >= a.min_ppi * 0.99 else ("WARN" if ppi >= a.min_ppi * 0.75 and a.process in GARMENT else "FAIL")
        add(checks, "ppi", st, f"{ppi:.0f} ppi at final size ({ww:.1f}x{hh:.1f} mm, read as {name}); "
            f"need {a.min_ppi}.", ppi=round(ppi, 1))
        if bleed > 0:
            if name == "trim+bleed":
                add(checks, "bleed", "PASS", f"pixel grid includes {bleed} mm bleed on each side.")
            else:
                add(checks, "bleed", "FAIL", f"image is trim size only; extend background {bleed} mm past "
                    f"every trim edge (canvas {bw:.1f}x{bh:.1f} mm).")
        else:
            add(checks, "bleed", "SKIP", f"no bleed for {a.process}.")
    else:
        dpi = info["dpi_tag"]
        if dpi and dpi[0] > 1:
            final_mm = (pw / dpi[0] * MM_PER_IN, ph / dpi[1] * MM_PER_IN)
            add(checks, "ppi", "WARN", f"no --size; the file's dpi tag says {dpi[0]:.0f} ppi = "
                f"{final_mm[0]:.1f}x{final_mm[1]:.1f} mm. Tags lie: pass --size to check the real print size.")
        else:
            add(checks, "ppi", "WARN", "no --size and no dpi tag: cannot judge resolution.")
        add(checks, "bleed", "SKIP", "no --size given.")

    # ---- colour mode
    mode = img.mode
    if mode == "CMYK":
        if a.process in GARMENT:
            add(checks, "colour", "WARN", "CMYK file for a garment process: POD printers usually want sRGB "
                "and convert themselves. Send sRGB unless the printer asked for CMYK.")
        else:
            add(checks, "colour", "PASS", f"CMYK{' with profile ' + info['icc'] if info['icc'] else ', no embedded profile (ask which one the printer expects)'}.")
    elif mode in ("RGB", "RGBA", "P", "LA", "L", "I;16", "I", "F"):
        if mode in ("L", "LA", "I;16", "I", "F"):
            add(checks, "colour", "PASS" if a.process != "embroidery" else "PASS",
                "greyscale: prints as K only on offset (check that is intended).")
        elif a.process in ("offset", "letterpress", "screen"):
            add(checks, "colour", "WARN", f"{mode} file for {a.process}: convert to the printer's CMYK profile "
                "(or separate to spot inks) yourself and proof it; letting the RIP convert shifts saturated colours.")
        else:
            add(checks, "colour", "PASS", f"{mode} ({info['icc'] or 'no profile; assumed sRGB'}) is fine for {a.process}.")
    else:
        add(checks, "colour", "WARN", f"unusual mode {mode}.")

    w_img = working(img)
    # ---- ink limit (CMYK)
    if mode == "CMYK":
        c = np.asarray(w_img).astype(np.float64) / 255 * 100
        tac = c.sum(-1)
        over = float((tac > a.ink_limit).mean())
        st = "FAIL" if over > 0.005 else ("WARN" if over > 0 else "PASS")
        add(checks, "ink", st, f"max total ink {tac.max():.0f}%, p99 {np.percentile(tac, 99):.0f}%; "
            f"{over:.2%} of pixels above the {a.ink_limit:.0f}% limit.", max=round(float(tac.max()), 1), over_share=over)
        k = c[..., 3]
        cmy = c[..., :3].sum(-1)
        # Rich black: a dark build with heavy CMY under the K. Either 90K+ or 250%+ total ink, with K 50+
        # and C+M+Y 60+ (a Generic CMYK conversion of text, C80 M74 Y65 K63 = 282%, is rich black too).
        rich = (k >= 50) & (cmy >= 60) & ((k >= 90) | (tac >= 250))
        flat = (k >= 95) & (cmy < 10)
        reg = (c[..., :3].min(-1) >= 85) & (k < 20)
        if reg.mean() > 0.001:
            add(checks, "black", "WARN", f"{reg.mean():.1%} of pixels are black built from CMY with little or no K "
                "(a naive RGB-to-CMYK conversion or 'registration' colour): re-convert with a real ICC profile "
                "and set type as 100K.", share=round(float(reg.mean()), 4))
        _black_detail(checks, rich, flat, final_mm, w_img.size, a, cmyk=True, cmy=cmy, k=k)
    else:
        add(checks, "ink", "SKIP", "ink limit applies to CMYK data; RGB is limited by the conversion profile.")

    # ---- gamut (RGB)
    if mode in ("RGB", "RGBA", "P") and a.process != "embroidery":
        rgb_img = w_img.convert("RGB")
        rgb = np.asarray(rgb_img)
        alpha = np.asarray(w_img.convert("RGBA"))[..., 3] > 127
        prof = find_cmyk_profile(a.cmyk_profile)
        share, how = None, None
        if prof:
            try:
                from PIL import ImageCms
                srgb = ImageCms.createProfile("sRGB")
                lab_p = ImageCms.createProfile("LAB")
                cmyk = ImageCms.getOpenProfile(prof)
                to_cmyk = ImageCms.buildTransform(srgb, cmyk, "RGB", "CMYK", renderingIntent=1)
                back = ImageCms.buildTransform(cmyk, lab_p, "CMYK", "LAB", renderingIntent=1)
                direct = ImageCms.buildTransform(srgb, lab_p, "RGB", "LAB", renderingIntent=1)
                lab0 = lab_from_pil_lab(ImageCms.applyTransform(rgb_img, direct))
                cm = ImageCms.applyTransform(rgb_img, to_cmyk)
                lab1 = lab_from_pil_lab(ImageCms.applyTransform(cm, back))
                de = np.sqrt(((lab0 - lab1) ** 2).sum(-1))[alpha]
                share = float((de > a.gamut_de).mean()) if de.size else 0.0
                how = f"round trip through {os.path.basename(prof)} (relative colorimetric, CIE76 > {a.gamut_de})"
                tac = np.asarray(cm).astype(np.float64).sum(-1) / 255 * 100
                info["converted_tac_max"] = round(float(tac.max()), 1)
            except Exception as e:  # pragma: no cover - depends on profile
                how = f"profile failed ({e}); heuristic"
        if share is None:
            lab = srgb_to_lab(rgb)[alpha]
            L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
            C = np.hypot(A, B)
            h = (np.degrees(np.arctan2(B, A)) + 360) % 360
            # Rough coated-offset chroma ceilings by hue (rule of thumb): blues/violets and bright greens clip first.
            ceil = np.where((h > 250) & (h < 320), 55, np.where((h > 130) & (h < 200), 60, 80))
            share = float(((C > ceil) & (L > 25)).mean()) if C.size else 0.0
            how = how or "chroma heuristic (no CMYK profile found; pass --cmyk-profile for a real estimate)"
        st = "WARN" if share > 0.02 and a.process in PAPER else "PASS"
        add(checks, "gamut", st, f"{share:.1%} of pixels fall outside CMYK by {how}. "
            + ("Proof those areas or pick spot inks." if st == "WARN" else ""), share=round(share, 4), method=how)
        if a.process not in GARMENT:
            k = rgb.astype(np.int16)
            pure = (k.max(-1) <= 12) & alpha
            _black_detail(checks, None, None, final_mm, w_img.size, a, cmyk=False, rgb_black=pure)
    elif a.process == "embroidery":
        add(checks, "gamut", "SKIP", "thread, not ink.")

    # ---- strokes
    _strokes(img, checks, final_mm, a, info)

    # ---- embroidery colours
    if a.process == "embroidery":
        q = working(img, 600).convert("RGBA")
        arr = np.asarray(q)
        fg = arr[..., 3] > 127
        px = (arr[..., :3][fg] // 24).astype(np.int32)
        if px.size:
            keys = px[:, 0] * 10000 + px[:, 1] * 100 + px[:, 2]
            vals, counts = np.unique(keys, return_counts=True)
            share = counts / counts.sum()
            n_flat = int((share > 0.01).sum())
            tail = float(share[share <= 0.01].sum())
            st = "FAIL" if n_flat > a.max_threads else ("WARN" if tail > 0.15 else "PASS")
            add(checks, "colours", st, f"about {n_flat} flat colours (limit {a.max_threads}); "
                f"{tail:.0%} of the art is in minor tones (gradients, anti-aliasing or photo detail "
                "do not stitch: flatten to solid fills).", flat=n_flat, minor_share=round(tail, 3))


def box_mean(x, w, r):
    """Weighted local mean of x (weights w) over a (2r+1)^2 box, via summed-area tables. NaN where no weight."""
    def boxsum(v):
        p = np.pad(v, ((r + 1, r), (r + 1, r)), mode="constant")
        cs = p.cumsum(0).cumsum(1)
        n = 2 * r + 1
        return cs[n:, n:] - cs[:-n, n:] - cs[n:, :-n] + cs[:-n, :-n]
    num, den = boxsum(x * w), boxsum(w.astype(np.float64))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / np.maximum(den, 1e-9), np.nan)


def _black_detail(checks, rich, flat, final_mm, wsize, a, cmyk, rgb_black=None, cmy=None, k=None):
    if final_mm is None:
        return
    mm_per_px = final_mm[0] / wsize[0]
    thin_px = max(3, int(round(5.0 / mm_per_px)) | 1)  # rich black under ~5 mm thick = registration risk
    over_tint = 0
    if cmyk:
        if rich.any():
            thin = rich & ~opening(rich, min(thin_px, 41))
            if thin.any():
                # Detail means thin rich black on a mostly light ground (type, rules). A rich-black field cut
                # into slivers by thin light knockouts (contour lines, reversed type) is a solid, not detail.
                rad = max(2, min(thin_px, 41))
                share_dark = box_mean(rich.astype(np.float64), np.ones(rich.shape, bool), rad)
                thin = thin & (np.nan_to_num(share_dark, nan=1.0) < 0.5)
            if cmy is not None and k is not None and thin.any():
                # 100K type overprinting a tint carries the tint's CMY under it: that is not a rich-black build
                # and cannot fringe. Only CMY added beyond the surrounding light ground (30%+) counts.
                light = k < 50
                bg = box_mean(cmy, light, max(2, min(thin_px, 41)))
                added = cmy - np.nan_to_num(bg, nan=0.0)
                keep = thin & (added >= 30)
                over_tint = int(thin.sum() - keep.sum())
                thin = keep
            share = float(thin.sum() / max(1, rich.sum()))
            if share > 0.05:
                add(checks, "black", "WARN", f"{share:.0%} of rich-black pixels are detail under ~5 mm "
                    "(type, rules): set them 100K only, or they will show colour fringes when plates shift.")
        if flat.mean() > 0.10:
            add(checks, "black", "WARN", f"{flat.mean():.0%} of the area is flat 100K: large solids look grey; "
                "use the printer's rich black (e.g. 60C 40M 40Y 100K, 240%).")
        if not any(c["id"] == "black" for c in checks):
            add(checks, "black", "PASS", "no rich-black detail or flat-K solids found." + (
                f" Dark detail over a tint ({over_tint} px at check scale) is K over the tint's own CMY "
                "(overprint), not a rich-black build." if over_tint else ""))
    else:
        if rgb_black is not None and rgb_black.any():
            thin = rgb_black & ~opening(rgb_black, min(thin_px, 41))
            share = float(thin.mean())
            if share > 0.001 and a.process in PAPER:
                add(checks, "black", "WARN", f"{share:.1%} of the image is thin RGB pure black (likely text): an "
                    "RGB-to-CMYK conversion makes it a 4-colour build. Set text as 100K in the layout app instead.")
                return
        add(checks, "black", "PASS", "no thin pure-black detail found.")


def _strokes(img, checks, final_mm, a, info):
    min_mm = a.min_line_mm if a.min_line_mm is not None else MIN_STROKE_MM.get(a.process, 0.09)
    gap_mm = MIN_GAP_MM.get(a.process)
    if final_mm is None:
        add(checks, "strokes", "SKIP", "needs --size to convert pixels to mm.")
        return
    # Work at a scale where the minimum stroke is ~5 px (upsampling the mask if needed), capped at 2400 px wide.
    target_mm_px = min_mm / 5.0
    w = max(32, min(2400, int(round(final_mm[0] / target_mm_px))))
    h = max(32, int(round(w * img.height / img.width)))
    mask = foreground_mask(img.resize((w, h), Image.Resampling.BILINEAR) if (w, h) != img.size else img)
    mm_px = final_mm[0] / w
    fg = mask.sum()
    if fg == 0:
        add(checks, "strokes", "SKIP", "no ink found (blank or background-only).")
        return
    m = mask
    # Smallest opening size that removes a real share of the ink = smallest stroke width.
    est = None
    for size in range(3, 61, 2):
        removed = m & ~opening(m, size)
        if removed.sum() / fg > 0.005:
            est = (size - 1) * mm_px  # strokes up to size-1 px wide vanish
            break
        if (size - 1) * mm_px > min_mm * 3:
            break
    # (opening with a size-s square removes strokes narrower than s px)
    if min_mm / mm_px < 1.5:
        add(checks, "strokes", "SKIP", f"piece too large to measure {min_mm} mm strokes across the whole sheet "
            f"(check scale {mm_px:.2f} mm/px); crop the finest detail at full size and check that crop.")
        return
    k = max(3, int(round(min_mm / mm_px)) | 1)
    thin_share = float((m & ~opening(m, k)).sum() / fg)
    info["stroke_scale_mm_per_px"] = round(mm_px, 4)
    msg = (f"thinnest strokes ~{est:.2f} mm" if est is not None else f"no strokes thinner than ~{min_mm*3:.2f} mm")
    msg += f"; {thin_share:.1%} of the ink is thinner than {min_mm} mm."
    if thin_share > 0.01:
        st = "FAIL" if a.process == "embroidery" else "WARN"
        msg += " Thicken those lines, or they will break up, fill in or be dropped."
    else:
        st = "PASS"
    add(checks, "strokes", st, msg, min_stroke_mm=None if est is None else round(est, 3),
        thin_share=round(thin_share, 4), limit_mm=min_mm)
    if gap_mm:
        kg = max(3, int(round(gap_mm / mm_px)) | 1)
        closed = closing(m, kg)
        filled = float((closed & ~mask).sum() / fg)
        st = "WARN" if filled > 0.01 else "PASS"
        add(checks, "gaps", st, f"{filled:.1%} (of ink area) is negative space narrower than {gap_mm} mm"
            + (": counters and gaps will close up." if st == "WARN" else "."), filled_share=round(filled, 4))


# ---------------------------------------------------------------- pdf
def _mat_mul(m, n):
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return [a * a2 + b * c2, a * b2 + b * d2, c * a2 + d * c2, c * b2 + d * d2,
            e * a2 + f * c2 + e2, e * b2 + f * d2 + f2]


def _walk(content_owner, resources, ctm, out, depth=0):
    from pypdf.generic import ContentStream
    if depth > 8 or resources is None:
        return
    resources = resources.get_object()
    xobjs = resources.get("/XObject")
    xobjs = xobjs.get_object() if xobjs is not None else {}
    try:
        if hasattr(content_owner, "get_contents"):  # a page
            cs = content_owner.get_contents()
            if cs is not None and not isinstance(cs, ContentStream):
                cs = ContentStream(cs, content_owner.pdf)
        else:  # a form XObject stream
            cs = ContentStream(content_owner, None)
    except Exception:
        return
    if cs is None:
        return
    stack = []
    for operands, op in cs.operations:
        if op == b"q":
            stack.append(ctm)
        elif op == b"Q":
            ctm = stack.pop() if stack else ctm
        elif op == b"cm":
            ctm = _mat_mul([float(x) for x in operands], ctm)
        elif op == b"Do":
            name = operands[0]
            xo = xobjs.get(name)
            if xo is None:
                continue
            xo = xo.get_object()
            st = xo.get("/Subtype")
            if st == "/Image":
                w_pt = math.hypot(ctm[0], ctm[1])
                h_pt = math.hypot(ctm[2], ctm[3])
                pw, ph = int(xo.get("/Width", 0)), int(xo.get("/Height", 0))
                csp = xo.get("/ColorSpace")
                csn = None
                try:
                    csp = csp.get_object() if csp is not None else None
                    if isinstance(csp, list) or hasattr(csp, "__getitem__") and not isinstance(csp, str):
                        csn = str(csp[0])
                        if csn == "/ICCBased":
                            n = int(csp[1].get_object().get("/N", 0))
                            csn = {1: "ICC-Gray", 3: "ICC-RGB", 4: "ICC-CMYK"}.get(n, "ICC")
                    else:
                        csn = str(csp)
                except Exception:
                    csn = str(csp)
                if xo.get("/ImageMask"):
                    csn = "ImageMask"
                ppi = min(pw / (w_pt / 72), ph / (h_pt / 72)) if w_pt > 0 and h_pt > 0 else None
                out.append({"name": str(name), "px": [pw, ph], "placed_mm": [round(w_pt / 72 * 25.4, 2),
                            round(h_pt / 72 * 25.4, 2)], "ppi": None if ppi is None else round(ppi, 1),
                            "colorspace": csn})
            elif st == "/Form":
                fm = xo.get("/Matrix")
                m2 = [float(x) for x in fm] if fm is not None else [1, 0, 0, 1, 0, 0]
                _walk(xo, xo.get("/Resources") or resources, _mat_mul(m2, ctm), out, depth + 1)


def _fonts(resources, seen, out, depth=0):
    if resources is None or depth > 8:
        return
    resources = resources.get_object()
    fonts = resources.get("/Font")
    if fonts is not None:
        for name, ref in fonts.get_object().items():
            f = ref.get_object()
            base = str(f.get("/BaseFont", name))
            if base in seen:
                continue
            seen.add(base)
            sub = f.get("/Subtype")
            desc = f.get("/FontDescriptor")
            if sub == "/Type0":
                try:
                    desc = f["/DescendantFonts"][0].get_object().get("/FontDescriptor")
                except Exception:
                    desc = None
            emb = sub == "/Type3" or (desc is not None and any(k in desc.get_object()
                                                                for k in ("/FontFile", "/FontFile2", "/FontFile3")))
            out.append({"font": base, "embedded": bool(emb)})
    xobjs = resources.get("/XObject")
    if xobjs is not None:
        for _, ref in xobjs.get_object().items():
            xo = ref.get_object()
            if xo.get("/Subtype") == "/Form":
                _fonts(xo.get("/Resources"), seen, out, depth + 1)


def check_pdf(path, a, checks, info):
    try:
        from pypdf import PdfReader
    except ImportError:
        add(checks, "pdf", "FAIL", "pypdf not installed: run with `uv run` or `pip install pypdf`.")
        return
    r = PdfReader(path)
    info.update({"type": "pdf", "pages": len(r.pages)})
    meta = r.metadata or {}
    root = r.trailer["/Root"].get_object()
    pdfx = str(meta.get("/GTS_PDFXVersion", "")) or None
    oi = root.get("/OutputIntents")
    oi_names = []
    if oi is not None:
        for o in oi.get_object():
            o = o.get_object()
            oi_names.append(str(o.get("/OutputConditionIdentifier", o.get("/Info", "?"))))
    info.update({"pdfx": pdfx, "output_intents": oi_names})
    if a.process in PAPER:
        if pdfx:
            add(checks, "pdfx", "PASS", f"{pdfx}, output intent {', '.join(oi_names) or 'none'}.")
        else:
            add(checks, "pdfx", "WARN", "not a PDF/X file: export PDF/X-4 (live transparency, ICC) or PDF/X-1a "
                "(flattened CMYK) with the printer's profile as output intent.")
    pages = []
    all_imgs, all_fonts, seen = [], [], set()
    bleed_need = a.bleed
    size_mm = parse_size(a.size) if a.size else None
    for i, p in enumerate(r.pages):
        def box(n):
            b = p.get(n)
            if b is None:
                return None
            b = [float(x) for x in b.get_object()]
            return [b[0], b[1], b[2], b[3]]
        media = box("/MediaBox")
        trim = box("/TrimBox") or box("/ArtBox")
        bleedb = box("/BleedBox")
        mm = lambda b: None if b is None else [round((b[2] - b[0]) / 72 * 25.4, 2), round((b[3] - b[1]) / 72 * 25.4, 2)]
        pg = {"page": i + 1, "media_mm": mm(media), "trim_mm": mm(trim), "bleed_mm": mm(bleedb)}
        if trim and bleedb:
            sides = [(trim[0] - bleedb[0]), (trim[1] - bleedb[1]), (bleedb[2] - trim[2]), (bleedb[3] - trim[3])]
            pg["bleed_per_side_mm"] = round(min(sides) / 72 * 25.4, 2)
        elif trim and media:
            sides = [(trim[0] - media[0]), (trim[1] - media[1]), (media[2] - trim[2]), (media[3] - trim[3])]
            pg["bleed_per_side_mm"] = round(min(sides) / 72 * 25.4, 2)
        imgs = []
        try:
            _walk(p, p.get("/Resources"), [1, 0, 0, 1, 0, 0], imgs)
        except Exception as e:
            pg["image_walk_error"] = str(e)
        for im in imgs:
            im["page"] = i + 1
        all_imgs += imgs
        _fonts(p.get("/Resources"), seen, all_fonts)
        pages.append(pg)
    info["pages_detail"] = pages
    info["images"] = all_imgs
    info["fonts"] = all_fonts

    # size + bleed
    p0 = pages[0]
    trim_mm = p0["trim_mm"] or p0["media_mm"]
    if size_mm:
        tw, th = size_mm
        ok = any(abs(trim_mm[0] - x) < 0.6 and abs(trim_mm[1] - y) < 0.6 for x, y in ((tw, th), (th, tw)))
        if not ok and not p0["trim_mm"]:
            # No TrimBox: maybe the MediaBox is trim + bleed.
            ok_b = any(abs(trim_mm[0] - x - 2 * bleed_need) < 0.6 and abs(trim_mm[1] - y - 2 * bleed_need) < 0.6
                       for x, y in ((tw, th), (th, tw)))
            if ok_b:
                add(checks, "size", "WARN", f"MediaBox {trim_mm} mm = trim + bleed but no TrimBox is set; "
                    "export with 'use document bleed' so the printer's RIP knows where to cut.")
                p0["bleed_per_side_mm"] = bleed_need
                ok = True
            else:
                add(checks, "size", "FAIL", f"page is {trim_mm} mm; expected trim {tw:.1f}x{th:.1f} mm.")
        elif not ok:
            add(checks, "size", "FAIL", f"TrimBox is {trim_mm} mm; expected {tw:.1f}x{th:.1f} mm.")
        else:
            add(checks, "size", "PASS", f"trim {trim_mm} mm matches {a.size}.")
    if bleed_need > 0:
        got = p0.get("bleed_per_side_mm")
        if got is None:
            add(checks, "bleed", "FAIL", f"no TrimBox/BleedBox: cannot see any bleed (need {bleed_need} mm).")
        elif got + 0.05 < bleed_need:
            add(checks, "bleed", "FAIL", f"bleed {got} mm per side; need {bleed_need} mm.")
        else:
            add(checks, "bleed", "PASS", f"bleed {got} mm per side.")
    # fonts
    unemb = [f["font"] for f in all_fonts if not f["embedded"]]
    if unemb:
        add(checks, "fonts", "FAIL", f"fonts not embedded: {', '.join(unemb[:6])}. Embed or outline them.")
    else:
        add(checks, "fonts", "PASS", f"{len(all_fonts)} font(s), all embedded." if all_fonts else "no live fonts (outlined or image only).")
    # images
    if all_imgs:
        low = [im for im in all_imgs if im["ppi"] is not None and im["ppi"] < a.min_ppi and im["colorspace"] != "ImageMask"]
        worst = min((im["ppi"] for im in all_imgs if im["ppi"]), default=None)
        if low:
            st = "WARN" if a.process in GARMENT and all(im["ppi"] >= a.min_ppi * 0.75 for im in low) else "FAIL"
            add(checks, "ppi", st, f"{len(low)} placed image(s) under {a.min_ppi} ppi; lowest {worst:.0f} ppi "
                f"({low[0]['name']} on page {low[0]['page']}).", lowest=worst)
        else:
            add(checks, "ppi", "PASS", f"{len(all_imgs)} placed image(s), lowest {worst:.0f} ppi.", lowest=worst)
        rgb = [im for im in all_imgs if im["colorspace"] in ("/DeviceRGB", "ICC-RGB", "/CalRGB")]
        if rgb and a.process in ("offset", "letterpress", "screen"):
            add(checks, "colour", "WARN" if pdfx and "X-4" in (pdfx or "") else "FAIL",
                f"{len(rgb)} RGB image(s) in a file for {a.process}"
                + (" (allowed in PDF/X-4 with an output intent; proof the conversion)." if pdfx and "X-4" in pdfx
                   else ": PDF/X-1a and most offset printers need CMYK or spot only."))
        else:
            add(checks, "colour", "PASS", "image colour spaces: " + ", ".join(sorted({str(i["colorspace"]) for i in all_imgs})))
    else:
        add(checks, "ppi", "PASS", "no placed raster images (vector only).")


# ---------------------------------------------------------------- report
def write_report(path, a, checks, info, out_dir):
    fails = [c for c in checks if c["status"] == "FAIL"]
    warns = [c for c in checks if c["status"] == "WARN"]
    verdict = "FAIL" if fails else ("WARN" if warns else "PASS")
    rep = {"file": os.path.abspath(path), "process": a.process, "size": a.size, "bleed_mm": a.bleed,
           "min_ppi": a.min_ppi, "verdict": verdict, "checks": checks, "info": info}
    stem = os.path.splitext(os.path.basename(path))[0]
    if out_dir.lower().endswith(".json"):
        # --out names the report file itself: JSON there, the .md beside it.
        jp = out_dir
        mp = os.path.splitext(out_dir)[0] + ".md"
        out_dir = os.path.dirname(os.path.abspath(out_dir))
    else:
        if os.path.exists(out_dir) and not os.path.isdir(out_dir):
            # --out names an existing non-report file: never clobber it, write next to it.
            out_dir = os.path.dirname(os.path.abspath(out_dir))
        jp = os.path.join(out_dir, f"print_check_{stem}.json")
        mp = os.path.join(out_dir, f"print_check_{stem}.md")
    os.makedirs(out_dir, exist_ok=True)
    with open(jp, "w") as f:
        json.dump(rep, f, indent=2, default=str)
    lines = [f"# Print check: {os.path.basename(path)}", "",
             f"Process **{a.process}**, trim {a.size or '?'}, bleed {a.bleed} mm, min {a.min_ppi} ppi. "
             f"Verdict: **{verdict}**", "", "| Check | Status | Detail |", "|---|---|---|"]
    for c in checks:
        lines.append(f"| {c['id']} | {c['status']} | {c['msg'].replace('|', '/')} |")
    if info.get("images"):
        lines += ["", "| Placed image | px | placed mm | ppi | colour |", "|---|---|---|---|---|"]
        for im in info["images"][:40]:
            lines.append(f"| p{im['page']} {im['name']} | {im['px'][0]}x{im['px'][1]} | "
                         f"{im['placed_mm'][0]}x{im['placed_mm'][1]} | {im['ppi']} | {im['colorspace']} |")
    with open(mp, "w") as f:
        f.write("\n".join(lines) + "\n")
    return rep, jp, mp


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("--size", help="trim size 'WxH in|mm|cm'")
    ap.add_argument("--bleed", type=float, default=None, help="bleed per side in mm (default 3 paper, 0 garment)")
    ap.add_argument("--process", default="offset", choices=PROCESSES)
    ap.add_argument("--min-ppi", type=float, default=300)
    ap.add_argument("--ink-limit", type=float, default=300, help="total area coverage %% (ask the printer)")
    ap.add_argument("--gamut-de", type=float, default=10.0, help="CIE76 shift that counts as out of gamut")
    ap.add_argument("--cmyk-profile", help="ICC profile of the press (FOGRA39/51, GRACoL...); 'none' forces the heuristic")
    ap.add_argument("--min-line-mm", type=float, default=None, help="override the process stroke minimum")
    ap.add_argument("--max-threads", type=int, default=6)
    ap.add_argument("--out", help="report folder (default: next to the file)")
    ap.add_argument("--json", action="store_true", help="print the JSON report to stdout")
    a = ap.parse_args(argv)
    if a.bleed is None:
        a.bleed = 3.0 if a.process in PAPER - {"sticker"} else (1.6 if a.process == "sticker" else 0.0)
    if not os.path.isfile(a.file):
        print(f"no such file: {a.file}", file=sys.stderr)
        return 2
    checks, info = [], {}
    try:
        if a.size:
            parse_size(a.size)
        with open(a.file, "rb") as f:
            head = f.read(5)
        if head == b"%PDF-":
            check_pdf(a.file, a, checks, info)
        else:
            check_raster(a.file, a, checks, info)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    rep, jp, mp = write_report(a.file, a, checks, info, a.out or os.path.dirname(os.path.abspath(a.file)))
    if a.json:
        print(json.dumps(rep, indent=2, default=str))
    else:
        print(f"{rep['verdict']}  {a.file}  ({a.process}, {a.size or 'no size'}, bleed {a.bleed} mm)")
        for c in checks:
            print(f"  {c['status']:<5} {c['id']:<8} {c['msg']}")
        print(f"  report: {mp}")
    return 1 if rep["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
