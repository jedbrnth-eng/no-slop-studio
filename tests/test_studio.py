# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy"]
# ///
"""Offline tests for scripts/studio.py: job scaffolding and the loop checker."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import studio  # noqa: E402


def _fill(path):
    text = open(path).read()
    import re
    open(path, "w").write(re.sub(r"<[^<>\n]{2,80}>", "x", text))


def test_init_creates_job(tmp_path):
    d = tmp_path / "job"
    assert studio.cmd_init([str(d), "--size", "S"]) == 0
    for rel in ("BRIEF.md", "DIRECTIONS.md", "CRIT.md", "refs/refs.json", "provenance.json", "job.json", "out", "qa"):
        assert (d / rel).exists(), rel
    rows, ok = studio.job_status(str(d))
    assert not ok
    assert dict((r[0], r[1]) for r in rows)["1 brief"] == "FAIL"


def test_synthetic_refs_do_not_count(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S"])
    refs = []
    for i in range(6):
        f = d / "refs" / f"{i:02d}.jpg"
        f.write_bytes(b"x")
        refs.append({"file": f.name, "source": "Openverse", "lesson": "l", "kind": "synthetic"})
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    rows, _ = studio.job_status(str(d))
    assert dict((r[0], r[1]) for r in rows)["3 refs"] == "FAIL"
    for r in refs:
        r["kind"] = "real"
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    rows, _ = studio.job_status(str(d))
    assert dict((r[0], r[1]) for r in rows)["3 refs"] == "PASS"


def test_full_pass_and_stale_report(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "S"])
    _fill(d / "BRIEF.md")
    refs = []
    for i in range(5):
        (d / "refs" / f"{i}.jpg").write_bytes(b"x")
        refs.append({"file": f"{i}.jpg", "source": "Met", "lesson": "grid"})
    (d / "refs" / "refs.json").write_text(json.dumps(refs))
    (d / "board.png").write_bytes(b"x")
    out = d / "out" / "hero.png"
    out.write_bytes(b"x")
    os.utime(out, (1000, 1000))
    (d / "qa" / "qa_report.json").write_text(json.dumps([{"file": "hero.png", "checks": [{"status": "PASS"}]}]))
    with open(d / "CRIT.md", "a") as f:
        f.write("\nScores: concept 4 · hierarchy 5 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a\n"
                "Beat-the-ref: better than ref 2 at contrast\n")
    rows, ok = studio.job_status(str(d))
    assert ok, rows
    os.utime(out, None)  # output newer than report -> stale
    rows, ok = studio.job_status(str(d))
    assert not ok and dict((r[0], r[1]) for r in rows)["8 QA gate"] == "FAIL"


def test_low_crit_score_blocks(tmp_path):
    d = tmp_path / "job"
    studio.cmd_init([str(d), "--size", "M"])
    with open(d / "CRIT.md", "a") as f:
        f.write("\nScores: concept 5 · type 3\nBeat-the-ref: x\n")
    rows, _ = studio.job_status(str(d))
    detail = dict((r[0], r[2]) for r in rows)["9 crit"]
    assert "lowest score 3" in detail and "1/2 rounds" in detail
