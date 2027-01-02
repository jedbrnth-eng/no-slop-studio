#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""studio: one front door for every No-Slop Studio tool, plus the job folder and the loop checker.

  uv run scripts/studio.py doctor                      what this machine can do (keys present, CLIs, companions)
  uv run scripts/studio.py init jobs/rave-poster --size M --brand "Night Shift"
  uv run scripts/studio.py status jobs/rave-poster     which studio-loop step is missing; exit 1 until shippable
                                                       (step 0: RESEARCH.md, 8+ linked works from 3+ sites
                                                       on M/L, 3+ on S/XS, plus Insights and How this brief uses it)
                                                       (M/L or job.json public:true: needs an external crit round;
                                                       own last-round scores capped at external + 1 per line)
  uv run scripts/studio.py crit-external jobs/rave-poster --image out/hero.png [--ref refs/04.jpg]
                                                       cold crit via agy (Gemini) -> qa/external_crit_rN.md + CRIT.md
                                                       round; prints the prompt when agy is missing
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
  uv run scripts/studio.py qa <paths...> [--out qa]    a job folder = its out/ only (qa --help for flags)
                                                       images -> qa_gate, video -> video_qa (one merged video_qa.json),
                                                       banners/slides -> readability, images -> slop score (info),
                                                       code/svg -> fonts audit (qa/type_audit.json),
                                                       html (+ make/site/) and images with <stem>.boxes.json ->
                                                       text contrast on the real pixels (qa/text_contrast.json),
                                                       pdf/tif -> print_check when job.json has print_size
  uv run scripts/studio.py brand ...                   contrast / clash / palette / retired    (brand_check.py)
  uv run scripts/studio.py match ...                   likeness to a reference per width       (refmatch.py)
  uv run scripts/studio.py prov  ...                   provenance ledger                       (provenance.py)
  uv run scripts/studio.py palette ...                 OKLCH brand palette + tokens + swatches (palette.py)
  uv run scripts/studio.py logo  ...                   logo stress test: 16 px, one colour, reversed (logo_check.py)
  uv run scripts/studio.py vector ...                  raster sketch -> starting SVG           (vectorize.py)
  uv run scripts/studio.py print ...                   print preflight: ppi, bleed, gamut      (print_check.py)
  uv run scripts/studio.py mockup ...                  design onto a product photo             (mockup.py)
  uv run scripts/studio.py read ...                    text height at 880/440 px wide + sheet  (readability.py)
  uv run scripts/studio.py probe page.html              use the page like a visitor: scroll, focus, reduced motion
  uv run scripts/studio.py originality <job>            did out/ reuse a picture from the job's own refs?
  uv run scripts/studio.py technique find "..."         a worked recipe for the signature moment (MengTo/Skills)
  uv run scripts/studio.py promptcheck p.txt --refs 2   read a video prompt before it costs credits (video_prompt_check.py)
  uv run scripts/studio.py outliers scan <account url>  videos that beat their own account's median  (outliers.py)
  uv run scripts/studio.py contrast ...                text vs the real pixels behind it, worst 10% (text_contrast.py)
  uv run scripts/studio.py device ...                  screenshot into a device photo (corners/auto) (device_shot.py)
  uv run scripts/studio.py deck ...                    HTML slides -> JPGs + PDF, one Chromium (deck.py)
  uv run scripts/studio.py brake [-- cmd]              wait while the 1-min load is high       (load_brake.py)
  uv run scripts/studio.py slop ...                    slop score vs local banks (info)        (slop_score.py)
  uv run scripts/studio.py abtest run A/ B/ --out ab/ --judge gemini=M1 --judge gpt=M2
                                                       blind A/B of two arms, both orders, 2 judges (abtest.py)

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
sys.path.insert(0, HERE)
import load_brake  # noqa: E402  (same folder; stdlib only)

TOOLS = {
    "doctor": "doctor.py", "refs": "ref_search.py", "inspo": "inspo.py", "board": "make_board.py", "gen": "gen_image.py",
    "fonts": "fonts.py", "type": "typeset.py", "assets": "assets.py", "meshy": "meshy.py",
    "sheet": "sheet.py", "brand": "brand_check.py", "match": "refmatch.py", "prov": "provenance.py",
    "gate": "qa_gate.py", "vqa": "video_qa.py",
    "logo": "logo_check.py", "vector": "vectorize.py", "palette": "palette.py",
    "print": "print_check.py", "mockup": "mockup.py", "slop": "slop_score.py",
    "read": "readability.py", "device": "device_shot.py", "deck": "deck.py", "brake": "load_brake.py",
    "abtest": "abtest.py", "contrast": "text_contrast.py",
    "probe": "page_probe.py", "originality": "originality.py", "technique": "techniques.py",
    "promptcheck": "video_prompt_check.py", "outliers": "outliers.py",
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
    load_brake.wait_for_load(label="Blender render")  # never stack a render on a loaded machine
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

RESEARCH = """# Niche research: {name}

Step 0, before the brief is final: what the best work in this niche looks like, and why it wins.
Link renowned work only (awards, studios, Fonts In Use, It's Nice That, museum collections): M/L need 8+ links
from 3+ sites, S/XS 3+. Replace every <<fill...>> marker; studio.py status counts links under Best work only.

## Best work
- <<fill: work, studio, year: https://... (why it is renowned)>>

## Insights
<<fill: what the winners share, what the median does, the gap>>

## How this brief uses it
<<fill: which insight drives which decision here>>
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
and at least two rounds on M/L work, one of them external (`studio.py crit-external`; also on public work).
Scores are `name N` pairs, 1-5, or `name n/a`. Your own last-round score per line counts at most external + 1.

<!-- Example round (copy below this comment, do not edit here):
## Round 1 · 2026-12-11 · out/hero.png
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a · benchmark 4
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
    put("RESEARCH.md", RESEARCH.format(name=name))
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


_NOT_EXTERNAL = re.compile(r"^(self|me|maker|same|none|n/?a|-|the maker|our(selves)?)\b", re.I)


def is_external_round(block, maker=None):
    """An external crit round (references/critique.md, "The external crit"): its heading says `external`
    (e.g. `## Round 5b · external, cross-family (Gemini via agy) ...`), or it has a `Reviewer:` line naming
    someone other than the maker. `external + 1` (a maker round citing the cap) does not count; nor does a
    `Reviewer:` naming the maker's own model family (job.json `maker`, e.g. "claude")."""
    header = block.strip().splitlines()[0] if block.strip() else ""
    if (re.search(r"\bexternal\b(?!\s*\+)", header, flags=re.I)
            and not re.search(r"\bmaker round\b", header, flags=re.I)):
        return True
    m = re.search(r"(?mi)^Reviewer:\s*(.+?)\s*$", block)
    if m:
        who = m.group(1)
        if _NOT_EXTERNAL.match(who):
            return False
        return not (maker and str(maker).strip() and str(maker).strip().lower() in who.lower())
    return False


def _round_title(block, width=60):
    h = block.strip().splitlines()[0] if block.strip() else ""
    h = re.sub(r"^#+\s*", "", h)
    return h if len(h) <= width else h[:width - 3].rstrip() + "..."


def check_crit(text, need_rounds, need_external=False, maker=None):
    """Gate the crit log. need_external (M/L or public work): at least one external round, and the last
    round's own scores are capped per line at the latest external score + 1 (critique.md ship rule)."""
    rounds = crit_rounds(text)
    if not rounds:
        return "FAIL", "no scored round in CRIT.md"
    bad = []
    ext_flags = [is_external_round(r, maker) for r in rounds]
    n_ext = sum(ext_flags)
    capped = []
    if need_external and not n_ext:
        bad.append("no external round (M/L and public work need one; header `## Round N · external, <model>` "
                   "or a `Reviewer:` line; studio.py crit-external <job> --image ...)")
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
            if need_external and not ext_flags[-1]:
                # Latest external score per line, from external rounds before the last round.
                ext = {}
                for r, is_ext in zip(rounds[:-1], ext_flags[:-1]):
                    if is_ext:
                        for s in re.findall(r"(?m)^Scores:(.*)$", r)[-1:]:
                            ext.update(dict(parse_scores(s)[0]))
                eff = []
                for n, v in pairs:
                    if n in ext and v > ext[n] + 1:
                        capped.append(f"{n} {v}->{ext[n] + 1} (external {ext[n]})")
                        v = ext[n] + 1
                    eff.append((n, v))
                pairs = eff
            lo = min(v for _, v in pairs)
            low = [f"{n} {v}" for n, v in pairs if v < 4]
            if low:
                bad.append(f"lowest score {lo} (<4): " + ", ".join(low))
    if len(rounds) < need_rounds:
        bad.append(f"{len(rounds)}/{need_rounds} rounds")
    cap_note = ""
    if capped:
        last_ext = next(r for r, e in zip(reversed(rounds), reversed(ext_flags)) if e)
        cap_note = (f"capped at external+1 ({_round_title(last_ext)!r}): " + ", ".join(capped))
    if bad:
        return "FAIL", "; ".join(bad + ([cap_note] if cap_note else []))
    ext_note = f", {n_ext} external" if need_external else ""
    return "PASS", f"{len(rounds)} rounds{ext_note}, min {lo}" + (f"; {cap_note}" if cap_note else "")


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


def needs_external(job):
    """critique.md: the external crit is mandatory on M and L, and on anything public (job.json public: true).
    Size defaults to M, as in job_status."""
    pub = job.get("public")
    if isinstance(pub, str):
        pub = pub.strip().lower() in ("true", "yes", "1")
    return job.get("size", "M") in ("M", "L") or pub is True


# Step 0 niche research minimums per size: (linked works under "Best work", distinct sites).
RESEARCH_RULES = {"XS": (3, 1), "S": (3, 1), "M": (8, 3), "L": (8, 3)}
RESEARCH_HINT = ("write RESEARCH.md: '## Best work' with {works}+ linked renowned works from {doms}+ sites, "
                 "'## Insights', '## How this brief uses it' (references/niche-research.md)")


def _md_sections(text):
    """{lowercased '## heading': body} for every level-2 heading."""
    out = {}
    for block in re.split(r"(?m)^(?=##\s)", _strip_comments(text)):
        m = re.match(r"##\s+(.+?)\s*$", block.splitlines()[0]) if block.startswith("##") else None
        if m:
            out[m.group(1).strip().lower()] = block.split("\n", 1)[1] if "\n" in block else ""
    return out


def check_research(d, size):
    """Step 0: RESEARCH.md has enough linked renowned works from enough sites, plus Insights and
    'How this brief uses it'. Returns (status, detail)."""
    from urllib.parse import urlparse
    works, doms = RESEARCH_RULES.get(size, RESEARCH_RULES["M"])
    hint = RESEARCH_HINT.format(works=works, doms=doms)
    path = os.path.join(d, "RESEARCH.md")
    if not os.path.exists(path):
        return "FAIL", "RESEARCH.md missing: " + hint
    secs = _md_sections(_read(path))

    def body(name):
        key = next((k for k in secs if k.startswith(name)), None)
        return None if key is None else FILL_RE.sub("", secs[key]).strip()
    best = body("best work") or ""
    links = re.findall(r"https?://[^\s)\]>\"']+", best)
    urls = list(dict.fromkeys(links))
    sites = {re.sub(r"^www\.", "", urlparse(u).netloc.lower()) for u in urls} - {""}
    bad = []
    if len(urls) < works:
        bad.append(f"{len(urls)}/{works} linked works under Best work")
    if len(sites) < doms:
        bad.append(f"{len(sites)}/{doms} distinct sites")
    for name, label in (("insights", "Insights"), ("how this brief uses it", "How this brief uses it")):
        b = body(name)
        if not b or not re.sub(r"[\s\-*#]+", "", b):
            bad.append(f"empty '{label}'" if b is not None else f"no '{label}' section")
    if bad:
        return "FAIL", "; ".join(bad) + " -> " + hint
    return "PASS", f"{len(urls)} works from {len(sites)} sites"


def job_status(d):
    """Return (rows, ok). rows = [(step, PASS|FAIL|WARN|SKIP, detail)]."""
    job = _load_json(os.path.join(d, "job.json"), {})
    size = job.get("size", "M")
    need_refs, need_fams = SIZE_RULES.get(size, SIZE_RULES["M"])
    rows = [("0 research", *check_research(d, size))]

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

    rows.append(("8b slop", *slop_status(d, job, outs)))
    rows.append(("8c contrast", *contrast_status(d, job, outs)))
    rows.append(("8d in use", *probe_status(d, job, outs)))
    rows.append(("8e original", *originality_status(d, outs)))

    crit_p = os.path.join(d, "CRIT.md")
    st, detail = check_crit(_read(crit_p), 2 if size in ("M", "L") else 1,
                            need_external=needs_external(job), maker=job.get("maker"))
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


def slop_explained(crit_text, maker=None):
    """An external crit round that saw the slop sheet and wrote why the piece is not median
    (a `Slop:` line, or it names slop_sheet)."""
    for r in crit_rounds(crit_text):
        if is_external_round(r, maker) and (re.search(r"(?mi)^Slop:\s*\S", r) or "slop_sheet" in r):
            return True
    return False


def slop_status(d, job, outs):
    """references/slop-score.md gate. Banner/UI `generic` blocks M/L and public work until an external crit
    explains it; logo/poster `generic` and any `borderline` warn; distinct/unclear/no bank are INFO."""
    p = os.path.join(d, "qa", "slop_score.json")
    rep = _load_json(p, None)
    if not isinstance(rep, dict):
        return "INFO", "no slop_score.json (studio.py qa writes it; INFO, never a pass)"
    if rep.get("verdict") == "no bank":
        return "INFO", "slop score: no bank (INFO, never a pass)"
    res = [r for r in rep.get("results") or [] if isinstance(r, dict)]
    if not res:
        return "INFO", "slop score: no results (INFO, never a pass)"
    stale = [o for o in outs if _kind_of(o) == "image" and os.path.getmtime(o) > os.path.getmtime(p)]
    disc_default = str(job.get("discipline") or "").lower()
    generic = [r for r in res if r.get("verdict") == "generic"]
    hard = [r for r in generic if str(r.get("discipline") or disc_default).lower() in ("banner", "ui")]
    soft = [r for r in generic if r not in hard]
    border = [r for r in res if r.get("verdict") == "borderline"]

    def names(rs):
        return ", ".join(os.path.basename(str(r.get("image"))) for r in rs[:3])
    explained = slop_explained(_read(os.path.join(d, "CRIT.md")), job.get("maker"))
    detail = []
    st = "INFO"
    if hard:
        if needs_external(job) and not explained:
            st = "FAIL"
            detail.append(f"generic banner/UI ({names(hard)}): blocks M/L/public until an external crit round "
                          "opens qa/slop_sheet.jpg and writes a `Slop:` line on why it is not median, or redo it")
        else:
            st = "WARN"
            detail.append(f"generic banner/UI ({names(hard)})" + ("; external crit explained it" if explained else ""))
    if soft:
        st = "WARN" if st == "INFO" else st
        detail.append(f"generic logo/poster ({names(soft)}): answer it in CRIT.md (weak evidence on these)")
    if border:
        st = "WARN" if st == "INFO" else st
        detail.append(f"borderline ({names(border)}): read qa/slop_sheet.jpg")
    if stale:
        st = "WARN" if st == "INFO" else st
        detail.append("stale: images changed after slop_score.json; rerun studio.py qa")
    if not detail:
        detail.append(f"{len(res)} scored, none generic (INFO, never a pass)")
    return st, "; ".join(detail)


CONTRAST_GATED = {"ui", "web", "app", "banner", "poster"}


def contrast_targets(files, job_dir=None):
    """What text_contrast.py measures: every .html, every image with a sibling <stem>.boxes.json, and the job's
    make/site/*.html (the built site, before it is exported to out/)."""
    out = [f for f in files if os.path.splitext(f)[1].lower() in (".html", ".htm")]
    out += [f for f in files if os.path.splitext(f)[1].lower() in IMG
            and os.path.exists(os.path.splitext(f)[0] + ".boxes.json")]
    site = os.path.join(job_dir, "make", "site") if job_dir else None
    if site and os.path.isdir(site):
        out += sorted(os.path.join(r, f) for r, _, fs in os.walk(site) for f in fs
                      if os.path.splitext(f)[1].lower() in (".html", ".htm"))
    seen, uniq = set(), []
    for f in out:
        k = os.path.abspath(f)
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq


def contrast_status(d, job, outs):
    """references/finish-pass.md 'Text on photos': text measured against the real pixels behind it. A FAIL,
    a missing or a stale report blocks UI/web/app/banner/poster jobs; the crit cannot override it. Other
    disciplines get a WARN."""
    targets = contrast_targets(outs, d)
    if not targets:
        return "SKIP", "no HTML or image with a <stem>.boxes.json to measure"
    hard = str(job.get("discipline") or "").lower() in CONTRAST_GATED
    bad = "FAIL" if hard else "WARN"
    p = os.path.join(d, "qa", "text_contrast.json")
    rep = _load_json(p, None)
    if not isinstance(rep, dict):
        return bad, f"no qa/text_contrast.json for {len(targets)} file(s): studio.py qa {d}"
    stale = [t for t in targets if os.path.getmtime(t) > os.path.getmtime(p)]
    covered = [t for t in targets if any(_covers(f, t, d) for f in rep.get("files") or [])]
    unchecked = [t for t in targets if t not in covered]
    detail = []
    if stale:
        detail.append(f"stale: {len(stale)} file(s) changed after text_contrast.json; rerun studio.py qa")
    if unchecked:
        detail.append("not measured: " + ", ".join(os.path.relpath(t, d) for t in unchecked[:3]))
    st = rep.get("status")
    if st == "FAIL":
        fails = [r for r in rep.get("results") or [] if isinstance(r, dict) and r.get("status") == "FAIL"]
        worst = ", ".join(f"{r.get('text', '')[:24]!r}@{r.get('width', '-')} {r.get('worst10')}:1<{r.get('need')}"
                          for r in sorted(fails, key=lambda r: r.get("worst10") or 0)[:3])
        detail.append(f"{len(fails)} text box(es) below WCAG on the real background: {worst}; "
                      "fix per finish-pass.md 'Text on photos', see qa/text_contrast_*.png")
    elif st != "PASS":
        detail.append(f"status {st}: nothing measured (never a pass)")
    if detail:
        return bad, "; ".join(detail)
    n = len(rep.get("results") or [])
    return "PASS", f"{n} text boxes >= WCAG on the real pixels (worst 10%)"


PROBE_GATED = {"ui", "web", "app"}


def probe_pages(files, job):
    """HTML a visitor would open. A poster or banner typeset in HTML is a fixed canvas, not a page: outside
    UI, web and app jobs only files with a viewport meta tag count."""
    pages = [t for t in files if t.lower().endswith((".html", ".htm"))]
    if str(job.get("discipline") or "").lower() in PROBE_GATED:
        return pages
    return [t for t in pages if re.search(r"<meta[^>]+name\s*=\s*[\"']?viewport", _strip_comments(_read(t)), re.I)]


def probe_status(d, job, outs):
    """page_probe.py: the page used like a visitor. FAIL blocks UI, web and app jobs; others get a WARN."""
    pages = probe_pages(contrast_targets(outs, d), job)
    if not pages:
        return "SKIP", "no HTML page to use"
    bad = "FAIL" if str(job.get("discipline") or "").lower() in PROBE_GATED else "WARN"
    p = os.path.join(d, "qa", "page_probe.json")
    rep = _load_json(p, None)
    if not isinstance(rep, dict):
        return bad, f"no qa/page_probe.json for {len(pages)} page(s): studio.py qa {d}"
    detail = []
    parts = [os.path.join(r, f) for t in pages for r, _, fs in os.walk(os.path.dirname(t)) for f in fs
             if f.lower().endswith((".css", ".js", ".mjs"))]
    if any(os.path.getmtime(t) > os.path.getmtime(p) for t in pages + parts):
        detail.append("stale: a page, style or script changed after page_probe.json; rerun studio.py qa")
    unchecked = [t for t in pages if not any(_covers(f, t, d) for f in rep.get("files") or [])]
    if unchecked:
        detail.append("not probed: " + ", ".join(os.path.relpath(t, d) for t in unchecked[:3]))
    found = [f for r in rep.get("results") or [] for f in r.get("findings") or []]
    rules = sorted({f["rule"] for f in found if f.get("level") == "FAIL"})
    if rules or rep.get("status") != "PASS":
        detail.append("broken in use: " + (", ".join(rules) or str(rep.get("status"))))
    if detail:
        return bad, "; ".join(detail)
    warns = sorted({f["rule"] for f in found})
    return "PASS", "page works in use" + (f" (look at: {', '.join(warns)})" if warns else "")


def originality_status(d, outs):
    """originality.py: an output that reuses a ref we may only learn from is blocked on every discipline."""
    imgs = [o for o in outs if os.path.splitext(o)[1].lower() in IMG]
    p, refs_p = os.path.join(d, "qa", "originality.json"), os.path.join(d, "refs", "refs.json")
    rep, refs = _load_json(p, None), _load_json(refs_p, [])
    refs = [r for r in refs if isinstance(r, dict) and str(r.get("kind") or "").lower() != "synthetic"
            and os.path.splitext(str(r.get("file") or ""))[1].lower() in IMG] if isinstance(refs, list) else []
    if not imgs or not refs:
        return "SKIP", "no output images or no real ref images to compare"
    if not isinstance(rep, dict):
        return "WARN", f"not compared with the refs: studio.py qa {d}"
    hits = [x for x in rep.get("pairs") or [] if x.get("level") == "FAIL"]
    if hits:
        return "FAIL", "; ".join(f"{os.path.basename(x['file'])} reuses {x['ref']}" for x in hits[:3])
    if any(os.path.getmtime(o) > os.path.getmtime(p) for o in [*imgs, refs_p]):
        return "FAIL", "stale: an image or refs.json changed after originality.json; rerun studio.py qa"
    unchecked = [o for o in imgs if not any(_covers(f, o, d) for f in rep.get("files") or [])]
    if unchecked:
        return "FAIL", "not compared: " + ", ".join(os.path.relpath(o, d) for o in unchecked[:3])
    if rep.get("status") != "PASS":
        return "FAIL", f"status {rep.get('status')}: nothing compared"
    n = len(rep.get("pairs") or [])
    return ("WARN", f"{n} pair(s) to look at in qa/originality.json") if n else \
        ("PASS", f"no reused picture against {rep.get('refs')} refs")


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


# ---------------------------------------------------------------- external crit

def find_agy():
    """The Antigravity CLI (Gemini), PATH first then ~/.local/bin. None when absent."""
    for cand in (shutil.which("agy"), os.path.expanduser("~/.local/bin/agy")):
        if cand and os.path.exists(cand):
            return cand
    return None


def _md_section(text, start, stops):
    i = text.find(start)
    if i < 0:
        return ""
    j = min([k for k in (text.find(s, i + len(start)) for s in stops) if k > 0] or [len(text)])
    return text[i + len(start):j].strip()


def _brief_field(brief, key):
    m = re.search(r"(?mi)^-\s*\*\*" + re.escape(key) + r":\*\*\s*(.+)$", brief)
    v = FILL_RE.sub("", m.group(1)).strip() if m else ""
    return v


def build_external_prompt(job_dir, files, refs=(), market=None, language=None):
    """critique.md's external-crit prompt shape, filled from BRIEF.md and job.json. No maker scores,
    rationale or idea sheet go in (they anchor the reviewer)."""
    crit_md = _read(os.path.join(ROOT, "references", "critique.md"))
    shape = _md_section(crit_md, "**Prompt shape**", ["**How to log it.**"])
    m = re.search(r"```\n(.*?)```", shape, flags=re.S)
    tmpl = m.group(1).strip() if m else (
        "You are a strict senior art director in <market> reviewing work for <audience>. You did not make it.\n"
        "Brief: <one line>. Refs it must beat: <2 files>. Files: <list>.\nScore 1-5 on: concept, hierarchy, type, "
        "colour, space, craft, originality, fit, scroll-stop, reach (n/a if not social), benchmark (against the "
        "best renowned work in the niche),\nusing these anchors: "
        "<paste the anchors>. A 4 means you would ship it unchanged.\nThen: the three worst problems, each with "
        "where it is and the fix. Then: would a native <language> reader\nflag anything? No praise.")
    anchors = _md_section(crit_md, "## The lines, with anchors", ["### Discipline checks", "## The external crit"])
    job = _load_json(os.path.join(job_dir, "job.json"), {})
    job = job if isinstance(job, dict) else {}
    brief = _strip_comments(_read(os.path.join(job_dir, "BRIEF.md")))
    one_line = (_brief_field(brief, "Proposition") or _brief_field(brief, "The one thing")
                or job.get("name") or os.path.basename(os.path.abspath(job_dir)))
    fills = {
        "<market>": market or job.get("market") or "the brief's market",
        "<audience>": _brief_field(brief, "Audience") or "the brief's audience",
        "<one line>": one_line,
        "<2 files>": ", ".join(refs) if refs else "none supplied",
        "<list>": ", ".join(files),
        "<paste the anchors>": "\n\n" + anchors + "\n\n" if anchors else "the 1-5 anchors (4 = ship unchanged)",
        "<language>": language or job.get("language") or "local-language",
    }
    for k, v in fills.items():
        tmpl = tmpl.replace(k, str(v))
    return (tmpl + "\n\nOpen and look at every file listed (they are in your working folder). Do not edit, create "
            "or delete anything; no browser, no URLs.\nEnd your reply with exactly these two lines, scores as "
            "`name N` pairs separated by ` · ` (n/a allowed):\n"
            "Scores: concept N · hierarchy N · type N · colour N · space N · craft N · originality N · fit N · "
            "scroll-stop N · reach N · benchmark N\nBeat-the-ref: better or worse than which ref at what, or `none named`\n")


def parse_external_reply(reply):
    """(scores_line, beat_line) from a reviewer reply; scores_line None when no readable Scores line."""
    scores, beat = None, None
    for raw in reply.splitlines():
        line = re.sub(r"[*`_]", "", raw).strip().lstrip("-> ").strip()
        m = re.match(r"(?i)^scores(?:\s*\(verbatim\))?\s*:\s*(.+)$", line)
        if m:
            pairs, bad = parse_scores(m.group(1))
            if pairs and not bad:
                nas = [re.sub(r"\s*[:=]?\s+n/a$", "", p.strip(), flags=re.I).lower()
                       for p in re.split(r"[·•|,;]", re.sub(r"\([^)]*\)", "", m.group(1)))
                       if re.search(r"\sn/a$", p.strip(), flags=re.I)]
                scores = " · ".join([f"{n} {v}" for n, v in pairs] + [f"{n} n/a" for n in nas])
        m = re.match(r"(?i)^beat[- ]the[- ]ref\s*:\s*(\S.*)$", line)
        if m:
            beat = m.group(1).strip()
    return scores, beat


def _next_n(dirpath, pattern):
    n = 0
    if os.path.isdir(dirpath):
        for f in os.listdir(dirpath):
            m = re.fullmatch(pattern, f)
            if m:
                n = max(n, int(m.group(1)))
    return n + 1


def cmd_crit_external(argv):
    import argparse
    import tempfile
    p = argparse.ArgumentParser(prog="studio crit-external",
                                description="Cold external crit via agy (Gemini); logs a round in CRIT.md.")
    p.add_argument("job")
    p.add_argument("--image", action="append", required=True, help="rendered file(s) or a contact sheet; repeatable")
    p.add_argument("--ref", action="append", default=[], help="the best real refs it must beat (up to 2)")
    p.add_argument("--market")
    p.add_argument("--language")
    p.add_argument("--model", help="agy driver model (agy models)")
    p.add_argument("--reviewer", help="name logged in CRIT.md (default: Gemini via agy)")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--print-prompt", action="store_true", help="print the prompt only, never run agy")
    a = p.parse_args(argv)
    for f in a.image + a.ref:
        if not os.path.isfile(f):
            print(f"studio crit-external: no such file {f}", file=sys.stderr)
            return 2
    agy = None if a.print_prompt else find_agy()
    names = [os.path.basename(f) for f in a.image]
    rnames = [os.path.basename(f) for f in a.ref[:2]]
    prompt = build_external_prompt(a.job, names if agy else a.image, rnames if agy else a.ref[:2],
                                   a.market, a.language)
    if not agy:
        if not a.print_prompt:
            print("studio crit-external: agy not found (~/.local/bin/agy or PATH). Give this prompt and the files "
                  "to a reviewer from another model family, then log its reply as a `## Round N · external, "
                  "<model>` round in CRIT.md.\n", file=sys.stderr)
        print(prompt)
        return 0
    work = tempfile.mkdtemp(prefix="crit_ext_")  # cold room: only the files, never CRIT.md or the idea sheet
    for f in a.image + a.ref[:2]:
        shutil.copy2(f, os.path.join(work, os.path.basename(f)))
    cmd = [agy, "-p", prompt, "--sandbox", "--dangerously-skip-permissions", "--output-format", "text",
           "--print-timeout", f"{a.timeout}s"] + (["--model", a.model] if a.model else [])
    try:
        r = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=a.timeout + 60, start_new_session=True)
    except subprocess.TimeoutExpired:
        print(f"studio crit-external: agy timed out after {a.timeout}s", file=sys.stderr)
        return 1
    reply = (r.stdout or "").strip()
    if not reply:
        print(f"studio crit-external: agy exited {r.returncode} with no reply: {(r.stderr or '').strip()[-500:]}",
              file=sys.stderr)
        return 1
    reviewer = a.reviewer or ("Gemini via agy" + (f" ({a.model})" if a.model else ""))
    qa = os.path.join(a.job, "qa")
    os.makedirs(qa, exist_ok=True)
    n = _next_n(qa, r"external_crit_r(\d+)\.md")
    rel = f"qa/external_crit_r{n}.md"
    with open(os.path.join(a.job, rel), "w", encoding="utf-8") as f:
        f.write(f"# External crit r{n} · {date.today().isoformat()} · {reviewer}\n\nFiles: {', '.join(a.image)}\n"
                f"Refs: {', '.join(a.ref[:2]) or 'none'}\n\n## Prompt\n\n```\n{prompt}```\n\n## Reply (verbatim)\n\n"
                f"{reply}\n")
    scores, beat = parse_external_reply(reply)
    print(reply)
    if not scores:
        print(f"\nstudio crit-external: reply saved to {rel}, but it has no readable Scores line; "
              "CRIT.md not changed. Log the round by hand.", file=sys.stderr)
        return 1
    crit_p = os.path.join(a.job, "CRIT.md")
    rnd = len(crit_rounds(_read(crit_p))) + 1
    block = (f"\n## Round {rnd} · {date.today().isoformat()} · external, {reviewer} · its scores, not ours\n"
             f"Reviewer: {reviewer}\nViewed: {', '.join(a.image)}\nReply: {rel} (verbatim)\n"
             f"Scores: {scores}\nBeat-the-ref: {beat or 'none named'}\n"
             "Fix (taken): <<fill: each external problem you fixed>>\nNot taken (why): <<fill: or none>>\n")
    with open(crit_p, "a", encoding="utf-8") as f:
        f.write(block)
    print(f"\nstudio crit-external: saved {rel}; appended Round {rnd} (external) to CRIT.md")
    return 0


# ---------------------------------------------------------------- qa router

# Flags each checker understands. Valued flags take the next argument. --no-ocr goes to both.
GATE_VALUED = {"--display", "--min-scale", "--tokens", "--min-long"}
GATE_BOOL = {"--sold", "--allow-violet", "--no-ocr", "--generated", "--ui", "--no-slop", "--json-only"}
VQA_VALUED = {"--target", "--lufs", "--lufs-tol", "--tp-max", "--max-duration", "--freeze-warn"}
VQA_BOOL = {"--allow-silent", "--no-ocr"}
PRINT_VALUED = {"--min-ppi", "--ink-limit", "--gamut-de", "--cmyk-profile", "--min-line-mm", "--max-threads"}
STUDIO_VALUED = {"--out", "--job"}
STUDIO_BOOL = {"--strict-fonts", "--no-slop-score"}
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
    """The job folder (has job.json): --job, else a path or a parent up to eight levels up."""
    cands = [explicit] if explicit else []
    for p in paths:
        ap = os.path.abspath(p)
        base = ap if os.path.isdir(ap) else os.path.dirname(ap)
        for _ in range(9):
            cands.append(base)
            base = os.path.dirname(base)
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


QA_HELP = """usage: studio.py qa <paths...> [--out DIR] [--job DIR] [flags]

Routes every file to its checker: images -> qa_gate.py (qa/qa_report.json), video -> video_qa.py (one merged
qa/video_qa.json), code/svg -> fonts audit (qa/type_audit.json), pdf/tif -> print_check.py when job.json has
print_size. A job folder (has job.json) scans only its out/ folder; refs/, make/ and qa/ are never gated.
Text contrast (qa/text_contrast.json): every .html (plus the job's make/site/) and every image with a sibling
<stem>.boxes.json, measured against the real pixels behind the text (worst 10%); status blocks UI/banner/poster.

  --out DIR            report folder (default: the job's qa/, else ./qa)
  --job DIR            the job folder, when the paths are outside it
  --strict-fonts       type audit WARNs fail
image gate:  --display WxH --min-scale N --tokens F --min-long N --sold --allow-violet --no-ocr --generated
             --ui --no-slop --json-only
video:       --target T --lufs N --lufs-tol N --tp-max N --max-duration S --freeze-warn S --allow-silent
print:       --min-ppi N --ink-limit N --gamut-de N --cmyk-profile P --min-line-mm N --max-threads N
pass-through: --gate-arg X, --vqa-arg X, --print-arg X hand any other flag to that checker verbatim.
"""


def expand_job_dirs(paths):
    """A job folder (has job.json) means its out/ folder: refs, drafts in make/ and qa sheets are not
    deliverables. Other paths pass through unchanged."""
    out = []
    for p in paths:
        if os.path.isdir(p) and os.path.exists(os.path.join(p, "job.json")):
            o = os.path.join(p, "out")
            print(f"studio qa: {p} is a job folder; checking {o} only")
            if os.path.isdir(o):
                out.append(o)
        else:
            out.append(p)
    return out


SLOP_DISCIPLINES = ("logo", "banner", "poster", "ui")
SLOP_MODEL = "clip-l14"


READ_DISCIPLINES = {"banner", "slides", "slide", "deck", "presentation", "social"}


def readability_targets(imgs, job):
    """Banners and slides are read small (README column, phone feed): the whole job when its discipline says so,
    else only files whose name says banner/slide."""
    if str(job.get("discipline") or "").lower() in READ_DISCIPLINES:
        return list(imgs)
    return [f for f in imgs if re.search(r"banner|slide|deck", os.path.basename(f), flags=re.I)]


def slop_bank_ready(model=SLOP_MODEL):
    """Is a built slop_score bank on disk? Checked by file, so qa never loads torch/CLIP without one."""
    root = os.path.expanduser(os.environ.get("NO_SLOP_CACHE") or "~/.cache/no-slop-studio")
    b = os.path.join(root, "banks", model)
    return all(os.path.exists(os.path.join(b, f)) for f in ("emb.npy", "items.json", "calibration.json"))


def _write_slop_info(out, verdict, note):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "slop_score.json"), "w") as f:
        json.dump({"tool": "slop_score", "status": "INFO", "verdict": verdict, "note": note, "results": []}, f,
                  indent=2)


def slop_score_qa(imgs, out, job):
    """references/slop-score.md: score out/ images against the local banks as INFORMATION. Writes
    <out>/slop_score.json (+ slop_sheet.jpg). Missing bank = INFO 'no bank', never a pass. Never fails qa."""
    disc = str(job.get("discipline") or "").lower()
    disc = disc if disc in SLOP_DISCIPLINES else "auto"
    if not slop_bank_ready():
        note = ("no built bank: slop_score.py bank pull-pro, bank gen-slop, bank build (local only). "
                "INFO, not a pass.")
        _write_slop_info(out, "no bank", note)
        print(f"  slop score: no bank (INFO, not a pass) -> {os.path.join(out, 'slop_score.json')}")
        return
    load_brake.wait_for_load(label="slop_score (CLIP)")
    rc = run_tool("slop", ["score", *imgs, "--discipline", disc, "--sheet", os.path.join(out, "slop_sheet.jpg"),
                           "--json", os.path.join(out, "slop_score.json")])
    if rc == 3:
        _write_slop_info(out, "no bank", "slop_score.py found no usable bank. INFO, not a pass.")
    print(f"  slop score ({disc}): information for the crit, not a pass -> {os.path.join(out, 'slop_score.json')}")


def cmd_qa(argv):
    if any(a in ("-h", "--help") for a in argv):
        print(QA_HELP)
        return 0
    try:
        paths, opts, gate, vqa, prn = split_qa_args(argv)
    except ValueError as e:
        print(f"studio qa: {e}", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)  # headers print before each child's output, not after
    imgs, vids, code, prints = [], [], [], []
    out = opts.get("--out") or default_qa_out(paths, opts.get("--job"))
    paths = expand_job_dirs(paths)
    for p in paths:
        walk = [p] if os.path.isfile(p) else sorted(os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs)
        for f in walk:
            ext = os.path.splitext(f)[1].lower()
            (imgs if ext in IMG else vids if ext in VID else code if ext in CODE
             else prints if ext in PRINT_EXT else []).append(f)
    if out is None:
        print("studio qa: pass --out <job>/qa (refusing to write reports into the skill repo's own qa/)",
              file=sys.stderr)
        return 2
    rc = 0
    tc = contrast_targets(imgs + code, find_job(paths, opts.get("--job")))
    if tc:
        print(f"== text contrast on the real pixels ({len(tc)} files)")
        rc |= run_tool("contrast", [*tc, "--out", out])
    job_d = find_job(paths, opts.get("--job"))
    job_j = _load_json(os.path.join(job_d or "", "job.json"), {})
    pages = probe_pages(tc, job_j)
    if pages:
        print(f"== page probe: scroll, focus, hover, reduced motion ({len(pages)} pages)")
        probed = run_tool("probe", [*pages, "--out", out])
        other = job_d and str(job_j.get("discipline") or "").lower() not in PROBE_GATED
        rc |= 0 if other and probed == 1 else probed
    if imgs and job_d and os.path.exists(os.path.join(job_d, "refs", "refs.json")):
        print("== originality: out/ against the job's own refs")
        rc |= run_tool("originality", [job_d, "--out", out])
    if imgs:
        print(f"== image gate ({len(imgs)} files)")
        rc |= run_tool("gate", [*imgs, "--out", out, *gate])
        job_q = _load_json(os.path.join(find_job(paths, opts.get("--job")) or "", "job.json"), {})
        small = readability_targets(imgs, job_q)
        if small:
            print(f"== readability at 880/440 px ({len(small)} banner/slide files)")
            rc |= run_tool("read", [*small, "--out", out])
        if not opts.get("--no-slop-score"):
            print(f"== slop score ({len(imgs)} files, information)")
            slop_score_qa(imgs, out, _load_json(os.path.join(find_job(paths, opts.get("--job")) or "", "job.json"),
                                                {}))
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
    if not (imgs or vids or code or checked_print or tc):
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
    if cmd == "crit-external":
        return cmd_crit_external(argv)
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
