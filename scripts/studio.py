#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""studio: one front door for every No-Slop Studio tool, plus the job folder and the loop checker.

  uv run scripts/studio.py doctor                      what this machine can do (keys present, CLIs, companions)
  uv run scripts/studio.py init jobs/rave-poster --size M --brand "Night Shift"
  uv run scripts/studio.py status jobs/rave-poster     which studio-loop step is missing; exit 1 until shippable
  uv run scripts/studio.py refs  ...                   free open-licence reference search      (ref_search.py)
  uv run scripts/studio.py inspo ...                   look-only pulls: Pinterest, Dribbble, Behance, Are.na, Cosmos, Fonts In Use (inspo.py)
  uv run scripts/studio.py board ...                   inspo board from refs/                  (make_board.py)
  uv run scripts/studio.py gen   ...                   image generation router + provenance    (gen_image.py)
  uv run scripts/studio.py fonts ...                   slop-font audit, suggestions, OFL download (fonts.py)
  uv run scripts/studio.py type  ...                   real typesetting over images            (typeset.py)
  uv run scripts/studio.py assets ...                  Poly Haven / ambientCG / licence manifest (assets.py)
  uv run scripts/studio.py meshy ...                   Meshy 3D generation (dry-run by default)  (meshy.py)
  uv run scripts/studio.py render -- --model m.glb --out out/   Blender headless look-dev  (blender_render.py)
  uv run scripts/studio.py sheet ...                   contact sheet of images or video frames (sheet.py)
  uv run scripts/studio.py qa <paths...> [--out qa]    images -> qa_gate, video -> video_qa (one merged video_qa.json),
                                                       code/svg -> fonts audit (qa/type_audit.json),
                                                       pdf/tif -> print_check when job.json has print_size
  uv run scripts/studio.py brand ...                   contrast / clash / palette / retired    (brand_check.py)
  uv run scripts/studio.py match ...                   likeness to a reference per width       (refmatch.py)
  uv run scripts/studio.py prov  ...                   provenance ledger                       (provenance.py)
  uv run scripts/studio.py palette ...                 OKLCH brand palette + tokens + swatches (palette.py)
  uv run scripts/studio.py logo  ...                   logo stress test: 16 px, one colour, reversed (logo_check.py)
  uv run scripts/studio.py vector ...                  raster sketch -> starting SVG           (vectorize.py)
  uv run scripts/studio.py print ...                   print preflight: ppi, bleed, gamut      (print_check.py)
  uv run scripts/studio.py mockup ...                  design onto a product photo             (mockup.py)

Each tool keeps its own PEP 723 header, so with uv on PATH every subcommand resolves its own dependencies.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TOOLS = {
    "doctor": "doctor.py", "refs": "ref_search.py", "inspo": "inspo.py", "board": "make_board.py", "gen": "gen_image.py",
    "fonts": "fonts.py", "type": "typeset.py", "assets": "assets.py", "meshy": "meshy.py",
    "sheet": "sheet.py", "brand": "brand_check.py", "match": "refmatch.py", "prov": "provenance.py",
    "gate": "qa_gate.py", "vqa": "video_qa.py",
    "logo": "logo_check.py", "vector": "vectorize.py", "palette": "palette.py",
    "print": "print_check.py", "mockup": "mockup.py",
}

IMG = {".png", ".jpg", ".jpeg", ".webp"}
VID = {".mp4", ".mov", ".webm", ".m4v", ".mkv"}
CODE = {".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".svg", ".vue", ".svelte"}
# What counts as a made deliverable in out/ (step 7): rasters, video, vector, print, web, 3D.
DELIVERABLE = IMG | VID | {".svg", ".pdf", ".html", ".htm", ".tif", ".tiff", ".gif", ".glb", ".gltf", ".usdz"}

# Real-reference minimums per job size: (refs, source families). Synthetic refs never count.
SIZE_RULES = {"XS": (0, 0), "S": (5, 1), "M": (15, 3), "L": (30, 4)}


def run_tool(name, args):
    script = os.path.join(HERE, TOOLS[name])
    if not os.path.exists(script):
        print(f"studio: {TOOLS[name]} is not installed in {HERE}", file=sys.stderr)
        return 2
    uv = shutil.which("uv")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)  # a leaked venv path breaks child interpreters
    cmd = [uv, "run", "-q", "--script", script, *args] if uv else [sys.executable, script, *args]
    return subprocess.call(cmd, env=env)


def find_blender():
    """Blender binary: PATH first, then the standard macOS app bundle. None when absent."""
    for cand in (shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender",
                 os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")):
        if cand and os.path.exists(cand):
            return cand
    return None


def render_cmd(blender, args):
    """Headless, factory settings (user add-ons and startup files can break unattended renders)."""
    if args and args[0] == "--":
        args = args[1:]
    return [blender, "-b", "--factory-startup", "-P", os.path.join(HERE, "blender_render.py"), "--", *args]


def run_render(args):
    blender = find_blender()
    if not blender:
        print("studio: Blender not found. Install it (blender.org, free) or put `blender` on PATH.", file=sys.stderr)
        return 2
    return subprocess.call(render_cmd(blender, args))


# ---------------------------------------------------------------- init

# Unfilled template fields use one distinctive marker so ordinary <tags>, <https://...> and
# Name <a@b.com> in a finished brief never read as placeholders.
FILL = "<<fill: {}>>"
FILL_RE = re.compile(r"<<fill(?::[^\n]*?)?>>")

BRIEF = """# Creative brief: {name}

- **Size:** {size} (why: <<fill: one line>>)
- **Brand:** {brand} · source of truth read: <<fill: path or repo@sha>>
- **Audience:** <<fill: who exactly, where they see it, on what device>>
- **The one thing:** <<fill: what they feel or do in the first second>>
- **Proposition:** <<fill: one sentence: the idea, not a description>>
- **Aesthetic direction(s):** <<fill: named, from references/aesthetics-atlas.md or your own, with the twist>>
- **Mandatories:** <<fill: logo, legal, product facts, assets to keep>>
- **Constraints:** <<fill: sizes, platform specs, budget and credits, deadline, print process>>
- **Must NOT look like:** <<fill: median looks, rivals by name, AI defaults, retired tokens>>
- **Deliverables:** <<fill: file · size · format · path>>
- **Acceptance:** studio status PASS, QA gate PASS, crit 4+ on every line, beat-the-ref line every round
- **Refs plan:** <<fill: families to search, what we're hunting for>>
- **Tools route:** <<fill: from `studio.py doctor`: image gen, 3D, motion, type>>
- **Owner decisions needed:** <<fill: each with a recommendation>>
"""

DIRECTION_BLOCK = """## Direction {n}: <<fill: name>>
- Concept (one line you could see in the work): <<fill>>
- Aesthetic + twist: <<fill>>
- Refs it takes from (numbers) and what it takes: <<fill>>
- Palette tokens (each with the ref number it was sampled from): <<fill>>
- Type pairing (with licence): <<fill>>
- Image / 3D / motion treatment: <<fill>>
- Beats the best ref because: <<fill>>
- Anti-slop check (references/anti-slop.md): <<fill: pass, or what you changed>>
"""

DIRECTIONS = """# Directions: {name}

Write {need} before making anything (S 1, M 2, L 3 then a system). Each must be a different idea,
not a colourway. Replace every <<fill...>> marker; studio.py status counts only filled directions.

"""

TEARDOWN = """# Competitor teardown: {name}

L jobs only. Three to five rivals or category leaders, what each does, and the gap we take.

## <<fill: competitor name>>
- What they look like (palette, type, image style): <<fill>>
- What works and why: <<fill>>
- The median move we refuse: <<fill>>

## The gap we take
<<fill: one paragraph>>
"""

CRIT = """# Crit log: {name}

Append one block per round. Score only rendered pixels you viewed. Ship when every line scores 4+
(a 1 anywhere means rethink the direction, not polish it), with a Beat-the-ref line in every round
and at least two rounds on M/L work. Scores are `name N` pairs, 1-5, or `name n/a`.

<!-- Example round (copy below this comment, do not edit here):
## Round 1 · 2026-12-11 · out/hero.png
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS
-->
"""

DIRECTIONS_NEEDED = {"XS": 0, "S": 1, "M": 2, "L": 3}


def cmd_init(argv):
    import argparse
    p = argparse.ArgumentParser(prog="studio init")
    p.add_argument("dir")
    p.add_argument("--size", default="M", choices=list(SIZE_RULES))
    p.add_argument("--brand", default=FILL.format("brand"))
    p.add_argument("--name")
    p.add_argument("--print-size", help="trim size for print_check.py, e.g. '210x297 mm' (stored in job.json)")
    p.add_argument("--bleed", type=float, help="bleed per side in mm (job.json)")
    p.add_argument("--process", help="print process: offset, digital, riso, dtg, embroidery... (job.json)")
    a = p.parse_args(argv)
    name = a.name or os.path.basename(os.path.abspath(a.dir))
    for sub in ("refs", "refs/synthetic", "directions", "make", "out", "qa"):
        os.makedirs(os.path.join(a.dir, sub), exist_ok=True)

    def put(rel, text):
        path = os.path.join(a.dir, rel)
        if not os.path.exists(path):
            with open(path, "w") as f:
                f.write(text)

    need = DIRECTIONS_NEEDED[a.size]
    put("BRIEF.md", BRIEF.format(name=name, size=a.size, brand=a.brand))
    put("DIRECTIONS.md", DIRECTIONS.format(name=name, need=f"{need} direction{'s' if need != 1 else ''}")
        + "\n".join(DIRECTION_BLOCK.format(n=i + 1) for i in range(max(1, need))))
    if a.size == "L":
        put("TEARDOWN.md", TEARDOWN.format(name=name))
    put("CRIT.md", CRIT.format(name=name))
    put("refs/refs.json", "[]\n")
    put("provenance.json", "[]\n")
    job = {"name": name, "size": a.size, "brand": a.brand, "created": date.today().isoformat()}
    for k, v in (("print_size", a.print_size), ("bleed", a.bleed), ("process", a.process)):
        if v is not None:
            job[k] = v
    put("job.json", json.dumps(job, indent=2) + "\n")
    print(f"studio: job folder ready at {a.dir} (size {a.size}). Next: fill BRIEF.md, then hunt refs.")
    print("        replace every <<fill: ...>> marker; status counts any left as unfilled.")
    print("        print jobs: add to job.json  \"print_size\": \"210x297 mm\", \"bleed\": 3, \"process\": \"offset\"")
    print("        (or pass --print-size/--bleed/--process) so `studio.py qa` runs print_check.py on PDF/TIFF in out/.")
    print(f"        check progress any time: studio.py status {a.dir}")
    return 0


# ---------------------------------------------------------------- status

def _load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def _placeholders(text):
    """Unfilled template markers only (<<fill: ...>>). Normal <tags>, <urls> and <emails> are content."""
    return FILL_RE.findall(_strip_comments(text))


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def count_directions(text):
    """(total, filled): '## Direction' blocks, and how many have no <<fill>> marker left."""
    text = _strip_comments(text)
    blocks = re.split(r"(?m)^(?=## Direction)", text)
    blocks = [b for b in blocks if b.startswith("## Direction")]
    filled = [b for b in blocks if not FILL_RE.search(b) and len(re.sub(r"\s+", "", b)) > 40]
    return len(blocks), len(filled)


def has_teardown(d):
    """L jobs: a filled TEARDOWN.md, or the brief names competitors / a teardown."""
    td = _read(os.path.join(d, "TEARDOWN.md"))
    if td.strip() and not _placeholders(td):
        return True
    brief = FILL_RE.sub("", _strip_comments(_read(os.path.join(d, "BRIEF.md"))))
    return bool(re.search(r"competitor|teardown", brief, flags=re.I))


def parse_scores(line):
    """'concept 4 · type 3 · reach n/a' -> ([('concept', 4), ('type', 3)], [problems]). Scores must be 1-5."""
    pairs, bad = [], []
    line = re.sub(r"\([^)]*\)", "", line)  # asides like "(see fig 2)" are not scores
    for part in re.split(r"[·•|,;]", line):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"([A-Za-z][\w /&+-]*?)\s*[:=]?\s+(n/a|-?\d+(?:\.\d+)?)(?:\s*/\s*5)?", part, flags=re.I)
        if not m:
            bad.append(f"unreadable score {part!r}")
            continue
        name, val = m.group(1).strip().lower(), m.group(2).lower()
        if val == "n/a":
            continue
        if not re.fullmatch(r"[1-5]", val):
            bad.append(f"{name} {val} is not 1-5")
            continue
        pairs.append((name, int(val)))
    return pairs, bad


def crit_rounds(text):
    """Split CRIT.md into rounds: '## Round' blocks; without headings, each Scores line starts a round
    (its Beat-the-ref line follows it)."""
    text = _strip_comments(text)
    if re.search(r"(?m)^## Round", text):
        return [b for b in re.split(r"(?m)^(?=## Round)", text) if b.startswith("## Round")]
    return [b for b in re.split(r"(?m)^(?=Scores:)", text) if b.startswith("Scores:")]


def check_crit(text, need_rounds):
    rounds = crit_rounds(text)
    if not rounds:
        return "FAIL", "no scored round in CRIT.md"
    bad = []
    no_beat = [i + 1 for i, r in enumerate(rounds) if not re.search(r"(?m)^Beat-the-ref:\s*\S", r)]
    if no_beat:
        bad.append("no Beat-the-ref line in round " + ", ".join(map(str, no_beat)))
    no_scores = [i + 1 for i, r in enumerate(rounds) if not re.search(r"(?m)^Scores:", r)]
    if no_scores:
        bad.append("no Scores line in round " + ", ".join(map(str, no_scores)))
    last = re.findall(r"(?m)^Scores:(.*)$", rounds[-1])
    lo = None
    if last:
        pairs, probs = parse_scores(last[-1])
        bad += probs
        if not pairs:
            bad.append("last Scores line has no `name N` pairs")
        else:
            lo = min(v for _, v in pairs)
            low = [f"{n} {v}" for n, v in pairs if v < 4]
            if low:
                bad.append(f"lowest score {lo} (<4): " + ", ".join(low))
    if len(rounds) < need_rounds:
        bad.append(f"{len(rounds)}/{need_rounds} rounds")
    if bad:
        return "FAIL", "; ".join(bad)
    return "PASS", f"{len(rounds)} rounds, min {lo}"


def _report_files(kind, data):
    """File paths a QA report says it checked (as written in the report)."""
    out = []
    if kind == "image" and isinstance(data, (list, dict)):
        items = data if isinstance(data, list) else data.get("files", [])
        out = [it.get("file") for it in items if isinstance(it, dict)]
    elif kind == "video" and isinstance(data, dict):
        vids = data.get("videos") if isinstance(data.get("videos"), list) else [data]
        for v in vids:
            if isinstance(v, dict):
                out += [v.get("_video"), v.get("file")]
    elif kind == "type" and isinstance(data, dict):
        out = list(data.get("files") or [])
    elif kind == "print" and isinstance(data, dict):
        out = [data.get("file")]
    return [f for f in out if isinstance(f, str) and f]


def _qa_reports(qa_dir, with_files=False):
    """Every QA report in qa/: [(label, path, status, fails)] from structured fields, never text counts.
    with_files=True adds a fifth field: the file paths the report checked."""
    found = []
    rep_p = os.path.join(qa_dir, "qa_report.json")
    rep = _load_json(rep_p, None)
    if rep is not None:
        items = rep if isinstance(rep, list) else rep.get("files", []) if isinstance(rep, dict) else []
        fails = 0
        for it in items:
            for c in (it.get("checks") or []) if isinstance(it, dict) else []:
                if (c.get("level") or c.get("status")) == "FAIL":
                    fails += 1
        found.append(("image", rep_p, "FAIL" if fails else "PASS", fails, _report_files("image", rep)))
    vp = os.path.join(qa_dir, "video_qa.json")
    vrep = _load_json(vp, None)
    if isinstance(vrep, dict):
        vids = vrep.get("videos") if isinstance(vrep.get("videos"), list) else [vrep]
        fails = sum(1 for v in vids if isinstance(v, dict) and v.get("overall") == "FAIL")
        if vrep.get("overall") == "FAIL" and not fails:
            fails = 1
        found.append(("video", vp, "FAIL" if fails else "PASS", fails, _report_files("video", vrep)))
    tp = os.path.join(qa_dir, "type_audit.json")
    trep = _load_json(tp, None)
    if isinstance(trep, dict):
        st = trep.get("status", "PASS")
        found.append(("type", tp, "FAIL" if st == "FAIL" else "PASS", int(st == "FAIL"), _report_files("type", trep)))
    if os.path.isdir(qa_dir):
        for n in sorted(os.listdir(qa_dir)):
            if n.startswith("print_check_") and n.endswith(".json"):
                pp = os.path.join(qa_dir, n)
                prep = _load_json(pp, {})
                st = prep.get("verdict", "FAIL") if isinstance(prep, dict) else "FAIL"
                found.append(("print", pp, "FAIL" if st == "FAIL" else "PASS", int(st == "FAIL"),
                              _report_files("print", prep)))
    return found if with_files else [r[:4] for r in found]


# Which report kind checks which out/ file type.
def _kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    return ("image" if ext in IMG else "video" if ext in VID else "print" if ext in PRINT_EXT
            else "type" if ext in CODE else None)


def _covers(report_path, out_file, job_dir):
    """Does a path written in a report name this out/ file? Absolute, cwd-relative or job-relative."""
    if os.path.abspath(report_path) == os.path.abspath(out_file):
        return True
    rp = os.path.normpath(report_path).lstrip("./" + os.sep)
    rel = os.path.normpath(os.path.relpath(out_file, job_dir))
    of = os.path.normpath(os.path.abspath(out_file))
    return bool(rp) and (of.endswith(os.sep + rp) or rp.endswith(os.sep + rel) or rp == rel)


def qa_freshness(outs, reports, job_dir):
    """Stale out/ files: [(file, why)]. Each file is compared with the newest report that checked it;
    files no report names fall back to the newest report of their kind (then the newest report).
    Old reports for other files (e.g. an early print_check) never make the gate stale."""
    times = [(k, p, os.path.getmtime(p), files) for k, p, _, _, files in reports if os.path.exists(p)]
    if not times:
        return []
    newest_any = max(t for _, _, t, _ in times)
    stale = []
    for o in outs:
        cover = [t for _, _, t, files in times if any(_covers(f, o, job_dir) for f in files)]
        if not cover:
            kind = _kind_of(o)
            cover = [t for k, _, t, _ in times if k == kind] or [newest_any]
        if os.path.getmtime(o) > max(cover):
            stale.append(o)
    return stale


def _count_provenance(path):
    data = _load_json(path, [])
    if isinstance(data, dict):
        data = data.get("items", [])
    return len([e for e in data if isinstance(e, dict)]) if isinstance(data, list) else 0


def is_look_only(ref):
    """Look-only refs: inspo.py pulls (kind look-only) and ref_search App Store screenshots
    (licence 'inspiration only'). Lessons, never pixels."""
    kind = str(ref.get("kind") or "").lower().replace("_", "-")
    lic = str(ref.get("licence") or ref.get("license") or "").lower()
    return kind == "look-only" or "inspiration only" in lic


def job_status(d):
    """Return (rows, ok). rows = [(step, PASS|FAIL|WARN|SKIP, detail)]."""
    job = _load_json(os.path.join(d, "job.json"), {})
    size = job.get("size", "M")
    need_refs, need_fams = SIZE_RULES.get(size, SIZE_RULES["M"])
    rows = []

    brief_p = os.path.join(d, "BRIEF.md")
    if os.path.exists(brief_p):
        ph = _placeholders(_read(brief_p))
        rows.append(("1 brief", "FAIL" if ph else "PASS",
                     f"{len(ph)} unfilled: {', '.join(ph[:3])}" if ph else "filled"))
    else:
        rows.append(("1 brief", "FAIL", "BRIEF.md missing (studio.py init)"))

    refs = _load_json(os.path.join(d, "refs", "refs.json"), [])
    refs = [r for r in refs if isinstance(r, dict)] if isinstance(refs, list) else []
    real = [r for r in refs if r.get("kind", "real") != "synthetic"]
    synth = [r for r in refs if r.get("kind") == "synthetic"]
    look = [r for r in real if is_look_only(r)]
    licensed = [r for r in real if not is_look_only(r)]
    # Look-only refs count toward the total only up to a third of the minimum, never toward families.
    look_counted = min(len(look), need_refs // 3)
    n_refs = len(licensed) + look_counted
    fams = {(r.get("source") or "?").split(":")[0].strip().lower() for r in licensed}
    missing_files = [r.get("file") for r in refs
                     if r.get("file") and not os.path.exists(os.path.join(d, "refs", r["file"]))]
    no_lesson = [r for r in real if not (r.get("lesson") or "").strip()]
    avoid = [r for r in real if str(r.get("group", "")).lower().startswith("avoid")]
    if size == "XS":
        rows.append(("3 refs", "SKIP", "XS: brand tokens only"))
    else:
        bad = []
        if n_refs < need_refs:
            bad.append(f"{n_refs}/{need_refs} counted refs (look-only count up to {need_refs // 3})")
        if len(fams) < need_fams:
            bad.append(f"{len(fams)}/{need_fams} source families")
        if no_lesson:
            bad.append(f"{len(no_lesson)} without a lesson")
        if missing_files:
            bad.append(f"{len(missing_files)} files missing")
        if size in ("M", "L") and not avoid:
            bad.append("no 'Avoid' group")
        summary = (f"{len(licensed)} real (licensed), {len(look)} look-only ({look_counted} counted), "
                   f"{len(fams)} families, {len(synth)} synthetic (not counted)")
        rows.append(("3 refs", "FAIL" if bad else "PASS", "; ".join(bad + [summary]) if bad else summary))

    board = os.path.join(d, "board.png")
    if size == "XS":
        rows.append(("4 board", "SKIP", ""))
    else:
        rows.append(("4 board", "PASS" if os.path.exists(board) else "FAIL",
                     "board.png" if os.path.exists(board) else "run: studio.py board <job>/refs --out <job>"))

    need_dirs = DIRECTIONS_NEEDED.get(size, 2)
    if need_dirs == 0:
        rows.append(("6 directions", "SKIP", f"size {size}: brand tokens decide"))
    else:
        text = _read(os.path.join(d, "DIRECTIONS.md"))
        total, filled = count_directions(text)
        ph = _placeholders(text)
        bad = []
        if filled < need_dirs:
            bad.append(f"{filled}/{need_dirs} filled directions ({total} written)")
        if ph:
            bad.append(f"{len(ph)} unfilled markers")
        if size == "L" and not has_teardown(d):
            bad.append("no competitor teardown (fill TEARDOWN.md or name competitors in BRIEF.md)")
        rows.append(("6 directions", "FAIL" if bad else "PASS",
                     "; ".join(bad) if bad else f"{filled} directions" + (" + teardown" if size == "L" else "")))

    outs = []
    for root, _, files in os.walk(os.path.join(d, "out")):
        outs += [os.path.join(root, f) for f in files if os.path.splitext(f)[1].lower() in DELIVERABLE]
    rows.append(("7 make", "PASS" if outs else "FAIL", f"{len(outs)} deliverables in out/" if outs else "out/ is empty"))

    qa_dir = os.path.join(d, "qa")
    reports_f = _qa_reports(qa_dir, with_files=True)
    reports = [r[:4] for r in reports_f]
    if not reports:
        rows.append(("8 QA gate", "FAIL", f"no report: studio.py qa {d}/out --out {d}/qa"))
    else:
        exts = {os.path.splitext(o)[1].lower() for o in outs}
        kinds = {k for k, *_ in reports}
        uncovered = []
        if exts & IMG and "image" not in kinds:
            uncovered.append("images")
        if exts & VID and "video" not in kinds:
            uncovered.append("videos")
        failed = [(k, f) for k, _, st, f in reports if st == "FAIL"]
        stale = qa_freshness(outs, reports_f, d)
        detail = []
        if stale:
            names = ", ".join(os.path.relpath(o, d) for o in stale[:3]) + (" ..." if len(stale) > 3 else "")
            detail.append(f"stale: {len(stale)} output(s) changed after the report that checked them ({names}); rerun.")
        if uncovered:
            detail.append("no report for " + " and ".join(uncovered))
        if failed:
            detail.append(", ".join(f"{k}: {n} FAIL" for k, n in failed))
        status = "FAIL" if (failed or stale or uncovered) else "PASS"
        rows.append(("8 QA gate", status, " ".join(detail) if detail else
                     "no FAIL (" + ", ".join(sorted(kinds)) + ")"))

    crit_p = os.path.join(d, "CRIT.md")
    st, detail = check_crit(_read(crit_p), 2 if size in ("M", "L") else 1)
    rows.append(("9 crit", st, detail))

    n_prov, ledgers = 0, 0
    for root, _, files in os.walk(d):
        if "provenance.json" in files:
            ledgers += 1
            n_prov += _count_provenance(os.path.join(root, "provenance.json"))
    gen_dir = os.path.join(d, "make")
    gens = [f for f in os.listdir(gen_dir)] if os.path.isdir(gen_dir) else []
    if n_prov or gens:
        rows.append(("prov", "PASS" if n_prov else "WARN",
                     f"{n_prov} provenance entries in {ledgers} ledger(s)" if n_prov
                     else "files in make/ but provenance.json is empty"))

    ok = not any(s == "FAIL" for _, s, _ in rows)
    return rows, ok


def cmd_status(argv):
    if not argv:
        print("usage: studio.py status <job-dir> [--json]", file=sys.stderr)
        return 2
    d = argv[0]
    rows, ok = job_status(d)
    if "--json" in argv:
        print(json.dumps({"job": d, "ok": ok, "steps": [dict(step=a, status=b, detail=c) for a, b, c in rows]}, indent=2))
    else:
        for step, s, detail in rows:
            print(f"{s:<5} {step:<13} {detail}")
        nxt = next((r for r in rows if r[1] == "FAIL"), None)
        if ok or nxt is None:
            print("SHIPPABLE: all loop steps pass. Present it (SKILL.md step 10).")
        else:
            print(f"NEXT: {nxt[0]} -> {nxt[2]}")
    return 0 if ok else 1


# ---------------------------------------------------------------- qa router

# Flags each checker understands. Valued flags take the next argument. --no-ocr goes to both.
GATE_VALUED = {"--display", "--min-scale", "--tokens", "--min-long"}
GATE_BOOL = {"--sold", "--allow-violet", "--no-ocr", "--generated", "--ui", "--no-slop", "--json-only"}
VQA_VALUED = {"--target", "--lufs", "--lufs-tol", "--tp-max", "--max-duration", "--freeze-warn"}
VQA_BOOL = {"--allow-silent", "--no-ocr"}
PRINT_VALUED = {"--min-ppi", "--ink-limit", "--gamut-de", "--cmyk-profile", "--min-line-mm", "--max-threads"}
STUDIO_VALUED = {"--out", "--job"}
STUDIO_BOOL = {"--strict-fonts"}
PRINT_EXT = {".pdf", ".tif", ".tiff"}


def split_qa_args(argv):
    """Route CLI flags to the checker that owns them. Returns (paths, opts, gate, vqa, prn) or raises ValueError.
    `--gate-arg X`, `--vqa-arg X` and `--print-arg X` pass any other flag through verbatim."""
    paths, opts, gate, vqa, prn = [], {}, [], [], []
    i = 0
    while i < len(argv):
        a = argv[i]
        flag, eq, inline = a.partition("=")
        val_needed = flag in GATE_VALUED | VQA_VALUED | PRINT_VALUED | STUDIO_VALUED | {"--gate-arg", "--vqa-arg", "--print-arg"}
        if val_needed:
            if eq:
                val, step = inline, 1
            elif i + 1 < len(argv):
                val, step = argv[i + 1], 2
            else:
                raise ValueError(f"{flag} needs a value")
            if flag in STUDIO_VALUED:
                opts[flag] = val
            elif flag == "--gate-arg":
                gate.append(val)
            elif flag == "--vqa-arg":
                vqa.append(val)
            elif flag == "--print-arg":
                prn.append(val)
            else:
                if flag in GATE_VALUED:
                    gate += [flag, val]
                if flag in VQA_VALUED:
                    vqa += [flag, val]
                if flag in PRINT_VALUED:
                    prn += [flag, val]
            i += step
        elif a.startswith("--") and a != "--":
            if a not in GATE_BOOL | VQA_BOOL | STUDIO_BOOL:
                raise ValueError(f"unknown flag {a}; wrap it as --gate-arg/--vqa-arg/--print-arg {a}")
            if a in STUDIO_BOOL:
                opts[a] = True
            if a in GATE_BOOL:
                gate.append(a)
            if a in VQA_BOOL:
                vqa.append(a)
            i += 1
        else:
            if a != "--":
                paths.append(a)
            i += 1
    return paths, opts, gate, vqa, prn


def find_job(paths, explicit=None):
    """The job folder (has job.json): --job, else a path or one of its two parents."""
    cands = [explicit] if explicit else []
    for p in paths:
        ap = os.path.abspath(p)
        base = ap if os.path.isdir(ap) else os.path.dirname(ap)
        cands += [base, os.path.dirname(base), os.path.dirname(os.path.dirname(base))]
    for c in cands:
        if c and os.path.exists(os.path.join(c, "job.json")):
            return c
    return None


def aggregate_video(per_video, out):
    """Merge per-video video_qa.json reports into <out>/video_qa.json: FAIL if any video fails."""
    overall = "FAIL" if any(r.get("overall") == "FAIL" for r in per_video) else \
        "WARN" if any(r.get("overall") == "WARN" for r in per_video) else "PASS"
    agg = {"overall": overall, "videos": per_video,
           "counts": {s: sum(1 for r in per_video if r.get("overall") == s) for s in ("PASS", "WARN", "FAIL")}}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "video_qa.json"), "w") as f:
        json.dump(agg, f, indent=2, default=str)
    lines = [f"# Video QA: {overall} ({len(per_video)} videos)", ""]
    for r in per_video:
        lines.append(f"- {r.get('overall')} {r.get('file') or r.get('_video')}  (detail: {r.get('_report')})")
    with open(os.path.join(out, "video_qa.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return agg


def run_capture(name, args):
    script = os.path.join(HERE, TOOLS[name])
    uv = shutil.which("uv")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    cmd = [uv, "run", "-q", "--script", script, *args] if uv else [sys.executable, script, *args]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def type_audit(code, out, strict=False):
    """fonts.py audit --json -> <out>/type_audit.json with a status the loop checker reads."""
    rc, so, se = run_capture("fonts", ["audit", *code, "--json"] + (["--strict"] if strict else []))
    try:
        data = json.loads(so)
    except ValueError:
        data = {"findings": [], "warn": None, "error": (se or so).strip()[-2000:]}
    warns = data.get("warn") or 0
    status = "FAIL" if (data.get("error") or (strict and warns)) else ("WARN" if warns else "PASS")
    rep = {"status": status, "strict": strict, "files": code, "warn": warns, "findings": data.get("findings", [])}
    if data.get("error"):
        rep["error"] = data["error"]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "type_audit.json"), "w") as f:
        json.dump(rep, f, indent=2)
    for fd in rep["findings"]:
        if fd.get("level") in ("WARN", "NOTE"):
            print(f"  {fd['level']:4} {fd.get('family')!r} {fd.get('file')}:{fd.get('line')} {fd.get('msg', '')[:100]}")
    print(f"  type audit: {status} ({warns} WARN) -> {os.path.join(out, 'type_audit.json')}")
    return 1 if status == "FAIL" else 0


def default_qa_out(paths, job=None, cwd=None):
    """--out default: the job's qa/ when the paths sit in a job folder; else ./qa unless cwd is the skill repo
    root (never litter the repo); then next to the first input. None when that would still be the repo's qa/."""
    j = find_job(paths, job)
    if j:
        return os.path.join(j, "qa")
    cwd = os.path.abspath(cwd or os.getcwd())
    if os.path.realpath(cwd) != os.path.realpath(ROOT):
        return "qa"
    if not paths:
        return None
    first = os.path.abspath(paths[0])
    base = os.path.dirname(first.rstrip(os.sep)) if os.path.isdir(first) else os.path.dirname(first)
    out = os.path.join(base, "qa")
    return None if os.path.realpath(out) == os.path.realpath(os.path.join(ROOT, "qa")) else out


def cmd_qa(argv):
    try:
        paths, opts, gate, vqa, prn = split_qa_args(argv)
    except ValueError as e:
        print(f"studio qa: {e}", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)  # headers print before each child's output, not after
    imgs, vids, code, prints = [], [], [], []
    for p in paths:
        walk = [p] if os.path.isfile(p) else sorted(os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs)
        for f in walk:
            ext = os.path.splitext(f)[1].lower()
            (imgs if ext in IMG else vids if ext in VID else code if ext in CODE
             else prints if ext in PRINT_EXT else []).append(f)
    out = opts.get("--out") or default_qa_out(paths, opts.get("--job"))
    if out is None:
        print("studio qa: pass --out <job>/qa (refusing to write reports into the skill repo's own qa/)",
              file=sys.stderr)
        return 2
    rc = 0
    if imgs:
        print(f"== image gate ({len(imgs)} files)")
        rc |= run_tool("gate", [*imgs, "--out", out, *gate])
    if vids:
        print(f"== video gate ({len(vids)} files)")
        per = []
        for idx, v in enumerate(vids, 1):
            stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(os.path.basename(v))[0])
            vdir = os.path.join(out, "video", f"{idx:02d}_{stem}")
            r = run_tool("vqa", [v, "--out", vdir, *vqa])
            rep = _load_json(os.path.join(vdir, "video_qa.json"), None)
            if not isinstance(rep, dict):
                rep = {"overall": "FAIL", "error": f"video_qa.py exited {r} without a report"}
            rep["_video"], rep["_report"] = v, os.path.join(vdir, "video_qa.json")
            per.append(rep)
        agg = aggregate_video(per, out)
        print(f"  video overall: {agg['overall']} -> {os.path.join(out, 'video_qa.json')}")
        rc |= int(agg["overall"] == "FAIL")
    if code:
        print(f"== type audit ({len(code)} files)")
        rc |= type_audit(code, out, strict=bool(opts.get("--strict-fonts")))
    checked_print = False
    if prints:
        job = _load_json(os.path.join(find_job(paths, opts.get("--job")) or "", "job.json"), {})
        if job.get("print_size"):
            print(f"== print preflight ({len(prints)} files, {job['print_size']})")
            extra = ["--size", str(job["print_size"])]
            if job.get("bleed") is not None:
                extra += ["--bleed", str(job["bleed"])]
            if job.get("process"):
                extra += ["--process", str(job["process"])]
            for f in prints:
                rc |= run_tool("print", [f, *extra, "--out", out, *prn])
            checked_print = True
        else:
            print(f"== print preflight skipped: {len(prints)} PDF/TIFF file(s) but job.json has no print_size "
                  "(add \"print_size\": \"210x297 mm\", optional \"bleed\" and \"process\")")
    if not (imgs or vids or code or checked_print):
        print("studio qa: nothing to check (no images, videos, style files or print files with a print_size)")
        return 2
    return 1 if rc else 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, argv = sys.argv[1], sys.argv[2:]
    if cmd == "init":
        return cmd_init(argv)
    if cmd == "status":
        return cmd_status(argv)
    if cmd == "qa":
        return cmd_qa(argv)
    if cmd == "render":
        return run_render(argv)
    if cmd in TOOLS:
        return run_tool(cmd, argv)
    print(f"studio: unknown command {cmd!r}. Run studio.py help.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
