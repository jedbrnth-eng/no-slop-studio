#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""ref_search: pull REAL references from free, open, no-login APIs, with licence metadata, into refs/.

  uv run scripts/ref_search.py --query "risograph poster" --source openverse,commons --limit 6 --out jobs/x/refs
  uv run scripts/ref_search.py --query "chrome typography" --source all --licence by --limit 4
  uv run scripts/ref_search.py --query "linear" --source itunes --limit 1        # every App Store screenshot of 1 app
  uv run scripts/ref_search.py --list

Sources (all keyless; checked live 2026-12-11):
  openverse   api.openverse.org        CC-licensed photos/illustrations (Flickr, museums...). Anonymous rate-limited.
  commons     Wikimedia Commons API    photos, scans, signage, print ephemera. Licence per file (often CC BY-SA).
  met         The Met Collection API   v1.1 search. Open Access objects are CC0; others are look-only.
  aic         Art Institute of Chicago IIIF images; is_public_domain -> CC0.
  cma         Cleveland Museum of Art  Open Access; cc0=1 filter.
  smithsonian api.si.edu               uses the public DEMO_KEY unless SI_API_KEY / DATA_GOV_API_KEY is set
                                       (DEMO_KEY: ~10 requests/hour per IP; a 429 skips the source cleanly).
                                       CC0 media only unless --licence any.
  cooperhewitt api.cooperhewitt.org    Cooper Hewitt design museum, GraphQL. Per-image cc0 flag; others look-only.
                                       (1 request/second, 30/minute: one search call per query.)
  vam         api.vam.ac.uk v2         V&A. Images are (c) V&A, free for NON-COMMERCIAL use only: look-only,
                                       so only searched with --licence any.
  rijks       data.rijksmuseum.nl      Rijksmuseum Linked Data search (title/description, Dutch titles common).
                                       Rights per object: CC0 / Public Domain Mark, else look-only.
  wellcome    api.wellcomecollection.org  Wellcome Collection images; licence per image (CC0/PDM/CC BY/BY-NC).
  loc         loc.gov/photos JSON      Library of Congress prints & photos. Only items whose rights advisory
                                       says "no known restrictions" / public domain are kept. Slow (~20 s/search).
  itunes      iTunes search + lookup   App Store screenshots of shipped apps: INSPIRATION ONLY (copyrighted).
  polyhaven   api.polyhaven.com        CC0 texture/HDRI/model thumbnails (material refs).

--licence cc0  keep only CC0 / public domain (safe to reuse pixels)
--licence by   CC0 + CC BY / BY-SA (reuse with credit; SA has share-alike terms)
--licence any  everything, including NC and look-only (inspiration only: never copy pixels)

Each kept image is saved as refs/NN_<source>_<slug>.jpg and appended to refs/refs.json with kind "real", url (landing
page), image_url, creator, source "<family>:<detail>", licence, licence_url, title, date, query, and empty group/lesson
for you to fill (a ref without a lesson doesn't count). A contact sheet is written next to the refs folder.
"""
import argparse
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safeio  # noqa: E402  (same folder; stdlib only)

# "Mozilla/5.0 (compatible; ...)" form: the AIC IIIF CDN returns 403 to bare tool UAs but serves this identified one.
UA = "Mozilla/5.0 (compatible; no-slop-studio/1.0; +https://github.com/jedbrnth-eng/no-slop-studio)"
SOURCES = ["openverse", "commons", "met", "aic", "cma", "smithsonian", "cooperhewitt", "vam", "rijks", "wellcome",
           "loc", "itunes", "polyhaven"]
LOOK_ONLY = {"itunes": "screenshots are inspiration only", "vam": "V&A images are non-commercial use only"}
EXTS = (".jpg", ".jpeg", ".png", ".webp")
RETRY_SLEEP = 3      # seconds before the single 5xx / timeout retry
MAX_RETRY_AFTER = 5  # honour a 429 Retry-After up to this many seconds once; longer = skip the source


class RateLimited(Exception):
    """HTTP 429 whose Retry-After is too long to wait out: skip the source, don't hammer it."""


def _retry_after(e):
    try:
        return int((e.headers or {}).get("Retry-After") or 0)
    except (TypeError, ValueError):
        return 0


def _fetch(req, timeout, tries=2):
    """One retry for 5xx / timeouts (free APIs throw transient 502/503/504); 429 -> wait briefly once or RateLimited."""
    waited_429 = False
    for i in range(tries + 1):
        try:
            with safeio.urlopen(req, timeout=timeout) as r:
                return safeio.read_capped(r, safeio.MAX_PAGE_BYTES)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                ra = _retry_after(e)
                if waited_429 or ra > MAX_RETRY_AFTER:
                    raise RateLimited("HTTP 429 from %s (Retry-After %ss)" % (urllib.parse.urlsplit(req.full_url).netloc,
                                                                          ra or "?")) from e
                waited_429 = True
                time.sleep(max(ra, 1))
                continue
            if e.code < 500 or i >= tries - 1:
                raise
        except (TimeoutError, urllib.error.URLError) as e:
            if isinstance(e, urllib.error.HTTPError) or i >= tries - 1:
                raise
        time.sleep(RETRY_SLEEP)
    raise RateLimited("HTTP 429 from %s" % urllib.parse.urlsplit(req.full_url).netloc)


def get_json(url, timeout=30, tries=2, headers=None):
    h = {"User-Agent": UA, "Accept": "application/json", "AIC-User-Agent": "no-slop-studio (design reference research)"}
    h.update(headers or {})
    return json.loads(_fetch(urllib.request.Request(url, headers=h), timeout, tries).decode("utf-8"))


def post_json(url, payload, timeout=30, tries=2):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"User-Agent": UA, "Accept": "application/json",
                                          "Content-Type": "application/json"})
    return json.loads(_fetch(req, timeout, tries).decode("utf-8"))


def get_bytes(url, referer=None, timeout=60):
    """Plain GET first; on 403 retry once with the landing page as Referer (some CDNs want it, AIC's rejects it)."""
    h = {"User-Agent": UA, "AIC-User-Agent": "no-slop-studio (design reference research)"}
    try:
        with safeio.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            return safeio.read_capped(r, safeio.MAX_IMAGE_BYTES)
    except urllib.error.HTTPError as e:
        if e.code != 403 or not referer:
            raise
    h["Referer"] = referer
    with safeio.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return safeio.read_capped(r, safeio.MAX_IMAGE_BYTES)


def q(s):
    return urllib.parse.quote(s)


def lic_class(lic):
    """Normalise a licence string to cc0 | by | nc | look."""
    s = (lic or "").lower().replace("_", " ").replace("-", " ")
    if not s:
        return "look"
    if ("cc0" in s or "public domain" in s or s.strip() in ("pdm", "pd") or "no restrictions" in s
            or "no known restrictions" in s):
        return "cc0"
    if "nc" in s.split() or "noncommercial" in s or "non commercial" in s:
        return "nc"
    if "nd" in s.split():
        return "nc"  # no-derivatives: treat as look-only for a design studio
    if s.startswith("cc by") or s.startswith("by") or "attribution" in s or "cc by" in s:
        return "by"
    return "look"


def allowed(lic, level):
    c = lic_class(lic)
    if level == "any":
        return True
    if level == "cc0":
        return c == "cc0"
    return c in ("cc0", "by")


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


# ---------------------------------------------------------------------------------------------- sources
# each returns a list of dicts: image_url, url, title, creator, licence, licence_url, date, detail


def src_openverse(query, limit, level):
    params = {"q": query, "page_size": min(20, max(limit * 3, 6)), "mature": "false"}
    if level == "cc0":
        params["license"] = "cc0,pdm"
    elif level == "by":
        params["license"] = "cc0,pdm,by,by-sa"
    d = get_json("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params))
    out = []
    for r in d.get("results", []):
        lic = ("CC0" if r.get("license") == "cc0" else "Public Domain Mark" if r.get("license") == "pdm"
               else "CC %s %s" % (r.get("license", "").upper(), r.get("license_version") or ""))
        out.append({"image_url": r.get("url"), "url": r.get("foreign_landing_url") or r.get("detail_url"),
                    "title": r.get("title"), "creator": r.get("creator") or "unknown", "licence": lic.strip(),
                    "licence_url": r.get("license_url"), "date": "", "detail": r.get("provider") or r.get("source"),
                    "attribution": r.get("attribution")})
    return out


def src_commons(query, limit, level):
    params = {"action": "query", "generator": "search", "gsrsearch": query + " filetype:bitmap", "gsrnamespace": 6,
              "gsrlimit": min(50, limit * 4), "prop": "imageinfo", "iiprop": "url|extmetadata|size",
              "iiurlwidth": 1200, "format": "json"}
    d = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params))
    pages = sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        em = ii.get("extmetadata") or {}
        val = lambda k: strip_html((em.get(k) or {}).get("value", ""))  # noqa: E731
        out.append({"image_url": ii.get("thumburl") or ii.get("url"), "url": ii.get("descriptionurl"),
                    "title": p.get("title", "").replace("File:", ""), "creator": val("Artist") or "unknown",
                    "licence": val("LicenseShortName"), "licence_url": val("LicenseUrl"),
                    "date": val("DateTimeOriginal")[:40], "detail": "wikimedia",
                    "attribution": val("Attribution") or val("Credit")})
    return out


def src_met(query, limit, level):
    d = get_json("https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&limit=%d&q=%s"
                 % (min(80, limit * 8), q(query)))
    out = []
    for oid in (d.get("objectIDs") or [])[: limit * 8]:
        try:
            o = get_json("https://collectionapi.metmuseum.org/public/collection/v1/objects/%s" % oid)
        except Exception:
            continue
        img = o.get("primaryImage") or o.get("primaryImageSmall")
        if not img:
            continue
        pd = o.get("isPublicDomain")
        out.append({"image_url": img, "url": o.get("objectURL"), "title": o.get("title"),
                    "creator": o.get("artistDisplayName") or o.get("culture") or "unknown",
                    "licence": "CC0 (Met Open Access)" if pd else "look only (Met, not Open Access)",
                    "licence_url": "https://www.metmuseum.org/policies/image-resources" if pd else "",
                    "date": o.get("objectDate"), "detail": o.get("department")})
        if len([x for x in out if allowed(x["licence"], level)]) >= limit:
            break
    return out


def src_aic(query, limit, level):
    fields = "id,title,artist_display,image_id,is_public_domain,date_display"
    url = "https://api.artic.edu/api/v1/artworks/search?q=%s&limit=%d&fields=%s" % (q(query), min(100, limit * 4), fields)
    if level != "any":
        url += "&query[term][is_public_domain]=true"
    d = get_json(url)
    out = []
    for r in d.get("data", []):
        if not r.get("image_id"):
            continue
        pd = r.get("is_public_domain")
        out.append({"image_url": "https://www.artic.edu/iiif/2/%s/full/843,/0/default.jpg" % r["image_id"],
                    "url": "https://www.artic.edu/artworks/%s" % r["id"], "title": r.get("title"),
                    "creator": (r.get("artist_display") or "unknown").split("\n")[0],
                    "licence": "CC0 (AIC public domain)" if pd else "look only (AIC, in copyright)",
                    "licence_url": "https://www.artic.edu/image-licensing" if pd else "",
                    "date": r.get("date_display"), "detail": "artic"})
    return out


def src_cma(query, limit, level):
    url = "https://openaccess-api.clevelandart.org/api/artworks/?q=%s&has_image=1&limit=%d" % (q(query), limit * 3)
    if level != "any":
        url += "&cc0=1"
    d = get_json(url)
    out = []
    for r in d.get("data", []):
        web = ((r.get("images") or {}).get("web") or {}).get("url")
        if not web:
            continue
        creators = ", ".join(c.get("description", "") for c in (r.get("creators") or [])[:2])
        if not creators and isinstance(r.get("culture"), list) and r["culture"]:
            creators = r["culture"][0]
        lic = "CC0 (CMA Open Access)" if r.get("share_license_status") == "CC0" else "look only (CMA)"
        out.append({"image_url": web, "url": r.get("url"), "title": r.get("title"), "creator": creators or "unknown",
                    "licence": lic, "licence_url": "https://www.clevelandart.org/open-access" if "CC0" in lic else "",
                    "date": r.get("creation_date"), "detail": r.get("type")})
    return out


def src_smithsonian(query, limit, level):
    key = os.environ.get("SI_API_KEY") or os.environ.get("DATA_GOV_API_KEY") or "DEMO_KEY"
    qq = "%s AND online_media_type:Images" % query
    if level != "any":
        qq += " AND media_usage:CC0"
    # key in a header, not the query string, so it never lands in an error message, log or provenance URL
    d = get_json("https://api.si.edu/openaccess/api/v1.0/search?q=%s&rows=%d" % (q(qq), limit * 3),
                 headers={"X-Api-Key": key})
    out = []
    for r in (d.get("response") or {}).get("rows", []):
        dn = r.get("content", {}).get("descriptiveNonRepeating", {})
        media = [m for m in (dn.get("online_media") or {}).get("media", []) if m.get("type") == "Images"]
        if not media:
            continue
        m = media[0]
        cc0 = (m.get("usage") or {}).get("access") == "CC0"
        names = [n.get("content") for n in (r.get("content", {}).get("freetext", {}).get("name") or [])]
        out.append({"image_url": m.get("content", "") + "&max=1200", "url": dn.get("record_link") or dn.get("guid"),
                    "title": r.get("title"), "creator": (names[0] if names else dn.get("data_source")) or "unknown",
                    "licence": "CC0 (Smithsonian Open Access)" if cc0 else "look only (Smithsonian)",
                    "licence_url": "https://www.si.edu/openaccess" if cc0 else "",
                    "date": "", "detail": r.get("unitCode")})
    return out


def src_cooperhewitt(query, limit, level):
    """GraphQL; media carry cc0: true when the object is CC0 (field absent otherwise). One call: 1 req/s limit."""
    size = 100 if level != "any" else min(100, limit * 4)  # CC0 media are sparse (1-40 per 100 hits)
    gql = ('{ object(hasImages: true, size: %d, general: %s) '
           '{ id summary date identifier multimedia agent { name role } } }') % (size, json.dumps(query))
    d = post_json("https://api.cooperhewitt.org/", {"query": gql})
    if d.get("errors") and not d.get("data"):
        raise ValueError("cooperhewitt: %s" % d["errors"][0].get("message"))
    out = []
    for o in (d.get("data") or {}).get("object") or []:
        media = [m for m in (o.get("multimedia") or []) if m and m.get("type", "image") == "image"]
        if not media:
            continue
        cc0 = [m for m in media if m.get("cc0") is True]
        m = (cc0 or media)[0]
        img = (m.get("large") or {}).get("url") or (m.get("original") or {}).get("url") or \
            (m.get("preview") or {}).get("url")
        ids = {i.get("type"): i.get("value") for i in (o.get("identifier") or []) if isinstance(i, dict)}
        acc = ids.get("accession number")
        agents = []
        for a in o.get("agent") or []:
            nm = (((a or {}).get("name") or [{}])[0] or {}).get("value")
            if nm and nm not in agents:
                agents.append(nm)
        date = ((o.get("date") or [{}])[0] or {}).get("value") if isinstance(o.get("date"), list) else ""
        out.append({"image_url": img,
                    # Cooper Hewitt's own object pages now redirect to si.edu; the SI record id is chndm_<accession>
                    "url": ("https://www.si.edu/object/chndm_%s" % re.sub(r"[^a-z0-9-]+", "_", acc.lower()))
                    if acc else "https://www.cooperhewitt.org/",
                    "title": (o.get("summary") or {}).get("title"), "creator": ", ".join(a for a in agents[:2] if a)
                    or "unknown",
                    "licence": "CC0 (Cooper Hewitt Open Access)" if cc0 else "look only (Cooper Hewitt, rights reserved)",
                    "licence_url": "https://creativecommons.org/publicdomain/zero/1.0/" if cc0 else "",
                    "date": date or "", "detail": "accession %s" % acc if acc else o.get("id")})
    return out


VAM_TERMS = "https://www.vam.ac.uk/info/va-websites-terms-conditions"


def src_vam(query, limit, level):
    """V&A images are (c) V&A (or a third party) and licensed for non-commercial use only: look-only refs."""
    d = get_json("https://api.vam.ac.uk/v2/objects/search?" + urllib.parse.urlencode(
        {"q": query, "images_exist": 1, "page_size": min(45, limit * 2)}))
    out = []
    for r in d.get("records", []):
        base = (r.get("_images") or {}).get("_iiif_image_base_url")
        if not base:
            continue
        holder = "Victoria and Albert Museum, London"
        try:  # per-record rights: the object record names the copyright holder of each image
            o = get_json("https://api.vam.ac.uk/v2/object/%s" % r["systemNumber"])
            metas = ((o.get("meta") or {}).get("images") or {}).get("_images_meta") or []
            prim = [m for m in metas if m.get("assetRef") == r.get("_primaryImageId")] or metas
            if prim and prim[0].get("copyright"):
                holder = prim[0]["copyright"].lstrip("\u00a9 ").strip()
            time.sleep(0.25)
        except Exception:
            pass
        maker = (r.get("_primaryMaker") or {}).get("name") or "unknown"
        out.append({"image_url": base.rstrip("/") + "/full/!1200,1200/0/default.jpg",
                    "url": "https://collections.vam.ac.uk/item/%s/" % r.get("systemNumber"),
                    "title": r.get("_primaryTitle") or r.get("objectType"), "creator": maker,
                    "licence": "look only (V&A non-commercial terms; \u00a9 %s)" % holder,
                    "licence_url": VAM_TERMS, "date": r.get("_primaryDate") or "", "detail": r.get("objectType")})
        if len(out) >= limit * 2:
            break
    return out


def _txt(v):
    """Rijksmuseum DC values: str | {"@value"} | {"title"} | list of those; prefer English."""
    if isinstance(v, list):
        en = [x for x in v if isinstance(x, dict) and x.get("@language") == "en"]
        return _txt((en or v)[0]) if v else ""
    if isinstance(v, dict):
        return _txt(v.get("@value") or v.get("title") or "")
    return str(v or "")


def rijks_licence(rights):
    r = (rights or "").lower()
    if "publicdomain/zero" in r:
        return "CC0 1.0 (Rijksmuseum)"
    if "publicdomain/mark" in r:
        return "Public Domain Mark 1.0 (Rijksmuseum)"
    m = re.search(r"creativecommons\.org/licenses/([a-z-]+)/", r)
    if m:
        return "CC %s (Rijksmuseum)" % m.group(1).upper()
    return "look only (Rijksmuseum, %s)" % ("in copyright" if "inc" in r else "rights unclear")


def src_rijks(query, limit, level):
    """Linked-data search returns ids only; each object's Dublin Core profile carries image, creator and rights."""
    ids = []
    for field in ("title", "description"):
        try:
            d = get_json("https://data.rijksmuseum.nl/search/collection?" + urllib.parse.urlencode(
                {field: query, "imageAvailable": "true"}), headers={"Accept": "application/ld+json"})
        except urllib.error.HTTPError:
            continue
        for it in d.get("orderedItems", []):
            if it.get("id") and it["id"] not in ids:
                ids.append(it["id"])
        if len(ids) >= limit * 4:
            break
    out, kept = [], 0
    for oid in ids[: limit * 5]:
        try:
            o = get_json("https://data.rijksmuseum.nl/%s?_profile=dc" % oid.rsplit("/", 1)[-1],
                         headers={"Accept": "application/ld+json"})
        except Exception:
            continue
        time.sleep(0.25)
        rel = o.get("relation")
        rel = [x for x in (rel if isinstance(rel, list) else [rel]) if isinstance(x, dict)]
        img = next((x.get("@id") for x in rel if "iiif" in (x.get("@id") or "")), None)
        if not img:
            continue
        rights = o.get("rights")
        rights = (rights[0] if isinstance(rights, list) and rights else rights) or {}
        rights = rights.get("@id", "") if isinstance(rights, dict) else str(rights)
        lic = rijks_licence(rights)
        ident = _txt(o.get("identifier"))
        out.append({"image_url": img.replace("/full/max/", "/full/1200,/"),
                    "url": "https://www.rijksmuseum.nl/en/collection/%s" % ident if ident else oid,
                    "title": _txt(o.get("title")), "creator": _txt(o.get("creator")) or "unknown",
                    "licence": lic, "licence_url": rights if rights.startswith("http") else "",
                    "date": _txt(o.get("date")), "detail": ident or "rijksmuseum"})
        kept += allowed(lic, level)
        if kept >= limit:
            break
    return out


WELLCOME_LIC = {"cc0": "cc-0,pdm", "by": "cc-0,pdm,cc-by"}


def src_wellcome(query, limit, level):
    params = {"query": query, "pageSize": min(100, max(limit * 3, 10)), "include": "source.contributors"}
    if level in WELLCOME_LIC:
        params["locations.license"] = WELLCOME_LIC[level]
    d = get_json("https://api.wellcomecollection.org/catalogue/v2/images?" + urllib.parse.urlencode(params))
    out = []
    for r in d.get("results", []):
        loc = next((x for x in (r.get("locations") or []) if "info.json" in (x.get("url") or "")),
                   (r.get("locations") or [r.get("thumbnail") or {}])[0])
        info = (loc or {}).get("url") or ""
        if not info.endswith("/info.json"):
            continue
        lic = (loc or {}).get("license") or {}
        src = r.get("source") or {}
        people = [((c.get("agent") or {}).get("label")) for c in (src.get("contributors") or [])]
        label = lic.get("label") or lic.get("id") or ""
        if lic.get("id") == "pdm" and "public domain" not in label.lower():
            label = "Public Domain Mark (%s)" % label
        elif lic.get("id") == "cc-0" and "cc0" not in label.lower():
            label = "CC0 (%s)" % label
        out.append({"image_url": info[: -len("info.json")] + "full/!1200,1200/0/default.jpg",
                    "url": "https://wellcomecollection.org/works/%s/images?id=%s" % (src.get("id"), r.get("id")),
                    "title": src.get("title"), "creator": ", ".join(p for p in people[:2] if p) or
                    (loc or {}).get("credit") or "unknown",
                    "licence": label or "unknown", "licence_url": lic.get("url") or "", "date": "",
                    "detail": lic.get("id") or "wellcome", "attribution": (loc or {}).get("credit")})
    return out


LOC_RIGHTS_URL = "https://www.loc.gov/rr/print/195_copr.html"


def loc_free(advisory):
    a = (advisory or "").lower()
    return a.startswith("no known restrictions") or "no known restriction" in a or "public domain" in a


def _loc_best_image(urls):
    best, area = None, -1
    for u in urls or []:
        base, _, frag = u.partition("#")
        if not re.search(r"\.(jpe?g|png)$", base, re.I):
            continue
        hw = dict(kv.split("=", 1) for kv in frag.split("&") if "=" in kv)
        try:
            a = int(hw.get("h", 0)) * int(hw.get("w", 0))
        except ValueError:
            a = 0
        if a > area:
            best, area = base, a
    return best


def src_loc(query, limit, level):
    """Prints & photographs; rights vary per item, so only 'no known restrictions' / public domain survive."""
    d = get_json("https://www.loc.gov/photos/?" + urllib.parse.urlencode(
        {"q": query, "fo": "json", "c": min(100, max(limit * 5, 20)), "fa": "online-format:image"}), timeout=75)
    out = []
    for r in d.get("results", []):
        if "/item/" not in (r.get("url") or "") or r.get("access_restricted"):
            continue
        adv = (r.get("item") or {}).get("rights_advisory") if isinstance(r.get("item"), dict) else None
        adv = " ".join(adv) if isinstance(adv, list) else (adv or "")
        if not loc_free(adv):
            continue  # In copyright / "publication may be restricted" / unknown: never kept, even with --licence any
        img = _loc_best_image(r.get("image_url"))
        if not img:
            continue
        who = r.get("contributor")
        who = who[0] if isinstance(who, list) and who else who
        out.append({"image_url": img, "url": r["url"], "title": r.get("title"),
                    "creator": (who or "unknown").title() if isinstance(who, str) else "unknown",
                    "licence": "No known restrictions / public domain (LoC rights advisory: %s)" % adv.strip()[:90],
                    "licence_url": LOC_RIGHTS_URL, "date": r.get("date") or "", "detail": "prints-photos"})
    return out


def src_itunes(query, limit, level):
    d = get_json("https://itunes.apple.com/search?term=%s&entity=software&country=us&limit=3" % q(query))
    out = []
    for app in d.get("results", [])[:1]:  # one app: its full screenshot set is the useful unit
        shots = (app.get("screenshotUrls") or []) + (app.get("ipadScreenshotUrls") or [])[:2]
        for s in shots[: max(limit, 1)]:
            big = re.sub(r"/\d+x\d+bb\.(jpg|png|webp)$", "/780x0w.jpg", s)
            out.append({"image_url": big, "url": app.get("trackViewUrl"), "title": app.get("trackName"),
                        "creator": app.get("sellerName") or app.get("artistName"),
                        "licence": "inspiration only (App Store screenshot, developer copyright)",
                        "licence_url": "", "date": (app.get("currentVersionReleaseDate") or "")[:10],
                        "detail": "appstore"})
    return out


def src_polyhaven(query, limit, level):
    words = [w for w in re.split(r"\W+", query.lower()) if w]
    d = get_json("https://api.polyhaven.com/assets")
    scored = []
    for aid, a in d.items():
        hay = set(re.split(r"[\W_]+", " ".join([aid, a.get("name", "")] + a.get("tags", []) + a.get("categories", [])).lower()))
        s = sum(1 for w in words if w in hay)  # whole words: "chrome" must not match "monochrome"
        if s:
            scored.append((s, a.get("download_count", 0), aid, a))
    scored.sort(key=lambda t: (-t[0], -t[1]))
    out = []
    for _s, _dl, aid, a in scored[:limit]:
        out.append({"image_url": "https://cdn.polyhaven.com/asset_img/thumbs/%s.png?width=800&height=800" % aid,
                    "url": "https://polyhaven.com/a/%s" % aid, "title": a.get("name"),
                    "creator": ", ".join((a.get("authors") or {}).keys()) or "Poly Haven", "licence": "CC0",
                    "licence_url": "https://polyhaven.com/license", "date": "",
                    "detail": {0: "hdri", 1: "texture", 2: "model"}.get(a.get("type"), "asset")})
    return out


FUNCS = {"openverse": src_openverse, "commons": src_commons, "met": src_met, "aic": src_aic, "cma": src_cma,
         "smithsonian": src_smithsonian, "cooperhewitt": src_cooperhewitt, "vam": src_vam, "rijks": src_rijks,
         "wellcome": src_wellcome, "loc": src_loc, "itunes": src_itunes, "polyhaven": src_polyhaven}
FAMILY = {"openverse": "openverse", "commons": "wikimedia-commons", "met": "met", "aic": "aic", "cma": "cma",
          "smithsonian": "smithsonian", "cooperhewitt": "cooper-hewitt", "vam": "v-and-a", "rijks": "rijksmuseum",
          "wellcome": "wellcome-collection", "loc": "library-of-congress", "itunes": "app-store",
          "polyhaven": "polyhaven"}


# ---------------------------------------------------------------------------------------------- saving
def slug(s, n=28):
    return re.sub(r"[^a-z0-9]+", "-", (s or "ref").lower()).strip("-")[:n].rstrip("-") or "ref"


def load_refs(out):
    p = os.path.join(out, "refs.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            t = fh.read().strip()
            return json.loads(t) if t else []
    return []


def save_refs(out, items):
    p = os.path.join(out, "refs.json")
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(items, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(p + ".tmp", p)


def next_number(out):
    nums = [int(m.group(1)) for f in os.listdir(out) for m in [re.match(r"(\d+)_", f)] if m]
    return max(nums, default=0) + 1


def to_jpeg(data):
    """Normalise to JPEG (max 1600 px) when PIL is present; else keep raw bytes."""
    kind = safeio.image_kind(data)
    if kind in (None, "svg"):  # an HTML error page, a script or an SVG (can carry script): never saved as a ref
        raise ValueError("not a raster image (magic bytes)")
    try:
        from PIL import Image
    except ImportError:
        return data, "." + kind
    im = Image.open(io.BytesIO(data))
    im.load()
    if im.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        im = im.convert("RGBA")
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    im.thumbnail((1600, 1600))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return buf.getvalue(), ".jpg"


def contact_sheet(paths, labels, dest, title):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("contact sheet skipped: Pillow not installed")
        return None
    if not paths:
        return None
    cols, cw, ch = 4, 300, 340
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * ch + 30), (244, 241, 234))
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), title[:120], fill=(20, 20, 20))
    for i, (p, lab) in enumerate(zip(paths, labels)):
        try:
            im = Image.open(p).convert("RGB")
        except Exception:
            continue
        im.thumbnail((cw - 12, ch - 52))
        x, y = (i % cols) * cw + 6, (i // cols) * ch + 36
        sheet.paste(im, (x, y))
        d.text((x, y + ch - 48), lab[:44], fill=(30, 30, 30))
    sheet.save(dest, quality=88)
    return dest


def run(args):
    srcs = SOURCES if args.source == "all" else [s.strip() for s in args.source.split(",") if s.strip()]
    bad = [s for s in srcs if s not in FUNCS]
    if bad:
        sys.exit("unknown source(s): %s (choose from %s)" % (bad, ", ".join(SOURCES)))
    os.makedirs(args.out, exist_ok=True)
    refs = load_refs(args.out)
    have = {r.get("image_url") for r in refs} | {r.get("url") for r in refs if r.get("source", "").startswith("polyhaven")}
    n = next_number(args.out)
    new_paths, labels, report = [], [], []
    for s in srcs:
        if s in LOOK_ONLY and args.licence != "any":
            print("%s: skipped (%s; use --licence any)" % (s, LOOK_ONLY[s]))
            report.append((s, "skipped", 0))
            continue
        try:
            cands = FUNCS[s](args.query, args.limit, args.licence)
        except RateLimited as e:
            hint = " (set SI_API_KEY for a real key)" if s == "smithsonian" else ""
            print("%s: rate-limited, skipped: %s%s" % (s, e, hint))
            report.append((s, "rate-limited", 0))
            continue
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError) as e:
            print("%s: BLOCKED/FAILED (%s)" % (s, str(e)[:160]))
            report.append((s, "failed", 0))
            continue
        kept = 0
        for c in cands:
            if kept >= args.limit:
                break
            if not c.get("image_url") or c["image_url"] in have or not allowed(c.get("licence"), args.licence):
                continue
            try:
                raw = get_bytes(c["image_url"], referer=c.get("url"))
                data, ext = to_jpeg(raw)
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    print("  %s image host rate-limited (429): stopping this source" % s)
                    break
                print("  skip %s: %s" % (c["image_url"][:80], str(e)[:80]))
                continue
            except Exception as e:  # one bad file shouldn't stop the hunt
                print("  skip %s: %s" % (c["image_url"][:80], str(e)[:80]))
                continue
            fname = "%02d_%s_%s%s" % (n, s, slug(c.get("title")), ext)
            with open(os.path.join(args.out, fname), "wb") as fh:
                fh.write(data)
            entry = {"file": fname, "url": c.get("url") or c["image_url"], "image_url": c["image_url"],
                     "creator": c.get("creator") or "unknown", "source": "%s:%s" % (FAMILY[s], c.get("detail") or s),
                     "group": "", "score": None, "lesson": "", "licence": c.get("licence") or "unknown",
                     "licence_url": c.get("licence_url") or "", "title": c.get("title") or "",
                     "date": c.get("date") or "", "query": args.query, "kind": "real",
                     "retrieved": time.strftime("%Y-%m-%d")}
            if c.get("attribution"):
                entry["attribution"] = c["attribution"][:300]
            refs.append(entry)
            have.add(c["image_url"])
            new_paths.append(os.path.join(args.out, fname))
            labels.append("%02d %s | %s" % (n, s, lic_class(entry["licence"])))
            print("  + %s  %s  [%s]" % (fname, (c.get("creator") or "")[:30], entry["licence"][:40]))
            n += 1
            kept += 1
            time.sleep(0.3)  # be polite to free APIs
        report.append((s, "ok", kept))
        print("%s: %d kept (of %d candidates)" % (s, kept, len(cands)))
        save_refs(args.out, refs)  # after each source, so a crash keeps what we have
    sheet = None
    if new_paths and not args.no_sheet:
        dest = args.sheet or os.path.join(os.path.dirname(os.path.abspath(args.out)),
                                          "ref_search_%s.jpg" % slug(args.query))
        sheet = contact_sheet(new_paths, labels, dest, "ref_search: %s (%d new)" % (args.query, len(new_paths)))
    print("summary: " + "; ".join("%s=%s:%d" % r for r in report))
    print("refs.json: %s (%d total, %d new). Fill group + lesson + score for each before it counts."
          % (os.path.join(args.out, "refs.json"), len(refs), len(new_paths)))
    if sheet:
        print("contact sheet: %s (view it before scoring)" % sheet)
    return 0 if new_paths else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", "-q")
    ap.add_argument("--source", default="openverse,commons,met,aic,cma",
                    help="comma list or 'all' (%s)" % ", ".join(SOURCES))
    ap.add_argument("--limit", type=int, default=6, help="max new refs per source")
    ap.add_argument("--licence", "--license", choices=["cc0", "by", "any"], default="any")
    ap.add_argument("--out", default="refs")
    ap.add_argument("--sheet", help="contact sheet path (default: next to the refs folder)")
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list:
        print(__doc__.split("Sources", 1)[1].split("--licence cc0")[0])
        return 0
    if not a.query:
        ap.error("--query is required")
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
