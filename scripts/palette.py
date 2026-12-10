#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""Colour system builder: seeds (or an image) -> OKLCH ramps, light + dark tokens, contrast table, swatch sheet.

  uv run scripts/palette.py --seed "#b5302a" --seed "#1f3a8a" --out brand/colour
  uv run scripts/palette.py --image refs/object.jpg --out brand/colour
  uv run scripts/palette.py --seed "#6366f1" --allow-violet --out x      # only with a written reason

What it builds (all maths in OKLab/OKLCH, Bjorn Ottosson's published matrices, gamut-clipped to sRGB by
lowering chroma at fixed L and H, so hue never shifts when a colour is out of gamut):
  neutral   11 steps 50-950, the brand hue at low chroma (tinted greys, never dead #000/#fff)
  accent    11 steps from seed 1; the seed itself is pinned at the step whose L is closest
  secondary 11 steps from seed 2 (if given)
  semantic  success / warning / error, hues pulled a little toward the brand hue and chroma matched,
            then L solved per mode so each one passes 4.5:1 as text
  light, dark  role tokens (bg, surface, border, text, text-muted, accent, accent-fill, on-accent, ...)
            Dark mode is solved separately by L, not inverted.
  contrast  every text/bg role pair: WCAG 2 ratio and APCA Lc (APCA-W3 0.0.98G-4g constants)

Outputs in --out: tokens.json, tokens.css (custom properties, hex with oklch() comments, dark mode via
prefers-color-scheme and [data-theme]), swatches.png, report.txt.

Exit 1 when a required text pair fails WCAG 4.5:1 (3:1 for border-strong) or when a seed is the AI-default
violet (OKLCH hue 265-305 with chroma >= 0.15: Tailwind indigo/violet/purple 500-600 territory) and
--allow-violet is not given. Deep cobalts (chroma < 0.15) are not flagged.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colorlib import contrast_ratio, de, hex_to_rgb, rgb_to_hex  # noqa: E402

STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950]
RAMP_L = [0.985, 0.965, 0.925, 0.869, 0.77, 0.66, 0.555, 0.46, 0.37, 0.28, 0.20]
SEMANTIC_HUES = {"success": 150.0, "warning": 75.0, "error": 27.0}
VIOLET = (265.0, 305.0, 0.15)

# ---------------------------------------------------------------- OKLab / OKLCH (Ottosson 2020)


def _to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _to_gamma(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def srgb_to_oklab(rgb):
    r, g, b = (_to_lin(v / 255.0) for v in rgb[:3])
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def oklab_to_linear(lab):
    L, a, b = lab
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def oklab_to_oklch(lab):
    L, a, b = lab
    C = math.hypot(a, b)
    H = math.degrees(math.atan2(b, a)) % 360 if C > 1e-6 else 0.0
    return (L, C, H)


def oklch_to_oklab(lch):
    L, C, H = lch
    return (L, C * math.cos(math.radians(H)), C * math.sin(math.radians(H)))


def hex_to_oklch(hx):
    return oklab_to_oklch(srgb_to_oklab(hex_to_rgb(hx)))


def in_gamut(lch, eps=1e-6):
    return all(-eps <= v <= 1 + eps for v in oklab_to_linear(oklch_to_oklab(lch)))


def clip_chroma(lch):
    """Keep L and H, binary-search the largest chroma that fits in sRGB."""
    L, C, H = lch
    L = min(1.0, max(0.0, L))
    if in_gamut((L, C, H)):
        return (L, C, H)
    lo, hi = 0.0, C
    for _ in range(30):
        mid = (lo + hi) / 2
        if in_gamut((L, mid, H)):
            lo = mid
        else:
            hi = mid
    return (L, lo, H)


def oklch_to_hex(lch):
    L, C, H = clip_chroma(lch)
    lin = oklab_to_linear(oklch_to_oklab((L, C, H)))
    return rgb_to_hex([min(255, max(0, round(_to_gamma(min(1, max(0, v))) * 255))) for v in lin])


def fmt_oklch(hx):
    L, C, H = hex_to_oklch(hx)
    return f"oklch({L * 100:.1f}% {C:.3f} {H:.1f})"


# ---------------------------------------------------------------- APCA (APCA-W3 0.0.98G-4g)


def _apca_y(rgb):
    r, g, b = ((v / 255.0) ** 2.4 for v in rgb[:3])
    return 0.2126729 * r + 0.7151522 * g + 0.0721750 * b


def apca_lc(text_hex, bg_hex):
    """Signed APCA lightness contrast. Positive = dark text on light bg. Black on white = 106.0."""
    ty, by = _apca_y(hex_to_rgb(text_hex)), _apca_y(hex_to_rgb(bg_hex))
    ty = ty if ty > 0.022 else ty + (0.022 - ty) ** 1.414
    by = by if by > 0.022 else by + (0.022 - by) ** 1.414
    if abs(by - ty) < 0.0005:
        return 0.0
    if by > ty:
        s = (by ** 0.56 - ty ** 0.57) * 1.14
        return 0.0 if s < 0.1 else (s - 0.027) * 100
    s = (by ** 0.65 - ty ** 0.62) * 1.14
    return 0.0 if s > -0.1 else (s + 0.027) * 100


def wcag(a_hex, b_hex):
    return contrast_ratio(hex_to_rgb(a_hex), hex_to_rgb(b_hex))


def apca_level(lc):
    a = abs(lc)
    if a >= 90:
        return "body+ (90)"
    if a >= 75:
        return "body (75)"
    if a >= 60:
        return "content (60)"
    if a >= 45:
        return "large/headline (45)"
    if a >= 30:
        return "spot/non-text (30)"
    return "invisible-ish"


# ---------------------------------------------------------------- palette building


def hue_dist(h1, h2):
    d = (h2 - h1) % 360
    return d - 360 if d > 180 else d


def is_violet(hx):
    L, C, H = hex_to_oklch(hx)
    return VIOLET[0] <= H <= VIOLET[1] and C >= VIOLET[2]


# Claude's brand clay (#D97757, prefetch.io/brands/claude, checked 2026-12-11) and the terracotta copies that make
# AI-made "tasteful" pages look alike. A seed this close needs a reason, like a violet one.
CLAY = ["#D97757", "#C15F3C", "#CC785C", "#DA7756", "#C96442", "#BD5D3A"]


def is_house_clay(hx, tol=0.045):
    L, C, H = hex_to_oklch(hx)
    for c in CLAY:
        l2, c2, h2 = hex_to_oklch(c)
        if abs(L - l2) < tol * 1.5 and abs(C - c2) < tol and abs(hue_dist(H, h2)) < 12:
            return True
    return False


def neutral_ramp(hue, chroma):
    out = {}
    n = len(STEPS)
    for i, (step, L) in enumerate(zip(STEPS, RAMP_L)):
        t = abs(i / (n - 1) - 0.5) * 2  # 0 mid, 1 ends
        out[step] = oklch_to_hex((L, chroma * (1 - 0.5 * t), hue))
    return out


def colour_ramp(seed_hex):
    """11 steps at the shared L ladder, chroma follows a bell (ends muted), seed pinned at nearest-L step."""
    L0, C0, H0 = hex_to_oklch(seed_hex)
    out = {}
    n = len(STEPS)
    pin = min(STEPS, key=lambda s: abs(RAMP_L[STEPS.index(s)] - L0))
    pi = STEPS.index(pin)
    delta = L0 - RAMP_L[pi]
    for i, (step, L) in enumerate(zip(STEPS, RAMP_L)):
        t = abs(i / (n - 1) - 0.45) / 0.55
        bell = 1 - 0.7 * min(1.0, t) ** 2
        L = L + delta * max(0.0, 1 - abs(i - pi) / 3)  # bend the ladder so the pinned seed sits in an even ramp
        out[step] = oklch_to_hex((L, C0 * bell, H0))
    out[pin] = seed_hex.lower()
    return out, pin


def passes(fg, against, target, lc_min=0.0):
    return all(wcag(fg, b) >= target and abs(apca_lc(fg, b)) >= lc_min for b in against)


def solve_l(hue, chroma, against, target, start, direction, lc_min=0.0):
    """Walk L from start (direction -1 darker / +1 lighter) until every bg in `against` reaches target."""
    L = start
    hx = oklch_to_hex((L, chroma, hue))
    for _ in range(120):
        hx = oklch_to_hex((L, chroma, hue))
        if passes(hx, against, target, lc_min):
            return hx
        L += 0.005 * direction
        if not 0.02 < L < 0.99:
            break
    return hx


def walk_ramp(ramp, start_step, against, target, direction, lc_min=0.0):
    idx = STEPS.index(start_step)
    order = STEPS[idx:] if direction > 0 else list(reversed(STEPS[:idx + 1]))
    for s in order:
        if passes(ramp[s], against, target, lc_min):
            return s
    return order[-1]


def semantic_set(brand_hue, accent_hex, chroma, notes):
    out = {}
    for name, h in SEMANTIC_HUES.items():
        shift = max(-12.0, min(12.0, hue_dist(h, brand_hue) * 0.1))
        out[name] = [(h + shift) % 360, chroma]
    # an accent that is itself red/green reads as error/success: push the semantic hue away and say so
    for name, (h, c) in out.items():
        probe = oklch_to_hex((0.55, c, h))
        d = de(probe, accent_hex)
        if d < 15:
            away = -1 if hue_dist(hex_to_oklch(accent_hex)[2], h) < 0 else 1
            out[name][0] = (h + 15 * away) % 360
            notes.append(f"accent is close to {name} (dE2000 {d:.1f}): {name} hue moved 15 deg away; "
                         f"pair {name} with an icon so it never relies on colour alone")
    return {k: tuple(v) for k, v in out.items()}


def build(seeds, neutral_chroma=None, lc_min=60.0):
    notes = []
    accent_seed = seeds[0].lower()
    L0, C0, H0 = hex_to_oklch(accent_seed)
    if C0 < 0.03:
        notes.append("seed 1 is nearly grey: the accent ramp will be quiet; give a chromatic seed for an accent")
    nchroma = neutral_chroma if neutral_chroma is not None else min(0.016, max(0.006, C0 * 0.1))
    ramps = {"neutral": neutral_ramp(H0, nchroma)}
    ramps["accent"], pin = colour_ramp(accent_seed)
    pins = {"accent": pin}
    if len(seeds) > 1:
        ramps["secondary"], pins["secondary"] = colour_ramp(seeds[1].lower())
    sem_c = min(0.17, max(0.09, C0 * 0.9))
    sem = semantic_set(H0, accent_seed, sem_c, notes)
    n, a = ramps["neutral"], ramps["accent"]

    def mode(dark):
        bg, surface = (n[950], n[900]) if dark else (n[50], n[100])
        grounds = [bg, surface]
        d = 1 if not dark else -1  # step direction for "more contrast" on the ramp index
        t = {"bg": bg, "surface": surface, "border": n[800] if dark else n[200]}
        t["border-strong"] = n[walk_ramp(n, 600 if dark else 400, [bg], 3.0, d)]
        t["text"] = n[50] if dark else n[900]
        # muted text and accent text are solved on a continuous L so they sit just past the bar,
        # keeping hierarchy (a ramp step can overshoot and make muted text look like body text)
        t["text-muted"] = solve_l(H0, nchroma, grounds, 4.5, RAMP_L[STEPS.index(500)], -d, lc_min)
        t["accent"] = accent_seed if passes(accent_seed, grounds, 4.5, lc_min) else \
            solve_l(H0, C0, grounds, 4.5, L0, -d, lc_min)
        fill = accent_seed if (dark and L0 > 0.45) or (not dark and L0 < 0.75) else a[400 if dark else 600]
        fL, fC, fH = hex_to_oklch(fill)
        on = max((n[50], n[950]), key=lambda c: wcag(c, fill))
        if not passes(on, [fill], 4.5, lc_min):
            # mid-L seeds (pinks, oranges, violets) fail with both label colours: move the fill the shortest
            # way in L until a light or dark label passes WCAG 4.5 and the APCA floor
            options = []
            for label, direction in ((n[50], -1), (n[950], 1)):
                Lc = fL
                cand = fill
                for _ in range(120):
                    cand = oklch_to_hex((Lc, fC, fH))
                    if passes(label, [cand], 4.5, lc_min):
                        break
                    Lc += 0.005 * direction
                options.append((abs(Lc - fL), cand, label))
            _, fill, on = min(options)
            fL, fC, fH = hex_to_oklch(fill)
            notes.append(f"{'dark' if dark else 'light'} accent-fill moved to {fill} so its label passes "
                         f"4.5:1 and APCA {lc_min:g}")
        t["accent-fill"] = fill
        t["accent-fill-hover"] = oklch_to_hex((fL + (0.06 if dark else -0.06), fC, fH))
        t["on-accent"] = on
        if "secondary" in ramps:
            s = ramps["secondary"]
            sL, sC, sH = hex_to_oklch(seeds[1])
            t["secondary"] = seeds[1].lower() if passes(seeds[1], grounds, 4.5, lc_min) else \
                solve_l(sH, sC, grounds, 4.5, sL, -d, lc_min)
        for name, (h, c) in sem.items():
            t[f"{name}-subtle"] = oklch_to_hex((0.30 if dark else 0.955, 0.045, h))
            t[name] = solve_l(h, c, grounds + [t[f"{name}-subtle"]], 4.6, 0.72 if dark else 0.58,
                              1 if dark else -1, lc_min)
        return t

    return {"ramps": ramps, "pins": pins, "neutral_chroma": nchroma,
            "light": mode(False), "dark": mode(True), "notes": notes}


TEXT_ROLES = ["text", "text-muted", "accent", "secondary", "success", "warning", "error"]


def contrast_table(pal, lc_min=60.0):
    rows = []
    for m in ("light", "dark"):
        t = pal[m]
        pairs = [(fg, bg, 4.5) for fg in TEXT_ROLES if fg in t for bg in ("bg", "surface")]
        pairs += [("on-accent", "accent-fill", 4.5), ("border-strong", "bg", 3.0)]
        pairs += [(n, f"{n}-subtle", 4.5) for n in SEMANTIC_HUES]
        for fg, bg, need in pairs:
            r = wcag(t[fg], t[bg])
            lc = apca_lc(t[fg], t[bg])
            rows.append({"mode": m, "fg": fg, "bg": bg, "fg_hex": t[fg], "bg_hex": t[bg],
                         "wcag": round(r, 2), "apca_lc": round(lc, 1), "need": need,
                         "pass": r >= need, "apca": apca_level(lc),
                         "apca_ok": need < 4.5 or abs(lc) >= lc_min})
    return rows


# ---------------------------------------------------------------- seeds from an image


def seeds_from_image(path, k=2):
    from PIL import Image
    img = Image.open(path).convert("RGB")
    img.thumbnail((256, 256))
    q = img.quantize(12, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    cands = []
    for c, i in counts:
        hx = rgb_to_hex(pal[i * 3:i * 3 + 3])
        L, C, H = hex_to_oklch(hx)
        if c / total < 0.02:
            continue
        cands.append((C * math.sqrt(c / total), hx, H, C))
    cands.sort(reverse=True)
    picked = []
    for score, hx, H, C in cands:
        if C < 0.03:
            continue
        if all(abs(hue_dist(H, hex_to_oklch(p)[2])) > 30 for p in picked):
            picked.append(hx)
        if len(picked) == k:
            break
    if not picked and counts:
        picked = [rgb_to_hex(pal[counts[0][1] * 3:counts[0][1] * 3 + 3])]
    return picked


# ---------------------------------------------------------------- outputs


def write_css(pal, path):
    lines = ["/* Generated by no-slop-studio scripts/palette.py. Hex for delivery, OKLCH in comments. */", ":root {"]
    for rname, ramp in pal["ramps"].items():
        for s, hx in ramp.items():
            lines.append(f"  --{rname}-{s}: {hx}; /* {fmt_oklch(hx)} */")
    lines.append("")
    for k, hx in pal["light"].items():
        lines.append(f"  --{k}: {hx};")
    lines.append("  color-scheme: light;")
    lines.append("}")
    dark = [f"--{k}: {hx};" for k, hx in pal["dark"].items()] + ["color-scheme: dark;"]
    lines.append("@media (prefers-color-scheme: dark) {")
    lines.append('  :root:not([data-theme="light"]) {')
    lines += [f"    {x}" for x in dark]
    lines += ["  }", "}", '[data-theme="dark"] {']
    lines += [f"  {x}" for x in dark]
    lines.append("}")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def _font(size):
    from PIL import ImageFont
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


def ink_for(bg_hex):
    return "#111111" if wcag("#111111", bg_hex) >= wcag("#ffffff", bg_hex) else "#ffffff"


def write_sheet(pal, rows, path, title):
    from PIL import Image, ImageDraw
    sw, sh, pad = 116, 84, 28
    W = pad * 2 + 140 + sw * len(STEPS)
    ramp_h = len(pal["ramps"]) * (sh + 14)
    panel_h = 330
    H = pad + 50 + ramp_h + 30 + panel_h + pad
    im = Image.new("RGB", (W, H), "#f4f4f2")
    d = ImageDraw.Draw(im)
    f12, f14, f18, f24 = _font(12), _font(14), _font(18), _font(24)
    d.text((pad, pad), title, fill="#111111", font=f24)
    y = pad + 50
    for rname, ramp in pal["ramps"].items():
        d.text((pad, y + sh // 2 - 8), rname, fill="#111111", font=f18)
        for i, s in enumerate(STEPS):
            x = pad + 140 + i * sw
            hx = ramp[s]
            d.rectangle([x, y, x + sw - 4, y + sh], fill=hx)
            ink = ink_for(hx)
            pin = " *" if pal["pins"].get(rname) == s else ""
            d.text((x + 8, y + 8), f"{s}{pin}", fill=ink, font=f14)
            d.text((x + 8, y + sh - 36), hx, fill=ink, font=f12)
            L, C, Hh = hex_to_oklch(hx)
            d.text((x + 8, y + sh - 20), f"{L * 100:.0f} {C:.3f} {Hh:.0f}", fill=ink, font=f12)
        y += sh + 14
    y += 16
    pw = (W - pad * 3) // 2
    for j, m in enumerate(("light", "dark")):
        t = pal[m]
        x0 = pad + j * (pw + pad)
        d.rectangle([x0, y, x0 + pw, y + panel_h], fill=t["bg"])
        d.text((x0 + 20, y + 14), f"{m} mode", fill=t["text"], font=f24)
        d.rectangle([x0 + 20, y + 56, x0 + pw - 20, y + panel_h - 20], fill=t["surface"], outline=t["border"], width=2)
        cx, cy = x0 + 40, y + 74

        def num(fg, bg):
            return f"{wcag(t[fg], t[bg]):.1f}:1  Lc {apca_lc(t[fg], t[bg]):.0f}"

        d.text((cx, cy), "Heading in text", fill=t["text"], font=f24)
        d.text((cx + 330, cy + 6), num("text", "surface"), fill=t["text-muted"], font=f12)
        d.text((cx, cy + 40), "Secondary copy in text-muted", fill=t["text-muted"], font=f18)
        d.text((cx + 330, cy + 44), num("text-muted", "surface"), fill=t["text-muted"], font=f12)
        d.text((cx, cy + 72), "A link in accent", fill=t["accent"], font=f18)
        d.text((cx + 330, cy + 76), num("accent", "surface"), fill=t["text-muted"], font=f12)
        d.rounded_rectangle([cx, cy + 108, cx + 180, cy + 150], radius=8, fill=t["accent-fill"])
        d.text((cx + 22, cy + 119), "Primary action", fill=t["on-accent"], font=f18)
        d.text((cx + 196, cy + 122), num("on-accent", "accent-fill"), fill=t["text-muted"], font=f12)
        bx = cx
        for name in SEMANTIC_HUES:
            label = f"{name} {wcag(t[name], t[name + '-subtle']):.1f}"
            tw = d.textlength(label, font=f14) + 24
            d.rounded_rectangle([bx, cy + 172, bx + tw, cy + 202], radius=6, fill=t[f"{name}-subtle"])
            d.text((bx + 12, cy + 179), label, fill=t[name], font=f14)
            bx += tw + 10
        d.line([cx, cy + 222, x0 + pw - 40, cy + 222], fill=t["border-strong"], width=2)
        d.text((cx, cy + 228), f"border-strong {wcag(t['border-strong'], t['bg']):.1f}:1", fill=t["text-muted"], font=f12)
    im.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", action="append", default=[], help="brand hex; first = accent, second = secondary")
    ap.add_argument("--image", help="pick 1-2 seeds from an image (most chromatic large areas, distinct hues)")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--name", default="brand", help="title on the swatch sheet")
    ap.add_argument("--neutral-chroma", type=float, help="override neutral tint chroma (default from seed, 0.006-0.02)")
    ap.add_argument("--apca-min", type=float, default=60.0,
                    help="text roles are also solved to this APCA |Lc| (60 = body content; 0 = WCAG only)")
    ap.add_argument("--allow-violet", action="store_true", help="accept an AI-default violet seed (write why in the brief)")
    a = ap.parse_args(argv)
    seeds = list(a.seed)
    if a.image:
        got = seeds_from_image(a.image, 2 - len(seeds) if len(seeds) < 2 else 0)
        print(f"seeds from image: {', '.join(got) or 'none'}")
        seeds += got
    if not seeds:
        ap.error("give --seed or --image")
    seeds = [rgb_to_hex(hex_to_rgb(s)) for s in seeds]
    os.makedirs(a.out, exist_ok=True)
    pal = build(seeds, a.neutral_chroma, a.apca_min)
    rows = contrast_table(pal, a.apca_min)
    fails = [r for r in rows if not r["pass"]]
    violet = [s for s in seeds if is_violet(s)]
    status = []
    if violet and not a.allow_violet:
        status.append(f"FAIL violet: {', '.join(violet)} sits in the AI-default violet band (OKLCH H 265-305, C >= 0.15). "
                      "Pick a hue from the brand's real-world object, or pass --allow-violet with a written reason.")
    elif violet:
        status.append(f"WARN violet allowed: {', '.join(violet)}")
    clay = [s for s in seeds if is_house_clay(s)]
    if clay:
        status.append(f"WARN house clay: {', '.join(clay)} is the terracotta of the AI 'tasteful' default (Claude's own "
                      "brand). Keep it only if a Steal ref of the subject gave you this colour; cite it in DIRECTIONS.md.")
    for r in fails:
        status.append(f"FAIL {r['mode']} {r['fg']} on {r['bg']}: {r['wcag']}:1 < {r['need']}")
    for r in rows:
        if r["pass"] and not r["apca_ok"]:
            status.append(f"WARN {r['mode']} {r['fg']} on {r['bg']}: APCA Lc {r['apca_lc']} below {a.apca_min:g}; "
                          "fine for large text, too faint for body copy")

    data = {"generator": "no-slop-studio palette.py", "seeds": seeds,
            "seeds_oklch": {s: fmt_oklch(s) for s in seeds},
            "neutral_chroma": round(pal["neutral_chroma"], 4), "pins": pal["pins"],
            "apca_min": a.apca_min, "ramps": {k: {str(s): {"hex": hx, "oklch": fmt_oklch(hx)} for s, hx in v.items()} for k, v in pal["ramps"].items()},
            "light": pal["light"], "dark": pal["dark"], "contrast": rows, "notes": pal["notes"], "status": status}
    json.dump(data, open(os.path.join(a.out, "tokens.json"), "w"), indent=2)
    write_css(pal, os.path.join(a.out, "tokens.css"))
    write_sheet(pal, rows, os.path.join(a.out, "swatches.png"),
                f"{a.name}  seeds {' '.join(seeds)}  (* = seed pinned)")

    lines = [f"seeds: {', '.join(f'{s} {fmt_oklch(s)}' for s in seeds)}",
             f"neutral chroma {pal['neutral_chroma']:.3f} at hue {hex_to_oklch(seeds[0])[2]:.0f}", ""]
    for m in ("light", "dark"):
        lines.append(f"[{m}] " + "  ".join(f"{k}={v}" for k, v in pal[m].items()))
    lines += ["", f"{'mode':<6}{'fg':<15}{'bg':<16}{'WCAG':>7}{'APCA Lc':>9}  verdict"]
    for r in rows:
        v = "ok" if r["pass"] else f"FAIL (<{r['need']})"
        lines.append(f"{r['mode']:<6}{r['fg']:<15}{r['bg']:<16}{r['wcag']:>7.2f}{r['apca_lc']:>9.1f}  {v}; APCA {r['apca']}")
    lines += [""] + [f"note: {n}" for n in pal["notes"]] + status
    lines.append("RESULT: " + ("FAIL" if any(s.startswith("FAIL") for s in status) else "PASS"))
    report = "\n".join(lines)
    open(os.path.join(a.out, "report.txt"), "w").write(report + "\n")
    print(report)
    print(f"wrote {a.out}/tokens.json, tokens.css, swatches.png, report.txt")
    return 1 if any(s.startswith("FAIL") for s in status) else 0


if __name__ == "__main__":
    sys.exit(main())
