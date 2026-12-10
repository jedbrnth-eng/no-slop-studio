# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright"]
# ///
"""Render an HTML page to an exact-size PNG with Playwright, after checking the fonts really loaded.
usage: uv run shoot.py page.html out.png W H [--transparent]"""
import sys, pathlib
from playwright.sync_api import sync_playwright
src, out, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
transparent = "--transparent" in sys.argv
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    pg.goto(pathlib.Path(src).resolve().as_uri())
    pg.evaluate("document.fonts.ready")
    ok = pg.evaluate("""() => ['900','700','600'].map(w => document.fonts.check(w+' 50px Kanit'))""")
    loaded = pg.evaluate("() => [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight)")
    print("fonts check", ok, loaded)
    if not loaded:
        sys.exit("font fallback: no Kanit face loaded")
    pg.screenshot(path=out, omit_background=transparent)
    b.close()
print("wrote", out)
