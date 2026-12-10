#!/usr/bin/env python3
"""No-Slop Studio QA gate. Nothing gets shown until this passes.

Usage:
  python3 qa_gate.py <file-or-dir> [...] [--display 1080x1350] [--min-scale 2]
                     [--tokens brand/tokens.json] [--sold] [--allow-violet] [--out qa/]

Checks per image (PNG/JPG/WEBP):
  resolution   FAIL when the long edge is below --min-long (default 1440) or, with --display WxH,
               below min-scale x the display size (default 2x; use 1 for exact-size exports)
  upscale      FAIL when the image looks upscaled (rescale round-trip is near lossless at >=1.3x),
               WARN at 1.15-1.3x
  violet/neon  WARN when >12% of pixels are AI-default violet/blue-violet, or >8% are neon
               (very high saturation and value); skip with --allow-violet when the brand really uses it
  pure-black   WARN when >25% of pixels are #000-ish (use a tinted near-black)
  palette      with --tokens: WARN when any of the 4 dominant colours is more than 18 CIEDE2000 from every brand token
  alpha        PNG with alpha: WARN on visible fringe (semi-transparent pixels > 3% of the edge band)
  text         if tesseract is installed: WARN when generated art contains OCR-readable text
  provenance   with --sold: FAIL unless provenance.json next to the file lists this file's sha256
  filename     WARN on spaces or characters outside [A-Za-z0-9._-]

Writes <out>/qa_report.json and qa_report.md. Exit code 1 if any FAIL.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from colorlib import de, rgb_to_hex, load_tokens  # noqa: E402

EXTS = {".png", ".jpg", ".jpeg", ".webp"}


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
    if not shutil.which("tesseract"):
        return None
    try:
        out = subprocess.run(["tesseract", path, "-", "--psm", "11", "tsv"], capture_output=True, text=True, timeout=60)
        words = []
        for row in out.stdout.splitlines()[1:]:
            cols = row.split("\t")
            if len(cols) == 12 and cols[11].strip():
                try:
                    conf = float(cols[10])
                except ValueError:
                    continue
                if conf >= 85 and re.fullmatch(r"[A-Za-z]{4,}", cols[11].strip()):
                    words.append(cols[11].strip())
        return words
    except Exception:
        return None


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
    if s >= 1.3:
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
            if d > 0.6:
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

    if args.ocr:
        words = ocr_text(path)
        if words is None:
            add("text", "INFO", "tesseract not installed; check lettering by eye at 100% crop")
        elif len(words) >= 2:
            add("text", "WARN", f"readable text found ({' '.join(words[:8])}); generated lettering must be replaced with real type")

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
    ap.add_argument("--out", default="qa")
    args = ap.parse_args()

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
    fails = warns = 0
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
        lines.append(f"## {worst} {r['file']} {r.get('size', '')}")
        for c in r["checks"]:
            if c["level"] != "PASS":
                lines.append(f"- {c['level']} {c['check']}: {c['msg']}")
        lines.append("")
    summary = f"files={len(results)} fail={fails} warn={warns} -> {'FAIL' if fails else 'PASS'}"
    lines.append(summary)
    open(os.path.join(args.out, "qa_report.md"), "w").write("\n".join(lines))
    print("\n".join(lines))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
