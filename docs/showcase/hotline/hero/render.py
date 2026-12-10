# /// script
# dependencies = ["playwright","pillow"]
# ///
"""Render make/hero/hero.html (2400x1500, all type set by Chromium) -> out/hero.jpg q88."""
from playwright.sync_api import sync_playwright
import pathlib
from PIL import Image
H = pathlib.Path(__file__).parent; J = H.parent.parent
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 2400, "height": 1500}, device_scale_factor=1)
    pg.goto((H / "hero.html").resolve().as_uri()); pg.wait_for_load_state("networkidle"); pg.evaluate("document.fonts.ready")
    pg.screenshot(path=str(J / "hero.png")); b.close()
Image.open(J / "hero.png").convert("RGB").save(J / "hero.jpg", quality=88)
print("wrote out/hero.jpg")
