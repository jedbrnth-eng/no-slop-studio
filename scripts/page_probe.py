#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright==1.65.3"]
# ///
"""page_probe: use the page like a visitor would, then report what broke.

  uv run scripts/page_probe.py out/site/index.html --out qa/
  uv run scripts/page_probe.py http://localhost:3000 --widths 1440,768,390 --out qa/

Why: every other gate judges a still picture. A page can screenshot well and still scroll sideways on a phone,
leave a section invisible because its reveal never fired, or give keyboard users no focus ring.

One headless Chromium opens each page at each width (default 1440 and 390), wheels down to the end in small
steps, returns to the top, then uses the controls. Nothing is clicked.

FAIL  overflow        the page scrolls sideways
FAIL  stuck-hidden    text still invisible after a full slow scroll (a reveal that never fired)
FAIL  broken-image    an <img> that loaded nothing
FAIL  script-error    an uncaught JavaScript error
FAIL  no-focus        a control that looks identical with keyboard focus
FAIL  ignores-reduced-motion   endless movement still running under prefers-reduced-motion
WARN  offscreen-motion   endless animations running where nobody can see them
WARN  dead-hover      a button that does not react to the pointer (desktop widths)
WARN  small-target    a control under 24x24 CSS px on a phone width (links inside a sentence are exempt)
WARN  needs-js        most of the text is missing or hidden with JavaScript off

Limits: canvas and requestAnimationFrame loops are counted in the notes, not judged. Menus, dialogs and
aria-hidden parts, collapsed panels, stacked slides and absolutely placed text other than an h1 are left out of
stuck-hidden. A pass means none of these faults, not that the page is good.

Writes <out>/page_probe.json (status PASS | FAIL). Exit 1 on any FAIL, 2 on a usage error or missing browser.
Offscreen and long-session checks follow the method in MengTo/Skills optimize-web-animations; the
control-response idea follows Moddingflow/better-design motion_probe (both MIT). The code is our own.
"""
import argparse
import json
import os
import sys
from urllib.parse import quote, unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safeio  # noqa: E402

FAILS = ("overflow", "stuck-hidden", "broken-image", "script-error", "no-focus", "ignores-reduced-motion")
PHONE = 600
MAX_CONTROLS = 40
CONTROLS = ("button, a[href], [role=button], [role=tab], [role=switch], input:not([type=hidden]), select, "
            "textarea, summary")

HELPERS = r"""
window.__nss = (() => {
  const label = e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ' "' +
    (e.getAttribute('aria-label') || e.innerText || e.textContent || e.value || e.alt || '')
      .replace(/\s+/g, ' ').trim().slice(0, 40) + '"');
  const opacity = e => { let o = 1; for (; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };
  const skip = e => !!e.closest('script,style,noscript,template,dialog,[aria-hidden=true],[hidden],[inert],' +
    '[role=dialog],[role=menu],[role=tooltip],[role=tabpanel],select,option');
  const outOfFlow = e => { for (; e && e !== document.body; e = e.parentElement)
    if (/absolute|fixed/.test(getComputedStyle(e).position)) return true; return false; };
  const texts = () => { const out = new Set(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) if (n.textContent.trim().length > 2 && n.parentElement && !skip(n.parentElement))
      out.add(n.parentElement); return [...out]; };
  const visible = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return s.display !== 'none' && s.visibility === 'visible' && r.width > 1 && r.height > 1 && opacity(e) > .05; };
  const moves = a => { try { return a.effect.getKeyframes().some(k => ['transform', 'translate', 'rotate', 'scale',
    'left', 'top', 'right', 'bottom', 'backgroundPosition', 'backgroundPositionX', 'offsetDistance', 'marginLeft']
    .some(p => p in k)); } catch (_) { return false; } };
  const endless = () => document.getAnimations().filter(a => a.playState === 'running' && a.effect &&
    a.effect.target && a.effect.getTiming().iterations === Infinity && opacity(a.effect.target) > .05 &&
    getComputedStyle(a.effect.target).visibility === 'visible');
  const look = e => { const f = (n, p) => { const s = getComputedStyle(n, p);
      const ring = s.outlineStyle === 'none' || parseFloat(s.outlineWidth) === 0 ? '' : s.outlineStyle + s.outlineWidth + s.outlineColor;
      return [ring, s.boxShadow, s.borderColor, s.borderWidth, s.borderStyle, s.height, s.left, s.top, s.right, s.bottom,
        s.clip, s.clipPath, s.fill, s.stroke, s.backgroundColor, s.backgroundImage, s.backgroundSize,
        s.backgroundPosition, s.color, s.textDecorationLine, s.textDecorationColor, s.textUnderlineOffset, s.transform,
        s.translate, s.scale, s.opacity, s.filter, s.fontWeight, s.width, s.content].join('|'); };
    const kids = [...e.querySelectorAll('*')].slice(0, 12), near = e.parentElement ? [e.parentElement] : [];
    return [e, ...kids, ...near].map(n => f(n, null) + f(n, '::before') + f(n, '::after')).join('~'); };
  // Closed on purpose: inside a collapsed panel, or a slide stacked with one that is showing.
  const closed = e => { let top = e; for (let n = e; n && n !== document.body; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (/hidden|clip/.test(s.overflowX + s.overflowY) && (n.clientHeight <= 1 || n.clientWidth <= 1)) return true;
      if (s.visibility !== 'visible' || parseFloat(s.opacity) <= .05) top = n; }
    const a = top.getBoundingClientRect();
    return !!top.parentElement && [...top.parentElement.children].some(k => {
      if (k === top || !visible(k) || k.textContent.trim().length < 3) return false;  // a photo or scrim is no slide
      const b = k.getBoundingClientRect(), w = Math.min(a.right, b.right) - Math.max(a.left, b.left),
        h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      return w > 0 && h > 0 && w * h > .5 * Math.max(a.width * a.height, b.width * b.height); }); };
  const scroller = () => { const de = document.scrollingElement, canScroll = getComputedStyle(document.body).overflowY !== 'hidden'
      && getComputedStyle(document.documentElement).overflowY !== 'hidden' && de.scrollHeight > innerHeight + 10;
    if (canScroll) return de;
    const area = e => e.clientWidth * e.clientHeight;
    return [...document.querySelectorAll('body, body *')].filter(e => e.scrollHeight > e.clientHeight + 10 &&
      /auto|scroll/.test(getComputedStyle(e).overflowY) && visible(e)).sort((x, y) => area(y) - area(x))[0] || de; };
  return {closed, scroller, label, opacity, texts, visible, outOfFlow, moves, endless, look};
})();
"""

JS_OVERFLOW = r"""() => { const de = document.documentElement, vw = de.clientWidth;
  const before = scrollX; const go = x => scrollTo({left: x, top: scrollY, behavior: 'instant'});
  go(10000); const moved = scrollX; go(before);
  if (moved < 2) return null;
  const wide = [...document.body.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > vw + 1)
    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right);
  return {by: Math.round(moved), culprits: wide.slice(0, 3).map(__nss.label)}; }"""

JS_HIDDEN = r"""() => __nss.texts().filter(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
  return s.display !== 'none' && r.width > 1 && r.height > 1 && (e.closest('h1') || !__nss.outOfFlow(e)) && !__nss.closed(e) &&
    !e.closest('button,a,[role=button],[role=status],[role=alert],[aria-live]') &&  // a state waiting its turn
    (s.visibility !== 'visible' || __nss.opacity(e) <= .05); }).map(__nss.label)"""

JS_IMAGES = r"""() => [...document.images].filter(i => (i.currentSrc || i.getAttribute('src')) && i.complete &&
  !i.naturalWidth).map(i => i.getAttribute('src') || i.currentSrc)"""

JS_OFFSCREEN = r"""() => __nss.endless().filter(a => { const r = a.effect.target.getBoundingClientRect();
  return r.width && r.height && (r.bottom < 0 || r.top > innerHeight); })
  .map(a => (a.animationName || 'script') + ' on ' + __nss.label(a.effect.target))"""

JS_MOVING = r"""() => __nss.endless().filter(__nss.moves)
  .map(a => (a.animationName || 'script') + ' on ' + __nss.label(a.effect.target))"""

JS_SMALL = r"""sel => [...document.querySelectorAll(sel)].filter(e => { if (!__nss.visible(e)) return false;
  const r = e.getBoundingClientRect(); if (r.width >= 24 && r.height >= 24) return false;
  if (e.labels && [...e.labels].some(l => { const q = l.getBoundingClientRect(); return q.width >= 24 && q.height >= 24; })) return false;
  const p = e.parentElement; return !(getComputedStyle(e).display === 'inline' && p &&
    p.textContent.trim().length > e.textContent.trim().length + 3); })
  .map(e => { const r = e.getBoundingClientRect(); return __nss.label(e) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height); })"""

JS_TEXT = "() => __nss.texts().filter(__nss.visible).reduce((n, e) => n + [...e.childNodes]" \
          ".filter(c => c.nodeType === 3).reduce((m, c) => m + c.textContent.trim().length, 0), 0)"

FREEZE = "html,body{scroll-behavior:auto!important}*,*::before,*::after{transition:none!important;animation:none!important}"


ORIGIN = "https://page.localhost"


def site_root(page):
    """The folder a local page may read from: its job or repo, else its own folder."""
    here = d = os.path.dirname(os.path.realpath(page))
    for _ in range(8):
        if os.path.exists(os.path.join(d, "job.json")) or os.path.exists(os.path.join(d, ".git")):
            hidden = any(part.startswith(".") for part in os.path.relpath(here, d).split(os.sep) if part != ".")
            return here if hidden else d  # a page kept in .preview/ sees its own folder only
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    return here


def local_file(page, root, url_path):
    """File for a request, or None. Built sites ask for /assets/x.js, so a path missing under root is retried
    from the page's folder. Dotfiles (.env, .git) and anything outside root are never handed to a page."""
    rel = unquote(url_path).replace("\\", "/").strip("/")
    for base in (os.path.realpath(root), os.path.dirname(os.path.realpath(page))):
        try:
            p = safeio.confine(base, rel or "index.html")
            if os.path.isdir(p):
                p = safeio.confine(p, "index.html")
            p = safeio.confine(base, os.path.relpath(p, base))
        except (safeio.UnsafeError, ValueError):
            continue
        # checked on the resolved path, so no spelling or symlink reaches a dotfile
        if os.path.isfile(p) and not any(x.startswith(".") for x in os.path.relpath(p, base).split(os.sep)):
            return p
    return None


def serve(ctx, target):
    """URL to open. Local pages get a made-up https origin answered from disk inside the browser: file:// blocks
    module and crossorigin scripts, which would fail every built site. No port is opened."""
    if "://" in target:
        return target
    root = site_root(target)

    def answer(route):
        p = local_file(target, root, urlsplit(route.request.url).path)
        if p:
            route.fulfill(path=p)
        else:
            route.fulfill(status=404, body="")
    ctx.route(ORIGIN + "/**", answer)
    return ORIGIN + "/" + quote(os.path.relpath(os.path.realpath(target), root))


def finding(rule, items, fix):
    items = list(dict.fromkeys(str(i) for i in items))
    return {"rule": rule, "level": "FAIL" if rule in FAILS else "WARN", "count": len(items), "items": items[:8],
            "fix": fix}


def scroll_through(pg):
    """Wheel down like a visitor: small steps, so IntersectionObserver and scroll reveals really fire."""
    x, y0 = pg.evaluate("(() => { const s = window.__nssS = __nss.scroller(); if (s === document.scrollingElement) "
                        "return [innerWidth / 2, innerHeight / 2]; const r = s.getBoundingClientRect(); "
                        "return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    pg.mouse.move(x, y0)
    last, still = -1, 0
    for _ in range(400):
        pg.mouse.wheel(0, 350)
        pg.wait_for_timeout(45)
        y = pg.evaluate("""last => { const s = __nssS;  // a widget under the pointer can swallow the wheel
          if (Math.round(s.scrollTop) === last && last + s.clientHeight < s.scrollHeight - 2)
            s.scrollBy({top: 350, behavior: 'instant'});
          return Math.round(s.scrollTop); }""", last)
        still = still + 1 if y == last else 0
        last = y
        if still >= 6:  # a wheel tick can land late, so one repeat is not the end of the page
            break
    pg.wait_for_timeout(900)  # let the last entrance finish


def probe_controls(pg, hover):
    """(controls with no visible focus, controls with no hover change). Styles are compared, nothing is clicked."""
    pg.evaluate("__nss.scroller().scrollTo({left: 0, top: 0, behavior: 'instant'})")
    pg.add_style_tag(content=FREEZE)
    pg.mouse.move(0, 0)
    handles = [h for h in pg.query_selector_all(CONTROLS)
               if h.evaluate("e => __nss.visible(e) && !e.disabled && e.tabIndex >= 0")][:MAX_CONTROLS]
    no_focus, dead = [], []
    pg.keyboard.press("Tab")  # keyboard modality, so :focus-visible applies to focus() below
    for h in handles:
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        rest = h.evaluate("e => __nss.look(e)")
        focused = h.evaluate("e => { e.focus({focusVisible: true}); return [document.activeElement === e, __nss.look(e)]; }")
        name = h.evaluate("e => __nss.label(e)")
        if focused[0] and focused[1] == rest:
            no_focus.append(name)
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        if hover and h.evaluate("e => e.matches('button,[role=button],a') && "
                                "(e.tagName !== 'A' || getComputedStyle(e).display !== 'inline')"):
            try:
                h.hover(timeout=700)
            except Exception:
                continue  # covered or moving: not evidence either way
            if h.evaluate("e => __nss.look(e)") == rest:
                dead.append(name)
            pg.mouse.move(0, 0)
    return no_focus, dead


def probe(browser, target, width, height=900):
    found, notes, errors, failed = [], [], [], []

    def add(rule, items, fix):
        if items:
            found.append(finding(rule, items, fix))

    def page(**ctx):
        c = browser.new_context(viewport={"width": width, "height": height}, **ctx)
        c.add_init_script(HELPERS)
        return c, c.new_page(), serve(c, target)

    ctx, pg, url = page()
    pg.on("requestfailed", lambda r: failed.append(r.url[:120]) if r.resource_type in ("script", "stylesheet", "font") else None)
    pg.on("response", lambda r: failed.append(f"{r.status} {r.url[:120]}") if r.status >= 400 and
          r.request.resource_type in ("script", "stylesheet", "font") else None)
    pg.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:160]))
    pg.goto(url, wait_until="load")
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(500)
    off = pg.evaluate(JS_OFFSCREEN)
    scroll_through(pg)
    off += pg.evaluate(JS_OFFSCREEN)
    add("stuck-hidden", pg.evaluate(JS_HIDDEN),
        "Make the resting state visible and let the script add the entrance, or fix the trigger.")
    add("broken-image", pg.evaluate(JS_IMAGES), "Fix the path or remove the image.")
    add("offscreen-motion", off, "Pause it with an IntersectionObserver when it leaves the screen.")
    over = pg.evaluate(JS_OVERFLOW)
    if over:
        add("overflow", [f"scrolls {over['by']} px sideways"] + over["culprits"],
            "Let the widest element shrink or wrap; overflow-x: clip only hides a decoration that bleeds on purpose.")
    if width <= PHONE:
        add("small-target", pg.evaluate(JS_SMALL, CONTROLS), "Add padding: 44x44 is the goal, 24x24 the floor.")
    canvases = pg.evaluate("document.querySelectorAll('canvas').length")
    if canvases:
        notes.append(f"{canvases} canvas element(s): check by hand that the loop stops off screen")
    text_on = pg.evaluate(JS_TEXT)
    no_focus, dead = probe_controls(pg, hover=width > PHONE)
    add("no-focus", no_focus, "Give :focus-visible a 2px outline with 3:1 contrast.")
    add("dead-hover", dead, "One signal on hover: a colour or surface step.")
    if failed:
        notes.append("did not load: " + "; ".join(dict.fromkeys(failed[:4])))
    add("script-error", errors, "Open the console at this width and fix the error.")
    ctx.close()

    ctx, pg, url = page(reduced_motion="reduce")
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(400)
    moving = pg.evaluate(JS_MOVING)
    scroll_through(pg)  # an endless loop may only start once its section is reached
    moving += pg.evaluate(JS_MOVING)
    add("ignores-reduced-motion", moving,
        "Stop endless movement inside @media (prefers-reduced-motion: reduce).")
    ctx.close()

    ctx, pg, url = page(java_script_enabled=False)
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(200)
    pg.evaluate(HELPERS)  # evaluate still works with page scripts off
    text_off = pg.evaluate(JS_TEXT)
    ctx.close()
    if text_on > 80 and text_off < text_on * 0.5:
        add("needs-js", [f"{text_off} of {text_on} characters readable without JavaScript"],
            "Ship the text visible in the HTML; hide it for an entrance only once the script runs.")
    return {"file": target, "width": width, "status": "FAIL" if any(f["level"] == "FAIL" for f in found) else "PASS",
            "findings": found, "notes": notes}


def run(targets, out="qa", widths=(1440, 390)):
    from playwright.sync_api import sync_playwright
    import load_brake
    load_brake.wait_for_load(label="Chromium page probe")
    os.makedirs(out, exist_ok=True)
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            for t in targets:
                results += [probe(b, t, w) for w in widths]
        finally:
            b.close()
    rep = {"tool": "page_probe", "status": "FAIL" if any(r["status"] == "FAIL" for r in results) else "PASS",
           "files": list(targets), "widths": list(widths), "results": results}
    with open(os.path.join(out, "page_probe.json"), "w") as fh:
        json.dump(rep, fh, indent=2)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="page_probe", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="+", help="HTML files or http(s) URLs")
    ap.add_argument("--widths", default="1440,390")
    ap.add_argument("--out", default="qa")
    a = ap.parse_args(argv)
    missing = [t for t in a.targets if "://" not in t and not os.path.exists(t)]
    if missing:
        print(f"page_probe: no such file: {', '.join(missing)}", file=sys.stderr)
        return 2
    if any("://" in t and not t.startswith(("http://", "https://")) for t in a.targets):
        print("page_probe: only http(s) URLs and local files", file=sys.stderr)
        return 2
    try:
        widths = [int(w) for w in a.widths.split(",") if w.strip()]
    except ValueError:
        print("page_probe: --widths takes integers, e.g. 1440,390", file=sys.stderr)
        return 2
    try:
        rep = run(a.targets, a.out, widths)
    except Exception as e:  # a browser that will not launch is a setup problem, never a pass
        if isinstance(e, ImportError) or "Executable doesn't exist" in str(e) or "playwright install" in str(e):
            print("page_probe: Chromium missing: uv run --with playwright==1.65.3 playwright install chromium",
                  file=sys.stderr)
            return 2
        raise
    for r in rep["results"]:
        for f in r["findings"]:
            print(f"  {f['level']} {os.path.basename(r['file'])}@{r['width']} {f['rule']} ({f['count']}): "
                  f"{'; '.join(f['items'][:3])}\n       Fix: {f['fix']}")
        for n in r["notes"]:
            print(f"  note {os.path.basename(r['file'])}@{r['width']}: {n}")
    print(f"  page probe: {rep['status']} -> {os.path.join(a.out, 'page_probe.json')}")
    return 1 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
