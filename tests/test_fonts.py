# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest"]
# ///
"""Offline tests for scripts/fonts.py. Run: uv run --with pytest pytest tests/test_fonts.py -q"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")

spec = importlib.util.spec_from_file_location("fonts", os.path.join(SCRIPTS, "fonts.py"))
fonts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fonts)
CAT = fonts.Catalogue(fonts.load_catalogue())

FIXTURE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;700&family=Newsreader:opsz,wght@6..72,400&display=swap');
:root { --font-display: "Playfair Display", Georgia, serif; --font-size-body: 16px; }
body { font-family: "Hanken Grotesk", system-ui, sans-serif; }
h1 { font-family: 'Mystery Grotesk Pro', Inter, sans-serif; }
code { font-family: ui-monospace, Menlo, monospace; }
.label { font-family: Switzer, sans-serif; }
@font-face { font-family: "Hanken Grotesk"; src: url(./HankenGrotesk.woff2); }
"""
FIXTURE_TSX = """
import { Inter, Fraunces } from 'next/font/google'
export const T = () => <h1 style={{ fontFamily: 'Space Grotesk, sans-serif' }} className="font-['Gloock']">Hi</h1>
"""
FIXTURE_TW = """
module.exports = { theme: { extend: { fontFamily: { sans: ['Inter', 'system-ui'], display: ["Big Shoulders", 'sans-serif'] } } } }
"""
FIXTURE_SVG = '<svg><text font-family="Montserrat, Arial" x="0" y="10">x</text></svg>'
FIXTURE_CLEAN = 'body { font-family: "Hanken Grotesk", sans-serif } h1 { font-family: Newsreader, serif }'


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def _audit_json(paths, capsys, strict=False):
    code = fonts.audit(paths, CAT, strict=strict, as_json=True)
    out = json.loads(capsys.readouterr().out)
    return code, {(f["family"], f["kind"]) for f in out["findings"]}, out


def test_catalogue_is_consistent():
    d = CAT.data
    assert len(d["families"]) >= 100
    names = {fonts.norm(f["family"]) for f in d["families"]}
    for p in d["pairings"]:
        for k in ("display", "text", "accent"):
            if p[k]:
                assert fonts.norm(p[k]) in names, p[k]
    assert len(d["pairings"]) >= 15
    for f in d["families"]:
        assert f["licence"] in d["licences"], f
        assert f["mood"] in d["moods"], f
        assert f["url"].startswith("https://"), f


def test_audit_flags_slop_and_unknown(tmp_path, capsys):
    css = _write(tmp_path, "site.css", FIXTURE_CSS)
    code, found, _ = _audit_json([css], capsys, strict=True)
    assert code == 1
    assert ("Poppins", "slop") in found            # google import
    assert ("Playfair Display", "slop") in found   # css variable, first in stack
    assert ("Mystery Grotesk Pro", "licence") in found
    assert ("Newsreader", "catalogue") in found
    assert ("Switzer", "itf-ffl") in found
    # fallbacks are not judged: Inter is 2nd in the h1 stack, Georgia 2nd in the var
    assert ("Inter", "slop") not in found
    assert not any(f == "Georgia" for f, _ in found)
    # --font-size-body is not a font stack
    assert not any(f.startswith("16") for f, _ in found)


def test_audit_tsx_tailwind_svg(tmp_path, capsys):
    paths = [_write(tmp_path, "a.tsx", FIXTURE_TSX), _write(tmp_path, "tailwind.config.js", FIXTURE_TW),
             _write(tmp_path, "logo.svg", FIXTURE_SVG)]
    code, found, _ = _audit_json(paths, capsys)
    assert code == 0  # not strict
    assert ("Inter", "slop") in found              # next/font and tailwind sans
    assert ("Fraunces", "saturated") in found
    assert ("Space Grotesk", "slop") in found      # JSX style object
    assert ("Gloock", "catalogue") in found        # font-['Gloock']
    assert ("Big Shoulders", "catalogue") in found
    assert ("Montserrat", "slop") in found         # SVG attribute


def test_clean_file_passes_strict(tmp_path, capsys):
    code, found, out = _audit_json([_write(tmp_path, "ok.css", FIXTURE_CLEAN)], capsys, strict=True)
    assert code == 0 and out["warn"] == 0
    assert ("Hanken Grotesk", "catalogue") in found


def test_suggest_and_aliases(capsys):
    assert fonts.suggest("luxury", CAT) == 0
    out = capsys.readouterr().out
    assert "editorial-serif" in out and "Zodiak" in out
    assert fonts.suggest("poster", CAT) == 0        # alias -> condensed-caps
    out = capsys.readouterr().out
    assert "- Antonio" in out and "- Anton " not in out   # slop-listed Anton hidden by default
    assert "[SATURATED]" in out                     # Bebas Neue shown but marked
    assert fonts.suggest("poster", CAT, show_all=True) == 0
    assert "- Anton [SLOP]" in capsys.readouterr().out
    assert fonts.suggest("nonsense-mood", CAT) == 2


def test_gfonts_url_parsing():
    fams = fonts.families_from_gfonts("family=Bricolage+Grotesque:opsz,wght@12..96,200..800&family=Fragment+Mono&display=swap")
    assert fams == ["Bricolage Grotesque", "Fragment Mono"]
    assert fonts.families_from_gfonts("family=Lato|Open+Sans:400,700") == ["Lato", "Open Sans"]


def test_metadata_parse_and_css():
    meta = '''name: "Gloock"
license: "OFL"
fonts {
  name: "Gloock"
  style: "normal"
  weight: 400
  filename: "Gloock-Regular.ttf"
}
'''
    name, lic, files, axes = fonts.parse_metadata(meta)
    assert (name, lic, files[0]["filename"], files[0]["weight"]) == ("Gloock", "OFL", "Gloock-Regular.ttf", "400")
    css = fonts.font_face_css(name, files, axes)
    assert 'font-family: "Gloock"' in css and "font-display: swap" in css


def test_suggest_free_text_falls_back_to_keywords(capsys):
    assert fonts.suggest("map cartographic labels", CAT) == 0
    out = capsys.readouterr().out
    assert "not a mood" in out
    first = [ln for ln in out.splitlines() if ln.startswith("- ")][:3]
    assert first and all("label" in out.split(ln, 1)[1].split("\n- ", 1)[0].lower() for ln in first[:1])
    assert "Chewy" not in out  # 'cartoon' is not 'cartographic'
    assert fonts.suggest("zzqx blorp", CAT) == 2
