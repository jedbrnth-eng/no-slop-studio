# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy"]
# ///
"""Offline tests for scripts/mockup.py on a synthetic shirt base.

Run:  uv run --with pytest --with pillow --with numpy pytest tests/test_mockup.py -q
"""
import json
import os
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import mockup  # noqa: E402


def test_homography_maps_corners():
    src = [(0, 0), (100, 0), (100, 50), (0, 50)]
    dst = [(10, 20), (210, 40), (200, 160), (5, 130)]
    H = mockup.homography(src, dst)
    for (x, y), (u, v) in zip(src, dst):
        p = H @ np.array([x, y, 1.0])
        assert p[0] / p[2] == pytest.approx(u, abs=1e-6)
        assert p[1] / p[2] == pytest.approx(v, abs=1e-6)


def test_parse_quad_errors():
    assert mockup.parse_quad("1,2 3,4 5,6 7,8") == [(1, 2), (3, 4), (5, 6), (7, 8)]
    with pytest.raises(ValueError):
        mockup.parse_quad("1,2 3,4")


def test_blur_keeps_mean_and_smooths():
    a = np.zeros((60, 60), np.float32)
    a[30, 30] = 1.0
    b = mockup.blur(a, 4)
    assert b.sum() == pytest.approx(1.0, rel=0.05)
    assert b.max() < 0.05


def test_fit_contain_keeps_aspect():
    q = [(0, 0), (400, 0), (400, 400), (0, 400)]
    out = mockup.fit_quad(q, 200, 100, "contain")   # 2:1 art in a square
    w = out[1][0] - out[0][0]
    h = out[3][1] - out[0][1]
    assert w / h == pytest.approx(2.0, rel=0.01)


def _base_and_art(tmp_path):
    base = str(tmp_path / "base.png")
    quad = mockup.make_test_base(base, w=400, h=500)
    art = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    d.rectangle([0, 0, 200, 200], fill=(31, 58, 138, 255))
    art_p = str(tmp_path / "art.png")
    art.save(art_p)
    return base, art_p, quad


def test_mockup_writes_png_and_sidecar(tmp_path):
    base, art, quad = _base_and_art(tmp_path)
    out = str(tmp_path / "m.png")
    q = " ".join(f"{x:.0f},{y:.0f}" for x, y in quad)
    assert mockup.main(["--base", base, "--design", art, "--quad", q, "--out", out, "--fit", "stretch"]) == 0
    m = np.asarray(Image.open(out)).astype(int)
    b = np.asarray(Image.open(base).convert("RGB")).astype(int)
    assert m.shape == b.shape
    x0, y0 = int(quad[0][0]), int(quad[0][1])
    x1, y1 = int(quad[2][0]), int(quad[2][1])
    inside = m[y0 + 10:y1 - 10, x0 + 10:x1 - 10]
    assert inside[..., 2].mean() > inside[..., 0].mean() + 40            # it's the blue art
    assert np.abs(m[:y0 - 10] - b[:y0 - 10]).max() <= 2                   # untouched outside the print
    meta = json.load(open(tmp_path / "m.json"))
    assert meta["sha256"] and meta["settings"]["ink"] == "print"


def test_shading_follows_the_cloth(tmp_path):
    """Ink over the base's darker pixels must come out darker than ink over its lighter pixels."""
    base, art, quad = _base_and_art(tmp_path)
    q = " ".join(f"{x:.0f},{y:.0f}" for x, y in quad)
    out = str(tmp_path / "s.png")
    mockup.main(["--base", base, "--design", art, "--quad", q, "--out", out, "--fit", "stretch",
                 "--displace", "0", "--texture", "0"])
    m = np.asarray(Image.open(out).convert("L")).astype(float)
    b = np.asarray(Image.open(base).convert("L")).astype(float)
    x0, y0, x1, y1 = int(quad[0][0]) + 5, int(quad[0][1]) + 5, int(quad[2][0]) - 5, int(quad[2][1]) - 5
    bb, mm = b[y0:y1, x0:x1].ravel(), m[y0:y1, x0:x1].ravel()
    dark, light = bb < np.percentile(bb, 15), bb > np.percentile(bb, 85)
    assert mm[dark].mean() < mm[light].mean() - 2
    assert np.corrcoef(bb, mm)[0, 1] > 0.3
    # and the flat version (no shading) has no such correlation
    out2 = str(tmp_path / "f.png")
    mockup.main(["--base", base, "--design", art, "--quad", q, "--out", out2, "--fit", "stretch",
                 "--displace", "0", "--texture", "0", "--shade", "0", "--absorb", "0", "--edge-soften", "0"])
    m2 = np.asarray(Image.open(out2).convert("L")).astype(float)[y0:y1, x0:x1].ravel()
    assert m2.std() < 1.0


def test_embroidery_and_rect(tmp_path):
    base, art, _ = _base_and_art(tmp_path)
    out = str(tmp_path / "e.png")
    assert mockup.main(["--base", base, "--design", art, "--rect", "220,120,60,60", "--ink", "embroidery",
                        "--out", out]) == 0
    assert Image.open(out).size == Image.open(base).size


def test_blank_guide_prints(capsys):
    assert mockup.main(["--blank"]) == 0
    text = capsys.readouterr().out
    assert "blender_render.py" in text and "CC0" in text


def test_missing_args_errors():
    with pytest.raises(SystemExit):
        mockup.main(["--base", "x.png"])


def test_solid_board_is_flat_lit_and_shadowed(tmp_path):
    """--solid: no fold/texture transfer through a rigid board; overall light matches the base; contact shadow."""
    base, art, quad = _base_and_art(tmp_path)
    q = " ".join(f"{x:.0f},{y:.0f}" for x, y in quad)
    out = str(tmp_path / "solid.png")
    assert mockup.main(["--base", base, "--design", art, "--quad", q, "--out", out, "--fit", "stretch",
                        "--solid"]) == 0
    m = np.asarray(Image.open(out).convert("RGB")).astype(float)
    b = np.asarray(Image.open(base).convert("RGB")).astype(float)
    x0, y0, x1, y1 = int(quad[0][0]) + 5, int(quad[0][1]) + 5, int(quad[2][0]) - 5, int(quad[2][1]) - 5
    inside = m[y0:y1, x0:x1]
    assert inside[..., 2].mean() > inside[..., 0].mean() + 40          # the blue art
    lum = inside.mean(-1).ravel()
    bb = b[y0:y1, x0:x1].mean(-1).ravel()
    assert lum.std() < 1.5                                             # flat: no folds or weave on the board
    assert abs(np.corrcoef(bb, lum)[0, 1]) < 0.3 if lum.std() > 0 else True
    # light match: the same board on a darker base comes out darker
    dark = str(tmp_path / "dark.png")
    Image.fromarray((b * 0.45).astype(np.uint8)).save(dark)
    out2 = str(tmp_path / "solid_dark.png")
    mockup.main(["--base", dark, "--design", art, "--quad", q, "--out", out2, "--fit", "stretch", "--solid"])
    m2 = np.asarray(Image.open(out2).convert("RGB")).astype(float)[y0:y1, x0:x1]
    assert m2.mean() < inside.mean() - 5
    # contact shadow: just below/right of the board the base got darker; far away it is untouched
    yb, xr = int(quad[2][1]) + 3, int(quad[2][0]) + 3
    assert m[yb:yb + 4, x0 + 20:x1].mean() < b[yb:yb + 4, x0 + 20:x1].mean() - 1
    assert np.abs(m[:y0 - 30] - b[:y0 - 30]).max() <= 2
    meta = json.load(open(tmp_path / "solid.json"))
    assert meta["settings"]["solid"] is True
    out3 = str(tmp_path / "noshadow.png")
    mockup.main(["--base", base, "--design", art, "--quad", q, "--out", out3, "--fit", "stretch", "--solid",
                 "--shadow", "0"])
    m3 = np.asarray(Image.open(out3).convert("RGB")).astype(float)
    assert np.abs(m3[yb:yb + 4, x0 + 20:x1] - b[yb:yb + 4, x0 + 20:x1]).max() <= 3
