#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""No-Slop Studio brand checks. Pure Python + Pillow.

  contrast  python3 brand_check.py contrast --tokens tokens.json [--pairs text:bg,muted:bg]
            WCAG ratio for every text/background pair (default: every pair). Body text needs >= 4.5,
            large text and UI parts >= 3. Exit 1 if a named pair fails 4.5.
  clash     python3 brand_check.py clash appA=#e4572e appB=#e8603c personal=#c5352b
            CIEDE2000 between every pair of signature colours. < 5 CLASH, 5-8 CLOSE, > 8 ok.
  palette   python3 brand_check.py palette <image> [--tokens tokens.json] [-n 8]
            Dominant colours of an image, each matched to its nearest brand token.
  retired   python3 brand_check.py retired --retired "#f1ecdf,#c5352b,Archivo" <dir-or-file>...
            Grep files for retired hex values or font names. Exit 1 on any hit.
"""
import argparse
import itertools
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colorlib import contrast_ratio, de, hex_to_rgb, load_tokens, rgb_to_hex  # noqa: E402


def cmd_contrast(a):
    t = load_tokens(a.tokens)
    pairs = []
    if a.pairs:
        for p in a.pairs.split(","):
            fg, bg = p.split(":")
            pairs.append((fg.strip(), bg.strip()))
    else:
        pairs = list(itertools.permutations(t.keys(), 2))
    bad = 0
    print(f"{'fg':<28}{'bg':<28}{'ratio':>7}  verdict")
    for fg, bg in pairs:
        if fg not in t or bg not in t:
            print(f"missing token: {fg} or {bg}")
            bad += 1
            continue
        r = contrast_ratio(hex_to_rgb(t[fg]), hex_to_rgb(t[bg]))
        v = "AA body" if r >= 4.5 else ("large/UI only" if r >= 3 else "FAIL")
        if a.pairs and r < 4.5:
            bad += 1
        print(f"{fg:<28}{bg:<28}{r:>7.2f}  {v}")
    return 1 if bad else 0


def cmd_clash(a):
    cols = {}
    for item in a.colours:
        name, hx = item.split("=")
        cols[name] = hx
    worst = 0
    for (n1, c1), (n2, c2) in itertools.combinations(cols.items(), 2):
        d = de(c1, c2)
        v = "CLASH" if d < 5 else ("CLOSE" if d < 8 else "ok")
        if d < 5:
            worst = 1
        print(f"{n1} {c1}  vs  {n2} {c2}:  dE2000 {d:5.1f}  {v}")
    return worst


def cmd_palette(a):
    from PIL import Image
    img = Image.open(a.image).convert("RGB")
    img.thumbnail((300, 300))
    q = img.quantize(a.n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: a.n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts) or 1
    t = load_tokens(a.tokens) if a.tokens else {}
    for c, i in counts:
        hx = rgb_to_hex(pal[i * 3:i * 3 + 3])
        line = f"{hx}  {c / total:6.1%}"
        if t:
            name, d = min(((k, de(hx, v)) for k, v in t.items()), key=lambda x: x[1])
            line += f"   nearest {name} {t[name]} dE {d:.1f}" + ("  OFF-BRAND" if d > 18 else "")
        print(line)
    return 0


# CSS keywords that start with a common font name (text-justify: inter-word, ...): not a font use.
CSS_KEYWORD_TAIL = r"-(?:word|character|ideograph|cluster|block|inline)\b"


def retired_pattern(needles):
    """One regex for retired tokens. Hex values match whole (#fff never hits #ffffff); font names match as
    words, so 'Inter' finds font-family: Inter, "Inter Tight", Inter-Bold.woff2 and --font-inter, but not
    pointer-events, interface, winter or text-justify: inter-word."""
    parts = []
    for n in needles:
        if re.fullmatch(r"#?[0-9a-fA-F]{3,8}", n) and n.startswith("#"):
            parts.append(re.escape(n) + r"(?![0-9a-fA-F])")
        else:
            parts.append(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_]|" + CSS_KEYWORD_TAIL + ")")
    return re.compile("|".join(parts), re.I)


def cmd_retired(a):
    needles = [n.strip() for n in a.retired.split(",") if n.strip()]
    pat = retired_pattern(needles)
    hits = 0
    for p in a.paths:
        walk = [p] if os.path.isfile(p) else [os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs]
        for f in walk:
            if "/.git/" in f:
                continue
            try:
                for ln, line in enumerate(open(f, encoding="utf-8", errors="ignore"), 1):
                    if pat.search(line) and "~~" not in line and "retired" not in line.lower():
                        hits += 1
                        print(f"{f}:{ln}: {line.strip()[:140]}")
            except OSError:
                pass
    print(f"retired hits: {hits}")
    return 1 if hits else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("contrast"); c.add_argument("--tokens", required=True); c.add_argument("--pairs")
    k = sub.add_parser("clash"); k.add_argument("colours", nargs="+")
    p = sub.add_parser("palette"); p.add_argument("image"); p.add_argument("--tokens"); p.add_argument("-n", type=int, default=8)
    r = sub.add_parser("retired"); r.add_argument("--retired", required=True); r.add_argument("paths", nargs="+")
    a = ap.parse_args()
    return {"contrast": cmd_contrast, "clash": cmd_clash, "palette": cmd_palette, "retired": cmd_retired}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
