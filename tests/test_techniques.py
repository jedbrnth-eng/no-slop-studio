"""techniques.py: search ranks the right recipe, downloads are pinned, the index is complete."""
import hashlib
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import techniques as tq  # noqa: E402

IDX = tq.load_index()


def test_index_is_pinned_and_complete():
    assert len(IDX["commit"]) == 40 and "MIT" in IDX["licence"]
    assert len({t["path"] for t in IDX["techniques"]}) == len(IDX["techniques"]) > 300
    for t in IDX["techniques"]:
        assert t["about"] and len(t["sha256"]) == 64 and t["path"].startswith("agent-skills/")


@pytest.mark.parametrize("query,want", [
    ("rain running down buttons", "rain-on-controls"), ("scroll through a 3d scene", "scroll-3d-scene-tour"),
    ("reveal ink on hover", "reveal-ink-on-hover"), ("topographic terrain map", "interactive-topography")])
def test_find(query, want):
    assert want in [t["name"] for t in tq.find(query, IDX, limit=3)]


def test_no_match_is_empty_and_looks_are_flagged():
    assert tq.find("zzzz qqqq", IDX) == []
    flagged = {t["name"] for t in IDX["techniques"] if t.get("median")}
    assert "beam-glow-states" in flagged and "rain-on-controls" not in flagged


def test_get_checks_the_hash(tmp_path):
    body = b"---\nname: x\n---\nrecipe"
    idx = {"commit": "c" * 40, "techniques": [{"name": "x", "path": "agent-skills/a/x/SKILL.md",
                                               "sha256": hashlib.sha256(body).hexdigest()}]}
    p = tq.get("x", str(tmp_path / "ok"), idx, fetch=lambda u: body)
    text = open(p).read()
    assert "Meng To" in text and text.endswith("recipe")
    with pytest.raises(ValueError):
        tq.get("x", str(tmp_path / "bad"), idx, fetch=lambda u: body + b"!")
    assert not (tmp_path / "bad").exists()
    with pytest.raises(KeyError):
        tq.get("y", str(tmp_path), idx, fetch=lambda u: body)
