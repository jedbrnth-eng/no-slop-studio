"""Pinterest routes for inspo.py. Pinterest's robots.txt disallows all crawlers and its terms forbid automated access
"without our express prior permission", so every route here is opt-in (`--site pinterest`), capped at 20 pins,
one request a second, and stops on 429. In order of how sanctioned they are:

  api      Official API v5 with your own token (PINTEREST_TOKEN env var, never printed or saved). Reads YOUR pins
           and boards only: /v5/search/pins (your pins) and /v5/boards/<id>/pins for boards whose name matches.
  session  Your own logged-in browser (--cdp http://127.0.0.1:9222 or --profile <user-data-dir>): the search page
           as you would see it. Nothing is stored; no cookies are read or written by this script.
  widget   The public endpoint Pinterest's own board/profile embed widget calls
           (widgets.pinterest.com/v3/pidgets/boards/<user>/<board>/pins/): up to 50 pins of a PUBLIC board, with the
           outbound source link and, when Pinterest knows it, the original maker (attribution.author_name).
  rss      Public board feed (/<user>/<board>.rss): ~25 newest pins, pin link + small image, no source link.

Boards come from --board (user/board or a board URL), else from Pinterest's own board-search page rendered once
logged out (/search/boards/?q=), else from a web search you run (`site:pinterest.com <query>`) and pass in.
"""
import html
import json
import re
import urllib.parse

from inspo_quality import maker_from_title
WIDGET_BOARD = "https://widgets.pinterest.com/v3/pidgets/boards/{user}/{board}/pins/"
WIDGET_USER = "https://widgets.pinterest.com/v3/pidgets/users/{user}/pins/"
WIDGET_PINS = "https://widgets.pinterest.com/v3/pidgets/pins/info/?pin_ids={ids}"
BOARD_RSS = "https://www.pinterest.com/{user}/{board}.rss"
USER_RSS = "https://www.pinterest.com/{user}/feed.rss"
API = "https://api.pinterest.com/v5"
SIZES = ("originals", "1200x", "736x", "564x")  # largest first; originals 403s when Pinterest re-encoded the upload

# First path segments that are Pinterest pages, not usernames.
RESERVED = {"pin", "search", "ideas", "today", "_", "shopping", "business", "password", "settings", "about",
            "categories", "explore", "topics", "login", "signup", "resource", "news_hub", "homefeed", "videos",
            "board", "boards", "following", "followers", "notifications", "inbox", "creator-hub", "v3_sitemaps"}
PIN_HOST = re.compile(r"(^|\.)pinterest\.[a-z.]+$")


def is_pinterest(url):
    return bool(PIN_HOST.search(urllib.parse.urlparse(url).netloc.lower().split(":")[0]))


def board_ref(s):
    """'user/board', 'https://uk.pinterest.com/user/board/' or 'pinterest.com/user/board' -> ('user', 'board').
    A bare username or a profile URL gives ('user', ''). None when it is not a board/profile."""
    s = (s or "").strip()
    if "://" in s or s.startswith("pinterest.") or ".pinterest." in s:
        u = urllib.parse.urlparse(s if "://" in s else "https://" + s)
        if not is_pinterest(u.geturl()):
            return None
        s = u.path
    parts = [p for p in s.strip("/").split("/") if p]
    if not parts or parts[0].lower() in RESERVED or not re.fullmatch(r"[A-Za-z0-9_.-]{2,40}", parts[0]):
        return None
    if len(parts) == 1:
        return (parts[0], "")
    if len(parts) == 2 and re.fullmatch(r"[A-Za-z0-9_%.-]+", parts[1]) and parts[1] not in ("_saved", "_created", "pins"):
        return (parts[0], parts[1])
    return None


def boards_from_links(hrefs, limit=6):
    """Board candidates from a rendered board-search page or a list of web-search result URLs."""
    out = []
    for h in hrefs:
        if "://" in h and not is_pinterest(h):
            continue
        ref = board_ref(h)
        if ref and ref[1] and ref not in out:
            out.append(ref)
    return out[:limit]


def pin_id(url):
    """Numeric pin id from /pin/<id>/ or the slug form web search returns (/pin/some-title--<id>)."""
    m = re.search(r"/pin/(?:[A-Za-z0-9-]*?-)?(\d{6,})(?:[/?#]|$)", url or "")
    return m.group(1) if m else ""


def size_ladder(url):
    """Pinterest image URL -> the same image at each size, largest first."""
    m = re.match(r"(https://i\.pinimg\.com/)[^/]+(/.+)$", url or "")
    if not m:
        return [url] if url else []
    return [m.group(1) + s + m.group(2) for s in SIZES]


def _clean(s):
    return html.unescape(re.sub(r"\s+", " ", s or "")).strip()


def _pin_candidate(p):
    """One widget / pin-info pin -> candidate. Credit goes to the maker (attribution), not the pinner."""
    imgs = p.get("images") or {}
    big = max(imgs.values(), key=lambda i: (i.get("width") or 0) * (i.get("height") or 0), default=None)
    if not big:
        return None
    att = p.get("attribution") or {}
    rich = p.get("rich_metadata") or {}
    link = html.unescape(p.get("link") or "")
    if link and is_pinterest(link) and "/pin/" not in link:
        link = ""  # Pinterest's own promo pages are not a source
    desc = _clean(p.get("description") or att.get("title"))
    maker = att.get("author_name") or maker_from_title(desc)  # never the pinner, never the blog that reposted it
    site_name = rich.get("site_name", "") if isinstance(rich, dict) else ""
    pinner = (p.get("pinner") or {}).get("full_name", "")
    ladder = size_ladder(big["url"])
    return {"src": ladder[0], "fallbacks": ladder[1:] + ([big["url"]] if big["url"] not in ladder else []),
            "href": f"https://www.pinterest.com/pin/{p['id']}/", "alt": desc[:140],
            "maker": _clean(maker), "w": big.get("width", 0), "h": big.get("height", 0),
            "extra": {"source_link": att.get("url") or link, "maker_url": att.get("author_url", ""),
                      "pinner": pinner, "is_video": bool(p.get("is_video")), "domain": p.get("domain", ""),
                      "source_site": site_name}}


def parse_widget(text):
    """widgets.pinterest.com board/user pins or pins/info JSON -> candidates (videos skipped)."""
    d = json.loads(text)
    if d.get("status") != "success":
        return []
    data = d.get("data")
    pins = data.get("pins", []) if isinstance(data, dict) else (data or [])
    out = []
    for p in pins:
        if not isinstance(p, dict) or p.get("is_video"):
            continue
        c = _pin_candidate(p)
        if c:
            out.append(c)
    return out


def parse_rss(text):
    """Board/user RSS -> candidates. The feed has the pin link and a 236x image; no source link."""
    from inspo_sources import parse_feed
    out = []
    for c in parse_feed(text, "pinterest"):
        ladder = size_ladder(c["src"])
        out.append(dict(c, src=ladder[0] if ladder else c["src"], fallbacks=ladder[1:], maker="",
                        extra={"source_link": "", "pinner": ""}))
    return out


def parse_api_pins(text):
    """Pinterest API v5 list response ({items: [...]}) -> candidates."""
    d = json.loads(text)
    out = []
    for p in d.get("items", []):
        media = p.get("media") or {}
        if media.get("media_type") not in (None, "image"):
            continue
        imgs = media.get("images") or {}
        ranked = sorted(imgs.values(), key=lambda i: -((i.get("width") or 0) * (i.get("height") or 0)))
        if not ranked:
            continue
        urls = []
        for u in size_ladder(ranked[0]["url"]) + [i["url"] for i in ranked]:
            if u not in urls:
                urls.append(u)
        out.append({"src": urls[0], "fallbacks": urls[1:], "href": f"https://www.pinterest.com/pin/{p['id']}/",
                    "alt": _clean(p.get("title") or p.get("alt_text") or p.get("description"))[:140], "maker": "",
                    "w": ranked[0].get("width", 0), "h": ranked[0].get("height", 0),
                    "extra": {"source_link": p.get("link") or "", "pinner": (p.get("board_owner") or {}).get("username", ""),
                              "domain": urllib.parse.urlparse(p.get("link") or "").netloc}})
    return out


def api_boards_matching(text, query):
    """/v5/boards list -> ids of boards whose name or description shares a word with the query."""
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
    out = []
    for b in json.loads(text).get("items", []):
        name = f"{b.get('name', '')} {b.get('description', '')}".lower()
        if words & set(re.findall(r"\w+", name)):
            out.append(b["id"])
    return out


def rank(cands, query):
    """Pins whose text mentions the query words first (stable otherwise)."""
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 2]
    def score(c):
        t = (c.get("alt") or "").lower()
        return -sum(w in t for w in words)
    return sorted(cands, key=score)


def interleave(lists):
    """Round-robin: first of each list, then second of each... so one big board can't fill the whole pull."""
    out = []
    for i in range(max((len(x) for x in lists), default=0)):
        out += [x[i] for x in lists if i < len(x)]
    return out
