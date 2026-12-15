"""Offline tests for competitors.py: search-result parsing and filtering, the measurement maths, TEARDOWN.md, and a
real headless teardown of a local HTML page (skipped when Chromium is not installed)."""
import base64
import json
import os
import sys

import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import competitors as comp  # noqa: E402


def _ck(url):
    return "https://www.bing.com/ck/a?!&amp;&amp;p=abc&amp;u=a1%s&amp;ntb=1" % base64.urlsafe_b64encode(
        url.encode()).decode().rstrip("=")


BING = """<ol id="b_results">
<li class="b_algo" data-id=""><div class="b_tpcn"></div><h2 class=""><a href="%s" h="ID=1">Nana Coffee <strong>Roasters</strong></a></h2>
<div class="b_caption"><p class="b_lineclamp2">Specialty coffee roaster in Bangkok since 2016.</p></div></li>
<li class="b_algo"><h2><a href="%s">Thai food - Yelp</a></h2><p>Best Thai in Phoenix</p></li>
<li class="b_algo"><h2><a href="https://www.instagram.com/nanacoffeeroasters/">Nana (@nanacoffeeroasters)</a></h2>
<p>35K Followers, 22 Following, 1,459 Posts</p></li>
</ol>""" % (_ck("https://www.nanacoffeeroasters.com/"), _ck("https://www.yelp.com/search?cflt=thai"))


def test_decode_bing_and_parse():
    assert comp.decode_bing(_ck("https://example.com/a?b=1")) == "https://example.com/a?b=1"
    assert comp.decode_bing("https://plain.example/") == "https://plain.example/"
    rows = comp.parse_bing(BING)
    assert [r["url"] for r in rows] == ["https://www.nanacoffeeroasters.com/", "https://www.yelp.com/search?cflt=thai",
                                       "https://www.instagram.com/nanacoffeeroasters/"]
    assert rows[0]["title"] == "Nana Coffee Roasters" and "since 2016" in rows[0]["snippet"]


def test_split_results_brands_lists_noise():
    rows = [{"url": "https://beanscoffeeroaster.com/", "title": "BEANS Coffee Roaster"},
            {"url": "https://www.driproast.com/best-coffee-in-bangkok/", "title": "Best Coffee in Bangkok"},
            {"url": "https://smilingcoffeesnob.com/travel/specialty-coffee/", "title": "Specialty Coffee in Bangkok"},
            {"url": "https://www.tripadvisor.com/x", "title": "Cafes"},
            {"url": "https://www.facebook.com/groups/1", "title": "Thai roasters"}]
    brands, lists = comp.split_results(rows)
    assert [comp.domain(r["url"]) for r in brands] == ["beanscoffeeroaster.com"]
    assert len(lists) == 2


def test_clean_url_and_instagram_handle():
    assert comp.clean_url("https://beans.com/?srsltid=AY6E&utm_source=x&id=3") == "https://beans.com/?id=3"
    assert comp.instagram_handle("https://www.instagram.com/NanaCoffeeRoasters/?hl=en") == "nanacoffeeroasters"
    assert comp.instagram_handle("https://www.instagram.com/reel/DTinMWHjTzL/") is None
    assert comp.instagram_handle("https://example.com/x") is None


def test_rank_channels_prefers_consistent_channels():
    entries = [{"channel": "A", "view_count": 1000, "url": "a1"}, {"channel": "A", "view_count": 2000, "url": "a2"},
               {"channel": "A", "view_count": 500, "url": "a3"}, {"channel": "B", "view_count": 5000, "url": "b1"},
               {"channel": None, "view_count": 9e9}]
    r = comp.rank_channels(entries)
    assert [x["channel"] for x in r] == ["A", "B"] and r[0]["top_video"] == "a2" and r[0]["videos"] == 3


def test_type_scale_rhythm_grid():
    sizes, ratio = comp.type_scale({"16": 3000, "20": 50, "25": 30, "48": 12, "11": 5, "8": 400})
    # 48px headline counts though it is 0.4% of the text; 11px caption at 0.1% does not; 8px is below the floor
    assert sizes == [16, 20, 25, 48] and ratio == pytest.approx(1.441, abs=0.01)
    assert comp.type_scale({"16": 10}) == ([16], None)
    rh = comp.rhythm([{"h": 900}, {"h": 600}, {"h": 600}, {"h": 300}], 900)
    assert rh["sections"] == 4 and rh["median_h"] == 600 and rh["median_h_screens"] == 0.67 and rh["cv"] == 0.35
    assert comp.rhythm([], 900) == {"sections": 0}
    g = comp.grid_fit([8, 16, 24, 20, 13])
    assert g["on_8"] == 0.6 and g["on_4"] == 0.8 and g["n"] == 5


def test_screenshot_palette_uses_palette_py(tmp_path):
    p = str(tmp_path / "s.png")
    im = Image.new("RGB", (200, 100), (245, 240, 230))
    for x in range(160, 200):
        for y in range(100):
            im.putpixel((x, y), (200, 80, 30))
    im.save(p)
    pal, seeds = comp.screenshot_palette(p)
    assert pal[0]["share"] > 0.7 and pal[0]["oklch"].startswith("oklch(")
    assert seeds and seeds[0].startswith("#")


def _rec():
    return {"url": "https://x.example/", "title": "X Roasters", "palette_screenshot": [{"hex": "#ffffff", "share": 0.6}],
            "accent_seeds": ["#c35e22"], "text_colours": [("#4b0303", 0.6)], "bg_colours": [("#ffffff", 0.6)],
            "fonts_by_text": [("Sarabun", 0.88), ("Manrope", 0.12)], "font_hosts": ["https://fonts.googleapis.com/x"],
            "type_sizes": [12, 14, 18], "type_ratio": 1.22, "weights": [("400", 0.8)], "page_screens": 5.1,
            "mobile": {"page_screens": 8.1, "words_above_fold": 24}, "rhythm": {"sections": 6, "median_h": 595,
                                                                              "median_h_screens": 0.66, "cv": 0.39},
            "spacing": {"n": 14, "on_8": 0.71, "on_4": 0.71, "common": [80]}, "max_text_width": 250, "images": 19,
            "image_share": 0.26, "words_above_fold": 35, "h1": ["Welcome"], "ctas": [{"text": "SHOP", "bg": "#fff",
                                                                                     "radius": "100px"}],
            "shots": {"hero": "/tmp/x_hero.png"}}


def test_teardown_md_has_facts_and_unfilled_markers():
    md = comp.teardown_md("thai coffee", [_rec(), {"url": "https://down.example/", "error": "timeout"},
                                          dict(_rec(), url="https://www.instagram.com/x/", login_wall=True,
                                               instagram={"followers": "35K", "posts": "1,459"})])
    assert "Sarabun 88%" in md and "fonts.googleapis.com" in md and "6, 595 px" in md and "x_hero.png" in md
    assert "What to steal (the lesson, not the pixels): <<fill>>" in md and "## The gap we take" in md
    assert "Could not load: timeout" in md and "35K followers, 1,459 posts" in md
    # studio.py status must not count it as done while markers remain
    import studio
    assert studio.FILL_RE.search(md)


def test_teardown_local_page_headless(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    page = tmp_path / "site.html"
    page.write_text("""<!doctype html><html lang="th"><head><title>Kaffee Test</title>
<meta name="description" content="Roaster in Chiang Mai"><style>
body{margin:0;font-family:Georgia,serif;color:#2a1a10;background:#f6f1e7}
section{padding:64px 32px;min-height:300px} .dark{background:#2a1a10;color:#f6f1e7}
h1{font-size:48px} p{font-size:16px;max-width:600px} a.btn{display:inline-block;background:#c35e22;color:#fff;
padding:12px 24px;border-radius:8px}
</style></head><body><section><h1>Roasted on Nimman</h1><p>%s</p><a class="btn" href="#">Shop beans</a></section>
<section class="dark"><h2>Origins</h2><p>%s</p></section><section><h2>Visit</h2><p>%s</p></section></body></html>"""
                    % (("Small batches, roasted every Tuesday. " * 4,) * 3))
    try:
        with pw.sync_playwright() as p:
            p.chromium.launch().close()
    except Exception as e:  # Chromium not installed in this environment
        pytest.skip("chromium unavailable: %s" % str(e)[:80])
    import functools
    import http.server
    import threading
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)  # teardown is http(s)-only now
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        recs = comp.teardown(["http://127.0.0.1:%d/site.html" % srv.server_address[1]], str(tmp_path / "out"),
                             names=["kaffee"])
    finally:
        srv.shutdown()
    r = recs[0]
    assert not r.get("error"), r.get("error")
    assert r["fonts_by_text"][0][0] == "Georgia" and r["h1"] == ["Roasted on Nimman"]
    assert r["rhythm"]["sections"] == 3 and r["spacing"]["on_8"] == 1.0
    assert any(c["text"] == "Shop beans" and c["bg"] == "#c35e22" for c in r["ctas"])
    assert 48 in r["type_sizes"] and os.path.exists(r["shots"]["hero"])
    assert any(p["hex"] for p in r["palette_screenshot"]) and r["lang"] == "th"
    json.dumps(recs)  # serialisable for teardown.json


def test_teardown_refuses_local_files(tmp_path):
    pytest.importorskip("playwright.sync_api")
    recs = comp.teardown(["file:///etc/passwd"], str(tmp_path / "out"), names=["x"])
    assert "non-http" in recs[0]["error"] and not os.path.exists(tmp_path / "out" / "x_hero.png")
