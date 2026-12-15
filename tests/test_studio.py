# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy"]
# ///
"""Offline tests for scripts/studio.py: job scaffolding, the loop checker and the qa router."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import studio  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated(tmp_path_factory, monkeypatch):
    """Never touch the machine's real slop banks, and never sit in the real load brake."""
    monkeypatch.setenv("NO_SLOP_CACHE", str(tmp_path_factory.mktemp("nocache")))
    monkeypatch.setenv("NSS_LOAD_MAX", "0")

CRIT_ROUND = ("\n## Round {n} · 2026-12-11 · out/hero.png\n"
              "Scores: concept 4 · hierarchy 5 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · "
              "scroll-stop 4 · reach n/a\nBeat-the-ref: better than ref 2 at contrast\n")


def _fill(path):
    text = open(path).read()
    open(path, "w").write(studio.FILL_RE.sub("x" * 12, text))


def _steps(d):
    rows, ok = studio.job_status(str(d))
    return {r[0]: (r[1], r[2]) for r in rows}, ok


def _ready_job(tmp_path, size="S", n_refs=5):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", size])
    _fill(d / "BRIEF.md")
    _fill(d / "DIRECTIONS.md")
    refs = []
    for i in range(n_refs):
        (d / "refs" / f"{i}.jpg").write_bytes(b"x")
        refs.append({"file": f"{i}.jpg", "source": ["Met", "Openverse", "Smithsonian", "Wikimedia"][i % 4],
                     "lesson": "grid", "group": "Avoid" if i == 0 else "Steal"})
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    (d / "board.png").write_bytes(b"x")
    (d / "RESEARCH.md").write_text(research_md(8 if size in ("M", "L") else 3, 3 if size in ("M", "L") else 1))
    return d


def research_md(n_links, n_domains, insights="Winners keep one idea per frame.", uses="We take the cropping."):
    doms = ["www.itsnicethat.com", "fontsinuse.com", "www.behance.net", "dribbble.com", "www.awwwards.com"]
    works = "\n".join(f"- Work {i}: https://{doms[i % n_domains]}/work/{i} (why it is renowned)"
                      for i in range(n_links))
    return (f"# Niche research\n\n## Best work\n{works}\n\n## Insights\n{insights}\n\n"
            f"## How this brief uses it\n{uses}\n")


def test_init_creates_job(tmp_path):
    d = tmp_path / "job"
    assert studio.cmd_init([str(d), "--size", "S"]) == 0
    for rel in ("BRIEF.md", "DIRECTIONS.md", "CRIT.md", "refs/refs.json", "provenance.json", "job.json", "out", "qa"):
        assert (d / rel).exists(), rel
    steps, ok = _steps(d)
    assert not ok
    assert steps["1 brief"][0] == "FAIL"


def test_init_print_keys_land_in_job_json(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S", "--print-size", "210x297 mm", "--bleed", "3", "--process", "riso"])
    job = json.loads((d / "job.json").read_text())
    assert job["print_size"] == "210x297 mm" and job["bleed"] == 3 and job["process"] == "riso"


def test_placeholders_only_match_the_template_marker():
    text = ("Viewer: <model-viewer> in a <div>, docs at <https://example.com/a>, contact Sam <sam@x.co>.\n"
            "<!-- <<fill: in a comment>> -->\n")
    assert studio._placeholders(text) == []
    assert studio._placeholders("- **Audience:** <<fill: who exactly>>") == ["<<fill: who exactly>>"]
    assert studio._placeholders("- Palette tokens: <<fill>>") == ["<<fill>>"]
    total, filled = studio.count_directions(studio.DIRECTION_BLOCK.format(n=1).replace("<<fill: name>>", "Ink"))
    assert (total, filled) == (1, 0)  # bare <<fill>> fields still unfilled
    assert studio._placeholders(studio.BRIEF.format(name="n", size="S", brand="b"))  # template is unfilled


def test_synthetic_refs_do_not_count(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S"])
    refs = []
    for i in range(6):
        f = d / "refs" / f"{i:02d}.jpg"
        f.write_bytes(b"x")
        refs.append({"file": f.name, "source": "Openverse", "lesson": "l", "kind": "synthetic"})
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    assert _steps(d)[0]["3 refs"][0] == "FAIL"
    for r in refs:
        r["kind"] = "real"
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    assert _steps(d)[0]["3 refs"][0] == "PASS"


def test_full_pass_and_stale_report(tmp_path):
    d = _ready_job(tmp_path)
    out = d / "out" / "hero.png"
    out.write_bytes(b"x")
    os.utime(out, (1000, 1000))
    (d / "qa" / "qa_report.json").write_text(json.dumps([{"file": "hero.png", "checks": [{"level": "PASS"}]}]))
    with open(d / "CRIT.md", "a") as f:
        f.write(CRIT_ROUND.format(n=1))
    steps, ok = _steps(d)
    assert ok, steps
    # output newer than report -> stale. Set an explicit later time: Linux stamps files from a coarse clock, so
    # utime(None) right after writing the report can give the same mtime and the output would not look newer.
    later = os.path.getmtime(d / "qa" / "qa_report.json") + 10
    os.utime(out, (later, later))
    steps, ok = _steps(d)
    assert not ok and steps["8 QA gate"][0] == "FAIL"


def test_passing_video_report_is_not_a_fail(tmp_path):
    """video_qa.json always has a "FAIL" key in counts; only the overall verdict may fail the gate."""
    d = _ready_job(tmp_path)
    vid = d / "out" / "reel.mp4"
    vid.write_bytes(b"x")
    os.utime(vid, (1000, 1000))
    single = {"file": str(vid), "overall": "PASS", "counts": {"PASS": 9, "WARN": 1, "FAIL": 0},
              "checks": [{"id": "loudness", "status": "PASS"}]}
    (d / "qa" / "video_qa.json").write_text(json.dumps(single))
    with open(d / "CRIT.md", "a") as f:
        f.write(CRIT_ROUND.format(n=1))
    steps, ok = _steps(d)
    assert steps["8 QA gate"][0] == "PASS", steps["8 QA gate"]
    assert ok
    # aggregated multi-video report: one failing video fails the gate
    agg = studio.aggregate_video([dict(single), dict(single, overall="FAIL")], str(d / "qa"))
    assert agg["overall"] == "FAIL" and agg["counts"]["FAIL"] == 1
    os.utime(vid, (1000, 1000))
    steps, _ = _steps(d)
    assert steps["8 QA gate"][0] == "FAIL" and "video: 1 FAIL" in steps["8 QA gate"][1]


def test_image_report_counts_fail_levels_not_text(tmp_path):
    d = _ready_job(tmp_path)
    (d / "out" / "hero.png").write_bytes(b"x")
    os.utime(d / "out" / "hero.png", (1000, 1000))
    rep = [{"file": "hero.png", "checks": [{"check": "upscale", "level": "PASS", "msg": "no FAIL here"},
                                           {"check": "violet", "level": "WARN", "msg": "\"FAIL\" in a message"}]}]
    (d / "qa" / "qa_report.json").write_text(json.dumps(rep))
    assert _steps(d)[0]["8 QA gate"][0] == "PASS"
    rep[0]["checks"].append({"check": "resolution", "level": "FAIL", "msg": "small"})
    (d / "qa" / "qa_report.json").write_text(json.dumps(rep))
    assert _steps(d)[0]["8 QA gate"][0] == "FAIL"


def test_uncovered_media_fails_and_svg_pdf_html_count(tmp_path):
    d = _ready_job(tmp_path)
    for n in ("logo.svg", "poster.pdf", "page.html"):
        (d / "out" / n).write_text("x")
        os.utime(d / "out" / n, (1000, 1000))
    steps, _ = _steps(d)
    assert steps["7 make"] == ("PASS", "3 deliverables in out/")
    (d / "qa" / "type_audit.json").write_text(json.dumps({"status": "WARN", "warn": 1, "findings": []}))
    assert _steps(d)[0]["8 QA gate"][0] == "PASS"
    (d / "out" / "reel.mp4").write_bytes(b"x")
    os.utime(d / "out" / "reel.mp4", (1000, 1000))
    steps, _ = _steps(d)
    assert steps["8 QA gate"][0] == "FAIL" and "no report for videos" in steps["8 QA gate"][1]


def test_print_report_verdict_is_read(tmp_path):
    d = _ready_job(tmp_path)
    (d / "out" / "poster.pdf").write_text("x")
    os.utime(d / "out" / "poster.pdf", (1000, 1000))
    (d / "qa" / "print_check_poster.json").write_text(json.dumps({"verdict": "FAIL", "checks": []}))
    assert _steps(d)[0]["8 QA gate"][0] == "FAIL"
    (d / "qa" / "print_check_poster.json").write_text(json.dumps({"verdict": "WARN", "checks": []}))
    assert _steps(d)[0]["8 QA gate"][0] == "PASS"


def test_crit_rules():
    good = CRIT_ROUND.format(n=1) + CRIT_ROUND.format(n=2)
    assert studio.check_crit(good, 2)[0] == "PASS"
    # Beat-the-ref must be in every round, not once anywhere
    no_beat = CRIT_ROUND.format(n=1) + CRIT_ROUND.format(n=2).replace("Beat-the-ref: better than ref 2 at contrast", "")
    st, detail = studio.check_crit(no_beat, 2)
    assert st == "FAIL" and "round 2" in detail
    # an aside digit is not a score; real low score and out-of-range scores fail
    assert studio.parse_scores(" concept 4 · type 5 (see fig 2) · reach n/a") == ([("concept", 4), ("type", 5)], [])
    pairs, bad = studio.parse_scores(" concept 4 · type 6 · craft 0")
    assert pairs == [("concept", 4)] and len(bad) == 2
    low = CRIT_ROUND.format(n=1).replace("type 4", "type 3")
    st, detail = studio.check_crit(low, 1)
    assert st == "FAIL" and "lowest score 3" in detail and "type 3" in detail
    # rounds without '## Round' headings: each Scores line starts a round
    flat = "Scores: concept 4 · type 4\nBeat-the-ref: x\nScores: concept 5 · type 4\n"
    st, detail = studio.check_crit(flat, 2)
    assert st == "FAIL" and "round 2" in detail


def test_low_crit_score_blocks(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "M"])
    with open(d / "CRIT.md", "a") as f:
        f.write("\nScores: concept 5 · type 3\nBeat-the-ref: x\n")
    detail = _steps(d)[0]["9 crit"][1]
    assert "lowest score 3" in detail and "1/2 rounds" in detail


def test_direction_counts_by_size(tmp_path):
    d = tmp_path / "s"
    studio.cmd_init([str(d), "--size", "S"])
    assert _steps(d)[0]["6 directions"][0] == "FAIL"  # S needs one filled direction
    _fill(d / "DIRECTIONS.md")
    assert _steps(d)[0]["6 directions"][0] == "PASS"
    xs = tmp_path / "xs"
    studio.cmd_init([str(xs), "--size", "XS"])
    assert _steps(xs)[0]["6 directions"][0] == "SKIP"


def test_l_needs_three_directions_and_a_teardown(tmp_path):
    d = tmp_path / "l"
    studio.cmd_init([str(d), "--size", "L"])
    assert (d / "TEARDOWN.md").exists()
    two = "# Directions\n\n" + "\n".join(
        studio.DIRECTION_BLOCK.format(n=i + 1) for i in range(2))
    (d / "DIRECTIONS.md").write_text(two)
    _fill(d / "DIRECTIONS.md")
    st, detail = _steps(d)[0]["6 directions"]
    assert st == "FAIL" and "2/3" in detail and "teardown" in detail
    (d / "DIRECTIONS.md").write_text(two + "\n" + studio.DIRECTION_BLOCK.format(n=3))
    _fill(d / "DIRECTIONS.md")
    st, detail = _steps(d)[0]["6 directions"]
    assert st == "FAIL" and "teardown" in detail
    _fill(d / "TEARDOWN.md")
    assert _steps(d)[0]["6 directions"][0] == "PASS"
    # or: the brief names competitors and there is no TEARDOWN.md
    os.remove(d / "TEARDOWN.md")
    assert _steps(d)[0]["6 directions"][0] == "FAIL"
    with open(d / "BRIEF.md", "a") as f:
        f.write("- Competitors: Blue Bottle, Onyx (teardown in board notes)\n")
    assert _steps(d)[0]["6 directions"][0] == "PASS"


def test_provenance_entries_counted_in_both_shapes(tmp_path):
    d = _ready_job(tmp_path)
    (d / "make" / "a.png").write_bytes(b"x")
    (d / "provenance.json").write_text(json.dumps([{"file": "a.png", "sha256": "0"}] * 2))
    os.makedirs(d / "assets" / "oak")
    (d / "assets" / "oak" / "provenance.json").write_text(json.dumps(
        {"schema": "no-slop-provenance/1", "items": [{"path": f"t{i}.jpg"} for i in range(3)]}))
    st, detail = _steps(d)[0]["prov"]
    assert st == "PASS" and detail.startswith("5 provenance entries in 2 ledger")


def test_split_qa_args_routes_flags():
    paths, opts, gate, vqa, prn = studio.split_qa_args(
        ["jobs/x/out", "--out", "jobs/x/qa", "--target", "tiktok", "--lufs", "-16", "--max-duration", "60",
         "--freeze-warn", "3", "--allow-silent", "--display", "1080x1350", "--sold", "--no-ocr",
         "--min-ppi=150", "--vqa-arg", "--tp-max=-2", "--strict-fonts"])
    assert paths == ["jobs/x/out"]
    assert opts == {"--out": "jobs/x/qa", "--strict-fonts": True}
    assert gate == ["--display", "1080x1350", "--sold", "--no-ocr"]
    assert vqa == ["--target", "tiktok", "--lufs", "-16", "--max-duration", "60", "--freeze-warn", "3",
                   "--allow-silent", "--no-ocr", "--tp-max=-2"]
    assert prn == ["--min-ppi", "150"]
    try:
        studio.split_qa_args(["out", "--bogus"])
        raise AssertionError("unknown flag accepted")
    except ValueError as e:
        assert "--bogus" in str(e)


def test_cmd_qa_routes_files_and_merges_videos(tmp_path, monkeypatch):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S", "--print-size", "210x297 mm", "--bleed", "3"])
    for n in ("hero.png", "a.mp4", "b.mp4", "poster.pdf", "logo.svg"):
        (d / "out" / n).write_bytes(b"x")
    calls = []

    def fake_tool(name, args):
        calls.append((name, args))
        if name == "vqa":
            vdir = args[args.index("--out") + 1]
            os.makedirs(vdir, exist_ok=True)
            verdict = "FAIL" if args[0].endswith("a.mp4") else "PASS"
            json.dump({"file": args[0], "overall": verdict, "counts": {"PASS": 1, "WARN": 0, "FAIL": 0}},
                      open(os.path.join(vdir, "video_qa.json"), "w"))
            return int(verdict == "FAIL")
        return 0

    monkeypatch.setattr(studio, "run_tool", fake_tool)
    monkeypatch.setattr(studio, "run_capture", lambda name, args: (0, json.dumps({"findings": [], "warn": 0}), ""))
    qa = str(d / "qa")
    rc = studio.cmd_qa([str(d / "out"), "--out", qa, "--target", "tiktok", "--allow-silent", "--display", "1080x1350"])
    assert rc == 1  # a.mp4 failed
    by = {}
    for name, args in calls:
        by.setdefault(name, []).append(args)
    assert by["gate"][0][-2:] == ["--display", "1080x1350"] and "--target" not in by["gate"][0]
    assert len(by["vqa"]) == 2 and all("--target" in a and "--allow-silent" in a for a in by["vqa"])
    assert by["print"][0][:1] == [str(d / "out" / "poster.pdf")]
    assert "--size" in by["print"][0] and "210x297 mm" in by["print"][0] and "--bleed" in by["print"][0]
    merged = json.load(open(os.path.join(qa, "video_qa.json")))
    assert merged["overall"] == "FAIL" and len(merged["videos"]) == 2
    assert json.load(open(os.path.join(qa, "type_audit.json")))["status"] == "PASS"


def test_cmd_qa_skips_print_without_print_size(tmp_path, monkeypatch, capsys):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S"])
    (d / "out" / "poster.pdf").write_bytes(b"x")
    monkeypatch.setattr(studio, "run_tool", lambda *a: (_ for _ in ()).throw(AssertionError("no tool expected")))
    assert studio.cmd_qa([str(d / "out"), "--out", str(d / "qa")]) == 2
    assert "print_size" in capsys.readouterr().out


def test_render_cmd_is_headless_factory_startup():
    cmd = studio.render_cmd("/x/blender", ["--", "--model", "m.glb", "--out", "o"])
    assert cmd[:4] == ["/x/blender", "-b", "--factory-startup", "-P"]
    assert cmd[-4:] == ["--model", "m.glb", "--out", "o"] and cmd.count("--") == 1


def test_look_only_refs_capped_and_no_families(tmp_path):
    # M needs 15 refs / 3 families; look-only counts up to 5 and adds no family.
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "M"])
    refs = []
    for i in range(10):
        (d / "refs" / f"r{i}.jpg").write_bytes(b"x")
        refs.append({"file": f"r{i}.jpg", "source": "Met", "lesson": "l", "group": "Avoid" if i == 0 else "Steal",
                     "licence": "CC0"})
    for i in range(8):
        (d / "refs" / f"l{i}.jpg").write_bytes(b"x")
        refs.append({"file": f"l{i}.jpg", "source": ["Pinterest", "Dribbble"][i % 2], "lesson": "l",
                     "kind": "look-only", "licence": "look-only (all rights reserved)"})
    for i in range(3):
        (d / "refs" / f"a{i}.jpg").write_bytes(b"x")
        refs.append({"file": f"a{i}.jpg", "source": "itunes:app", "lesson": "l",
                     "licence": "inspiration only (App Store screenshot, developer copyright)"})
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    st, detail = _steps(d)[0]["3 refs"]
    assert st == "FAIL"
    assert "counted refs" not in detail and "10 real (licensed), 11 look-only (5 counted)" in detail
    assert "1/3 source families" in detail
    for i, fam in enumerate(["Openverse", "Wikimedia"]):
        refs[i + 1]["source"] = fam
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    st, detail = _steps(d)[0]["3 refs"]
    assert st == "PASS", detail
    assert "10 real (licensed), 11 look-only (5 counted), 3 families" in detail
    (d / "refs" / "refs.json").write_text(json.dumps(refs[1:]))  # 9 licensed + 5 = 14 < 15
    st, detail = _steps(d)[0]["3 refs"]
    assert st == "FAIL" and "14/15" in detail


def test_old_print_report_does_not_make_qa_stale_forever(tmp_path):
    d = _ready_job(tmp_path)
    with open(d / "CRIT.md", "a") as f:
        f.write(CRIT_ROUND.format(n=1))
    hero, card = d / "out" / "hero.png", d / "out" / "card.pdf"
    hero.write_bytes(b"x")
    card.write_bytes(b"x")
    os.utime(card, (1000, 1000))
    old = d / "qa" / "print_check_card.json"
    old.write_text(json.dumps({"verdict": "PASS", "file": str(card)}))
    os.utime(old, (2000, 2000))
    os.utime(hero, (3000, 3000))  # hero changed long after the old print report
    (d / "qa" / "qa_report.json").write_text(json.dumps([{"file": "out/hero.png", "checks": [{"level": "PASS"}]}]))
    os.utime(d / "qa" / "qa_report.json", (4000, 4000))
    steps, ok = _steps(d)
    assert steps["8 QA gate"][0] == "PASS" and ok, steps["8 QA gate"]
    os.utime(card, (2500, 2500))  # the print file changed after its own report: stale
    steps, ok = _steps(d)
    assert steps["8 QA gate"][0] == "FAIL" and "out/card.pdf" in steps["8 QA gate"][1]
    os.utime(card, (1000, 1000))
    os.utime(hero, (5000, 5000))  # hero changed after the image report: stale
    steps, _ = _steps(d)
    assert steps["8 QA gate"][0] == "FAIL" and "out/hero.png" in steps["8 QA gate"][1]


def test_qa_default_out_is_the_job_qa_never_repo_root(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S"])
    assert studio.default_qa_out([str(d / "out")]) == str(d / "qa")
    loose = tmp_path / "loose"
    loose.mkdir()
    assert studio.default_qa_out([str(loose)], cwd=str(tmp_path)) == "qa"
    assert studio.default_qa_out([str(loose)], cwd=studio.ROOT) == str(tmp_path / "qa")
    assert studio.default_qa_out([os.path.join(studio.ROOT, "docs")], cwd=studio.ROOT) is None


def test_cmd_qa_help_prints_usage(capsys):
    for flag in ("--help", "-h"):
        assert studio.cmd_qa([flag]) == 0
        out = capsys.readouterr().out
        assert "usage: studio.py qa" in out and "--gate-arg" in out and "unknown flag" not in out


def test_cmd_qa_job_folder_scans_only_out(tmp_path, monkeypatch):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S"])
    (d / "out" / "hero.png").write_bytes(b"x")
    (d / "refs" / "r1.jpg").write_bytes(b"x")
    (d / "make" / "draft.png").write_bytes(b"x")
    (d / "board.png").write_bytes(b"x")
    (d / "qa" / "sheet.png").write_bytes(b"x")
    calls = []
    monkeypatch.setattr(studio, "run_tool", lambda name, args: calls.append((name, args)) or 0)
    assert studio.cmd_qa([str(d)]) == 0
    gate = [a for n, a in calls if n == "gate"]
    assert len(gate) == 1
    files = [a for a in gate[0] if a.endswith((".png", ".jpg"))]
    assert files == [str(d / "out" / "hero.png")], files
    assert gate[0][gate[0].index("--out") + 1] == str(d / "qa")



# ---------------------------------------------------------------- step 0: niche research

def _research(tmp_path, size, text):
    d = tmp_path / f"r_{size}"
    studio.cmd_init([str(d), "--size", size])
    if text is None:
        (d / "RESEARCH.md").unlink(missing_ok=True)
    else:
        (d / "RESEARCH.md").write_text(text)
    rows, _ = studio.job_status(str(d))
    assert rows[0][0] == "0 research", rows[0]
    return rows[0][1], rows[0][2]


def test_research_m_needs_8_works_3_domains_and_sections(tmp_path):
    assert _research(tmp_path / "a", "M", research_md(8, 3))[0] == "PASS"
    st, detail = _research(tmp_path / "b", "M", research_md(7, 3))
    assert st == "FAIL" and "7/8" in detail
    st, detail = _research(tmp_path / "c", "M", research_md(9, 2))
    assert st == "FAIL" and "2/3" in detail
    st, detail = _research(tmp_path / "d", "L", research_md(8, 3, insights=""))
    assert st == "FAIL" and "Insights" in detail
    st, detail = _research(tmp_path / "e", "M", research_md(8, 3, uses="<<fill: how>>"))
    assert st == "FAIL" and "How this brief uses it" in detail


def test_research_s_and_xs_need_3_works_1_domain(tmp_path):
    for size in ("S", "XS"):
        assert _research(tmp_path / f"ok{size}", size, research_md(3, 1))[0] == "PASS"
        st, detail = _research(tmp_path / f"short{size}", size, research_md(2, 1))
        assert st == "FAIL" and "2/3" in detail


def test_research_missing_or_template_fails_with_hint(tmp_path):
    st, detail = _research(tmp_path / "m", "M", None)
    assert st == "FAIL" and "RESEARCH.md" in detail
    d = tmp_path / "t"
    studio.cmd_init([str(d), "--size", "M"])
    assert (d / "RESEARCH.md").exists()  # init scaffolds the template
    steps, ok = _steps(d)
    assert steps["0 research"][0] == "FAIL" and not ok


def test_research_links_outside_best_work_do_not_count(tmp_path):
    text = research_md(2, 1) + "\n## Sources\n" + "\n".join(f"- https://x{i}.com/a" for i in range(9))
    st, detail = _research(tmp_path / "o", "M", text)
    assert st == "FAIL" and "2/8" in detail


# ---------------------------------------------------------------- slop score: qa info + status gate

def _slop_job(tmp_path, size="M", discipline="banner"):
    d = tmp_path / "sj"
    studio.cmd_init([str(d), "--size", size])
    job = json.loads((d / "job.json").read_text())
    job["discipline"] = discipline
    (d / "job.json").write_text(json.dumps(job))
    (d / "out" / "hero.png").write_bytes(b"x")
    return d


def _no_brake(monkeypatch):
    calls = []
    monkeypatch.setattr(studio.load_brake, "wait_for_load", lambda *a, **k: calls.append("brake") or 0)
    return calls


def test_qa_slop_score_without_bank_is_info_never_pass(tmp_path, monkeypatch):
    d = _slop_job(tmp_path)
    monkeypatch.setenv("NO_SLOP_CACHE", str(tmp_path / "cache"))
    _no_brake(monkeypatch)
    calls = []
    monkeypatch.setattr(studio, "run_tool", lambda name, args: calls.append(name) or 0)
    assert studio.cmd_qa([str(d)]) == 0
    assert "slop" not in calls  # no torch/CLIP load without a bank
    rep = json.loads((d / "qa" / "slop_score.json").read_text())
    assert rep["status"] == "INFO" and rep["verdict"] == "no bank"
    steps, _ = _steps(d)
    assert steps["8b slop"][0] == "INFO" and "no bank" in steps["8b slop"][1]


def test_qa_slop_score_runs_with_bank_after_the_brake(tmp_path, monkeypatch):
    d = _slop_job(tmp_path, discipline="ui")
    bank = tmp_path / "cache" / "banks" / "clip-l14"
    bank.mkdir(parents=True)
    for f in ("emb.npy", "items.json", "calibration.json"):
        (bank / f).write_text("x")
    monkeypatch.setenv("NO_SLOP_CACHE", str(tmp_path / "cache"))
    order = _no_brake(monkeypatch)
    seen = {}

    def tool(name, args):
        order.append(name)
        seen[name] = args
        return 1 if name == "slop" else 0  # a slop exit code never fails qa: it is information
    monkeypatch.setattr(studio, "run_tool", tool)
    assert studio.cmd_qa([str(d)]) == 0
    a = seen["slop"]
    assert a[0] == "score" and str(d / "out" / "hero.png") in a
    assert a[a.index("--discipline") + 1] == "ui"
    assert a[a.index("--json") + 1] == str(d / "qa" / "slop_score.json")
    assert a[a.index("--sheet") + 1] == str(d / "qa" / "slop_sheet.jpg")
    assert order.index("brake") < order.index("slop")


def _slop_rep(d, verdict, discipline):
    (d / "qa" / "slop_score.json").write_text(json.dumps(
        {"tool": "slop_score", "results": [{"image": str(d / "out" / "hero.png"), "discipline": discipline,
                                            "slop_score": 0.8, "verdict": verdict}]}))


def test_status_generic_banner_blocks_m_until_external_crit_explains(tmp_path):
    d = _slop_job(tmp_path, "M", "banner")
    _slop_rep(d, "generic", "banner")
    st, detail = _steps(d)[0]["8b slop"]
    assert st == "FAIL" and "generic" in detail
    with open(d / "CRIT.md", "a") as f:
        f.write("\n## Round 2 · external, Gemini via agy\nReviewer: Gemini\n"
                "Slop: opened qa/slop_sheet.jpg; the neighbours are gradient app icons, this is a hand-cut map\n"
                "Scores: concept 4\nBeat-the-ref: yes\n")
    st, detail = _steps(d)[0]["8b slop"]
    assert st == "WARN", detail


def test_status_generic_logo_warns_and_small_banner_warns(tmp_path):
    d = _slop_job(tmp_path / "a", "L", "logo")
    _slop_rep(d, "generic", "logo")
    assert _steps(d)[0]["8b slop"][0] == "WARN"
    d = _slop_job(tmp_path / "b", "S", "banner")
    _slop_rep(d, "generic", "banner")
    assert _steps(d)[0]["8b slop"][0] == "WARN"
    d = _slop_job(tmp_path / "c", "M", "banner")
    _slop_rep(d, "distinct", "banner")
    st, detail = _steps(d)[0]["8b slop"]
    assert st == "INFO" and "never a pass" in detail


def test_qa_runs_readability_on_banners_and_slides_only(tmp_path, monkeypatch):
    d = _slop_job(tmp_path, "S", "logo")
    for n in ("mark.png", "slide_01.png", "x_banner_1280.jpg"):
        (d / "out" / n).write_bytes(b"x")
    seen = {}
    monkeypatch.setattr(studio, "run_tool", lambda name, args: seen.setdefault(name, args) and 0 or
                        (1 if name == "read" else 0))
    assert studio.cmd_qa([str(d), "--no-slop-score"]) == 1  # a readability FAIL fails qa
    files = [a for a in seen["read"] if a.endswith((".png", ".jpg"))]
    assert sorted(os.path.basename(f) for f in files) == ["slide_01.png", "x_banner_1280.jpg"]
    assert seen["read"][seen["read"].index("--out") + 1] == str(d / "qa")
    assert "slop" not in seen
    d2 = _slop_job(tmp_path / "b", "S", "banner")
    seen.clear()
    studio.cmd_qa([str(d2), "--no-slop-score"])
    assert [os.path.basename(a) for a in seen["read"] if a.endswith(".png")] == ["hero.png"]


def test_help_lists_new_tools_and_tools_exist():
    for name in ("read", "device", "deck", "brake", "slop", "contrast"):
        assert f"studio.py {name} " in studio.__doc__, name
        assert os.path.exists(os.path.join(os.path.dirname(studio.__file__), studio.TOOLS[name]))


# ---------------------------------------------------------------- text contrast (text_contrast.py)

def _contrast_job(tmp_path, discipline="ui"):
    d = _slop_job(tmp_path, "S", discipline)
    (d / "out" / "index.html").write_text("<p>hi</p>")
    return d


def _contrast_rep(d, status):
    (d / "qa").mkdir(exist_ok=True)
    res = [{"file": str(d / "out" / "index.html"), "width": 390, "text": "Sunrise", "worst10": 1.1, "median": 1.2,
            "need": 3.0, "status": status}]
    (d / "qa" / "text_contrast.json").write_text(json.dumps(
        {"tool": "text_contrast", "status": status, "files": [str(d / "out" / "index.html")], "results": res}))


def test_qa_runs_text_contrast_on_html_and_boxed_images(tmp_path, monkeypatch):
    d = _contrast_job(tmp_path)
    (d / "out" / "phone.png").write_bytes(b"x")
    (d / "out" / "phone.boxes.json").write_text("[]")
    (d / "make" / "site").mkdir(parents=True)
    (d / "make" / "site" / "landing.html").write_text("<p>x</p>")
    (d / "make" / "draft.html").write_text("<p>not the site</p>")
    seen = {}
    monkeypatch.setattr(studio, "type_audit", lambda *a, **k: 0)
    monkeypatch.setattr(studio, "run_tool", lambda name, args: seen.setdefault(name, args) and 0 or
                        (1 if name == "contrast" else 0))
    assert studio.cmd_qa([str(d), "--no-slop-score"]) == 1  # a contrast FAIL fails qa
    files = sorted(os.path.basename(a) for a in seen["contrast"] if a.endswith((".html", ".png")))
    assert files == ["index.html", "landing.html", "phone.png"]
    assert seen["contrast"][seen["contrast"].index("--out") + 1] == str(d / "qa")


def test_qa_skips_text_contrast_without_html_or_boxes(tmp_path, monkeypatch):
    d = _slop_job(tmp_path, "S", "ui")
    seen = {}
    monkeypatch.setattr(studio, "run_tool", lambda name, args: seen.setdefault(name, args) and 0)
    studio.cmd_qa([str(d), "--no-slop-score"])
    assert "contrast" not in seen


def test_status_contrast_row(tmp_path):
    d = _slop_job(tmp_path / "none", "S", "ui")
    assert _steps(d)[0]["8c contrast"][0] == "SKIP"
    d = _contrast_job(tmp_path / "missing", "ui")
    st, detail = _steps(d)[0]["8c contrast"]
    assert st == "FAIL" and "text_contrast" in detail
    d = _contrast_job(tmp_path / "fail", "ui")
    _contrast_rep(d, "FAIL")
    st, detail = _steps(d)[0]["8c contrast"]
    assert st == "FAIL" and "Sunrise" in detail
    d = _contrast_job(tmp_path / "logo", "logo")
    _contrast_rep(d, "FAIL")
    assert _steps(d)[0]["8c contrast"][0] == "WARN"  # outside UI/banner/poster it informs, never blocks
    d = _contrast_job(tmp_path / "ok", "banner")
    _contrast_rep(d, "PASS")
    assert _steps(d)[0]["8c contrast"][0] == "PASS"
    os.utime(d / "out" / "index.html", (os.path.getmtime(d / "qa" / "text_contrast.json") + 10,) * 2)
    st, detail = _steps(d)[0]["8c contrast"]
    assert st == "FAIL" and "stale" in detail


def test_contrast_fail_blocks_status_even_with_a_perfect_crit(tmp_path):
    d = _contrast_job(tmp_path, "poster")
    _contrast_rep(d, "FAIL")
    (d / "CRIT.md").write_text("# Crit\n" + CRIT_ROUND.format(n=1) + CRIT_ROUND.format(n=2))
    rows, ok = studio.job_status(str(d))
    assert dict((r[0], r[1]) for r in rows)["8c contrast"] == "FAIL" and not ok
