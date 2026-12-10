# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy"]
# ///
"""Offline tests for doctor.py (companions from companions.md, house file, MCP names, Blender lookup),
sheet.py (auto-chunking past --max-tiles) and refmatch.py defaults."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
import doctor  # noqa: E402
import sheet  # noqa: E402


def test_companions_match_companions_md():
    names, src = doctor.load_companions()
    assert src == "references/companions.md"
    text = open(os.path.join(ROOT, "references", "companions.md"), encoding="utf-8").read()
    # every backticked skill-like name in a table's companion column is checked by doctor, and nothing else
    want = set()
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3:
                want |= {n for n in re.findall(r"`([^`]+)`", cells[1])
                         if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", n) and n.lower() not in doctor.MCP_SERVERS}
    assert set(names) == want and want


def test_companions_parse_and_fallback(tmp_path):
    md = tmp_path / "c.md"
    md.write_text("| Step | Companion | What | Fallback |\n|---|---|---|---|\n"
                  "| Brief | `better-prompt`, `@scope/pkg`, `meshy` | tight briefs | x |\n")
    names, src = doctor.load_companions(str(md))
    assert set(names) == {"better-prompt"} and names["better-prompt"] == "tight briefs"
    names, src = doctor.load_companions(str(tmp_path / "missing.md"))
    assert set(names) == set(doctor.COMPANIONS_FALLBACK) and src.startswith("built-in")


def test_house_status_never_reads_contents(tmp_path):
    root = tmp_path / "repo"
    (root / "house").mkdir(parents=True)
    (root / "house" / "HOUSE.example.md").write_text("example")
    st = doctor.house_status(env={}, root=str(root))
    assert st["active"] is None and "example only" in st["note"]
    (root / "house" / "HOUSE.md").write_text("SECRET BRAND NOTES")
    st = doctor.house_status(env={}, root=str(root))
    assert st["active"] == "house/HOUSE.md" and "SECRET" not in str(st)
    mine = tmp_path / "my_house.md"
    mine.write_text("SECRET")
    st = doctor.house_status(env={"NO_SLOP_HOUSE": str(mine)}, root=str(root))
    assert st["active"] == "NO_SLOP_HOUSE" and "SECRET" not in str(st)
    st = doctor.house_status(env={"NO_SLOP_HOUSE": str(tmp_path / "nope.md")}, root=str(root))
    assert st["active"] is None and "does not exist" in st["note"]


def test_hermes_mcp_names(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("model: x\nmcp_servers:\n  blender:\n    command: uvx\n    args: [blender-mcp]\n"
                   "  figma-dev:\n    url: http://localhost\n  playwright:\n    command: npx\nother:\n  meshy:\n")
    assert doctor.hermes_mcp_names(str(cfg)) == ["blender", "figma-dev", "playwright"]


def test_find_blender_checks_macos_bundle(monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda c: None)
    bundle = "/Applications/Blender.app/Contents/MacOS/Blender"
    monkeypatch.setattr(doctor.os.path, "exists", lambda p: p == bundle)
    assert doctor.find_blender() == bundle
    monkeypatch.setattr(doctor.os.path, "exists", lambda p: False)
    assert doctor.find_blender() is None


def test_sheet_chunks_instead_of_truncating():
    parts, warn = sheet.plan_parts(480, 240, False)
    assert parts == [(0, 240), (240, 480)] and "2 sheets" in warn
    parts, warn = sheet.plan_parts(100, 240, False)
    assert parts == [(0, 100)] and warn is None
    parts, warn = sheet.plan_parts(500, 240, True)
    assert parts == [(0, 240)] and "--no-chunk" in warn
    assert sheet.chunk_paths("qa/sheet.png", 1) == ["qa/sheet.png"]
    assert sheet.chunk_paths("qa/sheet.png", 3) == ["qa/sheet_01.png", "qa/sheet_02.png", "qa/sheet_03.png"]


def test_refmatch_default_widths_include_360():
    src = open(os.path.join(SCRIPTS, "refmatch.py")).read()
    assert 'default="360,390,768,1440"' in src
