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


@pytest.mark.parametrize("lic", [
    "All rights reserved by the owner", "Copyrighted, do not use without owner permission", "Not my own work",
    "MIT Press, All Rights Reserved", "Not public domain", "CC BY 4.0, inspiration only", "CC BY 4.0 NonCommercial",
    "CC BY 4.0 ShareAlike", "Owned by Acme Corp", "Own copyright, Getty Images", "CC BY 4.0 (NC)", "CC BY 4.0/NC",
    "CC BY-SA 4.0", "CC0 (inspiration-only)", "", "CC BY 4.0 NoDerivs", "unknown", "look only (V&A)"])
def test_unclear_licences_never_read_as_permission(lic):
    assert not og.reusable({"licence": lic})


@pytest.mark.parametrize("lic", [
    "CC0", "CC0 (Met Open Access)", "CC0 (AIC public domain)", "Public Domain Mark 1.0 (Rijksmuseum)", "Public domain", "CC BY 2.0", "CC BY 3.0 de", "MIT", "owned",
    "No known restrictions / public domain (LoC rights advisory: none)", "Apache-2.0", "SIL OFL 1.1"])
def test_licences_our_own_tools_write_are_understood(lic):
    assert og.reusable({"licence": lic})


def test_every_spelling_of_a_restricted_cc_licence_is_look_only():
    for cc in ("CC BY", "CC-BY", "cc by"):
        for ver in ("", " 2.0", " 4.0", "-4.0"):
            for mark in ("NC", "ND", "SA", "nc", "NC-SA", "NC ND"):
                for text in (f"{cc}{ver} {mark}", f"{cc}-{mark}{ver}", f"{cc}{ver}-{mark}", f"{cc}{ver} ({mark})",
                             f"{cc}{ver}/{mark}", f"{cc}{ver}, {mark}", f"{cc} {mark}{ver} de"):
                    assert not og.reusable({"licence": text}), text


def test_kind_and_flag_beat_the_licence():
    assert not og.reusable({"licence": "MIT", "kind": "look_only"})
    assert not og.reusable({"licence": "CC0", "look_only": True})
    assert og.reusable({"license": "CC0 (Met Open Access)", "look_only": "false"})


def test_bad_files_are_reported_not_fatal(tmp_path):
    j = job(tmp_path, art(2))
    art(3).save(tmp_path / "secret.png")
    (tmp_path / "out" / "broken.png").write_bytes(b"")
    Image.new("RGB", (1, 2000)).save(tmp_path / "out" / "thin.png")
    refs = [{"file": "a.png"}, {"file": "../secret.png"}, {"file": "gone.png"}, {"file": None}, {}]
    (tmp_path / "refs" / "refs.json").write_text(json.dumps(refs))
    rep = og.run(j)
    assert rep["refs"] == 1 and len(rep["notes"]) == 3
    assert not any(f.endswith("broken.png") for f in rep["files"])
    (tmp_path / "refs" / "refs.json").write_text("{nope")
    assert og.main([j]) == 2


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


def test_studio_status_cannot_be_slipped_past(tmp_path):
    j = job(tmp_path, art(2))
    og.run(j)
    clean = os.path.join(j, "out", "poster.png")
    assert studio.originality_status(j, [clean])[0] == "PASS"
    late = tmp_path / "out" / "late.png"
    art(1).save(late)
    os.utime(late, (1, 1))  # copied in with an old date
    assert studio.originality_status(j, [clean, str(late)]) == ("FAIL", "not compared: out/late.png")
    os.utime(tmp_path / "refs" / "refs.json", (4e9, 4e9))
    assert "stale" in studio.originality_status(j, [clean])[1]
