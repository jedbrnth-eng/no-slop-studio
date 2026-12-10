# /// script
# dependencies = ["playwright"]
# ///
"""Build + shoot the HOTLINE screens.
build: src/*.html -> app/*.html, inlining Lucide icons ({{i:name}} / {{i:name:extra-class}}) and the status bar ({{status:HH:MM}}).
shoot: Playwright Chromium, 390x844 CSS px @2x -> ../screens/<name>.png; fails if any font did not load.
usage: uv run make/app/build.py [shoot] [--width 390]"""
import re, sys, pathlib, shutil, json
HERE = pathlib.Path(__file__).parent
SRC, ICONS, OUT = HERE / "src", HERE / "icons", HERE.parent / "screens"

def icon(name, cls=""):
    svg = (ICONS / f"{name}.svg").read_text()
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
    svg = re.sub(r'\s(width|height)="24"', "", svg)
    klass = ("ic " + cls).strip()
    svg = re.sub(r'class="[^"]*"', f'class="{klass}" aria-hidden="true"', svg)
    return re.sub(r"\s+", " ", svg)

STATUS = """<div class="status" aria-hidden="true"><span class="t">{t}</span><span class="sys">
<svg width="18" height="12" viewBox="0 0 18 12"><rect x="0" y="8" width="3" height="4" rx="1" fill="currentColor"/><rect x="5" y="5.5" width="3" height="6.5" rx="1" fill="currentColor"/><rect x="10" y="3" width="3" height="9" rx="1" fill="currentColor"/><rect x="15" y="0" width="3" height="12" rx="1" fill="currentColor" opacity=".35"/></svg>
<svg width="16" height="12" viewBox="0 0 16 12"><path d="M8 11.5 5.6 9a3.4 3.4 0 0 1 4.8 0z M3.3 6.8a6.6 6.6 0 0 1 9.4 0l-1.3 1.3a4.8 4.8 0 0 0-6.8 0z M1 4.5a9.9 9.9 0 0 1 14 0l-1.3 1.3a8 8 0 0 0-11.4 0z" fill="currentColor"/></svg>
<svg width="27" height="13" viewBox="0 0 27 13"><rect x=".5" y=".5" width="23" height="12" rx="3.5" fill="none" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="12" height="9" rx="2" fill="currentColor"/><path d="M25 4.5v4a2 2 0 0 0 0-4z" fill="currentColor" opacity=".4"/></svg>
</span></div>"""

def build():
    shutil.copy(SRC / "app.css", HERE / "app.css")
    for f in sorted(SRC.glob("*.html")):
        s = f.read_text()
        s = re.sub(r"\{\{i:([a-z0-9-]+)(?::([a-z0-9 -]+))?\}\}", lambda m: icon(m.group(1), m.group(2) or ""), s)
        s = re.sub(r"\{\{status:([0-9:]+)\}\}", lambda m: STATUS.format(t=m.group(1)), s)
        (HERE / f.name).write_text(s)
        print("built", f.name)

def shoot(width=390):
    from playwright.sync_api import sync_playwright
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 844}, device_scale_factor=2)
        for f in sorted(HERE.glob("*.html")):
            pg.goto(f.resolve().as_uri()); pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready")
            fams = pg.evaluate("""[...document.fonts].map(f=>f.family+' '+f.weight+' '+f.style+' '+f.status)""")
            bad = [x for x in fams if not x.endswith("loaded")]
            used_bad = pg.evaluate("""(()=>{const out=[];for(const el of document.querySelectorAll('*')){const ff=getComputedStyle(el).fontFamily.split(',')[0].replace(/"/g,'').trim();
              if(el.childNodes.length&&[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())){const w=getComputedStyle(el).fontWeight,st=getComputedStyle(el).fontStyle;
              if(!document.fonts.check(`${st} ${w} 16px "${ff}"`))out.push(ff+' '+w+' '+st)}}return [...new Set(out)]})()""")
            overflow = pg.evaluate("document.documentElement.scrollWidth > innerWidth")
            name = f.stem + ("" if width == 390 else f"-{width}")
            pg.screenshot(path=str(OUT / f"{name}.png"))
            print(f"shot {name}.png  fonts-not-loaded={bad} faces-missing={used_bad} h-overflow={overflow}")
        b.close()

if __name__ == "__main__":
    build()
    if "shoot" in sys.argv:
        w = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 390
        shoot(w)
