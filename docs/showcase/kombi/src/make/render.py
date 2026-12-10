# /// script
# dependencies = ["playwright"]
# ///
"""Render SVG or HTML files to PNG with headless Chromium (the layout engine for every word).

  uv run make/render.py in.svg out.png [--w 1200] [--h 0] [--bg "#fff"] [--scale 1]
  uv run make/render.py page.html out.png --w 2400 --h 1600
HTML pages load fonts from make/fonts via file:// (set_content would not), so we goto the file.
"""
import argparse, os, pathlib
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--w", type=int, default=1200); ap.add_argument("--h", type=int, default=0)
ap.add_argument("--bg", default="transparent"); ap.add_argument("--scale", type=float, default=1)
ap.add_argument("--pad", type=int, default=0)
a = ap.parse_args()
src = pathlib.Path(a.src).resolve()
with sync_playwright() as p:
    b = p.chromium.launch()
    if src.suffix == ".svg":
        svg = src.read_text()
        import re
        m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
        vw, vh = float(m.group(3)), float(m.group(4))
        W = a.w - 2 * a.pad
        H = int(round(W * vh / vw)) if not a.h else a.h - 2 * a.pad
        pg = b.new_page(viewport={"width": a.w, "height": H + 2 * a.pad}, device_scale_factor=a.scale)
        html = (f'<html><body style="margin:0;background:{a.bg}"><div style="padding:{a.pad}px">'
                f'<img src="{src.as_uri()}" style="width:{W}px;height:{H}px;display:block"></div></body></html>')
        tmp = src.with_suffix(".render.html"); tmp.write_text(html)
        pg.goto(tmp.as_uri()); pg.wait_for_timeout(200)
        pg.screenshot(path=a.out, omit_background=(a.bg == "transparent"))
        tmp.unlink()
    else:
        pg = b.new_page(viewport={"width": a.w, "height": a.h or 1000}, device_scale_factor=a.scale)
        pg.goto(src.as_uri()); pg.wait_for_load_state("networkidle")
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
        bad = pg.evaluate("""[...document.fonts].filter(f=>f.status!=='loaded').map(f=>f.family+':'+f.status)""")
        if bad: print("FONT WARN", bad)
        pg.screenshot(path=a.out, full_page=not a.h, omit_background=(a.bg == "none"))
    b.close()
print("rendered", a.out)
