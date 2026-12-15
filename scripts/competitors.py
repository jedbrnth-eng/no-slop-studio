#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright==1.65.3", "pillow"]
# ///
"""competitors: find the brands that win in a niche, then measure WHY their design works.

  uv run scripts/competitors.py find --niche "thai coffee roaster" --platform web|instagram|youtube|packaging \
        [--region TH] [--limit 10] [--out comps.json]
  uv run scripts/competitors.py teardown <url> [<url> ...] --out jobs/x/teardown [--names "A,B,C"]

find: keyless search. Web, Instagram and packaging run Startpage in a headless Chromium (checked 2026-12-11: real
results logged out; Bing's HTML page gave bots first-word-only results, DuckDuckGo and Brave served a captcha or
429, Yahoo 500). Bing over plain HTTP is the fallback. Aggregators (Yelp, Tripadvisor, Wikipedia, socials, maps,
marketplaces) are dropped; "best X in Y" lists are reported apart as places to mine for brand names. YouTube uses
yt-dlp search and ranks channels by videos x log10(views). If search comes back empty, use the agent's own web
search tool and pass the URLs straight to `teardown`.

teardown: a headless Chromium (logged out, no cookies) opens each URL at 1440x900 and 390x844, saves a hero shot
and a full-page shot, and measures what can be measured:
  - palette: area-weighted colours from the screenshot (with OKLCH via palette.py) plus the CSS text/background
    colours by how much of the page they cover, and palette.py's accent seeds;
  - type: the font families actually rendered (weighted by text length), @font-face families, font hosts
    (Google Fonts, Adobe Fonts), the size scale and its ratio;
  - layout rhythm: page height in screens, number of sections, section heights (median, spread), the max text
    width, the spacing values sections use and whether they sit on a 4/8 px grid, image share of the page,
    words above the fold, headline and calls to action.
It writes teardown.json and TEARDOWN.md (the studio's L-job template) with the facts filled in and <<fill>> markers
for the judgement: why it works, what to steal (the lesson, not the pixels), the median move we refuse, and the gap.
`studio.py status` only counts TEARDOWN.md as done once every <<fill>> is gone.

Instagram profiles usually hit a login wall logged out. The script records that and keeps what the page still
shows (follower/post counts from the meta description). For the grid itself, use the owner's browser or the
brand's own site (the link in bio). Screenshots are look-only references: never trace or feed them to a generator.
"""
import argparse
import base64
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safeio  # noqa: E402  (same folder; stdlib only)

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
AGGREGATORS = ("yelp.", "tripadvisor.", "wikipedia.org", "wikiwand.", "facebook.com", "google.", "maps.",
               "foursquare.", "timeout.com", "wongnai.com", "pantip.com", "agoda.", "booking.com", "reddit.com",
               "quora.com", "medium.com", "youtube.com", "tiktok.com", "x.com", "twitter.com", "linkedin.com",
               "amazon.", "lazada.", "shopee.", "bing.com", "msn.com", "pinterest.", "lonelyplanet.", "culturetrip.",
               "bangkokpost.com", "nationthailand.com", "thethaiger.com", "coconuts.co", "hotels.com", "expedia.",
               "klook.", "trip.com", "eatigo.", "grab.com", "lineman.", "foodpanda.", "instagram.com",
               "sprudge.com", "perfectdailygrind.com", "bkkmenu.", "thesmartlocal.", "bk.asia-city.com")
LISTICLE_RE = re.compile(r"\b(best|top \d+|\d+ best|guide|where to|list of|review(s)? of|to visit|to try|"
                         r"things to|road trip|\d+ (cafes|shops|places))\b", re.I)
BLOGGY_RE = re.compile(r"/(blog|blogs|travel|news|article|articles|stories)/|/20\d\d/", re.I)
PACKAGING_SITES = ("behance.net", "packagingoftheworld.com", "thedieline.com", "dribbble.com", "pentawards.org",
                   "worldbrandingawards.com", "bpando.org")


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def http_get(url, timeout=25):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
        with safeio.urlopen(req, timeout=timeout) as r:
            return r.status, safeio.read_capped(r, safeio.MAX_PAGE_BYTES).decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", 0) or 0, safeio.redact(str(e))


# ---------------------------------------------------------------- find (pure parsers are tested offline)

def decode_bing(href):
    """Bing wraps results as /ck/a?...&u=a1<base64url(target)>. Return the target URL."""
    href = html.unescape(href)
    if "bing.com/ck/" not in href:
        return href
    q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
    u = (q.get("u") or [""])[0]
    if u.startswith("a1"):
        b = u[2:]
        try:
            return base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("utf-8", "replace")
        except Exception:
            return href
    return href


def parse_bing(page):
    out = []
    for block in re.findall(r'<li class="b_algo"(.*?)</li>', page, re.S):
        m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        snip = re.search(r'<p[^>]*>(.*?)</p>', block, re.S)
        out.append({"url": decode_bing(m.group(1)), "title": html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip(),
                    "snippet": html.unescape(re.sub(r"<[^>]+>", "", snip.group(1))).strip() if snip else ""})
    return out


def domain(url):
    d = urllib.parse.urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def is_brand_result(r):
    d = domain(r["url"])
    if not d or any(a in d for a in AGGREGATORS):
        return False
    return not LISTICLE_RE.search(r.get("title", ""))


def instagram_handle(url):
    p = urllib.parse.urlparse(url)
    if "instagram.com" not in p.netloc:
        return None
    seg = [s for s in p.path.split("/") if s]
    if not seg or seg[0] in ("p", "reel", "reels", "explore", "stories", "tv", "accounts", "popular"):
        return None
    return seg[0].lower()


def clean_url(u):
    """Drop tracking params search engines add (srsltid, utm_*), keep the rest."""
    p = urllib.parse.urlparse(html.unescape(u))
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k != "srsltid" and not k.startswith("utm_")
         and k != "hl"]
    return urllib.parse.urlunparse(p._replace(query=urllib.parse.urlencode(q)))


SP_JS = r"""
() => [...document.querySelectorAll('a.result-title, a.result-link')].map(a => {
  const box = a.closest('.result') || a.parentElement;
  const d = box ? box.querySelector('p, .description') : null;
  return {url: a.href, title: (a.innerText || '').trim(), snippet: d ? d.innerText.trim() : ''};
})
"""


def startpage(queries, n=20):
    """Startpage in a headless Chromium. Checked 2026-12-11: real results logged out (a plain HTTP fetch gets a
    JS shell, Bing's HTML page answers bots with first-word-only results, DuckDuckGo serves a captcha)."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        pg = b.new_context(user_agent=UA, locale="en-US").new_page()
        for q in queries:
            try:
                pg.goto("https://www.startpage.com/do/search?q=" + urllib.parse.quote(q), wait_until="domcontentloaded",
                        timeout=30000)
                pg.wait_for_timeout(2500)
                rows = [dict(r, url=clean_url(r["url"])) for r in pg.evaluate(SP_JS)
                        if r["url"].startswith("http") and "startpage.com" not in r["url"]]
                seen, uniq = set(), []
                for r in rows:
                    if r["url"] not in seen and r["title"]:
                        seen.add(r["url"])
                        uniq.append(r)
                out[q] = (200, uniq[:n])
            except Exception as e:
                out[q] = (str(e)[:80], [])
        b.close()
    return out


def bing(query, region=None, n=20):
    params = {"q": query, "count": str(n), "setlang": "en"}
    if region:
        params["cc"] = region.upper()
    st, page = http_get("https://www.bing.com/search?" + urllib.parse.urlencode(params))
    if st != 200:
        return st, []
    return st, parse_bing(page)


def search(queries, region=None):
    """{query: (status, rows)}; Startpage first, Bing as a fallback when Playwright is missing."""
    try:
        res = startpage(queries)
        if any(rows for _, rows in res.values()):
            return res, "startpage"
    except ImportError:
        pass
    return {q: bing(q, region) for q in queries}, "bing"


def split_results(rows):
    """Brand sites vs. lists/guides (which name brands: read them) vs. noise."""
    brands, lists = [], []
    for r in rows:
        d = domain(r["url"])
        if not d:
            continue
        if LISTICLE_RE.search(r.get("title", "")) or BLOGGY_RE.search(urllib.parse.urlparse(r["url"]).path):
            lists.append(r)
        elif is_brand_result(r):
            brands.append(r)
    return brands, lists


def find(niche, platform, region=None, limit=10):
    notes, out = [], []
    if platform == "web":
        qs = [niche, niche + " official site", niche + " shop"]
        res, eng = search(qs, region)
        seen = set()
        for q in qs:
            st, rows = res[q]
            brands, lists = split_results(rows)
            notes.append("%s %r: %s, %d results, %d brand sites, %d lists" % (eng, q, st, len(rows), len(brands),
                                                                               len(lists)))
            for r in brands:
                d = domain(r["url"])
                if d not in seen:
                    seen.add(d)
                    out.append(dict(r, domain=d, rank=len(out) + 1, evidence="%s rank for %r" % (eng, q)))
            for r in lists[:3]:
                notes.append("list to mine for brand names: %s (%s)" % (r["url"], r["title"][:60]))
    elif platform == "instagram":
        qs = ["site:instagram.com " + niche, niche + " instagram"]
        res, eng = search(qs, region)
        seen = set()
        for q in qs:
            st, rows = res[q]
            notes.append("%s %r: %s, %d results" % (eng, q, st, len(rows)))
            for r in rows:
                h = instagram_handle(r["url"])
                if h and h not in seen:
                    seen.add(h)
                    m = re.search(r"([\d.,]+[KkMm]?)\s+(?:Followers|ผู้ติดตาม)", r.get("snippet", "") + r["title"])
                    out.append({"rank": len(out) + 1, "handle": h, "url": "https://www.instagram.com/%s/" % h,
                                "title": r["title"], "followers": m.group(1) if m else None,
                                "snippet": r.get("snippet", "")[:200]})
                elif not h and "instagram.com/" in r["url"]:
                    notes.append("post (handle not in URL): %s %s" % (r["url"], r["title"][:50]))
    elif platform == "packaging":
        qs = ["%s packaging design site:%s" % (niche, s) for s in PACKAGING_SITES[:3]]
        res, eng = search(qs, region)
        for q in qs:
            st, rows = res[q]
            notes.append("%s %r: %s, %d results" % (eng, q, st, len(rows)))
            out += [dict(r, rank=len(out) + 1, licence="look-only (all rights reserved)") for r in rows
                    if any(p in domain(r["url"]) for p in PACKAGING_SITES)]
    elif platform == "youtube":
        exe = shutil.which("yt-dlp") or os.path.expanduser("~/.local/bin/yt-dlp")
        r = subprocess.run([exe, "--ignore-config", "--flat-playlist", "-J", "--no-warnings",
                            "--", "ytsearch40:" + niche],
                           capture_output=True, text=True, timeout=180)
        d = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {"entries": []}
        out = rank_channels(d.get("entries") or [])
        notes.append("yt-dlp ytsearch40: %d videos, %d channels" % (len(d.get("entries") or []), len(out)))
    return out[:limit], notes


def rank_channels(entries):
    agg = {}
    for e in entries:
        ch = e.get("channel") or e.get("uploader")
        if not ch:
            continue
        a = agg.setdefault(ch, {"channel": ch, "url": e.get("channel_url") or e.get("uploader_url"), "videos": 0,
                                "views": 0, "top_video": None, "top_views": -1})
        a["videos"] += 1
        v = int(e.get("view_count") or 0)
        a["views"] += v
        if v > a["top_views"]:
            a["top_views"], a["top_video"] = v, e.get("url")
    out = sorted(agg.values(), key=lambda a: -(a["videos"] * math.log10(1 + a["views"])))
    for i, a in enumerate(out):
        a["rank"] = i + 1
    return out


def cmd_find(a):
    rows, notes = find(a.niche, a.platform, a.region, a.limit)
    for n in notes:
        print("# " + n)
    for r in rows:
        print("%2d  %s  %s" % (r["rank"], r.get("url") or r.get("channel"), (r.get("title") or r.get("followers")
                                                                              or r.get("views") or "")))
    if not rows:
        print("# nothing usable: run the agent's own web search, then `teardown <urls>`")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump({"date": now_iso(), "niche": a.niche, "platform": a.platform, "region": a.region,
                       "notes": notes, "items": rows}, fh, indent=2, ensure_ascii=False)
        print("-> " + a.out)
    return 0 if rows else 1


# ---------------------------------------------------------------- teardown: measuring

MEASURE_JS = r"""
() => {
  const vw = innerWidth, vh = innerHeight;
  const docH = Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0);
  const parse = c => { const m = (c||'').match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(',').map(s => parseFloat(s)); if (p.length > 3 && p[3] < 0.5) return null;
    return '#' + p.slice(0,3).map(v => Math.round(v).toString(16).padStart(2,'0')).join(''); };
  const fam = f => (f||'').split(',')[0].replace(/["']/g,'').trim();
  const vis = e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && cs.visibility !== 'hidden' && cs.opacity !== '0' && r.right > 0 && r.left < vw; };
  const fonts = {}, sizes = {}, txt = {}, bgs = {}, weights = {};
  let aboveWords = 0, maxTextW = 0;
  const all = document.body ? document.body.querySelectorAll('*') : [];
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    const bg = parse(cs.backgroundColor);
    if (bg) bgs[bg] = (bgs[bg]||0) + Math.min(r.width, vw) * Math.min(r.height, docH);
    let own = '';
    for (const n of el.childNodes) if (n.nodeType === 3) own += n.textContent;
    own = own.trim();
    if (!own) continue;
    const L = own.length, f = fam(cs.fontFamily), s = Math.round(parseFloat(cs.fontSize));
    fonts[f] = (fonts[f]||0) + L; sizes[s] = (sizes[s]||0) + L;
    weights[cs.fontWeight] = (weights[cs.fontWeight]||0) + L;
    const c = parse(cs.color); if (c) txt[c] = (txt[c]||0) + L;
    if (r.top + scrollY < vh) aboveWords += own.split(/\s+/).length;
    if (L > 60) maxTextW = Math.max(maxTextW, r.width);
  }
  // sections: descend from body while there is a single wide child, then take its tall children
  const collect = root => { const out = [];
    for (const k of root.children) {
      const r = k.getBoundingClientRect(), cs = getComputedStyle(k);
      if (r.height >= 120 && r.width >= vw * 0.6) out.push({el: k, tag: k.tagName.toLowerCase(), h: Math.round(r.height),
        pt: parseFloat(cs.paddingTop)||0, pb: parseFloat(cs.paddingBottom)||0,
        mt: parseFloat(cs.marginTop)||0, mb: parseFloat(cs.marginBottom)||0, bg: parse(cs.backgroundColor)});
    } return out; };
  // descend while a page is one or two wrappers: the sections live inside the tallest one
  let root = document.body, secs = root ? collect(root) : [], guard = 0;
  let cur = secs;
  while (cur.length && cur.length < 3 && guard++ < 12) {
    const tall = cur.reduce((a, b) => a.h >= b.h ? a : b);
    cur = collect(tall.el);
    if (cur.length > secs.length) secs = cur;
  }
  secs = secs.map(({el, ...rest}) => rest);
  const spacing = [];
  for (const el of document.querySelectorAll('section, header, footer, main > *, div[class*="section"], div[class*="container"]')) {
    const cs = getComputedStyle(el);
    for (const k of ['paddingTop','paddingBottom','marginTop','marginBottom','rowGap']) {
      const v = parseFloat(cs[k]); if (v >= 4 && v <= 400) spacing.push(Math.round(v)); }
  }
  let imgArea = 0, imgN = 0;
  for (const im of document.querySelectorAll('img, picture, video, svg image')) {
    const r = im.getBoundingClientRect(); if (r.width * r.height < 2500) continue;
    imgN++; imgArea += Math.min(r.width, vw) * r.height; }
  const ctas = [...document.querySelectorAll('a, button')].filter(vis).filter(b => !/^skip to/i.test((b.innerText||'').trim())).filter(b => {
      const cs = getComputedStyle(b); const r = b.getBoundingClientRect();
      return parse(cs.backgroundColor) && r.width > 60 && r.height > 28 && (b.innerText||'').trim().length > 1; })
    .slice(0, 8).map(b => ({text: b.innerText.trim().slice(0, 40), bg: parse(getComputedStyle(b).backgroundColor),
      radius: getComputedStyle(b).borderRadius}));
  const faces = []; try { document.fonts.forEach(f => faces.push(f.family.replace(/["']/g,'') + ' ' + f.weight + ' ' + f.status)); } catch (e) {}
  const hosts = [...document.querySelectorAll('link[href], script[src]')].map(l => l.href || l.src)
    .filter(h => /fonts\.googleapis|fonts\.gstatic|use\.typekit|typekit\.net|fonts\.com|fast\.fonts|myfonts/.test(h));
  const meta = n => (document.querySelector(`meta[name="${n}"], meta[property="${n}"]`)||{}).content || null;
  return {title: document.title, lang: document.documentElement.lang || null, vw, vh, docH,
    h1: [...document.querySelectorAll('h1')].filter(vis).map(h => h.innerText.trim()).filter(Boolean).slice(0, 3),
    h2: [...document.querySelectorAll('h2')].filter(vis).map(h => h.innerText.trim()).filter(Boolean).slice(0, 8),
    fonts, sizes, weights, txt, bgs, aboveWords, maxTextW: Math.round(maxTextW), sections: secs, spacing,
    imgN, imgShare: docH ? Math.min(1, imgArea / (vw * docH)) : 0, ctas, faces: [...new Set(faces)].slice(0, 20),
    fontHosts: [...new Set(hosts)].slice(0, 6), description: meta('description') || meta('og:description'),
    themeColor: meta('theme-color'), ogImage: meta('og:image'),
    bodyText: (document.body ? document.body.innerText : '').slice(0, 4000)};
}
"""


def top_share(d, n=6):
    tot = float(sum(d.values())) or 1.0
    return [(k, round(v / tot, 3)) for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:n]]


def type_scale(sizes):
    """Distinct rendered sizes, sorted; ratio = geometric mean of neighbour ratios. A size counts when it carries
    >= 0.5% of the text, or is a display size (>= 1.4x the body size) at any share: headlines are short."""
    tot = float(sum(sizes.values())) or 1.0
    if not sizes:
        return [], None
    body = int(max(sizes.items(), key=lambda kv: kv[1])[0])
    s = sorted({int(k) for k, v in sizes.items() if int(k) >= 9 and (v / tot >= 0.005 or int(k) >= 1.4 * body)})
    if len(s) < 2:
        return s, None
    rs = [b / a for a, b in zip(s, s[1:]) if a > 0]
    return s, round(math.exp(sum(math.log(r) for r in rs) / len(rs)), 3)


def rhythm(sections, vh):
    hs = [s["h"] for s in sections]
    if not hs:
        return {"sections": 0}
    hs_sorted = sorted(hs)
    med = hs_sorted[len(hs) // 2]
    mean = sum(hs) / len(hs)
    sd = math.sqrt(sum((h - mean) ** 2 for h in hs) / len(hs))
    return {"sections": len(hs), "median_h": med, "median_h_screens": round(med / float(vh or 1), 2),
            "cv": round(sd / mean, 2) if mean else None, "heights": hs}


def grid_fit(values):
    vals = [v for v in values if v > 0]
    if not vals:
        return {"n": 0}
    c = Counter(vals)
    return {"n": len(vals), "on_8": round(sum(1 for v in vals if v % 8 == 0) / len(vals), 2),
            "on_4": round(sum(1 for v in vals if v % 4 == 0) / len(vals), 2),
            "common": [k for k, _ in c.most_common(6)]}


def screenshot_palette(path, k=8):
    from PIL import Image
    import palette
    img = Image.open(path).convert("RGB")
    img.thumbnail((400, 400))
    q = img.quantize(k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    tot = float(sum(c for c, _ in counts))
    out = []
    for c, i in counts:
        hx = "#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3])
        out.append({"hex": hx, "share": round(c / tot, 3), "oklch": palette.fmt_oklch(hx)})
    try:
        seeds = palette.seeds_from_image(path, k=2)
    except Exception:
        seeds = []
    return out, seeds


def login_walled(m):
    t = (m.get("bodyText") or "").lower()
    return ("log in" in t or "sign up" in t or "เข้าสู่ระบบ" in t) and len(t) < 1500 and "instagram" in (
        m.get("title") or "").lower()


def summarise(url, m, mobile, shots):
    fonts = top_share(m.get("fonts") or {})
    scale, ratio = type_scale(m.get("sizes") or {})
    s = {"url": url, "title": m.get("title"), "lang": m.get("lang"), "description": m.get("description"),
         "h1": m.get("h1"), "h2": m.get("h2"), "fonts_by_text": fonts, "font_faces": m.get("faces"),
         "font_hosts": m.get("fontHosts"), "weights": top_share(m.get("weights") or {}, 4),
         "type_sizes": scale, "type_ratio": ratio, "text_colours": top_share(m.get("txt") or {}, 5),
         "bg_colours": top_share(m.get("bgs") or {}, 5), "page_screens": round(m["docH"] / float(m["vh"] or 1), 1),
         "rhythm": rhythm(m.get("sections") or [], m.get("vh")), "spacing": grid_fit(m.get("spacing") or []),
         "max_text_width": m.get("maxTextW"), "images": m.get("imgN"), "image_share": round(m.get("imgShare") or 0, 2),
         "words_above_fold": m.get("aboveWords"), "ctas": m.get("ctas"), "theme_color": m.get("themeColor"),
         "mobile": {"page_screens": round(mobile["docH"] / float(mobile["vh"] or 1), 1),
                    "words_above_fold": mobile.get("aboveWords"),
                    "type_sizes": type_scale(mobile.get("sizes") or {})[0]} if mobile else None,
         "shots": shots, "login_wall": login_walled(m)}
    if "instagram.com" in url:
        mm = re.search(r"([\d.,]+[KkMm]?) Followers, ([\d.,]+[KkMm]?) Following, ([\d.,]+[KkMm]?) Posts",
                       m.get("description") or "")
        if mm:
            s["instagram"] = {"followers": mm.group(1), "following": mm.group(2), "posts": mm.group(3)}
    return s


def teardown(urls, out, names=None, timeout_ms=45000):
    from playwright.sync_api import sync_playwright
    os.makedirs(out, exist_ok=True)
    res = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        for i, url in enumerate(urls):
            slug = re.sub(r"[^a-z0-9]+", "-", (names[i] if names and i < len(names) else domain(url) +
                                                urllib.parse.urlparse(url).path).lower()).strip("-")[:50] or "site%d" % i
            rec = {"url": url, "slug": slug}
            try:
                safeio.check_url(url)  # http(s) only: a file:// or chrome:// URL would screenshot local files
                ctx = browser.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA, locale="en-US")
                pg = ctx.new_page()
                resp = pg.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                try:
                    pg.wait_for_load_state("networkidle", timeout=12000)
                except Exception:
                    pass
                pg.wait_for_timeout(1500)
                hero = os.path.join(out, slug + "_hero.png")
                full = os.path.join(out, slug + "_full.png")
                pg.screenshot(path=hero)
                h = pg.evaluate("Math.min(document.documentElement.scrollHeight, 9000)")
                pg.set_viewport_size({"width": 1440, "height": int(max(900, h))})
                pg.wait_for_timeout(800)
                pg.screenshot(path=full, full_page=False)
                pg.set_viewport_size({"width": 1440, "height": 900})
                m = pg.evaluate(MEASURE_JS)
                ctx.close()
                mctx = browser.new_context(viewport={"width": 390, "height": 844}, user_agent=UA, is_mobile=True,
                                           has_touch=True, device_scale_factor=2)
                mp = mctx.new_page()
                mobile = None
                try:
                    mp.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                    mp.wait_for_timeout(2000)
                    mshot = os.path.join(out, slug + "_mobile.png")
                    mp.screenshot(path=mshot)
                    mobile = mp.evaluate(MEASURE_JS)
                except Exception as e:
                    rec["mobile_error"] = str(e)[:200]
                    mshot = None
                mctx.close()
                shots = {"hero": hero, "full": full, "mobile": mshot}
                rec.update(summarise(url, m, mobile, shots))
                rec["http"] = resp.status if resp else None
                rec["palette_screenshot"], rec["accent_seeds"] = screenshot_palette(full)
            except Exception as e:
                rec["error"] = str(e)[:300]
            res.append(rec)
            print("%-40s %s" % (url[:40], rec.get("error") or "ok: %s, fonts %s" % (
                rec.get("title", "")[:40], [f for f, _ in rec.get("fonts_by_text", [])[:2]])), flush=True)
        browser.close()
    return res


# ---------------------------------------------------------------- TEARDOWN.md

def fmt_pct(x):
    return "%d%%" % round(100 * x)


def teardown_md(niche, recs):
    L = ["# Competitor teardown: %s" % (niche or "niche"), "",
         "L jobs only. Three to five rivals or category leaders, what each does, and the gap we take.",
         "Measured %s by `competitors.py teardown` (headless, logged out). Screenshots are look-only: lessons, "
         "never pixels." % now_iso()[:16], ""]
    for r in recs:
        name = r.get("title") or r["url"]
        L.append("## %s" % re.sub(r"\s+", " ", name)[:70])
        L.append("URL: %s" % r["url"])
        if r.get("error"):
            L += ["", "Could not load: %s. <<fill: teardown from the owner's browser or drop this rival>>" % r["error"], ""]
            continue
        if r.get("login_wall"):
            L.append("Login wall logged out%s. Use the link in bio or the owner's browser for the grid." % (
                (": %(followers)s followers, %(posts)s posts" % r["instagram"]) if r.get("instagram") else ""))
        pal = ", ".join("%s %s" % (p["hex"], fmt_pct(p["share"])) for p in (r.get("palette_screenshot") or [])[:6])
        fonts = ", ".join("%s %s" % (f, fmt_pct(s)) for f, s in r.get("fonts_by_text") or [])
        rh = r.get("rhythm") or {}
        sp = r.get("spacing") or {}
        L += ["", "| measure | value |", "|---|---|",
              "| palette (screen area) | %s |" % (pal or "-"),
              "| accent seeds (palette.py) | %s |" % (", ".join(r.get("accent_seeds") or []) or "-"),
              "| text colours | %s |" % ", ".join("%s %s" % (c, fmt_pct(s)) for c, s in r.get("text_colours") or []),
              "| backgrounds (area) | %s |" % ", ".join("%s %s" % (c, fmt_pct(s)) for c, s in r.get("bg_colours") or []),
              "| fonts (share of text) | %s |" % (fonts or "-"),
              "| font hosts | %s |" % (", ".join(sorted({domain(h) for h in r.get("font_hosts") or []}))
                                       or "self-hosted/system"),
              "| type sizes px (ratio) | %s (%s) |" % (r.get("type_sizes"), r.get("type_ratio")),
              "| weights | %s |" % ", ".join("%s %s" % (w, fmt_pct(s)) for w, s in r.get("weights") or []),
              "| page length | %s screens desktop, %s mobile |" % (r.get("page_screens"),
                                                                 (r.get("mobile") or {}).get("page_screens")),
              "| sections, median height, spread (cv) | %s, %s px (%s screens), %s |" % (
                  rh.get("sections"), rh.get("median_h"), rh.get("median_h_screens"), rh.get("cv")),
              "| spacing on 8px / 4px grid | %s / %s of %s values, common %s |" % (
                  sp.get("on_8"), sp.get("on_4"), sp.get("n"), sp.get("common")),
              "| max text width | %s px |" % r.get("max_text_width"),
              "| images, share of page | %s, %s |" % (r.get("images"), fmt_pct(r.get("image_share") or 0)),
              "| words above the fold | %s desktop, %s mobile |" % (r.get("words_above_fold"),
                                                                 (r.get("mobile") or {}).get("words_above_fold")),
              "| headline | %s |" % " / ".join(r.get("h1") or []).replace("\n", " ")[:120],
              "| calls to action | %s |" % "; ".join("%s (%s, r=%s)" % (c["text"].replace("\n", " "), c["bg"], c["radius"])
                                                    for c in (r.get("ctas") or [])[:4]),
              "| shots | %s |" % ", ".join(os.path.basename(v) for v in (r.get("shots") or {}).values() if v), "",
              "- What they look like (palette, type, image style): %s; type %s; %s images over %s of the page." % (
                  pal.split(",")[0] if pal else "-", fonts.split(",")[0] if fonts else "-", r.get("images"),
                  fmt_pct(r.get("image_share") or 0)),
              "- What works and why: <<fill: name the mechanism, tied to a number above (e.g. 2 fonts, 1 accent at "
              "3% of the screen, 11 words above the fold)>>",
              "- What to steal (the lesson, not the pixels): <<fill>>",
              "- The median move we refuse: <<fill>>",
              "- Where the gap is: <<fill: what this brand leaves open for us>>", ""]
    L += ["## The gap we take", "<<fill: one paragraph: the position, look and voice none of them hold>>", ""]
    return "\n".join(L)


def cmd_teardown(a):
    names = [n.strip() for n in a.names.split(",")] if a.names else None
    recs = teardown(a.urls, a.out, names)
    jp = os.path.join(a.out, "teardown.json")
    with open(jp, "w", encoding="utf-8") as fh:
        json.dump({"date": now_iso(), "niche": a.niche, "items": recs}, fh, indent=2, ensure_ascii=False)
    mp = os.path.join(a.out, "TEARDOWN.md")
    with open(mp, "w", encoding="utf-8") as fh:
        fh.write(teardown_md(a.niche, recs))
    print("-> %s, %s  (fill every <<fill>> before studio.py status counts it)" % (jp, mp))
    return 0 if any(not r.get("error") for r in recs) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("find")
    p.add_argument("--niche", required=True)
    p.add_argument("--platform", default="web", choices=["web", "instagram", "youtube", "packaging"])
    p.add_argument("--region")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("teardown")
    p.add_argument("urls", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--niche", default="")
    p.add_argument("--names")
    p.set_defaults(fn=cmd_teardown)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
