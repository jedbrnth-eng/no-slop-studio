"""video_qa flags videos that carry an unlicensed song (music.py mark -> DRAFT)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import video_qa  # noqa: E402


def test_draft_by_name(tmp_path):
    v = tmp_path / "reel.DRAFT.mp4"
    v.write_bytes(b"x")
    assert "DRAFT" in video_qa.draft_music(str(v))


def test_draft_by_provenance(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    v = out / "reel.mp4"
    v.write_bytes(b"x")
    (out / "provenance.json").write_text(json.dumps([{"file": "reel.mp4", "sha256": "0", "status": "DRAFT"}]))
    assert video_qa.draft_music(str(v))
    (out / "provenance.json").write_text(json.dumps([{"file": "reel.mp4", "sha256": "0"}]))
    assert video_qa.draft_music(str(v)) == ""
