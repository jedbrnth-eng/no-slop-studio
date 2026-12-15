#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""abtest: a fair blind A/B of two arms (e.g. plain agent vs this skill) on the same briefs.

  uv run scripts/abtest.py pair   ARM_A ARM_B --out ab/          blind pairs in BOTH left/right orders + key.json
  uv run scripts/abtest.py judge  ab/ --judge "gemini=Gemini 4 Neon (High)" [--judge "gpt=..."] [--maker-crit claude]
                                  [--cmd TEMPLATE] [--dry-run]    one judge call per pair, per order, per judge
  uv run scripts/abtest.py report ab/ [--owner 2_logo=A_plain]    aggregate per arm, flag disagreement, results sheet
  uv run scripts/abtest.py run    ARM_A ARM_B --out ab/ --judge ... all three

Arms are folders with matching brief subfolders, each holding final.png (e.g. A_plain/2_logo/final.png and
B_skill/2_logo/final.png). Brief text comes from --briefs briefs.json ({"2_logo": "logo and banner for ..."}), else
<arm>/<brief>/brief.txt, else the folder name.

Judging: each pair is copied alone (X.png, Y.png) into a scratch folder, so the judge never sees the key or the arm
names, and runs in both orders (skill-left and skill-right). The judge command is a template; placeholders
{prompt} {model} {dir} {timeout} are filled per call (each stays one argument). Default:
  agy -p {prompt} --model {model} --sandbox --dangerously-skip-permissions --output-format text --print-timeout {timeout}s
Any CLI that prints the reply on stdout works. The judge must answer lines like
  X: concept 4, hierarchy 3, type 4, colour 3, craft 4, originality 4, fit 4, scroll-stop 3, human 4
  Y: ...
  WINNER: X
--dry-run writes the exact command and a placeholder reply per call and runs nothing (no network, no spend).

Why: tonight's A/B taught three things. A judge from the family that steered the making rewards its own steering
(it scored a polished plain landing page "human 1/5"); one left/right order hides position bias; the owner's eye
outranks any model. So: pairs in both orders, 2 judges from different families before claiming a result, every
order/judge split flagged, and the owner verdict printed beside the model scores. Cost: 4x the judge calls of a
single-order, single-judge run (minutes, no paid credits on a subscription CLI).

Ported from a bash/py one-off; pure Python on purpose (macOS bash 3 has no `declare -A` and no `timeout`).
"""
import argparse
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

LINES = ["concept", "hierarchy", "type", "colour", "craft", "originality", "fit", "scroll-stop", "human"]
DEFAULT_CMD = ("agy -p {prompt} --model {model} --sandbox --dangerously-skip-permissions --output-format text "
               "--print-timeout {timeout}s")
PROMPT = (
    "You are a blunt senior art director judging two design entries, X.png and Y.png, in this folder, for the same "
    "brief: {brief} Open and look at both images carefully at full size and small. You do not know who made them. "
    "Judge finish as hard as idea: type quality, spacing and grid, alignment, empty dead areas, whether a mark reads "
    "at a glance, whether a UI looks like a real shipped product. Score EACH 1-5 on: " + ", ".join(LINES) +
    " (human: 5 = clearly a talented human designer, 1 = obvious generic AI output). Then WINNER: X or Y, "
    "CONFIDENCE: low/medium/high, and two sentences why. Output exactly:\n"
    "X: concept N, hierarchy N, type N, colour N, craft N, originality N, fit N, scroll-stop N, human N\n"
    "Y: concept N, hierarchy N, type N, colour N, craft N, originality N, fit N, scroll-stop N, human N\n"
    "WINNER: X|Y\nCONFIDENCE: ...\nWHY: ...")


# ---------- pairing ----------

def briefs_in(arm_a, arm_b):
    """Brief folders present in both arms with a final.png; sorted."""
    def have(arm):
        return {d for d in os.listdir(arm) if os.path.isfile(os.path.join(arm, d, "final.png"))}
    return sorted(have(arm_a) & have(arm_b))


def brief_text(name, arms, mapping):
    if name in mapping:
        return mapping[name]
    for arm in arms:
        p = os.path.join(arm, name, "brief.txt")
        if os.path.isfile(p):
            return open(p, encoding="utf-8").read().strip()
    return name.replace("_", " ")


def _pair_sheet(left, right, dest, h=900):
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in (left, right)]
    ims = [im.resize((max(1, int(im.width * h / im.height)), h)) for im in ims]
    sheet = Image.new("RGB", (sum(i.width for i in ims) + 60, h + 40), (24, 24, 24))
    x = 20
    for im in ims:
        sheet.paste(im, (x, 20))
        x += im.width + 20
    sheet.save(dest, quality=88)


def make_pairs(arm_a, arm_b, out, seed=None, briefs_map=None, sheets=True):
    """Write out/pairs/<brief>/o1|o2/{X,Y}.png and out/key.json. o2 is o1 swapped, so every pair runs both orders."""
    briefs = briefs_in(arm_a, arm_b)
    if not briefs:
        raise SystemExit(f"abtest: no brief folders with final.png in both {arm_a} and {arm_b}")
    labels = (os.path.basename(os.path.normpath(arm_a)), os.path.basename(os.path.normpath(arm_b)))
    if labels[0] == labels[1]:
        labels = (labels[0] + "_A", labels[1] + "_B")
    rng = random.Random(seed)
    key = {"arms": {labels[0]: os.path.abspath(arm_a), labels[1]: os.path.abspath(arm_b)}, "seed": seed,
           "briefs": {}}
    for b in briefs:
        src = {labels[0]: os.path.join(arm_a, b, "final.png"), labels[1]: os.path.join(arm_b, b, "final.png")}
        first = labels[0] if rng.random() < 0.5 else labels[1]
        second = labels[1] if first == labels[0] else labels[0]
        orders = {"o1": {"X": first, "Y": second}, "o2": {"X": second, "Y": first}}
        for o, m in orders.items():
            d = os.path.join(out, "pairs", b, o)
            os.makedirs(d, exist_ok=True)
            for lab in "XY":
                shutil.copyfile(src[m[lab]], os.path.join(d, f"{lab}.png"))
            if sheets:
                _pair_sheet(os.path.join(d, "X.png"), os.path.join(d, "Y.png"), os.path.join(d, "pair.jpg"))
        key["briefs"][b] = {"text": brief_text(b, (arm_a, arm_b), briefs_map or {}), "orders": orders}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "key.json"), "w") as f:
        json.dump(key, f, indent=1)
    return key


# ---------- judging ----------

def parse_judge(spec):
    """'gemini=Gemini 4 Neon (High)' -> ('gemini', 'Gemini 4 Neon (High)'); 'gemini' -> ('gemini', '')."""
    name, _, model = spec.partition("=")
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip()) or "judge"
    return name, model.strip()


def build_cmd(template, prompt, model, workdir, timeout):
    """shlex-split the template first, then fill placeholders per token, so the prompt stays one argument."""
    vals = {"prompt": prompt, "model": model, "dir": workdir, "timeout": str(timeout)}
    toks = shlex.split(template)
    if not model:  # no model given: drop "--model {model}" and let the CLI use its default
        toks = [t for i, t in enumerate(toks) if not (t == "--model" and i + 1 < len(toks) and toks[i + 1] == "{model}")
                and not (t == "{model}" and i > 0 and toks[i - 1] == "--model")]
    cmd = [re.sub(r"\{(prompt|model|dir|timeout)\}", lambda m: vals[m.group(1)], t) for t in toks]
    if cmd and cmd[0] == "agy" and not shutil.which("agy"):
        alt = os.path.expanduser("~/.local/bin/agy")
        if os.path.exists(alt):
            cmd[0] = alt
    return cmd


def judge_all(out, judges, template=DEFAULT_CMD, dry_run=False, timeout=600, maker_crit=None, only=None):
    """Run every judge on every pair in both orders. Replies land in out/judgements/<judge>/<brief>_<order>.md."""
    key = json.load(open(os.path.join(out, "key.json")))
    meta_p = os.path.join(out, "judges.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    for spec in judges:
        name, model = parse_judge(spec)
        indep = not (maker_crit and maker_crit.lower() in (name.lower() + " " + model.lower()))
        meta[name] = {"model": model or "(cli default)", "cmd": template, "independent_of_maker_crit": indep,
                      "maker_crit": maker_crit}
        if not indep:
            print(f"abtest: WARN judge {name!r} ({model}) is the family used for crit during making "
                  f"({maker_crit}); it rewards work it steered. Add a judge from another family.", file=sys.stderr)
        jd = os.path.join(out, "judgements", name)
        os.makedirs(jd, exist_ok=True)
        for b, info in key["briefs"].items():
            if only and b not in only:
                continue
            for o in ("o1", "o2"):
                dest = os.path.join(jd, f"{b}_{o}.md")
                src = os.path.join(out, "pairs", b, o)
                work = tempfile.mkdtemp(prefix=f"abtest_{b}_{o}_")
                try:
                    for lab in "XY":
                        shutil.copyfile(os.path.join(src, f"{lab}.png"), os.path.join(work, f"{lab}.png"))
                    prompt = PROMPT.format(brief=info["text"])
                    cmd = build_cmd(template, prompt, model, work, timeout)
                    if dry_run:
                        with open(dest, "w") as f:
                            f.write("DRY-RUN (nothing was run, no scores)\nCMD: " + shlex.join(cmd) + "\n")
                        print(f"[dry-run] {name} {b} {o}: {shlex.join(cmd)[:160]}")
                        continue
                    try:
                        r = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                           timeout=timeout + 60, start_new_session=True)
                        text = (r.stdout or "") + ("" if r.returncode == 0 else f"\n[exit {r.returncode}] "
                                                   + (r.stderr or "")[-800:])
                    except subprocess.TimeoutExpired:
                        text = f"[timeout after {timeout + 60}s]"
                    except FileNotFoundError as e:
                        text = f"[judge command not found: {e}]"
                    with open(dest, "w") as f:
                        f.write(text)
                    p = parse_reply(text)
                    print(f"== {name} {b} {o}: winner {p['winner'] or '?'}"
                          + ("" if p["X"] and p["Y"] else "  (unparsed reply)"))
                finally:
                    shutil.rmtree(work, ignore_errors=True)
    with open(meta_p, "w") as f:
        json.dump(meta, f, indent=1)
    return meta


# ---------- parsing and aggregation ----------

def parse_reply(text):
    """{'X': {line: n}, 'Y': {...}, 'winner': 'X'|'Y'|None}; tolerant of markdown bold and odd spacing."""
    out = {"X": {}, "Y": {}, "winner": None}
    for lab in "XY":
        m = re.search(rf"^[\s*>#-]*\**{lab}\**\s*:\s*(.*concept.*)$", text, re.M | re.I)
        if m:
            out[lab] = {k.lower(): int(v) for k, v in re.findall(r"([A-Za-z][A-Za-z-]*)\s*[:=]?\s*([1-5])\b",
                                                                 m.group(1))}
    w = re.search(r"WINNER\**\s*:\s*\**\s*([XY])\b", text, re.I)
    if w:
        out["winner"] = w.group(1).upper()
    elif out["X"] and out["Y"]:
        ax, ay = _mean(out["X"].values()), _mean(out["Y"].values())
        out["winner"] = "X" if ax > ay else "Y" if ay > ax else None
    return out


def _mean(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 2) if xs else None


def aggregate(out, owner=None):
    key = json.load(open(os.path.join(out, "key.json")))
    meta_p = os.path.join(out, "judges.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    arms = list(key["arms"])
    jroot = os.path.join(out, "judgements")
    judges = sorted(d for d in os.listdir(jroot) if os.path.isdir(os.path.join(jroot, d))) \
        if os.path.isdir(jroot) else []
    res = {"arms": arms, "judges": {j: meta.get(j, {}) for j in judges}, "briefs": {}, "flags": [],
           "owner": owner or {}}
    totals = {a: {"wins": 0, "calls": 0, "avg": [], "human": []} for a in arms}
    for b, info in key["briefs"].items():
        row = {a: {"wins": 0, "avg": [], "human": [], "lines": {}} for a in arms}
        winners = {}  # judge -> {order: arm}
        missing = 0
        for j in judges:
            for o in ("o1", "o2"):
                p = os.path.join(jroot, j, f"{b}_{o}.md")
                if not os.path.exists(p):
                    missing += 1
                    continue
                r = parse_reply(open(p, encoding="utf-8", errors="replace").read())
                if not (r["X"] and r["Y"]):
                    missing += 1
                    continue
                for lab in "XY":
                    arm = info["orders"][o][lab]
                    row[arm]["avg"].append(_mean(r[lab].values()))
                    if "human" in r[lab]:
                        row[arm]["human"].append(r[lab]["human"])
                    for k, v in r[lab].items():
                        row[arm]["lines"].setdefault(k, []).append(v)
                if r["winner"]:
                    arm = info["orders"][o][r["winner"]]
                    row[arm]["wins"] += 1
                    winners.setdefault(j, {})[o] = arm
        flags = []
        for j, w in winners.items():
            if len(w) == 2 and w["o1"] != w["o2"]:
                flags.append(f"order-flip: {j} picked the same side both times (position bias), not the same arm")
        picks = {j: w["o1"] for j, w in winners.items() if len(w) == 2 and w["o1"] == w["o2"]}
        if len(set(picks.values())) > 1:
            flags.append("judge-split: " + ", ".join(f"{j}->{a}" for j, a in sorted(picks.items())))
        if missing:
            flags.append(f"missing: {missing} judgement(s) absent or unparsed")
        if owner and b in owner:
            model_pick = max(arms, key=lambda a: row[a]["wins"])
            if row[arms[0]]["wins"] != row[arms[1]]["wins"] and owner[b] != model_pick:
                flags.append(f"owner-overrules: owner picked {owner[b]}, models picked {model_pick}")
        brief_res = {"text": info["text"], "flags": flags, "owner": (owner or {}).get(b)}
        for a in arms:
            brief_res[a] = {"wins": row[a]["wins"], "avg": _mean(row[a]["avg"]), "human": _mean(row[a]["human"]),
                            "lines": {k: _mean(v) for k, v in row[a]["lines"].items()}, "n": len(row[a]["avg"])}
            totals[a]["wins"] += row[a]["wins"]
            totals[a]["calls"] += len(row[a]["avg"])
            totals[a]["avg"] += row[a]["avg"]
            totals[a]["human"] += row[a]["human"]
        res["briefs"][b] = brief_res
        res["flags"] += [f"{b}: {f}" for f in flags]
    res["totals"] = {a: {"wins": t["wins"], "judgements": t["calls"], "avg": _mean(t["avg"]),
                         "human": _mean(t["human"])} for a, t in totals.items()}
    if len(judges) < 2:
        res["flags"].append("single judge: get a second judge from a different model family before claiming a result")
    if any(not m.get("independent_of_maker_crit", True) for m in res["judges"].values()):
        res["flags"].append("a judge shares the family used for crit during making: its scores lean to the work "
                            "it steered")
    if not owner:
        res["flags"].append("no owner verdict recorded: models are advisory, the owner's eye decides")
    return res


# ---------- report ----------

def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def render_sheet(out, res, dest=None, h=520):
    from PIL import Image, ImageDraw
    key = json.load(open(os.path.join(out, "key.json")))
    arms = res["arms"]
    f, fs = _font(26), _font(20)
    rows = []
    for b, r in res["briefs"].items():
        ims = [Image.open(os.path.join(key["arms"][a], b, "final.png")).convert("RGB") for a in arms]
        ims = [im.resize((max(1, int(im.width * h / im.height)), h)) for im in ims]
        extra = 30 * max(1, len(r["flags"]))
        W = ims[0].width + ims[1].width + 60
        row = Image.new("RGB", (W, h + 150 + extra), (18, 18, 18))
        d = ImageDraw.Draw(row)
        x = 20
        for a, im in zip(arms, ims):
            row.paste(im, (x, 110))
            crown = "  << owner pick" if r.get("owner") == a else ""
            d.text((x, 14), f"{b} · {a}{crown}", fill=(255, 214, 90) if crown else (230, 230, 230), font=f)
            d.text((x, 52), f"avg {r[a]['avg']}/5 · human {r[a]['human']}/5 · wins {r[a]['wins']}/{r[a]['n']}",
                   fill=(200, 200, 200), font=fs)
            x += im.width + 20
        y = h + 125
        for fl in r["flags"] or ["no per-brief flags (see global flags above)"]:
            d.text((20, y), fl, fill=(255, 140, 120) if r["flags"] else (140, 200, 140), font=fs)
            y += 30
        rows.append(row)
    jline = "Judges: " + "; ".join(f"{j} ({m.get('model') or 'model not recorded'})" for j, m in res["judges"].items()) \
        if res["judges"] else "Judges: none yet"
    head = ["Blind A/B, both left/right orders. " + jline,
            "Totals: " + " | ".join(f"{a} avg {t['avg']} human {t['human']} wins {t['wins']}/{t['judgements']}"
                                     for a, t in res["totals"].items()),
            "Owner verdict outranks model scores: " + (", ".join(f"{k}->{v}" for k, v in res["owner"].items())
                                                       or "not recorded")]
    W = max([r.width for r in rows] + [1400])
    H = sum(r.height for r in rows) + 40 * len(head) + 40
    s = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(s)
    for i, line in enumerate(head):
        d.text((20, 16 + 40 * i), line, fill=(235, 235, 235), font=fs)
    y = 40 * len(head) + 30
    for r in rows:
        s.paste(r, (0, y))
        y += r.height
    dest = dest or os.path.join(out, "results.jpg")
    s.save(dest, quality=86)
    return dest


def write_report(out, res):
    with open(os.path.join(out, "results.json"), "w") as f:
        json.dump(res, f, indent=1)
    md = ["# A/B results", "", "Judges: " + (", ".join(f"{j} = {m.get('model') or 'model not recorded'}" for j, m in res["judges"].items())
                                             or "none"), ""]
    md.append("| brief | " + " | ".join(f"{a} avg · human · wins" for a in res["arms"]) + " | owner | flags |")
    md.append("|---" * (len(res["arms"]) + 3) + "|")
    for b, r in res["briefs"].items():
        cells = [f"{r[a]['avg']} · {r[a]['human']} · {r[a]['wins']}/{r[a]['n']}" for a in res["arms"]]
        md.append(f"| {b} | " + " | ".join(cells) + f" | {r.get('owner') or '-'} | {'; '.join(r['flags']) or '-'} |")
    md += ["", "Report the losses too. Global flags:"] + [f"- {f}" for f in res["flags"]]
    with open(os.path.join(out, "results.md"), "w") as f:
        f.write("\n".join(md) + "\n")


def parse_owner(items):
    out = {}
    for it in items or []:
        b, _, arm = it.partition("=")
        if b and arm:
            out[b.strip()] = arm.strip()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="abtest.py", description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def pair_args(p):
        p.add_argument("arm_a")
        p.add_argument("arm_b")
        p.add_argument("--out", required=True)
        p.add_argument("--seed", type=int, help="seed for the first order (o2 is always its swap)")
        p.add_argument("--briefs", help="JSON file {brief_folder: brief text}")
        p.add_argument("--no-sheets", action="store_true", help="skip the pair.jpg previews")

    def judge_args(p):
        p.add_argument("--judge", action="append", default=[],
                       help="LABEL=MODEL, repeatable; LABEL should name the model family (gemini, gpt, claude)")
        p.add_argument("--cmd", dest="judge_cmd", default=DEFAULT_CMD, help="judge command template ({prompt} {model} {dir} {timeout})")
        p.add_argument("--maker-crit", help="model family used for crit while making; a judge matching it is flagged")
        p.add_argument("--timeout", type=int, default=600)
        p.add_argument("--dry-run", action="store_true", help="write the commands, run nothing")
        p.add_argument("--only", action="append", help="brief folder(s) to judge")

    def report_args(p):
        p.add_argument("--owner", action="append", default=[], help="BRIEF=ARM, the owner's own pick; repeatable")

    p = sub.add_parser("pair")
    pair_args(p)
    p = sub.add_parser("judge")
    p.add_argument("out")
    judge_args(p)
    p = sub.add_parser("report")
    p.add_argument("out")
    report_args(p)
    p = sub.add_parser("run")
    pair_args(p)
    judge_args(p)
    report_args(p)
    a = ap.parse_args(argv)

    if a.cmd in ("pair", "run"):
        bm = json.load(open(a.briefs)) if a.briefs else {}
        key = make_pairs(a.arm_a, a.arm_b, a.out, seed=a.seed, briefs_map=bm, sheets=not a.no_sheets)
        print(f"abtest: {len(key['briefs'])} brief(s) paired in 2 orders -> {os.path.join(a.out, 'pairs')} "
              f"(key: {os.path.join(a.out, 'key.json')}; never show it to a judge)")
    if a.cmd in ("judge", "run"):
        if not a.judge:
            print("abtest judge: give --judge LABEL=MODEL (two from different families to claim a result)",
                  file=sys.stderr)
            return 2
        judge_all(a.out, a.judge, a.judge_cmd,
                  dry_run=a.dry_run, timeout=a.timeout, maker_crit=a.maker_crit, only=a.only)
    if a.cmd in ("report", "run"):
        res = aggregate(a.out, parse_owner(a.owner))
        write_report(a.out, res)
        sheet = render_sheet(a.out, res)
        for arm, t in res["totals"].items():
            print(f"  {arm}: avg {t['avg']} human {t['human']} wins {t['wins']}/{t['judgements']}")
        for fl in res["flags"]:
            print(f"  FLAG {fl}")
        print(f"abtest: results -> {os.path.join(a.out, 'results.json')}, results.md, {sheet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
