# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest"]
# ///
"""Offline tests for the external-crit rule in studio.py status and the crit-external helper (agy mocked)."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import studio  # noqa: E402

SHOWCASE = os.path.join(HERE, "..", "docs", "showcase")
ALL4 = "concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4"


def rnd(n, scores=ALL4, header="2026-12-11 · out/hero.png", extra=""):
    return f"\n## Round {n} · {header}\n{extra}Scores: {scores}\nBeat-the-ref: better than ref 2 at contrast\n"


EXT_LOW = rnd("2x", ALL4.replace("craft 4", "craft 2").replace("type 4", "type 3"),
              header="external, Gemini via agy · its scores, not ours")


# ---------------------------------------------------------------- detection

@pytest.mark.parametrize("header,extra,maker,want", [
    ("external, cross-family (Gemini via `agy`) · its scores, not ours", "", None, True),
    ("2026-12-11 · EXTERNAL crit 4 (Gemini)", "", None, True),
    ("2026-12-11 · reel v5c final · maker round, capped at external + 1 per critique.md", "", None, False),
    ("2026-12-11 · out/hero.png", "Reviewer: Gemini 3 Pro via agy\n", None, True),
    ("2026-12-11 · out/hero.png", "Reviewer: owner\n", None, True),
    ("2026-12-11 · out/hero.png", "Reviewer: self\n", None, False),
    ("2026-12-11 · out/hero.png", "Reviewer: Claude subagent\n", "claude", False),
    ("2026-12-11 · out/hero.png", "", None, False),
])
def test_is_external_round(header, extra, maker, want):
    assert studio.is_external_round(rnd(1, header=header, extra=extra), maker) is want


# ---------------------------------------------------------------- check_crit

def test_s_behaviour_unchanged_without_external():
    two = rnd(1) + rnd(2)
    assert studio.check_crit(two, 1) == ("PASS", "2 rounds, min 4")
    # S ignores external caps even when an external round is present
    assert studio.check_crit(rnd(1) + EXT_LOW + rnd(3), 1)[0] == "PASS"


def test_m_needs_an_external_round():
    st, detail = studio.check_crit(rnd(1) + rnd(2), 2, need_external=True)
    assert st == "FAIL" and "no external round" in detail


def test_own_scores_capped_at_external_plus_one():
    st, detail = studio.check_crit(rnd(1) + EXT_LOW + rnd(3), 2, need_external=True)
    assert st == "FAIL"
    assert "lowest score 3" in detail and "craft 3" in detail
    assert "capped at external+1" in detail and "craft 4->3 (external 2)" in detail
    assert "type 4" not in detail.split("capped")[1]  # type: external 3, own 4 = within +1, not capped


def test_cap_passes_when_external_supports_it():
    ext = rnd("2x", ALL4.replace("craft 4", "craft 3"), header="external, Gemini")
    st, detail = studio.check_crit(rnd(1) + ext + rnd(3), 2, need_external=True)
    assert st == "PASS" and "1 external" in detail and "capped" not in detail


def test_cap_uses_latest_external_and_last_round_external_counts_as_is():
    early = rnd("1x", ALL4.replace("craft 4", "craft 1"), header="external, Gemini")
    later = rnd("2x", ALL4.replace("craft 4", "craft 3"), header="external, Gemini")
    assert studio.check_crit(early + later + rnd(3), 2, need_external=True)[0] == "PASS"
    # last round external with all 4s: it is the gate, no cap
    assert studio.check_crit(rnd(1) + rnd("2x", header="external, Gemini"), 2, need_external=True)[0] == "PASS"
    # last round external with a 2: fails on its own scores
    st, d = studio.check_crit(rnd(1) + EXT_LOW, 2, need_external=True)
    assert st == "FAIL" and "craft 2" in d and "capped" not in d


def test_cap_by_reviewer_line_and_maker_round_not_external():
    ext = rnd(2, ALL4.replace("fit 4", "fit 2"), extra="Reviewer: Gemini 3 via agy\n")
    maker = rnd(3, header="maker round, capped at external + 1")
    st, d = studio.check_crit(rnd(1) + ext + maker, 2, need_external=True)
    assert st == "FAIL" and "fit 4->3 (external 2)" in d


# ---------------------------------------------------------------- job_status

def _job(tmp_path, size, public=None, crit=""):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", size])
    if public is not None:
        job = json.loads((d / "job.json").read_text())
        job["public"] = public
        (d / "job.json").write_text(json.dumps(job))
    with open(d / "CRIT.md", "a") as f:
        f.write(crit)
    return d


def _crit_row(d):
    return {r[0]: r for r in studio.job_status(str(d))[0]}["9 crit"]


def test_job_status_s_unchanged(tmp_path):
    assert _crit_row(_job(tmp_path, "S", crit=rnd(1)))[1] == "PASS"


def test_job_status_s_public_needs_external(tmp_path):
    row = _crit_row(_job(tmp_path, "S", public=True, crit=rnd(1)))
    assert row[1] == "FAIL" and "no external round" in row[2]


@pytest.mark.parametrize("size", ["M", "L"])
def test_job_status_ml(tmp_path, size):
    d = _job(tmp_path, size, crit=rnd(1) + rnd(2))
    assert "no external round" in _crit_row(d)[2]
    with open(d / "CRIT.md", "a") as f:
        f.write(EXT_LOW + rnd(4))
    row = _crit_row(d)
    assert row[1] == "FAIL" and "craft 4->3" in row[2]


def test_needs_external():
    assert studio.needs_external({}) is True  # size defaults to M
    assert studio.needs_external({"size": "S"}) is False
    assert studio.needs_external({"size": "XS", "public": "true"}) is True


# ---------------------------------------------------------------- showcase logs (read-only copies)

@pytest.mark.parametrize("job,want_ext,capped", [
    ("hotline", 0, False), ("kombi", 0, False), ("moonfield", 0, False), ("slabcast", 0, False),
    ("samchan", 4, True), ("tidewell", 5, False),
])
def test_showcase_logs(tmp_path, job, want_ext, capped):
    src = os.path.join(SHOWCASE, job, "CRIT.md")
    if not os.path.exists(src):
        pytest.skip("showcase not present")
    text = open(src, encoding="utf-8").read()
    rounds = studio.crit_rounds(text)
    assert sum(studio.is_external_round(r) for r in rounds) == want_ext
    st, detail = studio.check_crit(text, 2, need_external=True)
    assert st == "FAIL"
    assert ("capped at external+1" in detail) is capped
    assert studio.check_crit(text, 2) == studio.check_crit(text, 2, need_external=False)  # old path intact


# ---------------------------------------------------------------- crit-external

REPLY = """The worst three problems:
1. craft: the shadow edge at bottom left.
**Scores:** concept 4 · hierarchy 3 · type 2 · colour 4 · space 3 · craft 2 · originality 3 · fit 3 · scroll-stop 3 · reach n/a
Beat-the-ref: none named
"""


def _ext_job(tmp_path):
    d = _job(tmp_path, "M", crit=rnd(1) + rnd(2))
    (d / "out" / "hero.png").write_bytes(b"png")
    (d / "BRIEF.md").write_text("- **Audience:** Bangkok commuters on phones\n- **Proposition:** tarp as map\n")
    return d


def test_prompt_follows_critique_template(tmp_path):
    d = _ext_job(tmp_path)
    p = studio.build_external_prompt(str(d), ["hero.png"], ["r1.jpg"], market="Bangkok", language="Thai")
    assert "strict senior art director in Bangkok" in p and "Bangkok commuters on phones" in p
    assert "Brief: tarp as map" in p and "Files: hero.png" in p and "r1.jpg" in p and "native Thai" in p
    assert "Squint" in p or "squint" in p  # anchors pasted from critique.md
    assert "<market>" not in p and "<paste the anchors>" not in p and "Scores: concept N" in p
    assert "min 4" not in p and "Beat-the-ref: better than ref 2" not in p  # no maker scores leak


def test_parse_external_reply():
    s, b = studio.parse_external_reply(REPLY)
    assert s.startswith("concept 4 · hierarchy 3 · type 2") and s.endswith("reach n/a")
    assert b == "none named"
    assert studio.parse_external_reply("looks fine")[0] is None


def test_crit_external_runs_agy_and_logs(tmp_path, monkeypatch):
    d = _ext_job(tmp_path)
    calls = []

    def fake_run(cmd, **kw):
        calls.append((cmd, kw))
        assert os.listdir(kw["cwd"]) == ["hero.png"]  # cold room: no CRIT.md
        return subprocess.CompletedProcess(cmd, 0, stdout=REPLY, stderr="")

    monkeypatch.setattr(studio, "find_agy", lambda: "/fake/agy")
    monkeypatch.setattr(studio.subprocess, "run", fake_run)
    assert studio.cmd_crit_external([str(d), "--image", str(d / "out" / "hero.png")]) == 0
    cmd, kw = calls[0]
    assert cmd[:2] == ["/fake/agy", "-p"] and "--dangerously-skip-permissions" in cmd
    assert kw["stdin"] == subprocess.DEVNULL
    saved = (d / "qa" / "external_crit_r1.md").read_text()
    assert "## Reply (verbatim)" in saved and "shadow edge" in saved
    crit = (d / "CRIT.md").read_text()
    assert "## Round 3 · " in crit and "external, Gemini via agy" in crit and "Reply: qa/external_crit_r1.md" in crit
    rounds = studio.crit_rounds(crit)
    assert studio.is_external_round(rounds[-1])
    row = _crit_row(d)
    assert row[1] == "FAIL" and "craft 2" in row[2]  # the external round is now the last round
    # a second run numbers r2 and round 4
    assert studio.cmd_crit_external([str(d), "--image", str(d / "out" / "hero.png")]) == 0
    assert (d / "qa" / "external_crit_r2.md").exists() and "## Round 4 · " in (d / "CRIT.md").read_text()


def test_crit_external_without_agy_prints_prompt(tmp_path, monkeypatch, capsys):
    d = _ext_job(tmp_path)
    before = (d / "CRIT.md").read_text()
    monkeypatch.setattr(studio, "find_agy", lambda: None)
    monkeypatch.setattr(studio.subprocess, "run", lambda *a, **k: pytest.fail("must not run"))
    assert studio.cmd_crit_external([str(d), "--image", str(d / "out" / "hero.png")]) == 0
    out = capsys.readouterr()
    assert "strict senior art director" in out.out and "agy not found" in out.err
    assert (d / "CRIT.md").read_text() == before and not (d / "qa" / "external_crit_r1.md").exists()


def test_crit_external_unreadable_reply_saves_but_does_not_log(tmp_path, monkeypatch):
    d = _ext_job(tmp_path)
    before = (d / "CRIT.md").read_text()
    monkeypatch.setattr(studio, "find_agy", lambda: "/fake/agy")
    monkeypatch.setattr(studio.subprocess, "run",
                        lambda cmd, **k: subprocess.CompletedProcess(cmd, 0, stdout="no scores here", stderr=""))
    assert studio.cmd_crit_external([str(d), "--image", str(d / "out" / "hero.png")]) == 1
    assert (d / "qa" / "external_crit_r1.md").exists() and (d / "CRIT.md").read_text() == before


def test_crit_external_timeout_and_missing_file(tmp_path, monkeypatch):
    d = _ext_job(tmp_path)
    assert studio.cmd_crit_external([str(d), "--image", str(d / "out" / "nope.png")]) == 2

    def boom(cmd, **k):
        raise subprocess.TimeoutExpired(cmd, 1)

    monkeypatch.setattr(studio, "find_agy", lambda: "/fake/agy")
    monkeypatch.setattr(studio.subprocess, "run", boom)
    assert studio.cmd_crit_external([str(d), "--image", str(d / "out" / "hero.png"), "--timeout", "1"]) == 1


def test_main_routes_crit_external(monkeypatch):
    seen = []
    monkeypatch.setattr(studio, "cmd_crit_external", lambda argv: seen.append(argv) or 0)
    monkeypatch.setattr(sys, "argv", ["studio.py", "crit-external", "job", "--image", "x.png"])
    assert studio.main() == 0 and seen == [["job", "--image", "x.png"]]



# ---------------------------------------------------------------- crit line 11: benchmark

def test_external_prompt_asks_for_benchmark(tmp_path):
    d = _ext_job(tmp_path)
    p = studio.build_external_prompt(str(d), ["hero.png"], [], market="Bangkok")
    scores_line = next(l for l in p.splitlines() if l.startswith("Scores: concept N"))
    assert "benchmark N" in scores_line and "reach N" in scores_line


def test_external_prompt_fallback_template_has_benchmark(tmp_path, monkeypatch):
    d = _ext_job(tmp_path)
    monkeypatch.setattr(studio, "ROOT", str(tmp_path / "no-repo"))  # critique.md absent -> built-in shape
    p = studio.build_external_prompt(str(d), ["hero.png"], [])
    assert "scroll-stop, reach (n/a if not social), benchmark" in p


def test_benchmark_line_parses_and_stays_optional():
    reply = "Worst: x\nScores: concept 4 · type 4 · reach n/a · benchmark 3\nBeat-the-ref: worse than ref 1\n"
    s, _ = studio.parse_external_reply(reply)
    assert "benchmark 3" in s
    with_b = "## Round 1 · x\nScores: concept 4 · type 4 · benchmark 4\nBeat-the-ref: better than ref 1\n"
    without = "## Round 1 · x\nScores: concept 4 · type 4\nBeat-the-ref: better than ref 1\n"
    assert studio.check_crit(with_b, 1)[0] == "PASS"
    assert studio.check_crit(without, 1)[0] == "PASS"  # older rounds have no benchmark line
    low = with_b.replace("benchmark 4", "benchmark 2")
    st, detail = studio.check_crit(low, 1)
    assert st == "FAIL" and "benchmark 2" in detail
