"""Offline tests for scripts/logo_lab.py (explore plan, contact sheet, pick, clean/redraw, vectorize, texture,
sheet, folio, finish prompt/OCR gate) and the optional vtracer engine in scripts/vectorize.py.

Run: uv run --with pytest --with pillow --with numpy pytest tests/test_logo_lab.py -q
Needs only Pillow + numpy. The glyph-surgery test (`letter`) needs fontTools + skia-pathops and runs through
`uv run --offline` when uv has them cached; otherwise it is skipped with the reason."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import logo_lab as L  # noqa: E402


@pytest.fixture()
def tmp():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d, ignore_errors=True)


def sketch_png(path, uneven=False):
    """A ring, a bar and a slab: flats to overshoot against, a round shape, a counter."""
    im = Image.new("L", (900, 600), 236)
    d = ImageDraw.Draw(im)
    d.rectangle((80, 150, 180, 450), fill=20)
    d.ellipse((240, 150, 540, 450), fill=20)
    d.ellipse((310, 220, 470, 380), fill=236)
    d.rectangle((600, 150, 820, 230), fill=20)
    d.ellipse((700, 500, 704, 504), fill=20)  # a speck the cleanup must drop
    im = im.filter(ImageFilter.GaussianBlur(1.5))
    if uneven:
        a = np.asarray(im, np.float32) * np.linspace(0.72, 1.0, 900)[None, :]
        im = Image.fromarray(a.astype(np.uint8))
    im.save(path)
    return path


# ------------------------------------------------------------------ explore plan


BRIEF = """# Brief
## Idea seeds
- Spit-take: a mouth spitting out goo
- Bin shot: paper ball into a bin
- **Nah hand**: a wagging finger
## Other
- not a seed
"""


def test_seeds_from_brief_reads_only_the_seed_list():
    seeds = L.seeds_from_brief(BRIEF)
    assert [s[0] for s in seeds] == ["Spit-take", "Bin shot", "Nah hand"]
    assert seeds[2][1] == "a wagging finger"


def test_plan_crosses_seeds_tools_and_approaches():
    seeds = L.seeds_from_brief(BRIEF)
    plan = L.plan_explore(seeds, 48)
    assert len(plan) == 48 and [p["n"] for p in plan] == list(range(1, 49))
    assert {p["seed_id"] for p in plan} == {"A", "B", "C"}
    # every seed is drawn with several tools and approaches, not 16 near-twins
    for sid in "ABC":
        mine = [p for p in plan if p["seed_id"] == sid]
        assert len({p["tool"] for p in mine}) >= 6
        assert len({p["approach"] for p in mine}) >= 4
    assert len({(p["seed_id"], p["tool"], p["approach"]) for p in plan}) >= 40
    for p in plan:
        assert "no text" in p["prompt"] and "no letters" in p["prompt"]
    assert L.plan_explore(seeds, 48) == plan  # deterministic


def test_plan_needs_seeds():
    with pytest.raises(ValueError):
        L.plan_explore([], 4)


def test_env_file_reads_only_known_names(tmp):
    p = os.path.join(tmp, "x.env")
    open(p, "w").write("NVIDIA_API_KEY=abc\nexport HF_TOKEN='t'\nOTHER_SECRET=zzz\n# c\n")
    env = L.load_env_names(p)
    assert env == {"NVIDIA_API_KEY": "abc", "HF_TOKEN": "t"}


def test_explore_dry_run_and_human_sketches(tmp, capsys):
    brief = os.path.join(tmp, "BRIEF.md")
    open(brief, "w").write(BRIEF)
    scans = os.path.join(tmp, "scans")
    os.makedirs(scans)
    sketch_png(os.path.join(scans, "napkin.png"))
    lab = os.path.join(tmp, "lab")
    assert L.main(["explore", "--brief", brief, "--n", "6", "--out", lab, "--dry-run"]) == 0
    assert "6 sketches planned" in capsys.readouterr().out
    # human scans only (n=0): copied in first, numbered, contact sheet drawn, no generator called
    assert L.main(["explore", "--brief", brief, "--n", "0", "--out", lab, "--sketch-dir", scans,
                   "--owner", "Jed"]) == 0
    data = json.load(open(os.path.join(lab, "lab.json")))
    assert data["items"][0]["kind"] == "human-sketch" and data["items"][0]["owner"] == "Jed"
    assert len(data["items"][0]["sha256"]) == 64
    assert os.path.exists(os.path.join(lab, "contact.png"))
    assert "never ship raw" in data["rule"].lower() or "never ship" in data["rule"].lower()


def test_explore_records_generator_provenance(tmp, monkeypatch):
    brief = os.path.join(tmp, "BRIEF.md")
    open(brief, "w").write(BRIEF)
    lab = os.path.join(tmp, "lab")

    def fake_run_gen(item, out_dir, provider, model, size, env, timeout):
        dst = os.path.join(out_dir, "sketch_%02d.png" % item["n"])
        sketch_png(dst)
        return item, (dst, {"provider": "nvidia", "model": "flux.2-klein-4b", "date": "2026-12-11"}), None

    monkeypatch.setattr(L, "run_gen", fake_run_gen)
    assert L.main(["explore", "--brief", brief, "--n", "5", "--out", lab, "--jobs", "2"]) == 0
    data = json.load(open(os.path.join(lab, "lab.json")))
    assert len(data["items"]) == 5
    it = data["items"][0]
    assert it["kind"] == "ai-sketch" and it["model"] == "flux.2-klein-4b" and it["prompt"]
    sheet = Image.open(os.path.join(lab, "contact.png"))
    assert sheet.width > 1000
    # pick copies files and records picks
    assert L.main(["pick", "2", "4", "--lab", lab, "--why", "strongest silhouettes"]) == 0
    data = json.load(open(os.path.join(lab, "lab.json")))
    assert data["picks"] == [2, 4] and data["pick_notes"]["2"] == "strongest silhouettes"
    assert sorted(os.listdir(os.path.join(lab, "picks"))) == ["02.png", "04.png"]
    assert L.main(["pick", "99", "--lab", lab]) == 2
    # vectorize all picks with the built-in tracer (no optional deps)
    assert L.main(["vectorize", "--lab", lab, "--engine", "builtin"]) == 0
    assert os.path.exists(os.path.join(lab, "vectors", "02.clean.svg"))
    assert os.path.exists(os.path.join(lab, "before_after.png"))
    data = json.load(open(os.path.join(lab, "lab.json")))
    assert data["vectors"]["2"]["nodes_after"] < data["vectors"]["2"]["nodes_before"]


# ------------------------------------------------------------------ path parsing / rendering


def test_parse_path_relative_shorthand_and_arcs():
    subs = L.parse_path("m10 10 h20 v20 h-20 z M50 50 c0 10 10 10 10 0 s10 -10 10 0 q5 5 10 0 t10 0 "
                        "a5 5 0 0 1 10 0 Z")
    assert len(subs) == 2
    assert subs[0]["closed"] and subs[0]["segs"][0] == ("L", (30.0, 10.0))
    kinds = [s[0] for s in subs[1]["segs"]]
    assert kinds.count("C") >= 5
    assert subs[1]["segs"][-1][-1] == (50.0, 50.0)


def test_read_svg_applies_transforms_and_primitives():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g transform="translate(10,5) scale(2)">'
           '<rect x="1" y="1" width="4" height="4" fill="#000"/></g><circle cx="50" cy="50" r="10" fill="red"/>'
           '<path d="M0 0L1 1" fill="none"/></svg>')
    doc = L.read_svg(svg)
    assert len(doc["shapes"]) == 2
    rect = doc["shapes"][0]["subs"][0]
    assert rect["start"] == (12.0, 7.0)
    x0, y0, x1, y1 = L.bbox_subs(doc["shapes"][1]["subs"])
    assert abs(x0 - 40) < 0.05 and abs(x1 - 60) < 0.05 and abs(y1 - 60) < 0.05


def test_svg_roundtrip_render_matches():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path fill="#000" fill-rule="evenodd" '
           'd="M10 10H90V90H10Z M30 30H70V70H30Z"/></svg>')
    doc = L.read_svg(svg)
    m = L.ink_mask(doc, 100)
    assert m[20, 20] and not m[50, 50]  # counter stays open
    doc2 = L.read_svg(L.write_svg(doc))
    assert L.iou(m, L.ink_mask(doc2, 100)) > 0.99


# ------------------------------------------------------------------ clean (redraw)


def circle_doc(n=64, r=100.0, noise=0.0, seed=1):
    rng = np.random.default_rng(seed)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + 0.3
        rr = r + rng.normal(0, noise)
        pts.append((200 + rr * math.cos(a), 200 + rr * math.sin(a)))
    d = "M%f %f " % pts[0] + " ".join("L%f %f" % p for p in pts[1:]) + " Z"
    return L.read_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><path d="%s"/></svg>' % d)


def test_clean_circle_becomes_four_extrema_nodes_with_axis_handles():
    doc = circle_doc(noise=0.4)
    out, rep = L.clean_doc(doc)
    assert rep["nodes_before"] >= 60
    assert rep["nodes_after"] <= 6
    assert rep["axis_handles"] >= 0.75
    assert rep["iou_vs_input"] > 0.97
    nodes = L.to_nodes(out["shapes"][0]["subs"][0])
    ys = [n["p"][1] for n in nodes]
    assert abs(min(ys) - 100) < 2.5 and abs(max(ys) - 300) < 2.5  # nodes sit on the extrema


def test_clean_square_keeps_sharp_corners_and_exact_axis_lines():
    # a square traced with bevelled corners and wobbly sides
    pts = [(100, 102), (102, 100), (200, 100.8), (298, 100), (300, 102), (300.6, 200), (300, 298), (298, 300),
           (200, 299.4), (102, 300), (100, 298), (99.5, 200)]
    d = "M%s %s" % pts[0] + "".join(" L%s %s" % p for p in pts[1:]) + " Z"
    doc = L.read_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><path d="%s"/></svg>' % d)
    out, rep = L.clean_doc(doc)
    sub = out["shapes"][0]["subs"][0]
    assert all(s[0] == "L" for s in sub["segs"])
    assert len(sub["segs"]) == 4
    nodes = L.to_nodes(sub)
    for i in range(4):
        a, b = nodes[i]["p"], nodes[(i + 1) % 4]["p"]
        assert abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6  # exactly horizontal/vertical


def test_overshoot_pushes_round_extrema_past_flats():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200">'
           '<path d="M10 50H90V150H10Z"/>'
           '<path d="M150 100C150 72.4 172.4 50 200 50C227.6 50 250 72.4 250 100C250 127.6 227.6 150 200 150'
           'C172.4 150 150 127.6 150 100Z"/></svg>')
    doc = L.read_svg(svg)
    out, rep = L.clean_doc(doc, overshoot=3.0)
    assert rep["overshoot_moved"] == 2
    ys = [p[1] for s in out["shapes"][1]["subs"] for p in L.flatten(s)]
    assert min(ys) < 50 - 2.5 and max(ys) > 150 + 2.5
    out2, rep2 = L.clean_doc(circle_doc(), overshoot=3.0)
    assert rep2["overshoot_moved"] == 0 and "no flat" in rep2["overshoot_note"]


def test_grid_snap():
    out, _ = L.clean_doc(circle_doc(), grid=5.0)
    for n in L.to_nodes(out["shapes"][0]["subs"][0]):
        assert abs(n["p"][0] / 5 - round(n["p"][0] / 5)) < 1e-6


def test_fit_cubics_exact_on_a_true_cubic():
    ctrl = np.array([[0, 0], [0, 50], [50, 100], [100, 100]], float)
    t = np.linspace(0, 1, 60)
    pts = L._bez(ctrl, t)
    cs = L.fit_cubics(pts, np.array([0.0, 1.0]), np.array([-1.0, 0.0]), 0.2)
    assert len(cs) == 1 and np.abs(cs[0] - ctrl).max() < 1.0


# ------------------------------------------------------------------ vectorize


def test_vectorize_sketch_end_to_end(tmp):
    src = sketch_png(os.path.join(tmp, "sk.png"), uneven=True)
    out = os.path.join(tmp, "m.svg")
    assert L.main(["vectorize", src, "--out", out, "--engine", "builtin", "--overshoot", "2.5"]) == 0
    doc = L.read_svg(out)
    assert L.node_count(doc) < 40
    assert os.path.exists(os.path.join(tmp, "m.compare.png")) and os.path.exists(os.path.join(tmp, "m.raw.svg"))
    # uneven lighting did not eat the slab or open holes in it
    m = L.ink_mask(doc, 300)
    assert m.mean() > 0.12
    assert len(doc["shapes"][0]["subs"]) == 4  # bar, ring outer, ring counter, slab (speck dropped)


def test_monoline_unifies_stroke_weight():
    m = np.zeros((200, 200), bool)
    m[40:160, 30:70] = True  # thick stroke
    m[90:100, 70:180] = True  # thin stroke
    out = L.monoline(m, 16)
    rows = out[60:140, :60].sum(1)
    cols = out[:, 120:170].sum(0)
    assert abs(np.median(rows[rows > 0]) - 17) <= 4
    assert abs(np.median(cols[cols > 0]) - 17) <= 4


def test_label_counts_components():
    m = np.zeros((20, 20), bool)
    m[1:4, 1:4] = True
    m[10:15, 10:12] = True
    m[10:12, 11:18] = True
    lab, n = L.label(m)
    assert n == 2
    assert L.drop_small(m, 10).sum() == m[10:15, 10:12].sum() + m[10:12, 11:18].sum() - m[10:12, 11:12].sum()


def test_vectorize_py_engine_choices_unchanged(tmp):
    import vectorize as vz
    src = sketch_png(os.path.join(tmp, "sk.png"))
    r = vz.vectorize(src, os.path.join(tmp, "v.svg"), smooth=True, engine="builtin")
    assert r["engine"] == "builtin" and r["layers"]


def test_vectorize_py_vtracer_engine_when_installed(tmp):
    pytest.importorskip("vtracer")
    import vectorize as vz
    src = sketch_png(os.path.join(tmp, "sk.png"))
    r = vz.vectorize(src, os.path.join(tmp, "v.svg"), engine="vtracer")
    assert r["engine"] == "vtracer"
    assert L.node_count(L.read_svg(os.path.join(tmp, "v.svg"))) > 4


# ------------------------------------------------------------------ texture, sheet, folio


def test_texture_is_presentation_only_and_misregisters_layers(tmp):
    svg = os.path.join(tmp, "two.svg")
    open(svg, "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                         '<path fill="#d23a1e" d="M10 10H60V60H10Z"/><path fill="#111111" d="M40 40H90V90H40Z"/>'
                         '</svg>')
    out = os.path.join(tmp, "t.png")
    assert L.main(["texture", svg, "--out", out, "--size", "300", "--misreg", "3"]) == 0
    meta = json.load(open(os.path.join(tmp, "t.texture.json")))
    assert "presentation" in meta["kind"] and meta["misregistration_px"] == 3 and len(meta["layers"]) == 2
    a = np.asarray(Image.open(out).convert("L"), np.float32)
    assert a.std() > 20
    paper = os.path.join(tmp, "paper.jpg")
    Image.new("RGB", (64, 64), (230, 225, 210)).save(paper)
    assert L.main(["texture", svg, "--out", out, "--size", "200", "--paper", paper]) == 0
    assert json.load(open(os.path.join(tmp, "t.texture.json")))["paper"] == paper


def test_sheet_and_folio_render(tmp):
    svg = os.path.join(tmp, "m.svg")
    sketch_png(os.path.join(tmp, "sk.png"))
    L.main(["vectorize", os.path.join(tmp, "sk.png"), "--out", svg, "--engine", "builtin"])
    out = os.path.join(tmp, "sheet.png")
    assert L.main(["sheet", svg, "--out", out]) == 0
    assert Image.open(out).size == (1600, 1500)
    fo = os.path.join(tmp, "folio.png")
    assert L.main(["folio", svg, svg, "--out", fo, "--brand", "#1f3a8a", "--name", "Test"]) == 0
    im = Image.open(fo).convert("RGB")
    assert im.width > 1500
    # the hero tile is brand blue
    assert np.abs(np.asarray(im.getpixel((300, 120))) - np.array([31, 58, 138])).max() < 6


def test_construction_draws_shared_guides():
    doc = L.read_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                     '<path d="M10 10H40V90H10Z M60 10H90V90H60Z"/></svg>')
    im = L.construction(doc, 300)
    a = np.asarray(im)
    reddish = (a[..., 0] > 200) & (a[..., 1] < 190) & (a[..., 2] < 180)
    assert reddish.sum() > 300


# ------------------------------------------------------------------ finish (generator pass) and OCR gate


def test_rerender_uses_same_prompt_and_seed_and_feeds_vectorize(tmp, monkeypatch):
    lab = os.path.join(tmp, "lab")
    os.makedirs(os.path.join(lab, "sketches"))
    sketch_png(os.path.join(lab, "sketches", "sketch_05.png"))
    L.save_lab(lab, {"items": [{"n": 5, "file": "sketches/sketch_05.png", "kind": "ai-sketch", "prompt": "P",
                                "gen_seed": 7004, "seed_id": "A", "tool": "marker", "approach": "stamp"}],
                     "picks": [5]})
    seen = {}

    def fake_batch(plan, out_dir, model, size, on_done, steps=9):
        seen.update(prompt=plan[0]["prompt"], seed=plan[0]["gen_seed"], size=size)
        dst = os.path.join(out_dir, "sketch_05.png")
        sketch_png(dst)
        on_done(plan[0], dst, {"provider": "mflux (local)", "model": "z", "date": "d", "secs": 1.0})
        return 0

    monkeypatch.setattr(L, "run_mflux_batch", fake_batch)
    assert L.main(["rerender", "--lab", lab, "--size", "768x768"]) == 0
    assert seen == {"prompt": "P", "seed": 7004, "size": "768x768"}
    data = json.load(open(os.path.join(lab, "lab.json")))
    assert data["items"][0]["hi_file"] == os.path.join("picks_hi", "sketch_05.png")
    assert L.main(["vectorize", "--lab", lab, "--engine", "builtin"]) == 0
    assert os.path.exists(os.path.join(lab, "vectors", "05.clean.svg"))


def test_blank_generator_frames_are_rejected(tmp, monkeypatch):
    class R:
        returncode = 0
        stdout = ""
        stderr = ""

    def fake_run(cmd, **k):
        out = cmd[cmd.index("--out") + 1]
        Image.new("RGB", (64, 64), "black").save(os.path.join(out, "sketch_01_nvidia_x_01.jpg"))
        return R()

    monkeypatch.setattr(L.subprocess, "run", fake_run)
    item = {"n": 1, "prompt": "p", "gen_seed": 1}
    _, res, err = L.run_gen(item, tmp, "nvidia", "flux.2-klein-4b", "256x256", {}, 10)
    assert res is None and "blank" in err


def test_finish_prompt_text_rules():
    p = L.finish_prompt("1930s sign-painter line", text=None)
    assert "No text" in p and "1930s" in p
    p2 = L.finish_prompt(text="No-Slop")
    assert '"No-Slop"' in p2 and "no other words" in p2


def test_ocr_gate(tmp, monkeypatch):
    img = os.path.join(tmp, "x.png")
    Image.new("RGB", (10, 10), "white").save(img)
    monkeypatch.setattr(L.shutil, "which", lambda name: None)
    assert L.ocr_check(img, "No-Slop")[0] == "no-ocr"

    class R:
        def __init__(self, out):
            self.stdout = out

    monkeypatch.setattr(L.shutil, "which", lambda name: "/bin/tesseract")
    monkeypatch.setattr(L.subprocess, "run", lambda *a, **k: R("NO SLOP\n"))
    assert L.ocr_check(img, "No-Slop")[0] == "verified"
    monkeypatch.setattr(L.subprocess, "run", lambda *a, **k: R("N0 SL0P studo"))
    assert L.ocr_check(img, "No-Slop Studio")[0] == "mismatch"


def test_finish_calls_gen_image_with_the_pick_as_reference(tmp, monkeypatch):
    lab = os.path.join(tmp, "lab")
    os.makedirs(os.path.join(lab, "sketches"))
    sketch_png(os.path.join(lab, "sketches", "sketch_03.png"))
    L.save_lab(lab, {"items": [{"n": 3, "file": "sketches/sketch_03.png"}], "picks": [3]})
    calls = []

    class R:
        returncode = 0
        stdout = ""
        stderr = ""

    def fake_run(cmd, **k):
        calls.append(cmd)
        out = cmd[cmd.index("--out") + 1]
        sketch_png(os.path.join(out, "finish_03_agy_20261211-000000_01.png"))
        return R()

    monkeypatch.setattr(L.subprocess, "run", fake_run)
    monkeypatch.setattr(L, "ocr_check", lambda p, t: ("mismatch", "N0 SL0P"))
    assert L.main(["finish", "--lab", lab, "--provider", "agy", "--text", "No-Slop", "--variants", "1"]) == 0
    cmd = calls[0]
    assert cmd[cmd.index("--ref") + 1].endswith("sketch_03.png") and cmd[cmd.index("--provider") + 1] == "agy"
    rec = json.load(open(os.path.join(lab, "lab.json")))["finish"]["3"][0]
    assert rec["lettering"]["ocr"] == "mismatch" and rec["lettering_usable"] is False
    assert os.path.exists(os.path.join(lab, "finish_sheet.png"))


# ------------------------------------------------------------------ letter (needs fontTools + skia-pathops)


LETTER_SCRIPT = r'''
import sys, os
sys.path.insert(0, sys.argv[1])
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
import logo_lab as L

def box(pen, x0, y0, x1, y1):
    pen.moveTo((x0, y0)); pen.lineTo((x0, y1)); pen.lineTo((x1, y1)); pen.lineTo((x1, y0)); pen.closePath()

fb = FontBuilder(1000, isTTF=True)
names = [".notdef", "n", "l", "v"]
fb.setupGlyphOrder(names)
fb.setupCharacterMap({ord("n"): "n", ord("l"): "l", ord("v"): "v"})
glyphs = {}
for g in names:
    pen = TTGlyphPen(None)
    if g == "n":
        box(pen, 50, 0, 170, 500); box(pen, 380, 0, 500, 500); box(pen, 50, 380, 500, 500)
    elif g == "l":
        box(pen, 50, 0, 170, 720)
    elif g == "v":
        pen.moveTo((0, 500)); pen.lineTo((120, 500)); pen.lineTo((250, 130)); pen.lineTo((380, 500))
        pen.lineTo((500, 500)); pen.lineTo((300, 0)); pen.lineTo((200, 0)); pen.closePath()
    else:
        box(pen, 0, 0, 10, 10)
    glyphs[g] = pen.glyph()
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics({g: (560 if g != "l" else 220, 0) for g in names})
fb.setupHorizontalHeader(ascent=800, descent=-200)
fb.setupNameTable({"familyName": "T", "styleName": "R", "licenseDescription": "SIL Open Font License 1.1"})
fb.setupOS2(sCapHeight=720)
fb.setupPost()
font = os.path.join(sys.argv[2], "t.ttf")
fb.save(font)
doc, plain, rep = L.letter("nlv", font, ["join:0", "inktrap:0.4", "cut:-1:0.5:0:20"])
assert rep["licence"] == "OFL-1.1", rep
assert any(o.startswith("join 0+1") for o in rep["ops"]), rep
assert any(o.startswith("ink traps") and not o.startswith("ink traps: 0") for o in rep["ops"]), rep
# one overlap-free outline: even-odd and the union agree (no stacked font outlines)
m = L.ink_mask(doc, 400)
assert m.mean() > 0.05
print("LETTER_OK", rep["contours"], rep["nodes"])
'''


def test_letter_glyph_surgery_via_uv(tmp):
    uv = shutil.which("uv")
    if not uv:
        pytest.skip("uv not installed")
    script = os.path.join(tmp, "letter_check.py")
    open(script, "w").write(LETTER_SCRIPT)
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    r = subprocess.run([uv, "run", "--offline", "-q", "--no-project", "--with", "fonttools", "--with",
                        "skia-pathops", "--with", "pillow", "--with", "numpy", "python", script,
                        os.path.join(ROOT, "scripts"), tmp], capture_output=True, text=True, timeout=300, env=env)
    if r.returncode != 0 and ("offline" in (r.stderr or "").lower() or "no solution" in (r.stderr or "").lower()
                              or "not found in the cache" in (r.stderr or "").lower()):
        pytest.skip("fonttools/skia-pathops not cached for offline uv: %s" % r.stderr[-200:])
    assert r.returncode == 0, r.stderr[-1500:]
    assert "LETTER_OK" in r.stdout


# ------------------------------------------------------------------ clean: hairline notches at letter joins

JOIN_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200">
<path fill="#000" d="M20 40 L80 40 L80 160 L20 160 Z M79 90 L200 90 L200 110 L79 110 Z
M199.5 40 C240 40 280 70 280 100 C280 130 240 160 199.5 160 Z"/>
</svg>"""


def test_fidelity_catches_a_hairline_notch():
    a = np.zeros((200, 200), bool)
    a[40:160, 40:160] = True
    b = a.copy()
    b[40:100, 99] = False          # a 1 px cut into the ink: tiny area, broken join
    assert L.fidelity(a, a) == 1.0
    assert (b != a).sum() / a.sum() < 0.01
    assert L.fidelity(a, b) < 0.97
    c = a.copy()
    c[40:160, 40] = False          # an honest 1 px edge shift is not a notch
    assert L.fidelity(a, c) > 0.97


def test_nonzero_overlaps_render_solid(tmp):
    p = os.path.join(tmp, "join.svg")
    open(p, "w").write(JOIN_SVG)
    doc = L.read_svg(p)
    m = L.ink_mask(doc, 512, pad=0.04)
    # the bar crosses into the stem and the bowl: no white seam at either join
    ys, xs = np.nonzero(m)
    row = m[(ys.min() + ys.max()) // 2]
    first, last = np.nonzero(row)[0][[0, -1]]
    assert row[first:last + 1].all(), "seam in the overlap"


def test_clean_keeps_letter_joins_solid(tmp):
    p = os.path.join(tmp, "join.svg")
    open(p, "w").write(JOIN_SVG)
    doc = L.read_svg(p)
    out, rep = L.clean_doc(doc)
    assert rep["hairline_px"] < L.HAIRLINE_PX and rep["fidelity_1px"] >= 0.97, rep
    a, b = L.ink_mask(doc, 512, pad=0.04), L.ink_mask(out, 512, pad=0.04)
    assert (a & ~b).sum() < 20
    o = os.path.join(tmp, "join.clean.svg")
    L.write_svg(out, o)
    assert 'fill-rule="nonzero"' in open(o).read()
    # forcing even-odd (the old behaviour) cuts the joins, and fidelity now says so
    forced = {"viewbox": out["viewbox"], "shapes": [dict(sh, rule="evenodd") for sh in out["shapes"]]}
    assert L.fidelity(a, L.ink_mask(forced, 512, pad=0.04)) < 0.97
