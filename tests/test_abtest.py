# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow"]
# ///
"""Offline tests for scripts/abtest.py: blind pairs in both orders, judge templates, parsing, aggregation, sheet.
No network: judges are a local fake script or --dry-run."""
import json
import os
import shlex
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import abtest  # noqa: E402
import studio  # noqa: E402
from PIL import Image  # noqa: E402

FAKE_JUDGE = r'''
import sys
from PIL import Image
mode = sys.argv[1]
def lum(p):
    im = Image.open(p).convert("L").resize((8, 8))
    return sum(im.getdata())
x, y = lum("X.png"), lum("Y.png")
if mode == "left":
    w = "X"
else:
    w = "X" if x > y else "Y"
hi = "concept 5, hierarchy 4, type 4, colour 4, craft 5, originality 4, fit 4, scroll-stop 4, human 5"
lo = "concept 2, hierarchy 2, type 3, colour 2, craft 2, originality 2, fit 3, scroll-stop 2, human 1"
print("**X**: " + (hi if w == "X" else lo))
print("Y: " + (hi if w == "Y" else lo))
print("WINNER: " + w)
print("CONFIDENCE: high")
'''


def _arms(tmp_path, briefs=("1_poster", "2_logo")):
    """Arm B ('skill') is always the brighter image, so the brightness judge should pick B every time."""
    for arm, shade in (("A_plain", 60), ("B_skill", 200)):
        for b in briefs:
            d = tmp_path / arm / b
            d.mkdir(parents=True)
            Image.new("RGB", (80, 100), (shade, shade, shade)).save(d / "final.png")
    (tmp_path / "A_plain" / "3_only_a").mkdir()
    Image.new("RGB", (10, 10)).save(tmp_path / "A_plain" / "3_only_a" / "final.png")
    (tmp_path / "A_plain" / "1_poster" / "brief.txt").write_text("poster for a bike co-op")
    return str(tmp_path / "A_plain"), str(tmp_path / "B_skill")


def _fake(tmp_path, mode):
    p = tmp_path / "fake_judge.py"
    p.write_text(FAKE_JUDGE)
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(p))} {mode}"


def test_pairs_both_orders_and_key(tmp_path):
    a, b = _arms(tmp_path)
    out = str(tmp_path / "ab")
    key = abtest.make_pairs(a, b, out, seed=7)
    assert list(key["briefs"]) == ["1_poster", "2_logo"]  # only briefs both arms have
    assert key["briefs"]["1_poster"]["text"] == "poster for a bike co-op"
    for br, info in key["briefs"].items():
        o1, o2 = info["orders"]["o1"], info["orders"]["o2"]
        assert o1["X"] == o2["Y"] and o1["Y"] == o2["X"] and o1["X"] != o1["Y"]
        for o in ("o1", "o2"):
            for lab in "XY":
                assert os.path.exists(os.path.join(out, "pairs", br, o, f"{lab}.png"))
            assert os.path.exists(os.path.join(out, "pairs", br, o, "pair.jpg"))
    # the blind files carry no arm names
    names = [f for _, _, fs in os.walk(os.path.join(out, "pairs")) for f in fs]
    assert not any("plain" in n or "skill" in n for n in names)
    assert json.load(open(os.path.join(out, "key.json")))["seed"] == 7


def test_build_cmd_keeps_prompt_one_arg_and_drops_empty_model():
    c = abtest.build_cmd(abtest.DEFAULT_CMD, "two words 'quoted'", "Gemini 4 (High)", "/w", 100)
    assert c[c.index("-p") + 1] == "two words 'quoted'"
    assert c[c.index("--model") + 1] == "Gemini 4 (High)"
    assert "100s" in c
    c2 = abtest.build_cmd(abtest.DEFAULT_CMD, "p", "", "/w", 100)
    assert "--model" not in c2


def test_parse_reply_tolerant():
    r = abtest.parse_reply("**X:** concept 4, hierarchy 3, human 2\n**Y**: concept 5, hierarchy 5, human 5\n"
                           "**WINNER:** Y\n")
    assert r["X"] == {"concept": 4, "hierarchy": 3, "human": 2} and r["winner"] == "Y"
    r2 = abtest.parse_reply("X: concept 2, craft 2\nY: concept 4, craft 4\n")  # no WINNER line: higher mean
    assert r2["winner"] == "Y"
    assert abtest.parse_reply("I cannot see the images.")["X"] == {}


def test_dry_run_runs_nothing(tmp_path, monkeypatch):
    a, b = _arms(tmp_path)
    out = str(tmp_path / "ab")
    abtest.make_pairs(a, b, out, seed=1, sheets=False)

    def boom(*_a, **_k):
        raise AssertionError("dry-run must not run a judge")
    monkeypatch.setattr(abtest.subprocess, "run", boom)
    abtest.judge_all(out, ["gemini=Gemini 4 Neon (High)"], dry_run=True)
    files = sorted(os.listdir(os.path.join(out, "judgements", "gemini")))
    assert files == ["1_poster_o1.md", "1_poster_o2.md", "2_logo_o1.md", "2_logo_o2.md"]
    assert "DRY-RUN" in open(os.path.join(out, "judgements", "gemini", files[0])).read()
    res = abtest.aggregate(out)
    assert any("missing" in f for f in res["flags"])  # dry-run replies are never counted as scores


def test_fair_judge_agrees_across_orders(tmp_path):
    a, b = _arms(tmp_path)
    out = str(tmp_path / "ab")
    abtest.make_pairs(a, b, out, seed=3)
    abtest.judge_all(out, ["fakeA=m1"], template=_fake(tmp_path, "bright"), timeout=60)
    abtest.judge_all(out, ["fakeB=m2"], template=_fake(tmp_path, "bright"), timeout=60)
    res = abtest.aggregate(out, owner={"2_logo": "A_plain"})
    t = res["totals"]
    assert t["B_skill"]["wins"] == 8 and t["A_plain"]["wins"] == 0
    assert t["B_skill"]["avg"] > t["A_plain"]["avg"] and t["A_plain"]["human"] == 1
    assert res["briefs"]["1_poster"]["flags"] == []
    assert any("owner-overrules" in f for f in res["briefs"]["2_logo"]["flags"])
    assert set(res["judges"]) == {"fakeA", "fakeB"}
    abtest.write_report(out, res)
    sheet = abtest.render_sheet(out, res)
    assert Image.open(sheet).width >= 1400
    md = open(os.path.join(out, "results.md")).read()
    assert "fakeA = m1" in md and "owner" in md


def test_position_bias_and_judge_split_flagged(tmp_path):
    a, b = _arms(tmp_path, briefs=("1_poster",))
    out = str(tmp_path / "ab")
    abtest.make_pairs(a, b, out, seed=5, sheets=False)
    abtest.judge_all(out, ["lefty=m"], template=_fake(tmp_path, "left"), timeout=60)
    res = abtest.aggregate(out)
    fl = res["briefs"]["1_poster"]["flags"]
    assert any(f.startswith("order-flip: lefty") for f in fl)
    assert any("single judge" in f for f in res["flags"]) and any("no owner" in f for f in res["flags"])
    # a second judge that always picks A_plain in both orders -> judge-split against a fair judge
    jd = os.path.join(out, "judgements")
    key = json.load(open(os.path.join(out, "key.json")))
    for name, arm in (("fair", "B_skill"), ("contra", "A_plain")):
        os.makedirs(os.path.join(jd, name), exist_ok=True)
        for o in ("o1", "o2"):
            lab = "X" if key["briefs"]["1_poster"]["orders"][o]["X"] == arm else "Y"
            other = "Y" if lab == "X" else "X"
            open(os.path.join(jd, name, f"1_poster_{o}.md"), "w").write(
                f"{lab}: concept 5, human 5\n{other}: concept 2, human 2\nWINNER: {lab}\n")
    res2 = abtest.aggregate(out)
    assert any(f.startswith("judge-split") for f in res2["briefs"]["1_poster"]["flags"])


def test_maker_crit_family_flagged(tmp_path, capsys):
    a, b = _arms(tmp_path, briefs=("1_poster",))
    out = str(tmp_path / "ab")
    abtest.make_pairs(a, b, out, seed=1, sheets=False)
    abtest.judge_all(out, ["gemini=Gemini 4 Neon"], dry_run=True, maker_crit="gemini")
    assert "WARN" in capsys.readouterr().err
    assert json.load(open(os.path.join(out, "judges.json")))["gemini"]["independent_of_maker_crit"] is False
    res = abtest.aggregate(out)
    assert any("shares the family" in f for f in res["flags"])


def test_cli_run_and_studio_wiring(tmp_path):
    a, b = _arms(tmp_path, briefs=("1_poster",))
    out = str(tmp_path / "ab")
    rc = abtest.main(["run", a, b, "--out", out, "--seed", "2", "--judge", "x=m", "--cmd", _fake(tmp_path, "bright"),
                      "--owner", "1_poster=B_skill"])
    assert rc == 0 and os.path.exists(os.path.join(out, "results.jpg"))
    assert json.load(open(os.path.join(out, "results.json")))["owner"] == {"1_poster": "B_skill"}
    assert abtest.main(["judge", out]) == 2  # no judge given
    assert "studio.py abtest " in studio.__doc__ and studio.TOOLS["abtest"] == "abtest.py"
