# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow"]
# ///
"""Tests for scripts/video_qa.py and scripts/sheet.py on synthetic ffmpeg videos.

Run:  uv run --with pytest --with pillow pytest tests/test_video_qa.py -q
Skips everything when ffmpeg/ffprobe are missing.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
QA = os.path.join(SCRIPTS, "video_qa.py")
SHEET = os.path.join(SCRIPTS, "sheet.py")

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
                                reason="ffmpeg/ffprobe not installed")


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


@pytest.fixture(scope="module")
def vids(tmp_path_factory):
    d = tmp_path_factory.mktemp("vids")
    good = str(d / "good.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=6",
       "-f", "lavfi", "-i", "sine=f=440:d=6,aformat=channel_layouts=stereo",
       "-af", "loudnorm=I=-14:TP=-2:LRA=7", "-ar", "48000",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", good)
    bad = str(d / "bad.mp4")  # black open, letterboxed 16:9 in 9:16, frozen tail, near-silent audio
    ff("-f", "lavfi", "-i", "color=black:s=1080x1920:r=30:d=1",
       "-f", "lavfi", "-i", "testsrc2=s=1080x608:r=30:d=3",
       "-f", "lavfi", "-i", "sine=f=440:d=8",
       "-filter_complex",
       "[1:v]pad=1080:1920:0:656:black,tpad=stop_mode=clone:stop_duration=4,setsar=1[lb];"
       "[0:v][lb]concat=n=2:v=1:a=0[v];[2:a]volume=-30dB[a]",
       "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", bad)
    # loud audio: ffmpeg sine peaks at 1/8 (-18 dBFS), +18 dB puts it at full scale
    ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4",
       "-f", "lavfi", "-i", "sine=f=440:d=4", "-af", "volume=18dB",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-shortest", str(d / "hot.mov"))
    silent = str(d / "silent.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=s=720x1280:r=24:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", silent)
    return {"good": good, "bad": bad, "hot": str(d / "hot.mov"), "silent": silent, "dir": str(d)}


def qa(video, out, *extra):
    r = subprocess.run([sys.executable, QA, video, "--out", out, *extra], capture_output=True, text=True)
    with open(os.path.join(out, "video_qa.json")) as f:
        rep = json.load(f)
    assert os.path.exists(os.path.join(out, "video_qa.md"))
    for c in rep["checks"]:
        assert c["status"] in ("PASS", "WARN", "FAIL")
    return r.returncode, rep, {c["check"]: c["status"] for c in rep["checks"]}


def test_good_reel_passes(vids, tmp_path):
    code, rep, st = qa(vids["good"], str(tmp_path / "q"), "--target", "reels", "--no-ocr")
    assert code == 0, rep
    assert rep["overall"] == "PASS"
    assert abs(rep["info"]["lufs"] - -14.0) <= 1.5
    assert st["borders"] == "PASS" and st["black"] == "PASS" and st["freeze"] == "PASS"


def test_bad_reel_fails_each_gate(vids, tmp_path):
    code, rep, st = qa(vids["bad"], str(tmp_path / "q"), "--no-ocr")
    assert code == 1
    assert st["borders"] == "FAIL"
    assert st["black"] == "FAIL"
    assert st["freeze"] in ("WARN", "FAIL")
    assert st["loudness"] == "FAIL"


def test_true_peak_fails_when_hot(vids, tmp_path):
    code, rep, st = qa(vids["hot"], str(tmp_path / "q"), "--no-ocr")
    assert st["true-peak"] == "FAIL"
    assert code == 1


def test_silent_low_res(vids, tmp_path):
    code, rep, st = qa(vids["silent"], str(tmp_path / "q"), "--no-ocr")
    assert st["audio"] == "FAIL" and st["resolution"] == "WARN" and st["fps"] == "WARN"
    assert {s["check"] for s in rep["skipped"]} >= {"loudness", "true-peak"}
    code2, _, st2 = qa(vids["silent"], str(tmp_path / "q2"), "--no-ocr", "--allow-silent")
    assert st2["audio"] == "WARN"


def test_wrong_aspect_for_target(vids, tmp_path):
    code, rep, st = qa(vids["good"], str(tmp_path / "q"), "--target", "youtube", "--no-ocr")
    assert st["resolution"] == "FAIL" and code == 1


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")
def test_frame0_text_flagged(vids, tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (1080, 1920), (240, 236, 226))
    dr = ImageDraw.Draw(img)
    try:
        f = ImageFont.load_default(size=72)
    except TypeError:
        pytest.skip("Pillow too old for sized default font")
    # 12 words, first line in the top UI zone
    for i, line in enumerate(["THIS HOOK HAS", "FAR TOO MANY", "WORDS TO READ", "IN ONE SECOND"]):
        dr.text((120, 60 + i * 140), line, fill=(20, 20, 20), font=f)
    png = str(tmp_path / "f0.png")
    img.save(png)
    vid = str(tmp_path / "text.mp4")
    ff("-loop", "1", "-t", "2", "-i", png, "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=2",
       "-filter_complex", "[0:v]fps=30,format=yuv420p[a];[1:v]format=yuv420p[b];[a][b]concat=n=2:v=1[v]",
       "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", vid)
    code, rep, st = qa(vid, str(tmp_path / "q"), "--allow-silent")
    assert st["frame0-text"] == "WARN", rep


def test_sheet_video_and_images(vids, tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image
    out = str(tmp_path / "s.png")
    r = subprocess.run([sys.executable, SHEET, vids["good"], "--frames", "6", "--out", out],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    with Image.open(out) as im:
        assert im.width > 360 and im.height > 300
    r = subprocess.run([sys.executable, SHEET, vids["good"], "--fps", "native", "--start", "1", "--end", "1.2",
                        "--out", str(tmp_path / "n.png")], capture_output=True, text=True)
    assert r.returncode == 0 and "(6 tiles" in r.stdout, r.stdout + r.stderr
    imgs = tmp_path / "imgs"
    imgs.mkdir()
    for i in range(3):
        Image.new("RGB", (200, 300), (i * 60, 80, 120)).save(str(imgs / ("p%d.png" % i)))
    r = subprocess.run([sys.executable, SHEET, str(imgs), "--out", str(tmp_path / "i.png")],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "(3 tiles" in r.stdout, r.stdout + r.stderr


# ---------------------------------------------------------------- stories + Spotify Canvas targets

def _wave(path, dur, period, size="720x1280", audio=False):
    """A drifting sine pattern; it loops seamlessly when dur is a multiple of period."""
    small = "72x128" if size == "720x1280" else "108x192"
    args = ["-f", "lavfi", "-i",
            f"color=gray:s={small}:r=30:d={dur},format=gray,"
            f"geq=lum='128+90*sin(2*PI*(X/24+T/{period}))',scale={size.replace('x', ':')},format=yuv420p"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=f=440:d={dur}", "-c:a", "aac", "-shortest"]
    ff(*args, "-c:v", "libx264", "-pix_fmt", "yuv420p", path)
    return path


@pytest.fixture(scope="module")
def canv(tmp_path_factory):
    d = tmp_path_factory.mktemp("canvas")
    return {"loop": _wave(str(d / "loop.mp4"), 6, 3), "jump": _wave(str(d / "jump.mp4"), 6, 14),
            "audio": _wave(str(d / "audio.mp4"), 6, 3, audio=True), "long": _wave(str(d / "long.mp4"), 10, 5),
            "short": _wave(str(d / "short.mp4"), 2, 1),
            "story": _wave(str(d / "story.mp4"), 5, 5, size="1080x1920")}


def test_canvas_seamless_loop_passes(canv, tmp_path):
    code, rep, st = qa(canv["loop"], str(tmp_path / "q"), "--target", "canvas", "--no-ocr")
    assert rep["target_size"] == "720x1280"
    assert st["audio"] == "PASS" and st["duration"] == "PASS" and st["loop-seam"] == "PASS", rep
    assert st["resolution"] == "PASS" and code == 0, rep


def test_canvas_loop_jump_audio_and_duration_fail(canv, tmp_path):
    _, rep, st = qa(canv["jump"], str(tmp_path / "j"), "--target", "canvas", "--no-ocr")
    assert st["loop-seam"] in ("WARN", "FAIL") and rep["info"]["loop_seam"]["ratio"] > 2, rep
    code, _, st = qa(canv["audio"], str(tmp_path / "a"), "--target", "canvas", "--no-ocr")
    assert st["audio"] == "FAIL" and code == 1
    for k in ("long", "short"):
        code, _, st = qa(canv[k], str(tmp_path / k), "--target", "canvas", "--no-ocr")
        assert st["duration"] == "FAIL" and code == 1, k


def test_stories_may_be_silent(canv, tmp_path):
    code, rep, st = qa(canv["story"], str(tmp_path / "s"), "--target", "stories", "--no-ocr")
    assert st["audio"] == "PASS" and "loop-seam" not in st and code == 0, rep
    assert rep["target_size"] == "1080x1920"
