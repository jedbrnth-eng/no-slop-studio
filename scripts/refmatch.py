#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy", "playwright==1.65.3"]
# ///
"""refmatch: score how closely a build matches a reference, per screen width.

Idea taken from Craft Anything's "Check" step (storytold/craft-anything, MIT/Apache-2.0):
compare the build with the original at several widths, list what doesn't match yet,
and let the builder loop until it's close. Our own code; no code copied.

Usage (run with uv so deps resolve):
  uv run -q --with playwright==1.65.3 --with pillow --with numpy python refmatch.py REF BUILD \
      [--widths 360,390,768,1440] [--height 2400] [--min 0] [--out DIR]

REF / BUILD: http(s) URL, local file:// URL, or an image path (PNG/JPG mockup or board).
Output: DIR/report.json, DIR/report.md, and per width: ref/build/heatmap/side-by-side PNGs.
Exit 1 if any width scores under --min (use as a builder loop exit criterion).
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

TILE = 48
FREEZE_CSS = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}"


def is_url(s):
    return s.startswith(("http://", "https://", "file://"))


def shoot(pw_browser, url, width, height, path):
    page = pw_browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
    try:
        page.goto(url, wait_until="networkidle", timeout=45000)
    except Exception:
        page.goto(url, wait_until="load", timeout=45000)
    page.add_style_tag(content=FREEZE_CSS)
    # wheel through once so lazy images / scroll reveals fire, then back to top
    for _ in range(12):
        page.mouse.wheel(0, 700)
        page.wait_for_timeout(120)
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(1200)
    full_h = page.evaluate("Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0)")
    page.screenshot(path=path, full_page=True)
    page.close()
    img = Image.open(path).convert("RGB")
    if img.height > height:
        img = img.crop((0, 0, img.width, height))
        img.save(path)
    return img, full_h


def load_image(path, width, height, out):
    img = Image.open(path).convert("RGB")
    if img.width != width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    if img.height > height:
        img = img.crop((0, 0, width, height))
    img.save(out)
    return img, img.height


def tile_ssim(a, b):
    """Mean SSIM per TILE x TILE block on luminance (0..1). Simple, dependency-free."""
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    h, w = a.shape
    rows, cols = h // TILE, w // TILE
    grid = np.ones((rows, cols))
    for r in range(rows):
        for c in range(cols):
            x = a[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE]
            y = b[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE]
            mx, my = x.mean(), y.mean()
            vx, vy = x.var(), y.var()
            cov = ((x - mx) * (y - my)).mean()
            grid[r, c] = ((2 * mx * my + C1) * (2 * cov + C2)) / ((mx * mx + my * my + C1) * (vx + vy + C2))
    return grid


def compare(ref, build, width, outdir):
    h = min(ref.height, build.height)
    ra = np.asarray(ref.crop((0, 0, width, h)), dtype=np.float64)
    ba = np.asarray(build.crop((0, 0, width, h)), dtype=np.float64)
    lum = lambda x: 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
    grid = np.clip(tile_ssim(lum(ra), lum(ba)), 0, 1)
    colour = 1 - min(1.0, np.abs(ra.mean((0, 1)) - ba.mean((0, 1))).mean() / 64)  # palette drift
    structure = float(grid.mean())
    score = round(100 * (0.85 * structure + 0.15 * colour), 1)

    # heatmap: red where tiles differ
    heat = Image.fromarray(ba.astype(np.uint8)).convert("RGBA")
    over = Image.new("RGBA", heat.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    worst = []
    for (r, c), v in np.ndenumerate(grid):
        if v < 0.75:
            d.rectangle([c * TILE, r * TILE, (c + 1) * TILE - 1, (r + 1) * TILE - 1], fill=(255, 0, 0, int(160 * (1 - v))))
    # band-level mismatch list: rows of tiles grouped into ~1 viewport-tenth bands
    band = max(1, 240 // TILE)
    for r0 in range(0, grid.shape[0], band):
        seg = grid[r0:r0 + band]
        if seg.size and (seg.mean() < 0.8 or seg.min() < 0.75):
            cols_bad = np.where(seg.min(0) < 0.75)[0]
            x0, x1 = (int(cols_bad.min() * TILE), int((cols_bad.max() + 1) * TILE)) if cols_bad.size else (0, width)
            worst.append({"y": [r0 * TILE, min(h, (r0 + band) * TILE)], "x": [x0, x1], "alike": round(100 * float(seg.min()), 1)})
    sbs = Image.new("RGB", (width * 2 + 16, h), "white")
    sbs.paste(ref.crop((0, 0, width, h)), (0, 0)); sbs.paste(build.crop((0, 0, width, h)), (width + 16, 0))
    sbs.save(f"{outdir}/w{width}-side-by-side.png")
    worst.sort(key=lambda m: m["alike"])
    # small drift (a logo a few px off): tiles not identical but too similar to count as mismatches
    drift = []
    for (r, c), v in np.ndenumerate(grid):
        if 0.75 <= v < 0.995:
            drift.append({"y": [r * TILE, (r + 1) * TILE], "x": [c * TILE, (c + 1) * TILE], "alike": round(100 * float(v), 1)})
            d.rectangle([c * TILE, r * TILE, (c + 1) * TILE - 1, (r + 1) * TILE - 1], outline=(255, 140, 0, 255), width=2)
    Image.alpha_composite(heat, over).convert("RGB").save(f"{outdir}/w{width}-heatmap.png")
    drift.sort(key=lambda m: m["alike"])
    return {"width": width, "compared_height": h, "score": score, "structure": round(100 * structure, 1),
            "colour": round(100 * colour, 1), "mismatches": worst[:8], "drift": drift[:6]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref"); ap.add_argument("build")
    ap.add_argument("--widths", default="360,390,768,1440")
    ap.add_argument("--height", type=int, default=2400, help="max px compared from the top")
    ap.add_argument("--min", type=float, default=0, help="fail (exit 1) if any width scores below this")
    ap.add_argument("--out", default="refmatch-out")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    widths = [int(w) for w in a.widths.split(",")]
    results, browser, pw = [], None, None
    if is_url(a.ref) or is_url(a.build):
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start(); browser = pw.chromium.launch()
    try:
        for w in widths:
            imgs, heights = [], []
            for tag, src in (("ref", a.ref), ("build", a.build)):
                p = f"{a.out}/w{w}-{tag}.png"
                img, fh = shoot(browser, src, w, a.height, p) if is_url(src) else load_image(src, w, a.height, p)
                imgs.append(img); heights.append(fh)
            r = compare(imgs[0], imgs[1], w, a.out)
            r["page_height"] = {"ref": heights[0], "build": heights[1]}
            results.append(r)
    finally:
        if browser: browser.close(); pw.stop()
    overall = round(min(r["score"] for r in results), 1)
    rep = {"ref": a.ref, "build": a.build, "overall_min_score": overall, "min_required": a.min, "widths": results}
    json.dump(rep, open(f"{a.out}/report.json", "w"), indent=2)
    lines = [f"# refmatch: {overall}/100 (lowest width)", f"ref: {a.ref}", f"build: {a.build}", ""]
    for r in results:
        ph = r["page_height"]
        lines.append(f"- {r['width']}px: {r['score']} (structure {r['structure']}, colour {r['colour']}), page height ref {ph['ref']} vs build {ph['build']}")
        for m in r["mismatches"]:
            lines.append(f"  - y {m['y'][0]}-{m['y'][1]}, x {m['x'][0]}-{m['x'][1]}: {m['alike']}% alike")
        for m in r["drift"]:
            lines.append(f"  - small drift at y {m['y'][0]}-{m['y'][1]}, x {m['x'][0]}-{m['x'][1]}: {m['alike']}% alike (orange box in heatmap)")
    open(f"{a.out}/report.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if overall < a.min else 0)


if __name__ == "__main__":
    main()
