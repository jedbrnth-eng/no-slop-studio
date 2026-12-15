"""Offline tests for inspo's registry, per-site item filters, feed/API parsers, quality filters and the CLI commands
that need no network (sites, links, import from a folder / urls.txt, doctor classification)."""
import argparse
import io
import json
import os
import sys

import pytest
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(HERE, "fixtures", "inspo")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import inspo  # noqa: E402
import inspo_quality as quality  # noqa: E402
import inspo_sources as sources  # noqa: E402


def fx(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def art(seed=0, size=(800, 600)):
    """A busy test image (passes the blank check); different seeds give different dhashes."""
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    for i in range(0, size[0], 9 + seed * 3):
        d.line([(i, 0), (size[0] - i * (seed + 1) % size[0], size[1])], fill=(30 * seed % 255, 20, 90), width=3)
    d.rectangle([seed * 40, seed * 30, seed * 40 + 200, seed * 30 + 150], fill=(200, 40 * seed % 255, 30))
    return im


# ---------------------------------------------------------------- registry

def test_registry_is_complete_and_consistent():
    reg = sources.load_registry()
    assert set(reg["disciplines"]) == {"ui", "brand", "packaging", "type", "motion", "3d", "poster", "photo"}
    for name, s in reg["sites"].items():
        for k in ("name", "disciplines", "route", "search", "status", "checked", "needs_login"):
            assert k in s, (name, k)
        assert s["route"] in ("browser", "feed", "api", "pinterest", "links"), name
        assert set(s["disciplines"]) <= set(reg["disciplines"]), name
        if s["route"] != "links":
            assert s.get("item") and s.get("host"), name
            __import__("re").compile(s["item"])
            for pat, _ in s.get("upscale", []):
                __import__("re").compile(pat)
        assert len(s["checked"]) == 10 and s["checked"].startswith("20"), name
    for d in reg["disciplines"]:  # every discipline has at least one pullable site
        assert inspo.sites_for(d), d


def test_search_urls_fill_query_forms():
    assert inspo.search_url("dribbble", "Garage Brand") == "https://dribbble.com/search/garage-brand"
    assert inspo.search_url("dieline", "coffee packaging").startswith(
        "https://thedieline.com/?s=coffee+packaging&feed=rss2")
    assert inspo.search_url("refero", "fintech dashboard") == "https://refero.design/search?q=fintech%20dashboard"


def test_discipline_picks_only_pullable_sites():
    ui = inspo.sites_for("ui")
    assert "refero" in ui and "minimalgallery" in ui and "mobbin" not in ui and "landbook" not in ui
    assert set(inspo.sites_for("packaging")) >= {"dieline", "packagingoftheworld"}
    assert inspo.sites_for("3d") and "sketchfab" in inspo.sites_for("3d")
    assert inspo.sites_for(None) == inspo.DEFAULT_SITES.split(",")


# ---------------------------------------------------------------- per-site item filters on browser tiles

@pytest.mark.parametrize("site", sorted(json.loads(fx("browser_found.json")).keys() - {"_about"}))
def test_browser_tiles_keep_only_results(site):
    case = json.loads(fx("browser_found.json"))[site]
    got = inspo.pick(site, case["found"], 10)
    assert [g["href"] for g in got] == case["want"]
    if case.get("src_has"):
        assert case["src_has"] in got[0]["src"], got[0]["src"]
        assert got[0]["fallbacks"]  # the original thumbnail stays as a fallback
    if "maker" in case:
        assert got[0]["maker"] == case["maker"]


def test_valid_link_new_sites():
    ok = [("savee", "https://savee.com/i/NEMvCgZ/"), ("refero", "https://refero.design/pages/8e77b307-43e9-402d-8864-c22abcfc10d2"),
          ("packagingoftheworld", "https://packagingoftheworld.com/2023/06/epure-coffee-packaging.html"),
          ("brandnew", "https://www.underconsideration.com/brandnew/archives/new_logo_for_x.php"),
          ("artstation", "https://www.artstation.com/artwork/xNGkkY"),
          ("designspiration", "https://www.designspiration.com/save/843511979/"),
          ("dieline", "https://thedieline.com/grand-theft-packaging/"),
          ("bpando", "https://bpando.org/2026/12/02/roots-before-rockets-lot61/"),
          ("minimalgallery", "https://minimal.gallery/chus-retro-os-portfolio/"),
          ("sketchfab", "https://sketchfab.com/3d-models/coffee-bag-62e5f2ddf6f1437db4da89791a3200eb"),
          ("pinterest", "https://www.pinterest.com/pin/e1_AfqPShzsafwMC3zEh8VCdutn84cI39v-eNA_DVedfCihH2C8Tqj_/")]
    bad = [("savee", "https://savee.com/login/"), ("refero", "https://refero.design/websites/106"),
           ("packagingoftheworld", "https://packagingoftheworld.com/category/beverages/coffee"),
           ("brandnew", "https://brandnewshop.underconsideration.com/"), ("artstation", "https://www.artstation.com/ronan"),
           ("dieline", "https://thedieline.com/category/food-packaging/"), ("dieline", "https://thedieline.com/wp-login.php"),
           ("designspiration", "https://www.designspiration.com/search/saves/?q=x"),
           ("mobbin", "https://mobbin.com/apps/x"), ("pinterest", "https://www.pinterest.com/pin/abc/")]
    for s, h in ok:
        assert inspo.valid_link(s, h), (s, h)
    for s, h in bad:
        assert not inspo.valid_link(s, h), (s, h)


# ---------------------------------------------------------------- feeds and APIs

def test_wordpress_search_feed_parse_takes_largest_srcset():
    got = sources.parse_feed(fx("dieline_search.rss"), "dieline")
    assert len(got) == 3
    g = got[0]
    assert g["href"] == "https://thedieline.com/grand-theft-auto-vi-fake-brands-real-packaging/"
    assert g["alt"] == "Grand Theft Packaging" and g["w"] == 1920
    assert g["extra"]["posted_by"] == "Andrew Gibbs"  # the editor who posted it, not the maker
    mg = sources.parse_feed(fx("minimal_search.rss"), "minimalgallery")
    assert mg and mg[0]["w"] == 2560 and mg[0]["src"].endswith("-scaled.png")


def test_route_feed_fills_maker_from_title_and_filters():
    feed = """<?xml version="1.0"?><rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>
    <item><title>Mecca Coffee by Christopher Doyle &amp; Co.</title><link>https://bpando.org/2026/01/02/mecca-coffee/</link>
    <dc:creator>Richard Baird</dc:creator><description><![CDATA[<img src="https://bpando.org/wp-content/uploads/mecca-600x400.jpg" width="600" height="400">]]></description></item>
    <item><title>Promo: get pro</title><link>https://bpando.org/shop/</link><description><![CDATA[<img src="https://bpando.org/x.jpg">]]></description></item>
    </channel></rss>"""

    class H(inspo.Http):
        def get(self, url, referer="", auth=False, accept=""):
            return 200, feed.encode(), "application/rss+xml"

    items, st, note, page = inspo.route_feed("bpando", "coffee", H(1), 10)
    assert len(items) == 1 and items[0]["maker"] == "Christopher Doyle & Co."
    assert items[0]["src"] == "https://bpando.org/wp-content/uploads/mecca.jpg"  # -600x400 size suffix removed
    assert items[0]["extra"]["posted_by"] == "Richard Baird"

    class Down(inspo.Http):
        def get(self, url, referer="", auth=False, accept=""):
            return 503, b"<html>temporarily unavailable</html>", "text/html"

    items, st, note, _ = inspo.route_feed("bpando", "coffee", Down(1), 10)
    assert items == [] and "503" in note


def test_sketchfab_api_parse():
    got = sources.parse_sketchfab(fx("sketchfab_search.json"))
    assert got and all(g["href"].startswith("https://sketchfab.com/3d-models/") for g in got)
    assert got[0]["maker"] and got[0]["w"] <= 1280 and got[0]["extra"]["site_licence"]
    assert all(inspo.valid_link("sketchfab", g["href"]) for g in got)


# ---------------------------------------------------------------- quality

def test_dhash_dedupes_resized_and_reencoded_copies():
    a = art(1)
    b = a.resize((400, 300))
    buf = io.BytesIO()
    a.save(buf, "JPEG", quality=40)
    c = Image.open(io.BytesIO(buf.getvalue()))
    ha, hb, hc, hd = quality.dhash(a), quality.dhash(b), quality.dhash(c), quality.dhash(art(4))
    assert quality.hamming(ha, hb) <= quality.DHASH_SAME and quality.hamming(ha, hc) <= quality.DHASH_SAME
    assert quality.hamming(ha, hd) > quality.DHASH_SAME
    assert quality.is_dupe(hb, [hd, ha]) and not quality.is_dupe(hd, [ha])


def test_reject_reasons():
    assert quality.reject_reason(art(1, (300, 200)), [])[0].startswith("too small")
    assert quality.reject_reason(art(1, (2000, 300)), [])[0].startswith("banner shape")
    assert quality.reject_reason(Image.new("RGB", (800, 800), "#eee"), [])[0].startswith("blank")
    why, h = quality.reject_reason(art(2), [])
    assert why == "" and len(h) == 16
    assert quality.reject_reason(art(2), [h])[0].startswith("duplicate")


def test_junk_tiles_and_maker_parsing():
    for src, alt in [("https://cdn.land-book.com/assets/campaigns/framer/ad.webp", ""),
                     ("https://pageflows.com/static/website/images/monzo-logo.png", "brand logo icon."),
                     ("https://cdn.lapa.ninja/assets/banner/webflow-lapa.png", "Webflow"),
                     ("https://x/y.jpg", "Sponsored"), ("https://m.savee-cdn.com/img/default-avatar-1.jpg", "")]:
        assert quality.junk(src, alt), src
    assert not quality.junk("https://cdn.dribbble.com/userupload/1/file/original.png", "Coffee brand")
    assert quality.maker_from_title("Felt Coffee by Studio fnt") == "Studio fnt"
    assert quality.maker_from_title("TAI SOON BAR designed by Taste Space, Bangkok, Thailand") == "Taste Space"
    assert quality.maker_from_title("Brand New: New Logo for X by Pentagram | Brand New") == "Pentagram"
    assert quality.maker_from_title("Coffee packaging ideas") == ""
    assert inspo.clean_maker("Bassottino Roasters", "Bassottino Roasters") == ""  # the title, not a maker
    assert inspo.clean_maker("1.2k", "x") == "" and inspo.clean_maker("Ronan Mahon", "Bell Coffee") == "Ronan Mahon"


# ---------------------------------------------------------------- CLI without network

def test_sites_and_links_commands(capsys):
    assert inspo.main(["sites", "--discipline", "packaging"]) == 0
    out = capsys.readouterr().out
    assert "dieline" in out and "feed" in out and "refero" not in out
    assert inspo.main(["links", "--query", "coffee bag", "--discipline", "packaging"]) == 0
    out = capsys.readouterr().out
    assert "https://thedieline.com/?s=coffee+bag" in out and "worldbranddesign" in out


def test_doctor_classifies():
    assert inspo.classify(3, 200, "") == "works"
    assert inspo.classify(0, 403, "blocked (http 403, no result items)") == "blocked"
    assert inspo.classify(0, 200, "login wall or bot check ('Log in')") == "login"
    assert inspo.classify(0, None, "robots.txt disallows this search URL") == "robots"
    assert inspo.classify(0, 200, "rate limited (429), stopped") == "rate-limited"
    assert inspo.classify(0, 200, "no images") == "empty"


def test_pull_refuses_links_only_sites(capsys, tmp_path):
    assert inspo.main(["pull", "--query", "x", "--site", "mobbin", "--out", str(tmp_path)]) == 2
    assert "not pullable: mobbin" in capsys.readouterr().err


def test_import_folder_dedupes_and_floors_size(tmp_path):
    src = tmp_path / "saved"
    src.mkdir()
    art(1).save(src / "a.png")
    art(1).resize((640, 480)).save(src / "a_copy.jpg")
    art(3).save(src / "b.webp")
    art(2, (200, 150)).save(src / "tiny.png")
    (src / "notes.txt").write_text("skip me")
    out = tmp_path / "refs"
    out.mkdir()
    (out / "refs.json").write_text(json.dumps([{"file": "07_x.jpg", "kind": "real"}]))
    rc = inspo.main(["import", str(src), "--out", str(out), "--site", "savee", "--maker", "Studio X", "--no-input"])
    assert rc == 0
    refs = json.loads((out / "refs.json").read_text())
    new = refs[1:]
    assert [r["file"][:3] for r in new] == ["08_", "09_"]  # numbering continues after existing refs
    assert all(r["kind"] == "look-only" and r["licence"].startswith("look-only") for r in new)
    assert all(r["source"] == "import:savee" and r["creator"] == "Studio X" and r["dhash"] for r in new)
    assert all((out / r["file"]).exists() for r in new)
    # running it again adds nothing: every image is a dhash duplicate of what is already there
    assert inspo.main(["import", str(src), "--out", str(out), "--no-input"]) == 1


def test_import_urls_file_reads_pins_via_widget(tmp_path, monkeypatch):
    buf = io.BytesIO()
    art(5).save(buf, "JPEG")
    pin_info = fx("pinterest_pin_info.json").encode()

    def fake_get(self, url, referer="", auth=False, accept=""):
        if "pins/info" in url:
            return 200, pin_info, "application/json"
        if url.startswith("https://i.pinimg.com/originals/") or url.startswith("https://img.example/"):
            return 200, buf.getvalue(), "image/jpeg"
        if url.startswith("https://page.example/"):
            return 200, b"<html>not an image</html>", "text/html"
        return 404, b"", ""

    monkeypatch.setattr(inspo.Http, "get", fake_get)
    urls = tmp_path / "urls.txt"
    urls.write_text("# my saves\nhttps://www.pinterest.com/pin/368380444544234480/\n"
                    "https://img.example/poster.jpg | Ines Cox | https://inescox.com/work/1\n"
                    "https://page.example/case-study maker=Some_Studio\n\n")
    out = tmp_path / "refs"
    assert inspo.main(["import", str(urls), "--out", str(out), "--no-input"]) == 0
    refs = json.loads((out / "refs.json").read_text())
    assert len(refs) == 1  # the pin and the image are the same picture (dhash): only one kept
    r = refs[0]
    assert r["url"] == "https://www.pinterest.com/pin/368380444544234480/" and r["creator"] == "Julia Schimautz"
    assert r["source"] == "import:pinterest" and r["file"].startswith("01_pinterest_")
    assert r["source_link"].startswith("https://www.behance.net/gallery/140523787")
    assert inspo.parse_url_line("https://a/b.jpg | Ines Cox | https://inescox.com") == {
        "url": "https://a/b.jpg", "maker": "Ines Cox", "page": "https://inescox.com"}
    assert inspo.parse_url_line("https://a/b.jpg maker=Ines_Cox page=https://x")["maker"] == "Ines Cox"
    assert inspo.parse_url_line("# comment") is None


def test_entry_carries_provenance_fields():
    f = {"src": "https://i.pinimg.com/originals/a.jpg", "href": "https://www.pinterest.com/pin/1/", "alt": "Riso",
         "maker": "Julia Schimautz", "dhash": "00ff00ff00ff00ff",
         "extra": {"source_link": "https://www.behance.net/gallery/1", "pinner": "Sam", "board": "boardowner1/riso", "x": 1}}
    e = inspo.entry("pinterest", f, "01_pinterest_riso.jpg", "riso", "https://www.pinterest.com/boardowner1/riso/", "pinterest")
    assert e["creator"] == "Julia Schimautz" and e["pinner"] == "Sam" and e["source_link"].endswith("/gallery/1")
    assert e["kind"] == "look-only" and e["source"] == "pinterest:pinterest" and e["dhash"] == "00ff00ff00ff00ff"
    assert "x" not in e
