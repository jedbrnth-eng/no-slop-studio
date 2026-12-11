"""Tests for scripts/deck.py: HTML slides -> slide JPGs + one PDF from a single headless Chromium.
The render test skips when playwright or its Chromium is missing."""
import os
import sys

import pytest
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import deck  # noqa: E402


def _chromium_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return os.path.exists(p.chromium.executable_path)
    except Exception:
        return False


def test_template_has_slides_and_min_caption_size(tmp_path):
    p = deck.write_template(str(tmp_path / "d.html"), "Harbour <Lights>")
    text = open(p).read()
    assert text.count('class="slide') == 4
    assert "Harbour &lt;Lights&gt;" in text and "--w:1920px" in text and "--h:1080px" in text
    assert ".cap{font-size:36px" in text and ".label{font-size:34px" in text


def test_render_missing_file_exits_2(tmp_path):
    assert deck.main(["render", str(tmp_path / "nope.html"), "--out", str(tmp_path / "o")]) == 2


@pytest.mark.skipif(not _chromium_ok(), reason="playwright Chromium not installed")
def test_render_jpgs_and_pdf_one_browser(tmp_path, monkeypatch):
    monkeypatch.setenv("NSS_LOAD_MAX", "0")
    p = deck.write_template(str(tmp_path / "d.html"), "Harbour Lights")
    out = tmp_path / "deck"
    assert deck.main(["render", p, "--out", str(out)]) == 0
    jpgs = sorted(f for f in os.listdir(out) if f.endswith(".jpg"))
    assert jpgs == ["slide_01.jpg", "slide_02.jpg", "slide_03.jpg", "slide_04.jpg"]
    assert all(Image.open(out / j).size == (1920, 1080) for j in jpgs)
    assert not [f for f in os.listdir(out) if f.endswith(".png")]
    from pypdf import PdfReader
    r = PdfReader(str(out / "deck.pdf"))
    assert len(r.pages) == 4
    box = r.pages[0].mediabox
    assert abs(float(box.width) - 1440) < 2 and abs(float(box.height) - 810) < 2  # 1920x1080 px in pt
    assert "Harbour" in r.pages[0].extract_text()  # text stays text


@pytest.mark.skipif(not _chromium_ok(), reason="playwright Chromium not installed")
def test_render_without_slides_is_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.setenv("NSS_LOAD_MAX", "0")
    p = tmp_path / "x.html"
    p.write_text("<html><body><p>no slides</p></body></html>")
    assert deck.main(["render", str(p), "--out", str(tmp_path / "o")]) == 2
