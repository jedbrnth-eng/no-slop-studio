# Compose hero.jpg: 1440 fold + 390 phone frame on a designed backdrop (pipe-shadow panel with sheet ticks).
# uv run --with playwright python make/hero.py
import asyncio, os, base64
from playwright.async_api import async_playwright

JOB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(JOB, "out", "screens")
F = os.path.join(JOB, "out", "site", "fonts")
def b64(p): return base64.b64encode(open(p, "rb").read()).decode()

from PIL import Image
import io
def b64_at(p, width):
    """Resample a 2x screenshot to the exact display width with Lanczos, so the browser shows it 1:1."""
    im = Image.open(p).convert("RGB")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "PNG"); return base64.b64encode(buf.getvalue()).decode()

W, H = 2400, 1500
ticks_x = "".join(f'<span style="left:{x}px">{i + 1}</span>' for i, x in enumerate(range(150, W, 300)))
ticks_y = "".join(f'<span style="top:{y}px">{"ABCDE"[i]}</span>' for i, y in enumerate(range(150, H - 100, 300)))
page = f"""<!doctype html><html><head><style>
@font-face {{ font-family: B; src: url(data:font/woff2;base64,{b64(os.path.join(F, 'barlowcondensed-600.woff2'))}); }}
@font-face {{ font-family: M; src: url(data:font/woff2;base64,{b64(os.path.join(F, 'plexmono-400.woff2'))}); }}
@font-face {{ font-family: T; src: url(data:font/woff2;base64,{b64(os.path.join(F, 'plexsansthai-400.woff2'))}); }}
html,body {{ margin:0; }}
body {{ width:{W}px; height:{H}px; background:#0e2c33; position:relative; overflow:hidden; font-family:T; }}
.frame {{ position:absolute; inset:40px; border:1.5px solid #2b5059; }}
.tx span, .ty span {{ position:absolute; font:400 18px/1 M; color:#6f9096; }}
.tx span {{ top:12px; }} .ty span {{ left:14px; }}
.desk {{ position:absolute; left:120px; top:120px; width:1680px; border-radius:10px; overflow:hidden;
  box-shadow: 0 0 0 1px rgb(255 255 255 / .10), 0 30px 60px -20px rgb(0 10 12 / .6); }}
.desk .bar {{ height:36px; background:#153940; display:flex; align-items:center; gap:10px; padding-left:16px; }}
.desk .bar i {{ width:12px; height:12px; border-radius:50%; background:#2b5059; display:block; }}
.desk img {{ display:block; width:1680px; }}
.phone {{ position:absolute; right:170px; top:250px; width:470px; padding:14px; border-radius:58px; background:#071d22;
  box-shadow: 0 0 0 1.5px #2b5059, 0 40px 80px -24px rgb(0 0 0 / .7); }}
.phone img {{ display:block; width:442px; border-radius:46px; }}
.cap {{ position:absolute; left:120px; bottom:84px; color:#e3ecec; }}
.cap b {{ font:600 54px/1 B; letter-spacing:.02em; font-weight:600; }}
.cap span {{ display:block; margin-top:10px; font:400 20px/1.4 M; color:#a6bec1; }}
</style></head><body>
<div class="frame"></div><div class="tx">{ticks_x}</div><div class="ty">{ticks_y}</div>
<div class="desk"><div class="bar"><i></i><i></i><i></i></div><img src="data:image/png;base64,{b64_at(os.path.join(JOB, 'make', 'screens_states', 'fold_1440@2x.png'), 1680)}"></div>
<div class="phone"><img src="data:image/png;base64,{b64_at(os.path.join(JOB, 'make', 'screens_states', 'fold_390@2x.png'), 442)}"></div>
<div class="cap"><b>SAOFON SF-1</b><span>Landing page, 1440 and 390 wide. Real HTML, sample data.</span></div>
</body></html>"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True)
        pg = await b.new_page(viewport={"width": W, "height": H})
        await pg.set_content(page); await pg.wait_for_timeout(500)
        await pg.evaluate("document.fonts.ready")
        await pg.screenshot(path=os.path.join(JOB, "out", "hero.png"))
        await b.close()
    from PIL import Image
    Image.open(os.path.join(JOB, "out", "hero.png")).convert("RGB").save(os.path.join(JOB, "out", "hero.jpg"), quality=88)
    os.remove(os.path.join(JOB, "out", "hero.png"))
    print("hero.jpg", W, H)

asyncio.run(main())
