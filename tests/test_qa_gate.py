# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy"]
# ///
"""Tests for scripts/qa_gate.py and scripts/slop_signals.py on synthetic images (offline).

Run:  uv run --with pytest --with pillow --with numpy pytest tests/test_qa_gate.py -q
The OCR test that drives tesseract skips when tesseract is missing; the gibberish logic is tested without it.
"""
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
GATE = os.path.join(SCRIPTS, "qa_gate.py")
sys.path.insert(0, SCRIPTS)
import slop_signals as ss  # noqa: E402

RNG = np.random.default_rng(1)


# ---------------------------------------------------------------- fixtures

def ramp(w, h, c1, c2, radial=False):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    t = np.hypot(xx / w - 0.5, yy / h - 0.5) / 0.7 if radial else 0.6 * xx / w + 0.4 * yy / h
    t = np.clip(t, 0, 1)[..., None]
    return np.array(c1) * (1 - t) + np.array(c2) * t


def to_img(a):
    return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))


def violet_orb(noise=0.0, w=1600, h=1600):
    a = ramp(w, h, (120, 60, 230), (25, 30, 110), radial=True)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    orb = np.exp(-(np.hypot(xx / w - 0.62, yy / h - 0.4) / 0.12) ** 2)
    a = a + orb[..., None] * np.array([200, 170, 255])
    if noise:
        a = a + RNG.normal(0, noise, a.shape[:2])[..., None]
    return to_img(a)


def photo_like(w=1600, h=1200):
    """Textured, off-centre, grainy, earthy: stands in for a human photo."""
    base = np.zeros((h, w))
    for s in (64, 16, 4, 1):
        small = RNG.normal(0, 1, (h // s + 2, w // s + 2))
        base += np.asarray(Image.fromarray(((small - small.min()) / np.ptp(small) * 255).astype(np.uint8))
                           .resize((w + 2 * s, h + 2 * s), Image.BICUBIC), dtype=np.float64)[s:s + h, s:s + w] / 4
    a = np.stack([base * 0.9 + 30, base * 0.75 + 25, base * 0.55 + 20], axis=2)
    a[:, : w // 3] *= 0.7  # mass off to the right
    a += RNG.normal(0, 2.5, (h, w, 1))
    return to_img(a)


def font(size):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def card_page(n=3, equal=True, w=2400, h=1500):
    im = Image.new("RGB", (w, h), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    widths = [640] * n if equal else [520, 900, 640][:n]
    gap = 70
    x = (w - sum(widths) - gap * (n - 1)) // 2
    for cw in widths:
        dr.rounded_rectangle((x, 650, x + cw, 1250), 20, fill=(246, 246, 248), outline=(220, 220, 228), width=3)
        x += cw + gap
    return im


def by_name(sigs):
    return {s["signal"]: s for s in sigs}


def run(img, **kw):
    return by_name(ss.analyse(img, ocr=False, **kw))


# ---------------------------------------------------------------- signal tests

def test_violet_orb_fires_gradient_glow_grain_banding():
    s = run(violet_orb())
    for name in ("gradient-bg", "glow", "grain", "banding"):
        assert s[name]["level"] == "WARN", (name, s[name])
        assert s[name]["fix"]


def test_dither_fixes_grain_and_banding():
    s = run(violet_orb(noise=3.0))
    assert s["grain"]["level"] == "PASS" and s["grain"]["score"] >= 0.8
    assert s["banding"]["level"] == "PASS"
    assert s["gradient-bg"]["level"] == "WARN"  # still violet: dither does not fix the colour choice


def test_photo_like_is_quiet():
    s = run(photo_like())
    fired = [k for k, v in s.items() if v["level"] in ("WARN", "FAIL")]
    assert fired == [], fired


def test_centred_symmetric_logo():
    def logo(dx):
        t = np.linspace(0, 1, 1200)[:, None, None] * np.ones((1, 1200, 1))  # vertical: mirror-symmetric L/R
        im = to_img(np.array((30, 40, 90)) * (1 - t) + np.array((60, 90, 140)) * t)
        dr = ImageDraw.Draw(im)
        c = 600 + dx
        dr.ellipse((c - 250, 350, c + 250, 850), outline=(255, 255, 255), width=30)
        dr.polygon([(c, 450), (c + 150, 600), (c, 750), (c - 150, 600)], fill=(255, 255, 255))  # diamond
        return im
    assert run(logo(0))["centre"]["level"] == "WARN"
    assert run(logo(260))["centre"]["level"] == "PASS"


def test_three_equal_cards():
    assert run(card_page(3, True))["card-grid"]["level"] == "WARN"
    assert run(card_page(3, False))["card-grid"]["level"] == "PASS"
    assert run(card_page(2, True))["card-grid"]["level"] == "PASS"


def test_pure_white():
    assert run(card_page())["pure-white"]["level"] == "WARN"
    paper = Image.new("RGB", (800, 800), (247, 245, 240))
    assert run(paper)["pure-white"]["level"] == "PASS"


def test_jpeg_blocks(tmp_path):
    src = photo_like(1024, 1024)
    for q, want in ((8, "WARN"), (95, "PASS")):
        p = tmp_path / f"q{q}.jpg"
        src.save(p, quality=q)
        assert run(Image.open(p))["jpeg-blocks"]["level"] == want, q


def test_oversharpen_halo():
    im = Image.new("L", (1200, 1200), 60)
    dr = ImageDraw.Draw(im)
    for i in range(0, 1200, 80):
        dr.rectangle((i, 0, i + 40, 1200), fill=190)
    soft = im.filter(ImageFilter.GaussianBlur(1.0)).convert("RGB")
    sharp = soft.filter(ImageFilter.UnsharpMask(radius=1.5, percent=250, threshold=0))
    assert run(soft)["sharpen-halo"]["level"] == "PASS"
    assert run(sharp)["sharpen-halo"]["level"] == "WARN"


def test_ui_flag_downgrades_grain():
    s = run(violet_orb(), ui=True)
    assert s["grain"]["level"] == "INFO"


def test_gibberish_logic_offline():
    fake = [(w, 85.0) for w in ("txmwzn", "yujnqm", "nshkvai", "tybmwsk", "hbjacdt", "tvrdtzqi", "Sctpkrh")]
    assert ss.gibberish(fake, generated=True)["level"] == "FAIL"
    assert ss.gibberish(fake, generated=False)["level"] == "WARN"
    real = [(w, 95.0) for w in ("Create", "account", "history", "source", "page", "registry", "discussion", "read")]
    assert ss.gibberish(real + fake[:3], generated=True)["level"] == "PASS"
    noise = [(w, 20.0) for w in ("Sern", "aeitys", "rraye", "Aegeet", "tial", "ung")]  # photo texture: low conf
    assert ss.gibberish(noise, generated=True)["level"] == "PASS"
    assert ss.gibberish(None)["level"] == "INFO"


def test_runtime_2k_under_2s():
    img = photo_like(2048, 2048)
    t = time.time()
    ss.analyse(img, ocr=False)
    assert time.time() - t < 2.0


# ---------------------------------------------------------------- CLI / report compatibility

def gate(*args):
    return subprocess.run([sys.executable, GATE, *map(str, args)], capture_output=True, text=True)


def test_cli_report_and_summary(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    violet_orb().save(d / "orb.png")
    photo_like(1600, 1200).save(d / "photo.png")
    qa = tmp_path / "qa"
    r = gate(d, "--no-ocr", "--min-long", "1000", "--out", qa)
    assert r.returncode == 0, r.stdout + r.stderr  # WARNs never fail the gate
    last = json.loads(r.stdout.strip().splitlines()[-1])
    assert last["qa_gate"]["files"] == 2 and last["qa_gate"]["FAIL"] == 0
    assert last["qa_gate"]["WARN"] + last["qa_gate"]["PASS"] == 2
    assert "files=2 fail=0" in r.stdout  # old summary line still there
    rep = json.load(open(qa / "qa_report.json"))
    assert {x["file"].split(os.sep)[-1] for x in rep} == {"orb.png", "photo.png"}
    orb = next(x for x in rep if x["file"].endswith("orb.png"))
    checks = {c["check"]: c for c in orb["checks"]}
    assert checks["gradient-bg"]["level"] == "WARN" and "Fix:" in checks["gradient-bg"]["msg"]
    assert orb["grain"] is not None
    assert all(c["level"] in ("PASS", "WARN", "FAIL", "INFO") for x in rep for c in x["checks"])
    assert '"FAIL"' not in (qa / "qa_report.json").read_text()  # studio.py status counts this string
    md = (qa / "qa_report.md").read_text()
    assert "WARN gradient-bg" in md and "files=2" in md


def test_cli_json_only_and_no_slop(tmp_path):
    p = tmp_path / "orb.png"
    violet_orb().save(p)
    r = gate(p, "--no-ocr", "--min-long", "1000", "--json-only", "--out", tmp_path / "qa")
    lines = r.stdout.strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["qa_gate"]["WARN"] == 1
    r = gate(p, "--no-ocr", "--min-long", "1000", "--no-slop", "--allow-violet", "--out", tmp_path / "qa2")
    rep = json.load(open(tmp_path / "qa2" / "qa_report.json"))
    assert not any(c["check"] in ("glow", "grain", "banding") for c in rep[0]["checks"])


def test_cli_fail_exit_code(tmp_path):
    p = tmp_path / "small.png"
    photo_like(400, 300).save(p)
    r = gate(p, "--no-ocr", "--out", tmp_path / "qa")
    assert r.returncode == 1
    assert json.loads(r.stdout.strip().splitlines()[-1])["qa_gate"]["status"] == "FAIL"


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")
def test_cli_fake_lettering_fails_when_generated(tmp_path):
    import random
    random.seed(3)
    im = Image.new("RGB", (1600, 2000), (228, 214, 190))
    dr = ImageDraw.Draw(im)
    for row in range(12):
        x, y = 120, 200 + row * 140
        while x < 1300:
            word = "".join(random.choice("bcdfghjklmnpqrstvwxz") for _ in range(random.randint(5, 8)))
            dr.text((x, y), word, fill=(40, 30, 25), font=font(72))
            x += int(dr.textlength(word, font=font(72))) + 50
    p = tmp_path / "poster.png"
    im.save(p)
    r = gate(p, "--generated", "--out", tmp_path / "qa")
    rep = json.load(open(tmp_path / "qa" / "qa_report.json"))
    gib = next(c for c in rep[0]["checks"] if c["check"] == "gibberish")
    assert gib["level"] == "FAIL" and r.returncode == 1
    r = gate(p, "--out", tmp_path / "qa2")
    rep = json.load(open(tmp_path / "qa2" / "qa_report.json"))
    assert next(c for c in rep[0]["checks"] if c["check"] == "gibberish")["level"] == "WARN"
