#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""readability: will the type on this banner or slide still read where people actually see it?

  uv run scripts/readability.py out/banner.png out/deck/ --out qa/

Most banners and slides are seen small: a README column (~880 px wide) or a phone feed (~440 px wide).
This OCRs each image once at full size (tesseract), measures every confidently read word's box height,
scales it to 880 and 440 px wide, and grades:

  headline@440   the largest text at 440 px wide: >= 20 px PASS, >= 14 px WARN, else FAIL
  caption@880    the smallest text at 880 px wide: >= 9 px PASS, >= 7 px WARN, else FAIL
  legible@W      share of the words tesseract still reads at W px (information)

Box height is the word's ink box (cap or ascender to descender), the same number you would measure by eye.
Writes <out>/readability.json and one contact sheet per image (<out>/readability_<stem>.jpg: the image at 880
and 440 px with the smallest and largest words boxed). No text found = SKIP, never a pass. Without tesseract
every file is SKIP (brew install tesseract). Exit 1 when any file FAILs.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

WIDTHS = (880, 440)
HEAD_PASS, HEAD_WARN = 20.0, 14.0     # headline height at 440 px wide
CAP_PASS, CAP_WARN = 9.0, 7.0         # smallest text height at 880 px wide
MIN_CONF = 70
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")


def grade_headline(px):
    return "PASS" if px >= HEAD_PASS else "WARN" if px >= HEAD_WARN else "FAIL"


def grade_caption(px):
    return "PASS" if px >= CAP_PASS else "WARN" if px >= CAP_WARN else "FAIL"


def ocr_boxes(img):
    """[{text, conf, x, y, w, h}] for words read with conf >= MIN_CONF and 2+ letters/digits; None without tesseract."""
    if not shutil.which("tesseract"):
        return None
    fd, tmp = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        img.convert("RGB").save(tmp)
        r = subprocess.run(["tesseract", tmp, "-", "--psm", "11", "tsv"], capture_output=True, text=True, timeout=120)
    finally:
        os.remove(tmp)
    words = []
    for row in r.stdout.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or not c[11].strip():
            continue
        try:
            conf = float(c[10])
        except ValueError:
            continue
        txt = c[11].strip()
        if conf >= MIN_CONF and len(re.sub(r"[^A-Za-z0-9]", "", txt)) >= 2:
            words.append({"text": txt, "conf": conf, "x": int(c[6]), "y": int(c[7]), "w": int(c[8]), "h": int(c[9])})
    return words


def detect_words(img, up_to=4000, passes=3):
    """OCR at up to 2x (tesseract misses small type at 1x), box sizes mapped back to image pixels. Tesseract
    tends to drop small captions on a page dominated by big display type, so each pass paints the words it
    found with the page colour and reads again, until a pass finds nothing new."""
    k = 2 if img.width * 2 <= up_to else 1
    work = img.convert("RGB")
    work = work.resize((work.width * k, work.height * k), Image.LANCZOS) if k > 1 else work.copy()
    bg = max(work.resize((64, 64)).getcolors(64 * 64) or [(0, (255, 255, 255))])[1]
    found = []
    for _ in range(passes):
        words = ocr_boxes(work)
        if words is None:
            return None if not found else found
        if not words:
            break
        d = ImageDraw.Draw(work)
        for w in words:
            d.rectangle([w["x"] - 2, w["y"] - 2, w["x"] + w["w"] + 2, w["y"] + w["h"] + 2], fill=bg)
            found.append(dict(w, x=w["x"] / k, y=w["y"] / k, w=w["w"] / k, h=w["h"] / k))
    return found


def measure(words, width):
    """Scale full-size word heights to each target width."""
    out = {}
    if not words:
        return out
    # x-height-only words ("one", "sea") have short boxes; compare words with a cap, ascender or digit
    tall = [w for w in words if re.search(r"[A-Zbdfhklt0-9]", w["text"])] or words
    hs = sorted(w["h"] for w in tall)
    for W in WIDTHS:
        k = W / float(width)
        out[W] = {"scale": round(k, 4), "headline_px": round(hs[-1] * k, 1), "smallest_px": round(hs[0] * k, 1)}
    return out


def _pick(words, fn):
    tall = [w for w in words if re.search(r"[A-Zbdfhklt0-9]", w["text"])] or words
    return fn(tall, key=lambda w: w["h"])["text"]


def _resize(img, W):
    return img.resize((W, max(1, round(img.height * W / img.width))), Image.LANCZOS) if img.width > W else img


def sheet(img, words, path):
    """The image at 880 and 440 px side by side; the smallest words boxed red, the headline blue."""
    small = min(words, key=lambda w: w["h"]) if words else None
    big = max(words, key=lambda w: w["h"]) if words else None
    tiles = []
    for W in WIDTHS:
        t = _resize(img.convert("RGB"), W).copy()
        k = t.width / img.width
        d = ImageDraw.Draw(t)
        for w, col in ((small, (220, 30, 30)), (big, (30, 90, 220))):
            if w:
                d.rectangle([w["x"] * k - 2, w["y"] * k - 2, (w["x"] + w["w"]) * k + 2, (w["y"] + w["h"]) * k + 2],
                            outline=col, width=2)
        tiles.append(t)
    pad = 24
    S = Image.new("RGB", (sum(t.width for t in tiles) + pad * (len(tiles) + 1),
                          max(t.height for t in tiles) + 2 * pad + 18), (238, 236, 232))
    x = pad
    d = ImageDraw.Draw(S)
    for W, t in zip(WIDTHS, tiles):
        S.paste(t, (x, pad + 18))
        d.text((x, 4), f"{W} px wide (red: smallest text, blue: headline)", fill=(40, 40, 40))
        x += t.width + pad
    S.save(path, quality=88)
    return path


def check(path, out_dir):
    img = Image.open(path)
    img.load()
    rep = {"file": path, "size": list(img.size), "checks": [], "widths": {}}
    words = detect_words(img)
    if words is None:
        rep.update(status="SKIP", note="tesseract not installed (brew install tesseract)")
        return rep
    if not words:
        rep.update(status="SKIP", note="no text found (not a pass: check by eye if the piece has type)")
        return rep
    m = measure(words, img.width)
    for W in WIDTHS:
        legible = ocr_boxes(_resize(img, W)) or []
        m[W]["legible_words"] = len(legible)
        m[W]["words_full_size"] = len(words)
        rep["widths"][str(W)] = m[W]
    h440, s880 = m[440]["headline_px"], m[880]["smallest_px"]
    rep["checks"].append({"check": "headline@440", "status": grade_headline(h440), "value": h440,
                          "expected": f">= {HEAD_PASS:g} px", "word": _pick(words, max)})
    rep["checks"].append({"check": "caption@880", "status": grade_caption(s880), "value": s880,
                          "expected": f">= {CAP_PASS:g} px", "word": _pick(words, min)})
    st = [c["status"] for c in rep["checks"]]
    rep["status"] = "FAIL" if "FAIL" in st else "WARN" if "WARN" in st else "PASS"
    os.makedirs(out_dir, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(os.path.basename(path))[0])
    rep["sheet"] = sheet(img, words, os.path.join(out_dir, f"readability_{stem}.jpg"))
    return rep


def expand(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += sorted(os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs if f.lower().endswith(IMG_EXT))
        elif os.path.isfile(p):
            out.append(p)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default="qa")
    a = ap.parse_args(argv)
    files = expand(a.paths)
    if not files:
        print("readability: no images", file=sys.stderr)
        return 2
    reps = [check(f, a.out) for f in files]
    sts = [r["status"] for r in reps]
    overall = "FAIL" if "FAIL" in sts else "WARN" if "WARN" in sts else "PASS" if "PASS" in sts else "SKIP"
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "readability.json"), "w") as f:
        json.dump({"status": overall, "files": reps,
                   "thresholds": {"headline@440": HEAD_PASS, "caption@880": CAP_PASS}}, f, indent=2)
    for r in reps:
        det = "  ".join(f"{c['check']} {c['status']} {c['value']}px ({c['word']!r})" for c in r["checks"])
        print(f"{r['status']:<5} {r['file']}  {det or r.get('note', '')}")
    print(f"readability: {overall} -> {os.path.join(a.out, 'readability.json')}")
    return 1 if overall == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
