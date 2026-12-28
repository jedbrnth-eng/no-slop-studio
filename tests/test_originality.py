"""originality.py: a reused reference is caught through crops, mirrors, recolours and type; other work is not."""
import json
import os
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageOps

pytest.importorskip("cv2")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import originality as og  # noqa: E402
import studio  # noqa: E402


def art(seed, size=(800, 600)):
    """A busy, unique picture: overlapping shapes in random places and tones."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", size, tuple(int(v) for v in rng.integers(0, 255, 3)))
    d = ImageDraw.Draw(im)
    for _ in range(90):
        x, y = rng.integers(0, size[0]), rng.integers(0, size[1])
        w, h = rng.integers(15, 150, 2)
        c = tuple(int(v) for v in rng.integers(0, 255, 3))
        (d.ellipse if rng.random() < .5 else d.rectangle)([int(x), int(y), int(x + w), int(y + h)], fill=c)
    return im


CHANGES = {
    "resized": lambda r: r.resize((520, 390)),
    "cropped": lambda r: r.crop((150, 90, 700, 520)),
    "mirrored": ImageOps.mirror,
    "recoloured": lambda r: ImageOps.colorize(ImageOps.grayscale(r), (30, 10, 60), (255, 225, 130)),
    "tilted": lambda r: r.rotate(8, expand=True),
}


def job(tmp_path, out_im, licence="look-only", **ref):
    for x in ("refs", "out"):
        (tmp_path / x).mkdir()
    art(1).save(tmp_path / "refs" / "a.png")
    out_im.save(tmp_path / "out" / "poster.png")
    (tmp_path / "refs" / "refs.json").write_text(json.dumps([{"file": "a.png", "licence": licence, **ref}]))
    return str(tmp_path)


def placed(im):
    base = art(99, (1000, 1200))
    base.paste(im, (120, 260))
    ImageDraw.Draw(base).rectangle([200, 480, 700, 560], fill=(250, 250, 250))  # a headline on top
    return base


@pytest.mark.parametrize("change", sorted(CHANGES))
def test_reused_ref_fails(tmp_path, change):
    rep = og.run(job(tmp_path, placed(CHANGES[change](art(1)))))
    assert rep["status"] == "FAIL", rep
    assert rep["pairs"][0]["mirrored"] == (change == "mirrored")


def test_different_work_passes(tmp_path):
    rep = og.run(job(tmp_path, art(2)))
    assert rep["status"] == "PASS" and rep["pairs"] == []


@pytest.mark.parametrize("licence,want", [("CC0", "WARN"), ("CC BY 4.0", "WARN"), ("owned", "WARN"),
                                          ("CC BY-NC 4.0", "FAIL"), ("CC BY-SA 4.0", "FAIL"), ("", "FAIL"),
                                          ("copyrighted, look-only", "FAIL")])
def test_licence_decides_the_level(tmp_path, licence, want):
    assert og.run(job(tmp_path, placed(art(1)), licence))["pairs"][0]["level"] == want


def test_nothing_to_compare_is_never_a_pass(tmp_path):
    (tmp_path / "out").mkdir()
    assert og.run(str(tmp_path))["status"] == "SKIP"


def test_studio_status(tmp_path):
    j = job(tmp_path, placed(art(1)))
    outs = [os.path.join(j, "out", "poster.png")]
    assert studio.originality_status(j, outs)[0] == "WARN"
    og.run(j)
    st, detail = studio.originality_status(j, outs)
    assert st == "FAIL" and "a.png" in detail
