# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest"]
# ///
"""Keep references/aesthetics-atlas.md and scripts/data/fonts.json in step.

Every font picked on an atlas "**Type:**" line (backticked, before "Avoid:") must be in the
catalogue with a licence from the allow-list, and must not be a `slop` face unless the atlas
line scopes it with "(scoped: ...)" and the catalogue's slop entry carries a matching `scope`.
Run: uv run --with pytest pytest tests/test_atlas_fonts.py -q
"""
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ATLAS = os.path.join(ROOT, "references", "aesthetics-atlas.md")

spec = importlib.util.spec_from_file_location("fonts", os.path.join(ROOT, "scripts", "fonts.py"))
fonts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fonts)
CAT = fonts.Catalogue(fonts.load_catalogue())
OK_LICENCES = {"OFL-1.1", "Apache-2.0", "UFL-1.0"}


def atlas_picks():
    """[(entry_no, family, scoped)] for every backticked pick on a Type line."""
    picks, entry = [], None
    with open(ATLAS, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^### (\d+)\. ", line)
            if m:
                entry = int(m.group(1))
            if not line.startswith("- **Type:**"):
                continue
            pick_part = line.split("Avoid:")[0]
            for m in re.finditer(r"`([^`]+)`(\s*\(scoped:)?", pick_part):
                picks.append((entry, m.group(1), bool(m.group(2))))
    return picks


def test_every_entry_has_backticked_picks():
    entries = {e for e, _, _ in atlas_picks()}
    with open(ATLAS, encoding="utf-8") as f:
        headings = {int(n) for n in re.findall(r"^### (\d+)\. ", f.read(), re.M)}
    assert headings, "no numbered entries found"
    assert headings == entries, f"entries without a backticked font pick: {sorted(headings - entries)}"


def test_picks_are_in_catalogue_with_clean_licence():
    bad = []
    for entry, fam, _ in atlas_picks():
        rec, _, _ = CAT.lookup(fam)
        if not rec:
            bad.append(f"{entry}: {fam} missing from fonts.json families")
        elif rec["licence"] not in OK_LICENCES:
            bad.append(f"{entry}: {fam} licence {rec['licence']} not in {sorted(OK_LICENCES)}")
        elif not rec.get("verified", False):
            bad.append(f"{entry}: {fam} licence not verified")
    assert not bad, "\n".join(bad)


def test_no_unscoped_slop_picks():
    bad = []
    for entry, fam, scoped in atlas_picks():
        _, slop, _ = CAT.lookup(fam)
        if slop and slop["level"] == "slop":
            if not scoped:
                bad.append(f"{entry}: {fam} is catalogue slop; replace it or add '(scoped: ...)'")
            elif not slop.get("scope"):
                bad.append(f"{entry}: {fam} is scoped in the atlas but its slop entry has no `scope` note")
    assert not bad, "\n".join(bad)


def test_catalogue_names_on_type_lines_are_backticked():
    """Catches a pick typed without backticks (which the other tests would silently skip)."""
    known = [f["family"] for f in CAT.data["families"]] + [s["family"] for s in CAT.data["slop"]]
    known.sort(key=len, reverse=True)
    bad = []
    with open(ATLAS, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.startswith("- **Type:**"):
                continue
            bare = re.sub(r"`[^`]+`", " ", line.split("Avoid:")[0])
            bare = re.sub(r"TH Sarabun \w+", " ", bare)  # Thai government font (DIP/SIPA), not the Google family
            for fam in known:
                if re.search(r"(?<![\w-])" + re.escape(fam) + r"(?![\w-])", bare):
                    bad.append(f"line {n}: {fam} named without backticks")
    assert not bad, "\n".join(bad)
