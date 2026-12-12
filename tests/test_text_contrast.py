"""Tests for scripts/text_contrast.py: WCAG contrast of text against the real pixels behind it.
The math and the flat-image mode run offline; the HTML render tests skip without playwright's Chromium."""
import json
import os
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import text_contrast as tc  # noqa: E402


def _chromium_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return os.path.exists(p.chromium.executable_path)
    except Exception:
        return False


@pytest.fixture(autouse=True)
def _no_brake(monkeypatch):
    monkeypatch.setenv("NSS_LOAD_MAX", "0")


# ------------------------------------------------------------------ math

def test_ratio_matches_wcag_endpoints():
    px = np.array([[255, 255, 255]], dtype=np.uint8)
    assert tc.pixel_ratios((0, 0, 0), px)[0] == pytest.approx(21.0, abs=0.01)
    assert tc.pixel_ratios((255, 255, 255), px)[0] == pytest.approx(1.0, abs=0.01)
    grey = np.array([[118, 118, 118]], dtype=np.uint8)  # #767676 is the classic 4.5:1 grey on white
    assert tc.pixel_ratios((255, 255, 255), grey)[0] == pytest.approx(4.54, abs=0.03)


def test_large_text_rule():
    assert tc.is_large(24, 400) and not tc.is_large(23.9, 400)
    assert tc.is_large(18.66, 700) and not tc.is_large(18.66, 600) and not tc.is_large(18, 700)
    assert tc.need(24, 400) == 3.0 and tc.need(16, 400) == 4.5


def test_worst_tenth_catches_glare_the_median_hides():
    """White text over a mostly dark photo with an 18% sun patch: the median passes, the worst 10% fails."""
    bg = np.zeros((100, 3), dtype=np.uint8) + 20
    bg[:18] = 250
    s = tc.box_stats((255, 255, 255), bg)
    assert s["median"] > 15 and s["worst10"] < 1.2
    assert tc.grade(s["worst10"], 16, 400) == "FAIL"
    dark = np.zeros((100, 3), dtype=np.uint8) + 20
    assert tc.grade(tc.box_stats((255, 255, 255), dark)["worst10"], 16, 400) == "PASS"


def test_semi_transparent_text_blends_with_each_pixel():
    bg = np.zeros((10, 3), dtype=np.uint8) + 255
    s = tc.box_stats((0, 0, 0), bg, alpha=0.5)  # 50% black on white = mid grey, ~3.9:1
    assert 3.5 < s["worst10"] < 4.3


# ------------------------------------------------------------------ flat image + boxes JSON

def _photo(path, sun=True):
    """A 'sunrise' stand-in: dark ground, bright sky band at the top, optional white glare disc."""
    im = Image.new("RGB", (400, 300), (25, 30, 40))
    d = ImageDraw.Draw(im)
    if sun:
        d.rectangle([0, 0, 400, 120], fill=(250, 236, 200))
    im.save(path)
    return im


def test_flat_mode_with_clean_plate(tmp_path):
    plate = tmp_path / "plate.png"
    _photo(plate)
    boxes = [{"x": 20, "y": 20, "w": 200, "h": 40, "text_rgb": [255, 255, 255], "text": "over the sun", "size_px": 32},
             {"x": 20, "y": 200, "w": 200, "h": 40, "text_rgb": [255, 255, 255], "text": "on the ground"}]
    (tmp_path / "shot.boxes.json").write_text(json.dumps({"plate": "plate.png", "boxes": boxes}))
    shot = tmp_path / "shot.png"
    _photo(shot)
    rep = tc.run([str(shot)], out=str(tmp_path / "qa"))
    by = {r["text"]: r for r in rep["results"]}
    assert by["over the sun"]["status"] == "FAIL" and by["on the ground"]["status"] == "PASS"
    assert by["over the sun"]["mode"] == "plate"
    assert rep["status"] == "FAIL"
    marked = [f for f in os.listdir(tmp_path / "qa") if f.startswith("text_contrast_") and f.endswith(".png")]
    assert marked
    im = Image.open(tmp_path / "qa" / marked[0]).convert("RGB")
    assert im.getpixel((20, 20))[0] > 200 and im.getpixel((20, 20))[1] < 60  # red outline on the failing box


def test_flat_mode_ignores_the_glyphs_themselves(tmp_path):
    """No plate: the white letters are in the shot. They must not count as background, but sky glare must."""
    for sun, want in ((False, "PASS"), (True, "FAIL")):
        shot = tmp_path / f"s{int(sun)}.png"
        im = _photo(shot, sun=sun)
        d = ImageDraw.Draw(im)
        for i in range(8):  # fake glyph strokes, ~25% of the box
            d.rectangle([30 + i * 22, 30, 36 + i * 22, 62], fill=(255, 255, 255))
        im.save(shot)
        bj = tmp_path / f"s{int(sun)}.boxes.json"
        bj.write_text(json.dumps([{"x": 25, "y": 25, "w": 180, "h": 42, "text_rgb": [255, 255, 255], "text": "t"}]))
        rep = tc.run([str(shot)], out=str(tmp_path / f"qa{int(sun)}"))
        r = rep["results"][0]
        assert r["mode"] == "flat" and r["status"] == want, r


def test_image_without_boxes_is_skip_not_pass(tmp_path):
    shot = tmp_path / "lonely.png"
    _photo(shot)
    rep = tc.run([str(shot)], out=str(tmp_path / "qa"))
    assert rep["status"] == "SKIP"
    assert tc.main([str(shot), "--out", str(tmp_path / "qa")]) == 0


def test_cli_exit_code_and_json(tmp_path):
    plate = tmp_path / "p.png"
    _photo(plate)
    (tmp_path / "p.boxes.json").write_text(json.dumps({"has_text": False, "boxes": [
        {"x": 10, "y": 10, "w": 100, "h": 30, "text_rgb": "#ffffff", "text": "glare"}]}))
    assert tc.main([str(plate), "--out", str(tmp_path / "qa")]) == 1
    rep = json.loads((tmp_path / "qa" / "text_contrast.json").read_text())
    assert rep["tool"] == "text_contrast" and rep["status"] == "FAIL" and rep["files"] == [str(plate)]
    assert rep["results"][0]["mode"] == "plate"


def test_boxes_for_finds_sibling_json(tmp_path):
    img = tmp_path / "hero.png"
    img.write_bytes(b"x")
    assert tc.boxes_for(str(img)) is None
    (tmp_path / "hero.boxes.json").write_text("[]")
    assert tc.boxes_for(str(img)) == str(tmp_path / "hero.boxes.json")


# ------------------------------------------------------------------ HTML render

PAGE = """<!doctype html><html><head><style>
body{margin:0;font-family:Helvetica,Arial,sans-serif;background:#fff}
.hero{height:420px;background:linear-gradient(180deg,#fff6dc 0%,#ffd98a 55%,#203040 100%);position:relative}
.hero h1{position:absolute;top:40px;left:40px;margin:0;color:#fff;font-size:28px}
.hero .card{position:absolute;top:300px;left:40px;background:#111;padding:12px 16px}
.hero .card p{margin:0;color:#fff;font-size:16px}
.body p{color:#222;font-size:16px;padding:0 40px}
.hidden{display:none}
</style></head><body>
<div class="hero"><h1 id="sun">Sunrise over the bay</h1><div class="card"><p id="card">Book a table</p></div></div>
<div class="body"><p id="dark">Dark text on white reads fine.</p><p class="hidden">never shown</p></div>
</body></html>"""


@pytest.mark.skipif(not _chromium_ok(), reason="playwright Chromium not installed")
def test_html_white_on_sunrise_fails_card_and_body_pass(tmp_path):
    p = tmp_path / "page.html"
    p.write_text(PAGE)
    out = tmp_path / "qa"
    assert tc.main([str(p), "--widths", "1440,390", "--out", str(out)]) == 1
    rep = json.loads((out / "text_contrast.json").read_text())
    assert {r["width"] for r in rep["results"]} == {1440, 390}
    by = {}
    for r in rep["results"]:
        by.setdefault(r["text"], []).append(r)
    assert "never shown" not in by
    assert all(r["status"] == "FAIL" for r in by["Sunrise over the bay"])
    assert all(r["large"] for r in by["Sunrise over the bay"])  # 28 px: large, needs 3:1, still fails
    assert all(r["status"] == "PASS" for r in by["Book a table"])
    assert all(r["status"] == "PASS" for r in by["Dark text on white reads fine."])
    sun = by["Sunrise over the bay"][0]
    assert sun["worst10"] < 3.0 and sun["text_rgb"] == [255, 255, 255] and sun["mode"] == "html"
    pngs = sorted(f for f in os.listdir(out) if f.endswith(".png"))
    assert pngs == ["text_contrast_page_1440.png", "text_contrast_page_390.png"]
    assert Image.open(out / pngs[0]).width == 1440
