"""Site registry and the non-browser routes for inspo.py: the sites' own RSS search feeds and keyless JSON APIs.
Every parser takes text and returns candidate dicts, so tests run offline on saved fixtures:
  {src, fallbacks, href, alt, maker, w, h, extra}
"""
import html
import json
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.path.join(HERE, "data", "inspo_sites.json")
NS = {"dc": "http://purl.org/dc/elements/1.1/", "content": "http://purl.org/rss/1.0/modules/content/",
      "media": "http://search.yahoo.com/mrss/"}


def load_registry(path=REGISTRY):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_registry(reg, path=REGISTRY):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(reg, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def fill(tpl, query):
    q = query.strip()
    return tpl.format(q=urllib.parse.quote(q), qp=urllib.parse.quote_plus(q),
                      qd=urllib.parse.quote(q.lower().replace(" ", "-")))


IMG = re.compile(r"<img\b[^>]*>", re.I)


def _attr(tag, name):
    m = re.search(r"\b%s\s*=\s*\"([^\"]*)\"" % name, tag, re.I) or re.search(r"\b%s\s*=\s*'([^']*)'" % name, tag, re.I)
    return html.unescape(m.group(1)) if m else ""


def best_img(fragment):
    """Largest image in an HTML fragment: the biggest srcset entry, else src. Returns (url, w, h)."""
    best = ("", 0, 0)
    for tag in IMG.findall(fragment or ""):
        w = int(_attr(tag, "width") or 0)
        h = int(_attr(tag, "height") or 0)
        src = _attr(tag, "src")
        srcset = _attr(tag, "srcset")
        cands = [(src, w)]
        for part in srcset.split(","):
            bits = part.strip().split()
            if len(bits) == 2 and bits[1].endswith("w") and bits[1][:-1].isdigit():
                cands.append((bits[0], int(bits[1][:-1])))
        url, cw = max(cands, key=lambda c: c[1])
        if not url.startswith("http"):
            continue
        h2 = int(h * cw / w) if w and h and cw else h
        if not best[0] or cw * max(h2, 1) > best[1] * max(best[2], 1):
            best = (url, cw, h2)
    return best


def parse_feed(text, site=""):
    """RSS 2.0 (WordPress search feeds, Pinterest board RSS): one candidate per item that carries an image."""
    root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    out = []
    for it in root.iter("item"):
        title = html.unescape((it.findtext("title") or "").strip())
        link = (it.findtext("link") or "").strip()
        poster = (it.findtext("dc:creator", namespaces=NS) or "").strip()
        frag = (it.findtext("content:encoded", namespaces=NS) or "") + (it.findtext("description") or "")
        src, w, h = best_img(frag)
        for m in it.findall("media:content", NS) + it.findall("enclosure"):
            u = m.get("url", "")
            if u and (m.get("medium") == "image" or (m.get("type") or "").startswith("image")) and not src:
                src, w, h = u, int(m.get("width") or 0), int(m.get("height") or 0)
        if not src or not link:
            continue
        out.append({"src": src, "fallbacks": [], "href": link, "alt": title[:140], "maker": "",
                    "w": w, "h": h, "extra": {"posted_by": poster}})
    return out


def parse_sketchfab(text):
    """Sketchfab /v3/search?type=models: viewer URL, largest thumbnail, the modeller, the model's licence label."""
    data = json.loads(text)
    out = []
    for r in data.get("results", []):
        thumbs = sorted((r.get("thumbnails") or {}).get("images", []), key=lambda i: -(i.get("width") or 0))
        if not thumbs or r.get("isAgeRestricted"):
            continue
        big = next((t for t in thumbs if (t.get("width") or 0) <= 1280), thumbs[0])
        user = r.get("user") or {}
        lic = (r.get("license") or {}).get("label", "") if isinstance(r.get("license"), dict) else ""
        out.append({"src": big["url"], "fallbacks": [t["url"] for t in thumbs if t is not big][:1],
                    "href": r.get("viewerUrl", ""), "alt": (r.get("name") or "")[:140],
                    "maker": user.get("displayName") or user.get("username") or "", "w": big.get("width", 0),
                    "h": big.get("height", 0),
                    "extra": {"maker_url": user.get("profileUrl", ""),
                              "site_licence": lic + (" (downloadable)" if r.get("isDownloadable") else "")}})
    return out
