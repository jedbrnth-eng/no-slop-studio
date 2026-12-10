"""Offline tests for scripts/brand_check.py retired: whole-word font names and whole hex values."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import brand_check  # noqa: E402


def test_retired_font_names_match_as_words():
    pat = brand_check.retired_pattern(["Inter", "#f1ecdf", "#fff"])
    hits = ["font-family: Inter, sans-serif;", 'font-family: "Inter Tight";', "src: url(Inter-Bold.woff2)",
            "--font-inter: x;", "family=Inter:wght@400", "color: #F1ECDF;", "background:#fff;"]
    misses = ["pointer-events: none;", "user-interface", "Winter sale", "printer", "text-justify: inter-word;",
              "color: #ffffff;", "color: #f1ecdf80aa;", "intersection"]
    for h in hits:
        assert pat.search(h), h
    for m in misses:
        assert not pat.search(m), m


def test_retired_cli(tmp_path):
    (tmp_path / "a.css").write_text(".x { pointer-events: none; }\n.y { font-family: Archivo, sans-serif; }\n")
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "brand_check.py"), "retired",
                        "--retired", "Inter,Archivo", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 1 and "retired hits: 1" in r.stdout and "Archivo" in r.stdout
