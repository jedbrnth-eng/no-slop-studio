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


def test_house_default_fires_on_oatmeal_and_clay_not_on_white_or_grey():
    import slop_signals as s
    from PIL import Image, ImageDraw
    for field in s.HOUSE_FIELDS:
        assert s.house_default(Image.new("RGB", (400, 400), field))["level"] == "WARN", field
    im = Image.new("RGB", (400, 400), "#F4F3EE")
    ImageDraw.Draw(im).rectangle([40, 40, 120, 120], fill="#D97757")
    r = s.house_default(im)
    assert r["level"] == "WARN" and "clay" in r["msg"] and "fix" in r
    for clean in ("#FFFFFF", "#F5F5F5", "#FEFEFE", "#141414", "#0F6B46", "#E8418A"):
        assert s.house_default(Image.new("RGB", (400, 400), clean))["level"] == "PASS", clean


def test_palette_warns_on_house_clay_only():
    import palette
    assert palette.is_house_clay("#D97757") and palette.is_house_clay("#C15F3C")
    assert not palette.is_house_clay("#0F6B46") and not palette.is_house_clay("#E8418A")
    assert not palette.is_house_clay("#C8202A")  # constructivist red is a different hue


# ---------------------------------------------------------------- upscale vs flat/graphic art

def text_2x(w=780, h=1688):
    """A crisp @2x UI-like text render: light type on a dark solid field, no upscaling."""
    im = Image.new("RGB", (w, h), (24, 22, 20))
    dr = ImageDraw.Draw(im)
    for i in range(40):
        dr.text((30, 40 * i + 10), "Basil crispy pork belly 60 THB fried egg", fill=(240, 230, 210), font=font(28))
    return im


def flat_vector(w=2400, h=1500):
    """Flat vector art rendered with anti-aliasing (4x supersampled), thin strokes, solid fills."""
    big = Image.new("RGB", (w * 4, h * 4), (30, 60, 40))
    dr = ImageDraw.Draw(big)
    dr.rounded_rectangle((800, 800, 4800, 3600), 300, fill=(220, 180, 40))
    dr.ellipse((5200, 1200, 8800, 5200), fill=(200, 50, 40))
    for i in range(30):
        dr.line((0, 200 * i, w * 4, 200 * i + 900), fill=(240, 240, 230), width=6)
    return big.resize((w, h), Image.LANCZOS)


def upscale_level(path, *extra, tmp):
    r = gate(path, "--no-ocr", "--no-slop", "--min-long", "500", "--out", tmp, *extra)
    rep = json.load(open(os.path.join(tmp, "qa_report.json")))[0]
    return next(c for c in rep["checks"] if c["check"] == "upscale"), rep, r


def test_upscale_not_fail_on_crisp_2x_text(tmp_path):
    p = tmp_path / "text.png"
    text_2x().save(p)
    c, rep, r = upscale_level(p, tmp=tmp_path / "qa")
    assert c["level"] != "FAIL" and r.returncode == 0, c
    assert rep["flat_share"] >= 0.5
    if rep["upscale_estimate"] >= 1.15:
        assert "unreliable" in c["msg"]


def test_upscale_not_fail_on_flat_vector(tmp_path):
    p = tmp_path / "vec.png"
    flat_vector().save(p)
    c, rep, r = upscale_level(p, tmp=tmp_path / "qa")
    assert c["level"] != "FAIL" and r.returncode == 0, c


def test_upscale_ui_flag_never_fails(tmp_path):
    p = tmp_path / "up.png"
    photo_like(800, 600).resize((1600, 1200), Image.BICUBIC).save(p)
    c, _, r = upscale_level(p, "--ui", tmp=tmp_path / "qa")
    assert c["level"] == "WARN" and "--ui" in c["msg"]


def test_upscale_still_fails_on_upscaled_photo(tmp_path):
    for s in (1.5, 2, 3):
        p = tmp_path / f"up{s}.png"
        photo_like(1600, 1200).resize((int(1600 / s), int(1200 / s)), Image.LANCZOS) \
            .resize((1600, 1200), Image.BICUBIC).save(p)
        c, rep, r = upscale_level(p, tmp=tmp_path / f"qa{s}")
        assert c["level"] == "FAIL" and r.returncode == 1, (s, c, rep.get("flat_share"))
    p = tmp_path / "native.png"
    photo_like(1600, 1200).save(p)
    c, _, _ = upscale_level(p, tmp=tmp_path / "qan")
    assert c["level"] == "PASS"


def test_default_out_never_targets_repo_root_qa(tmp_path):
    import qa_gate
    root = qa_gate.REPO_ROOT
    assert qa_gate.default_out([str(tmp_path / "x.png")], cwd=str(tmp_path)) == "qa"
    job_out = tmp_path / "job" / "out"
    job_out.mkdir(parents=True)
    assert qa_gate.default_out([str(job_out)], cwd=root) == str(tmp_path / "job" / "qa")
    assert qa_gate.default_out([str(job_out / "hero.png")], cwd=root) == str(job_out / "qa")
    with pytest.raises(SystemExit):
        qa_gate.default_out([os.path.join(root, "docs")], cwd=root)  # sibling qa/ would be <repo>/qa


def test_cli_without_out_from_repo_root_writes_next_to_input(tmp_path):
    import qa_gate
    d = tmp_path / "job" / "out"
    d.mkdir(parents=True)
    photo_like(1600, 1200).save(d / "p.png")
    before = os.path.exists(os.path.join(qa_gate.REPO_ROOT, "qa"))
    r = subprocess.run([sys.executable, GATE, str(d), "--no-ocr", "--json-only"], capture_output=True, text=True,
                       cwd=qa_gate.REPO_ROOT)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "job" / "qa" / "qa_report.json").exists()
    assert os.path.exists(os.path.join(qa_gate.REPO_ROOT, "qa")) == before


# ---------------------------------------------------------------- upscale vs low-texture frames

def _fblur(a, sigma):
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))))


def _grain_jpeg(a, path, sd=1.5, q=92):
    rng = np.random.default_rng(7)
    to_img(a + rng.normal(0, sd, a.shape)).save(path, "JPEG", quality=q)
    return path


def blank_wall(w=1600, h=1200):
    """A soft, featureless wall: low-frequency blotches, blurred, then sensor grain + JPEG."""
    rng = np.random.default_rng(5)
    small = rng.normal(0, 1, (h // 40 + 2, w // 40 + 2))
    lf = np.asarray(Image.fromarray(((small - small.min()) / np.ptp(small) * 255).astype(np.uint8))
                    .resize((w, h), Image.BICUBIC), dtype=np.float64)
    a = _fblur(205 + lf * 0.06, 1.5)
    return np.stack([a, a * 0.96, a * 0.9], axis=2)


def dark_page(w=1600, h=1200):
    """A flat near-black page with a faint vignette."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    a = _fblur(14 + 6 * (1 - np.hypot(xx / w - 0.5, yy / h - 0.5)), 1.2)
    return np.stack([a, a * 0.95, a * 1.1], axis=2)


def denoised_render(w=1600, h=1200):
    """Two smooth shaded spheres on a gradient backdrop, heavily denoised (blurred)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    a = 60 + 80 * yy / h
    for cx, cy, r in ((0.3, 0.55, 0.18), (0.68, 0.5, 0.22)):
        d = np.hypot(xx / w - cx, (yy / h - cy) * h / w * 1.33)
        shade = 230 * np.clip(1 - d / r, 0, 1) ** 0.5
        a = np.where(d < r, shade, a)
    a = _fblur(a, 4.0)
    return np.stack([a, a * 0.9, a * 0.8], axis=2)


@pytest.mark.parametrize("make", [blank_wall, dark_page, denoised_render])
def test_upscale_low_texture_warns_not_fails(tmp_path, make):
    p = _grain_jpeg(make(), str(tmp_path / f"{make.__name__}.jpg"))
    c, rep, r = upscale_level(p, tmp=tmp_path / "qa")
    assert rep["texture_share"] < 0.15, rep
    assert c["level"] != "FAIL" and r.returncode == 0, (c, rep.get("upscale_estimate"), rep.get("flat_share"))
    if rep["upscale_estimate"] >= 1.15:
        assert c["level"] == "WARN" and "too little texture" in c["msg"]


def test_low_texture_fixture_did_trip_the_old_rule(tmp_path):
    """Guard the fixture: the wall really reads as upscaled by the spectrum alone (the old false FAIL)."""
    sys.path.insert(0, SCRIPTS)
    import qa_gate
    p = _grain_jpeg(blank_wall(), str(tmp_path / "w.jpg"))
    im = Image.open(p)
    assert qa_gate.upscale_factor(im) >= 1.3 and qa_gate.flat_share(im) < 0.5
    assert qa_gate.texture_share(photo_like(1600, 1200).resize((800, 600)).resize((1600, 1200))) > 0.5
