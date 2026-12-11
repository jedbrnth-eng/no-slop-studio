#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy", "vtracer", "fonttools", "skia-pathops", "uharfbuzz"]
# ///
"""logo_lab: the sketch-to-mark bench. Volume first, then trace, redraw, letter, print, test at size.

Why this exists: marks hand-written as SVG by a language model come out as stiff primitives (circles, rounded
rects, font outlines overlapped by hand), picked before anyone explored, with no drawn craft and no print reality.
Real identity work goes thumbnails (dozens to hundreds) -> cull -> trace -> redraw on extrema -> optical fixes ->
lettering by glyph surgery -> test at 16 px and in the world. See references/logo-craft.md.

  logo_lab.py explore --brief BRIEF.md --n 48 --out lab/            # numbered sketch thumbnails + contact sheet
  logo_lab.py explore --brief BRIEF.md --sketch-dir scans/ --out lab/ # add Jed's own scans (they come first)
  logo_lab.py pick 7 19 33 --lab lab/                               # copy picks to lab/picks/
  logo_lab.py rerender --lab lab/ --size 768x768                    # picks again at full size, same prompt + seed
  logo_lab.py finish --lab lab/ --provider agy [--text "No-Slop"]   # generator finish pass, pick as reference
  logo_lab.py vectorize --lab lab/ [--engine vtracer|potrace|builtin] [--stroke 0.05] [--overshoot 2]
  logo_lab.py vectorize sketch.png --out mark.svg                   # one file
  logo_lab.py clean raw.svg --out clean.svg [--tol 0.35] [--overshoot 2.5] [--grid 0.5]
  logo_lab.py letter "No-Slop" --font Font.ttf --out wordmark.svg --op join:1 --op cut:3:0.5:-12:18 --op inktrap:0.5
  logo_lab.py texture mark.svg --out print.png [--paper paper.jpg | --fetch-paper Paper001] [--spread 1.2]
  logo_lab.py sheet mark.svg --out sheet.png [--ink "#111"] [--paper-color "#f4f4f1"]
  logo_lab.py folio mark.svg [alt.svg] --wordmark wm.svg --brand "#d23a1e" --name "Brand" --out folio.png

Policy (owner, 2026-12): the image generator (e.g. Nano Banana via agy) is the primary route for exploration AND
for finished raster brand imagery; SVG/code is for vector masters, icons, mockups and exact type. So the loop is
explore -> pick -> finish (generator, pick as reference) -> vectorize the chosen finish for the master.

explore  Builds a deterministic plan that crosses idea seeds (from the brief's "Idea seeds" list or --seed) with
         drawing tools (marker, brush pen, 4B pencil, chisel marker, dry brush...) and approaches (silhouette,
         negative space, one continuous line, stamp block...). Each prompt asks for a black-on-white sketchbook
         thumbnail with NO lettering. Calls scripts/gen_image.py per sketch (free routes by default), records
         provenance (model, provider, prompt, seed, sha256) in lab.json, and draws a numbered contact sheet for the
         cull. --dry-run prints the plan. --env-file reads provider key NAMES it knows from a dotenv file into the
         child process environment (values are never printed).
pick     Copies chosen numbers into picks/ and records them in lab.json.
vectorize  Cleans the scan (flat-field, Otsu, specks), optionally redraws it monoline (--stroke = fraction of the
         mark size; skeleton + round nib), traces (vtracer > potrace > built-in), then runs `clean`. Writes
         NN.raw.svg, NN.clean.svg and NN.compare.png (sketch | raw trace with nodes | clean with nodes + handles).
clean    Refits every outline the way a lettering artist redraws: corners kept (bevelled corners merged), curves
         refit with the fewest cubics inside --tol (% of mark size), nodes moved onto x/y extrema with 0/90 deg
         handles, near-straight curves made lines, near-axis lines snapped exactly, optional --overshoot (round
         extrema pushed past flat tops/bottoms by N% of height) and --grid snapping. Reports nodes before/after,
         % axis handles and the raster IoU against the input so a cleanup can't quietly change the drawing.
letter   Real glyph surgery with fontTools + skia-pathops on an OFL font (variable axes via --axis wght=800):
         join (letters bridged and boolean-unioned into one outline), bar (a drawn connecting stroke), cut (a
         slice/stencil cut-in), terminal (angled terminals), inktrap (notches in acute junctions), kern/track/
         shift/scale/alt. The result is ONE overlap-free outline (no stacked font outlines). Writes a before/after.
texture  Presentation only: ink spread with ragged gain, mottled density, paper tooth dropouts, misregistration of
         colour layers, on a real CC0 paper scan (ambientCG via scripts/assets.py) or labelled procedural paper.
sheet    The mark at 16/32/64/512 px, light/dark, one colour, and in three contexts (browser tab + avatar list,
         die-cut sticker on a dark lid, one-colour print on paper).
finish   Generator finishing pass: each pick (or its clean SVG with --from-clean) goes to gen_image.py as the
         reference image. --text asks for exact lettering; the result is kept as usable lettering only when
         tesseract OCR reads it back exactly (recorded in lab.json), otherwise set the words with `letter`.
folio    Logofolio presentation sheet: hero on the brand colour, ink/reversed/brand colourway tiles, an honest
         construction tile (shared node lines, nodes, handles), a mark + wordmark lockup, app icon, and small
         application tiles (16 px tab, 32 px, print, sticker, spot colour, tee). See references/human-craft.md.

AI sketches are raw exploration: trace, redraw and refine them; never ship one raw. AI-drawn lettering is used only
when OCR-verified, and the vector master's lettering is rebuilt with `letter` or by a human letterer.
"""
import argparse
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ============================================================================================ explore plan

TOOLS = [
    ("marker", "a fat black Sharpie marker, confident single strokes, slightly bleeding into the paper"),
    ("brush", "a Pentel pocket brush pen, swelling and tapering strokes, crisp ink"),
    ("pencil", "a soft 4B pencil, dark graphite, loose construction lines left visible"),
    ("chisel", "a chisel-tip black marker, flat broad-nib strokes with thick-thin contrast"),
    ("drybrush", "a dry brush and black sumi ink, rough edges and dry streaks"),
    ("fineliner", "a 0.8 mm black fineliner, filled-in solid shapes, hand-drawn not ruled"),
    ("grease", "a black china marker (grease pencil), waxy textured strokes"),
    ("cutpaper", "black paper cut with scissors and glued flat, slightly uneven cut edges"),
]

APPROACHES = [
    ("silhouette", "one bold solid silhouette that reads from across a room"),
    ("negative", "a shape that hides a second shape in its negative space"),
    ("oneline", "drawn as one continuous line without lifting the pen"),
    ("stamp", "a heavy solid stamp-like block with a shape cut out of it"),
    ("gesture", "a quick gestural doodle, energy over precision, lopsided on purpose"),
    ("character", "a tiny deadpan character with attitude, drawn with very few marks"),
]

SKETCH_STYLE = ("Hand-drawn logo thumbnail sketch made with {tool}, black ink on white paper. Subject: {seed}. "
                "Approach: {approach}. One bold mark centred with plenty of white space, flat like a scan, "
                "no shading, no text, no letters, no words.")

SEED_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def short_prompt(item):
    """Fallback prompt for content-filtered sketches: idea + tool only."""
    tool = dict(TOOLS).get(item.get("tool"), "a black marker").split(",")[0]
    return "Simple black ink logo sketch on white paper, drawn with %s: %s. No text." % (tool, item.get("idea") or
                                                                                         item.get("seed"))


def seeds_from_brief(text):
    """Idea seeds from a brief: bullet lines under a heading that contains 'seed' (case-insensitive).
    `- name: description` or `- description`. Returns [(name, description)]."""
    seeds, on = [], False
    for line in text.splitlines():
        if re.match(r"^\s*#{1,6}\s", line):
            on = "seed" in line.lower()
            continue
        if not on:
            continue
        m = re.match(r"^\s*[-*]\s+(.+)$", line) or re.match(r"^\s*\d+[.)]\s+(.+)$", line)
        if m:
            body = m.group(1).strip().replace("**", "")
            name, _, desc = body.partition(":")
            if desc.strip():
                seeds.append((name.strip(), desc.strip()))
            else:
                seeds.append((body[:24], body))
    return seeds


def parse_seed_arg(s):
    name, _, desc = s.partition(":")
    return (name.strip(), desc.strip()) if desc.strip() else (s[:24], s)


def plan_explore(seeds, n, base_seed=7, tools=TOOLS, approaches=APPROACHES):
    """Deterministic exploration plan: seeds round-robin, tools and approaches rotate at different rates so the
    batch covers the seed x tool x approach space instead of 48 near-twins. Pure (tested offline)."""
    if not seeds:
        raise ValueError("no idea seeds: add an 'Idea seeds' list to the brief or pass --seed")
    items = []
    k = len(seeds)
    for i in range(n):
        si = i % k
        rnd = i // k
        tool = tools[(rnd + si * 3) % len(tools)]
        appr = approaches[(rnd * 5 + si) % len(approaches)]
        name, desc = seeds[si]
        prompt = SKETCH_STYLE.format(tool=tool[1], seed=desc, approach=appr[1])
        items.append({"n": i + 1, "seed_id": SEED_LETTERS[si % len(SEED_LETTERS)], "seed": name, "idea": desc,
                      "tool": tool[0],
                      "approach": appr[0], "prompt": prompt, "gen_seed": base_seed * 1000 + i})
    return items


KNOWN_ENV = {"NVIDIA_API_KEY", "HF_TOKEN", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "FAL_KEY"}


def load_env_names(path):
    """Read only the provider key names we know from a dotenv file. Returns a dict for a child env.
    Never prints values."""
    out = {}
    if not path:
        return out
    with open(os.path.expanduser(path)) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.replace("export ", "").strip()
            if k in KNOWN_ENV:
                out[k] = v.strip().strip('"').strip("'")
    return out


def lab_path(lab):
    return os.path.join(lab, "lab.json")


def load_lab(lab):
    p = lab_path(lab)
    if os.path.exists(p):
        return json.load(open(p))
    return {"items": [], "picks": [], "seeds": []}


def save_lab(lab, data):
    os.makedirs(lab, exist_ok=True)
    tmp = lab_path(lab) + ".tmp"
    json.dump(data, open(tmp, "w"), indent=2)
    os.replace(tmp, lab_path(lab))


def sha256_file(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


NO_SEED_SHIM = r"""
import sys
sys.path.insert(0, sys.argv[1])
import gen_image as g
_b = g.build_request
def _nb(*a, **k):
    r = _b(*a, **k)
    if isinstance(r.get("json"), dict):
        r["json"].pop("seed", None)
    return r
g.build_request = _nb
sys.exit(g.main(sys.argv[2:]))
"""


MFLUX_RUNNER = r"""
import json, sys, time
from mflux.models.z_image.cli.z_image_turbo_generate import build_parser, ZImageTurboCommand
jobs = json.load(open(sys.argv[1]))
base = ["--prompt", "x", "--width", str(jobs["w"]), "--height", str(jobs["h"]), "--steps", str(jobs["steps"])]
if jobs.get("model"):
    base += ["--model", jobs["model"], "--base-model", "z-image-turbo"]
sys.argv = ["mflux"] + base
args = build_parser().parse_args()
model = ZImageTurboCommand.load(args)
for j in jobs["items"]:
    t = time.time()
    img = ZImageTurboCommand.generate(model, args, j["seed"], j["prompt"])
    img.save(path=j["out"], export_json_metadata=False)
    print("DONE", j["n"], round(time.time() - t, 1), flush=True)
"""


def mflux_python():
    exe = shutil.which("mflux-generate-z-image-turbo")
    if not exe:
        return None
    first = open(exe).readline().strip()
    return first[2:] if first.startswith("#!") and os.path.exists(first[2:]) else None


def run_mflux_batch(plan, sk_dir, model, size, on_done, steps=9):
    """Free local route: one mflux process (model loaded once) renders the whole plan. Records provenance itself."""
    py = mflux_python()
    if not py:
        raise SystemExit("explore: --provider mflux-batch needs `uv tool install mflux`")
    w, h = (int(v) for v in size.lower().split("x"))
    model = model or "mflux-community/z-image-turbo-mflux-q4"
    jobs = {"w": w, "h": h, "steps": steps, "model": model,
            "items": [{"n": it["n"], "seed": it["gen_seed"], "prompt": it["prompt"],
                       "out": os.path.join(sk_dir, "sketch_%02d.png" % it["n"])} for it in plan]}
    jf = os.path.join(sk_dir, ".mflux_jobs.json")
    json.dump(jobs, open(jf, "w"))
    by_n = {it["n"]: it for it in plan}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import load_brake
    load_brake.wait_for_load(label="mflux batch (local model)")
    p = subprocess.Popen([py, "-c", MFLUX_RUNNER, jf], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log = []
    for line in p.stdout:
        if not line.startswith("DONE"):
            log.append(line.rstrip())
            continue
        if line.startswith("DONE"):
            _, n, secs = line.split()
            it = by_n[int(n)]
            on_done(it, os.path.join(sk_dir, "sketch_%02d.png" % int(n)),
                    {"provider": "mflux (local)", "model": "z-image-turbo / " + model,
                     "date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "secs": float(secs)})
    p.wait()
    os.remove(jf)
    if p.returncode:
        print("  mflux failed:\n    " + "\n    ".join(log[-8:]))
    return p.returncode


def run_gen(item, out_dir, provider, model, size, env, timeout):
    """One gen_image.py call in its own temp folder (its provenance.json is per folder, so no write races)."""
    tmp = tempfile.mkdtemp(prefix="sk%02d_" % item["n"], dir=out_dir)
    gen = [sys.executable, os.path.join(HERE, "gen_image.py")]
    if provider == "nvidia" and (model or "").startswith("flux.2-klein"):
        # NVIDIA's klein endpoint rejects any "seed" field (HTTP 422) and gen_image.py always sends one; drop it
        # here until gen_image.py learns that (provenance then records the requested seed, which was not used)
        gen = [sys.executable, "-c", NO_SEED_SHIM, HERE]
    cmd = gen + ["--provider", provider, "--prompt", item["prompt"],
           "--size", size, "--seed", str(item["gen_seed"]), "--out", tmp, "--name", "sketch_%02d" % item["n"],
           "--timeout", str(timeout)]
    if model:
        cmd += ["--model", model]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60, env=env)
        if r.returncode != 0 and "seed" in (r.stderr + r.stdout) and "--seed" in cmd:
            # some hosted models reject a seed field (NVIDIA flux.2-klein); retry without it, record seed=None
            k = cmd.index("--seed")
            cmd = cmd[:k] + cmd[k + 2:]
            item["gen_seed"] = None
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60, env=env)
        if r.returncode != 0 and "CONTENT_FILTERED" in (r.stderr + r.stdout):
            # hosted safety filters trip on long style strings: retry once with the short prompt
            k = cmd.index("--prompt")
            item["prompt"] = short_prompt(item)
            cmd = cmd[:k + 1] + [item["prompt"]] + cmd[k + 2:]
            item["prompt_retry"] = "short (first prompt content-filtered)"
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60, env=env)
    except subprocess.TimeoutExpired:
        return item, None, "timeout"
    files = [f for f in os.listdir(tmp) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if r.returncode != 0 or not files:
        shutil.rmtree(tmp, ignore_errors=True)
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-1:] or ["?"]
        return item, None, tail[0][:200]
    src = os.path.join(tmp, sorted(files)[0])
    prov = []
    pj = os.path.join(tmp, "provenance.json")
    if os.path.exists(pj):
        try:
            d = json.load(open(pj))
            prov = d if isinstance(d, list) else d.get("entries", [])
        except Exception:
            prov = []
    meta = prov[0] if prov else {}
    ext = os.path.splitext(src)[1].lower()
    try:
        g = np.asarray(Image.open(src).convert("L").resize((64, 64)), np.float32)
        blank = g.std() < 2.0
    except Exception:
        blank = True
    if blank:  # e.g. a filtered/broken endpoint that answers 200 with a solid black frame
        shutil.rmtree(tmp, ignore_errors=True)
        return item, None, "blank image from %s (solid frame; provider filtered or broken)" % (model or provider)
    dst = os.path.join(out_dir, "sketch_%02d%s" % (item["n"], ext))
    shutil.move(src, dst)
    shutil.rmtree(tmp, ignore_errors=True)
    return item, (dst, meta), None


def cmd_explore(a):
    lab = a.out
    sk_dir = os.path.join(lab, "sketches")
    os.makedirs(sk_dir, exist_ok=True)
    seeds = [parse_seed_arg(s) for s in (a.seed or [])]
    brief_text = open(a.brief).read() if a.brief else ""
    if not seeds and brief_text:
        seeds = seeds_from_brief(brief_text)
    data = load_lab(lab)
    data.update({"brief": a.brief, "seeds": [{"id": SEED_LETTERS[i], "name": s[0], "idea": s[1]}
                                              for i, s in enumerate(seeds)],
                 "rule": "AI sketches are raw exploration material: trace, redraw, refine. Never ship raw. "
                         "Never use AI-drawn text."})
    start = 1 + max([it["n"] for it in data["items"]] or [0])
    # human scans first: they are the best material and get the lowest numbers
    if a.sketch_dir:
        for f in sorted(os.listdir(a.sketch_dir)):
            if not f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff")):
                continue
            src = os.path.join(a.sketch_dir, f)
            if any(it.get("source_file") == os.path.abspath(src) for it in data["items"]):
                continue
            dst = os.path.join(sk_dir, "sketch_%02d%s" % (start, os.path.splitext(f)[1].lower()))
            shutil.copy2(src, dst)
            data["items"].append({"n": start, "file": os.path.relpath(dst, lab), "kind": "human-sketch",
                                  "source_file": os.path.abspath(src), "seed_id": "H", "seed": "own sketch",
                                  "tool": "hand", "approach": "-", "sha256": sha256_file(dst),
                                  "owner": a.owner or "owner"})
            start += 1
    plan = plan_explore(seeds, a.n, a.plan_seed) if a.n and seeds else []
    if a.fill:  # re-run only the planned numbers that failed last time (same prompts, same numbering)
        have = {it["n"] for it in data["items"]}
        off = data.get("plan_offset", start - 1)
        for it in plan:
            it["n"] += off
        plan = [it for it in plan if it["n"] not in have]
    else:
        data["plan_offset"] = start - 1
        for it in plan:
            it["n"] += start - 1
    if a.dry_run:
        for it in plan:
            print("#%02d [%s %s/%s] %s" % (it["n"], it["seed_id"], it["tool"], it["approach"], it["prompt"]))
        print("%d sketches planned across %d seeds (dry run, nothing sent)" % (len(plan), len(seeds)))
        return 0
    env = dict(os.environ)
    env.update(load_env_names(a.env_file))
    ok = fail = 0
    if plan and a.provider == "mflux-batch":
        print("explore: %d sketches via local mflux (one process, model loaded once)" % len(plan))
        counter = {"ok": 0}

        def done(it, dst, meta):
            g = np.asarray(Image.open(dst).convert("L").resize((64, 64)), np.float32)
            if g.std() < 2.0:
                print("  #%02d blank frame, dropped" % it["n"])
                os.remove(dst)
                return
            rec = dict(it, file=os.path.relpath(dst, lab), kind="ai-sketch", sha256=sha256_file(dst), **meta)
            data["items"].append(rec)
            counter["ok"] += 1
            print("  #%02d %s %s/%s -> %s (%ss)" % (it["n"], it["seed_id"], it["tool"], it["approach"],
                                                    os.path.basename(dst), meta["secs"]), flush=True)
            save_lab(lab, data)

        run_mflux_batch(plan, sk_dir, a.model, a.size, done, a.steps)
        ok, fail = counter["ok"], len(plan) - counter["ok"]
        plan = []
    if plan:
        print("explore: %d sketches via gen_image.py --provider %s%s, %d at a time" %
              (len(plan), a.provider, (" --model " + a.model) if a.model else "", a.jobs))
        with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            futs = [ex.submit(run_gen, it, sk_dir, a.provider, a.model, a.size, env, a.timeout) for it in plan]
            for f in futs:
                it, res, err = f.result()
                if res is None:
                    fail += 1
                    print("  #%02d failed: %s" % (it["n"], err))
                    continue
                dst, meta = res
                rec = dict(it, file=os.path.relpath(dst, lab), kind="ai-sketch", sha256=sha256_file(dst),
                           provider=meta.get("provider"), model=meta.get("model"), date=meta.get("date"))
                data["items"].append(rec)
                ok += 1
                print("  #%02d %s %s/%s -> %s (%s)" % (it["n"], it["seed_id"], it["tool"], it["approach"],
                                                       os.path.basename(dst), rec.get("model")))
                save_lab(lab, data)  # survive a crash or quota stop
    data["items"].sort(key=lambda x: x["n"])
    save_lab(lab, data)
    sheet = contact_sheet(lab, data, os.path.join(lab, "contact.png"), cols=a.cols)
    print("explore: %d new, %d failed; %d total sketches; contact sheet %s" % (ok, fail, len(data["items"]), sheet))
    return 0 if (ok or data["items"]) else 1


def _font(size, bold=True):
    names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "Helvetica.ttc"] if bold else
             ["DejaVuSans.ttf", "Arial.ttf", "Helvetica.ttc"])
    for d in ["", "/System/Library/Fonts/Supplemental/", "/System/Library/Fonts/", "/Library/Fonts/",
              "/usr/share/fonts/truetype/dejavu/"]:
        for n in names:
            try:
                return ImageFont.truetype(d + n, size)
            except Exception:
                continue
    return ImageFont.load_default()


def contact_sheet(lab, data, out, cols=8, tile=240):
    items = [it for it in data["items"] if os.path.exists(os.path.join(lab, it["file"]))]
    if not items:
        return None
    rows = math.ceil(len(items) / cols)
    pad, head = 10, 84
    W = cols * (tile + pad) + pad
    H = head + rows * (tile + 30 + pad) + pad
    sheet = Image.new("RGB", (W, H), (236, 236, 232))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 10), "logo_lab explore  %d sketches  (numbers are for the cull: logo_lab.py pick N N N)"
           % len(items), fill=(20, 20, 20), font=_font(20))
    legend = "   ".join("%s=%s" % (s["id"], s["name"]) for s in data.get("seeds", [])) + "   H=own sketch"
    d.text((pad, 38), legend[:220], fill=(60, 60, 60), font=_font(14, False))
    d.text((pad, 58), "AI sketches are raw exploration: trace + redraw only, never shipped raw.",
           fill=(150, 30, 30), font=_font(13, False))
    picks = set(data.get("picks", []))
    for idx, it in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (tile + pad)
        y = head + r * (tile + 30 + pad)
        try:
            im = Image.open(os.path.join(lab, it["file"])).convert("RGB")
        except Exception:
            continue
        im = ImageOps.contain(im, (tile, tile), Image.LANCZOS)
        cell = Image.new("RGB", (tile, tile), "white")
        cell.paste(im, ((tile - im.width) // 2, (tile - im.height) // 2))
        sheet.paste(cell, (x, y))
        if it["n"] in picks:
            d.rectangle((x - 4, y - 4, x + tile + 3, y + tile + 3), outline=(200, 30, 30), width=4)
        d.rectangle((x, y, x + 46, y + 30), fill=(15, 15, 15))
        d.text((x + 5, y + 3), "%d" % it["n"], fill="white", font=_font(22))
        d.text((x, y + tile + 5), "%s %s/%s" % (it.get("seed_id", "?"), it.get("tool", ""), it.get("approach", "")),
               fill=(40, 40, 40), font=_font(13, False))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    return out


def cmd_pick(a):
    data = load_lab(a.lab)
    by_n = {it["n"]: it for it in data["items"]}
    os.makedirs(os.path.join(a.lab, "picks"), exist_ok=True)
    picked = []
    for n in a.numbers:
        if n not in by_n:
            print("pick: no sketch #%d" % n)
            return 2
        it = by_n[n]
        src = os.path.join(a.lab, it["file"])
        dst = os.path.join(a.lab, "picks", "%02d%s" % (n, os.path.splitext(src)[1]))
        shutil.copy2(src, dst)
        picked.append(n)
        print("pick #%d -> %s  (%s, %s)" % (n, dst, it.get("kind"), it.get("model") or it.get("owner", "")))
    data["picks"] = sorted(set(data.get("picks", [])) | set(picked))
    if a.why:
        data.setdefault("pick_notes", {}).update({str(n): a.why for n in picked})
    save_lab(a.lab, data)
    contact_sheet(a.lab, data, os.path.join(a.lab, "contact.png"))
    return 0


# ============================================================================================ finish (generator pass)

FINISH_STYLE = ("Redraw the reference sketch as a finished, professionally drawn logo mark. Keep its idea, silhouette "
                "and gesture exactly; fix the drawing like a lettering artist would: confident curves, consistent "
                "but not mechanical stroke weight, optical balance, crisp edges. {look} Flat {ink} ink on a plain "
                "{paper} background, centred, generous margin, no mockup, no 3D, no gradient, no glow, no border. "
                "{text_clause}")


def finish_prompt(look="", ink="black", paper="white", text=None):
    if text:
        tc = ('The only lettering in the image is the exact text "%s", spelled exactly like that, drawn as part '
              "of the mark; no other words or letters anywhere." % text)
    else:
        tc = "No text, no letters, no words anywhere."
    return FINISH_STYLE.format(look=(look.strip() + " ") if look else "", ink=ink, paper=paper, text_clause=tc)


def _norm_text(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def ocr_check(image_path, expected):
    """Lettering in a generated image is allowed only if OCR reads the exact expected text.
    -> (status, read_text). status: 'verified' | 'mismatch' | 'no-ocr'."""
    exe = shutil.which("tesseract")
    if not exe:
        return "no-ocr", ""
    reads = []
    for psm in ("7", "6", "11"):
        try:
            r = subprocess.run([exe, image_path, "-", "--psm", psm], capture_output=True, text=True, timeout=60)
            reads.append(r.stdout.strip())
        except Exception:
            continue
    want = _norm_text(expected)
    for t in reads:
        if want and want in _norm_text(t):
            return "verified", t
    return "mismatch", " | ".join(x for x in reads if x)[:200]


def cmd_finish(a):
    """Generator finishing pass: each pick (sketch, or its clean SVG rendered) goes in as the reference image."""
    data = load_lab(a.lab)
    picks = a.only or data.get("picks", [])
    if not picks:
        print("finish: no picks yet (logo_lab.py pick N N --lab %s)" % a.lab)
        return 2
    fdir = os.path.join(a.lab, "finish")
    os.makedirs(fdir, exist_ok=True)
    by_n = {it["n"]: it for it in data["items"]}
    env = dict(os.environ)
    env.update(load_env_names(a.env_file))
    prompt = finish_prompt(a.look or "", a.ink_word, a.paper_word, a.text)
    results = data.setdefault("finish", {})
    rc = 0
    for n in picks:
        ref = os.path.join(a.lab, by_n[n]["file"])
        clean_svg = os.path.join(a.lab, "vectors", "%02d.clean.svg" % n)
        if a.from_clean and os.path.exists(clean_svg):
            ref = os.path.join(fdir, "%02d.ref.png" % n)
            render(read_svg(clean_svg), 1024, pad=0.12).save(ref)
        cmd = [sys.executable, os.path.join(HERE, "gen_image.py"), "--provider", a.provider, "--ref", ref,
               "--prompt", prompt, "--aspect", "1:1", "-n", str(a.variants), "--out", fdir,
               "--name", "finish_%02d" % n, "--timeout", str(a.timeout)]
        if a.model:
            cmd += ["--model", a.model]
        if a.yes_spend:
            cmd.append("--yes-spend")
        if a.dry_run:
            cmd.append("--dry-run")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout * max(1, a.variants) + 120,
                           env=env)
        out_files = sorted(f for f in os.listdir(fdir) if f.startswith("finish_%02d_" % n)
                           and f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
        if a.dry_run:
            print(r.stdout.strip()[-1500:])
            continue
        if r.returncode != 0 or not out_files:
            print("finish #%d failed: %s" % (n, ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:200]))
            rc = 1
            continue
        recs = []
        for f in out_files:
            p = os.path.join(fdir, f)
            rec = {"file": os.path.relpath(p, a.lab), "ref": os.path.relpath(ref, a.lab), "prompt": prompt,
                   "sha256": sha256_file(p)}
            if a.text:
                st, read = ocr_check(p, a.text)
                rec["lettering"] = {"expected": a.text, "ocr": st, "read": read}
                rec["lettering_usable"] = st == "verified"
                print("finish #%d -> %s  lettering OCR: %s (%r)" % (n, p, st, read[:60]))
                if st != "verified":
                    print("  lettering NOT usable: set the words with `letter` or regenerate (OCR must read %r)"
                          % a.text)
            else:
                print("finish #%d -> %s" % (n, p))
            recs.append(rec)
        results[str(n)] = recs
        save_lab(a.lab, data)
    if not a.dry_run:
        files = [os.path.join(a.lab, r["file"]) for recs in results.values() for r in recs]
        tmp = {"items": [{"n": i + 1, "file": os.path.relpath(f, a.lab), "seed_id": "F", "tool": "finish",
                          "approach": os.path.basename(f)[:18]} for i, f in enumerate(files)],
               "seeds": [{"id": "F", "name": "generator finish pass (provenance in finish/provenance.json)"}]}
        contact_sheet(a.lab, tmp, os.path.join(a.lab, "finish_sheet.png"), cols=4, tile=320)
        print("finish sheet: %s  (vectorize the chosen one for the master: logo_lab.py vectorize FILE --out m.svg)"
              % os.path.join(a.lab, "finish_sheet.png"))
    return rc


# ============================================================================================ path geometry


def fmt(v):
    s = "%.2f" % v
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


_TOK = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def parse_path(d):
    """SVG path data -> list of subpaths {start, segs, closed}; segs are ('L', p) or ('C', c1, c2, p) in absolute
    coordinates. Quadratics are raised to cubics, arcs are approximated by cubics."""
    toks = _TOK.findall(d or "")
    i, cmd = 0, None
    subs, cur = [], None
    pos = start = (0.0, 0.0)
    last_c = last_q = None

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        t = toks[i]
        if re.match(r"[A-Za-z]", t):
            cmd = t
            i += 1
            if cmd in "Zz":
                if cur is not None:
                    cur["closed"] = True
                    if math.dist(pos, cur["start"]) > 1e-9:
                        cur["segs"].append(("L", cur["start"]))
                pos = start
                cur = None
                last_c = last_q = None
                continue
        if cmd is None:
            i += 1
            continue
        rel = cmd.islower()
        C = cmd.upper()
        ox, oy = pos if rel else (0.0, 0.0)
        if C == "M":
            p = (num() + ox, num() + oy)
            cur = {"start": p, "segs": [], "closed": False}
            subs.append(cur)
            pos = start = p
            cmd = "l" if rel else "L"
            last_c = last_q = None
            continue
        if cur is None:
            cur = {"start": pos, "segs": [], "closed": False}
            subs.append(cur)
            start = pos
        if C == "L":
            p = (num() + ox, num() + oy)
            cur["segs"].append(("L", p))
            last_c = last_q = None
        elif C == "H":
            p = (num() + ox, pos[1])
            cur["segs"].append(("L", p))
            last_c = last_q = None
        elif C == "V":
            p = (pos[0], num() + (pos[1] if rel else 0.0))
            cur["segs"].append(("L", p))
            last_c = last_q = None
        elif C == "C":
            c1 = (num() + ox, num() + oy)
            c2 = (num() + ox, num() + oy)
            p = (num() + ox, num() + oy)
            cur["segs"].append(("C", c1, c2, p))
            last_c, last_q = c2, None
        elif C == "S":
            c1 = (2 * pos[0] - last_c[0], 2 * pos[1] - last_c[1]) if last_c else pos
            c2 = (num() + ox, num() + oy)
            p = (num() + ox, num() + oy)
            cur["segs"].append(("C", c1, c2, p))
            last_c, last_q = c2, None
        elif C in "QT":
            if C == "Q":
                q = (num() + ox, num() + oy)
            else:
                q = (2 * pos[0] - last_q[0], 2 * pos[1] - last_q[1]) if last_q else pos
            p = (num() + ox, num() + oy)
            c1 = (pos[0] + 2 / 3 * (q[0] - pos[0]), pos[1] + 2 / 3 * (q[1] - pos[1]))
            c2 = (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1]))
            cur["segs"].append(("C", c1, c2, p))
            last_q, last_c = q, None
        elif C == "A":
            rx, ry, rot, large, sweep = num(), num(), num(), num(), num()
            p = (num() + ox, num() + oy)
            for seg in arc_to_cubics(pos, rx, ry, rot, int(large), int(sweep), p):
                cur["segs"].append(seg)
            last_c = last_q = None
        else:
            i += 1
            continue
        pos = cur["segs"][-1][-1]
    return [s for s in subs if s["segs"]]


def arc_to_cubics(p0, rx, ry, phi, fa, fs, p1):
    if rx == 0 or ry == 0 or p0 == p1:
        return [("L", p1)]
    rx, ry = abs(rx), abs(ry)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num_ = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    co = math.sqrt(max(0.0, num_ / den)) * (-1 if fa == fs else 1)
    cx1, cy1 = co * rx * y1 / ry, -co * ry * x1 / rx
    cx = cp * cx1 - sp * cy1 + (p0[0] + p1[0]) / 2
    cy = sp * cx1 + cp * cy1 + (p0[1] + p1[1]) / 2

    def ang(u, v):
        a = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        return a

    t1 = ang((1, 0), ((x1 - cx1) / rx, (y1 - cy1) / ry))
    dt = ang(((x1 - cx1) / rx, (y1 - cy1) / ry), ((-x1 - cx1) / rx, (-y1 - cy1) / ry))
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    n = max(1, int(math.ceil(abs(dt) / (math.pi / 2))))
    out = []
    d = dt / n
    k = 4 / 3 * math.tan(d / 4)
    for j in range(n):
        a0, a1 = t1 + j * d, t1 + (j + 1) * d

        def pt(a):
            x, y = rx * math.cos(a), ry * math.sin(a)
            return (cp * x - sp * y + cx, sp * x + cp * y + cy)

        def dv(a):
            x, y = -rx * math.sin(a), ry * math.cos(a)
            return (cp * x - sp * y, sp * x + cp * y)

        P0, P3 = pt(a0), pt(a1)
        D0, D3 = dv(a0), dv(a1)
        out.append(("C", (P0[0] + k * D0[0], P0[1] + k * D0[1]), (P3[0] - k * D3[0], P3[1] - k * D3[1]), P3))
    return out


def parse_transform(s):
    """SVG transform list -> 2x3 affine (a, b, c, d, e, f)."""
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", args)]
        if name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            a = math.radians(v[0])
            ca, sa = math.cos(a), math.sin(a)
            t = (ca, sa, -sa, ca, 0, 0)
            if len(v) == 3:
                t = mat_mul(mat_mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "matrix" and len(v) == 6:
            t = tuple(v)
        else:
            continue
        m = mat_mul(m, t)
    return m


def mat_mul(m, n):
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def apply_pt(m, p):
    return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])


def transform_subpaths(subs, m):
    out = []
    for s in subs:
        segs = []
        for seg in s["segs"]:
            segs.append(tuple([seg[0]] + [apply_pt(m, p) for p in seg[1:]]))
        out.append({"start": apply_pt(m, s["start"]), "segs": segs, "closed": s["closed"]})
    return out


def _strip(tag):
    return tag.split("}", 1)[-1]


def _style_get(el, key, inherited):
    style = el.get("style", "")
    m = re.search(r"(?:^|;)\s*%s\s*:\s*([^;]+)" % re.escape(key), style)
    if m:
        return m.group(1).strip()
    if el.get(key) is not None:
        return el.get(key)
    return inherited


def read_svg(path_or_text):
    """-> {'viewbox': (x, y, w, h), 'shapes': [{'fill', 'rule', 'subs'}]} with all transforms applied."""
    text = path_or_text if path_or_text.lstrip().startswith("<") else open(path_or_text).read()
    root = ET.fromstring(text)

    def length(v):
        if v is None:
            return None
        m = re.match(r"\s*([-+]?[\d.]+)", v)
        return float(m.group(1)) if m else None

    vb = root.get("viewBox")
    if vb:
        vb = tuple(float(x) for x in re.split(r"[\s,]+", vb.strip()))
    else:
        vb = (0.0, 0.0, length(root.get("width")) or 100.0, length(root.get("height")) or 100.0)
    shapes = []

    def walk(el, m, fill, rule):
        tag = _strip(el.tag)
        if tag in ("defs", "clipPath", "mask", "symbol", "style", "title", "desc", "metadata"):
            return
        m = mat_mul(m, parse_transform(el.get("transform")))
        fill = _style_get(el, "fill", fill)
        rule = _style_get(el, "fill-rule", rule)
        subs = None
        if tag == "path":
            subs = parse_path(el.get("d"))
        elif tag == "rect":
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            w = length(el.get("width")) or 0
            h = length(el.get("height")) or 0
            if el.get("width", "").endswith("%"):
                w, h = vb[2], vb[3]
            if w > 0 and h > 0:
                subs = parse_path("M%s %sH%sV%sH%sZ" % (x, y, x + w, y + h, x))
        elif tag in ("circle", "ellipse"):
            cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
            rx = float(el.get("r", el.get("rx", 0)))
            ry = float(el.get("r", el.get("ry", 0)))
            if rx > 0 and ry > 0:
                subs = parse_path("M%s %sA%s %s 0 1 1 %s %sA%s %s 0 1 1 %s %sZ" %
                                  (cx - rx, cy, rx, ry, cx + rx, cy, rx, ry, cx - rx, cy))
        elif tag in ("polygon", "polyline"):
            pts = re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", el.get("points", ""))
            if len(pts) >= 4:
                d = "M" + " L".join("%s %s" % (pts[j], pts[j + 1]) for j in range(0, len(pts) - 1, 2))
                subs = parse_path(d + ("Z" if tag == "polygon" else ""))
        if subs and fill not in ("none", "transparent"):
            shapes.append({"fill": fill or "#000000", "rule": rule or "nonzero", "subs": transform_subpaths(subs, m),
                           "id": el.get("id")})
        for ch in el:
            walk(ch, m, fill, rule)

    walk(root, (1, 0, 0, 1, 0, 0), None, None)
    return {"viewbox": vb, "shapes": shapes}


def subs_to_d(subs):
    out = []
    for s in subs:
        out.append("M%s %s" % (fmt(s["start"][0]), fmt(s["start"][1])))
        for seg in s["segs"]:
            if seg[0] == "L":
                out.append("L%s %s" % (fmt(seg[1][0]), fmt(seg[1][1])))
            else:
                out.append("C%s %s %s %s %s %s" % tuple(fmt(v) for p in seg[1:] for v in p))
        if s["closed"]:
            out.append("Z")
    return "".join(out)


def write_svg(doc, out=None, comment=None):
    x, y, w, h = doc["viewbox"]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s %s %s %s" width="%s" height="%s">'
             % (fmt(x), fmt(y), fmt(w), fmt(h), fmt(w), fmt(h))]
    if comment:
        parts.append("  <!-- %s -->" % comment.replace("--", "-"))
    for i, s in enumerate(doc["shapes"]):
        parts.append('  <path id="%s" fill="%s" fill-rule="%s" d="%s"/>'
                     % (s.get("id") or "shape-%d" % (i + 1), s["fill"], s.get("rule") or "evenodd",
                        subs_to_d(s["subs"])))
    parts.append("</svg>\n")
    text = "\n".join(parts)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        open(out, "w").write(text)
    return text


def node_count(doc):
    return sum(len(s["segs"]) for sh in doc["shapes"] for s in sh["subs"])


def bezier_pt(p0, c1, c2, p3, t):
    mt = 1 - t
    return (mt ** 3 * p0[0] + 3 * mt * mt * t * c1[0] + 3 * mt * t * t * c2[0] + t ** 3 * p3[0],
            mt ** 3 * p0[1] + 3 * mt * mt * t * c1[1] + 3 * mt * t * t * c2[1] + t ** 3 * p3[1])


def flatten(sub, tol=0.25):
    pts = [sub["start"]]
    p = sub["start"]
    for seg in sub["segs"]:
        if seg[0] == "L":
            pts.append(seg[1])
        else:
            c1, c2, q = seg[1], seg[2], seg[3]
            ln = math.dist(p, c1) + math.dist(c1, c2) + math.dist(c2, q)
            n = max(2, min(200, int(math.sqrt(ln / max(tol, 1e-6)) * 1.5)))
            for k in range(1, n + 1):
                pts.append(bezier_pt(p, c1, c2, q, k / n))
        p = seg[-1]
    return pts


def hex_rgb(h):
    h = (h or "#000").strip()
    named = {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "currentColor": "#000000"}
    h = named.get(h, h)
    m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", h)
    if m:
        return tuple(int(v) for v in m.groups())
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return (0, 0, 0)


def shape_mask(shape, vb, size, ss=3):
    """Boolean mask of one shape at size (W, H), honouring its fill-rule: even-odd, or nonzero (the SVG
    default) as a winding count over its subpaths, so overlapping contours (letter joins, script
    connections) stay solid instead of cutting a sliver where they cross."""
    W, H = size
    sx, sy = W * ss / vb[2], H * ss / vb[3]
    im = Image.new("1", (W * ss, H * ss), 0)
    nonzero = shape.get("rule", "evenodd") == "nonzero"
    acc = np.zeros((H * ss, W * ss), np.int16 if nonzero else bool)
    for sub in shape["subs"]:
        pts = [((x - vb[0]) * sx, (y - vb[1]) * sy) for x, y in flatten(sub, tol=0.3 / max(sx, 1e-6))]
        if len(pts) < 3:
            continue
        im.paste(0, (0, 0, W * ss, H * ss))
        ImageDraw.Draw(im).polygon(pts, fill=1)
        if nonzero:
            acc += np.asarray(im, np.int16) * (1 if poly_area(pts) >= 0 else -1)
        else:
            acc ^= np.asarray(im, bool)
    return acc != 0 if nonzero else acc


def render(doc, size, bg=(255, 255, 255), recolor=None, pad=0.0, ss=3):
    """Rasterize a parsed SVG doc. recolor(fill_rgb) -> rgb or None (skip). pad = fraction of margin."""
    if isinstance(size, int):
        size = (size, size)
    vb = doc["viewbox"]
    if pad:
        m = max(vb[2], vb[3]) * pad
        vb = (vb[0] - m, vb[1] - m, vb[2] + 2 * m, vb[3] + 2 * m)
    # keep aspect: fit viewbox into size
    W, H = size
    s = min(W / vb[2], H / vb[3])
    vbw, vbh = W / s, H / s
    vb = (vb[0] - (vbw - vb[2]) / 2, vb[1] - (vbh - vb[3]) / 2, vbw, vbh)
    canvas = np.zeros((H * ss, W * ss, 3), np.float32)
    canvas[:] = bg
    for sh in doc["shapes"]:
        col = hex_rgb(sh["fill"])
        if recolor:
            col = recolor(col)
            if col is None:
                continue
        m = shape_mask(sh, vb, (W, H), ss)
        canvas[m] = col
    img = Image.fromarray(canvas.astype(np.uint8)).resize((W, H), Image.LANCZOS)
    return img


def ink_mask(doc, size, pad=0.0):
    """Union of every shape that is darker than mid-grey, minus lighter shapes painted on top (stacked traces)."""
    img = render(doc, size, bg=(255, 255, 255), pad=pad,
                 recolor=lambda c: (0, 0, 0) if sum(c) < 3 * 140 else (255, 255, 255))
    return np.asarray(img.convert("L")) < 128


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


# ============================================================================================ clean (redraw)


def to_nodes(sub, eps=1e-6):
    """Subpath -> list of nodes {p, hin, hout}; closed subpaths drop the duplicate end node."""
    nodes = [{"p": sub["start"], "hin": None, "hout": None}]
    for seg in sub["segs"]:
        if seg[0] == "L":
            nodes.append({"p": seg[1], "hin": None, "hout": None})
        else:
            c1, c2, p = seg[1], seg[2], seg[3]
            nodes[-1]["hout"] = None if math.dist(c1, nodes[-1]["p"]) < eps else c1
            nodes.append({"p": p, "hin": None if math.dist(c2, p) < eps else c2, "hout": None})
    if sub["closed"] and len(nodes) > 1 and math.dist(nodes[-1]["p"], nodes[0]["p"]) < 1e-6:
        last = nodes.pop()
        nodes[0]["hin"] = last["hin"]
    return nodes


def seg_points(n0, n1):
    """Control polygon of the segment n0 -> n1 as a cubic (lines get 1/3 handles)."""
    p0, p3 = n0["p"], n1["p"]
    c1 = n0["hout"] if n0["hout"] is not None else (p0[0] + (p3[0] - p0[0]) / 3, p0[1] + (p3[1] - p0[1]) / 3)
    c2 = n1["hin"] if n1["hin"] is not None else (p3[0] + (p0[0] - p3[0]) / 3, p3[1] + (p0[1] - p3[1]) / 3)
    return p0, c1, c2, p3


def is_line(n0, n1):
    return n0["hout"] is None and n1["hin"] is None


def from_nodes(nodes, closed=True):
    segs = []
    m = len(nodes)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        a, b = nodes[i], nodes[(i + 1) % m]
        if is_line(a, b):
            segs.append(("L", b["p"]))
        else:
            _, c1, c2, _ = seg_points(a, b)
            segs.append(("C", c1, c2, b["p"]))
    return {"start": nodes[0]["p"], "segs": segs, "closed": closed}


def unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-12 else (0.0, 0.0)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def angle_between(u, v):
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(unit(u), unit(v))))))


def tangent_in(nodes, i):
    n = nodes[i]
    prev = nodes[i - 1]
    if n["hin"] is not None:
        return unit(sub(n["p"], n["hin"]))
    if prev["hout"] is not None and not is_line(prev, n):
        return unit(sub(n["p"], prev["hout"]))
    return unit(sub(n["p"], prev["p"]))


def tangent_out(nodes, i):
    n = nodes[i]
    nxt = nodes[(i + 1) % len(nodes)]
    if n["hout"] is not None:
        return unit(sub(n["hout"], n["p"]))
    if nxt["hin"] is not None and not is_line(n, nxt):
        return unit(sub(nxt["hin"], n["p"]))
    return unit(sub(nxt["p"], n["p"]))


def sample_segment(n0, n1, step):
    p0, c1, c2, p3 = seg_points(n0, n1)
    ln = math.dist(p0, c1) + math.dist(c1, c2) + math.dist(c2, p3)
    k = max(2, int(ln / max(step, 1e-6)))
    return [bezier_pt(p0, c1, c2, p3, t / k) for t in range(k + 1)]


def find_corners(nodes, corner_deg, merge_len):
    """Corner indices. A sharp corner the tracer bevelled into two or three small turns inside merge_len counts as one
    corner, re-placed at the intersection of the incoming and outgoing tangent lines."""
    m = len(nodes)
    turns = [angle_between(tangent_in(nodes, i), tangent_out(nodes, i)) for i in range(m)]
    corners = {}
    used = set()
    order = sorted(range(m), key=lambda i: -turns[i])
    for i in order:
        if i in used or turns[i] < 6:
            continue
        # grow a group of neighbours closer than merge_len
        grp = [i]
        j = i
        while len(grp) < 4:
            k = (j + 1) % m
            if k in used or k in grp or math.dist(nodes[j]["p"], nodes[k]["p"]) > merge_len or turns[k] < 6:
                break
            grp.append(k)
            j = k
        j = i
        while len(grp) < 4:
            k = (j - 1) % m
            if k in used or k in grp or math.dist(nodes[j]["p"], nodes[k]["p"]) > merge_len or turns[k] < 6:
                break
            grp.insert(0, k)
            j = k
        tin, tout = tangent_in(nodes, grp[0]), tangent_out(nodes, grp[-1])
        total = angle_between(tin, tout)
        if total < corner_deg:
            continue
        pos = nodes[i]["p"]
        if len(grp) > 1:
            x = line_intersect(nodes[grp[0]]["p"], tin, nodes[grp[-1]]["p"], tout)
            if x is not None and math.dist(x, nodes[i]["p"]) < 3 * merge_len:
                pos = x
        corners[grp[len(grp) // 2]] = {"group": grp, "pos": pos}
        used.update(grp)
    return corners


def line_intersect(p, u, q, v):
    den = u[0] * v[1] - u[1] * v[0]
    if abs(den) < 1e-9:
        return None
    t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
    return (p[0] + t * u[0], p[1] + t * u[1])


# ---- Schneider curve fitting (Graphics Gems, "An Algorithm for Automatically Fitting Digitized Curves")


def _bez(ctrl, t):
    p0, p1, p2, p3 = ctrl
    mt = 1 - t
    return (mt ** 3)[:, None] * p0 + (3 * mt * mt * t)[:, None] * p1 + (3 * mt * t * t)[:, None] * p2 + \
        (t ** 3)[:, None] * p3


def _chord_param(pts):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    return d / d[-1] if d[-1] > 0 else np.linspace(0, 1, len(pts))


def _generate(pts, u, t1, t2):
    p0, p3 = pts[0], pts[-1]
    b0, b1, b2, b3 = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
    A1, A2 = b1[:, None] * t1, b2[:, None] * t2
    C = np.array([[np.sum(A1 * A1), np.sum(A1 * A2)], [np.sum(A1 * A2), np.sum(A2 * A2)]])
    tmp = pts - (b0 + b1)[:, None] * p0 - (b2 + b3)[:, None] * p3
    X = np.array([np.sum(A1 * tmp), np.sum(A2 * tmp)])
    det = C[0, 0] * C[1, 1] - C[0, 1] * C[1, 0]
    seg = np.hypot(*(p3 - p0))
    if abs(det) > 1e-12:
        al = (X[0] * C[1, 1] - X[1] * C[0, 1]) / det
        ar = (C[0, 0] * X[1] - C[1, 0] * X[0]) / det
    else:
        al = ar = seg / 3
    eps = 1e-6 * seg
    if al < eps or ar < eps or al > 2 * seg or ar > 2 * seg:
        al = ar = seg / 3
    return np.array([p0, p0 + t1 * al, p3 + t2 * ar, p3])


def _reparam(ctrl, pts, u):
    p0, p1, p2, p3 = ctrl
    q = _bez(ctrl, u)
    mt = 1 - u
    q1 = (3 * mt * mt)[:, None] * (p1 - p0) + (6 * mt * u)[:, None] * (p2 - p1) + (3 * u * u)[:, None] * (p3 - p2)
    q2 = (6 * mt)[:, None] * (p2 - 2 * p1 + p0) + (6 * u)[:, None] * (p3 - 2 * p2 + p1)
    num = np.sum((q - pts) * q1, axis=1)
    den = np.sum(q1 * q1, axis=1) + np.sum((q - pts) * q2, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        nu = np.where(np.abs(den) > 1e-12, u - num / den, u)
    nu = np.clip(nu, 0, 1)
    nu[0], nu[-1] = 0, 1
    return np.maximum.accumulate(nu)


def _max_err(ctrl, pts, u):
    d = np.hypot(*(_bez(ctrl, u) - pts).T)
    i = int(np.argmax(d))
    return float(d[i]), i


def fit_cubics(pts, t1, t2, tol, depth=0):
    """Fit points with the fewest cubics within tol. t1 = unit tangent leaving pts[0], t2 = unit tangent at pts[-1]
    pointing back into the curve. Returns [ctrl(4x2)]."""
    pts = np.asarray(pts, float)
    if len(pts) < 3:
        d = np.hypot(*(pts[-1] - pts[0])) / 3
        return [np.array([pts[0], pts[0] + t1 * d, pts[-1] + t2 * d, pts[-1]])]
    u = _chord_param(pts)
    ctrl = _generate(pts, u, t1, t2)
    err, split = _max_err(ctrl, pts, u)
    if err < tol:
        return [ctrl]
    if err < tol * 6:
        for _ in range(6):
            u = _reparam(ctrl, pts, u)
            ctrl = _generate(pts, u, t1, t2)
            err, split = _max_err(ctrl, pts, u)
            if err < tol:
                return [ctrl]
    if depth > 40 or len(pts) < 5:
        return [ctrl]
    split = min(max(split, 2), len(pts) - 3)
    tc = pts[split - 1] - pts[split + 1]
    n = np.hypot(*tc)
    tc = tc / n if n > 1e-12 else np.array(t2)
    return fit_cubics(pts[:split + 1], t1, tc, tol, depth + 1) + fit_cubics(pts[split:], -tc, t2, tol, depth + 1)


def smooth_open(pts, radius):
    """Gaussian smoothing of an open polyline that pins both ends."""
    pts = np.asarray(pts, float)
    n = len(pts)
    if n < 7 or radius < 1:
        return pts
    r = min(radius, (n - 1) // 3)
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / max(r / 2, 0.5)) ** 2)
    w /= w.sum()
    padded = np.vstack([np.repeat(pts[:1], r, 0), pts, np.repeat(pts[-1:], r, 0)])
    out = np.zeros_like(pts)
    for k, wt in enumerate(w):
        out += padded[k:k + n] * wt
    # fade smoothing to zero at both ends so end tangents survive
    fade = np.minimum(np.arange(n), np.arange(n)[::-1]) / max(r, 1)
    fade = np.clip(fade, 0, 1)[:, None]
    return pts * (1 - fade) + out * fade


def end_tangent(pts, reach):
    """Robust tangent leaving pts[0]: mean direction to the points within `reach` of it."""
    p0 = pts[0]
    d = np.hypot(*(pts - p0).T)
    sel = pts[(d > 1e-9) & (d <= reach)]
    if len(sel) == 0:
        sel = pts[1:2]
    v = (sel - p0).mean(0)
    n = np.hypot(*v)
    return v / n if n > 1e-12 else np.array([1.0, 0.0])


def split_at_extrema(ctrl, min_bulge):
    """Split a cubic at interior x/y extrema (where the tangent is exactly horizontal/vertical)."""
    p0, p1, p2, p3 = [np.asarray(c, float) for c in ctrl]
    ts = []
    for ax in (0, 1):
        a = -p0[ax] + 3 * p1[ax] - 3 * p2[ax] + p3[ax]
        b = 2 * (p0[ax] - 2 * p1[ax] + p2[ax])
        c = p1[ax] - p0[ax]
        roots = []
        if abs(a) < 1e-12:
            if abs(b) > 1e-12:
                roots = [-c / b]
        else:
            disc = b * b - 4 * a * c
            if disc >= 0:
                sq = math.sqrt(disc)
                roots = [(-b + sq) / (2 * a), (-b - sq) / (2 * a)]
        for t in roots:
            if 0.06 < t < 0.94:
                pt = bezier_pt(p0, p1, p2, p3, t)
                bulge = min(abs(pt[ax] - p0[ax]), abs(pt[ax] - p3[ax]))
                if bulge > min_bulge:
                    ts.append((t, ax))
    if not ts:
        return [(ctrl, None)]
    ts.sort()
    out, rest, t0 = [], [p0, p1, p2, p3], 0.0
    for t, ax in ts:
        tt = (t - t0) / (1 - t0)
        left, right = decasteljau(rest, tt)
        out.append((left, ax))
        rest, t0 = right, t
    out.append((rest, None))
    return out


def decasteljau(c, t):
    p0, p1, p2, p3 = [np.asarray(v, float) for v in c]
    a, b, cc = p0 + (p1 - p0) * t, p1 + (p2 - p1) * t, p2 + (p3 - p2) * t
    d, e = a + (b - a) * t, b + (cc - b) * t
    f = d + (e - d) * t
    return [p0, a, d, f], [f, e, cc, p3]


def redraw_contour(nodes, S, opt):
    """One closed contour -> cleaned nodes. S = mark size (max bbox side) for the relative tolerances."""
    tol = opt["tol"] * S / 100
    merge_len = opt["merge"] * S / 100
    step = max(S / 1500, 0.05)
    m = len(nodes)
    if m < 2:
        return nodes, {}
    corners = find_corners(nodes, opt["corner_deg"], merge_len)
    # drop nodes absorbed into a merged corner, put the corner where the tangents meet
    absorbed = set()
    for ci, info in corners.items():
        for g in info["group"]:
            if g != ci:
                absorbed.add(g)
    keep = [i for i in range(m) if i not in absorbed]
    # dense samples along the original outline between kept nodes
    key = [i for i in keep if i in corners]
    if not key:
        # no corners: anchor at the topmost point (an extremum) so the closing seam sits on an extremum
        key = [min(keep, key=lambda i: (nodes[i]["p"][1], nodes[i]["p"][0]))]
        corner_flags = {key[0]: False}
    else:
        corner_flags = {k: True for k in key}
    out_nodes = []
    for a_idx, ka in enumerate(key):
        kb = key[(a_idx + 1) % len(key)]
        # walk ka -> kb over the original nodes, skipping the bevel nodes absorbed into each corner
        gs = corners[ka]["group"][-1] if ka in corners else ka
        ge = corners[kb]["group"][0] if kb in corners else kb
        pts = []
        i = gs
        first = True
        while first or i != ge:
            first = False
            j = (i + 1) % m
            sp = sample_segment(nodes[i], nodes[j], step)
            pts.extend(sp if not pts else sp[1:])
            i = j
            if len(pts) > 10 ** 6:
                break
        if gs == ge and len(key) > 1:
            pts = []
        if not pts:
            pts = [nodes[gs]["p"]]
        if ka in corners:
            pts = [corners[ka]["pos"]] + pts
        if kb in corners:
            pts = pts + [corners[kb]["pos"]]
        if len(key) == 1 and math.dist(pts[0], pts[-1]) > 1e-9:
            pts.append(pts[0])
        pts = np.asarray(pts, float)
        # remove dupes
        keepm = np.r_[True, np.hypot(*np.diff(pts, axis=0).T) > 1e-9]
        pts = pts[keepm]
        if len(pts) < 2:
            continue
        run_len = float(np.sum(np.hypot(*np.diff(pts, axis=0).T)))
        chord = np.hypot(*(pts[-1] - pts[0]))
        # straight run? (max deviation from chord under the straight tolerance)
        if chord > 1e-9:
            dv = pts[-1] - pts[0]
            dev = np.abs(dv[0] * (pts[:, 1] - pts[0, 1]) - dv[1] * (pts[:, 0] - pts[0, 0])) / chord
            straight = dev.max() < opt["straight"] * S / 100
        else:
            straight = False
        start_corner = corner_flags.get(ka, False)
        if straight and len(key) > 1:
            if not out_nodes:
                out_nodes.append({"p": tuple(pts[0]), "hin": None, "hout": None, "corner": start_corner})
            out_nodes[-1]["hout"] = None
            out_nodes.append({"p": tuple(pts[-1]), "hin": None, "hout": None, "corner": True})
            continue
        reach = max(min(run_len * 0.06, 0.02 * S), 3 * step)
        ext_min = opt["ext_min"] * S / 100
        if len(key) == 1:  # closed smooth loop: put the seam on its top extremum, tangent exactly horizontal
            ring = pts[:-1]
            top = int(np.argmin(smooth_open(np.vstack([ring, ring[:1]]), 8)[:-1, 1]))
            pts = np.vstack([ring[top:], ring[:top], ring[top:top + 1]])
            dirx = 1.0 if pts[min(5, len(pts) - 1), 0] >= pts[0, 0] else -1.0
            t1 = np.array([dirx, 0.0])
            t2 = np.array([-dirx, 0.0])
            seam_ext = 1
        else:
            t1 = end_tangent(pts, reach)
            t2 = end_tangent(pts[::-1], reach)
            seam_ext = None
        # corners hidden inside traced curves are found on the raw samples, before smoothing blunts them
        kc = max(2, int(merge_len * 1.2 / step))
        sc = sample_corners(pts, kc, opt["corner_deg"])
        rad = int(opt["smooth"] * S / 100 / step)
        sm = pts.copy()
        cuts = [0] + [i for i, _ in sc] + [len(pts) - 1]
        for c0, c1 in zip(cuts[:-1], cuts[1:]):
            if rad > 0 and c1 - c0 > 6:
                sm[c0:c1 + 1] = smooth_open(pts[c0:c1 + 1], rad)
        win = max(3, int(0.02 * S / step))
        splits = find_extrema(sm, ext_min, win) if opt["extrema"] else []
        splits = [(i, ax, None) for i, ax in splits if all(abs(i - j) > win for j, _ in sc)]
        splits += [(i, "c", pos) for i, pos in sc]
        splits.sort(key=lambda x: x[0])
        for i, kind, pos in splits:
            if kind == "c":
                sm[i] = pos
        bounds = [(0, None, None)] + splits + [(len(sm) - 1, None, None)]
        pieces = []
        for (i0, ax0, _), (i1, ax1, _) in zip(bounds[:-1], bounds[1:]):
            seg = sm[i0:i1 + 1]
            if len(seg) < 2:
                continue
            sreach = max(min(reach, 0.3 * len(seg) * step), 2 * step)
            if ax0 == "c":
                a_t = end_tangent(seg, sreach)
            elif ax0 is not None:
                a_t = axis_tangent(seg, ax0, True)
            else:
                a_t = t1 if i0 == 0 else end_tangent(seg, sreach)
            if ax1 == "c":
                b_t = end_tangent(seg[::-1], sreach)
            elif ax1 is not None:
                b_t = axis_tangent(seg, ax1, False)
            else:
                b_t = t2 if i1 == len(sm) - 1 else end_tangent(seg[::-1], sreach)
            chord = np.hypot(*(seg[-1] - seg[0]))
            dv = seg[-1] - seg[0]
            dev = (np.abs(dv[0] * (seg[:, 1] - seg[0, 1]) - dv[1] * (seg[:, 0] - seg[0, 0])) / chord
                   if chord > 1e-9 else np.array([1e9]))
            if dev.max() < opt["straight"] * S / 100:
                cs = [np.array([seg[0], seg[0] + dv / 3, seg[-1] - dv / 3, seg[-1]])]
            else:
                cs = fit_cubics(seg, np.asarray(a_t, float), np.asarray(b_t, float), tol)
            for k, c in enumerate(cs):
                pieces.append((c, ax1 if k == len(cs) - 1 else None))
        if not pieces:
            continue
        if not out_nodes:
            out_nodes.append({"p": tuple(pieces[0][0][0]), "hin": None, "hout": None, "corner": start_corner,
                              "ext": seam_ext})
        for k, (c, ax) in enumerate(pieces):
            out_nodes[-1]["hout"] = tuple(c[1])
            last = k == len(pieces) - 1
            out_nodes.append({"p": tuple(c[3]), "hin": tuple(c[2]), "hout": None,
                              "corner": ax == "c" or (corner_flags.get(kb, False) if last else False),
                              "ext": ax if ax in (0, 1) else None})
    if not out_nodes:
        return nodes, {}
    # close: last node duplicates the first
    if len(out_nodes) > 1 and math.dist(out_nodes[-1]["p"], out_nodes[0]["p"]) < 1e-6:
        last = out_nodes.pop()
        out_nodes[0]["hin"] = last["hin"]
        out_nodes[0]["corner"] = out_nodes[0]["corner"] or last["corner"]
        if last.get("ext") is not None:
            out_nodes[0]["ext"] = last["ext"]
    if len(key) == 1:
        out_nodes[0]["ext"] = 1
    out_nodes = merge_pass(out_nodes, tol, step)
    out_nodes = straighten(out_nodes, opt["straight"] * S / 100)
    if opt["extrema"]:
        out_nodes = extrema_pass(out_nodes, opt["ext_min"] * S / 100)
    out_nodes = square_handles(out_nodes, opt["square_deg"])
    out_nodes = straighten(out_nodes, opt["straight"] * S / 100)
    out_nodes = snap_axis_lines(out_nodes, opt["snap_deg"])
    return out_nodes, {"corners": sum(1 for n in out_nodes if n.get("corner"))}


def sample_corners(pts, k, corner_deg):
    """Corners that fall inside a traced curve (a tracer often rounds a sharp corner into one smooth segment):
    turning angle between the k samples before and after each sample; local peaks above corner_deg become corners,
    re-placed where the incoming and outgoing straight-ish arms meet. -> [(index, (x, y))]."""
    pts = np.asarray(pts, float)
    n = len(pts)
    if n < 4 * k + 3:
        return []
    a = pts[2 * k:n - 2 * k] - pts[k:n - 3 * k]
    b = pts[3 * k:n - k] - pts[2 * k:n - 2 * k]
    cos = (a * b).sum(1) / (np.hypot(*a.T) * np.hypot(*b.T) + 1e-12)
    ang = np.degrees(np.arccos(np.clip(cos, -1, 1)))
    out = []
    i = 0
    while i < len(ang):
        if ang[i] >= corner_deg:
            j = i
            while j + 1 < len(ang) and ang[j + 1] >= corner_deg:
                j += 1
            pk = i + int(np.argmax(ang[i:j + 1]))
            c = pk + 2 * k
            u = pts[c - k] - pts[c - 2 * k]
            v = pts[c + 2 * k] - pts[c + k]
            x = line_intersect(tuple(pts[c - k]), tuple(u), tuple(pts[c + k]), tuple(v))
            pos = x if x is not None and math.dist(x, pts[c]) < 2 * k * np.hypot(*(pts[1] - pts[0])) + 1e-9 \
                else tuple(pts[c])
            out.append((c, pos))
            i = j + 1 + k
        else:
            i += 1
    return out


def find_extrema(pts, min_prom, win):
    """Sample indices where the outline reaches a real x or y extremum: the extreme of a +-win window, with at
    least min_prom of travel back on both sides within 4*win. Plateaus give their middle sample.
    -> sorted [(index, axis)] (axis 1 = y extremum, horizontal tangent)."""
    pts = np.asarray(pts, float)
    n = len(pts)
    found = []
    if n < 2 * win + 3:
        return found
    for ax in (0, 1):
        c = pts[:, ax]
        pad = np.r_[np.full(win, c[0]), c, np.full(win, c[-1])]
        windows = np.lib.stride_tricks.sliding_window_view(pad, 2 * win + 1)
        for kind, ref in (("max", windows.max(1)), ("min", windows.min(1))):
            cand = np.nonzero(np.abs(c - ref) < 1e-9)[0]
            if len(cand) == 0:
                continue
            groups = np.split(cand, np.nonzero(np.diff(cand) > 1)[0] + 1)
            for g in groups:
                i = int(g[len(g) // 2])
                if i < win or i > n - 1 - win:
                    continue
                lo, hi = max(0, i - 4 * win), min(n, i + 4 * win + 1)
                left, right = c[lo:i + 1], c[i:hi]
                if kind == "max":
                    ok = c[i] - left.min() > min_prom and c[i] - right.min() > min_prom
                else:
                    ok = left.max() - c[i] > min_prom and right.max() - c[i] > min_prom
                if ok:
                    found.append((i, ax))
    found.sort()
    # two extrema closer than win (a corner-ish bump) keep the first
    out = []
    for i, ax in found:
        if out and i - out[-1][0] < win:
            continue
        out.append((i, ax))
    return out


def axis_tangent(seg, ax, leaving):
    """Unit tangent at an extremum end of `seg`, exactly horizontal (ax=1) or vertical (ax=0).
    leaving=True: tangent leaving seg[0]; False: tangent at seg[-1] pointing back into seg."""
    p = seg[0] if leaving else seg[-1]
    q = seg[min(len(seg) - 1, 4)] if leaving else seg[max(0, len(seg) - 5)]
    d = q - p
    if ax == 1:
        return np.array([1.0 if d[0] >= 0 else -1.0, 0.0])
    return np.array([0.0, 1.0 if d[1] >= 0 else -1.0])


def extrema_pass(nodes, min_bulge):
    """Put a node on every real x/y extremum of every curve (its handles come out exactly 0/90 deg)."""
    out = []
    m = len(nodes)
    for i in range(m):
        a, b = nodes[i], nodes[(i + 1) % m]
        out.append(a)
        if is_line(a, b):
            continue
        pieces = split_at_extrema(seg_points(a, b), min_bulge)
        if len(pieces) == 1:
            continue
        for k, (c, ax) in enumerate(pieces):
            out[-1]["hout"] = tuple(c[1])
            if k < len(pieces) - 1:
                out.append({"p": tuple(c[3]), "hin": tuple(c[2]), "hout": None, "corner": False, "ext": ax})
            else:
                b["hin"] = tuple(c[2])
    return out


def merge_pass(nodes, tol, step):
    """Remove smooth nodes that are neither extrema nor corners when one cubic can replace their two segments."""
    changed = True
    while changed and len(nodes) > 3:
        changed = False
        m = len(nodes)
        for i in range(m):
            n = nodes[i]
            if n.get("corner") or n.get("ext") is not None or n["hin"] is None or n["hout"] is None:
                continue
            a, b = nodes[i - 1], nodes[(i + 1) % m]
            if is_line(a, n) or is_line(n, b):
                continue
            pts = sample_segment(a, n, step) + sample_segment(n, b, step)[1:]
            t1 = np.array(unit(sub(seg_points(a, n)[1], a["p"])))
            t2 = np.array(unit(sub(seg_points(n, b)[2], b["p"])))
            pts = np.asarray(pts)
            u = _chord_param(pts)
            ctrl = _generate(pts, u, t1, t2)
            for _ in range(4):
                u = _reparam(ctrl, pts, u)
                ctrl = _generate(pts, u, t1, t2)
            err, _ = _max_err(ctrl, pts, u)
            if err < tol:
                a["hout"] = tuple(ctrl[1])
                b["hin"] = tuple(ctrl[2])
                nodes.pop(i)
                changed = True
                break
    return nodes


def straighten(nodes, straight_tol):
    m = len(nodes)
    for i in range(m):
        a, b = nodes[i], nodes[(i + 1) % m]
        if is_line(a, b):
            continue
        p0, c1, c2, p3 = seg_points(a, b)
        ch = math.dist(p0, p3)
        if ch < 1e-9:
            continue

        def dist(c):
            return abs((p3[0] - p0[0]) * (c[1] - p0[1]) - (p3[1] - p0[1]) * (c[0] - p0[0])) / ch

        if dist(c1) < straight_tol and dist(c2) < straight_tol:
            a["hout"] = None
            b["hin"] = None
    return nodes


def square_handles(nodes, max_deg):
    """Handles within max_deg of horizontal/vertical become exactly 0/90 deg (the lettering 0-or-90 rule).
    Smooth nodes keep both handles colinear."""
    for n in nodes:
        for key in ("hin", "hout"):
            h = n[key]
            if h is None:
                continue
            v = sub(h, n["p"])
            L = math.hypot(*v)
            if L < 1e-9:
                continue
            ang = math.degrees(math.atan2(v[1], v[0])) % 90
            if min(ang, 90 - ang) <= max_deg:
                if abs(v[0]) >= abs(v[1]):
                    n[key] = (n["p"][0] + math.copysign(L, v[0]), n["p"][1])
                else:
                    n[key] = (n["p"][0], n["p"][1] + math.copysign(L, v[1]))
        if not n.get("corner") and n["hin"] is not None and n["hout"] is not None:
            vin = unit(sub(n["p"], n["hin"]))
            vout = unit(sub(n["hout"], n["p"]))
            if angle_between(vin, vout) < 25:
                d = unit(add(vin, vout))
                li, lo = math.dist(n["p"], n["hin"]), math.dist(n["p"], n["hout"])
                n["hin"] = sub(n["p"], mul(d, li))
                n["hout"] = add(n["p"], mul(d, lo))
    return nodes


def snap_axis_lines(nodes, max_deg):
    """Lines within max_deg of horizontal/vertical are made exact by moving both ends to their mean (handles ride
    along with their node)."""
    m = len(nodes)
    for i in range(m):
        a, b = nodes[i], nodes[(i + 1) % m]
        if not is_line(a, b):
            continue
        v = sub(b["p"], a["p"])
        if math.hypot(*v) < 1e-9:
            continue
        ang = math.degrees(math.atan2(abs(v[1]), abs(v[0])))
        if ang <= max_deg:
            y = (a["p"][1] + b["p"][1]) / 2
            move_node(a, (a["p"][0], y))
            move_node(b, (b["p"][0], y))
        elif 90 - ang <= max_deg:
            x = (a["p"][0] + b["p"][0]) / 2
            move_node(a, (x, a["p"][1]))
            move_node(b, (x, b["p"][1]))
    return nodes


def move_node(n, p):
    d = sub(p, n["p"])
    n["p"] = p
    if n["hin"] is not None:
        n["hin"] = add(n["hin"], d)
    if n["hout"] is not None:
        n["hout"] = add(n["hout"], d)


def apply_overshoot(contours, pct, flat_min=0.04, near=0.03):
    """Push round extrema past the flat tops/bottoms they sit on by pct % of the mark height (type overshoot).
    Flat references are horizontal lines at least flat_min of the mark width. Returns how many nodes moved."""
    allp = [n["p"] for c in contours for n in c]
    if not allp:
        return 0, "empty"
    xs, ys = [p[0] for p in allp], [p[1] for p in allp]
    W, H = max(xs) - min(xs), max(ys) - min(ys)
    flats = []
    for c in contours:
        m = len(c)
        for i in range(m):
            a, b = c[i], c[(i + 1) % m]
            if is_line(a, b) and abs(a["p"][1] - b["p"][1]) < 1e-6 and abs(a["p"][0] - b["p"][0]) > flat_min * W:
                flats.append(a["p"][1])
    if not flats:
        return 0, "no flat tops/bottoms to overshoot against"
    moved = 0
    d = pct / 100 * H
    for c in contours:
        m = len(c)
        for i, n in enumerate(c):
            if n.get("corner") or n["hin"] is None or n["hout"] is None:
                continue
            if abs(n["hin"][1] - n["p"][1]) > 1e-6 or abs(n["hout"][1] - n["p"][1]) > 1e-6:
                continue  # not a horizontal-tangent (y) extremum
            y = n["p"][1]
            ref = min(flats, key=lambda f: abs(f - y))
            if abs(ref - y) > near * H:
                continue
            # which way does the curve bulge? neighbours are on the other side of the extremum
            ny = (c[i - 1]["p"][1] + c[(i + 1) % m]["p"][1]) / 2
            direction = -1 if ny > y else 1  # top extremum (neighbours below in svg y) -> push up
            move_node(n, (n["p"][0], ref + direction * d))
            moved += 1
    return moved, "%d flat references" % len(set(round(f, 2) for f in flats))


def snap_grid(contours, g):
    for c in contours:
        for n in c:
            p = (round(n["p"][0] / g) * g, round(n["p"][1] / g) * g)
            move_node(n, p)


def axis_handle_share(contours):
    tot = ok = 0
    for c in contours:
        for n in c:
            for key in ("hin", "hout"):
                if n[key] is None:
                    continue
                v = sub(n[key], n["p"])
                if math.hypot(*v) < 1e-9:
                    continue
                tot += 1
                if abs(v[0]) < 1e-6 or abs(v[1]) < 1e-6:
                    ok += 1
    return ok / tot if tot else 1.0


CLEAN_DEFAULTS = {"tol": 0.5, "merge": 1.5, "corner_deg": 38.0, "straight": 0.22, "ext_min": 0.35,
                  "square_deg": 7.0, "snap_deg": 3.0, "smooth": 1.5, "extrema": True}


def clean_doc(doc, opt=None, overshoot=0.0, grid=0.0, min_area=0.0):
    opt = dict(CLEAN_DEFAULTS, **(opt or {}))
    allpts = [p for sh in doc["shapes"] for s in sh["subs"] for p in flatten(s, 1.0)]
    if not allpts:
        return doc, {"nodes_before": 0, "nodes_after": 0}
    xs, ys = [p[0] for p in allpts], [p[1] for p in allpts]
    S = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    before = node_count(doc)
    shapes_nodes = []
    dropped = 0
    for sh in doc["shapes"]:
        cs = []
        for s in sh["subs"]:
            poly = flatten(s, 0.5)
            a = abs(poly_area(poly))
            if a < (min_area / 100) * S * S:
                dropped += 1
                continue
            nodes = to_nodes(s)
            if not s["closed"]:
                cs.append(("open", s))
                continue
            new, _ = redraw_contour(nodes, S, opt)
            cs.append(("nodes", new))
        shapes_nodes.append(cs)
    contours = [c for cs in shapes_nodes for kind, c in cs if kind == "nodes"]
    moved, note = (0, "off")
    if overshoot:
        moved, note = apply_overshoot(contours, overshoot)
    if grid:
        snap_grid(contours, grid)
    out = {"viewbox": doc["viewbox"], "shapes": []}
    for sh, cs in zip(doc["shapes"], shapes_nodes):
        subs_ = [from_nodes(c) if kind == "nodes" else c for kind, c in cs]
        if subs_:
            # Keep the input's fill-rule: forcing even-odd turns every overlap of two contours (a letter
            # join, a script connection) into a hairline notch.
            out["shapes"].append({"fill": sh["fill"], "rule": sh.get("rule") or "evenodd", "subs": subs_,
                                  "id": sh.get("id")})
    rep = {"nodes_before": before, "nodes_after": node_count(out), "axis_handles": axis_handle_share(contours),
           "corners": sum(1 for c in contours for n in c if n.get("corner")),
           "overshoot_moved": moved, "overshoot_note": note, "specks_dropped": dropped}
    a = ink_mask(doc, 512, pad=0.04)
    b = ink_mask(out, 512, pad=0.04)
    rep["iou_vs_input"] = iou(a, b)
    rep["fidelity_1px"] = fidelity(a, b)
    rep["hairline_px"] = int(hairline_cuts(a, b).sum())
    return out, rep


def disk_erode(mask, r):
    return ~disk_dilate(~mask, r)


def hairline_cuts(a, b, r=2):
    """Thin cuts the cleanup made into the ink: pixels inked in `a` (input), empty in `b` (clean), that a
    morphological closing of `b` (radius r) fills back in. A cut narrower than ~2r px (a notch at a letter
    join, a sliver between overlapping contours) closes; an honest 1 px edge shift on an outline does not."""
    return a & ~b & disk_erode(disk_dilate(b, r), r)


# A cleanup that cuts this many hairline pixels into the ink (at the 512 px check render) is a fidelity
# failure, however small its area: at 16 px it reads as a broken join, at 2 m as a visible white seam.
HAIRLINE_PX = 6


def fidelity(a, b, r=1):
    """1 - (pixels that differ by more than r px) / union, capped below the 0.97 warning when the cleanup
    cut hairline notches into the ink. Plain IoU punishes thin line art for sub-pixel shifts; this counts
    only real departures from the drawing, and a 1 px notch at a join is one even though its area is tiny."""
    err = (a & ~disk_dilate(b, r)) | (b & ~disk_dilate(a, r))
    u = (a | b).sum()
    f = float(1 - err.sum() / u) if u else 1.0
    cuts = int(hairline_cuts(a, b).sum())
    if cuts >= HAIRLINE_PX:
        f = min(f, 0.96 - min(0.5, cuts / max(u, 1) * 10))
    return f


def poly_area(poly):
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2


def print_clean_report(rep, label=""):
    print("clean %s nodes %d -> %d (%.0f%% fewer)  corners %d  0/90 handles %.0f%%  overshoot: %s (%d moved)  "
          "IoU vs input %.3f, fidelity(1px) %.3f%s" % (label, rep["nodes_before"], rep["nodes_after"],
                                                      100 * (1 - rep["nodes_after"] / max(rep["nodes_before"], 1)),
                                                      rep["corners"], 100 * rep["axis_handles"],
                                                      rep["overshoot_note"], rep["overshoot_moved"],
                                                      rep["iou_vs_input"], rep.get("fidelity_1px", 1.0),
                                                      ("  specks dropped %d" % rep["specks_dropped"])
                                                      if rep["specks_dropped"] else ""))
    if rep.get("fidelity_1px", 1.0) < 0.97:
        print("  WARN: the cleanup moved the drawing (fidelity < 0.97). Lower --tol or check corners.")
    if rep.get("hairline_px", 0) >= HAIRLINE_PX:
        print("  WARN: %d px of hairline notches cut into the ink (letter joins / overlapping contours). "
              "Check the joins at 100%%; keep the input's fill-rule or union the overlaps." % rep["hairline_px"])


def cmd_clean(a):
    doc = read_svg(a.svg)
    out, rep = clean_doc(doc, {"tol": a.tol, "corner_deg": a.corner_deg}, a.overshoot, a.grid, a.min_area)
    write_svg(out, a.out, "logo_lab clean: refit on extrema; still check it by eye at 16 px and 2 m")
    print_clean_report(rep, os.path.basename(a.svg))
    if a.compare:
        compare_png([None, doc, out], a.compare, ["input", "clean"])
    return 0


# ============================================================================================ vectorize


def flat_field(gray, radius=None):
    """Divide out uneven lighting / paper tone so a phone photo of a sketch thresholds cleanly."""
    g = gray.astype(np.float32) / 255
    h, w = g.shape
    n = radius or 12
    # paper brightness per block = its 95th percentile; blocks that are mostly ink borrow from paper blocks
    ys = np.linspace(0, h, n + 1).astype(int)
    xs = np.linspace(0, w, n + 1).astype(int)
    blk = np.array([[np.percentile(g[ys[i]:ys[i + 1], xs[j]:xs[j + 1]], 95) for j in range(n)] for i in range(n)])
    paper = np.median(blk[blk >= np.percentile(blk, 50)])
    if blk[blk > paper * 0.75].std() < 0.03:  # evenly lit (scans, generator output): leave it alone
        return g
    good = blk > paper * 0.75
    fill = blk.copy()
    if good.any():
        gy, gx = np.nonzero(good)
        for i, j in zip(*np.nonzero(~good)):
            k = np.argmin((gy - i) ** 2 + (gx - j) ** 2)
            fill[i, j] = blk[gy[k], gx[k]]
    bg = np.asarray(Image.fromarray((fill * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return np.clip(g / np.maximum(bg, 0.05), 0, 1)


def prep_sketch(path, work=1024, stroke=0.0, min_area=0.03, margin=0.08):
    """Sketch scan/thumbnail -> clean binary ink mask (True = ink), cropped to the mark with a margin."""
    import vectorize as vz
    img = Image.open(path).convert("L")
    k = work / max(img.size)
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    g = flat_field(np.asarray(img))
    g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),
                   np.float32) / 255
    t = vz.otsu(g.ravel())
    ink = g < min(t, 0.82)
    ink = vz.majority3(ink.astype(np.int32), 2).astype(bool)
    ink = drop_small(ink, min_area / 100 * ink.size)
    ink = ~drop_small(~ink, min_area / 100 * ink.size)  # fill pinholes
    ys, xs = np.nonzero(ink)
    if len(xs) == 0:
        raise SystemExit("vectorize: no ink found in %s" % path)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    side = max(x1 - x0, y1 - y0)
    m = int(side * margin) + 4
    ink = np.pad(ink, m)[y0:y1 + 1 + 2 * m, x0:x1 + 1 + 2 * m]
    if stroke:
        ink = monoline(ink, stroke * max(ink.shape))
    return ink


def drop_small(mask, min_px):
    """Remove 8-connected components smaller than min_px (pure numpy union-find via PIL-free labelling)."""
    lab, n = label(mask)
    if n == 0:
        return mask
    sizes = np.bincount(lab.ravel())
    keep = sizes >= min_px
    keep[0] = False
    return keep[lab]


def label(mask):
    """Connected components (4-connected) with a two-pass union-find on run lengths. -> (labels, count)."""
    h, w = mask.shape
    labels = np.zeros((h, w), np.int32)
    parent = [0]

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    prev_runs = []
    for y in range(h):
        row = mask[y]
        if not row.any():
            prev_runs = []
            continue
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        starts, ends = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        runs = []
        j = 0
        for s, e in zip(starts.tolist(), ends.tolist()):
            lab_ = None
            while j < len(prev_runs) and prev_runs[j][1] <= s:
                j += 1
            k = j
            while k < len(prev_runs) and prev_runs[k][0] < e:
                pl = find(prev_runs[k][2])
                if lab_ is None:
                    lab_ = pl
                elif pl != lab_:
                    parent[max(pl, lab_)] = min(pl, lab_)
                    lab_ = min(pl, lab_)
                k += 1
            if lab_ is None:
                parent.append(len(parent))
                lab_ = len(parent) - 1
            labels[y, s:e] = lab_
            runs.append((s, e, lab_))
        prev_runs = runs
    roots = np.array([find(i) for i in range(len(parent))], np.int32)
    uniq, inv = np.unique(roots, return_inverse=True)
    remap = inv.astype(np.int32)
    out = remap[labels]
    return out, len(uniq) - 1


def zhang_suen(mask, max_iter=200):
    """Skeleton of a binary mask (Zhang-Suen thinning, vectorised)."""
    img = np.pad(mask.astype(np.uint8), 1)
    for _ in range(max_iter):
        changed = False
        for step in (0, 1):
            P2 = img[:-2, 1:-1]
            P3 = img[:-2, 2:]
            P4 = img[1:-1, 2:]
            P5 = img[2:, 2:]
            P6 = img[2:, 1:-1]
            P7 = img[2:, :-2]
            P8 = img[1:-1, :-2]
            P9 = img[:-2, :-2]
            c = img[1:-1, 1:-1]
            nb = [P2, P3, P4, P5, P6, P7, P8, P9]
            B = sum(n.astype(np.int32) for n in nb)
            seq = nb + [P2]
            A = sum(((seq[k] == 0) & (seq[k + 1] == 1)).astype(np.int32) for k in range(8))
            if step == 0:
                cond = (P2 * P4 * P6 == 0) & (P4 * P6 * P8 == 0)
            else:
                cond = (P2 * P4 * P8 == 0) & (P2 * P6 * P8 == 0)
            rm = (c == 1) & (B >= 2) & (B <= 6) & (A == 1) & cond
            if rm.any():
                img[1:-1, 1:-1][rm] = 0
                changed = True
        if not changed:
            break
    return img[1:-1, 1:-1].astype(bool)


def disk_dilate(mask, r):
    r = max(1, int(round(r)))
    out = np.zeros_like(mask)
    p = np.pad(mask, r)
    h, w = mask.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r * 0.6:
                out |= p[r + dy:r + dy + h, r + dx:r + dx + w]
    return out


def monoline(mask, width):
    """Redraw a sketch as one even stroke weight: skeleton, prune spurs, then a round nib of `width` px.
    Use only when the idea is a monoline mark; it erases intended thick-thin contrast."""
    sk = zhang_suen(mask)
    # prune spurs shorter than the nib (endpoint walks)
    for _ in range(int(width)):
        p = np.pad(sk, 1)
        nb = sum(np.roll(np.roll(p, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                 if dy or dx)[1:-1, 1:-1]
        ends = sk & (nb <= 1)
        if not ends.any():
            break
        sk = sk & ~ends
    return disk_dilate(sk, width / 2)


def trace_mask(mask, engine="auto", vt_opts=None):
    """Binary ink mask -> raw SVG text (the tracer's own output, before clean)."""
    import vectorize as vz
    h, w = mask.shape
    if engine in ("auto", "vtracer"):
        try:
            import vtracer
        except ImportError:
            if engine == "vtracer":
                raise SystemExit("vectorize: --engine vtracer needs `pip install vtracer` (or uv run this script)")
            vtracer = None
        if vtracer is not None:
            opts = dict(corner_threshold=60, filter_speckle=8, length_threshold=4.0, splice_threshold=45,
                        path_precision=2, mode="spline")
            opts.update(vt_opts or {})
            png = Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).convert("RGB")
            import io
            buf = io.BytesIO()
            png.save(buf, "PNG")
            if hasattr(vtracer, "Config"):
                svg = vtracer.Config(clustering="binary", **opts).convert_bytes(buf.getvalue())
            else:  # vtracer 0.6 API
                svg = vtracer.convert_raw_image_to_svg(buf.getvalue(), img_format="png", colormode="binary",
                                                       **opts)
            if "viewBox" not in svg:
                svg = svg.replace("<svg ", '<svg viewBox="0 0 %d %d" ' % (w, h), 1)
            return svg, "vtracer"
    tmp = tempfile.mkdtemp()
    try:
        src = os.path.join(tmp, "m.png")
        Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).save(src)
        out = os.path.join(tmp, "m.svg")
        eng = "potrace" if (engine in ("auto", "potrace") and shutil.which("potrace")) else "builtin"
        r = vz.vectorize(src, out, smooth=True, engine=eng, work=max(w, h))
        return open(out).read(), r["engine"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def draw_nodes(img, doc, size, color=(220, 40, 40), handles=False):
    """Overlay on-curve nodes (and handles) of a doc rendered at `size` (same fit as render())."""
    vb = doc["viewbox"]
    W = H = size
    s = min(W / vb[2], H / vb[3])
    ox = (W - vb[2] * s) / 2 - vb[0] * s
    oy = (H - vb[3] * s) / 2 - vb[1] * s

    def P(p):
        return (p[0] * s + ox, p[1] * s + oy)

    d = ImageDraw.Draw(img)
    for sh in doc["shapes"]:
        for sb in sh["subs"]:
            pts = [sb["start"]] + [seg[-1] for seg in sb["segs"]]
            if handles:
                prev = sb["start"]
                for seg in sb["segs"]:
                    if seg[0] == "C":
                        for a_, b_ in ((prev, seg[1]), (seg[3], seg[2])):
                            if math.dist(a_, b_) > 1e-6:
                                d.line([P(a_), P(b_)], fill=(40, 120, 220), width=1)
                                x, y = P(b_)
                                d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(40, 120, 220))
                    prev = seg[-1]
            for p in pts:
                x, y = P(p)
                d.rectangle((x - 2.5, y - 2.5, x + 2.5, y + 2.5), outline=color, width=1)
    return img


def compare_png(panels, out, labels, sketch=None, size=420):
    """[sketch-or-None, raw doc, clean doc] -> side-by-side PNG with node overlays."""
    tiles = []
    if sketch is not None:
        im = ImageOps.contain(Image.open(sketch).convert("RGB"), (size, size))
        t = Image.new("RGB", (size, size), "white")
        t.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
        tiles.append(("sketch (raw exploration)", t))
    for lab_, doc in zip(labels, [p for p in panels if p is not None]):
        t = render(doc, size, pad=0.04, recolor=lambda c: (215, 215, 215) if sum(c) < 3 * 140 else (255, 255, 255))
        pad_doc = dict(doc)
        m = max(doc["viewbox"][2], doc["viewbox"][3]) * 0.04
        vb = doc["viewbox"]
        pad_doc["viewbox"] = (vb[0] - m, vb[1] - m, vb[2] + 2 * m, vb[3] + 2 * m)
        draw_nodes(t, pad_doc, size, handles=(lab_ != "raw trace"))
        tiles.append(("%s: %d nodes" % (lab_, node_count(doc)), t))
        solid = render(doc, size, pad=0.04)
        tiles.append(("%s (fill)" % lab_, solid))
    W = len(tiles) * (size + 10) + 10
    sheet = Image.new("RGB", (W, size + 44), (238, 238, 234))
    d = ImageDraw.Draw(sheet)
    for i, (txt, t) in enumerate(tiles):
        x = 10 + i * (size + 10)
        sheet.paste(t, (x, 34))
        d.text((x, 8), txt, fill=(20, 20, 20), font=_font(16))
    sheet.save(out)
    return out


def vectorize_one(src, out_raw, out_clean, compare, a):
    mask = prep_sketch(src, work=a.work, stroke=a.stroke)
    raw_svg, eng = trace_mask(mask, a.engine)
    open(out_raw, "w").write(raw_svg)
    raw = read_svg(raw_svg)
    clean, rep = clean_doc(raw, {"tol": a.tol, "corner_deg": a.corner_deg}, a.overshoot, a.grid, a.min_area)
    for sh in clean["shapes"]:
        if sum(hex_rgb(sh["fill"])) < 3 * 140:
            sh["fill"] = a.ink
    write_svg(clean, out_clean, "logo_lab: traced from a sketch and refit on extrema (%s). Redraw by eye before "
                                "it ships; provenance in lab.json" % eng)
    if compare:
        compare_png([raw, clean], compare, ["raw trace", "clean"], sketch=src)
    rep["engine"] = eng
    return rep


def cmd_rerender(a):
    """Re-render picked AI sketches at a higher resolution with the same prompt and seed (local mflux), so the
    tracer gets clean edges. Explore small and fast, then spend pixels only on the survivors."""
    data = load_lab(a.lab)
    picks = a.only or data.get("picks", [])
    by_n = {it["n"]: it for it in data["items"]}
    plan = [dict(by_n[n]) for n in picks if by_n.get(n, {}).get("kind") == "ai-sketch" and by_n[n].get("prompt")]
    if not plan:
        print("rerender: no AI-sketch picks with a recorded prompt")
        return 2
    hdir = os.path.join(a.lab, "picks_hi")
    os.makedirs(hdir, exist_ok=True)
    done_n = []

    def done(it, dst, meta):
        it_ = by_n[it["n"]]
        it_["hi_file"] = os.path.relpath(dst, a.lab)
        it_["hi_meta"] = dict(meta, size=a.size, sha256=sha256_file(dst))
        done_n.append(it["n"])
        print("  #%02d -> %s (%ss)" % (it["n"], dst, meta["secs"]), flush=True)
        save_lab(a.lab, data)

    run_mflux_batch(plan, hdir, a.model, a.size, done, a.steps)
    print("rerender: %d of %d picks at %s; vectorize now uses them" % (len(done_n), len(plan), a.size))
    return 0 if done_n else 1


def cmd_vectorize(a):
    jobs = []
    if a.lab:
        data = load_lab(a.lab)
        picks = a.only or data.get("picks", [])
        if not picks:
            print("vectorize: no picks yet (logo_lab.py pick N N --lab %s)" % a.lab)
            return 2
        vdir = os.path.join(a.lab, "vectors")
        os.makedirs(vdir, exist_ok=True)
        by_n = {it["n"]: it for it in data["items"]}
        for n in picks:
            src = os.path.join(a.lab, by_n[n].get("hi_file") or by_n[n]["file"])
            jobs.append((n, src, os.path.join(vdir, "%02d.raw.svg" % n), os.path.join(vdir, "%02d.clean.svg" % n),
                         os.path.join(vdir, "%02d.compare.png" % n)))
    else:
        if not a.image or not a.out:
            print("vectorize: give IMAGE --out mark.svg, or --lab DIR")
            return 2
        base = os.path.splitext(a.out)[0]
        jobs.append((None, a.image, base + ".raw.svg", a.out, base + ".compare.png"))
    reports = {}
    for n, src, raw, clean, cmp_ in jobs:
        rep = vectorize_one(src, raw, clean, cmp_, a)
        reports[str(n) if n is not None else os.path.basename(src)] = rep
        print("vectorize %s [%s] -> %s" % (src, rep["engine"], clean))
        print_clean_report(rep, "")
        print("  compare: %s" % cmp_)
    if a.lab:
        data = load_lab(a.lab)
        data.setdefault("vectors", {}).update(reports)
        save_lab(a.lab, data)
        rows = [os.path.join(a.lab, "vectors", "%02d.compare.png" % n) for n, *_ in jobs]
        stack_images(rows, os.path.join(a.lab, "before_after.png"))
        print("before/after sheet: %s" % os.path.join(a.lab, "before_after.png"))
    return 0


def stack_images(paths, out, gap=8):
    ims = [Image.open(p).convert("RGB") for p in paths if os.path.exists(p)]
    if not ims:
        return None
    W = max(i.width for i in ims)
    H = sum(i.height for i in ims) + gap * (len(ims) + 1)
    s = Image.new("RGB", (W, H), (210, 210, 205))
    y = gap
    for im in ims:
        s.paste(im, (0, y))
        y += im.height + gap
    s.save(out)
    return out


# ============================================================================================ letter


class ContourPen:
    """fontTools pen -> list of closed subpaths (cubic), transformed by (scale, dx, baseline) to SVG coords."""

    def __init__(self, scale, dx, base):
        self.s, self.dx, self.base = scale, dx, base
        self.subs = []
        self.cur = None
        self.pos = None

    def T(self, p):
        return (self.dx + p[0] * self.s, self.base - p[1] * self.s)

    def moveTo(self, p):
        self.cur = {"start": self.T(p), "segs": [], "closed": False}
        self.subs.append(self.cur)
        self.pos = p

    def lineTo(self, p):
        self.cur["segs"].append(("L", self.T(p)))
        self.pos = p

    def curveTo(self, *pts):
        if len(pts) == 3:
            self.cur["segs"].append(("C", self.T(pts[0]), self.T(pts[1]), self.T(pts[2])))
            self.pos = pts[2]
        else:
            from fontTools.pens.basePen import decomposeSuperBezierSegment
            for c1, c2, p in decomposeSuperBezierSegment(pts):
                self.curveTo(c1, c2, p)

    def qCurveTo(self, *pts):
        from fontTools.pens.basePen import decomposeQuadraticSegment
        if pts[-1] is None:  # TrueType closed contour of only off-curve points
            pts = pts[:-1]
            mid = ((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2)
            self.moveTo(mid)
            pts = pts + (mid,)
        for q, p in decomposeQuadraticSegment(pts):
            p0 = self.pos
            c1 = (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1]))
            c2 = (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1]))
            self.curveTo(c1, c2, p)

    def closePath(self):
        if self.cur is not None:
            self.cur["closed"] = True
            if self.cur["segs"] and math.dist(self.cur["segs"][-1][-1], self.cur["start"]) > 1e-6:
                self.cur["segs"].append(("L", self.cur["start"]))
        self.cur = None

    endPath = closePath

    def addComponent(self, name, transform):
        raise NotImplementedError("decompose first")


def subs_to_skpath(subs):
    import pathops
    p = pathops.Path()
    for s in subs:
        p.moveTo(*s["start"])
        for seg in s["segs"]:
            if seg[0] == "L":
                p.lineTo(*seg[1])
            else:
                p.cubicTo(*seg[1], *seg[2], *seg[3])
        p.close()
    return p


def skpath_to_subs(path):
    subs, cur = [], None
    for verb, pts in path:
        v = getattr(verb, "name", str(verb).split(".")[-1])
        if v == "MOVE":
            cur = {"start": tuple(pts[0]), "segs": [], "closed": False}
            subs.append(cur)
        elif v == "LINE":
            cur["segs"].append(("L", tuple(pts[0])))
        elif v == "CUBIC":
            cur["segs"].append(("C", tuple(pts[0]), tuple(pts[1]), tuple(pts[2])))
        elif v == "QUAD":
            p0 = cur["segs"][-1][-1] if cur["segs"] else cur["start"]
            q, p = pts[0], pts[1]
            cur["segs"].append(("C", (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1])),
                                (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1])), tuple(p)))
        elif v == "CLOSE":
            if cur:
                cur["closed"] = True
                if cur["segs"] and math.dist(cur["segs"][-1][-1], cur["start"]) > 1e-6:
                    cur["segs"].append(("L", cur["start"]))
    return [s for s in subs if s["segs"]]


def sk_union(paths):
    import pathops
    out = pathops.Path()
    pen = out.getPen()
    pathops.union(paths, pen)
    return out


def sk_diff(a, b):
    import pathops
    out = pathops.Path()
    pathops.difference([a], [b], out.getPen())
    return out


def poly_skpath(pts):
    import pathops
    p = pathops.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    p.close()
    return p


def bbox_subs(subs):
    pts = [p for s in subs for p in flatten(s, 1.0)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def font_licence(tt):
    name = tt["name"]
    txt = " ".join(str(r.toUnicode()) for r in name.names if r.nameID in (13, 14) and r.isUnicode()) or ""
    if not txt:
        txt = " ".join(str(r) for r in name.names if r.nameID in (13, 14))
    if "open font license" in txt.lower() or "scripts.sil.org/ofl" in txt.lower() or "openfontlicense" in txt.lower():
        return "OFL-1.1"
    return "unknown (check before shipping)" if not txt else txt[:80]


def shape_text(tt, font_path, text, axes):
    """-> [(glyph name, x advance, x offset)] in font units. Uses HarfBuzz when present (kerning, ligatures)."""
    try:
        import uharfbuzz as hb
        blob = hb.Blob.from_file_path(font_path)
        face = hb.Face(blob)
        f = hb.Font(face)
        if axes:
            f.set_variations(axes)
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(f, buf, {"kern": True, "liga": True})
        order = tt.getGlyphOrder()
        return [(order[i.codepoint], p.x_advance, p.x_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    except ImportError:
        cmap = tt.getBestCmap()
        out = []
        for ch in text:
            g = cmap.get(ord(ch), ".notdef")
            out.append((g, tt["hmtx"][g][0], 0))
        return out


def parse_ops(ops):
    out = []
    for o in ops or []:
        parts = o.split(":")
        out.append((parts[0], parts[1:]))
    return out


def measure_stem(subs, upm_scale):
    """Stroke weight estimate: median horizontal run of ink across the middle rows of a glyph."""
    x0, y0, x1, y1 = bbox_subs(subs)
    sc = 200 / max(x1 - x0, y1 - y0, 1e-6)
    doc = {"viewbox": (x0, y0, x1 - x0, y1 - y0), "shapes": [{"fill": "#000", "subs": subs}]}
    W, H = max(8, int((x1 - x0) * sc)), max(8, int((y1 - y0) * sc))
    m = shape_mask(doc["shapes"][0], doc["viewbox"], (W, H), ss=1)
    runs = []
    for y in range(int(H * 0.35), int(H * 0.65)):
        row = m[y]
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        runs += list(en - st)
    if not runs:
        return (x1 - x0) * 0.15
    return float(np.median(runs)) / sc


def letter(text, font_path, ops=None, axes=None, size=200.0, tracking=0.0):
    """Set `text` and do glyph surgery. Returns (doc, plain_doc, report)."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    tt = TTFont(font_path)
    axes = axes or {}
    if axes and "fvar" in tt:
        from fontTools.varLib import instancer
        tt = instancer.instantiateVariableFont(tt, axes)
    upm = tt["head"].unitsPerEm
    s = size / upm
    os2 = tt["OS/2"] if "OS/2" in tt else None
    cap = getattr(os2, "sCapHeight", 0) or int(upm * 0.7)
    base = size * 1.0
    gs = tt.getGlyphSet()
    shaped = shape_text(tt, font_path, text, axes)
    ops = parse_ops(ops)
    kern = {}
    shift, scale_g, alt = {}, {}, {}
    for name, args in ops:
        if name == "track":
            tracking = float(args[0])
        elif name == "kern":
            kern[int(args[0])] = kern.get(int(args[0]), 0) + float(args[1])
        elif name == "shift":
            shift[int(args[0])] = (float(args[1]), float(args[2]) if len(args) > 2 else 0.0)
        elif name == "scale":
            scale_g[int(args[0])] = (float(args[1]), float(args[2]) if len(args) > 2 else float(args[1]))
        elif name == "alt":
            alt[int(args[0])] = args[1]
    glyphs = []
    x = 0.0
    for i, (g, adv, xoff) in enumerate(shaped):
        g = alt.get(i, g)
        if g not in gs:
            raise SystemExit("letter: glyph %r not in font" % g)
        rp = DecomposingRecordingPen(gs)
        gs[g].draw(rp)
        pen = ContourPen(s, 0.0, base)
        rp.replay(pen)
        subs = [sb for sb in pen.subs if sb["segs"]]
        if i in scale_g:
            sx, sy = scale_g[i]
            subs = transform_subpaths(subs, (sx, 0, 0, sy, 0, base * (1 - sy)))
        dx, dy = shift.get(i, (0.0, 0.0))
        subs = transform_subpaths(subs, (1, 0, 0, 1, x + xoff * s + dx * s, -dy * s))
        glyphs.append({"name": g, "subs": subs, "x": x})
        x += adv * s * (scale_g.get(i, (1, 1))[0]) + tracking * s + kern.get(i, 0) * s
    plain_subs = [sb for gl in glyphs for sb in skpath_to_subs(sk_union([subs_to_skpath(gl["subs"])]))]
    plain = {"viewbox": None, "shapes": [{"fill": "#000000", "subs": plain_subs}]}
    # stem from a straight-sided letter when there is one
    ref = next((gl for gl in glyphs if gl["name"] in ("l", "I", "H", "i", "n", "N")), glyphs[0])
    stem = measure_stem(ref["subs"], s)
    report = {"font": os.path.basename(font_path), "licence": font_licence(tt), "axes": axes, "stem": stem,
              "ops": [], "glyphs": [g["name"] for g in glyphs]}
    # joins: pull following letters left until they overlap the previous one by a quarter stem
    for name, args in ops:
        if name != "join":
            continue
        i = int(args[0])
        overlap = float(args[1]) * stem if len(args) > 1 else 0.25 * stem
        a_ = glyphs[i]
        b_ = glyphs[i + 1]
        gap = gap_between(a_["subs"], b_["subs"])
        dx = -(gap + overlap)
        for gl in glyphs[i + 1:]:
            gl["subs"] = transform_subpaths(gl["subs"], (1, 0, 0, 1, dx, 0))
        report["ops"].append("join %d+%d: moved %.1f so they share %.1f of stroke" % (i, i + 1, -dx, overlap))
    paths = [subs_to_skpath(gl["subs"]) for gl in glyphs]
    extra = []
    for name, args in ops:
        if name == "bar":  # bar:i:j:y_frac_of_cap:thickness_in_stems
            i, j = int(args[0]), int(args[1])
            yf = float(args[2]) if len(args) > 2 else 0.0
            th = (float(args[3]) if len(args) > 3 else 1.0) * stem
            x0 = bbox_subs(glyphs[i]["subs"])[0]
            x1 = bbox_subs(glyphs[j]["subs"])[2]
            yc = base - yf * cap * s
            extra.append(poly_skpath([(x0, yc - th / 2), (x1, yc - th / 2), (x1, yc + th / 2), (x0, yc + th / 2)]))
            report["ops"].append("bar %d..%d at %.2f cap, %.1f thick (drawn stroke, unioned)" % (i, j, yf, th))
    whole = sk_union(paths + extra)
    for name, args in ops:
        if name == "cut":  # cut:i:y_frac:angle:width_units  (i = -1 cuts the whole word)
            i = int(args[0])
            yf = float(args[1]) if len(args) > 1 else 0.5
            ang = math.radians(float(args[2]) if len(args) > 2 else 0.0)
            w = (float(args[3]) * s) if len(args) > 3 else 0.35 * stem
            if i >= 0:
                x0, _, x1, _ = bbox_subs(glyphs[i]["subs"])
            else:
                x0, _, x1, _ = bbox_subs(skpath_to_subs(whole))
            x0 -= stem
            x1 += stem
            yc = base - yf * cap * s
            cx = (x0 + x1) / 2
            hw = (x1 - x0) / 2
            ux, uy = math.cos(ang), -math.sin(ang)
            nx, ny = -uy, ux
            pts = [(cx - ux * hw - nx * w / 2, yc - uy * hw - ny * w / 2), (cx + ux * hw - nx * w / 2,
                                                                           yc + uy * hw - ny * w / 2),
                   (cx + ux * hw + nx * w / 2, yc + uy * hw + ny * w / 2), (cx - ux * hw + nx * w / 2,
                                                                           yc - uy * hw + ny * w / 2)]
            whole = sk_diff(whole, poly_skpath(pts))
            report["ops"].append("cut %s at %.2f cap, %.0f deg, %.1f wide" % ("word" if i < 0 else "glyph %d" % i,
                                                                             yf, math.degrees(ang), w))
        elif name == "terminal":  # terminal:i:top|bottom:angle
            i = int(args[0])
            where = args[1] if len(args) > 1 else "top"
            ang = math.radians(float(args[2]) if len(args) > 2 else 15)
            x0, y0, x1, y1 = bbox_subs(glyphs[i]["subs"])
            wdt = x1 - x0
            rise = math.tan(ang) * wdt
            big = 10 * (y1 - y0)
            if where == "top":
                pts = [(x0 - 1, y0 - 1 + 0), (x1 + 1, y0 - 1 + rise), (x1 + 1, y0 - big), (x0 - 1, y0 - big)]
            else:
                pts = [(x0 - 1, y1 + 1 - rise), (x1 + 1, y1 + 1), (x1 + 1, y1 + big), (x0 - 1, y1 + big)]
            whole = sk_diff(whole, poly_skpath(pts))
            report["ops"].append("terminal glyph %d %s sheared %.0f deg" % (i, where, math.degrees(ang)))
    for name, args in ops:
        if name == "inktrap":
            depth = float(args[0]) if args else 0.25
            whole, n = ink_traps(whole, stem * depth)
            report["ops"].append("ink traps: %d notches, depth %.1f" % (n, stem * depth))
    subs_ = skpath_to_subs(whole)
    x0, y0, x1, y1 = bbox_subs(subs_)
    m = 0.08 * (y1 - y0)
    vb = (x0 - m, y0 - m, x1 - x0 + 2 * m, y1 - y0 + 2 * m)
    doc = {"viewbox": vb, "shapes": [{"fill": "#000000", "subs": subs_, "id": "wordmark"}]}
    px0, py0, px1, py1 = bbox_subs(plain_subs)
    plain["viewbox"] = (min(px0 - m, vb[0]), min(py0 - m, vb[1]), max(px1 + m, vb[0] + vb[2]) - min(px0 - m, vb[0]),
                        max(py1 + m, vb[1] + vb[3]) - min(py0 - m, vb[1]))
    report["contours"] = len(subs_)
    report["nodes"] = node_count(doc)
    return doc, plain, report


def gap_between(a_subs, b_subs):
    """Smallest horizontal gap between the right edge of a and the left edge of b, over shared rows."""
    ax0, ay0, ax1, ay1 = bbox_subs(a_subs)
    bx0, by0, bx1, by1 = bbox_subs(b_subs)
    y0, y1 = max(ay0, by0), min(ay1, by1)
    if y1 <= y0:
        return bx0 - ax1
    x0, x1 = min(ax0, bx0), max(ax1, bx1)
    vb = (x0, y0, x1 - x0, y1 - y0)
    sc = 400 / max(vb[2], 1e-6)
    W, H = 400, max(4, int(vb[3] * sc))
    ma = shape_mask({"subs": a_subs}, vb, (W, H), ss=1)
    mb = shape_mask({"subs": b_subs}, vb, (W, H), ss=1)
    best = None
    for y in range(H):
        ra, rb = np.nonzero(ma[y])[0], np.nonzero(mb[y])[0]
        if len(ra) and len(rb):
            g = rb.min() - ra.max()
            best = g if best is None else min(best, g)
    if best is None:
        return bx0 - ax1
    return best / sc


def ink_traps(path, depth):
    """Cut a wedge notch into every acute concave junction (where a narrow white counter wedges into the ink)."""
    subs_ = skpath_to_subs(path)
    notches = []
    for sb in subs_:
        nodes = to_nodes(sb)
        m = len(nodes)
        for i in range(m):
            tin, tout = tangent_in(nodes, i), tangent_out(nodes, i)
            turn = angle_between(tin, tout)
            if turn < 50:
                continue
            p = nodes[i]["p"]
            # bisector of the wedge between the two edges (pointing between them)
            a_ = mul(tin, -1)
            bis = unit(add(a_, tout))
            if bis == (0.0, 0.0):
                continue
            probe = add(p, mul(bis, depth * 0.3))
            inside_wedge_ink = path.contains(probe)
            if inside_wedge_ink:
                continue  # wedge is ink: convex corner of the letter, no trap
            wedge_angle = angle_between(a_, tout)
            if wedge_angle > 110:
                continue
            # notch: from the corner back into the ink along -bis, base on the two edges
            tip = add(p, mul(bis, -depth))
            e1 = add(p, mul(a_, depth * 0.7))
            e2 = add(p, mul(tout, depth * 0.7))
            # both arms must be real strokes, not a boolean sliver
            prev_p = nodes[i - 1]["p"]
            next_p = nodes[(i + 1) % m]["p"]
            if math.dist(prev_p, p) < depth * 0.8 or math.dist(next_p, p) < depth * 0.8:
                continue
            if not path.contains(add(p, mul(bis, -depth * 0.5))):
                continue
            notches.append(poly_skpath([e1, tip, e2]))
    if not notches:
        return path, 0
    cut = sk_union(notches)
    return sk_diff(path, cut), len(notches)


def cmd_letter(a):
    axes = {}
    for kv in a.axis or []:
        k, v = kv.split("=")
        axes[k] = float(v)
    doc, plain, rep = letter(a.text, a.font, a.op, axes, tracking=a.track)
    write_svg(doc, a.out, "logo_lab letter: %s, %s; ops: %s" % (rep["font"], rep["licence"], "; ".join(rep["ops"])))
    print("letter %r  font %s (%s)  stem %.1f  contours %d  nodes %d" %
          (a.text, rep["font"], rep["licence"], rep["stem"], rep["contours"], rep["nodes"]))
    for o in rep["ops"]:
        print("  op: " + o)
    if "OFL" not in rep["licence"]:
        print("  WARN: font licence not recognised as OFL; check it before this ships")
    cmp_ = a.compare or os.path.splitext(a.out)[0] + ".compare.png"
    W = 1200
    vb = plain["viewbox"]
    H = max(120, int(W * vb[3] / vb[2]))
    top = render(plain, (W, H), recolor=lambda c: (150, 150, 150))
    bot = render({"viewbox": vb, "shapes": doc["shapes"]}, (W, H))
    sheet = Image.new("RGB", (W + 20, 2 * H + 80), (240, 240, 236))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), "set in the font (before)", fill=(20, 20, 20), font=_font(16))
    sheet.paste(top, (10, 28))
    d.text((10, H + 36), "after glyph surgery: " + "; ".join(rep["ops"])[:150], fill=(20, 20, 20), font=_font(16))
    sheet.paste(bot, (10, H + 58))
    sheet.save(cmp_)
    print("  compare: %s" % cmp_)
    return 0


# ============================================================================================ texture


def fbm(shape, seed, octaves=5, base=64):
    """Fractal value noise in [0,1] (numpy + PIL resizes)."""
    rng = np.random.default_rng(seed)
    h, w = shape
    acc = np.zeros(shape, np.float32)
    amp, tot = 1.0, 0.0
    cell = base
    for _ in range(octaves):
        gh, gw = max(2, h // cell + 2), max(2, w // cell + 2)
        g = rng.random((gh, gw)).astype(np.float32)
        up = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
        acc += up * amp
        tot += amp
        amp *= 0.5
        cell = max(1, cell // 2)
    return acc / tot


def procedural_paper(size, seed=3, tone=(243, 243, 239)):
    h, w = size[1], size[0]
    n = fbm((h, w), seed, 5, 96)
    fib = fbm((h, w), seed + 1, 3, 6)
    base = np.array(tone, np.float32)[None, None, :]
    img = base * (0.965 + 0.05 * n[..., None]) - 6 * (fib[..., None] - 0.5)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def print_ink(mask, spread_px, seed, density=0.9):
    """Ink gain + ragged edge + mottling + paper-tooth dropouts. mask bool -> alpha float [0,1]."""
    h, w = mask.shape
    m = Image.fromarray((mask * 255).astype(np.uint8))
    blur = np.asarray(m.filter(ImageFilter.GaussianBlur(max(0.6, spread_px))), np.float32) / 255
    edge_noise = fbm((h, w), seed, 4, max(4, int(spread_px * 6)))
    thr = 0.5 - 0.22 * (edge_noise - 0.5) - 0.08 * min(spread_px, 3) / 3  # gain: ink pushes out a little
    alpha = np.clip((blur - thr) * 6 + 0.5, 0, 1)
    mott = fbm((h, w), seed + 7, 4, 48)
    alpha *= density + (1 - density) * 2 * (mott - 0.5) + (1 - density) * 0.5
    tooth = fbm((h, w), seed + 11, 2, 2)
    alpha *= np.where(tooth > 0.86, 0.55, 1.0)
    return np.clip(alpha, 0, 1)


def texture_render(doc, out, size=1600, paper=None, ink=None, spread=1.2, misreg=2.5, seed=5, pad=0.18):
    """Presentation render: every colour layer printed as its own ink pass with its own registration error."""
    W = H = size
    if paper:
        pimg = Image.open(paper).convert("RGB")
        pimg = ImageOps.fit(pimg, (W, H), Image.LANCZOS)
        paper_src = paper
    else:
        pimg = procedural_paper((W, H), seed)
        paper_src = "procedural (no scan given)"
    canvas = np.asarray(pimg, np.float32) / 255
    rng = random.Random(seed)
    layers = {}
    for sh in doc["shapes"]:
        c = hex_rgb(sh["fill"])
        if sum(c) > 3 * 235:
            continue  # white = paper
        layers.setdefault(sh["fill"] if not ink else ink, []).append(sh)
    for k, (col, shapes) in enumerate(layers.items()):
        sub_doc = {"viewbox": doc["viewbox"], "shapes": shapes}
        mask = np.asarray(render(sub_doc, (W, H), bg=(255, 255, 255), pad=pad,
                                 recolor=lambda c: (0, 0, 0)).convert("L")) < 128
        if misreg and len(layers) > 1:
            dx, dy = rng.uniform(-misreg, misreg), rng.uniform(-misreg, misreg)
            mask = np.roll(np.roll(mask, int(round(dy)), 0), int(round(dx)), 1)
        a = print_ink(mask, spread, seed + k * 13)
        rgb = np.array(hex_rgb(col), np.float32) / 255
        canvas = canvas * (1 - a[..., None]) + canvas * rgb[None, None, :] * a[..., None]  # multiply like ink
    img = Image.fromarray(np.clip(canvas * 255, 0, 255).astype(np.uint8))
    img.save(out)
    meta = {"file": os.path.basename(out), "kind": "presentation render (not a production file)",
            "paper": paper_src, "spread_px": spread, "misregistration_px": misreg if len(layers) > 1 else 0,
            "layers": list(layers), "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    json.dump(meta, open(os.path.splitext(out)[0] + ".texture.json", "w"), indent=2)
    return meta


def fetch_paper(asset_id, out_dir):
    """Download a CC0 paper scan from ambientCG with scripts/assets.py (provenance written there)."""
    r = subprocess.run([sys.executable, os.path.join(HERE, "assets.py"), "ambientcg", "get", asset_id, "--res",
                        "2K-JPG", "--out", out_dir], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise SystemExit("texture: assets.py failed: %s" % (r.stderr or r.stdout)[-300:])
    for root, _, files in os.walk(os.path.join(out_dir, asset_id)):
        for f in sorted(files):
            if "color" in f.lower() and f.lower().endswith((".jpg", ".png")):
                return os.path.join(root, f)
    raise SystemExit("texture: no Color map in %s" % out_dir)


def load_mark(path):
    if path.lower().endswith(".svg"):
        return read_svg(path)
    # raster mark: trace quickly so every tool sees vectors
    mask = prep_sketch(path, work=1024, margin=0.02)
    svg, _ = trace_mask(mask, "auto")
    return read_svg(svg)


def cmd_texture(a):
    doc = load_mark(a.mark)
    paper = a.paper
    if a.fetch_paper:
        paper = fetch_paper(a.fetch_paper, a.assets_dir)
    meta = texture_render(doc, a.out, a.size, paper, a.ink, a.spread, a.misreg, a.seed)
    print("texture -> %s  paper: %s  (presentation only; ship the clean SVG)" % (a.out, meta["paper"]))
    return 0


# ============================================================================================ sheet


def mark_on(doc, px, fg, bg, pad=0.12):
    def rc(c):
        if sum(c) > 3 * 235:
            return bg
        return fg if fg is not None else c
    return render(doc, (px, px), bg=bg, recolor=rc, pad=pad)


def sheet(doc, out, ink="#111111", paper_rgb=(244, 244, 240), dark=(20, 20, 22), name=""):
    ink_rgb = hex_rgb(ink)
    W = 1600
    sheet_ = Image.new("RGB", (W, 1500), (228, 228, 224))
    d = ImageDraw.Draw(sheet_)
    d.text((24, 16), "logo_lab sheet %s  real pixel sizes (left) and enlarged nearest-neighbour (right of each)" % name,
           fill=(20, 20, 20), font=_font(20))
    # row 1: sizes on light and dark, colour as drawn
    y = 56
    x = 24
    for bg, fg, lab_ in ((paper_rgb, None, "light"), (dark, (240, 240, 236), "dark")):
        for px in (16, 32, 64):
            im = mark_on(doc, px, fg, bg, pad=0.06)
            sheet_.paste(im, (x, y + 4))
            big = im.resize((px * 4 if px > 16 else 128, px * 4 if px > 16 else 128), Image.NEAREST)
            sheet_.paste(big, (x + px + 8, y + 4))
            d.text((x, y + big.height + 8), "%s %dpx" % (lab_, px), fill=(40, 40, 40), font=_font(13, False))
            x += px + big.width + 28
    big512 = mark_on(doc, 512, None, paper_rgb)
    one = mark_on(doc, 300, ink_rgb, paper_rgb)
    rev = mark_on(doc, 300, (245, 245, 240), dark)
    y2 = 360
    sheet_.paste(big512, (24, y2))
    d.text((24, y2 + 516), "512 px", fill=(40, 40, 40), font=_font(13, False))
    sheet_.paste(one, (560, y2))
    d.text((560, y2 + 304), "one colour", fill=(40, 40, 40), font=_font(13, False))
    sheet_.paste(rev, (880, y2))
    d.text((880, y2 + 304), "reversed", fill=(40, 40, 40), font=_font(13, False))
    # context 1: browser tab + avatar list
    tab = Image.new("RGB", (560, 200), (222, 224, 228))
    td = ImageDraw.Draw(tab)
    td.rounded_rectangle((8, 8, 300, 44), 8, fill=(250, 250, 250))
    tab.paste(mark_on(doc, 16, None, (250, 250, 250), pad=0.04), (20, 18))
    td.text((44, 17), "no-slop-studio", fill=(30, 30, 30), font=_font(14, False))
    for r_ in range(3):
        yy = 64 + r_ * 44
        td.rectangle((8, yy, 552, yy + 38), fill=(255, 255, 255))
        av = mark_on(doc, 32, None, (255, 255, 255), pad=0.05) if r_ == 1 else Image.new("RGB", (32, 32),
                                                                                         (190, 196, 204))
        tab.paste(av, (14, yy + 3))
        td.text((56, yy + 10), ["someone/dotfiles", "jed/no-slop-studio", "other/agent-kit"][r_], fill=(30, 30, 30),
                font=_font(14, False))
    sheet_.paste(tab, (24, 920))
    d.text((24, 1124), "context 1: tab favicon 16 px + repo list 32 px", fill=(40, 40, 40), font=_font(13, False))
    # context 2: die-cut sticker on a dark laptop lid
    lid = Image.fromarray((np.clip(fbm((420, 460), 9, 4, 40)[..., None] * 18 + np.array([38, 40, 44]), 0, 255))
                          .astype(np.uint8))
    mk = render(doc, 300, bg=(255, 255, 255), pad=0.12)
    inkm = np.asarray(mk.convert("L")) < 200
    cut = disk_dilate(inkm, 14)
    sticker = np.where(cut[..., None], np.asarray(mk), 0).astype(np.uint8)
    st = Image.fromarray(sticker)
    shadow = Image.fromarray((cut * 120).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
    lid.paste((0, 0, 0), (66, 66), shadow)
    lid.paste(st, (58, 56), Image.fromarray((cut * 255).astype(np.uint8)))
    sheet_.paste(lid, (620, 920))
    d.text((620, 1344), "context 2: die-cut sticker on a laptop lid", fill=(40, 40, 40), font=_font(13, False))
    # context 3: one-colour print on paper
    tmp = os.path.join(tempfile.mkdtemp(), "p.png")
    texture_render(doc, tmp, size=420, ink=ink, spread=1.0, seed=4, pad=0.2)
    sheet_.paste(Image.open(tmp).convert("RGB"), (1110, 920))
    d.text((1110, 1344), "context 3: one-colour print, ink gain (presentation)", fill=(40, 40, 40),
           font=_font(13, False))
    sheet_.save(out)
    return out


def cmd_sheet(a):
    doc = load_mark(a.mark)
    out = sheet(doc, a.out, a.ink, hex_rgb(a.paper_color), name=os.path.basename(a.mark))
    print("sheet -> %s" % out)
    return 0


# ============================================================================================ folio


def construction(doc, size, bg=(246, 246, 243), fill=(222, 222, 218), line=(225, 60, 40), pad=0.16):
    """Honest construction overlay: the guides the drawing really uses (x/y values shared by 2+ on-curve nodes,
    bounding box, centre axes) plus nodes and handles. An organic drawing with no real build (more than 12 shared
    lines) gets nodes and handles only. No decorative golden circles."""
    img = render(doc, (size, size), bg=bg, pad=pad, recolor=lambda c: fill if sum(c) < 3 * 235 else bg)
    vb = doc["viewbox"]
    m = max(vb[2], vb[3]) * pad
    pvb = (vb[0] - m, vb[1] - m, vb[2] + 2 * m, vb[3] + 2 * m)
    s = min(size / pvb[2], size / pvb[3])
    ox = (size - pvb[2] * s) / 2 - pvb[0] * s
    oy = (size - pvb[3] * s) / 2 - pvb[1] * s
    pts = [p for sh in doc["shapes"] for sb in sh["subs"] for p in [sb["start"]] + [g[-1] for g in sb["segs"]]]
    if not pts:
        return img
    d = ImageDraw.Draw(img)
    tolv = max(vb[2], vb[3]) * 0.004

    def shared(vals):
        vals = sorted(vals)
        out, grp = [], [vals[0]]
        for v in vals[1:]:
            if v - grp[-1] <= tolv:
                grp.append(v)
            else:
                if len(grp) >= 2:
                    out.append(sum(grp) / len(grp))
                grp = [v]
        if len(grp) >= 2:
            out.append(sum(grp) / len(grp))
        return out

    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    gx, gy = shared(xs), shared(ys)
    if len(gx) + len(gy) <= 12:  # a built mark: show its real alignments; an organic one gets nodes only
        for x in gx:
            X = x * s + ox
            d.line([(X, 0), (X, size)], fill=(240, 170, 160), width=1)
        for y in gy:
            Y = y * s + oy
            d.line([(0, Y), (size, Y)], fill=(240, 170, 160), width=1)
    x0, x1, y0, y1 = min(xs) * s + ox, max(xs) * s + ox, min(ys) * s + oy, max(ys) * s + oy
    d.rectangle((x0, y0, x1, y1), outline=line, width=1)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for k in range(0, size, 10):  # dashed centre axes
        d.line([(cx, k), (cx, k + 5)], fill=(150, 150, 150))
        d.line([(k, cy), (k + 5, cy)], fill=(150, 150, 150))
    draw_nodes(img, {"viewbox": pvb, "shapes": doc["shapes"]}, size, color=line, handles=True)
    return img


def tile_text(img, text, color, idx=None, name=None):
    """Four-corner captions, the same on every tile (human-craft.md: a template obeyed with no exceptions)."""
    d = ImageDraw.Draw(img)
    f = _font(12, False)
    if idx is not None:
        d.text((14, 12), "%02d" % idx, fill=color, font=f)
    if name:
        tw = d.textlength(name, font=f)
        d.text((img.width - 14 - tw, 12), name, fill=color, font=f)
    d.text((14, img.height - 24), text, fill=color, font=f)
    return img


def folio(marks, out, brand="#d23a1e", name="", wordmark=None, ink="#111111"):
    """Logofolio-style presentation: big hero on brand colour, mark on black/white/brand tiles, a construction
    tile, a wordmark lockup and small application tiles (favicon, app icon, sticker, print)."""
    brand_rgb, ink_rgb = hex_rgb(brand), hex_rgb(ink)
    light = (244, 243, 239)
    black = (14, 14, 14)
    on_brand = (255, 255, 255) if sum(brand_rgb) < 3 * 150 else black
    G, T = 16, 440  # gutter, tile
    cols = 4
    W = G + cols * (T + G)
    doc = marks[0]
    # row 1: hero (2x2) + 4 colourways
    hero = mark_on(doc, 2 * T + G, on_brand, brand_rgb, pad=0.36)
    tile_text(hero, "logos & marks", on_brand, 1, name)
    tiles = [(mark_on(doc, T, ink_rgb, light, 0.34), "ink on paper", black),
             (mark_on(doc, T, light, black, 0.34), "reversed", light),
             (mark_on(doc, T, brand_rgb, light, 0.34), "brand on paper", black),
             (mark_on(doc, T, brand_rgb, black, 0.34), "brand on black", light)]
    H = G + (2 * T + G) + G + T + G + (T // 2) + G + (T + G if len(marks) > 1 or wordmark else 0) + 40
    sheet_ = Image.new("RGB", (W, H), (26, 26, 26))
    d = ImageDraw.Draw(sheet_)
    d.text((G, 10), "%s  logofolio" % name, fill=(230, 230, 230), font=_font(18))
    y = 40
    sheet_.paste(hero, (G, y))
    for k, (im, lab_, col) in enumerate(tiles):
        r, c = divmod(k, 2)
        tile_text(im, lab_, col, k + 2, name)
        sheet_.paste(im, (G + 2 * (T + G) + c * (T + G), y + r * (T + G)))
    y += 2 * T + 2 * G
    # row 2: construction (hairlines on a dark ground) + wordmark lockup (or mark 2) + app icon
    con = construction(doc, T, bg=(20, 20, 20), fill=(52, 52, 50), line=brand_rgb)
    tile_text(con, "construction: the real alignments, nodes, handles", (170, 170, 170), 6, name)
    sheet_.paste(con, (G, y))
    if wordmark is not None:
        lock = Image.new("RGB", (2 * T + G, T), light)
        mk = mark_on(doc, int(T * 0.6), ink_rgb, light, 0.08)
        lock.paste(mk, (int(T * 0.12), int(T * 0.2)))
        wvb = wordmark["viewbox"]
        ww = int(2 * T + G - T * 0.9)
        wh = max(20, int(ww * wvb[3] / wvb[2]))
        if wh > T * 0.5:
            wh = int(T * 0.5)
            ww = int(wh * wvb[2] / wvb[3])
        wimg = render(wordmark, (ww, wh), bg=light, recolor=lambda c: ink_rgb if sum(c) < 3 * 235 else light)
        lock.paste(wimg, (int(T * 0.8), (T - wh) // 2))
        tile_text(lock, "lockup: mark + lettered wordmark", (60, 60, 60), 7, name)
        sheet_.paste(lock, (G + T + G, y))
    else:
        alt = mark_on(marks[1] if len(marks) > 1 else doc, T, light, brand_rgb, 0.34)
        tile_text(alt, "second mark" if len(marks) > 1 else "on brand", light, 7, name)
        sheet_.paste(alt, (G + T + G, y))
        alt2 = mark_on(marks[1] if len(marks) > 1 else doc, T, ink_rgb, light, 0.34)
        tile_text(alt2, "positive", black, 8, name)
        sheet_.paste(alt2, (G + 2 * (T + G), y))
    icon = Image.new("RGB", (T, T), (30, 30, 30))
    ic = mark_on(doc, int(T * 0.62), on_brand, brand_rgb, 0.24)
    msk = Image.new("L", ic.size, 0)
    ImageDraw.Draw(msk).rounded_rectangle((0, 0, ic.width - 1, ic.height - 1), int(ic.width * 0.22), fill=255)
    icon.paste(ic, ((T - ic.width) // 2, (T - ic.height) // 2), msk)
    tile_text(icon, "app icon", (200, 200, 200), 9, name)
    sheet_.paste(icon, (G + 3 * (T + G), y))
    y += T + G
    # row 3: small application tiles
    sm = T // 2
    smalls = []
    fav = Image.new("RGB", (sm, sm), (222, 224, 228))
    fd = ImageDraw.Draw(fav)
    fd.rounded_rectangle((10, sm // 2 - 22, sm - 10, sm // 2 + 22), 8, fill=(250, 250, 250))
    fav.paste(mark_on(doc, 16, ink_rgb, (250, 250, 250), 0.04), (22, sm // 2 - 8))
    fd.text((46, sm // 2 - 8), name[:16] or "tab", fill=(30, 30, 30), font=_font(13, False))
    smalls.append((fav, "16 px tab"))
    smalls.append((mark_on(doc, sm, ink_rgb, light, 0.3).resize((32, 32), Image.LANCZOS).resize((sm, sm),
                                                                                                  Image.NEAREST),
                   "32 px, 7x"))
    tmp = os.path.join(tempfile.mkdtemp(), "p.png")
    texture_render(doc, tmp, size=sm, ink=ink, spread=0.8, seed=4, pad=0.25)
    smalls.append((Image.open(tmp).convert("RGB"), "one-colour print"))
    st = Image.new("RGB", (sm, sm), (40, 42, 46))
    mk = render(doc, int(sm * 0.8), bg=(255, 255, 255), pad=0.14,
                recolor=lambda c: ink_rgb if sum(c) < 3 * 235 else (255, 255, 255))
    inkm = np.asarray(mk.convert("L")) < 200
    cut = disk_dilate(inkm, 8)
    st.paste(Image.fromarray(np.where(cut[..., None], np.asarray(mk), 0).astype(np.uint8)),
             (int(sm * 0.1), int(sm * 0.1)), Image.fromarray((cut * 255).astype(np.uint8)))
    smalls.append((st, "die-cut sticker"))
    stamp = mark_on(doc, sm, brand_rgb, light, 0.3)
    smalls.append((stamp, "spot colour"))
    rev = mark_on(doc, sm, light, brand_rgb, 0.3)
    smalls.append((rev, "on brand"))
    tee = Image.new("RGB", (sm, sm), black)
    tee.paste(mark_on(doc, int(sm * 0.3), light, black, 0.05), (int(sm * 0.58), int(sm * 0.2)))
    smalls.append((tee, "left-chest print"))
    mono = mark_on(doc, sm, (120, 120, 120), (236, 236, 232), 0.3)
    smalls.append((mono, "grey / emboss proxy"))
    for k, (im, lab_) in enumerate(smalls):
        x = G + k * (sm + G // 2)
        if x + sm > W:
            break
        sheet_.paste(im, (x, y))
        d.text((x, y + sm + 2), lab_, fill=(200, 200, 200), font=_font(12, False))
    y += sm + G + 16
    if len(marks) > 1:  # finale: the range, every mark on its own tile, same size, same captions
        rows = math.ceil(len(marks) / cols)
        need = y + rows * (T + G) + 8
        if need > sheet_.height:
            grown = Image.new("RGB", (W, need), (26, 26, 26))
            grown.paste(sheet_, (0, 0))
            sheet_ = grown
        for k, md in enumerate(marks):
            r, c = divmod(k, cols)
            bg, fg = ((brand_rgb, on_brand) if k % 2 == 0 else (black, light))
            im = mark_on(md, T, fg, bg, 0.34)
            tile_text(im, "mark %d of %d" % (k + 1, len(marks)), fg, 10 + k, name)
            sheet_.paste(im, (G + c * (T + G), y + r * (T + G)))
        y += rows * (T + G)
    sheet_ = sheet_.crop((0, 0, W, y + 8))
    sheet_.save(out)
    return out


def cmd_folio(a):
    marks = [load_mark(m) for m in a.marks]
    wm = read_svg(a.wordmark) if a.wordmark else None
    out = folio(marks, a.out, a.brand, a.name or "", wm, a.ink)
    print("folio -> %s  (%d marks%s)" % (out, len(marks), ", wordmark lockup" if wm else ""))
    return 0


# ============================================================================================ cli


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    e = sp.add_parser("explore", help="volume sketch thumbnails + numbered contact sheet")
    e.add_argument("--brief", help="BRIEF.md with an 'Idea seeds' list")
    e.add_argument("--seed", action="append", help="idea seed 'name: description' (repeatable)")
    e.add_argument("--n", type=int, default=48)
    e.add_argument("--out", required=True, help="lab folder")
    e.add_argument("--sketch-dir", help="folder of your own scans/photos to add first")
    e.add_argument("--owner", help="who drew the --sketch-dir scans")
    e.add_argument("--provider", default="auto", help="any gen_image.py route (auto, nvidia, hf, agy, mflux...) "
                                                       "or mflux-batch: local mflux, model loaded once (free)")
    e.add_argument("--steps", type=int, default=9, help="mflux-batch denoising steps (z-image-turbo: 6-9)")
    e.add_argument("--model")
    e.add_argument("--size", default="1024x1024")
    e.add_argument("--jobs", type=int, default=4)
    e.add_argument("--timeout", type=int, default=180)
    e.add_argument("--plan-seed", type=int, default=7)
    e.add_argument("--cols", type=int, default=8)
    e.add_argument("--env-file", help="dotenv with provider keys (only known key names are read, never printed)")
    e.add_argument("--dry-run", action="store_true")
    e.add_argument("--fill", action="store_true", help="re-run only planned sketches that failed earlier")
    e.set_defaults(fn=cmd_explore)

    p = sp.add_parser("pick", help="copy picked sketch numbers to picks/")
    p.add_argument("numbers", type=int, nargs="+")
    p.add_argument("--lab", required=True)
    p.add_argument("--why", help="one line: why these survive the cull")
    p.set_defaults(fn=cmd_pick)

    def clean_args(q):
        q.add_argument("--tol", type=float, default=CLEAN_DEFAULTS["tol"], help="fit tolerance, %% of mark size")
        q.add_argument("--corner-deg", type=float, default=CLEAN_DEFAULTS["corner_deg"])
        q.add_argument("--overshoot", type=float, default=0.0, help="%% of height round extrema pass flats")
        q.add_argument("--grid", type=float, default=0.0, help="snap nodes to this unit grid")
        q.add_argument("--min-area", type=float, default=0.02, help="drop contours under this %% of size^2")

    v = sp.add_parser("vectorize", help="trace picks (or one image) and clean them")
    v.add_argument("image", nargs="?")
    v.add_argument("--out")
    v.add_argument("--lab")
    v.add_argument("--only", type=int, nargs="+", help="subset of picks")
    v.add_argument("--engine", default="auto", choices=["auto", "vtracer", "potrace", "builtin"])
    v.add_argument("--stroke", type=float, default=0.0, help="monoline redraw at this fraction of the mark size")
    v.add_argument("--work", type=int, default=1024)
    v.add_argument("--ink", default="#111111")
    clean_args(v)
    v.set_defaults(fn=cmd_vectorize)

    rr = sp.add_parser("rerender", help="re-render AI-sketch picks at a higher size, same prompt + seed (mflux)")
    rr.add_argument("--lab", required=True)
    rr.add_argument("--only", type=int, nargs="+")
    rr.add_argument("--size", default="768x768")
    rr.add_argument("--steps", type=int, default=9)
    rr.add_argument("--model")
    rr.set_defaults(fn=cmd_rerender)

    f = sp.add_parser("finish", help="generator finishing pass with each pick as the reference image")
    f.add_argument("--lab", required=True)
    f.add_argument("--only", type=int, nargs="+")
    f.add_argument("--provider", default="auto", help="ref-capable route: agy (Nano Banana subscription), gemini, "
                                                       "openai, fal; auto picks the first available")
    f.add_argument("--model")
    f.add_argument("--look", help="one sentence of finish direction (material, era, line quality)")
    f.add_argument("--text", help="exact lettering to include; kept only if OCR reads it back exactly")
    f.add_argument("--ink-word", default="black")
    f.add_argument("--paper-word", default="white")
    f.add_argument("--from-clean", action="store_true", help="use vectors/NN.clean.svg as the reference")
    f.add_argument("--variants", type=int, default=2)
    f.add_argument("--timeout", type=int, default=300)
    f.add_argument("--env-file")
    f.add_argument("--yes-spend", action="store_true")
    f.add_argument("--dry-run", action="store_true")
    f.set_defaults(fn=cmd_finish)

    c = sp.add_parser("clean", help="refit an SVG on extrema, snap, overshoot, report")
    c.add_argument("svg")
    c.add_argument("--out", required=True)
    c.add_argument("--compare", help="write a before/after PNG with nodes")
    clean_args(c)
    c.set_defaults(fn=cmd_clean)

    lt = sp.add_parser("letter", help="glyph surgery on an OFL font -> one clean outline")
    lt.add_argument("text")
    lt.add_argument("--font", required=True)
    lt.add_argument("--out", required=True)
    lt.add_argument("--op", action="append", help="join:i[:overlap] bar:i:j:y:th cut:i:y:deg:w terminal:i:top:deg "
                                                  "inktrap:depth kern:i:units shift:i:dx:dy scale:i:sx:sy alt:i:glyph")
    lt.add_argument("--axis", action="append", help="variable axis, e.g. wght=820")
    lt.add_argument("--track", type=float, default=0.0, help="tracking in font units")
    lt.add_argument("--compare")
    lt.set_defaults(fn=cmd_letter)

    t = sp.add_parser("texture", help="print-reality presentation render")
    t.add_argument("mark")
    t.add_argument("--out", required=True)
    t.add_argument("--paper", help="paper scan image (CC0)")
    t.add_argument("--fetch-paper", help="ambientCG asset id, e.g. Paper001 (via scripts/assets.py)")
    t.add_argument("--assets-dir", default="assets")
    t.add_argument("--ink", help="force one ink colour")
    t.add_argument("--spread", type=float, default=1.2, help="ink gain in px")
    t.add_argument("--misreg", type=float, default=2.5, help="max registration error per colour layer, px")
    t.add_argument("--size", type=int, default=1600)
    t.add_argument("--seed", type=int, default=5)
    t.set_defaults(fn=cmd_texture)

    s = sp.add_parser("sheet", help="16/32/64/512, light/dark, one colour, 3 contexts")
    s.add_argument("mark")
    s.add_argument("--out", required=True)
    s.add_argument("--ink", default="#111111")
    s.add_argument("--paper-color", default="#f4f4f0")
    s.set_defaults(fn=cmd_sheet)

    fo = sp.add_parser("folio", help="logofolio presentation: colourway tiles, construction, applications")
    fo.add_argument("marks", nargs="+", help="mark SVG(s); the first is the hero")
    fo.add_argument("--out", required=True)
    fo.add_argument("--brand", default="#d23a1e", help="brand colour for the hero and tiles")
    fo.add_argument("--ink", default="#111111")
    fo.add_argument("--wordmark", help="wordmark SVG (e.g. from `letter`) for the lockup tile")
    fo.add_argument("--name", help="brand name for labels (set in the UI font, not part of the mark)")
    fo.set_defaults(fn=cmd_folio)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
