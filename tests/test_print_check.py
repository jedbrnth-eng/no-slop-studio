# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy", "pypdf"]
# ///
"""Offline tests for scripts/print_check.py on synthetic rasters and PDFs.

Run:  uv run --with pytest --with pillow --with numpy --with pypdf pytest tests/test_print_check.py -q
"""
import json
import os
import sys

import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import print_check as pc  # noqa: E402

PPMM300 = 300 / 25.4


def art(path, w_mm, h_mm, bleed, ppi=300, mode="RGB", neon=False, black_text=False):
    k = ppi / 25.4
    W, H = round((w_mm + 2 * bleed) * k), round((h_mm + 2 * bleed) * k)
    im = Image.new("RGB", (W, H), (241, 234, 219))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, H // 2], fill=(31, 58, 138))
    if neon:
        d.rectangle([0, H // 2, W, H], fill=(0, 255, 90))
    if black_text:
        for i in range(8):
            y = H * 0.6 + i * k * 2
            d.rectangle([W * 0.1, y, W * 0.6, y + max(1, 0.3 * k)], fill=(0, 0, 0))
    if mode != "RGB":
        im = im.convert(mode)
    im.save(path, dpi=(ppi, ppi))
    return path


def run(args, tmp_path):
    code = pc.main(args + ["--out", str(tmp_path / "qa")])
    stem = os.path.splitext(os.path.basename(args[0]))[0]
    rep = json.load(open(tmp_path / "qa" / f"print_check_{stem}.json"))
    return code, {c["id"]: c for c in rep["checks"]}, rep


def test_parse_size_units():
    assert pc.parse_size("4x4 in") == pytest.approx((101.6, 101.6))
    assert pc.parse_size("21x29.7cm") == pytest.approx((210, 297))
    assert pc.parse_size("105 x 148 mm") == pytest.approx((105, 148))
    with pytest.raises(ValueError):
        pc.parse_size("A6")


def test_300ppi_with_bleed_passes(tmp_path):
    f = art(str(tmp_path / "good.png"), 105, 148, 3)
    code, c, rep = run([f, "--size", "105x148 mm", "--bleed", "3"], tmp_path)
    assert code == 0
    assert c["ppi"]["status"] == "PASS" and c["bleed"]["status"] == "PASS"
    assert c["colour"]["status"] == "WARN"          # RGB for offset
    assert rep["info"]["reads_as"] == "trim+bleed"
    assert os.path.exists(tmp_path / "qa" / "print_check_good.md")


def test_72ppi_fails(tmp_path):
    f = art(str(tmp_path / "low.png"), 105, 148, 3, ppi=72)
    code, c, _ = run([f, "--size", "105x148mm"], tmp_path)
    assert code == 1
    assert c["ppi"]["status"] == "FAIL"
    assert c["ppi"]["value"]["ppi"] == pytest.approx(72, abs=1)


def test_missing_bleed_fails(tmp_path):
    f = art(str(tmp_path / "trim.png"), 105, 148, 0)
    code, c, _ = run([f, "--size", "105x148mm", "--bleed", "3"], tmp_path)
    assert code == 1 and c["bleed"]["status"] == "FAIL"


def test_wrong_aspect_fails(tmp_path):
    f = art(str(tmp_path / "sq.png"), 100, 100, 0)
    code, c, _ = run([f, "--size", "105x148mm"], tmp_path)
    assert code == 1 and c["size"]["status"] == "FAIL"


def test_dtg_accepts_150ppi_rgb(tmp_path):
    f = art(str(tmp_path / "tee.png"), 12 * 25.4, 16 * 25.4, 0, ppi=150)
    code, c, _ = run([f, "--size", "12x16 in", "--process", "dtg", "--min-ppi", "150"], tmp_path)
    assert code == 0
    assert c["bleed"]["status"] == "SKIP" and c["colour"]["status"] == "PASS"


def test_cmyk_ink_limit_and_registration_black(tmp_path):
    # Pillow's naive RGB->CMYK makes black = 100C 100M 100Y 0K: 300% and no K.
    f = art(str(tmp_path / "cmyk.tif"), 50, 50, 3, mode="CMYK", black_text=True)
    code, c, _ = run([f, "--size", "50x50mm", "--ink-limit", "280"], tmp_path)
    assert c["ink"]["status"] == "FAIL" or c["ink"]["value"]["over_share"] > 0
    assert any(x["id"] == "black" and x["status"] == "WARN" for x in [c["black"]])


def test_gamut_profile_or_heuristic(tmp_path):
    f = art(str(tmp_path / "neon.png"), 50, 50, 3, neon=True)
    _, c, _ = run([f, "--size", "50x50mm", "--cmyk-profile", "none"], tmp_path)
    assert "heuristic" in c["gamut"]["value"]["method"]
    assert c["gamut"]["value"]["share"] > 0.3 and c["gamut"]["status"] == "WARN"
    if pc.find_cmyk_profile(None):  # a real profile on this machine: the round trip must agree
        _, c2, _ = run([f, "--size", "50x50mm"], tmp_path)
        assert "round trip" in c2["gamut"]["value"]["method"]
        assert c2["gamut"]["value"]["share"] > 0.3


def test_embroidery_thin_lines_fail_bold_pass(tmp_path):
    S = 1200  # 4 in at 300 ppi
    bold = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(bold)
    d.rectangle([200, 300, 1000, 520], fill=(31, 58, 138, 255))
    d.rectangle([200, 620, 1000, 840], fill=(181, 48, 42, 255))
    bold.save(tmp_path / "bold.png")
    thin = bold.copy()
    d = ImageDraw.Draw(thin)
    for x in range(200, 1000, 50):
        d.line([x, 900, x + 20, 1100], fill=(31, 58, 138, 255), width=5)   # ~0.42 mm
    thin.save(tmp_path / "thin.png")
    code, c, _ = run([str(tmp_path / "bold.png"), "--size", "4x4in", "--process", "embroidery"], tmp_path)
    assert code == 0 and c["strokes"]["status"] == "PASS" and c["colours"]["status"] == "PASS"
    code, c, _ = run([str(tmp_path / "thin.png"), "--size", "4x4in", "--process", "embroidery"], tmp_path)
    assert code == 1 and c["strokes"]["status"] == "FAIL"
    assert c["strokes"]["value"]["min_stroke_mm"] < 1.0


def test_embroidery_too_many_colours(tmp_path):
    im = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cols = [(200, 30, 30), (30, 200, 30), (30, 30, 200), (230, 200, 30), (130, 30, 160), (30, 180, 180),
            (250, 130, 20), (90, 60, 20)]
    for i, col in enumerate(cols):
        d.rectangle([i * 75, 0, i * 75 + 70, 600], fill=col + (255,))
    im.save(tmp_path / "many.png")
    code, c, _ = run([str(tmp_path / "many.png"), "--size", "2x2in", "--process", "embroidery"], tmp_path)
    assert c["colours"]["status"] == "FAIL" and c["colours"]["value"]["flat"] >= 7


def _pdf(tmp_path, name, ppi, bleed_box=True):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import RectangleObject
    src = art(str(tmp_path / f"{name}.tif"), 105, 148, 3, ppi=ppi, mode="CMYK")
    raw = str(tmp_path / f"{name}_raw.pdf")
    Image.open(src).save(raw, resolution=ppi)
    r, w = PdfReader(raw), PdfWriter()
    for p in r.pages:
        mb = [float(x) for x in p.mediabox]
        bl = 3 / 25.4 * 72
        if bleed_box:
            p.trimbox = RectangleObject([mb[0] + bl, mb[1] + bl, mb[2] - bl, mb[3] - bl])
            p.bleedbox = RectangleObject(mb)
        w.add_page(p)
    out = str(tmp_path / f"{name}.pdf")
    with open(out, "wb") as f:
        w.write(f)
    return out


def test_pdf_boxes_and_image_ppi(tmp_path):
    good = _pdf(tmp_path, "good", 300)
    code, c, rep = run([good, "--size", "105x148mm", "--bleed", "3"], tmp_path)
    assert code == 0
    assert c["bleed"]["status"] == "PASS" and c["size"]["status"] == "PASS" and c["ppi"]["status"] == "PASS"
    assert rep["info"]["images"][0]["colorspace"] == "/DeviceCMYK"
    assert c["pdfx"]["status"] == "WARN"
    low = _pdf(tmp_path, "low", 72)
    code, c, rep = run([low, "--size", "105x148mm"], tmp_path)
    assert code == 1 and c["ppi"]["status"] == "FAIL"
    assert rep["info"]["images"][0]["ppi"] == pytest.approx(72, abs=1)


def test_pdf_without_trimbox_warns_not_passes(tmp_path):
    f = _pdf(tmp_path, "notrim", 300, bleed_box=False)
    code, c, _ = run([f, "--size", "105x148mm", "--bleed", "3"], tmp_path)
    assert c["size"]["status"] == "WARN"  # MediaBox = trim + bleed but no TrimBox set


def test_bad_input_exit_2(tmp_path):
    assert pc.main([str(tmp_path / "nope.png")]) == 2
    f = art(str(tmp_path / "x.png"), 10, 10, 0)
    assert pc.main([f, "--size", "tiny"]) == 2


def cmyk_art(path, ground, text, w_mm=60, h_mm=40, bleed=3, ppi=300):
    """CMYK file: a ground colour with 8 thin text-like rules (0.3 mm) in `text`; values in %."""
    k = ppi / 25.4
    W, H = round((w_mm + 2 * bleed) * k), round((h_mm + 2 * bleed) * k)
    to = lambda v: tuple(int(round(x * 2.55)) for x in v)  # noqa: E731
    im = Image.new("CMYK", (W, H), to(ground))
    d = ImageDraw.Draw(im)
    for i in range(8):
        y = H * 0.3 + i * k * 2
        d.rectangle([W * 0.1, y, W * 0.7, y + max(1, 0.3 * k)], fill=to(text))
    im.save(path, dpi=(ppi, ppi))
    return path


def test_generic_cmyk_rich_black_text_warns(tmp_path):
    # Generic CMYK conversion of black text: C80 M74 Y65 K63 = 282%; K is under 90 but it is still rich black
    f = cmyk_art(str(tmp_path / "rich.tif"), (0, 0, 0, 0), (80, 74, 65, 63))
    _, c, _ = run([f, "--size", "60x40mm", "--bleed", "3"], tmp_path)
    assert c["black"]["status"] == "WARN" and "rich-black" in c["black"]["msg"]


def test_100k_overprinting_a_tint_is_fine(tmp_path):
    # moonfield back: 100K type over a C25 M5 Y50 tint carries the tint's CMY under it; that is not rich black
    f = cmyk_art(str(tmp_path / "op.tif"), (25, 5, 50, 0), (25, 5, 50, 100))
    _, c, _ = run([f, "--size", "60x40mm", "--bleed", "3"], tmp_path)
    assert c["black"]["status"] == "PASS", c["black"]
    assert "overprint" in c["black"]["msg"]
    # the same tint, but the type adds its own heavy CMY on top: rich black, warn
    f = cmyk_art(str(tmp_path / "rich2.tif"), (25, 5, 50, 0), (60, 50, 50, 100))
    _, c, _ = run([f, "--size", "60x40mm", "--bleed", "3"], tmp_path)
    assert c["black"]["status"] == "WARN"


def test_plain_100k_text_passes(tmp_path):
    f = cmyk_art(str(tmp_path / "k.tif"), (0, 0, 0, 0), (0, 0, 0, 100))
    _, c, _ = run([f, "--size", "60x40mm", "--bleed", "3"], tmp_path)
    assert c["black"]["status"] == "PASS"


def test_rich_black_field_with_light_knockouts_is_not_detail(tmp_path):
    # A rich-black ground (C70 M60 Y70 K65) cut by thin light lines every 1.5 mm: the dark slivers between the
    # lines are a solid field, not rich-black type.
    ppi, k = 300, 300 / 25.4
    W, H = round(66 * k), round(46 * k)
    to = lambda v: tuple(int(round(x * 2.55)) for x in v)  # noqa: E731
    im = Image.new("CMYK", (W, H), to((70, 60, 70, 65)))
    d = ImageDraw.Draw(im)
    for i in range(0, W, round(1.5 * k)):
        d.line([(i, 0), (i + W // 3, H)], fill=to((30, 0, 90, 0)), width=max(1, round(0.25 * k)))
    f = str(tmp_path / "field.tif")
    im.save(f, dpi=(ppi, ppi))
    _, c, _ = run([f, "--size", "60x40mm", "--bleed", "3"], tmp_path)
    assert c["black"]["status"] == "PASS", c["black"]


def test_out_pointing_at_existing_file_does_not_crash(tmp_path):
    """--out naming a file (e.g. an earlier report) writes the report there instead of crashing."""
    f = art(str(tmp_path / "good.png"), 105, 148, 3)
    target = tmp_path / "report.json"
    target.write_text("old")
    code = pc.main([f, "--size", "105x148 mm", "--out", str(target)])
    assert code == 0
    rep = json.load(open(target))
    assert rep["verdict"] in ("PASS", "WARN")
    assert os.path.exists(tmp_path / "report.md")
    # a non-.json file path: report lands beside it, the file is not clobbered into a folder
    other = tmp_path / "notes.txt"
    other.write_text("keep")
    assert pc.main([f, "--size", "105x148 mm", "--out", str(other)]) == 0
    assert other.read_text() == "keep"
    assert os.path.exists(tmp_path / "print_check_good.json")
