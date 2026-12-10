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
  uv run scripts/studio.py board ...                   inspo board from refs/                  (make_board.py)
  uv run scripts/studio.py gen   ...                   image generation router + provenance    (gen_image.py)
  uv run scripts/studio.py fonts ...                   slop-font audit, suggestions, OFL download (fonts.py)
  uv run scripts/studio.py type  ...                   real typesetting over images            (typeset.py)
  uv run scripts/studio.py assets ...                  Poly Haven / ambientCG / licence manifest (assets.py)
  uv run scripts/studio.py meshy ...                   Meshy 3D generation (dry-run by default)  (meshy.py)
  uv run scripts/studio.py render -- --model m.glb --out out/   Blender headless look-dev  (blender_render.py)
  uv run scripts/studio.py sheet ...                   contact sheet of images or video frames (sheet.py)
  uv run scripts/studio.py qa <paths...>               routes images -> qa_gate, video -> video_qa, code -> fonts audit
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
    "doctor": "doctor.py", "refs": "ref_search.py", "board": "make_board.py", "gen": "gen_image.py",
    "fonts": "fonts.py", "type": "typeset.py", "assets": "assets.py", "meshy": "meshy.py",
    "sheet": "sheet.py", "brand": "brand_check.py", "match": "refmatch.py", "prov": "provenance.py",
    "gate": "qa_gate.py", "vqa": "video_qa.py",
    "logo": "logo_check.py", "vector": "vectorize.py", "palette": "palette.py",
    "print": "print_check.py", "mockup": "mockup.py",
}

IMG = {".png", ".jpg", ".jpeg", ".webp"}
VID = {".mp4", ".mov", ".webm", ".m4v", ".mkv"}
CODE = {".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".svg", ".vue", ".svelte"}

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


def run_render(args):
    blender = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    if not os.path.exists(blender) and not shutil.which("blender"):
        print("studio: Blender not found. Install it (blender.org, free) or put `blender` on PATH.", file=sys.stderr)
        return 2
    if args and args[0] == "--":
        args = args[1:]
    return subprocess.call([blender, "-b", "-P", os.path.join(HERE, "blender_render.py"), "--", *args])


# ---------------------------------------------------------------- init

BRIEF = """# Creative brief: {name}

- **Size:** {size} (why: <one line>)
- **Brand:** {brand} · source of truth read: <path or repo@sha>
- **Audience:** <who exactly, where they see it, on what device>
- **The one thing:** <what they feel or do in the first second>
- **Proposition:** <one sentence: the idea, not a description>
- **Aesthetic direction(s):** <named, from references/aesthetics-atlas.md or your own, with the twist>
- **Mandatories:** <logo, legal, product facts, assets to keep>
- **Constraints:** <sizes, platform specs, budget and credits, deadline, print process>
- **Must NOT look like:** <median looks, named competitors, AI defaults, retired tokens>
- **Deliverables:** <file · size · format · path>
- **Acceptance:** studio status PASS, QA gate PASS, crit 4+ on every line, beat-the-ref line
- **Refs plan:** <families to search, what we're hunting for>
- **Tools route:** <from `studio.py doctor`: image gen, 3D, motion, type>
- **Owner decisions needed:** <each with a recommendation>
"""

DIRECTIONS = """# Directions: {name}

Write 2-3 (M/L) before making anything. Each must be a different idea, not a colourway.

## Direction 1: <name>
- Concept (one line you could see in the work):
- Aesthetic + twist:
- Refs it takes from (numbers) and what it takes:
- Palette tokens:
- Type pairing (with licence):
- Image / 3D / motion treatment:
- Beats the best ref because:
- Anti-slop check (references/anti-slop.md): <pass, or what you changed>
"""

CRIT = """# Crit log: {name}

Append one block per round. Score only rendered pixels you viewed. Ship at 4+ on every line, no 1s,
and at least two rounds on M/L work.

<!-- Example round (replace):
## Round 1 · <date> · <file viewed>
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS
-->
"""


def cmd_init(argv):
    import argparse
    p = argparse.ArgumentParser(prog="studio init")
    p.add_argument("dir")
    p.add_argument("--size", default="M", choices=list(SIZE_RULES))
    p.add_argument("--brand", default="<brand>")
    p.add_argument("--name")
    a = p.parse_args(argv)
    name = a.name or os.path.basename(os.path.abspath(a.dir))
    for sub in ("refs", "refs/synthetic", "directions", "make", "out", "qa"):
        os.makedirs(os.path.join(a.dir, sub), exist_ok=True)

    def put(rel, text):
        path = os.path.join(a.dir, rel)
        if not os.path.exists(path):
            with open(path, "w") as f:
                f.write(text)

    put("BRIEF.md", BRIEF.format(name=name, size=a.size, brand=a.brand))
    put("DIRECTIONS.md", DIRECTIONS.format(name=name))
    put("CRIT.md", CRIT.format(name=name))
    put("refs/refs.json", "[]\n")
    put("provenance.json", "[]\n")
    put("job.json", json.dumps({"name": name, "size": a.size, "brand": a.brand,
                                "created": date.today().isoformat()}, indent=2) + "\n")
    print(f"studio: job folder ready at {a.dir} (size {a.size}). Next: fill BRIEF.md, then hunt refs.")
    print(f"        check progress any time: studio.py status {a.dir}")
    return 0


# ---------------------------------------------------------------- status

def _load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _placeholders(text):
    return re.findall(r"<[^<>\n]{2,80}>", re.sub(r"<!--.*?-->", "", text, flags=re.S))


def job_status(d):
    """Return (rows, ok). rows = [(step, PASS|FAIL|WARN|SKIP, detail)]."""
    job = _load_json(os.path.join(d, "job.json"), {})
    size = job.get("size", "M")
    need_refs, need_fams = SIZE_RULES.get(size, SIZE_RULES["M"])
    rows = []

    brief_p = os.path.join(d, "BRIEF.md")
    if os.path.exists(brief_p):
        ph = _placeholders(open(brief_p).read())
        rows.append(("1 brief", "FAIL" if ph else "PASS",
                     f"{len(ph)} unfilled: {', '.join(ph[:3])}" if ph else "filled"))
    else:
        rows.append(("1 brief", "FAIL", "BRIEF.md missing (studio.py init)"))

    refs = _load_json(os.path.join(d, "refs", "refs.json"), [])
    real = [r for r in refs if r.get("kind", "real") != "synthetic"]
    synth = [r for r in refs if r.get("kind") == "synthetic"]
    fams = {(r.get("source") or "?").split(":")[0].strip().lower() for r in real}
    missing_files = [r.get("file") for r in refs
                     if r.get("file") and not os.path.exists(os.path.join(d, "refs", r["file"]))]
    no_lesson = [r for r in real if not (r.get("lesson") or "").strip()]
    avoid = [r for r in real if str(r.get("group", "")).lower().startswith("avoid")]
    if size == "XS":
        rows.append(("3 refs", "SKIP", "XS: brand tokens only"))
    else:
        bad = []
        if len(real) < need_refs:
            bad.append(f"{len(real)}/{need_refs} real refs")
        if len(fams) < need_fams:
            bad.append(f"{len(fams)}/{need_fams} source families")
        if no_lesson:
            bad.append(f"{len(no_lesson)} without a lesson")
        if missing_files:
            bad.append(f"{len(missing_files)} files missing")
        if size in ("M", "L") and not avoid:
            bad.append("no 'Avoid' group")
        rows.append(("3 refs", "FAIL" if bad else "PASS",
                     "; ".join(bad) if bad else f"{len(real)} real, {len(fams)} families, {len(synth)} synthetic (not counted)"))

    board = os.path.join(d, "board.png")
    if size == "XS":
        rows.append(("4 board", "SKIP", ""))
    else:
        rows.append(("4 board", "PASS" if os.path.exists(board) else "FAIL",
                     "board.png" if os.path.exists(board) else "run: studio.py board <job>/refs --out <job>"))

    dirs_p = os.path.join(d, "DIRECTIONS.md")
    if size in ("M", "L"):
        text = open(dirs_p).read() if os.path.exists(dirs_p) else ""
        n = len(re.findall(r"^## Direction", text, flags=re.M))
        ph = _placeholders(text)
        ok = n >= 2 and not ph
        rows.append(("6 directions", "PASS" if ok else "FAIL",
                     f"{n} directions" + (f", {len(ph)} unfilled" if ph else "") if not ok else f"{n} directions"))
    else:
        rows.append(("6 directions", "SKIP", f"size {size}: one direction is fine"))

    outs = []
    for root, _, files in os.walk(os.path.join(d, "out")):
        outs += [os.path.join(root, f) for f in files if os.path.splitext(f)[1].lower() in IMG | VID]
    rows.append(("7 make", "PASS" if outs else "FAIL", f"{len(outs)} deliverables in out/" if outs else "out/ is empty"))

    rep = _load_json(os.path.join(d, "qa", "qa_report.json"), None)
    vrep = _load_json(os.path.join(d, "qa", "video_qa.json"), None)
    if rep is None and vrep is None:
        rows.append(("8 QA gate", "FAIL", f"no report: studio.py qa {d}/out --out {d}/qa"))
    else:
        txt = json.dumps([rep, vrep])
        fails = txt.count('"FAIL"')
        newest_out = max((os.path.getmtime(o) for o in outs), default=0)
        rep_t = max(os.path.getmtime(p) for p in (os.path.join(d, "qa", "qa_report.json"),
                                                    os.path.join(d, "qa", "video_qa.json")) if os.path.exists(p))
        stale = newest_out > rep_t
        status = "FAIL" if fails or stale else "PASS"
        rows.append(("8 QA gate", status, ("stale: outputs changed after the report; rerun. " if stale else "")
                     + (f"{fails} FAIL lines" if fails else "no FAIL")))

    crit_p = os.path.join(d, "CRIT.md")
    text = re.sub(r"<!--.*?-->", "", open(crit_p).read(), flags=re.S) if os.path.exists(crit_p) else ""
    rounds = re.findall(r"^Scores:(.*)$", text, flags=re.M)
    if not rounds:
        rows.append(("9 crit", "FAIL", "no scored round in CRIT.md"))
    else:
        last = rounds[-1]
        nums = [int(x) for x in re.findall(r"\b([1-5])\b", last)]
        need_rounds = 2 if size in ("M", "L") else 1
        bad = []
        if not nums:
            bad.append("last Scores line has no numbers")
        elif min(nums) < 4:
            bad.append(f"lowest score {min(nums)} (<4)")
        if len(rounds) < need_rounds:
            bad.append(f"{len(rounds)}/{need_rounds} rounds")
        if not re.search(r"^Beat-the-ref:", text, flags=re.M):
            bad.append("no Beat-the-ref line")
        rows.append(("9 crit", "FAIL" if bad else "PASS", "; ".join(bad) if bad else f"{len(rounds)} rounds, min {min(nums)}"))

    prov = []
    for root, _, files in os.walk(d):
        if "provenance.json" in files:
            got = _load_json(os.path.join(root, "provenance.json"), [])
            prov += got if isinstance(got, list) else [got]
    gen_dir = os.path.join(d, "make")
    gens = [f for f in os.listdir(gen_dir)] if os.path.isdir(gen_dir) else []
    if prov or gens:
        rows.append(("prov", "PASS" if prov else "WARN",
                     f"{len(prov)} provenance entries" if prov else "files in make/ but provenance.json is empty"))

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

def cmd_qa(argv):
    valued = {"--display", "--min-scale", "--tokens", "--min-long"}  # qa_gate flags that take a value
    paths, rest, out = [], [], None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
            i += 2
        elif a in valued and i + 1 < len(argv):
            rest += [a, argv[i + 1]]
            i += 2
        elif a.startswith("-"):
            rest.append(a)
            i += 1
        else:
            paths.append(a)
            i += 1
    imgs, vids, code = [], [], []
    for p in paths:
        walk = [p] if os.path.isfile(p) else [os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs]
        for f in walk:
            ext = os.path.splitext(f)[1].lower()
            (imgs if ext in IMG else vids if ext in VID else code if ext in CODE else []).append(f)
    out = out or "qa"
    rc = 0
    if imgs:
        print(f"== image gate ({len(imgs)} files)")
        rc |= run_tool("gate", [*imgs, "--out", out, *rest])
    if vids:
        print(f"== video gate ({len(vids)} files)")
        for v in vids:
            rc |= run_tool("vqa", [v, "--out", out])
    if code:
        print(f"== type audit ({len(code)} files)")
        rc |= run_tool("fonts", ["audit", *code])
    if not (imgs or vids or code):
        print("studio qa: nothing to check (no images, videos or style files found)")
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
