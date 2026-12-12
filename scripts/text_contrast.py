#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright==1.65.3", "pillow", "numpy"]
# ///
"""text_contrast: does each piece of text actually read against the pixels behind it?

  uv run scripts/text_contrast.py out/site/index.html --widths 1440,390 --out qa/
  uv run scripts/text_contrast.py out/phone_shot.png --out qa/          (needs out/phone_shot.boxes.json)
  uv run scripts/text_contrast.py shot.png --boxes boxes.json --plate clean.png --out qa/

Why: white copy on a bright sunrise photo passed every other gate. readability.py measures text SIZE and the
crit eyeballs a thumbnail; neither measures contrast against the real photo, and an average hides the glare.

HTML: one headless Chromium renders each page at each width (default 1440 and 390). Every visible text node
gives a box, its computed colour (alpha and ancestor opacity folded in), size and weight. The page is shot
once as is (for the marked-up sheet) and once with all text set to transparent, so the second shot holds the
true background pixels under every glyph (text-shadow stays: it is part of what the text sits on).

Flat image (composited shots): a boxes JSON next to the image (<stem>.boxes.json) or --boxes, either a list
or {"plate": "clean.png", "has_text": true, "boxes": [...]}. Each box: x, y, w, h, text_rgb ([r,g,b] or
"#hex"), optional text, size_px (default 16), weight (default 400), alpha. With a plate (the same shot
without the text) or "has_text": false the pixels are exact (mode "plate"). Without one (mode "flat") the
pixels closest to the text colour are taken as glyphs and dropped, capped at 35% of the box; when most of
the box matches the text colour nothing is dropped, because then the background IS the text colour.

Score per box: the WCAG 2 contrast ratio of the text colour against every background pixel in the box.
worst10 = the 10th percentile (the worst 10% of the background), median for information. Grade on worst10:
>= 4.5:1 normal text, >= 3:1 large text (>= 24 px, or >= 18.66 px and weight >= 700). Below = FAIL.

Writes <out>/text_contrast.json (status PASS | FAIL | SKIP, files, results) and one marked-up PNG per file
and width (<out>/text_contrast_<stem>[_<width>].png) with failing boxes outlined in red. No text or no boxes
= SKIP, never a pass. Exit 1 on any FAIL, 2 on a usage error or a missing browser, else 0.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

NORMAL, LARGE = 4.5, 3.0
WORST_PCT = 10
GLYPH_CAP = 0.35      # flat mode: at most this share of a box is treated as glyph pixels
GLYPH_DIST = 48.0     # RGB distance under which a pixel counts as text-coloured
BG_IS_TEXT = 0.6      # flat mode: above this share of text-coloured pixels, nothing is dropped
HTML_EXT = (".html", ".htm")
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
RED = (235, 20, 20)


# ------------------------------------------------------------------ WCAG maths

def _lin(a):
    a = np.asarray(a, dtype=np.float64) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def _lum(rgb):
    lin = _lin(rgb)
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def pixel_ratios(text_rgb, px, alpha=1.0):
    """WCAG ratio of the text colour against each background pixel (N,3). Semi-transparent text is blended
    over each pixel first, which is what the eye sees."""
    px = np.asarray(px, dtype=np.float64).reshape(-1, 3)
    t = np.asarray(text_rgb[:3], dtype=np.float64)
    eff = alpha * t + (1.0 - alpha) * px if alpha < 1.0 else np.broadcast_to(t, px.shape)
    lt, lb = _lum(eff), _lum(px)
    return (np.maximum(lt, lb) + 0.05) / (np.minimum(lt, lb) + 0.05)


def box_stats(text_rgb, px, alpha=1.0):
    r = pixel_ratios(text_rgb, px, alpha)
    return {"worst10": round(float(np.percentile(r, WORST_PCT)), 2), "median": round(float(np.median(r)), 2),
            "min": round(float(r.min()), 2)}


def is_large(size_px, weight=400):
    return size_px >= 24 or (size_px >= 18.66 and weight >= 700)


def need(size_px, weight=400):
    return LARGE if is_large(size_px, weight) else NORMAL


def grade(worst10, size_px, weight=400):
    return "PASS" if worst10 >= need(size_px, weight) else "FAIL"


def parse_rgb(v):
    if isinstance(v, str):
        h = v.strip().lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return [int(c) for c in list(v)[:3]]


def drop_glyphs(text_rgb, px):
    """Flat mode: remove the pixels nearest the text colour (the glyphs and their anti-aliased edges),
    capped at GLYPH_CAP of the box. When most of the box is text-coloured, keep everything."""
    px = np.asarray(px).reshape(-1, 3)
    d = np.sqrt(((px.astype(np.float64) - np.asarray(text_rgb[:3], dtype=np.float64)) ** 2).sum(axis=1))
    frac = float((d < GLYPH_DIST).mean())
    if frac > BG_IS_TEXT or frac == 0:
        return px
    k = int(math.ceil(min(frac * 1.3, GLYPH_CAP) * len(px)))
    keep = np.argsort(d, kind="stable")[k:]
    return px[keep] if len(keep) else px


# ------------------------------------------------------------------ scoring and sheets

def score_boxes(bg, boxes, mode, has_text=False):
    """bg: RGB PIL image of the background. boxes: dicts with x,y,w,h,text_rgb[,alpha,size_px,weight,text]."""
    arr = np.asarray(bg.convert("RGB"))
    H, W = arr.shape[:2]
    out = []
    for b in boxes:
        x0, y0 = max(0, int(round(b["x"]))), max(0, int(round(b["y"])))
        x1, y1 = min(W, int(round(b["x"] + b["w"]))), min(H, int(round(b["y"] + b["h"])))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        rgb = parse_rgb(b["text_rgb"])
        px = arr[y0:y1, x0:x1].reshape(-1, 3)
        if has_text:
            px = drop_glyphs(rgb, px)
        size = float(b.get("size_px") or 16)
        weight = int(b.get("weight") or 400)
        alpha = float(b.get("alpha", 1.0))
        s = box_stats(rgb, px, alpha)
        out.append({"text": str(b.get("text", ""))[:80], "box": [x0, y0, x1 - x0, y1 - y0], "text_rgb": rgb,
                    "alpha": round(alpha, 3), "size_px": round(size, 2), "weight": weight,
                    "large": is_large(size, weight), "need": need(size, weight), **s,
                    "status": grade(s["worst10"], size, weight), "mode": mode})
    return out


def mark_up(img, results, path):
    im = img.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    for r in results:
        if r["status"] != "FAIL":
            continue
        x, y, w, h = r["box"]
        d.rectangle([x, y, x + w - 1, y + h - 1], outline=RED, width=3)
        label = f"{r['worst10']}:1 < {r['need']}"
        ty = y - 14 if y >= 14 else y + h + 2
        d.rectangle([x, ty, x + 7 * len(label) + 4, ty + 13], fill=RED)
        d.text((x + 2, ty), label, fill=(255, 255, 255))
    im.save(path)
    return path


def _stem(path):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(os.path.basename(path))[0])


# ------------------------------------------------------------------ flat images

def boxes_for(img_path):
    """The sibling boxes JSON (<stem>.boxes.json) or None."""
    p = os.path.splitext(img_path)[0] + ".boxes.json"
    return p if os.path.exists(p) else None


def check_image(img_path, boxes_path, out, plate=None):
    data = json.load(open(boxes_path))
    spec = data if isinstance(data, dict) else {"boxes": data}
    boxes = [b for b in spec.get("boxes", []) if isinstance(b, dict)]
    shot = Image.open(img_path).convert("RGB")
    plate = plate or spec.get("plate")
    if plate and not os.path.isabs(plate) and not os.path.exists(plate):
        plate = os.path.join(os.path.dirname(os.path.abspath(boxes_path)), plate)
    if plate:
        bg = Image.open(plate).convert("RGB")
        if bg.size != shot.size:
            bg = bg.resize(shot.size, Image.LANCZOS)
        res = score_boxes(bg, boxes, "plate")
    elif spec.get("has_text") is False:
        res = score_boxes(shot, boxes, "plate")
    else:
        res = score_boxes(shot, boxes, "flat", has_text=True)
    for r in res:
        r["file"] = img_path
    mark_up(shot, res, os.path.join(out, f"text_contrast_{_stem(img_path)}.png"))
    return res


# ------------------------------------------------------------------ HTML

COLLECT_JS = r"""() => {
  const parse = s => { const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const out = []; const sx = window.scrollX, sy = window.scrollY;
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walk.nextNode())) {
    const t = n.textContent.replace(/\s+/g, ' ').trim();
    if (!t) continue;
    const el = n.parentElement; if (!el) continue;
    if (el.closest('script,style,noscript,template,svg,textarea,select,option,head')) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility !== 'visible' || cs.display === 'none') continue;
    let op = 1; for (let e = el; e; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity || '1');
    if (op < 0.02) continue;
    const c = parse(cs.color); if (!c) continue;
    const clip = (cs.webkitBackgroundClip || cs.backgroundClip || '') === 'text';
    const r = document.createRange(); r.selectNodeContents(n);
    const rects = Array.from(r.getClientRects()).filter(q => q.width >= 2 && q.height >= 2);
    if (!rects.length) continue;
    const x0 = Math.min(...rects.map(q => q.left)), y0 = Math.min(...rects.map(q => q.top));
    const x1 = Math.max(...rects.map(q => q.right)), y1 = Math.max(...rects.map(q => q.bottom));
    out.push({text: t.slice(0, 80), x: x0 + sx, y: y0 + sy, w: x1 - x0, h: y1 - y0,
              text_rgb: c.slice(0, 3), alpha: c[3] * op, size_px: parseFloat(cs.fontSize),
              weight: parseInt(cs.fontWeight) || 400, gradient_text: clip});
  }
  return out;
}"""

HIDE_CSS = ("*, *::before, *::after { color: transparent !important; -webkit-text-fill-color: transparent !important;"
            " caret-color: transparent !important; text-decoration-color: transparent !important; }")


def check_html(pages, widths, out, height=900):
    """One Chromium for every page and width. Returns (results, skipped notes)."""
    from playwright.sync_api import sync_playwright
    import load_brake
    load_brake.wait_for_load(label="Chromium text contrast")
    results, notes = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            for page in pages:
                for w in widths:
                    pg = b.new_page(viewport={"width": w, "height": height}, device_scale_factor=1)
                    try:
                        pg.goto("file://" + os.path.abspath(page))
                        pg.evaluate("document.fonts.ready")
                        pg.wait_for_timeout(300)
                        boxes = pg.evaluate(COLLECT_JS)
                        shot = os.path.join(out, f".tc_{_stem(page)}_{w}_text.png")
                        plate = os.path.join(out, f".tc_{_stem(page)}_{w}_plate.png")
                        pg.screenshot(path=shot, full_page=True)
                        pg.add_style_tag(content=HIDE_CSS)
                        pg.wait_for_timeout(100)
                        pg.screenshot(path=plate, full_page=True)
                    finally:
                        pg.close()
                    grad = [bx for bx in boxes if bx.get("gradient_text")]
                    if grad:
                        notes.append(f"{page}@{w}: {len(grad)} gradient-clipped text node(s) not measured")
                    keep = [bx for bx in boxes if not bx.get("gradient_text")]
                    with Image.open(shot) as s_im, Image.open(plate) as p_im:
                        res = score_boxes(p_im.convert("RGB"), keep, "html")
                        for r in res:
                            r.update(file=page, width=w)
                        mark_up(s_im, res, os.path.join(out, f"text_contrast_{_stem(page)}_{w}.png"))
                    os.remove(shot)
                    os.remove(plate)
                    results += res
        finally:
            b.close()
    return results, notes


# ------------------------------------------------------------------ driver

def run(files, out="qa", widths=(1440, 390), boxes=None, plate=None):
    os.makedirs(out, exist_ok=True)
    html = [f for f in files if f.lower().endswith(HTML_EXT)]
    imgs = [f for f in files if f.lower().endswith(IMG_EXT)]
    results, notes = [], []
    for f in imgs:
        bp = boxes if (boxes and len(imgs) == 1) else boxes_for(f)
        if not bp:
            notes.append(f"{f}: no boxes JSON ({os.path.splitext(os.path.basename(f))[0]}.boxes.json); not measured")
            continue
        results += check_image(f, bp, out, plate=plate)
    if html:
        r, n = check_html(html, list(widths), out)
        results += r
        notes += n
    fails = [r for r in results if r["status"] == "FAIL"]
    status = "FAIL" if fails else "PASS" if results else "SKIP"
    rep = {"tool": "text_contrast", "status": status, "files": list(files), "widths": list(widths),
           "thresholds": {"normal": NORMAL, "large": LARGE, "stat": f"worst {WORST_PCT}% of background pixels"},
           "counts": {"boxes": len(results), "fail": len(fails)}, "notes": notes, "results": results}
    with open(os.path.join(out, "text_contrast.json"), "w") as fh:
        json.dump(rep, fh, indent=2)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="text_contrast", description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", help=".html pages and/or images with a boxes JSON")
    ap.add_argument("--widths", default="1440,390", help="HTML viewport widths, comma separated")
    ap.add_argument("--boxes", help="boxes JSON for a single image (default: <stem>.boxes.json beside it)")
    ap.add_argument("--plate", help="the same image without the text (exact background pixels)")
    ap.add_argument("--out", default="qa")
    a = ap.parse_args(argv)
    missing = [f for f in a.files if not os.path.exists(f)]
    if missing:
        print(f"text_contrast: no such file: {', '.join(missing)}", file=sys.stderr)
        return 2
    try:
        widths = [int(w) for w in a.widths.split(",") if w.strip()]
    except ValueError:
        print("text_contrast: --widths takes integers, e.g. 1440,390", file=sys.stderr)
        return 2
    try:
        rep = run(a.files, out=a.out, widths=widths, boxes=a.boxes, plate=a.plate)
    except ImportError:
        print("text_contrast: playwright missing: uv run --with playwright==1.65.3 playwright install chromium",
              file=sys.stderr)
        return 2
    except Exception as e:  # a browser that will not launch is a usage problem, not a pass
        if "Executable doesn't exist" in str(e) or "playwright install" in str(e):
            print("text_contrast: Chromium missing: uv run --with playwright==1.65.3 playwright install chromium",
                  file=sys.stderr)
            return 2
        raise
    for r in rep["results"]:
        if r["status"] == "FAIL":
            where = f"{os.path.basename(r['file'])}" + (f"@{r['width']}" if r.get("width") else "")
            print(f"  FAIL {where} {r['text'][:40]!r}: worst10 {r['worst10']}:1 (median {r['median']}) "
                  f"< {r['need']}:1 at {r['size_px']} px")
    for n in rep["notes"]:
        print(f"  note: {n}")
    print(f"  text contrast: {rep['status']} ({rep['counts']['fail']}/{rep['counts']['boxes']} boxes fail) -> "
          f"{os.path.join(a.out, 'text_contrast.json')}")
    return 1 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
