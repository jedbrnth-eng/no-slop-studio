#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright", "pillow"]
# ///
"""inspo: pull LOOK-ONLY inspiration from the sites designers actually use, into refs/ next to your licensed refs.

  uv run scripts/inspo.py pull --query "risograph poster" --site pinterest,dribbble,behance --limit 6 --out jobs/x/refs
  uv run scripts/inspo.py pull --query "night market food app" --site dribbble,cosmos --out jobs/x/refs
  uv run scripts/inspo.py links --query "workshop garage identity"      # deep links for sites that need your login
  uv run scripts/inspo.py --list

How it works: a headless Chromium with a fresh, logged-out profile opens ONE public search page per site, scrolls
twice, and keeps the largest images with the link to the shot/pin/project they belong to. No accounts, no cookies,
no API keys, a pause between downloads, a hard cap of 20 per site. It is the agent doing what a designer does with a
moodboard: look, save a thumbnail, note the lesson, credit the maker.

What it is NOT: a licence. Everything pulled here is someone's copyrighted work. It is saved with kind "look-only"
and licence "look-only (all rights reserved)":
  - `studio.py status` reports it apart ("N real (licensed), M look-only"): look-only refs count toward the ref
    minimum only up to a third of it, and never toward source families;
  - it can teach a lesson ("Steal: layout"), never pixels: don't trace, paste, or feed it to an image model as an
    init image for anything you ship;
  - `make_board.py --public` leaves it off any board you publish;
  - credit the original maker, not the reposter (Pinterest pins are often reposts; follow the link).
If a site serves a login wall, a captcha, or an error, the script reports it and moves on. It never tries to get
around a block. For sites that need a login (Savee, Mobbin, Awwwards collections), `links` prints the URLs for the
owner to open in their own browser.

Only real results are kept: an image counts when its own link is a result page on the site itself
(dribbble /shots/<id>, behance /gallery/<id>, pinterest /pin/<id>, cosmos /e/<id>, are.na /block/<id>,
fontsinuse /uses/<id>); ads, Adobe Stock tiles, /popular, tag and category tiles are dropped, and `url` is that
item's page, never the search page. A non-2xx page with no result items is reported as blocked.

Sites checked live 2026-12-10 (logged out, headless): dribbble (http 202), behance (http 403 but renders
/gallery/ results), arena, cosmos (tiles carry data-elt-id -> /e/<id>) and fontsinuse give linked results;
pinterest renders gated pins with no /pin/ links, so it usually yields nothing logged out; savee and mobbin show a
login wall; awwwards returns 403.
"""
import argparse
import io
import json
import os
import re
import sys
import time
import urllib.parse
from datetime import date

SITES = {
    # name: (search URL template, discipline note)
    "pinterest": ("https://www.pinterest.com/search/pins/?q={q}", "everything; trace pins back to the maker"),
    "dribbble": ("https://dribbble.com/search/{qd}", "UI, icons, illustration, brand marks"),
    "behance": ("https://www.behance.net/search/projects/{q}", "whole brand systems, packaging, case studies"),
    "arena": ("https://www.are.na/search/{q}", "curated channels: art direction, type, odd references"),
    "cosmos": ("https://www.cosmos.so/search/{q}", "art direction, photography, editorial, fashion"),
    "fontsinuse": ("https://fontsinuse.com/search?terms={q}", "type in the wild, with the fonts named"),
}
LOGIN_SITES = {
    "savee": "https://savee.it/search/?q={q}",
    "mobbin": "https://mobbin.com/search/apps/ios?q={q}",
    "awwwards": "https://www.awwwards.com/websites/?text={q}",
    "godly": "https://godly.website/?search={q}",
    "the-dieline": "https://thedieline.com/?s={q}",
    "brand-new": "https://www.underconsideration.com/brandnew/?s={q}",
    "artstation": "https://www.artstation.com/search?query={q}",
    "fonts-in-use": "https://fontsinuse.com/search?terms={q}",
}
MAX_PER_SITE = 20
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
JUNK = re.compile(r"avatar|profile|logo-|/icons?/|sprite|emoji|favicon|placeholder|new-home/grid", re.I)

COLLECT_JS = """() => {
  const out = [];
  for (const i of document.images) {
    const w = i.naturalWidth, h = i.naturalHeight;
    const src = i.currentSrc || i.src || '';
    if (w < 200 || h < 150 || !src.startsWith('http')) continue;
    const a = i.closest('a');
    // Many grids put the link next to the image, not around it: collect anchors from the tile
    // (ancestors up to 6 levels, stopping before a container that holds several images).
    const hrefs = [];
    let n = i;
    for (let k = 0; k < 6 && n; k++) {
      n = n.parentElement;
      if (!n || n.querySelectorAll('img').length > 2) break;
      for (const x of n.querySelectorAll('a[href]')) if (!hrefs.includes(x.href)) hrefs.push(x.href);
    }
    const tile = i.closest('[data-elt-id]');  // Cosmos tiles are buttons carrying the element id
    out.push({src, w, h, alt: (i.alt || '').slice(0, 140), href: a ? a.href : '', hrefs: hrefs.slice(0, 12),
              elt: tile ? tile.getAttribute('data-elt-id') : ''});
  }
  return out;
}"""

# Where a real result links on each site (checked live, logged out, headless, 2026-12-10). Anything else on the
# page (ads, Adobe Stock tiles, /popular and tag/category pages, profiles, help links) is not a result.
SITE_HOST = {"pinterest": "pinterest.", "dribbble": "dribbble.com", "behance": "behance.net", "arena": "are.na",
             "cosmos": "cosmos.so", "fontsinuse": "fontsinuse.com"}
ITEM_PATH = {
    "pinterest": re.compile(r"^/pin/\d+"),
    "dribbble": re.compile(r"^/shots/\d+"),
    "behance": re.compile(r"^/gallery/\d+"),
    "arena": re.compile(r"^/block/\d+"),
    "cosmos": re.compile(r"^/e/\d+"),
    "fontsinuse": re.compile(r"^/uses/\d+"),
}
JUNK_LINK = re.compile(r"/ads?(/|$)|buysellads|stock\.adobe\.com|/popular(/|$)|/tags?/|/search(/|\?|$)|"
                       r"/categor(y|ies)/|/explore(/|$)|[?&]ref=ad", re.I)


def valid_link(site, href):
    """True when href is one result's own page on the site itself (not an ad, stock tile or category page)."""
    if not href:
        return False
    u = urllib.parse.urlparse(href)
    if u.scheme not in ("http", "https") or JUNK_LINK.search(href):
        return False
    host = u.netloc.lower().split(":")[0]
    if site == "pinterest":  # pinterest.com, pinterest.co.uk, th.pinterest.com ...
        on_site = re.search(r"(^|\.)pinterest\.[a-z.]+$", host) is not None
    else:
        on_site = host == SITE_HOST[site] or host.endswith("." + SITE_HOST[site])
    if not on_site:
        return False
    return bool(ITEM_PATH[site].match(u.path))


def item_link(site, f):
    """The result's own link: the wrapping anchor, else the first valid anchor in its tile, else (Cosmos)
    the element page built from the tile's id. '' when the image is not a result."""
    if site == "cosmos" and str(f.get("elt") or "").isdigit():
        return f"https://www.cosmos.so/e/{f['elt']}"
    for h in [f.get("href", "")] + list(f.get("hrefs") or []):
        if valid_link(site, h):
            return re.sub(r"[?#].*$", "", h)
    return ""


def search_url(site, query):
    tpl = SITES[site][0] if site in SITES else LOGIN_SITES[site]
    return tpl.format(q=urllib.parse.quote(query), qd=urllib.parse.quote(query.strip().lower().replace(" ", "-")))


def upscale_src(site, src):
    """Ask the CDN for a bigger rendition where the URL pattern is well known; otherwise keep it."""
    if site == "pinterest":
        return re.sub(r"i\.pinimg\.com/\d+x/", "i.pinimg.com/564x/", src)
    if site == "dribbble":
        return re.sub(r"resize=\d+x\d*", "resize=800x", src)
    if site == "cosmos":
        return re.sub(r"([?&])w=\d+", r"\g<1>w=800", src)
    return src


def pick(site, found, limit):
    """Keep only real results: images whose own link is a shot/pin/project/element on the site itself
    (ads, Adobe Stock tiles, /popular, tag and category tiles and unlinked images go). Drop duplicates,
    biggest first. Each kept item's href is its own page."""
    seen, keep = set(), []
    for f in sorted(found, key=lambda f: -(f["w"] * f["h"])):
        src = f["src"]
        key = re.sub(r"[?#].*$", "", src)
        if key in seen or JUNK.search(src):
            continue
        link = item_link(site, f)
        if not link or link in seen:
            continue
        seen.update((key, link))
        keep.append(dict(f, src=upscale_src(site, src), href=link))
    return keep[:limit]


def blank(im):
    """True for solid or blurred-placeholder tiles: almost no detail at thumbnail size."""
    from PIL import ImageFilter, ImageStat
    small = im.convert("L").resize((64, 64))
    edges = small.filter(ImageFilter.FIND_EDGES)
    return ImageStat.Stat(small).stddev[0] < 6 or ImageStat.Stat(edges).mean[0] < 2.5


def slug(s, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:n].strip("-") or "untitled"


def next_index(refs):
    nums = [int(m.group(1)) for r in refs for m in [re.match(r"(\d+)_", os.path.basename(r.get("file", "")))] if m]
    return max(nums, default=0) + 1


def entry(site, f, fname, query, page):
    return {
        "file": fname, "url": f["href"], "search_page": page, "image_url": f["src"], "creator": "",
        "source": f"{site}:search", "group": "", "score": 0, "lesson": "",
        "licence": "look-only (all rights reserved)", "licence_url": "", "kind": "look-only",
        "title": f["alt"], "date": "", "query": query, "pulled": date.today().isoformat(),
        "note": "trace and credit the original maker; never reuse pixels",
    }


def load_refs(out):
    p = os.path.join(out, "refs.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    return []


def pull(args):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright missing: uv run --with playwright python -m playwright install chromium", file=sys.stderr)
        return 2
    from PIL import Image
    sites = [s.strip() for s in args.site.split(",") if s.strip()]
    bad = [s for s in sites if s not in SITES]
    if bad:
        print(f"unknown or login-only site(s): {', '.join(bad)}. Pullable: {', '.join(SITES)}. "
              f"For login sites use: inspo.py links", file=sys.stderr)
        return 2
    limit = max(1, min(args.limit, MAX_PER_SITE))
    os.makedirs(args.out, exist_ok=True)
    refs = load_refs(args.out)
    idx = next_index(refs)
    report = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(user_agent=UA, viewport={"width": 1400, "height": 1000}, locale="en-US")
        for site in sites:
            page_url = search_url(site, args.query)
            pg = ctx.new_page()
            got, status, note = 0, None, ""
            try:
                resp = pg.goto(page_url, timeout=35000, wait_until="domcontentloaded")
                status = resp.status if resp else None
                pg.wait_for_timeout(3500)
                for _ in range(2):
                    pg.mouse.wheel(0, 2600)
                    pg.wait_for_timeout(1500)
                title = pg.title()
                if re.search(r"\blog ?in\b|\bsign ?in\b|captcha|attention required|just a moment", title, re.I):
                    note = f"blocked or login wall ('{title[:50]}'), skipped"
                    found = []
                else:
                    found = pg.evaluate(COLLECT_JS)
                items = pick(site, found, limit)
                ok_status = status is not None and 200 <= status < 300
                if not items and not note:
                    note = (f"blocked (http {status}, no result items)" if not ok_status else
                            f"no result items: {len(found)} images, none linking to a result page "
                            f"(logged-out results may be gated)" if found else "")
                for f in items:
                    try:
                        r = ctx.request.get(f["src"], headers={"Referer": page_url}, timeout=30000)
                        if not r.ok:
                            continue
                        im = Image.open(io.BytesIO(r.body()))
                        im.load()
                        im = im.convert("RGB")
                        if blank(im):
                            continue  # lazy-load placeholder or a solid tile
                    except Exception:
                        continue
                    fname = f"{idx:02d}_{site}_{slug(f['alt'] or args.query)}.jpg"
                    im.save(os.path.join(args.out, fname), quality=88)
                    refs.append(entry(site, f, fname, args.query, page_url))
                    idx += 1
                    got += 1
                    time.sleep(args.pause)
                if not got and not note:
                    note = "no usable images (layout changed or empty results)"
            except Exception as e:
                note = f"error: {str(e)[:100]}"
            pg.close()
            report.append({"site": site, "status": status, "saved": got, "page": page_url, "note": note})
            print(f"{site:11s} saved {got:2d}  http {status}  {note}".rstrip())
        browser.close()
    with open(os.path.join(args.out, "refs.json"), "w", encoding="utf-8") as fh:
        json.dump(refs, fh, indent=2, ensure_ascii=False)
    total = sum(int(r["saved"]) for r in report)
    print(f"refs.json: {os.path.join(args.out, 'refs.json')} (+{total} look-only). Fill group + lesson + score, find "
          f"the maker for each, and keep them off public boards (make_board.py --public).")
    return 0 if total else 1


def links(args):
    print(f"Open these in your own browser (logged in where you have accounts). Look, save the ones that teach "
          f"something, and log them with the lesson.\n")
    for name in list(SITES) + [s for s in LOGIN_SITES if s not in SITES and s != "fonts-in-use"]:
        print(f"  {name:12s} {search_url(name, args.query)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list sites")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("pull", help="save look-only thumbnails from public search pages")
    p.add_argument("--query", required=True)
    p.add_argument("--site", default="pinterest,dribbble,behance")
    p.add_argument("--limit", type=int, default=6, help=f"per site, max {MAX_PER_SITE}")
    p.add_argument("--out", required=True, help="the job's refs/ folder")
    p.add_argument("--pause", type=float, default=1.2, help="seconds between downloads")
    l = sub.add_parser("links", help="print search links for every site, including login-only ones")
    l.add_argument("--query", required=True)
    a = ap.parse_args(argv)
    if a.list:
        for k, (u, note) in SITES.items():
            print(f"  {k:11s} pull   {note}")
        for k in LOGIN_SITES:
            if k not in SITES and k != "fonts-in-use":
                print(f"  {k:11s} links  needs the owner's browser")
        return 0
    if a.cmd == "pull":
        return pull(a)
    if a.cmd == "links":
        return links(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
