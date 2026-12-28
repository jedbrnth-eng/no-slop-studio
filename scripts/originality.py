#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy", "opencv-python-headless>=4.9"]
# ///
"""originality: did the finished piece copy one of its own references?

  uv run scripts/originality.py jobs/<name>                 (out/ against refs/refs.json)
  uv run scripts/originality.py jobs/<name> --out jobs/<name>/qa

Why: this studio starts every job from other people's work, so "transform, don't trace" needs a check that can
fail. Distinctive points (SIFT) in each ref are looked up in every output image, plain and mirrored, and only
count when they agree on one placement. A crop, resize, rotation, recolour or a headline on top still matches.

FAIL  the match is strong and the ref is look-only or its licence does not allow reuse
WARN  the match is strong and the licence allows reuse: credit it and log it in provenance.json
WARN  the match is partial: look at the pair and decide

It finds reused pictures. It cannot see a copied idea or layout, a redrawn copy, wording, or motion: the crit still asks for those. A match is a reason to look, not a legal finding.

Writes <out>/originality.json (status PASS | FAIL | SKIP). Exit 1 on FAIL, 2 on a usage error, else 0.
The question comes from MengTo/Skills audit-reference-originality (MIT), which compares bytes and text; the
picture comparison here is our own.
"""
import argparse
import json
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safeio  # noqa: E402

UNREADABLE = (OSError, ValueError, SyntaxError, Image.DecompressionBombError)  # what Pillow raises on bad files

IMG = (".png", ".jpg", ".jpeg", ".webp")
SIDE = 1000                   # long side while matching
STRONG, PARTIAL = 25, 12      # matched points that agree on one placement; calibrated, see docs/originality.md
MIN_SPREAD = 0.02             # they must cover this share of the output, or it is one shared icon or word
# Allow-list: the whole wording before any bracket must be one of these, or the ref counts as look-only. Guessing
# permission from free text ("Owned by Acme", "MIT Press") is how a copy would slip through.
OPEN = re.compile(r"(cc0|public domain|pdm|cc[ -]public domain mark)([ -]1\.0)?( / public domain)?|public domain mark( 1\.0)?|"
                  r"no known restrictions( / public domain)?|cc[ -]by([ -]\d(\.\d)?)?( (?!nc|nd|sa)[a-z]{2})?|mit( licen[cs]e)?|"
                  r"apache([ -]2(\.0)?| licen[cs]e( 2\.0)?)?|(sil )?ofl([ -]1\.1)?|own(ed)?( work| by (me|us))?", re.I)
DENY = re.compile(r"only|rights reserved|permission|\bnot\b|commercial|deriv|alike|\b(nc|nd|sa)\b", re.I)


def reusable(ref):
    lic = str(ref.get("licence") or ref.get("license") or "")
    kind = str(ref.get("kind") or "").lower().replace("_", "-")
    flagged = str(ref.get("look_only") or "").strip().lower() not in ("", "false", "no", "0")
    head = lic.partition("(")[0]
    return bool(OPEN.fullmatch(head.strip())) and not (flagged or kind == "look-only" or DENY.search(lic))


def features(im):
    """SIFT keypoints of the luminance, contrast-stretched so a grade or recolour changes little."""
    import cv2
    g = np.asarray(im.convert("L"))
    k = SIDE / max(g.shape)
    g = cv2.resize(g, (max(1, round(g.shape[1] * k)), max(1, round(g.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    g = cv2.createCLAHE(2.0, (8, 8)).apply(g)
    kp, desc = cv2.SIFT_create(nfeatures=2500).detectAndCompute(g, None)
    return np.float32([p.pt for p in kp]).reshape(-1, 2), desc, g.shape


def placed(out_f, ref_f):
    """(points agreeing on one plausible placement of the ref inside the output, share of the output covered)."""
    import cv2
    (pa, da, sa), (pb, db, _) = out_f, ref_f
    if da is None or db is None or len(da) < 8 or len(db) < 8:
        return 0, 0.0
    good, used = [], set()
    for m in cv2.BFMatcher().knnMatch(db, da, k=2):
        if len(m) == 2 and m[0].distance < 0.75 * m[1].distance and m[0].trainIdx not in used:
            used.add(m[0].trainIdx)
            good.append(m[0])
    if len(good) < 8:
        return 0, 0.0
    cv2.setRNGSeed(7)
    src, dst = pb[[m.queryIdx for m in good]], pa[[m.trainIdx for m in good]]
    M, mask = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=5, maxIters=4000)
    if M is None:
        return 0, 0.0
    scale = float(np.hypot(M[0, 0], M[1, 0]))
    if not 0.05 < scale < 12:
        return 0, 0.0
    pts = dst[mask.ravel() == 1]
    spread = float(np.prod(np.ptp(pts, axis=0)) / (sa[0] * sa[1])) if len(pts) > 2 else 0.0
    return len(pts), spread


def compare(out_f, ref_im):
    """(agreeing points, share of the output covered, mirrored?) for the better of plain and mirrored."""
    plain = placed(out_f, features(ref_im))
    flip = placed(out_f, features(ref_im.transpose(Image.FLIP_LEFT_RIGHT)))
    best, mirrored = (flip, True) if flip[0] > plain[0] else (plain, False)
    return best[0], best[1], mirrored


def load(path):
    with Image.open(path) as im:
        im.load()
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(bg, im)
        im = im.convert("RGB")
        im.thumbnail((900, 900))
        return im


def run(job, out=None):
    out = out or os.path.join(job, "qa")
    refs_p = os.path.join(job, "refs", "refs.json")
    refs = []
    if os.path.exists(refs_p):
        try:
            with open(refs_p) as fh:
                data = json.load(fh)
        except ValueError as e:
            raise ValueError(f"refs/refs.json is not valid JSON: {e}") from None
        refs = [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []
    refs = [r for r in refs if str(r.get("kind") or "").lower() != "synthetic" and str(r.get("file", "")).lower().endswith(IMG)]
    outs = sorted(os.path.join(r, f) for r, _, fs in os.walk(os.path.join(job, "out")) for f in fs
                  if f.lower().endswith(IMG))
    pairs, notes, loaded, checked = [], [], [], []
    for r in refs:
        try:
            loaded.append((r, load(safeio.confine(os.path.join(job, "refs"), r["file"]))))
        except safeio.UnsafeError:
            notes.append(f"ref outside refs/, ignored: {r['file']}")
        except UNREADABLE:
            notes.append(f"ref not readable: {r['file']}")
    for o in outs:
        try:
            of = features(load(o))
        except UNREADABLE:
            notes.append(f"output not readable, not compared: {o}")
            continue
        checked.append(o)
        for r, ri in loaded:
            points, spread, flip = compare(of, ri)
            if points < PARTIAL or spread < MIN_SPREAD:
                continue
            strong, free = points >= STRONG, reusable(r)
            pairs.append({"file": o, "ref": r["file"], "creator": r.get("creator"), "licence": r.get("licence") or r.get("license"),
                          "points": points, "covers": round(spread, 3), "mirrored": flip,
                          "level": "FAIL" if strong and not free else "WARN",
                          "why": ("strong match; the licence allows reuse, so credit it and log it in provenance.json"
                                  if strong and free else "strong match with a ref we may only learn from"
                                  if strong else "partial match: look at both and decide")})
    pairs.sort(key=lambda p: -p["points"])
    status = "SKIP" if not (checked and loaded) else "FAIL" if any(p["level"] == "FAIL" for p in pairs) else "PASS"
    rep = {"tool": "originality", "status": status, "files": checked, "refs": len(loaded),
           "thresholds": {"strong": STRONG, "partial": PARTIAL}, "pairs": pairs, "notes": notes}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "originality.json"), "w") as fh:
        json.dump(rep, fh, indent=2)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="originality", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job")
    ap.add_argument("--out", help="report folder (default <job>/qa)")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.job):
        print(f"originality: no such job folder: {a.job}", file=sys.stderr)
        return 2
    try:
        rep = run(a.job, a.out)
    except ValueError as e:
        print(f"originality: {e}", file=sys.stderr)
        return 2
    for p in rep["pairs"][:12]:
        print(f"  {p['level']} {os.path.basename(p['file'])} ~ {p['ref']} ({p['points']} points{', mirrored' if p['mirrored'] else ''}): "
              f"{p['why']}")
    for n in rep["notes"]:
        print(f"  note: {n}")
    print(f"  originality: {rep['status']} ({len(rep['files'])} outputs x {rep['refs']} refs)")
    return 1 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
