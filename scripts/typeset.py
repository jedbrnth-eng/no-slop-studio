#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright==1.65.3"]
# ///
"""typeset: set REAL type over or beside an image and export an exact-size PNG.

Type is laid out by a browser engine (kerning, OpenType features, variable axes, real
line breaking), never painted by an image model or PIL. The script writes an HTML page,
loads the fonts (local files embedded as base64, or Google Fonts), checks that every
requested face actually loaded (a silent fallback to Times is the classic failure), auto-
fits the headline into its box, and screenshots it headless with Playwright.

Usage:
  uv run scripts/typeset.py --template cover --ratio 4:5 --image photo.jpg \
      --headline "Sourdough at four, gone by ten" --sub "Bakery on Soi 38" \
      --display "Young Serif" --text "Albert Sans" --font-dir fonts/ \
      --fg "#F4EFE6" --bg "#1E1A16" --accent "#D9A441" --layout bl --out cover.png

Templates (CSS px; --scale multiplies output pixels):
  poster   1200x1600 (3:4)       full-bleed image, big headline, sub, meta line
  cover    --ratio 1:1 1080x1080 | 4:5 1080x1350 | 9:16 1080x1920
  thumb    1920x1080 at --scale 2 = 3840x2160 (YouTube's recommended size, checked 2026-12)
  quote    1080x1350             quote card: hanging open-quote, attribution
Layout:   tl tc tr ml mc mr bl bc br (3x3 grid inside the margins) | split-l | split-r
          (split-l = image on the left half, type on the right, and vice versa)
Fonts:    --display/--text take a family name or a .ttf/.otf/.woff2 path. Lookup order:
          file path -> --font-dir (folders from `fonts.py get`) -> Fontshare CSS API (for
          Fontshare faces in fonts.json) -> Google Fonts CSS API.
          Missing face = exit 3 unless --allow-fallback.
Safe zones: --safe-zones draws them and the report flags any type inside them.
          9:16 uses Meta's Reels/Stories guide (top 14%, bottom 35%, sides 6%).
Outputs:  --out PNG, plus <out>.html and <out>.json (fonts loaded, sizes, contrast, intrusions).
Exit:     0 ok · 1 layout warning with --strict · 2 playwright/chromium missing or bad args · 3 font missing
"""
import argparse
import base64
import glob
import html
import json
import mimetypes
import os
import re
import sys
import urllib.parse

INSTALL_PW = "uv run --with playwright==1.65.3 playwright install chromium"
INSTALL_HINT = ("playwright is not importable here. Run this script with uv so the PEP 723 header installs it:\n"
                "  uv run scripts/typeset.py ...\n"
                "or install it into your python:  pip install playwright && python -m playwright install chromium\n"
                f"then the browser once:  {INSTALL_PW}")

TEMPLATES = {
    "poster": {"size": (1200, 1600), "layout": "bl", "h_max": 0.16, "sub": 0.030, "box": 0.80, "scale": 1},
    "cover": {"size": (1080, 1350), "layout": "bl", "h_max": 0.13, "sub": 0.034, "box": 0.84, "scale": 1},
    "thumb": {"size": (1920, 1080), "layout": "ml", "h_max": 0.11, "sub": 0.045, "box": 0.56, "scale": 2},
    "quote": {"size": (1080, 1350), "layout": "ml", "h_max": 0.11, "sub": 0.030, "box": 0.84, "scale": 1},
}
RATIOS = {"1:1": (1080, 1080), "4:5": (1080, 1350), "9:16": (1080, 1920), "16:9": (1920, 1080), "3:4": (1200, 1600)}
POS = {"t": "start", "m": "center", "b": "end", "l": "start", "c": "center", "r": "end"}


# ------------------------------------------------------------------ colour

def hex_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"bad hex colour: {h!r}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def contrast(a, b):
    def lum(rgb):
        def ch(c):
            c /= 255
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b_ = (ch(c) for c in rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    la, lb = lum(hex_rgb(a)), lum(hex_rgb(b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# ------------------------------------------------------------------ fonts

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def data_url(path):
    mime = mimetypes.guess_type(path)[0]
    ext = os.path.splitext(path)[1].lower()
    mime = {".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2", ".woff": "font/woff"}.get(ext, mime)
    with open(path, "rb") as f:
        return f"data:{mime or 'application/octet-stream'};base64," + base64.b64encode(f.read()).decode()


def face_rules(alias, files):
    """@font-face rules for local files. Variable files get a weight range; italics by filename."""
    rules = []
    for p in files:
        base = os.path.basename(p)
        italic = bool(re.search(r"italic|oblique", base, re.I))
        weight = "1 1000" if "[" in base or re.search(r"variable|VF", base) else guess_weight(base)
        fmt = {".ttf": "truetype", ".otf": "opentype", ".woff2": "woff2", ".woff": "woff"}[os.path.splitext(p)[1].lower()]
        rules.append(f'@font-face{{font-family:"{alias}";src:url("{data_url(p)}") format("{fmt}");'
                     f'font-weight:{weight};font-style:{"italic" if italic else "normal"};font-display:block}}')
    return "\n".join(rules)


def guess_weight(name):
    table = [("thin", 100), ("hairline", 100), ("extralight", 200), ("ultralight", 200), ("light", 300),
             ("medium", 500), ("semibold", 600), ("demibold", 600), ("extrabold", 800), ("ultrabold", 800),
             ("black", 900), ("heavy", 900), ("bold", 700)]
    n = norm(name)
    for key, w in table:
        if key in n:
            return str(w)
    return "400"


def find_local(family, font_dir):
    if not font_dir or not os.path.isdir(font_dir):
        return []
    want = norm(family)
    hits = []
    for p in glob.glob(os.path.join(font_dir, "**", "*"), recursive=True):
        if os.path.splitext(p)[1].lower() not in (".ttf", ".otf", ".woff2", ".woff"):
            continue
        folder = norm(os.path.basename(os.path.dirname(p)))
        stem = norm(os.path.basename(p).split("[")[0].split("-")[0])
        if folder == want or stem == want:
            hits.append(p)
    return sorted(hits)


def fontshare_slug(family):
    """Slug for Fontshare-hosted families listed in scripts/data/fonts.json, else None."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fonts.json")
    try:
        with open(path, encoding="utf-8") as f:
            fams = json.load(f)["families"]
    except (OSError, ValueError, KeyError):
        return None
    for e in fams:
        if e.get("fontshare_slug") and norm(e["family"]) == norm(family):
            return e["fontshare_slug"]
    return None


def resolve_font(spec, role, weight, italic, font_dir):
    """Return (css_family_name, css_rules, link_url, source)."""
    if spec and os.path.isfile(spec):
        alias = f"ns-{role}"
        return alias, face_rules(alias, [spec]), None, f"file:{spec}"
    files = find_local(spec, font_dir)
    if files:
        return spec, face_rules(spec, files), None, f"local:{len(files)} file(s) in {font_dir}"
    slug = fontshare_slug(spec)
    if slug:  # Fontshare CSS API (ITF FFL allows API use; files are not redistributed)
        url = f"https://api.fontshare.com/v2/css?f[]={slug}@{weight}{'i' if italic else ''}&display=block"
        return spec, "", url, "fontshare"
    q = urllib.parse.quote_plus(spec)
    axis = f":ital,wght@{1 if italic else 0},{weight}"
    url = f"https://fonts.googleapis.com/css2?family={q}{axis}&display=block"
    return spec, "", url, "google-fonts"


# ------------------------------------------------------------------ page

def safe_zones(w, h, template, ratio):
    """List of (name, x, y, w, h) danger rectangles in CSS px."""
    if ratio == "9:16" or (w, h) == (1080, 1920):
        # Meta Ads Guide, Reels/Stories: keep top 14%, bottom 35%, 6% each side free of text and logos.
        return [("top 14% (profile, progress bar)", 0, 0, w, round(h * .14)),
                ("bottom 35% (caption, CTA, actions)", 0, round(h * .65), w, round(h * .35)),
                ("left 6%", 0, 0, round(w * .06), h), ("right 6%", round(w * .94), 0, round(w * .06), h)]
    if template == "thumb":
        # Heuristic, not a published spec: the duration badge sits bottom-right on YouTube thumbnails.
        return [("duration badge (heuristic)", round(w * .80), round(h * .84), round(w * .20), round(h * .16))]
    # Feed 1:1 / 4:5 / posters: no published pixel spec; keep a 5% edge margin.
    m = round(min(w, h) * .05)
    return [("edge 5%", 0, 0, w, m), ("edge 5%", 0, h - m, w, m), ("edge 5%", 0, 0, m, h), ("edge 5%", w - m, 0, m, h)]


def build_html(a, w, h, fonts, zones):
    t = TEMPLATES[a.template]
    disp, text = fonts["display"], fonts["text"]
    margin = round(w * .06) if a.ratio == "9:16" else round(min(w, h) * .055)
    split = a.layout.startswith("split")
    img_css = ""
    if a.image:
        src = a.image if a.image.startswith(("http://", "https://", "data:")) else data_url(a.image)
        img_css = f'background-image:url("{src}");background-size:{a.image_fit};background-position:{a.image_pos};'
    bg = a.bg
    # scrim: gradient of the bg colour toward the text side, so type sits on a known tone
    r, g, b = hex_rgb(bg)
    vpos = a.layout[0] if not split else "m"
    hpos = a.layout[1] if not split else "l"
    direction = {"t": "to bottom", "b": "to top"}.get(vpos, {"l": "to right", "r": "to left"}.get(hpos, "to top"))
    scrim = a.scrim if a.scrim is not None else (0.0 if (split or not a.image) else 0.72)
    scrim_css = (f"linear-gradient({direction}, rgba({r},{g},{b},{scrim}) 0%, rgba({r},{g},{b},{scrim * .7:.3f}) 40%, "
                 f"rgba({r},{g},{b},0) 82%)") if scrim > 0 else "none"
    if split:
        img_side = "left" if a.layout == "split-l" else "right"
        grid_cols = "minmax(0,1fr) minmax(0,1fr)"
        art = f'<div class="art" style="grid-column:{1 if img_side == "left" else 2};grid-row:1"></div>'
        text_col = 2 if img_side == "left" else 1
        stage_bg = f"background:{bg};"
        box_w = "100%"
        align_items, justify = "center", "start"
    else:
        grid_cols = "1fr"
        art = '<div class="art" style="grid-column:1;grid-row:1"></div>' if a.image else ""
        text_col = 1
        stage_bg = f"background:{bg};"
        box_w = f"{round(t['box'] * 100)}%"
        align_items, justify = POS[vpos], POS[hpos]
    text_align = {"start": "left", "center": "center", "end": "right"}[justify] if not split else "left"
    h_max = round(w * t["h_max"]) if a.headline_max is None else a.headline_max
    sub_px = round(w * t["sub"]) if a.sub_size is None else a.sub_size
    upper = "uppercase" if a.uppercase else "none"
    track = a.tracking if a.tracking is not None else (0.0 if a.uppercase else -0.02)
    lead = a.leading if a.leading is not None else (0.92 if a.uppercase else (1.08 if a.template == "quote" else 1.02))
    quote = a.template == "quote"
    head_text = html.escape(a.headline)
    if quote:
        head_text = f'<span class="qm">\u201c</span>{head_text}\u201d'
    meta = f'<p class="meta">{html.escape(a.meta)}</p>' if a.meta else ""
    sub = f'<p class="sub">{html.escape(a.sub)}</p>' if a.sub else ""
    zone_divs = "".join(
        f'<div class="zone" style="left:{x}px;top:{y}px;width:{zw}px;height:{zh}px">'
        + (f'<span>{html.escape(n)}</span>' if zw >= 240 else '') + '</div>'
        for n, x, y, zw, zh in zones) if a.safe_zones else ""
    links = "".join(f'<link rel="stylesheet" href="{html.escape(f["link"])}">' for f in fonts.values() if f["link"])
    rules = "\n".join(f["rules"] for f in fonts.values() if f["rules"])
    return f"""<!doctype html><html lang="{a.lang}"><head><meta charset="utf-8">{links}
<style>
{rules}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{w}px;height:{h}px;overflow:hidden;background:{bg}}}
body{{-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;font-kerning:normal;font-synthesis:none}}
.stage{{position:relative;width:{w}px;height:{h}px;display:grid;grid-template-columns:{grid_cols};grid-template-rows:1fr;{stage_bg}}}
.art{{width:100%;height:100%;background-repeat:no-repeat;{img_css}}}
.scrim{{grid-column:1/-1;grid-row:1;background:{scrim_css};pointer-events:none}}
.pad{{grid-column:{text_col};grid-row:1;padding:{margin}px;display:grid;grid-template-columns:minmax(0,1fr);min-width:0;align-items:{align_items};justify-items:{justify};z-index:2}}
.box{{width:{box_w};max-width:100%;min-width:0;max-height:100%;display:flex;flex-direction:column;gap:{round(sub_px * .9)}px;text-align:{text_align};color:{a.fg}}}
.head{{font-family:"{disp['family']}";font-weight:{a.display_weight};font-style:{'italic' if a.display_italic else 'normal'};
  font-size:{h_max}px;line-height:{lead};letter-spacing:{track}em;text-transform:{upper};text-wrap:balance;
  overflow-wrap:normal;word-break:normal;hyphens:manual;font-optical-sizing:auto;font-feature-settings:"kern" 1}}
.qm{{display:inline-block;margin-left:-0.42em;width:0.42em;color:{a.accent or a.fg}}}
.sub{{font-family:"{text['family']}";font-weight:{a.text_weight};font-size:{sub_px}px;line-height:1.35;
  text-wrap:pretty;max-width:34ch;opacity:.92}}
.meta{{font-family:"{text['family']}";font-weight:{a.text_weight};font-size:{round(sub_px * .72)}px;line-height:1.3;
  letter-spacing:.06em;text-transform:uppercase;color:{a.accent or a.fg};font-variant-numeric:tabular-nums}}
.rule{{width:{round(sub_px * 2.2)}px;height:{max(2, round(sub_px * .09))}px;background:{a.accent or a.fg}}}
.zone{{position:absolute;background:rgba(255,40,40,.22);outline:2px dashed rgba(255,40,40,.9);outline-offset:-2px;z-index:9}}
.zone span{{position:absolute;left:8px;top:6px;font:600 18px/1 ui-monospace,monospace;color:#fff;text-shadow:0 1px 2px #000}}
</style></head><body><div class="stage">{art}<div class="scrim"></div>
<div class="pad"><div class="box">{'<div class="rule"></div>' if (a.accent and not quote) else ''}<h1 class="head">{head_text}</h1>{sub}{meta}</div></div>
{zone_divs}</div></body></html>"""


FIT_JS = """async ([minPx]) => {
  await document.fonts.ready;
  const head = document.querySelector('.head');
  const box = document.querySelector('.box');
  const pad = document.querySelector('.pad');
  const padPx = parseFloat(getComputedStyle(pad).paddingTop);
  const avail = () => pad.clientHeight - padPx * 2;
  const availW = () => pad.clientWidth - padPx * 2;
  let size = parseFloat(getComputedStyle(head).fontSize);
  const fits = () => {
    // every word must fit on one line (no mid-word breaks) and the block must fit the pad
    const overflowX = head.scrollWidth > head.clientWidth + 1 || box.getBoundingClientRect().width > availW() + 1;
    return !overflowX && box.scrollHeight <= avail() + 1;
  };
  let steps = 0;
  while (!fits() && size > minPx) { size = Math.max(minPx, size * 0.96); head.style.fontSize = size + 'px'; steps++; }
  const lines = Math.round(head.getBoundingClientRect().height / parseFloat(getComputedStyle(head).lineHeight || size));
  const rect = el => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; };
  const els = [...document.querySelectorAll('.head,.sub,.meta')].map(e => ({cls: e.className, rect: rect(e)}));
  return {size: Math.round(size), fits: fits(), steps, lines, els};
}"""


def run(a):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(INSTALL_HINT, file=sys.stderr)
        return 2
    t = TEMPLATES[a.template]
    if a.size:
        w, h = (int(v) for v in a.size.lower().split("x"))
    elif a.ratio:
        w, h = RATIOS[a.ratio]
    else:
        w, h = t["size"]
    scale = a.scale if a.scale else t["scale"]
    if a.layout is None:
        a.layout = "ml" if (a.ratio == "9:16" and a.template == "cover") else t["layout"]
    if a.layout not in ("tl", "tc", "tr", "ml", "mc", "mr", "bl", "bc", "br", "split-l", "split-r"):
        print(f"bad --layout {a.layout}", file=sys.stderr)
        return 2
    if a.layout.startswith("split") and not a.image:
        print("--layout split-* needs --image", file=sys.stderr)
        return 2
    for c in (a.fg, a.bg) + ((a.accent,) if a.accent else ()):
        hex_rgb(c)

    fonts = {}
    for role, spec, wt, it in (("display", a.display, a.display_weight, a.display_italic),
                               ("text", a.text or a.display, a.text_weight, False)):
        fam, rules, link, src = resolve_font(spec, role, wt, it, a.font_dir)
        fonts[role] = {"family": fam, "rules": rules, "link": link, "source": src, "weight": wt, "italic": it}
    zones = safe_zones(w, h, a.template, a.ratio)
    page_html = build_html(a, w, h, fonts, zones)
    out = a.out
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(os.path.splitext(out)[0] + ".html", "w", encoding="utf-8") as f:
        f.write(page_html)

    report = {"out": out, "template": a.template, "css_size": [w, h], "px_size": [w * scale, h * scale],
              "layout": a.layout, "fonts": {}, "warnings": []}
    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True)
            except Exception as e:  # browser binary missing
                if "Executable doesn't exist" in str(e) or "playwright install" in str(e):
                    print(f"Chromium for playwright is missing. Install it once with:\n  {INSTALL_PW}", file=sys.stderr)
                    return 2
                raise
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
            page.set_content(page_html, wait_until="networkidle", timeout=60000)
            missing = []
            for role, f in fonts.items():
                style = "italic " if f["italic"] else ""
                got = page.evaluate("async (d) => (await document.fonts.load(d, 'Hamburgefontsiv')).map(f => f.family)",
                                    f'{style}{f["weight"]} 64px "{f["family"]}"')
                ok = len(got) > 0
                report["fonts"][role] = {"family": f["family"], "source": f["source"], "loaded": ok,
                                         "weight": f["weight"], "italic": f["italic"]}
                if not ok:
                    missing.append(f"{role}: {f['family']} ({f['source']})")
            if missing and not a.allow_fallback:
                browser.close()
                print("FONT MISSING (browser would fall back to a default face):\n  " + "\n  ".join(missing) +
                      "\nFix: `uv run scripts/fonts.py get \"<Family>\" --dest fonts/` and pass --font-dir fonts/, "
                      "or pass a font file path.", file=sys.stderr)
                return 3
            fit = page.evaluate(FIT_JS, [max(12, round(w * .045))])
            page.screenshot(path=out, full_page=False, omit_background=False)
            browser.close()
    except Exception as e:
        print(f"typeset: render failed: {e}", file=sys.stderr)
        return 2

    report.update(headline_px=fit["size"], headline_lines=fit["lines"], fitted=fit["fits"], shrink_steps=fit["steps"])
    if not fit["fits"]:
        report["warnings"].append("headline does not fit even at the minimum size: cut words")
    words = len(a.headline.split())
    if a.template == "thumb" and words > 5:
        report["warnings"].append(f"thumbnail headline has {words} words; 5 or fewer reads at feed size")
    if a.template == "cover" and a.ratio == "9:16" and words > 7:
        report["warnings"].append(f"reel cover headline has {words} words; keep the hook short")
    for el in fit["els"]:
        x, y, ew, eh = el["rect"]
        for name, zx, zy, zw, zh in zones:
            if x < zx + zw and x + ew > zx and y < zy + zh and y + eh > zy:
                report["warnings"].append(f".{el['cls']} intrudes into safe zone '{name}'")
    if not a.image or a.layout.startswith("split") or (a.scrim or 0) >= 0.8:
        cr = contrast(a.fg, a.bg)
        report["contrast_fg_bg"] = round(cr, 2)
        if cr < 4.5:
            report["warnings"].append(f"fg/bg contrast {cr:.2f}:1 is under 4.5:1 for the sub line")
    else:
        report["contrast_fg_bg"] = None
        report["note"] = "type sits on an image: run brand_check/qa_gate on the PNG and view it at 100%"
    with open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print(f"wrote {out} ({w * scale}x{h * scale}px) · headline {fit['size']}px/{fit['lines']} line(s) · "
          + " · ".join(f"{r}={v['family']}[{'ok' if v['loaded'] else 'FALLBACK'}]" for r, v in report["fonts"].items()))
    for wmsg in report["warnings"]:
        print("WARN", wmsg)
    return 1 if (a.strict and report["warnings"]) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Set real type over/beside an image; export exact-size PNG.")
    ap.add_argument("--template", choices=list(TEMPLATES), default="cover")
    ap.add_argument("--ratio", choices=list(RATIOS), help="cover/poster/quote aspect (cover default 4:5)")
    ap.add_argument("--size", help="override CSS size, e.g. 1500x500")
    ap.add_argument("--scale", type=int, help="device pixel ratio (thumb defaults to 2 -> 3840x2160)")
    ap.add_argument("--image", help="image path or URL (full-bleed, or one half with split-*)")
    ap.add_argument("--image-fit", default="cover", choices=["cover", "contain"])
    ap.add_argument("--image-pos", default="50% 50%", help="CSS background-position, e.g. '30%% 40%%'")
    ap.add_argument("--layout", help="tl tc tr ml mc mr bl bc br split-l split-r")
    ap.add_argument("--headline", required=True)
    ap.add_argument("--sub", help="supporting line (12 words or fewer reads best)")
    ap.add_argument("--meta", help="small line: date, place, attribution for quotes")
    ap.add_argument("--display", required=True, help="display family name or font file")
    ap.add_argument("--text", help="text family name or font file (default: display)")
    ap.add_argument("--font-dir", help="folder of fonts (e.g. from fonts.py get)")
    ap.add_argument("--display-weight", type=int, default=400)
    ap.add_argument("--text-weight", type=int, default=400)
    ap.add_argument("--display-italic", action="store_true")
    ap.add_argument("--uppercase", action="store_true", help="caps headline (tracking 0, leading .92)")
    ap.add_argument("--tracking", type=float, help="headline letter-spacing in em (default -0.02, caps 0)")
    ap.add_argument("--leading", type=float, help="headline line-height (default 1.02, caps .92)")
    ap.add_argument("--headline-max", type=int, help="starting headline px before auto-fit")
    ap.add_argument("--sub-size", type=int, help="sub line px")
    ap.add_argument("--fg", default="#F2EEE6", help="type colour (hex)")
    ap.add_argument("--bg", default="#15130F", help="background / scrim colour (hex)")
    ap.add_argument("--accent", help="accent hex: rule, meta line, quote mark")
    ap.add_argument("--scrim", type=float, help="0..1 gradient of bg behind the type (default .72 on full-bleed images)")
    ap.add_argument("--safe-zones", action="store_true", help="draw platform safe zones on the PNG")
    ap.add_argument("--lang", default="en", help="html lang (th, ja, zh ... affects line breaking)")
    ap.add_argument("--allow-fallback", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 on any layout warning")
    ap.add_argument("--out", default="typeset.png")
    a = ap.parse_args(argv)
    if a.template == "cover" and not a.ratio and not a.size:
        a.ratio = "4:5"
    try:
        return run(a)
    except ValueError as e:
        print(f"typeset: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
