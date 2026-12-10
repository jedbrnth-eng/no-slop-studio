# Full-page screenshots of out/site/index.html at the four gate widths, plus a 1440 above-the-fold frame.
# uv run --with playwright python make/shoot.py
import asyncio, os, sys
from playwright.async_api import async_playwright

JOB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(JOB, "out", "site", "index.html")
OUT = os.path.join(JOB, "out", "screens")
STATES = os.path.join(JOB, "make", "screens_states")  # crit evidence, not deliverables
os.makedirs(OUT, exist_ok=True); os.makedirs(STATES, exist_ok=True)
WIDTHS = [360, 390, 768, 1440]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True)
        for w in WIDTHS:
            h = 900 if w >= 768 else 844
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = await ctx.new_page()
            await pg.goto(URL); await pg.wait_for_timeout(600)
            await pg.evaluate("document.fonts.ready")
            sw = await pg.evaluate("document.documentElement.scrollWidth")
            if sw > w:
                print(f"WARN horizontal scroll at {w}: scrollWidth {sw}")
            fams = await pg.evaluate("[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight)")
            await pg.screenshot(path=f"{OUT}/full_{w}.png", full_page=True)
            await pg.screenshot(path=f"{STATES}/fold_{w}.png")
            if w == 1440:
                # hover state on the chart, for the crit
                await pg.evaluate("window.scrollTo(0, document.getElementById('data').offsetTop - 64)")
                await pg.wait_for_timeout(300)
                box = await pg.locator(".plot-rain").bounding_box()
                await pg.mouse.move(box["x"] + box["width"] * 0.72, box["y"] + box["height"] * 0.5)
                await pg.wait_for_timeout(200)
                await pg.screenshot(path=f"{STATES}/state_hover_{w}.png")
                await pg.locator("#chart").focus()
                await pg.keyboard.press("ArrowLeft")
                await pg.screenshot(path=f"{STATES}/state_focus_{w}.png")
            await ctx.close()
            if w in (390, 1440):  # 2x folds for hero.jpg
                ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
                pg = await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(600)
                await pg.screenshot(path=f"{STATES}/fold_{w}@2x.png")
            print("shot", w, "fonts:", sorted(set(fams)))
            await ctx.close()
        await b.close()

asyncio.run(main())
