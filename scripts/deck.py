#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright==1.65.3", "pillow"]
# ///
"""deck: HTML slides -> one PDF + one JPG per slide at 1920x1080, from a single headless Chromium.

  uv run scripts/deck.py template --out make/deck.html --title "Harbour Lights"   # starter deck to edit
  uv run scripts/deck.py render make/deck.html --out out/deck                     # slide_01.jpg ... + deck.pdf
  uv run scripts/deck.py render make/deck.html --out out/deck --no-pdf --width 1080 --height 1350

A deck is one HTML file whose slides are `<section class="slide">` elements, each exactly the slide size.
Real type, real layout: fonts load (document.fonts.ready) before any capture, and the PDF keeps text as text.
The template fixes the minimum type sizes (captions >= 34 px at 1920 wide, so they still read at 880 px wide:
check with `studio.py qa` / readability.py) and gives cover, idea, image and close slides to restyle.

One Chromium per run (never parallel renders on a loaded machine; load_brake waits first). If Chromium is
missing: uv run --with playwright==1.65.3 playwright install chromium
"""
import argparse
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import load_brake  # noqa: E402

BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#222}
.slide{width:var(--w);height:var(--h);position:relative;overflow:hidden;background:var(--bg);color:var(--ink);
  font-family:var(--body);page-break-after:always;break-after:page}
.slide img{display:block}
.pad{position:absolute;inset:96px 120px}
.cap{font-size:36px;line-height:1.25}
.label{font-size:34px;line-height:1.2;opacity:.85}
.disp{font-family:var(--display);line-height:.92}
.num{position:absolute;right:120px;bottom:72px;font-size:34px;opacity:.7}
.cover .title{font-size:180px;max-width:1500px}
.idea .big{font-size:132px;max-width:1600px}
.idea .note{position:absolute;left:120px;bottom:120px;max-width:1180px;font-size:40px;line-height:1.3}
.full img.fill{width:100%;height:100%;object-fit:cover}
.full .t{position:absolute;left:64px;bottom:56px;padding:20px 28px;background:var(--bg);color:var(--ink)}
"""

TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>
:root{{--w:{w}px;--h:{h}px;--bg:#f3efe6;--ink:#16161d;--accent:#c8361c;
  --display:Georgia,serif;--body:Helvetica,Arial,sans-serif}}
{css}
</style></head>
<body>
<section class="slide cover"><div class="pad"><div class="disp title">{title}</div></div></section>
<section class="slide idea"><div class="pad"><div class="disp big">The idea in one line you can see.</div></div>
  <p class="note">One sentence on why this beats the best reference. Replace every slide's copy.</p>
  <div class="num">02</div></section>
<section class="slide full"><img class="fill" src="" alt=""><div class="t cap">Caption: what this application proves</div>
  <div class="num">03</div></section>
<section class="slide close"><div class="pad"><div class="disp big">Thank you</div></div></section>
</body></html>
"""


def write_template(out, title="Deck", w=1920, h=1080):
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(TEMPLATE.format(title=html.escape(title), w=w, h=h, css=BASE_CSS))
    return out


def render(deck_html, outdir, w=1920, h=1080, pdf=True, quality=92):
    """Screenshot every .slide to slide_NN.jpg and print the whole deck to deck.pdf in ONE browser session.
    Returns (jpg paths, pdf path or None)."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    os.makedirs(outdir, exist_ok=True)
    load_brake.wait_for_load(label="Chromium deck render")
    jpgs, pdf_path = [], None
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg.goto("file://" + os.path.abspath(deck_html))
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(400)
            n = pg.locator(".slide").count()
            if not n:
                raise ValueError(f"{deck_html}: no <section class=\"slide\"> elements")
            for i in range(n):
                png = os.path.join(outdir, f"slide_{i + 1:02d}.png")
                pg.locator(".slide").nth(i).screenshot(path=png)
                jpg = png[:-4] + ".jpg"
                im = Image.open(png).convert("RGB")
                if im.size != (w, h):
                    im = im.resize((w, h), Image.LANCZOS)
                im.save(jpg, quality=quality)
                os.remove(png)
                jpgs.append(jpg)
            if pdf:
                pdf_path = os.path.join(outdir, "deck.pdf")
                pg.pdf(path=pdf_path, width=f"{w}px", height=f"{h}px", print_background=True,
                       margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        finally:
            b.close()
    return jpgs, pdf_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("template", help="write a starter deck.html")
    t.add_argument("--out", required=True)
    t.add_argument("--title", default="Deck")
    r = sub.add_parser("render", help="deck.html -> slide JPGs + deck.pdf")
    r.add_argument("html")
    r.add_argument("--out", required=True, help="output folder")
    r.add_argument("--no-pdf", action="store_true")
    r.add_argument("--quality", type=int, default=92)
    for q in (t, r):
        q.add_argument("--width", type=int, default=1920)
        q.add_argument("--height", type=int, default=1080)
    a = ap.parse_args(argv)
    if a.cmd == "template":
        print(write_template(a.out, a.title, a.width, a.height))
        return 0
    if not os.path.isfile(a.html):
        print(f"deck: no such file {a.html}", file=sys.stderr)
        return 2
    try:
        jpgs, pdf = render(a.html, a.out, a.width, a.height, not a.no_pdf, a.quality)
    except ImportError:
        print("deck: playwright missing: uv run --with playwright==1.65.3 playwright install chromium", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"deck: {e}", file=sys.stderr)
        return 2
    for j in jpgs:
        print(j)
    if pdf:
        print(pdf)
    print(f"deck: {len(jpgs)} slides at {a.width}x{a.height}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
