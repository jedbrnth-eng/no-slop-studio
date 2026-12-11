#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""No-Slop Studio QA gate. Nothing gets shown until this passes.

Usage:
  python3 qa_gate.py <file-or-dir> [...] [--display 1080x1350] [--min-scale 2]
                     [--tokens brand/tokens.json] [--sold] [--allow-violet] [--out qa/]

Checks per image (PNG/JPG/WEBP):
  resolution   FAIL when the long edge is below --min-long (default 1440) or, with --display WxH,
               below min-scale x the display size (default 2x; use 1 for exact-size exports)
  upscale      FAIL when the image looks upscaled: the radial FFT power spectrum (centre crop, up to 1024 px)
               drops 0.6 log10 below its fitted power-law slope at frequency fc; estimate = 0.5/fc.
               FAIL at >=1.3x, WARN at 1.15-1.3x (heavy blur or soft focus reads as upscaled too).
               WARN only (never FAIL) on flat/graphic art, --ui, and frames with too little texture
               to estimate (texture_share < 0.15: flat dark pages, blank walls, denoised renders).
               With --ui, or on a flat/graphic image (50%+ of neighbouring pixels exactly equal: UI, flat
               vector art, type on a solid field), the test is unreliable (crisp type and flat fills hold
               little mid-band power), so >=1.15x is a WARN with the reason, never a FAIL
  violet/neon  WARN when >12% of pixels are AI-default violet/blue-violet, or >8% are neon
               (very high saturation and value); skip with --allow-violet when the brand really uses it
  pure-black   WARN when >25% of pixels are #000-ish (use a tinted near-black)
  palette      with --tokens: WARN when any of the 4 dominant colours (5%+ of the frame) is more than
               18 CIEDE2000 (0-100 scale, same as brand_check.py) from every brand token
  alpha        PNG with alpha: WARN when semi-transparent pixels (alpha 9-246) exceed 3% of the count of
               solid pixels (alpha 247+); a cheap proxy for soft or haloed cut-out edges
  text         if tesseract is installed: WARN when generated art contains OCR-readable text
  provenance   with --sold: FAIL unless provenance.json next to the file lists this file's sha256
  filename     WARN on spaces or characters outside [A-Za-z0-9._-]

Extra flags: [--generated] [--ui] [--no-slop] [--no-ocr] [--json-only]

Slop signals (scripts/slop_signals.py; WARN unless noted, each with a reason and the anti-slop fix; --no-slop skips):
  gradient-bg  smooth violet/blue/pink ramp over 30%+ of the frame (skipped with --allow-violet)
  glow         soft orb/bloom with a wide smooth falloff in an otherwise textureless frame
  grain        'AI plastic': almost no fine texture in mid-tone shading; the grain score is in the report
               (INFO with --ui, where smooth surfaces are expected)
  banding      stepped gradient with long flat runs and no dither
  centre       subject centroid within 2% of centre AND left-right mirror similarity 0.85+
  card-grid    three equal cards in a row (the median feature grid), from vertical edge lines
  pure-white   30%+ of the frame is #fff
  house-default 35%+ warm oatmeal/parchment field (the Claude-style 'tasteful AI' look), clay accent noted
  jpeg-blocks  visible 8x8 compression grid
  sharpen-halo rings on both sides of clean edges (over-sharpened)
  gibberish    tesseract finds confident letter strings that are not words: fake lettering.
               FAIL with --generated, else WARN

stdout ends with one JSON line: {"qa_gate": {"files": n, "PASS": n, "WARN": n, "FAIL": n, "status": ...}, ...}
(counts are per file, by worst level). --json-only prints just that line.
Writes <out>/qa_report.json and qa_report.md. Exit code 1 if any FAIL.
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from colorlib import de, rgb_to_hex, load_tokens  # noqa: E402
import slop_signals  # noqa: E402

Image.MAX_IMAGE_PIXELS = 200_000_000  # big scans are fine; still guards against decompression bombs

EXTS = {".png", ".jpg", ".jpeg", ".webp"}


# CIEDE2000 on colorlib's 0-100 scale; matches brand_check.py's off-brand threshold.
PALETTE_DE_MAX = 18.0


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gray(img, max_side=1600):
    g = img.convert("L")
    if max(g.size) > max_side:
        s = max_side / max(g.size)
        g = g.resize((max(1, int(g.width * s)), max(1, int(g.height * s))), Image.LANCZOS)
    return np.asarray(g, dtype=np.float64)


def upscale_factor(img):
    """Estimate how much an image was enlarged (or how soft it is), from its frequency spectrum.
    Fit the power-law slope of the radial spectrum on the 0.04-0.16 cycles/px band, extrapolate it,
    and find the frequency fc where real power falls 0.6 log10 below the extrapolation. An image
    enlarged by s loses its detail above ~0.5/s, so s ~= 0.5/fc. Returns 1.0 when no cut-off
    appears before 0.45. Heavy lens blur or a soft focus reads as upscaled too: both mean the
    pixels hold less detail than their count suggests."""
    g = np.asarray(img.convert("L"), dtype=np.float64)
    h, w = g.shape
    n = min(h, w, 1024)
    if n < 256:
        return 1.0
    y0, x0 = (h - n) // 2, (w - n) // 2
    c = g[y0:y0 + n, x0:x0 + n]
    c = c - c.mean()
    win = np.outer(np.hanning(n), np.hanning(n))
    P = np.abs(np.fft.fftshift(np.fft.fft2(c * win))) ** 2
    yy, xx = np.indices(P.shape)
    r = np.hypot(yy - n / 2, xx - n / 2) / n
    edges = np.arange(0.04, 0.5, 0.01)
    fs, ps = [], []
    for lo in edges:
        m = (r >= lo) & (r < lo + 0.01)
        if m.any():
            fs.append(lo + 0.005)
            ps.append(np.log10(P[m].mean() + 1e-12))
    fs, ps = np.array(fs), np.array(ps)
    fit = (fs >= 0.04) & (fs <= 0.16)
    if fit.sum() < 4:
        return 1.0
    k, b = np.polyfit(np.log10(fs[fit]), ps[fit], 1)
    deficit = (k * np.log10(fs) + b) - ps
    for f, d in zip(fs, deficit):
        if f > 0.16 and d > 0.6:
            return round(max(1.0, 0.5 / f), 2)
    return 1.0


# Share of exactly-flat neighbour pairs above which an image counts as flat/graphic (UI, vector art).
# Photos, renders and upscaled photos sit near 0-0.1; UI screenshots and flat art at 0.5-1.0.
FLAT_GRAPHIC = 0.5


def flat_share(img):
    """Share of pixels (centre crop, up to 1024 px) whose right and lower neighbours have exactly the
    same RGB. High on UI, flat vector art and type on solid fields; near zero on photos, even upscaled
    ones (interpolation never leaves exact plateaus in textured content)."""
    a = np.asarray(img.convert("RGB"), dtype=np.int16)
    h, w, _ = a.shape
    n = min(h, w, 1024)
    if n < 2:
        return 0.0
    y0, x0 = (h - n) // 2, (w - n) // 2
    c = a[y0:y0 + n, x0:x0 + n]
    dy = np.abs(np.diff(c, axis=0))[:, :-1].max(axis=2)
    dx = np.abs(np.diff(c, axis=1))[:-1].max(axis=2)
    return float(((dx == 0) & (dy == 0)).mean())


# Share of textured pixels (see texture_share) below which the upscale estimate is not trusted:
# flat dark pages, blank walls and denoised renders sit near 0-0.15, photos (upscaled or not) near 0.6-0.95.
LOW_TEXTURE = 0.15


def texture_share(img, width=512, thresh=3.0):
    """Share of pixels with a visible luminance step (gradient >= thresh levels) after scaling to `width`
    px wide. Measured at a coarse scale so upscaling (which only removes fine detail) barely moves it,
    while near-featureless frames (dark pages, walls, denoised renders) read near zero: there the
    spectrum's 'cut-off' is just compression and noise floor, not lost detail."""
    g = img.convert("L")
    if g.width > width:
        g = g.resize((width, max(1, round(g.height * width / g.width))), Image.LANCZOS)
    a = np.asarray(g, dtype=np.float64)
    if a.shape[0] < 2 or a.shape[1] < 2:
        return 0.0
    gx = np.abs(np.diff(a, axis=1))[:-1]
    gy = np.abs(np.diff(a, axis=0))[:, :-1]
    return float((np.hypot(gx, gy) >= thresh).mean())


def hsv_stats(img):
    small = img.convert("RGB")
    small.thumbnail((400, 400))
    hsv = np.asarray(small.convert("HSV"), dtype=np.float64)
    hue = hsv[..., 0] * 360 / 255
    sat = hsv[..., 1] / 255
    val = hsv[..., 2] / 255
    n = hue.size
    violet = ((hue >= 245) & (hue <= 295) & (sat > 0.35) & (val > 0.3)).sum() / n
    neon = ((sat > 0.85) & (val > 0.9)).sum() / n
    rgb = np.asarray(small, dtype=np.float64)
    black = (rgb.max(axis=2) < 8).sum() / n
    return violet, neon, black


def dominant(img, n=4):
    small = img.convert("RGB")
    small.thumbnail((200, 200))
    q = small.quantize(n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts) or 1
    return [(rgb_to_hex(pal[i * 3:i * 3 + 3]), c / total) for c, i in counts]


def alpha_fringe(img):
    if img.mode not in ("RGBA", "LA") and "transparency" not in img.info:
        return None
    a = np.asarray(img.convert("RGBA"))[..., 3]
    semi = (a > 8) & (a < 247)
    solid = a >= 247
    if solid.sum() == 0:
        return None
    return semi.sum() / max(1, solid.sum())


def ocr_text(path):
    """Readable words (conf 85+, 4+ letters), or None without tesseract. Kept for callers of the old API."""
    words = slop_signals.ocr_words(path)
    return None if words is None else slop_signals.readable_words(words)


def check(path, args, tokens):
    res = {"file": path, "checks": []}

    def add(name, level, msg):
        res["checks"].append({"check": name, "level": level, "msg": msg})

    try:
        img = Image.open(path)
        img.load()
    except Exception as e:
        add("open", "FAIL", f"cannot open: {e}")
        return res
    w, h = img.size
    res["size"] = [w, h]
    long_edge = max(w, h)

    # resolution
    if args.display:
        dw, dh = (int(x) for x in args.display.lower().split("x"))
        need_w, need_h = dw * args.min_scale, dh * args.min_scale
        if w + 1 < need_w or h + 1 < need_h:
            add("resolution", "FAIL", f"{w}x{h} < {args.min_scale}x display {dw}x{dh} (need {int(need_w)}x{int(need_h)})")
        else:
            add("resolution", "PASS", f"{w}x{h} covers {args.min_scale}x of {dw}x{dh}")
    elif long_edge < args.min_long:
        add("resolution", "FAIL", f"long edge {long_edge}px < {args.min_long}px")
    else:
        add("resolution", "PASS", f"{w}x{h}")

    # upscale
    s = upscale_factor(img)
    res["upscale_estimate"] = s
    flat = flat_share(img)
    res["flat_share"] = round(flat, 3)
    graphic = flat >= FLAT_GRAPHIC
    tex = texture_share(img)
    res["texture_share"] = round(tex, 3)
    if s >= 1.15 and tex < LOW_TEXTURE and not (graphic or args.ui):
        add("upscale", "WARN", f"spectrum estimate ~{s}x, but the image has too little texture to estimate "
            f"({tex:.0%} textured pixels; flat page, blank wall or denoised render): the high-band cut-off is "
            "compression and noise floor, not lost detail. Not blocking; check any type or edges at 100% crop.")
    elif s >= 1.15 and (graphic or args.ui):
        why = (f"flat/graphic image ({flat:.0%} flat pixels)" if graphic else "UI screenshot (--ui)")
        add("upscale", "WARN", f"spectrum estimate ~{s}x, but this is a {why}: crisp type and flat fills hold "
            "little mid-band detail, so the estimate is unreliable here and does not block. "
            "View edges and type at 100% crop; real softness shows as blurred glyph edges.")
    elif s >= 1.3:
        add("upscale", "FAIL", f"looks upscaled ~{s}x (effective long edge ~{int(long_edge / s)}px). Regenerate or reshoot at size.")
    elif s >= 1.15:
        add("upscale", "WARN", f"possible mild upscale ~{s}x; view at 100% crop")
    else:
        add("upscale", "PASS", "native detail")

    violet, neon, black = hsv_stats(img)
    if not args.allow_violet and violet > 0.12:
        add("violet", "WARN", f"{violet:.0%} AI-default violet; use the brand accent unless the brand book specifies violet")
    if neon > 0.08:
        add("neon", "WARN", f"{neon:.0%} neon pixels; check against the brand book")
    if black > 0.25:
        add("pure-black", "WARN", f"{black:.0%} pure black; use a tinted near-black")

    dom = dominant(img)
    res["dominant"] = dom
    if tokens:
        off = []
        for hx, share in dom:
            if share < 0.05:
                continue
            d = min(de(hx, t) for t in tokens.values())
            if d > PALETTE_DE_MAX:
                off.append(f"{hx} ({share:.0%}, dE {d:.0f})")
        if off:
            add("palette", "WARN", "off-brand dominant colours: " + ", ".join(off))
        else:
            add("palette", "PASS", "dominant colours sit near brand tokens")

    fr = alpha_fringe(img)
    if fr is not None:
        if fr > 0.03:
            add("alpha", "WARN", f"semi-transparent pixels = {fr:.1%} of solid area; check edges on dark and magenta")
        else:
            add("alpha", "PASS", "clean alpha")

    ocr = slop_signals.ocr_words(path) if args.ocr else None
    if args.ocr:
        words = None if ocr is None else slop_signals.readable_words(ocr)
        if words is None:
            add("text", "INFO", "tesseract not installed; check lettering by eye at 100% crop")
        elif len(words) >= 2:
            add("text", "WARN", f"readable text found ({' '.join(words[:8])}); fine if this is typeset type; if a generator drew it, replace it with real type")

    if args.slop:
        try:
            sigs = slop_signals.analyse(img, generated=args.generated, ui=args.ui,
                                        ocr=ocr if (args.ocr and ocr is not None) else False)
        except Exception as e:  # a broken signal must never block the gate
            sigs = [{"signal": "slop-signals", "level": "INFO", "score": None, "msg": f"skipped: {e}"}]
        fired = 0
        for sg in sigs:
            if sg["signal"] == "gradient-bg" and args.allow_violet:
                continue
            if sg["signal"] == "grain":
                res["grain"] = sg["score"]
            entry = {"check": sg["signal"], "level": sg["level"],
                     "msg": sg["msg"] + (f". Fix: {sg['fix']}" if sg.get("fix") else ""), "score": sg["score"]}
            if sg.get("fix"):
                entry["fix"] = sg["fix"]
            if sg["level"] == "INFO":
                entry["quiet"] = True  # kept in the JSON, left out of the markdown
            res["checks"].append(entry)
            fired += sg["level"] in ("WARN", "FAIL")
        res["slop_signals_fired"] = fired

    if args.sold:
        prov = os.path.join(os.path.dirname(path) or ".", "provenance.json")
        digest = sha256(path)
        ok = False
        if os.path.exists(prov):
            try:
                data = json.load(open(prov))
                items = data if isinstance(data, list) else data.get("items", [])
                ok = any(digest in json.dumps(it) for it in items)
            except Exception:
                ok = False
        add("provenance", "PASS" if ok else "FAIL",
            "sha256 recorded" if ok else f"no provenance.json entry with sha256 {digest[:12]}...")

    base = os.path.basename(path)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", base):
        add("filename", "WARN", "use only letters, digits, . _ -")

    return res


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_out(paths, cwd=None):
    """Where reports go without --out: ./qa, unless cwd is this skill's repo root (reports there would land
    in the repo's own qa/), then next to the first input: a folder's sibling qa/, a file's folder + qa/."""
    cwd = os.path.abspath(cwd or os.getcwd())
    if os.path.realpath(cwd) != os.path.realpath(REPO_ROOT):
        return "qa"
    first = os.path.abspath(paths[0])
    base = os.path.dirname(first.rstrip(os.sep)) if os.path.isdir(first) else os.path.dirname(first)
    out = os.path.join(base, "qa")
    if os.path.realpath(out) == os.path.realpath(os.path.join(REPO_ROOT, "qa")):
        raise SystemExit("qa_gate: refusing to write reports into the repo root's qa/; pass --out <job>/qa")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--display", help="largest display size, e.g. 1080x1350")
    ap.add_argument("--min-scale", type=float, default=2.0)
    ap.add_argument("--min-long", type=int, default=1440)
    ap.add_argument("--tokens", help="brand tokens file (json/css)")
    ap.add_argument("--sold", action="store_true", help="asset is sold (merch, store): require provenance")
    ap.add_argument("--allow-violet", action="store_true")
    ap.add_argument("--no-ocr", dest="ocr", action="store_false")
    ap.add_argument("--generated", action="store_true", help="image came from a generator: fake lettering is a FAIL")
    ap.add_argument("--ui", action="store_true", help="UI screenshots: smooth surfaces are expected (grain is INFO)")
    ap.add_argument("--no-slop", dest="slop", action="store_false", help="skip the slop signals")
    ap.add_argument("--json-only", action="store_true", help="print only the one-line JSON summary")
    ap.add_argument("--out", default=None,
                    help="report folder (default: ./qa, except in the skill's own repo root, where reports go "
                         "next to the first input: <dir>/../qa for a folder, <file's folder>/qa for a file)")
    args = ap.parse_args()
    args.out = args.out or default_out(args.paths)

    tokens = load_tokens(args.tokens) if args.tokens else None
    files = []
    for p in args.paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p):
                files += [os.path.join(root, n) for n in sorted(names) if os.path.splitext(n)[1].lower() in EXTS]
        else:
            files.append(p)
    if not files:
        print("no images found", file=sys.stderr)
        return 2

    results = [check(f, args, tokens) for f in files]
    os.makedirs(args.out, exist_ok=True)
    json.dump(results, open(os.path.join(args.out, "qa_report.json"), "w"), indent=2)
    fails = warns = passes = 0
    lines = ["# QA gate", ""]
    for r in results:
        worst = "PASS"
        for c in r["checks"]:
            if c["level"] == "FAIL":
                worst = "FAIL"
            elif c["level"] == "WARN" and worst != "FAIL":
                worst = "WARN"
        fails += worst == "FAIL"
        warns += worst == "WARN"
        passes += worst == "PASS"
        lines.append(f"## {worst} {r['file']} {r.get('size', '')}")
        for c in r["checks"]:
            if c["level"] != "PASS" and not c.get("quiet"):
                lines.append(f"- {c['level']} {c['check']}: {c['msg']}")
        if r.get("grain") is not None and not any(c["check"] == "grain" and c["level"] == "WARN" for c in r["checks"]):
            lines.append(f"- grain score {r['grain']} DN (photo/print 0.8+; under "
                         f"{slop_signals.THRESH['grain_min']} reads airbrushed)")
        lines.append("")
    summary = f"files={len(results)} fail={fails} warn={warns} -> {'FAIL' if fails else 'PASS'}"
    lines.append(summary)
    open(os.path.join(args.out, "qa_report.md"), "w").write("\n".join(lines))
    if not args.json_only:
        print("\n".join(lines))
    print(json.dumps({"qa_gate": {"files": len(results), "PASS": passes, "WARN": warns, "FAIL": fails,
                                  "status": "FAIL" if fails else "WARN" if warns else "PASS"},
                      "report": os.path.join(args.out, "qa_report.json")}))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
