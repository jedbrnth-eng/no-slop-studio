#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright==1.65.3", "pillow"]
# ///
"""inspo: pull LOOK-ONLY inspiration from the sites designers actually use, into refs/ next to your licensed refs.

  uv run scripts/inspo.py pull --query "risograph poster" --discipline poster --out jobs/x/refs
  uv run scripts/inspo.py pull --query "coffee packaging" --site dieline,packagingoftheworld,behance --out jobs/x/refs
  uv run scripts/inspo.py pull --query "thai street signage" --site pinterest --board someone/thai-signage --out ...
  uv run scripts/inspo.py pull --query "risograph poster" --site pinterest --cdp http://127.0.0.1:9222 --out ...
  uv run scripts/inspo.py sites [--discipline ui] [--live]       # the registry, with last-checked status
  uv run scripts/inspo.py doctor [--site a,b] [--write]          # live-check every site: works / blocked / login
  uv run scripts/inspo.py links --query "workshop garage identity" # URLs for the sites you open yourself
  uv run scripts/inspo.py import ~/Desktop/pins --out jobs/x/refs  # your own saved screenshots/pins, or a urls.txt

Sites live in scripts/data/inspo_sites.json (name, disciplines, route, search URL, item-link regex, image hints,
needs_login, robots, status, checked date). Routes: `browser` (one logged-out headless search page per site, or
your own browser with --cdp/--profile), `feed` (the site's own RSS search feed), `api` (a keyless public JSON API),
`pinterest` (opt-in: API v5 with your token, your own session, public board widgets/RSS), `links` (not pullable:
login wall, robots.txt disallow, no search or no results; `links` prints the URL for you to open).

Polite by construction: one search page per site, a real browser UA, >= 1 s between requests, no retries, a stop on
http 429, at most 20 per site, robots.txt respected for every automatic route (sites that disallow are `links`).

What it is NOT: a licence. Everything pulled here is someone's copyrighted work, saved with kind "look-only" and
licence "look-only (all rights reserved)":
  - `studio.py status` counts look-only refs toward the minimum only up to a third of it, never toward families;
  - it can teach a lesson ("Steal: layout"), never pixels: don't trace, paste, or feed it to an image model as an
    init image for anything you ship;
  - `make_board.py --public` leaves it off any board you publish;
  - credit the original maker, not the reposter: `creator` is the maker when the page names one (Pinterest's
    attribution, "X by Studio" titles, a tile's author line) and `source_link` is where a pin came from.
If a site serves a login wall, a captcha or an error, the script reports it and moves on. It never tries to get
around a block, never logs in, never stores cookies.

Quality: only real results are kept (an image counts when its own link is a result page on that site: dribbble
/shots/<id>, behance /gallery/<id>, pinterest /pin/<id>, cosmos /e/<id>, are.na /block/<id>, fontsinuse /uses/<id>,
...). Ads, promos, avatars, logo icons and category tiles go; images under 400 px on the long side, banner shapes,
blank/placeholder tiles and perceptual duplicates (dhash, also against refs already in refs.json) are dropped.
"""
import argparse
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inspo_pinterest as pins  # noqa: E402
import inspo_quality as quality  # noqa: E402
import safeio  # noqa: E402
import inspo_sources as sources  # noqa: E402
from inspo_quality import blank  # noqa: E402,F401  (kept as inspo.blank for callers)

REG = sources.load_registry()
DISCIPLINES = REG["disciplines"]
ALL = REG["sites"]
PULL_ROUTES = ("browser", "feed", "api", "pinterest")
SITES = {k: (v["search"], v.get("note", "")) for k, v in ALL.items() if v["route"] in PULL_ROUTES}
LOGIN_SITES = {k: v["search"] for k, v in ALL.items() if v["route"] == "links"}
OPT_IN = {"pinterest"}  # never picked by --discipline or the default set; ask for it by name
DEFAULT_SITES = "dribbble,behance,cosmos,arena"
MAX_PER_SITE = 20
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
JUNK = quality.JUNK_SRC
WALL = re.compile(r"\blog ?in\b|\bsign ?in\b|captcha|attention required|just a moment|access denied|are you a robot", re.I)

COLLECT_JS = """() => {
  const out = [];
  const MAKER = '[rel=author],[class*="author" i],[class*="designer" i],[class*="creator" i],[class*="owner" i],' +
                '[class*="display-name" i],[class*="user-name" i],[class*="username" i],[data-testid*="user" i]';
  for (const i of document.images) {
    const w = i.naturalWidth, h = i.naturalHeight;
    const src = i.currentSrc || i.src || '';
    if (w < 200 || h < 150 || !src.startsWith('http')) continue;
    const a = i.closest('a');
    // Many grids put the link next to the image, not around it: collect anchors from the tile
    // (ancestors up to 6 levels, stopping before a container that holds several images).
    const hrefs = [];
    let n = i, tileEl = i;
    for (let k = 0; k < 6 && n; k++) {
      n = n.parentElement;
      if (!n || n.querySelectorAll('img').length > 2) break;
      tileEl = n;
      for (const x of n.querySelectorAll('a[href]')) if (!hrefs.includes(x.href)) hrefs.push(x.href);
    }
    let maker = '';
    const m = tileEl.querySelector ? tileEl.querySelector(MAKER) : null;
    if (m) maker = (m.innerText || m.textContent || '').trim().split('\\n')[0].slice(0, 60);
    const tile = i.closest('[data-elt-id]');  // Cosmos tiles are buttons carrying the element id
    // The largest srcset candidate (2x / widest), when the grid ships one: bigger than what is displayed.
    let big = '', bigN = 0;
    for (const part of (i.srcset || '').split(',')) {
      const bits = part.trim().split(/\\s+/);
      if (bits.length < 2 || !bits[0].startsWith('http')) continue;
      const n = parseFloat(bits[1]) * (bits[1].endsWith('x') ? 1000 : 1);
      if (n > bigN) { bigN = n; big = bits[0]; }
    }
    out.push({src, w, h, alt: (i.alt || '').slice(0, 140), href: a ? a.href : '', hrefs: hrefs.slice(0, 12),
              elt: tile ? tile.getAttribute('data-elt-id') : '', maker, big});
  }
  return out;
}"""

JUNK_LINK = re.compile(r"/ads?(/|$)|buysellads|stock\.adobe\.com|/popular(/|$)|/tags?/|/search(/|\?|$)|"
                       r"/categor(y|ies)/|/explore(/|$)|[?&]ref=ad|wp-login", re.I)


# ---------------------------------------------------------------- links and selection (pure, tested offline)

def _host_ok(site, host):
    want = ALL[site].get("host", "")
    if site == "pinterest":
        return pins.PIN_HOST.search(host) is not None
    return bool(want) and (host == want or host.endswith("." + want))


def valid_link(site, href):
    """True when href is one result's own page on the site itself (not an ad, stock tile or category page)."""
    if not href or site not in ALL or not ALL[site].get("item"):
        return False
    u = urllib.parse.urlparse(href)
    if u.scheme not in ("http", "https") or JUNK_LINK.search(href):
        return False
    if not _host_ok(site, u.netloc.lower().split(":")[0]):
        return False
    return re.match(ALL[site]["item"], u.path) is not None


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
    return sources.fill(ALL[site]["search"], query)


def upscale_src(site, src):
    """Ask the CDN for a bigger rendition where the URL pattern is well known (registry `upscale`)."""
    for pat, rep in ALL.get(site, {}).get("upscale", []):
        src = re.sub(pat, rep, src)
    return src


def clean_maker(maker, title=""):
    """A tile's author line, or '' when it is really the title, a count or a button label."""
    m = re.sub(r"\s+", " ", maker or "").strip(" ·|-")
    t = (title or "").strip().lower()
    if not m or len(m) < 2 or re.fullmatch(r"[\d.,kKmM ]+", m) or re.search(r"\b(follow|hire|pro|team)\b$", m, re.I):
        return ""
    if t and (m.lower() in t or t in m.lower()):
        return ""
    return m


def pick(site, found, limit):
    """Keep only real results: images whose own link is a result page on the site itself (ads, promos, avatars,
    category tiles and unlinked images go). Drop duplicates, biggest first. Each kept item's href is its own page."""
    seen, keep = set(), []
    hint = ALL.get(site, {}).get("img_hint", "")
    ranked = sorted(found, key=lambda f: (bool(hint) and hint not in f["src"], -(f["w"] * f["h"])))
    for f in ranked:
        src = f["src"]
        key = re.sub(r"[?#].*$", "", src)
        if key in seen or quality.junk(src, f.get("alt", "")):
            continue
        link = item_link(site, f)
        if not link or link in seen:
            continue
        seen.update((key, link))
        big = upscale_src(site, f.get("big") or src)
        keep.append(dict(f, src=big, fallbacks=[src] if big != src else [], href=link,
                         maker=clean_maker(f.get("maker", ""), f.get("alt", ""))))
    return keep[:limit]


def filter_candidates(site, cands, limit):
    """Feed/API/Pinterest candidates: drop junk, off-site links and duplicate items; keep order."""
    seen, keep = set(), []
    for c in cands:
        if quality.junk(c["src"], c.get("alt", "")):
            continue
        if site in ALL and ALL[site].get("item") and not valid_link(site, c["href"]):
            continue
        key = re.sub(r"[?#].*$", "", c["href"])
        if key in seen:
            continue
        seen.add(key)
        keep.append(dict(c, href=key if site != "sketchfab" else c["href"]))
    return keep[:limit]


def sites_for(discipline=None, names=None):
    """Explicit --site names win; else every pullable, robots-allowed site for the discipline (Pinterest opt-in)."""
    if names:
        return [s.strip() for s in names.split(",") if s.strip()]
    if discipline:
        return [k for k, v in ALL.items() if v["route"] in PULL_ROUTES and k not in OPT_IN and discipline in
                v["disciplines"] and v.get("status") in ("works", "partial", "flaky")]
    return DEFAULT_SITES.split(",")


# ---------------------------------------------------------------- polite HTTP

class Http:
    """urllib with a real UA, >= `pause` s between requests to the same host, no retries, stop on 429."""

    def __init__(self, pause=1.2, token=None):
        self.pause = max(1.0, pause)
        self.last = {}
        self.limited = set()
        self.token = token

    def get(self, url, referer="", auth=False, accept=""):
        host = urllib.parse.urlparse(url).netloc
        if host in self.limited:
            return 429, b"", ""
        wait = self.last.get(host, 0) + self.pause - time.time()
        if wait > 0:
            time.sleep(wait)
        h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
        if referer:
            h["Referer"] = referer
        if accept:
            h["Accept"] = accept
        if auth and self.token:
            h["Authorization"] = "Bearer " + self.token
        try:
            with safeio.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
                body, status, ctype = safeio.read_capped(r, safeio.MAX_IMAGE_BYTES), r.status, \
                    r.headers.get("content-type", "")
        except urllib.error.HTTPError as e:
            body, status, ctype = e.read(safeio.MAX_PAGE_BYTES) if e.fp else b"", e.code, e.headers.get("content-type", "") if e.headers else ""
        except Exception as e:  # network error, non-http(s) URL or over the size cap: report, don't retry
            body, status, ctype = safeio.redact(str(e)).encode()[:200], None, ""
        self.last[host] = time.time()
        if status == 429:
            self.limited.add(host)
        return status, body, ctype


_ROBOTS = {}


def robots_ok(url, http):
    """robots.txt check for automatic routes. Unreachable robots.txt counts as allowed (the RFC default)."""
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _ROBOTS:
        st, body, _ = http.get(base + "/robots.txt")
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(body.decode("utf-8", "ignore").splitlines() if st and 200 <= st < 300 else [])
        _ROBOTS[base] = rp
    return _ROBOTS[base].can_fetch(UA, url)


# ---------------------------------------------------------------- browser (fresh headless, or the owner's own)

class Browser:
    """Lazily started. Default: a fresh logged-out headless Chromium. --cdp connects to a Chrome the owner started
    with --remote-debugging-port (their session); --profile opens a persistent profile dir (headed with --headed).
    Either way this script only opens and closes its own tabs and never saves cookies or storage state."""

    def __init__(self, cdp="", profile="", headed=False):
        self.cdp, self.profile, self.headed = cdp, profile, headed
        self.pw = self.browser = self.ctx = None

    @property
    def own_session(self):
        return bool(self.cdp or self.profile)

    def context(self):
        if self.ctx:
            return self.ctx
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        if self.cdp:
            self.browser = self.pw.chromium.connect_over_cdp(self.cdp)
            self.ctx = self.browser.contexts[0] if self.browser.contexts else self.browser.new_context()
        elif self.profile:
            self.ctx = self.pw.chromium.launch_persistent_context(os.path.expanduser(self.profile),
                                                                  headless=not self.headed,
                                                                  viewport={"width": 1400, "height": 1000})
        else:
            self.browser = self.pw.chromium.launch(headless=not self.headed,
                                                   args=["--disable-blink-features=AutomationControlled"])
            self.ctx = self.browser.new_context(user_agent=UA, viewport={"width": 1400, "height": 1000}, locale="en-US")
        return self.ctx

    def render(self, url, scrolls=2):
        """Open url in a new tab, scroll, return (status, title, images found, hrefs on page)."""
        safeio.check_url(url)  # never file:// or chrome:// from a scraped href
        pg = self.context().new_page()
        try:
            resp = pg.goto(url, timeout=35000, wait_until="domcontentloaded")
            status = resp.status if resp else None
            pg.wait_for_timeout(3500)
            for _ in range(scrolls):
                pg.mouse.wheel(0, 2600)
                pg.wait_for_timeout(1500)
            title = pg.title()
            found = pg.evaluate(COLLECT_JS)
            hrefs = pg.evaluate("() => [...new Set([...document.querySelectorAll('a[href]')].map(a => a.href))]")
            return status, title, found, hrefs
        finally:
            pg.close()

    def close(self):
        try:
            if self.cdp:
                pass  # the owner's browser: leave it running, we only closed our own tabs
            elif self.profile and self.ctx:
                self.ctx.close()
            elif self.browser:
                self.browser.close()
        finally:
            if self.pw:
                self.pw.stop()


# ---------------------------------------------------------------- routes -> (candidates, http status, note, page url)

def route_browser(site, query, bm, limit):
    page = search_url(site, query)
    status, title, found, _ = bm.render(page)
    if WALL.search(title or ""):
        return [], status, f"login wall or bot check ('{title[:50]}'), skipped", page
    items = pick(site, found, limit)
    note = ""
    if not items:
        ok = status is not None and 200 <= status < 300
        note = (f"blocked (http {status}, no result items)" if not ok else
                f"no result items: {len(found)} images, none linking to a result page" if found else "no images")
    return items, status, note, page


def route_feed(site, query, http, limit):
    page = search_url(site, query)
    st, body, _ = http.get(page, accept="application/rss+xml, application/xml, text/xml")
    if st == 429:
        return [], st, "rate limited (429), stopped", page
    if not st or st >= 400 or b"<rss" not in body[:2000]:
        return [], st, f"feed unavailable (http {st})", page
    try:
        cands = sources.parse_feed(body.decode("utf-8", "ignore"), site)
    except Exception as e:
        return [], st, f"feed did not parse: {str(e)[:60]}", page
    for c in cands:
        c["maker"] = c.get("maker") or quality.maker_from_title(c["alt"])
        c["src"] = upscale_src(site, c["src"])
    items = filter_candidates(site, cands, limit)
    return items, st, "" if items else "feed had no items with images", page


def route_api(site, query, http, limit):
    page = search_url(site, query)
    st, body, _ = http.get(page, accept="application/json")
    if st == 429:
        return [], st, "rate limited (429), stopped", page
    if not st or st >= 400:
        return [], st, f"api error (http {st})", page
    cands = sources.parse_sketchfab(body.decode("utf-8", "ignore")) if site == "sketchfab" else []
    items = filter_candidates(site, cands, limit)
    return items, st, "" if items else "api returned no results", page


def route_pinterest(query, args, bm, http, limit):
    """Pinterest, most sanctioned route first: API v5 (your token) -> your own session -> public boards
    (widget endpoint, RSS fallback). Boards: --board, else Pinterest's board search rendered once."""
    notes, cands, status = [], [], None
    page = sources.fill(ALL["pinterest"]["search"], query)
    want = getattr(args, "pinterest_route", "auto")
    token = os.environ.get("PINTEREST_TOKEN", "")
    if want in ("auto", "api") and token:
        api = Http(args.pause, token=token)
        st, body, _ = api.get(f"{pins.API}/search/pins?query={urllib.parse.quote(query)}", auth=True)
        status = st
        if st == 200:
            cands += pins.parse_api_pins(body.decode("utf-8", "ignore"))
            if len(cands) < limit:
                st2, body2, _ = api.get(f"{pins.API}/boards?page_size=100", auth=True)
                if st2 == 200:
                    for bid in pins.api_boards_matching(body2.decode("utf-8", "ignore"), query)[:3]:
                        st3, b3, _ = api.get(f"{pins.API}/boards/{bid}/pins?page_size=25", auth=True)
                        if st3 == 200:
                            cands += pins.parse_api_pins(b3.decode("utf-8", "ignore"))
            notes.append(f"api v5: {len(cands)} of your pins")
        else:
            notes.append(f"api v5 http {st} (token missing scope or rejected; it is never printed)")
        page = "api.pinterest.com/v5 (your pins)"
    elif want == "api":
        notes.append("api: set PINTEREST_TOKEN (pins:read, boards:read) in the environment")
    if len(cands) < limit and want in ("auto", "session") and bm.own_session:
        status, title, found, _ = bm.render(page, scrolls=3)
        if WALL.search(title or "") and not found:
            notes.append(f"session: '{title[:40]}' (log in to Pinterest in that browser first)")
        else:
            got = pick("pinterest", found, limit)
            ids = [pins.pin_id(c["href"]) for c in got]
            meta = {}
            if ids:  # source link + maker for the pins you saw, via the public pin widget endpoint
                st, body, _ = http.get(pins.WIDGET_PINS.format(ids=",".join(i for i in ids if i)))
                if st == 200:
                    meta = {pins.pin_id(c["href"]): c for c in pins.parse_widget(body.decode("utf-8", "ignore"))}
            for c in got:
                m = meta.get(pins.pin_id(c["href"]))
                cands.append(dict(c, src=m["src"] if m else c["src"],
                                  fallbacks=(m["fallbacks"] if m else []) + [c["src"]],
                                  maker=(m or {}).get("maker", "") or c.get("maker", ""),
                                  extra=(m or {}).get("extra", {})))
            notes.append(f"your session: {len(got)} pins" + ("" if got else " (gated: log in to Pinterest in that browser)"))
    elif want == "session" and not bm.own_session:
        notes.append("session: pass --cdp http://127.0.0.1:9222 or --profile <user-data-dir>")
    if len(cands) < limit and want in ("auto", "widget", "rss"):
        boards, pin_ids = [], []
        for b in args.board or []:  # boards, profiles or pins: paste `site:pinterest.com <query>` web results here
            if pins.pin_id(b):
                pin_ids.append(pins.pin_id(b))
                continue
            ref = pins.board_ref(b)
            if ref:
                boards.append(ref)
        if pin_ids and want in ("auto", "widget"):
            st, body, _ = http.get(pins.WIDGET_PINS.format(ids=",".join(pin_ids[:MAX_PER_SITE])))
            status = status or st
            got = pins.parse_widget(body.decode("utf-8", "ignore")) if st == 200 else []
            cands += got
            notes.append(f"pins you named: {len(got)}")
        if not boards and not pin_ids:
            bpage = sources.fill(ALL["pinterest"]["boards_search"], query)
            try:
                _, _, _, hrefs = bm.render(bpage, scrolls=1)
                boards = pins.boards_from_links(hrefs, limit=args.max_boards)
                notes.append(f"board search: {len(boards)} boards")
            except Exception as e:
                notes.append(f"board search failed: {str(e)[:60]}")
            if not boards:
                notes.append(f"no public boards found logged out: web-search `site:pinterest.com {query}` and pass "
                             f"the board/pin URLs with --board")
        per_board = []
        for user, board in boards[:args.max_boards]:
            if http.limited:
                break
            url = (pins.WIDGET_BOARD.format(user=user, board=board) if board else pins.WIDGET_USER.format(user=user))
            got = []
            if want in ("auto", "widget"):
                st, body, _ = http.get(url)
                status = status or st
                if st == 200:
                    got = pins.parse_widget(body.decode("utf-8", "ignore"))
            if not got and want in ("auto", "rss"):
                rss = pins.BOARD_RSS.format(user=user, board=board) if board else pins.USER_RSS.format(user=user)
                st, body, _ = http.get(rss)
                status = status or st
                if st == 200 and b"<rss" in body[:500]:
                    got = pins.parse_rss(body.decode("utf-8", "ignore"))
            for c in got:
                c["extra"] = dict(c.get("extra") or {}, board=f"{user}/{board}")
            per_board.append(pins.rank(got, query))
            notes.append(f"{user}/{board or '(profile)'}: {len(got)}")
        cands += pins.interleave(per_board)  # a few from each board, not one board's whole page
        if boards:
            page = f"https://www.pinterest.com/{boards[0][0]}/{boards[0][1]}/"
    if http.limited:
        notes.append("rate limited (429), stopped")
    items = filter_candidates("pinterest", cands, limit)
    return items, status, "; ".join(notes), page


def candidates(site, query, args, bm, http, limit):
    route = ALL[site]["route"]
    if route == "browser":
        if not bm.own_session and not robots_ok(search_url(site, query), http):
            return [], None, "robots.txt disallows this search URL: open it yourself (inspo links)", search_url(site, query)
        return route_browser(site, query, bm, limit)
    if route == "feed":
        if not robots_ok(search_url(site, query), http):
            return [], None, "robots.txt disallows this feed", search_url(site, query)
        return route_feed(site, query, http, limit)
    if route == "api":
        return route_api(site, query, http, limit)
    if route == "pinterest":
        return route_pinterest(query, args, bm, http, limit)
    return [], None, "not pullable (inspo links)", search_url(site, query)


# ---------------------------------------------------------------- saving

def slug(s, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:n].strip("-") or "untitled"


def next_index(refs):
    nums = [int(m.group(1)) for r in refs for m in [re.match(r"(\d+)_", os.path.basename(r.get("file", "")))] if m]
    return max(nums, default=0) + 1


def entry(site, f, fname, query, page, route=""):
    extra = f.get("extra") or {}
    e = {
        "file": fname, "url": f["href"], "search_page": page, "image_url": f["src"],
        "creator": f.get("maker", "") or "", "source": f"{site}:{route or 'search'}", "group": "", "score": 0,
        "lesson": "", "licence": "look-only (all rights reserved)", "licence_url": "", "kind": "look-only",
        "title": f.get("alt", ""), "date": "", "query": query, "pulled": date.today().isoformat(),
        "note": "trace and credit the original maker; never reuse pixels",
    }
    for k in ("source_link", "maker_url", "pinner", "posted_by", "board", "site_licence", "source_site"):
        if extra.get(k):
            e[k] = extra[k]
    if f.get("dhash"):
        e["dhash"] = f["dhash"]
    return e


def load_refs(out):
    p = os.path.join(out, "refs.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    return []


def known_hashes(refs, out):
    """dhash of every ref already in the folder (from refs.json, else computed from the file)."""
    from PIL import Image
    hs = []
    for r in refs:
        if r.get("dhash"):
            hs.append(r["dhash"])
            continue
        p = os.path.join(out, r.get("file", ""))
        if r.get("file") and os.path.exists(p):
            try:
                with Image.open(p) as im:
                    hs.append(quality.dhash(im))
            except Exception:
                pass
    return hs


def fetch_image(c, http, bm, referer, use_browser):
    """Try the big rendition, then the fallbacks. One attempt each; a 429 stops the host."""
    from PIL import Image
    for url in [c["src"]] + list(c.get("fallbacks") or []):
        try:
            safeio.check_url(url)
            if use_browser:
                r = bm.context().request.get(url, headers={"Referer": referer}, timeout=30000)
                st, body = r.status, r.body() if r.ok else b""
                if len(body) > safeio.MAX_IMAGE_BYTES:
                    continue
                time.sleep(http.pause)
            else:
                st, body, _ = http.get(url, referer=referer)
            if st == 429:
                return None, url, "rate limited (429)"
            if not st or st >= 400 or not body:
                continue
            if safeio.image_kind(body) in (None, "svg"):
                continue  # an HTML error page or SVG: never decoded or saved
            im = Image.open(io.BytesIO(body))
            im.load()
            return im.convert("RGB"), url, ""
        except Exception:
            continue
    return None, "", "download failed"


def pull(args):
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("playwright missing: uv run --with playwright==1.65.3 python -m playwright install chromium", file=sys.stderr)
        return 2
    sites = sites_for(args.discipline, args.site)
    bad = [s for s in sites if s not in ALL]
    links_only = [s for s in sites if s in ALL and ALL[s]["route"] == "links"]
    if bad:
        print(f"unknown site(s): {', '.join(bad)}. Pullable: {', '.join(SITES)}", file=sys.stderr)
        return 2
    if links_only:
        print(f"not pullable: {', '.join(links_only)} ({'; '.join(ALL[s]['status'] for s in links_only)}). Open them "
              f"with `inspo links`, save what teaches something, then `inspo import` the screenshots.", file=sys.stderr)
        sites = [s for s in sites if s not in links_only]
    if not sites:
        return 2
    if "pinterest" in sites:
        print("pinterest: opt-in. Pinterest's robots.txt and terms disallow automated access; this uses your own "
              "API token or session first, then public board widgets/RSS, max 20 pins, 1 req/s.", file=sys.stderr)
    limit = max(1, min(args.limit, MAX_PER_SITE))
    os.makedirs(args.out, exist_ok=True)
    refs = load_refs(args.out)
    idx = next_index(refs)
    seen = known_hashes(refs, args.out)
    http = Http(args.pause)
    bm = Browser(args.cdp, args.profile, args.headed)
    report = []
    try:
        for site in sites:
            got, dropped = 0, {}
            try:
                items, status, note, page = candidates(site, args.query, args, bm, http, limit)
            except Exception as e:
                items, status, note, page = [], None, f"error: {str(e)[:100]}", search_url(site, args.query)
            use_browser = ALL[site]["route"] == "browser"
            for c in items:
                if urllib.parse.urlparse(c["src"]).netloc in http.limited:
                    note = (note + "; " if note else "") + "rate limited (429), stopped"
                    break
                im, used, err = fetch_image(c, http, bm, page if page.startswith("http") else c["href"], use_browser)
                if im is None:
                    dropped[err] = dropped.get(err, 0) + 1
                    if "429" in err:
                        note = (note + "; " if note else "") + "rate limited (429), stopped"
                        break
                    continue
                why, h = quality.reject_reason(im, seen)
                if why:
                    k = why.split(" (")[0]
                    dropped[k] = dropped.get(k, 0) + 1
                    continue
                seen.append(h)
                c = dict(c, src=used, dhash=h)
                fname = safeio.safe_name(f"{idx:02d}_{site}_{slug(c.get('alt') or args.query)}.jpg")
                im.save(os.path.join(args.out, fname), quality=88)
                refs.append(entry(site, c, fname, args.query, page, route=ALL[site]["route"]))
                idx += 1
                got += 1
            if dropped:
                note = (note + "; " if note else "") + "dropped " + ", ".join(f"{v} {k}" for k, v in dropped.items())
            if not got and not note:
                note = "no usable images"
            report.append({"site": site, "status": status, "saved": got, "page": page, "note": note})
            print(f"{site:20s} saved {got:2d}  http {status}  {note}".rstrip(), flush=True)
    finally:
        bm.close()
    with open(os.path.join(args.out, "refs.json"), "w", encoding="utf-8") as fh:
        json.dump(refs, fh, indent=2, ensure_ascii=False)
    total = sum(int(r["saved"]) for r in report)
    print(f"refs.json: {os.path.join(args.out, 'refs.json')} (+{total} look-only). Fill group + lesson + score, find "
          f"the maker for each, and keep them off public boards (make_board.py --public).")
    return 0 if total else 1


# ---------------------------------------------------------------- links / sites / doctor

def links(args):
    print("Open these in your own browser (logged in where you have accounts). Look, save the ones that teach "
          "something, and log them with the lesson (or `inspo import` your screenshots).\n")
    names = sites_for(args.discipline, None) if args.discipline else list(ALL)
    if args.discipline:
        names += [k for k, v in ALL.items() if v["route"] == "links" and args.discipline in v["disciplines"]]
    for name in names:
        print(f"  {name:20s} {search_url(name, args.query)}")
    return 0


def sites_cmd(args):
    if args.live:
        return doctor(args)
    rows = [(k, v) for k, v in ALL.items() if not args.discipline or args.discipline in v["disciplines"]]
    print(f"{'site':20s} {'route':9s} {'status':10s} {'login':5s} {'checked':10s} disciplines")
    for k, v in rows:
        print(f"{k:20s} {v['route']:9s} {v.get('status', '')[:10]:10s} {'yes' if v.get('needs_login') else 'no':5s} "
              f"{v.get('checked', ''):10s} {','.join(v['disciplines'])}")
    print("\nroute: browser/feed/api pull automatically; pinterest is opt-in (--site pinterest); links = open yourself. "
          "`inspo doctor` re-checks live.")
    return 0


def classify(n_items, status, note):
    note_l = (note or "").lower()
    if n_items:
        return "works"
    if "robots" in note_l:
        return "robots"
    if "login" in note_l:
        return "login"
    if "429" in note_l or "rate limited" in note_l:
        return "rate-limited"
    if status is not None and (status >= 400 or "blocked" in note_l or "bot check" in note_l):
        return "blocked"
    return "empty"


def doctor(args):
    """Live-check each site with its own test query: candidates only, nothing downloaded or saved."""
    names = [s.strip() for s in (args.site or "").split(",") if s.strip()] or list(ALL)
    if getattr(args, "discipline", None):
        names = [n for n in names if args.discipline in ALL[n]["disciplines"]]
    http = Http(args.pause)
    bm = Browser(getattr(args, "cdp", ""), getattr(args, "profile", ""), False)
    today = date.today().isoformat()
    results = {}
    ns = argparse.Namespace(board=[], max_boards=2, pinterest_route="auto", pause=args.pause)
    try:
        for name in names:
            v = ALL[name]
            q = v.get("test_query") or args.query
            t0 = time.time()
            try:
                if v["route"] == "links":
                    st, title, found, _ = bm.render(search_url(name, q), scrolls=1)
                    if WALL.search(title or ""):
                        verdict = "login"
                    elif st and st >= 400 and not found:
                        verdict = "blocked"
                    else:
                        verdict = v.get("status", "links")
                    n, note = 0, f"links-only; page http {st}, '{(title or '')[:40]}'"
                else:
                    items, st, note, _ = candidates(name, q, ns, bm, http, 5)
                    n = len(items)
                    verdict = classify(n, st, note)
            except Exception as e:
                n, st, note, verdict = 0, None, f"error: {str(e)[:80]}", "error"
            results[name] = verdict
            print(f"{name:20s} {verdict:12s} items {n:2d}  http {st}  {time.time() - t0:4.1f}s  {note[:90]}", flush=True)
            if args.write and v["route"] != "links":
                v["status"], v["checked"] = verdict, today
            elif args.write:
                v["checked"] = today
    finally:
        bm.close()
    if args.write:
        sources.save_registry(REG)
        print(f"wrote status to {sources.REGISTRY}")
    ok = sum(1 for k, r in results.items() if r == "works")
    print(f"\n{ok}/{sum(1 for k in results if ALL[k]['route'] != 'links')} pullable sites work; "
          f"{sum(1 for k in results if ALL[k]['route'] == 'links')} are links-only.")
    return 0


# ---------------------------------------------------------------- import (the owner's own screenshots / pins)

IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".heic")


def parse_url_line(line):
    """'URL [| maker [| page url]]' or 'URL maker=Name page=https://...' -> dict. '' for comments/blank lines."""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    if "|" in line:
        bits = [b.strip() for b in line.split("|")]
        return {"url": bits[0], "maker": bits[1] if len(bits) > 1 else "", "page": bits[2] if len(bits) > 2 else ""}
    parts = line.split()
    d = {"url": parts[0], "maker": "", "page": ""}
    for p in parts[1:]:
        if p.startswith("maker="):
            d["maker"] = p[6:].replace("_", " ")
        elif p.startswith("page="):
            d["page"] = p[5:]
    return d


def _ask(prompt, interactive):
    if not interactive:
        return ""
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def import_cmd(args):
    from PIL import Image
    os.makedirs(args.out, exist_ok=True)
    refs = load_refs(args.out)
    idx = next_index(refs)
    seen = known_hashes(refs, args.out)
    interactive = sys.stdin.isatty() and not args.no_input
    http = Http(args.pause)
    site = args.site or "own"
    items = []  # (label, loader, maker, page)
    src = os.path.expanduser(args.source)
    if os.path.isdir(src):
        for fn in sorted(os.listdir(src)):
            if fn.lower().endswith(IMG_EXT):
                items.append({"label": fn, "path": os.path.join(src, fn), "maker": args.maker, "page": args.url})
    elif os.path.isfile(src):
        with open(src, encoding="utf-8") as fh:
            for line in fh:
                d = parse_url_line(line)
                if d:
                    items.append({"label": d["url"], "url": d["url"], "maker": d["maker"] or args.maker,
                                  "page": d["page"] or args.url})
    else:
        print(f"not a folder or file: {src}", file=sys.stderr)
        return 2
    added, skipped = 0, []
    for it in items:
        title, extra, pid = "", {}, ""
        try:
            if "path" in it:
                im = Image.open(it["path"])
                im.load()
                im = im.convert("RGB")
                img_url = ""
            else:
                url = it["url"]
                pid = pins.pin_id(url) if pins.is_pinterest(url) else ""
                cands = []
                if pid:  # a pin you saved: image, source link and maker from the public pin widget endpoint
                    st, body, _ = http.get(pins.WIDGET_PINS.format(ids=pid))
                    cands = pins.parse_widget(body.decode("utf-8", "ignore")) if st == 200 else []
                    if not cands:
                        skipped.append((it["label"], f"pin not readable (http {st})"))
                        continue
                    c = cands[0]
                    it["page"] = it["page"] or c["href"]
                    it["maker"] = it["maker"] or c["maker"]
                    title, extra = c["alt"], c["extra"]
                    im, img_url, err = fetch_image(c, http, None, "https://www.pinterest.com/", False)
                else:
                    im, img_url, err = fetch_image({"src": url}, http, None, "", False)
                if im is None:
                    skipped.append((it["label"], "not an image URL (open the page and screenshot it instead)"))
                    continue
        except Exception as e:
            skipped.append((it["label"], f"unreadable: {str(e)[:60]}"))
            continue
        why, h = quality.reject_reason(im, seen, min_side=args.min_side)
        if why:
            skipped.append((it["label"], why))
            continue
        page = it["page"] or _ask(f"{it['label'][:60]}: page URL where you found it (enter to skip): ", interactive)
        maker = it["maker"] or _ask(f"{it['label'][:60]}: maker / studio (enter to skip): ", interactive)
        seen.append(h)
        isite = site if args.site or not pid else "pinterest"
        stem = slug(title or os.path.splitext(os.path.basename(it['label']))[0])
        fname = safeio.safe_name(f"{idx:02d}_{isite}_{stem}.jpg")
        im.save(os.path.join(args.out, fname), quality=90)
        f = {"href": page, "src": img_url or it.get("url", ""), "alt": title, "maker": maker, "extra": extra, "dhash": h}
        e = entry(isite, f, fname, args.query or "", "", route="import")
        e["source"] = f"import:{isite}"
        e["note"] = "imported by the owner; look-only. Fill url/creator if blank, never reuse pixels"
        refs.append(e)
        idx += 1
        added += 1
    with open(os.path.join(args.out, "refs.json"), "w", encoding="utf-8") as fh:
        json.dump(refs, fh, indent=2, ensure_ascii=False)
    for label, why in skipped:
        print(f"  skipped {label[:70]}: {why}")
    missing = sum(1 for r in refs[-added:] if not r["url"] or not r["creator"]) if added else 0
    print(f"imported {added} look-only refs into {args.out}/refs.json"
          + (f"; {missing} still need url/creator filled in" if missing else ""))
    return 0 if added else 1


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list sites (same as `sites`)")
    sub = ap.add_subparsers(dest="cmd")

    def own_browser(p):
        p.add_argument("--cdp", default="", help="your own Chrome: start it with --remote-debugging-port=9222 "
                                                 "--user-data-dir=<dir>, log in, then pass http://127.0.0.1:9222")
        p.add_argument("--profile", default="", help="a Chromium user-data-dir you logged in with (not your daily "
                                                     "profile while Chrome is open)")

    p = sub.add_parser("pull", help="save look-only images from public search pages, feeds and APIs")
    p.add_argument("--query", required=True)
    p.add_argument("--site", default=None, help=f"comma list (default {DEFAULT_SITES}; pinterest only by name)")
    p.add_argument("--discipline", choices=DISCIPLINES, help="every working site for a discipline")
    p.add_argument("--limit", type=int, default=6, help=f"per site, max {MAX_PER_SITE}")
    p.add_argument("--out", required=True, help="the job's refs/ folder")
    p.add_argument("--pause", type=float, default=1.2, help="seconds between requests to a host (min 1)")
    p.add_argument("--board", action="append", help="pinterest board: user/board or its URL (repeatable)")
    p.add_argument("--max-boards", type=int, default=3, help="pinterest boards to read when discovering")
    p.add_argument("--pinterest-route", default="auto", choices=["auto", "api", "session", "widget", "rss"])
    p.add_argument("--headed", action="store_true", help="show the browser window")
    own_browser(p)
    l = sub.add_parser("links", help="print search links for every site, including login-only ones")
    l.add_argument("--query", required=True)
    l.add_argument("--discipline", choices=DISCIPLINES)
    s = sub.add_parser("sites", help="list the site registry")
    s.add_argument("--discipline", choices=DISCIPLINES)
    s.add_argument("--live", action="store_true", help="run doctor instead of showing the stored status")
    s.add_argument("--site", default="")
    s.add_argument("--query", default="poster")
    s.add_argument("--write", action="store_true")
    s.add_argument("--pause", type=float, default=1.2)
    d = sub.add_parser("doctor", help="live-check every site (no downloads): works / blocked / login / robots")
    d.add_argument("--site", default="", help="comma list (default: all)")
    d.add_argument("--discipline", choices=DISCIPLINES)
    d.add_argument("--query", default="poster", help="fallback test query when a site has no test_query")
    d.add_argument("--write", action="store_true", help="store status + checked date in the registry")
    d.add_argument("--pause", type=float, default=1.2)
    own_browser(d)
    i = sub.add_parser("import", help="ingest your own saved screenshots/pins (folder) or a urls.txt")
    i.add_argument("source", help="folder of images, or a text file: one 'URL | maker | page url' per line")
    i.add_argument("--out", required=True)
    i.add_argument("--site", default="", help="where they came from (pinterest, savee, mobbin...)")
    i.add_argument("--maker", default="", help="maker for all of them")
    i.add_argument("--url", default="", help="page URL for all of them")
    i.add_argument("--query", default="")
    i.add_argument("--min-side", type=int, default=quality.MIN_LONG_SIDE)
    i.add_argument("--no-input", action="store_true", help="don't ask for url/maker; leave them blank")
    i.add_argument("--pause", type=float, default=1.2)
    a = ap.parse_args(argv)
    if a.list:
        return sites_cmd(argparse.Namespace(live=False, discipline=None))
    if a.cmd == "pull":
        return pull(a)
    if a.cmd == "links":
        return links(a)
    if a.cmd == "sites":
        return sites_cmd(a)
    if a.cmd == "doctor":
        return doctor(a)
    if a.cmd == "import":
        return import_cmd(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
