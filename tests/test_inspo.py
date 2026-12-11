"""Offline tests for inspo.py: selection, CDN upscaling, entries, and that public boards drop look-only refs."""
import json
import pytest
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import inspo  # noqa: E402
import make_board  # noqa: E402


def test_pick_drops_junk_dupes_and_prefers_linked():
    found = [
        {"src": "https://x/avatar/1.jpg", "w": 900, "h": 900, "alt": "", "href": "https://www.pinterest.com/pin/1/"},
        {"src": "https://i.pinimg.com/236x/aa/bb.jpg?x=1", "w": 236, "h": 400, "alt": "a",
         "href": "https://www.pinterest.com/pin/7/"},
        {"src": "https://i.pinimg.com/236x/aa/bb.jpg?x=2", "w": 236, "h": 400, "alt": "dupe",
         "href": "https://www.pinterest.com/pin/8/"},
        {"src": "https://i.pinimg.com/236x/cc/dd.jpg", "w": 236, "h": 300, "alt": "b",
         "href": "https://www.pinterest.com/pin/9/?n=1"},
        {"src": "https://i.pinimg.com/236x/ee/ff.jpg", "w": 236, "h": 300, "alt": "unlinked", "href": ""},
    ]
    got = inspo.pick("pinterest", found, 5)
    assert [g["alt"] for g in got] == ["a", "b"]  # biggest first; junk, dupes and unlinked tiles dropped
    assert got[1]["href"] == "https://www.pinterest.com/pin/9/"
    assert all("/736x/" in g["src"] for g in got)  # bigger rendition asked for; the 236x stays as fallback
    assert got[0]["fallbacks"] == ["https://i.pinimg.com/236x/aa/bb.jpg?x=1"]


def test_upscale_patterns():
    assert "resize=800x" in inspo.upscale_src("dribbble", "https://cdn.dribbble.com/u/f.jpg?crop=1&resize=420x&v=c")
    assert "w=800" in inspo.upscale_src("cosmos", "https://cdn.cosmos.so/abc?format=webp&w=400")
    assert inspo.upscale_src("behance", "https://b/x.png") == "https://b/x.png"


def test_entry_is_look_only_and_counts_as_real():
    e = inspo.entry("behance", {"src": "https://b/x.jpg", "href": "https://b/p/1", "alt": "Brand"}, "05_behance_brand.jpg",
                    "garage identity", "https://b/search")
    assert e["kind"] == "look-only" and e["licence"].startswith("look-only")
    assert e["source"].split(":")[0] == "behance" and e["url"] == "https://b/p/1"
    assert inspo.next_index([{"file": "07_x.jpg"}, {"file": "synthetic/12_y.jpg"}]) == 13


def test_blank_detects_placeholders():
    assert inspo.blank(Image.new("RGB", (300, 300), "#202020"))
    im = Image.new("RGB", (300, 300), "white")
    d = ImageDraw.Draw(im)
    for i in range(0, 300, 12):
        d.line([(i, 0), (300 - i, 300)], fill="black", width=3)
    assert not inspo.blank(im)


def test_public_board_leaves_out_look_only(tmp_path):
    refs = tmp_path / "refs"
    refs.mkdir()
    meta = []
    for i, (kind, lic) in enumerate([("real", "CC0"), ("look-only", "look-only (all rights reserved)"),
                                     ("real", "CC BY-NC 2.0"), ("synthetic", ""),
                                     ("real", "inspiration only (App Store screenshot, developer copyright)")]):
        f = f"{i + 1:02d}_t.jpg"
        Image.new("RGB", (60, 40), (40 * i, 80, 120)).save(refs / f)
        meta.append({"file": f, "kind": kind, "licence": lic, "lesson": "x", "url": "u", "group": "Steal: x"})
    (refs / "refs.json").write_text(json.dumps(meta))
    out = tmp_path / "pub"
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "make_board.py"), str(refs), "--out", str(out),
                        "--public"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "left out 3 look-only" in r.stdout and "refs=2" in r.stdout
    assert make_board.look_only({"licence": "CC BY-ND 4.0"}) and not make_board.look_only({"licence": "CC BY 4.0"})


def test_board_thai_title_uses_thai_font():
    f = make_board.font(30, "บอร์ด ดอยอินทนนท์")
    if not any(os.path.exists(p) for p in make_board.THAI_FONTS):
        pytest.skip("no Thai font installed")
    # a Thai-capable face gives distinct glyphs, not the same .notdef box for every letter
    from PIL import Image as _I, ImageDraw as _D
    def ink(ch):
        im = _I.new("L", (60, 60)); _D.Draw(im).text((5, 5), ch, fill=255, font=f); return im.tobytes()
    assert ink("ก") != ink("ม") != ink("ห")
    latin = make_board.font(30, "Board")
    assert getattr(f, "path", "") != getattr(latin, "path", "")
    assert make_board.has_thai("บอร์ด") and not make_board.has_thai("board")


def test_public_drops_inspiration_only():
    assert make_board.look_only({"licence": "inspiration only (App Store screenshot, developer copyright)"})
    assert make_board.look_only({"licence": "look only (Met, not Open Access)"})
    assert not make_board.look_only({"licence": "CC0 (Met Open Access)"})


def _img(src, href="", hrefs=(), elt="", w=400, h=300):
    return {"src": src, "w": w, "h": h, "alt": "", "href": href, "hrefs": list(hrefs), "elt": elt}


def test_valid_link_patterns():
    ok = [("dribbble", "https://dribbble.com/shots/123-Garage-Brand"),
          ("behance", "https://www.behance.net/gallery/456/Speedy-Garage"),
          ("pinterest", "https://www.pinterest.com/pin/536891047215882350/?n=1"),
          ("pinterest", "https://th.pinterest.com/pin/1/"),
          ("cosmos", "https://www.cosmos.so/e/1226747792"),
          ("arena", "https://www.are.na/block/42"),
          ("fontsinuse", "https://fontsinuse.com/uses/9/workshop-coffee")]
    bad = [("dribbble", "https://dribbble.com/shots/popular/branding"),
           ("dribbble", "https://srv.buysellads.com/ads/click/x/GTND"),
           ("dribbble", "https://dribbble.com/pro"), ("dribbble", "https://dribbble.com/salma_design"),
           ("dribbble", "https://dribbble.com/tags/garage"), ("dribbble", "https://dribbble.com/search/garage"),
           ("dribbble", "https://evil.com/shots/123"), ("dribbble", "https://dribbble.com.evil.com/shots/1"),
           ("behance", "https://stock.adobe.com/123"), ("behance", "https://help.behance.net/hc/en-us/articles/1"),
           ("behance", "https://www.behance.net/search/projects/x"), ("behance", "https://www.behance.net/someone"),
           ("pinterest", "https://www.pinterest.com/ideas/"), ("pinterest", "https://www.pinterest.com/pin/abc"),
           ("cosmos", "https://www.cosmos.so/explore"), ("fontsinuse", "https://fontsinuse.com/typefaces/1/x"),
           ("fontsinuse", "https://www.latinotype.com/typefaces"), ("arena", ""), ("arena", "javascript:void(0)")]
    for site, h in ok:
        assert inspo.valid_link(site, h), (site, h)
    for site, h in bad:
        assert not inspo.valid_link(site, h), (site, h)


def test_pick_keeps_only_results_with_their_own_link():
    found = [
        _img("https://cdn.dribbble.com/a.png?resize=400x300", hrefs=["https://dribbble.com/pro",
             "https://dribbble.com/shots/111-Burger-Garage?utm=x"]),
        _img("https://cdn.dribbble.com/ad.png", href="https://srv.buysellads.com/ads/click/x/1", w=900, h=700),
        _img("https://cdn.dribbble.com/pop.png", href="https://dribbble.com/shots/popular/branding", w=800),
        _img("https://cdn.dribbble.com/none.png", w=1000),  # no link at all
        _img("https://cdn.dribbble.com/b.png", href="https://dribbble.com/shots/222-Workshop"),
        _img("https://cdn.dribbble.com/b2.png", href="https://dribbble.com/shots/222-Workshop"),  # same shot twice
    ]
    got = inspo.pick("dribbble", found, 10)
    assert [f["href"] for f in got] == ["https://dribbble.com/shots/111-Burger-Garage",
                                        "https://dribbble.com/shots/222-Workshop"]
    beh = inspo.pick("behance", [_img("https://mir/x.jpg", href="https://stock.adobe.com/99"),
                                 _img("https://mir/y.jpg", hrefs=["https://www.behance.net/gallery/7/Garage"])], 5)
    assert [f["href"] for f in beh] == ["https://www.behance.net/gallery/7/Garage"]
    cos = inspo.pick("cosmos", [_img("https://cdn.cosmos.so/u?w=400", elt="1226747792"), _img("https://cdn.cosmos.so/v")], 5)
    assert [f["href"] for f in cos] == ["https://www.cosmos.so/e/1226747792"] and "w=800" in cos[0]["src"]
    assert inspo.pick("pinterest", [_img("https://i.pinimg.com/236x/a.jpg")], 5) == []  # gated pin, no link


def test_entry_url_is_the_item_not_the_search_page():
    f = inspo.pick("arena", [_img("https://d2w9rnfcy7mm78.cloudfront.net/1.jpg",
                                  href="https://www.are.na/block/42")], 1)[0]
    e = inspo.entry("arena", f, "01_arena_x.jpg", "q", "https://www.are.na/search/q")
    assert e["url"] == "https://www.are.na/block/42" and e["search_page"].endswith("/search/q")
