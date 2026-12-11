#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy", "cairosvg"]
# ///
"""Logo stress test: the checks an identity studio runs on every mark before it leaves the building.

  uv run scripts/logo_check.py logo.svg --out qa/logo
  uv run scripts/logo_check.py logo.png --tokens brand/tokens.json --photo refs/street.jpg --out qa/logo
  uv run scripts/logo_check.py mark.svg --lockup --out qa/lockup     # wide lockups: relax the 16 px rules

Renders the mark (SVG natively at every size, PNG by resampling) and writes one labelled sheet plus a report:
  sizes      16, 24, 32, 48, 64, 128, 512 px (ink fitted to the size; 16 and 32 also shown magnified)
  treatments original, one colour (solid silhouette), one colour (luminance threshold), reversed on dark,
             original on dark, on a busy photo or generated noise texture, reversed on that photo,
             and on every colour token from --tokens
  icons      favicon in a browser tab, app icon on a rounded-square mask, Android adaptive circle + safe zone

Automated signals (thresholds tuned on test marks; they flag, a human still looks at the sheet):
  legibility_16    share of edge energy (total variation) that survives at 16 px vs the 512 px master.
                   < 0.50 FAIL, < 0.70 WARN. Fine detail collapses into grey mush first.
  ink_height_16    ink height in px when the mark fills a 16 px square. < 6 px FAIL (WARN with --lockup)
  min_stroke_32    thinnest stroke at 32 px, by morphological opening. < 1.5 px WARN, < 0.75 px FAIL
  min_gap_32       narrowest counter/gap at 32 px (closing). < 1 px WARN: it fills in on screens and in print
  aspect           ink width / height. > 3.5 or < 0.3 WARN: needs a stacked lockup or symbol for square slots
  colours          flat colours covering the ink; > 4 WARN; gradient/photo texture WARN (needs a flat version)
  alpha            no transparency WARN; light/dark matte fringe on anti-aliased edges WARN (halos on dark)
  one_colour       share of the colour version's internal edges lost in one colour (best of solid/threshold).
                   > 0.50 FAIL, > 0.25 WARN: the mark relies on colour to separate its shapes
  photo_contrast   WCAG ratio of the mark (or its reversed version) vs the photo under it. < 3 WARN
  token_contrast   main ink colour vs each token background. < 3:1 noted (WCAG 1.4.11 graphics minimum)

SVG rendering order: cairosvg (needs the cairo C library; on macOS Homebrew's is found automatically),
rsvg-convert, inkscape, Playwright headless Chromium (`uv run --with playwright==1.65.3 ...`). If none work you get a
clear error; pass a PNG instead. Pin one with env NO_SLOP_SVG_RENDERER=cairosvg|rsvg-convert|inkscape|playwright.
Exit 1 on any FAIL (any WARN too with --strict).
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colorlib import contrast_ratio, de, hex_to_rgb, load_tokens, rgb_to_hex  # noqa: E402

SIZES = [16, 24, 32, 48, 64, 128, 512]
MASTER = 1024

# ---------------------------------------------------------------- SVG rendering


def svg_size(path):
    """Intrinsic (w, h) of an SVG from viewBox, else width/height, else 1:1."""
    root = ET.parse(path).getroot()
    vb = root.get("viewBox") or root.get("viewbox")
    if vb:
        p = [float(x) for x in re.split(r"[ ,]+", vb.strip())]
        if len(p) == 4 and p[2] > 0 and p[3] > 0:
            return p[2], p[3]

    def num(v):
        m = re.match(r"\s*([\d.]+)", v or "")
        return float(m.group(1)) if m else None

    w, h = num(root.get("width")), num(root.get("height"))
    return (w or 100.0, h or w or 100.0)


_CAIRO_SNIPPET = ("import sys, cairosvg; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], "
                  "output_width=int(sys.argv[3]), output_height=int(sys.argv[4]))")


class SvgRenderer:
    """Picks the first working backend once, then renders any size with it."""

    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.backend = None
        self._pw = None
        self._browser = None
        self.errors = []
        order = ("cairosvg", "cairosvg-dyld", "rsvg-convert", "inkscape", "playwright")
        forced = os.environ.get("NO_SLOP_SVG_RENDERER")  # e.g. "playwright", to test or pin one backend
        for name in ([forced] if forced else order):
            try:
                img = self._render(name, 16, 16)
                if img is not None:
                    self.backend = name
                    break
                self.errors.append(f"{name}: not installed / not applicable on this OS")
            except Exception as e:  # noqa: BLE001 - each backend fails in its own way; we report them all
                self.errors.append(f"{name}: {str(e).splitlines()[0][:160] if str(e) else type(e).__name__}")
        if not self.backend:
            raise RuntimeError("no SVG renderer worked:\n  " + "\n  ".join(self.errors) +
                               "\nFix one of: brew/apt install cairo (for cairosvg), librsvg (rsvg-convert), "
                               "inkscape; or `uv run --with playwright==1.65.3 playwright install chromium`; "
                               "or export a 1024 px PNG and pass that.")

    def _tmp(self):
        fd, p = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        return p

    def _load(self, p):
        img = Image.open(p).convert("RGBA")
        img.load()
        os.unlink(p)
        return img

    def _render(self, name, w, h):
        if name == "cairosvg":
            import cairosvg  # raises OSError when the cairo C library is missing
            out = self._tmp()
            cairosvg.svg2png(url=self.path, write_to=out, output_width=w, output_height=h)
            return self._load(out)
        if name == "cairosvg-dyld":
            # macOS: SIP and the dyld search path hide Homebrew's libcairo from pip's cairocffi
            libdirs = [d for d in ("/opt/homebrew/lib", "/usr/local/lib") if os.path.exists(os.path.join(d, "libcairo.2.dylib"))]
            if sys.platform != "darwin" or not libdirs:
                return None
            out = self._tmp()
            env = dict(os.environ, DYLD_FALLBACK_LIBRARY_PATH=":".join(libdirs))
            r = subprocess.run([sys.executable, "-c", _CAIRO_SNIPPET, self.path, out, str(w), str(h)],
                               env=env, capture_output=True, text=True, timeout=60)
            if r.returncode:
                raise RuntimeError(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "failed")
            return self._load(out)
        if name == "rsvg-convert":
            if not shutil.which("rsvg-convert"):
                return None
            out = self._tmp()
            subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), "-f", "png", "-o", out, self.path],
                           check=True, capture_output=True, timeout=60)
            return self._load(out)
        if name == "inkscape":
            if not shutil.which("inkscape"):
                return None
            out = self._tmp()
            subprocess.run(["inkscape", self.path, "--export-type=png", f"--export-filename={out}",
                            f"--export-width={w}", f"--export-height={h}"], check=True, capture_output=True, timeout=120)
            return self._load(out)
        if name == "playwright":
            if self._browser is None:
                from playwright.sync_api import sync_playwright
                self._pw = sync_playwright().start()
                self._browser = self._pw.chromium.launch(headless=True)
            page = self._browser.new_page(viewport={"width": max(w, 16), "height": max(h, 16)})
            data = base64.b64encode(open(self.path, "rb").read()).decode()
            page.set_content(f'<html><body style="margin:0;background:transparent">'
                             f'<img src="data:image/svg+xml;base64,{data}" style="display:block;width:{w}px;height:{h}px">'
                             f"</body></html>")
            page.wait_for_timeout(50)
            out = self._tmp()
            page.screenshot(path=out, omit_background=True, clip={"x": 0, "y": 0, "width": w, "height": h})
            page.close()
            return self._load(out)
        return None

    def render(self, w, h):
        return self._render(self.backend, max(1, int(w)), max(1, int(h)))

    def close(self):
        if self._browser:
            self._browser.close()
            self._pw.stop()


# ---------------------------------------------------------------- loading


class Logo:
    """Holds the master raster (RGBA, ink cropped tight) and renders the ink fitted to any square size."""

    def __init__(self, path, master=MASTER):
        self.path = path
        self.is_svg = path.lower().endswith(".svg")
        self.notes = []
        self.renderer = None
        if self.is_svg:
            self.renderer = SvgRenderer(path)
            vw, vh = svg_size(path)
            k = master / max(vw, vh)
            self.canvas = (vw * k, vh * k)
            full = self.renderer.render(round(vw * k), round(vh * k))
        else:
            full = Image.open(path)
            full = full.convert("RGBA")
            if max(full.size) < 512:
                self.notes.append(f"raster is only {full.size[0]}x{full.size[1]}: deliver the master as SVG")
        self.opaque_source = bool(np.asarray(full)[..., 3].min() > 250) and not self.is_svg
        if self.opaque_source:
            knocked = knock_out_background(full)
            if (np.asarray(knocked)[..., 3] > 8).any():
                full = knocked
            else:
                self.notes.append("opaque image is one flat colour: tested as a full-bleed square")
        a = np.asarray(full)[..., 3]
        ys, xs = np.nonzero(a > 8)
        if not len(xs):
            raise SystemExit("logo_check: the image has no visible ink")
        self.bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        self.full = full
        bw, bh = self.bbox[2] - self.bbox[0], self.bbox[3] - self.bbox[1]
        self.aspect = bw / bh
        pad = 1 - (bw * bh) / (full.size[0] * full.size[1])
        if self.is_svg and pad > 0.5:
            self.notes.append(f"{pad:.0%} of the SVG canvas is empty: tighten the viewBox so exports scale predictably")
        self.master = self.fit(512)

    def fit(self, size):
        """Ink fitted so its long side is `size` px; SVGs re-rendered natively at that size."""
        x0, y0, x1, y1 = self.bbox
        bw, bh = x1 - x0, y1 - y0
        k = size / max(bw, bh)
        tw, th = max(1, round(bw * k)), max(1, round(bh * k))
        if self.is_svg:
            fw, fh = self.full.size
            big = self.renderer.render(round(fw * k), round(fh * k))
            box = (round(x0 * k), round(y0 * k), round(x0 * k) + tw, round(y0 * k) + th)
            return big.crop(box)
        return self.full.crop(self.bbox).resize((tw, th), Image.LANCZOS)

    def close(self):
        if self.renderer:
            self.renderer.close()


def knock_out_background(img):
    """Opaque raster: estimate the ground from the border and turn it transparent (soft edge)."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.sqrt(((arr - bg) ** 2).sum(-1))
    alpha = np.clip((dist - 12) / 48, 0, 1)
    # un-blend the ground out of edge pixels so they don't carry a matte
    a3 = np.maximum(alpha[..., None], 1e-3)
    rgb = np.clip((arr - bg * (1 - a3)) / a3, 0, 255)
    rgba = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


# ---------------------------------------------------------------- image helpers


def square(img, size, fill=(0, 0, 0, 0), pad=0.0):
    """Paste img centred in a size x size square; pad = fraction of the side kept empty on each edge."""
    inner = max(1, round(size * (1 - 2 * pad)))
    if max(img.size) != inner:
        k = inner / max(img.size)
        img = img.resize((max(1, round(img.size[0] * k)), max(1, round(img.size[1] * k))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), fill)
    out.alpha_composite(img, ((size - img.size[0]) // 2, (size - img.size[1]) // 2))
    return out


def on(img, bg):
    base = Image.new("RGBA", img.size, bg if isinstance(bg, tuple) else hex_to_rgb(bg) + (255,))
    base.alpha_composite(img)
    return base


def solid(img, rgb):
    a = img.getchannel("A")
    out = Image.new("RGBA", img.size, tuple(rgb) + (0,))
    out.putalpha(a)
    return out


def lum(arr_rgb):
    a = arr_rgb.astype(np.float32) / 255.0
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def tv(x):
    return float(np.abs(np.diff(x, axis=0)).sum() + np.abs(np.diff(x, axis=1)).sum())


def grad(x):
    gx = np.zeros_like(x)
    gy = np.zeros_like(x)
    gx[:, 1:] = np.abs(np.diff(x, axis=1))
    gy[1:, :] = np.abs(np.diff(x, axis=0))
    return np.maximum(gx, gy)


def otsu(values):
    hist, edges = np.histogram(values, bins=256, range=(0, 1))
    hist = hist.astype(np.float64)
    w = np.cumsum(hist)
    m = np.cumsum(hist * np.arange(256))
    total, mt = w[-1], m[-1]
    w1 = total - w
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mt * w - m * total) ** 2 / (w * w1)
    between[~np.isfinite(between)] = 0
    return (int(np.argmax(between)) + 0.5) / 256


# ---------------------------------------------------------------- morphology (numpy, octagonal element)


def _shift_stack(m, diag):
    p = np.pad(m, 1, mode="constant", constant_values=False)
    h, w = m.shape
    views = [p[1:h + 1, 1:w + 1], p[0:h, 1:w + 1], p[2:h + 2, 1:w + 1], p[1:h + 1, 0:w], p[1:h + 1, 2:w + 2]]
    if diag:
        views += [p[0:h, 0:w], p[0:h, 2:w + 2], p[2:h + 2, 0:w], p[2:h + 2, 2:w + 2]]
    return views


def erode(m, r):
    for i in range(r):
        v = _shift_stack(m, i % 2 == 1)
        m = np.logical_and.reduce(v)
    return m


def dilate(m, r):
    for i in range(r):
        v = _shift_stack(m, i % 2 == 1)
        m = np.logical_or.reduce(v)
    return m


def thinnest(mask, unit, widths=(0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0), roi=None):
    """Smallest width (in output px, `unit` mask px each) whose opening removes a real share of the shape.

    Opening by radius r deletes every part thinner than ~2r. Corners also lose slivers, but those grow
    smoothly with r; a stroke vanishes all at once, so we look for a jump in removed area.
    roi (a pair of slices) limits the area count to the logo's own frame, for masks padded with open space."""
    region = mask[roi] if roi is not None else mask
    area = region.sum()
    if area == 0:
        return None
    prev = 0.0
    for w in widths:
        r = max(1, round(w * unit / 2))
        opened = dilate(erode(mask, r), r)
        lost_m = mask & ~opened
        lost = float((lost_m[roi] if roi is not None else lost_m).sum()) / area
        if lost - prev >= 0.02 or lost >= 0.06:
            return w
        prev = lost
    return None


# ---------------------------------------------------------------- textures


def noise_texture(size, seed=7):
    """Busy stand-in for a photo: multi-octave colour noise, stripes and blocks (deterministic)."""
    rng = np.random.default_rng(seed)
    w, h = size
    acc = np.zeros((h, w, 3), np.float32)
    for octave, amp in ((4, 0.45), (9, 0.3), (23, 0.18), (61, 0.12)):
        small = (rng.random((octave, octave, 3)) * 255).astype(np.uint8)
        acc += np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC), np.float32) * amp
    yy, xx = np.mgrid[0:h, 0:w]
    acc += (((xx + yy) // 14) % 2)[..., None] * 40.0 - 20
    img = Image.fromarray(np.clip(acc / 1.05, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for _ in range(40):
        x, y = rng.integers(0, w), rng.integers(0, h)
        s = rng.integers(8, max(9, w // 6))
        d.rectangle([x, y, x + s, y + s // 2], fill=tuple(int(v) for v in rng.integers(0, 255, 3)))
    return img.filter(ImageFilter.GaussianBlur(0.6)).convert("RGBA")


# ---------------------------------------------------------------- signals


def ink_colours(img):
    arr = np.asarray(img)
    opaque = arr[arr[..., 3] > 230][:, :3]
    if len(opaque) == 0:
        return [], False
    q = (opaque >> 4).astype(np.int32)
    keys = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    uniq, inv, counts = np.unique(keys, return_inverse=True, return_counts=True)
    order = np.argsort(-counts)
    share = counts[order] / counts.sum()
    flat = []
    for idx, s in zip(order, share):
        if s < 0.005:
            break
        hx = rgb_to_hex(opaque[inv == idx].mean(0))
        for j, (h2, s2) in enumerate(flat):  # JPEG noise and bin edges split one ink into near-twins
            if de(hx, h2) < 6:
                flat[j] = (h2, s2 + float(s))
                break
        else:
            flat.append((hx, float(s)))
    cum = np.cumsum(share)
    bins95 = int(np.searchsorted(cum, 0.95) + 1)
    # flat artwork needs a handful of 4-bit bins for 95% of its opaque pixels; gradients and textures need many
    gradient = bins95 > 12 or (len(flat) > 0 and sum(s for _, s in flat) < 0.85)
    return flat, gradient


def alpha_fringe(img):
    """Mean luminance offset of semi-transparent edge pixels vs nearby opaque ink (+ = light matte)."""
    arr = np.asarray(img).astype(np.float32)
    a = arr[..., 3] / 255
    L = lum(arr[..., :3])
    opaque = (a > 0.95).astype(np.float32)
    k = 5

    def box(x):
        p = np.pad(x, k, mode="edge")
        c = p.cumsum(0).cumsum(1)
        s = c[2 * k:, 2 * k:] - c[:-2 * k, 2 * k:] - c[2 * k:, :-2 * k] + c[:-2 * k, :-2 * k]
        return s[:x.shape[0], :x.shape[1]]

    near = box(L * opaque) / np.maximum(box(opaque), 1e-3)
    edge = (a > 0.15) & (a < 0.85) & (box(opaque) > 0)
    if edge.sum() < 20:
        return 0.0, float(((a > 0.04) & (a < 0.96)).sum()) / max(1, (a > 0.04).sum())
    semi = float(((a > 0.04) & (a < 0.96)).sum()) / max(1, (a > 0.04).sum())
    return float((L[edge] - near[edge]).mean()), semi


def maxf(x, r=2):
    """Max filter, so an edge that moved a pixel or two still counts as kept."""
    p = np.pad(x, r, mode="edge")
    h, w = x.shape
    out = x.copy()
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out = np.maximum(out, p[dy:dy + h, dx:dx + w])
    return out


def one_colour_loss(master):
    """How much of the colour version's edge structure each one-colour version keeps."""
    arr = np.asarray(on(master, (255, 255, 255, 255)).filter(ImageFilter.BoxBlur(1)))
    Lc = lum(arr[..., :3])
    Ec = grad(Lc)
    a = np.asarray(master.filter(ImageFilter.BoxBlur(1)))[..., 3].astype(np.float32) / 255
    Es = maxf(grad(a))
    total = Ec.sum() + 1e-6
    lost_solid = float(np.maximum(0, Ec - Es).sum() / total)
    t = otsu(Lc[a > 0.5]) if (a > 0.5).sum() > 50 else 0.5
    thr = ((Lc < t) & (a > 0.5)).astype(np.float32)
    thr_img = Image.fromarray((thr * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(1))
    Et = maxf(grad(np.asarray(thr_img, np.float32) / 255))
    lost_thr = float(np.maximum(0, Ec - Et).sum() / total)
    return lost_solid, lost_thr, t


def weighted_ink(img):
    arr = np.asarray(img).astype(np.float32)
    a = arr[..., 3] / 255
    if a.sum() == 0:
        return (0, 0, 0)
    return tuple((arr[..., :3] * a[..., None]).sum((0, 1)) / a.sum())


def analyse(logo, photo=None, tokens=None, lockup=False, dark="#141414"):
    res = {"file": logo.path, "notes": list(logo.notes), "signals": {}, "verdicts": []}
    sig = res["signals"]
    verdicts = res["verdicts"]

    def verdict(level, key, msg):
        verdicts.append({"level": level, "signal": key, "message": msg})

    master = logo.master
    # legibility at 16: TV of the native 16 px render (upscaled) vs the 256 px render
    ref = square(logo.fit(256), 256)
    ref_l = lum(np.asarray(on(ref, (255, 255, 255, 255)))[..., :3])
    for s in (16, 24, 32):
        small = square(logo.fit(s), s)
        up = on(small, (255, 255, 255, 255)).resize((256, 256), Image.BILINEAR)
        ratio = min(1.0, tv(lum(np.asarray(up)[..., :3])) / max(tv(ref_l), 1e-6))
        sig[f"legibility_{s}"] = round(ratio, 3)
    leg = sig["legibility_16"]
    if leg < 0.5:
        verdict("WARN" if lockup else "FAIL", "legibility_16", f"only {leg:.0%} of the edge detail survives at 16 px: draw a simplified small-size mark")
    elif leg < 0.7:
        verdict("WARN", "legibility_16", f"{leg:.0%} of the edge detail survives at 16 px: check the magnified favicon")
    f16 = logo.fit(16)
    ink_h = f16.size[1] if logo.aspect >= 1 else f16.size[0]
    sig["ink_short_side_16"] = ink_h
    if ink_h < 6:
        verdict("WARN" if lockup else "FAIL", "ink_height_16",
                f"in a 16 px square the mark is {ink_h} px on its short side: use the symbol alone for favicons/avatars")

    # stroke and gap at 32 px, measured on an 8x supersampled mask
    unit = 8
    # symbols: 32 px on the long side (favicon@2x); lockups: 32 px tall (a site header logo)
    stretch = max(logo.aspect, 1 / logo.aspect) if lockup else 1.0
    big = logo.fit(round(32 * unit * stretch))
    mask = np.asarray(big)[..., 3] > 127
    ms = thinnest(np.pad(mask, unit * 2), unit)
    sig["min_stroke_32"] = ms if ms is not None else ">6"
    if ms is not None and ms < 0.75:
        verdict("FAIL", "min_stroke_32", f"thinnest stroke is ~{ms} px at 32 px: it will vanish; thicken to 1.5 px+ at 32")
    elif ms is not None and ms < 1.5:
        verdict("WARN", "min_stroke_32", f"thinnest stroke is ~{ms} px at 32 px (< 1.5): thicken it or make a small-size cut")
    # Gaps: the space outside the frame is open background, not ink. Padding the inverted mask with False
    # made the frame edge a wall, so the open corners beside a pill or circle read as a hairline gap.
    # Pad with True wider than the largest opening, and count only what is lost inside the frame.
    gp = unit * 4
    inv = np.pad(~mask, gp, constant_values=True)
    roi = (slice(gp, gp + mask.shape[0]), slice(gp, gp + mask.shape[1]))
    mg = thinnest(inv, unit, widths=(0.5, 0.75, 1.0, 1.5, 2.0, 3.0), roi=roi)
    sig["min_gap_32"] = mg if mg is not None else ">3"
    if mg is not None and mg < 1.0:
        verdict("WARN", "min_gap_32", f"narrowest gap/counter is ~{mg} px at 32 px: it will fill in (ink traps, open the counter)")

    sig["aspect"] = round(logo.aspect, 2)
    if (logo.aspect > 3.5 or logo.aspect < 0.3) and not lockup:
        verdict("WARN", "aspect", f"aspect {logo.aspect:.2f}: square slots (avatar, app icon) need a stacked lockup or the symbol")

    flat, gradient = ink_colours(master)
    sig["colours"] = [{"hex": h, "share": round(s, 3)} for h, s in flat[:8]]
    sig["colour_count"] = len(flat)
    sig["gradient_or_texture"] = gradient
    if gradient:
        verdict("WARN", "colours", "gradient or texture in the ink: deliver a flat version for 1-colour print, embroidery and favicons")
    elif len(flat) > 4:
        verdict("WARN", "colours", f"{len(flat)} flat colours: costly to print and hard to reduce; aim for 1-3")

    fringe, semi = alpha_fringe(master)
    sig["has_transparency"] = not logo.opaque_source
    sig["semi_transparent_share"] = round(semi, 3)
    sig["edge_matte_offset"] = round(fringe, 3)
    if logo.opaque_source:
        verdict("WARN", "alpha", "no transparency in the source: background was knocked out for testing; deliver SVG or transparent PNG")
    elif abs(fringe) > 0.18:
        kind = "light (white halo on dark grounds)" if fringe > 0 else "dark (dirty edge on light grounds)"
        verdict("WARN", "alpha", f"edges carry a {kind} matte: re-export with a transparent background")

    ls, lt, thr = one_colour_loss(master)
    best = min(ls, lt)
    sig["one_colour_loss_solid"] = round(ls, 3)
    sig["one_colour_loss_threshold"] = round(lt, 3)
    if best > 0.5:
        verdict("FAIL", "one_colour", f"one-colour versions lose {best:.0%} of the internal edges: the mark leans on colour; "
                                     "draw a 1-colour cut with knock-out gaps")
    elif best > 0.25:
        verdict("WARN", "one_colour", f"one-colour versions lose {best:.0%} of the internal edges: check the 1-colour cells")

    ink = weighted_ink(master)
    main_hex = flat[0][0] if flat else rgb_to_hex(ink)
    sig["main_ink"] = main_hex
    sig["dark_ground"] = dark
    sig["original_on_dark"] = round(contrast_ratio(hex_to_rgb(main_hex), hex_to_rgb(dark)), 2)

    ph = photo.resize((512, 512)) if photo else noise_texture((512, 512))
    placed = square(master, 512, pad=0.18)
    pa = np.asarray(placed)[..., 3] > 127
    under = np.asarray(ph.convert("RGB"))[pa].mean(0) if pa.any() else np.array([128, 128, 128])
    c_orig = contrast_ratio(ink, under)
    c_rev = contrast_ratio((255, 255, 255), under)
    sig["photo_contrast_original"] = round(c_orig, 2)
    sig["photo_contrast_reversed"] = round(c_rev, 2)
    sig["photo_source"] = "photo" if photo else "generated noise"
    if max(c_orig, c_rev) < 3:
        verdict("WARN", "photo_contrast", f"on the busy ground the mark reaches only {max(c_orig, c_rev):.1f}:1: "
                                         "define a holding shape, scrim or placement rule for photos")

    if tokens:
        rows = []
        for name, hx in tokens.items():
            r = contrast_ratio(hex_to_rgb(main_hex), hex_to_rgb(hx))
            rows.append({"token": name, "hex": hx, "contrast": round(r, 2), "ok": r >= 3})
        sig["token_contrast"] = rows
        weak = [r["token"] for r in rows if not r["ok"]]
        if weak:
            res["notes"].append(f"main ink {main_hex} is under 3:1 on: {', '.join(weak)} (use the reversed or 1-colour version there)")

    # Android adaptive icon: largest mark size (share of the 72 dp visible tile) that stays in the 66 dp safe circle
    a = np.asarray(square(master, 256))[..., 3] > 127
    yy, xx = np.nonzero(a)
    rmax = np.sqrt(((xx - 127.5) ** 2 + (yy - 127.5) ** 2).max()) / 256 if len(xx) else 0.5
    sig["android_max_mark_share"] = round((66 / 72) / (2 * rmax), 3) if rmax else None
    res["result"] = "FAIL" if any(v["level"] == "FAIL" for v in verdicts) else (
        "WARN" if any(v["level"] == "WARN" for v in verdicts) else "PASS")
    return res, ph


# ---------------------------------------------------------------- sheet


def font(size):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def build_sheet(logo, res, photo, tokens, out_path, dark="#141414"):
    f12, f14, f18, f22 = font(12), font(14), font(18), font(22)
    W, pad, cell = 1600, 32, 200
    master = logo.master
    sig = res["signals"]
    rows_h = []
    sheet = Image.new("RGBA", (W, 4000), (246, 246, 244, 255))
    d = ImageDraw.Draw(sheet)
    y = pad
    d.text((pad, y), f"Logo stress test: {os.path.basename(logo.path)}   result {res['result']}", fill="#111", font=f22)
    y += 44

    def label(x, yy, text, sub=None):
        d.text((x, yy), text, fill="#222", font=f14)
        if sub:
            d.text((x, yy + 18), sub, fill="#666", font=f12)

    # row 1: real-pixel size ladder
    d.text((pad, y), "Sizes at real pixels (ink fitted to the square)", fill="#111", font=f18)
    y += 30
    x = pad
    for s in SIZES:
        img = square(logo.fit(s), s)
        box = max(s, 40)
        sheet.alpha_composite(on(img, (255, 255, 255, 255)) if s < 512 else on(img.resize((256, 256), Image.LANCZOS), (255, 255, 255, 255)),
                              (x, y + (0 if s < 512 else 0)))
        label(x, y + min(box, 256) + 6, f"{s}px" + (" (shown 256)" if s == 512 else ""))
        x += min(box, 256) + 24
    y += 256 + 40

    # row 2: 16 and 32 magnified
    d.text((pad, y), "16 px and 32 px magnified (nearest neighbour): what a favicon really shows", fill="#111", font=f18)
    y += 30
    x = pad
    for s, mag in ((16, 12), (24, 8), (32, 6)):
        img = on(square(logo.fit(s), s), (255, 255, 255, 255)).resize((s * mag, s * mag), Image.NEAREST)
        sheet.alpha_composite(img, (x, y))
        label(x, y + s * mag + 6, f"{s}px x{mag}", f"edge detail kept {sig.get(f'legibility_{s}', 0):.0%}")
        x += s * mag + 30
        img = on(square(solid(logo.fit(s), (17, 17, 17)), s), (255, 255, 255, 255)).resize((s * mag, s * mag), Image.NEAREST)
        sheet.alpha_composite(img, (x, y))
        label(x, y + s * mag + 6, f"{s}px one colour")
        x += s * mag + 40
    y += 192 + 50

    # row 3: treatments
    d.text((pad, y), "Treatments", fill="#111", font=f18)
    y += 30
    fitted = square(master, cell, pad=0.12)
    arr = np.asarray(on(master, (255, 255, 255, 255)))
    L = lum(arr[..., :3])
    a = np.asarray(master)[..., 3] > 127
    t = otsu(L[a]) if a.sum() > 50 else 0.5
    thr = Image.fromarray(np.where((L < t) & a, 255, 0).astype(np.uint8))
    thr_img = Image.new("RGBA", master.size, (17, 17, 17, 0))
    thr_img.putalpha(thr)
    ph = photo
    tiles = [
        ("original", on(fitted, (255, 255, 255, 255)), None),
        ("one colour: solid", on(square(solid(master, (17, 17, 17)), cell, pad=0.12), (255, 255, 255, 255)),
         f"loses {sig['one_colour_loss_solid']:.0%} of edges"),
        ("one colour: threshold", on(square(thr_img, cell, pad=0.12), (255, 255, 255, 255)),
         f"loses {sig['one_colour_loss_threshold']:.0%} of edges"),
        ("reversed on dark", on(square(solid(master, (250, 250, 248)), cell, pad=0.12), dark), None),
        ("original on dark", on(fitted, dark), f"{sig['original_on_dark']}:1 main ink"),
        (f"on {sig['photo_source']}", Image.alpha_composite(ph.resize((cell, cell)), fitted),
         f"{sig['photo_contrast_original']}:1"),
        ("reversed on it", Image.alpha_composite(ph.resize((cell, cell)), square(solid(master, (255, 255, 255)), cell, pad=0.12)),
         f"{sig['photo_contrast_reversed']}:1"),
    ]
    x = pad
    for name, img, sub in tiles:
        if x + cell > W - pad:
            x = pad
            y += cell + 50
        sheet.alpha_composite(img, (x, y))
        label(x, y + cell + 6, name, sub)
        x += cell + 20
    y += cell + 56

    if tokens:
        d.text((pad, y), "On brand token grounds (main ink contrast)", fill="#111", font=f18)
        y += 30
        x = pad
        small = 140
        tc = {r["token"]: r for r in sig.get("token_contrast", [])}
        for name, hx in list(tokens.items())[:20]:
            if x + small > W - pad:
                x = pad
                y += small + 50
            sheet.alpha_composite(on(square(master, small, pad=0.14), hx), (x, y))
            r = tc.get(name)
            label(x, y + small + 6, name[:20], f"{hx} {r['contrast']}:1" + ("" if r["ok"] else " LOW") if r else hx)
            x += small + 16
        y += small + 56

    # icons
    d.text((pad, y), "Favicon and app icon", fill="#111", font=f18)
    y += 30
    x = pad
    tab = Image.new("RGBA", (300, 44), (222, 224, 228, 255))
    td = ImageDraw.Draw(tab)
    td.rounded_rectangle([8, 6, 292, 44], radius=8, fill=(255, 255, 255, 255))
    tab.alpha_composite(on(square(logo.fit(16), 16), (255, 255, 255, 255)), (20, 18))
    td.text((46, 18), "Brand | Home", fill="#333", font=f14)
    sheet.alpha_composite(tab.resize((600, 88), Image.NEAREST), (x, y))
    label(x, y + 96, "browser tab, 16 px favicon (shown x2)")
    x += 640
    icon_bg = (255, 255, 255, 255)
    if tokens:
        icon_bg = hex_to_rgb(list(tokens.values())[0]) + (255,)
    size = 180
    ic = on(square(master, size, pad=0.2), icon_bg)
    m = rounded_mask(size, round(size * 0.2237))
    ic.putalpha(m)
    sheet.alpha_composite(ic, (x, y))
    label(x, y + size + 6, "app icon, rounded mask", "mark at 60% of the tile")
    x += size + 40
    share = sig.get("android_max_mark_share") or 0.6
    ad = on(square(master, size, pad=max(0.0, (1 - min(share, 0.9)) / 2)), icon_bg)
    cm = Image.new("L", (size, size), 0)
    ImageDraw.Draw(cm).ellipse([0, 0, size - 1, size - 1], fill=255)
    ad.putalpha(cm)
    sheet.alpha_composite(ad, (x, y))
    r, c = size * (66 / 72) / 2, size / 2  # 66 dp safe circle inside the 72 dp visible mask
    d.ellipse([x + c - r, y + c - r, x + c + r, y + c + r], outline=(230, 60, 60, 255), width=1)
    label(x, y + size + 6, "Android circle, red = 66dp safe", f"mark max {share:.0%} of tile")
    x += size + 40
    big = on(square(master, 256, pad=0.18), icon_bg)
    big.putalpha(rounded_mask(256, round(256 * 0.2237)))
    sheet.alpha_composite(big, (x, y))
    label(x, y + 262, "1024 master (shown 256)")
    y += 300

    # report block
    d.text((pad, y), "Signals", fill="#111", font=f18)
    y += 28
    lines = [f"legibility 16/24/32: {sig['legibility_16']:.2f} / {sig['legibility_24']:.2f} / {sig['legibility_32']:.2f}",
             f"min stroke @32: {sig['min_stroke_32']} px   min gap @32: {sig['min_gap_32']} px   short side @16: {sig['ink_short_side_16']} px",
             f"aspect {sig['aspect']}   flat colours {sig['colour_count']}   gradient/texture {sig['gradient_or_texture']}   "
             f"transparency {sig['has_transparency']}   edge matte {sig['edge_matte_offset']:+.2f}"]
    for v in res["verdicts"]:
        lines.append(f"{v['level']}  {v['message']}")
    for n in res["notes"]:
        lines.append(f"note  {n}")
    for ln in lines:
        col = "#b00020" if ln.startswith("FAIL") else ("#8a5a00" if ln.startswith("WARN") else "#222")
        d.text((pad, y), ln, fill=col, font=f14)
        y += 22
    y += pad
    sheet = sheet.crop((0, 0, W, y))
    sheet.convert("RGB").save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logo", help="SVG (preferred) or PNG")
    ap.add_argument("--out", required=True, help="output folder for sheet.png and report.json")
    ap.add_argument("--tokens", help="tokens file (json/css) to test the mark on each colour")
    ap.add_argument("--all-tokens", action="store_true",
                    help="test every colour in --tokens (default: only ground-like names: bg, surface, ground, paper...)")
    ap.add_argument("--photo", help="a real photo in the brand's style for the busy-ground test")
    ap.add_argument("--dark", default=None, help="dark ground hex for the reversed test (default: darkest token or #141414)")
    ap.add_argument("--lockup", action="store_true", help="the file is a wide lockup, not the symbol")
    ap.add_argument("--strict", action="store_true", help="exit 1 on WARN too")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    tokens = load_tokens(a.tokens) if a.tokens else None
    if tokens and not a.all_tokens:
        grounds = {k: v for k, v in tokens.items()
                   if re.search(r"(^|[.\-_])(bg|background|surface|ground|paper|canvas|base|accent-fill)($|[.\-_])", k)}
        tokens = grounds or dict(list(tokens.items())[:12])
    dark = a.dark
    if not dark:
        dark = min(tokens.values(), key=lambda h: sum(hex_to_rgb(h))) if tokens else "#141414"
        if sum(hex_to_rgb(dark)) > 200:
            dark = "#141414"
    try:
        logo = Logo(a.logo)
    except RuntimeError as e:
        print(f"logo_check: {e}", file=sys.stderr)
        return 2
    try:
        photo = Image.open(a.photo).convert("RGBA") if a.photo else None
        res, ph = analyse(logo, photo, tokens, a.lockup, dark)
        res["renderer"] = logo.renderer.backend if logo.renderer else "raster"
        sheet = build_sheet(logo, res, ph, tokens, os.path.join(a.out, "sheet.png"), dark)
    finally:
        logo.close()
    json.dump(res, open(os.path.join(a.out, "report.json"), "w"), indent=2)
    s = res["signals"]
    print(f"logo_check {a.logo}  renderer={res['renderer']}")
    print(f"  legibility_16 {s['legibility_16']:.2f}  _24 {s['legibility_24']:.2f}  _32 {s['legibility_32']:.2f}")
    print(f"  min_stroke_32 {s['min_stroke_32']}  min_gap_32 {s['min_gap_32']}  short_side_16 {s['ink_short_side_16']}px  aspect {s['aspect']}")
    print(f"  colours {s['colour_count']} {[c['hex'] for c in s['colours'][:5]]}  gradient {s['gradient_or_texture']}  "
          f"transparency {s['has_transparency']}  edge_matte {s['edge_matte_offset']:+.2f}")
    print(f"  one_colour_loss solid {s['one_colour_loss_solid']:.2f} threshold {s['one_colour_loss_threshold']:.2f}  "
          f"photo {s['photo_contrast_original']}:1 / reversed {s['photo_contrast_reversed']}:1")
    for v in res["verdicts"]:
        print(f"  {v['level']}  {v['signal']}: {v['message']}")
    for n in res["notes"]:
        print(f"  note  {n}")
    print(f"RESULT: {res['result']}   sheet {sheet}")
    if res["result"] == "FAIL" or (a.strict and res["result"] == "WARN"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
