"""Tests for scripts/readability.py: text height at README (880 px) and phone (440 px) widths.
Needs tesseract for the OCR tests (skipped without it); the threshold logic is tested offline."""
import json
import os
import shutil
import sys

import pytest
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import readability as rd  # noqa: E402

needs_ocr = pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")


def font(size):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    pytest.skip("no TrueType font")


def slide(path, head=150, cap=40):
    im = Image.new("RGB", (1920, 1080), (245, 240, 230))
    d = ImageDraw.Draw(im)
    d.text((120, 200), "Harbour Lights", fill=(20, 20, 30), font=font(head))
    d.text((120, 900), "Night ferry timetable from the north pier", fill=(20, 20, 30), font=font(cap))
    im.save(path)
    return path


def test_grade_thresholds_offline():
    assert rd.grade_headline(24) == "PASS" and rd.grade_headline(16) == "WARN" and rd.grade_headline(9) == "FAIL"
    assert rd.grade_caption(10) == "PASS" and rd.grade_caption(7.5) == "WARN" and rd.grade_caption(4) == "FAIL"


def test_scaled_heights_offline():
    words = [{"text": "Big", "h": 120, "x": 0, "y": 0, "w": 300, "conf": 95},
             {"text": "small", "h": 30, "x": 0, "y": 500, "w": 120, "conf": 90}]
    m = rd.measure(words, 1920)
    assert m[440]["headline_px"] == pytest.approx(120 * 440 / 1920, abs=0.1)
    assert m[880]["smallest_px"] == pytest.approx(30 * 880 / 1920, abs=0.1)


@needs_ocr
def test_good_slide_passes(tmp_path):
    p = slide(str(tmp_path / "slide_01.png"))
    rep = rd.check(p, str(tmp_path / "qa"))
    assert rep["status"] == "PASS", rep
    assert rep["widths"]["440"]["headline_px"] >= 20 and rep["widths"]["880"]["smallest_px"] >= 9


@needs_ocr
def test_tiny_caption_fails_and_cli_writes_report_and_sheet(tmp_path):
    p = slide(str(tmp_path / "banner.png"), cap=16)
    out = tmp_path / "qa"
    assert rd.main([p, "--out", str(out)]) == 1
    rep = json.load(open(out / "readability.json"))
    f = rep["files"][0]
    assert f["status"] == "FAIL" and any(c["check"] == "caption@880" and c["status"] == "FAIL" for c in f["checks"])
    assert os.path.exists(out / "readability_banner.jpg")


def test_no_text_is_skip_not_pass(tmp_path, monkeypatch):
    p = str(tmp_path / "blank.png")
    Image.new("RGB", (1200, 600), "white").save(p)
    monkeypatch.setattr(rd, "ocr_boxes", lambda img: [])
    rep = rd.check(p, str(tmp_path / "qa"))
    assert rep["status"] == "SKIP"
