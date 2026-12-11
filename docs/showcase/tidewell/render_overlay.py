# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright"]
# ///
"""Render overlay.html to a transparent PNG per frame:
uv run render_overlay.py out_dir [fps] [seconds] [--only f,f] [--ev '{json, same as build_scene.py}']"""
import sys, pathlib, json
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
fps = int(sys.argv[2]) if len(sys.argv) > 2 else 30
dur = float(sys.argv[3]) if len(sys.argv) > 3 else 14.0
only = [int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    pg.goto((pathlib.Path(__file__).parent / "overlay.html").resolve().as_uri())
    pg.evaluate("document.fonts.ready")
    loaded = pg.evaluate("() => [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight)")
    assert len(loaded) == 2, loaded
    print("fonts", loaded)
    if "--ev" in sys.argv:
        pg.evaluate("e => window.setEV(e)", json.loads(sys.argv[sys.argv.index("--ev") + 1]))
    frames = only or range(int(round(fps * dur)))
    for f in frames:
        pg.evaluate(f"window.render({f / fps})")
        pg.screenshot(path=str(out / f"o{f:04d}.png"), omit_background=True)
    b.close()
print("done", len(list(frames)))
