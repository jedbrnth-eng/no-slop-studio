"""Offline tests for scripts/device_shot.py: perspective composite of a screenshot into a device photo."""
import json
import os
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import device_shot as ds  # noqa: E402

QUAD = [(300, 180), (980, 220), (960, 640), (320, 700)]


def scene(w=1280, h=900):
    """A dark textured desk with a flat grey screen (the blank) in perspective, lit brighter at the left."""
    rng = np.random.default_rng(3)
    a = (rng.normal(0, 14, (h, w, 1)) + np.array([70, 45, 30])).clip(0, 255)
    im = Image.fromarray(a.astype(np.uint8))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(QUAD, fill=255)
    xx = np.linspace(150, 120, w)[None, :].repeat(h, 0)
    grey = Image.fromarray(np.stack([xx] * 3, -1).astype(np.uint8))
    im.paste(grey, (0, 0), m)
    return im


def shot(w=1440, h=900):
    im = Image.new("RGB", (w, h), (230, 40, 40))
    ImageDraw.Draw(im).rectangle([0, 0, w, h // 2], fill=(30, 60, 220))
    return im


def test_auto_finds_the_blank_screen():
    q = ds.find_screen(scene())
    assert q is not None
    for (x, y), (ex, ey) in zip(q, QUAD):
        assert abs(x - ex) <= 8 and abs(y - ey) <= 8, (q, QUAD)


def test_composite_puts_the_shot_inside_and_leaves_the_rest():
    ph = scene()
    res, q = ds.composite(ph, shot(), QUAD)
    r = np.asarray(res, np.int16)
    p = np.asarray(ph, np.int16)
    top = r[260, 640]      # upper half of the screen: the blue band
    bottom = r[600, 640]   # lower half: red
    assert top[2] > top[0] + 60 and bottom[0] > bottom[2] + 60, (top, bottom)
    assert np.abs(r[50, 50] - p[50, 50]).max() <= 2 and np.abs(r[850, 1200] - p[850, 1200]).max() <= 2


def test_glare_and_vignette_change_the_screen_only():
    ph = scene()
    plain, _ = ds.composite(ph, shot(), QUAD)
    lit, _ = ds.composite(ph, shot(), QUAD, glare=0.4, vignette=0.4)
    a, b = np.asarray(plain, np.float32), np.asarray(lit, np.float32)
    assert np.abs(a - b)[300:600, 400:900].mean() > 3
    assert np.abs(a - b)[:100, :200].max() <= 1


def test_no_screen_is_a_clear_error(tmp_path):
    noisy = Image.fromarray(np.random.default_rng(1).integers(0, 255, (400, 600, 3), dtype=np.uint8))
    with pytest.raises(ValueError):
        ds.composite(noisy, shot())
    p, s = tmp_path / "p.png", tmp_path / "s.png"
    noisy.save(p)
    shot().save(s)
    assert ds.main([str(p), str(s), str(tmp_path / "o.jpg"), "--auto"]) == 2


def test_cli_corners_and_overlay(tmp_path, capsys):
    p, s = tmp_path / "p.png", tmp_path / "s.png"
    scene().save(p)
    shot().save(s)
    c = ",".join(str(v) for xy in QUAD for v in xy)
    assert ds.main([str(p), str(s), str(tmp_path / "o.jpg"), "--corners", c, "--radius", "30",
                    "--overlay", str(tmp_path / "ov.jpg")]) == 0
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert out["corners"] == [list(xy) for xy in QUAD] or out["corners"] == [tuple(map(float, xy)) for xy in QUAD]
    assert os.path.exists(tmp_path / "o.jpg") and os.path.exists(tmp_path / "ov.jpg")
