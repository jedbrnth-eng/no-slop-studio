#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""video_prompt_check: read a video prompt before it costs credits.

  uv run scripts/video_prompt_check.py make/scene1.txt --refs 3 --seconds 15
  uv run scripts/video_prompt_check.py make/*.txt --refs 3 --limit 15000 --json qa/prompts.json

Why: a video run bills per second, and most bad takes were already wrong on paper: shot times that don't add up, a
reference nobody gave a job, no word on light or sound. This catches those for free.

FAIL  the prompt is longer than the provider accepts (--limit)
FAIL  shot times overlap, leave a gap, are missing on one shot, or don't end at the clip length; a beat overlaps or
      runs past its shot
FAIL  an attached reference is never mentioned, or the prompt calls a picture that isn't attached (--refs)
WARN  a reference has no limit on what to take from it; camera, light, sound or the last frame is left open;
      several shots with no word on the cuts; no short list of hard requirements; brand names; known trap words

It reads structure, not taste: a PASS says the brief is complete, not that the idea is good or the take will be.
Tags it understands: @Image1, @Image 1, <<<image_1>>>. In a .md file the longest ``` block is the prompt.
Exit 1 on FAIL, 2 on a usage error, else 0.
"""
import argparse
import json
import os
import re
import sys

LIMIT = 15000   # Seedance 2.6 prompt maxLength in the Lumina CLI schema, read 2027-01-01; other providers differ
EPS = 0.05      # seconds

NUM = r"(\d+(?:\.\d+)?)"
UNIT = r"(?:seconds?|secs?|s)\b"
RANGE = re.compile(NUM + r"\s*(?:" + UNIT + r")?\s*(?:-|–|—|to)\s*" + NUM + r"\s*" + UNIT, re.I)
# A heading is "SHOT 2" followed by punctuation, a time or nothing. "- Shot 2 holds wide" is a sentence about it.
SHOT = re.compile(r"^[\s=#*\[(]*shot\s+(\d+)\s*(?=$|[:.,(\[*=\u2014\u2013\-\]]|\d)(.*)$", re.I)
LENGTH = re.compile(r"(\b(?:at|in|after|from|by|until)\s+(?:(?:her|his|their|the)\s+)?)?\b" + NUM + r"([\s-]*)(seconds?|secs?|s)\b", re.I)
TAG = re.compile(r"@image\s*(\d+)|<<<\s*image_(\d+)\s*>>>", re.I)
UNTAGGED = re.compile(r"(?<![@\w])(?:image|picture|photo)\s*(\d+)\b", re.I)

LIMITS_REF = re.compile(r"nothing else|\bonly\b|\bignore\b|do not (?:take|copy)|don't (?:take|copy)|"
                        r"not (?:its|the) (?:framing|pose|backdrop|background|light)", re.I)
CAMERA = re.compile(r"\bhandheld|tripod|locked[- ]off|static camera|camera (?:is|stands|holds|stays|follows|moves)|"
                    r"\bdolly|\borbit|\bpush[- ]in|\bcrane|\bgimbal|\boperator\b|\bpan(?:s|ning)?\b", re.I)
LIGHT = re.compile(r"\blight\b|\bsun(?:light|lit)?\b|\bdaylight|\blit\b|\blamp", re.I)
SOUND = re.compile(r"\baudio\b|\bsounds?\b|\bsfx\b|\bno music\b|\bsilent\b|\bmusic\b", re.I)
ENDING = re.compile(r"(?:last|final) (?:frame|shot|beat|image)|ends? (?:on|with)|by the (?:end|last)|hold(?:s)? to the end", re.I)
CUTS = re.compile(r"\bcuts?\b|\bone (?:continuous|unbroken) (?:take|shot)|\bsequence of\b", re.I)
RULES = re.compile(r"hard requirements?|\blocks?\s*:|\bmust (?:not )?|non-negotiable|\bexactly (?:one|two|three|\d)", re.I)

BRANDS = re.compile(r"\b(gopro|canon|nikon|sony|arri|alexa|red monstro|iphone|leica|nike|adidas|disney|pixar|marvel|"
                    r"spider-?man|fortnite|minecraft|gta|coca-?cola|pepsi|red bull|ferrari|lamborghini)\b", re.I)
TRAPS = {
    "dust mote": "often renders as smoke; describe the light on the surface instead",
    "fisheye": "draws a round black vignette; write 'wide-angle, edge to edge'",
    "trippy": "gives generic warp lines; name the actual effect",
    "masterpiece": "a wish, not an instruction; delete it",
    "8k": "changes nothing in the scene; set the resolution in the tool",
    "award-winning": "a wish, not an instruction; delete it",
}
# The ban list runs from its label to the next blank line, labelled line, picture line or shot heading.
NEGATIVE = re.compile(r"(?im)^[^\w\n]*negatives?(?: prompt| list)?\b[ \t*]*(?:[:\u2014\u2013-].*|$)"
                      r"(?:\n(?!\s*$|[^\w\n]*[\w][\w '/-]{0,40}:|\s*@|[\s=#*\[(]*shot\s+\d).*)*")


def load(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if path.lower().endswith(".md"):
        blocks = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
        text = max(blocks, key=len) if blocks else text
    return text.strip()


def tags(text):
    return {int(a or b) for a, b in TAG.findall(text)}


def heading_range(rest):
    """The time range of a heading: near the number, or in brackets, or closing the line. Prose further on is not one."""
    near = RANGE.search(rest[:60])
    if near:
        return near
    for m in RANGE.finditer(rest):
        if rest[:m.start()].rstrip().endswith(("(", "[")) or not rest[m.end():].strip(" )]=*.:"):
            return m
    return None


def timeline(text):
    """[{n, start, end, beats}]; start is None for a shot heading with no time. Beats are lines that open with a range.
    With no shot headings at all, those lines are the timeline themselves."""
    shots, loose = [], []
    for line in text.splitlines():
        m = SHOT.match(line)
        if m:
            r = heading_range(m.group(2))
            shots.append({"n": int(m.group(1)), "start": float(r.group(1)) if r else None,
                          "end": float(r.group(2)) if r else None, "beats": []})
            continue
        r = RANGE.match(line.lstrip(" \t-*#([\u2022"))
        if r:
            (shots[-1]["beats"] if shots else loose).append((float(r.group(1)), float(r.group(2))))
    return shots or [{"n": i, "start": a, "end": b, "beats": []} for i, (a, b) in enumerate(loose, 1)]


def stated_lengths(text):
    """(clear, possible) clip lengths from the first lines. '1990s', 'in her 30s' and 'cut at 4 s' are not lengths."""
    head = RANGE.sub(" ", "\n".join(text.splitlines()[:3]))
    clear, possible = set(), set()
    for before, num, gap, unit in LENGTH.findall(head):
        v = float(num)
        if before or v > 600 or v <= 0:
            continue
        (clear if unit.lower() != "s" else possible).add(v)
    return clear, possible


def beat_faults(shot):
    """Beats may count from the clip's start or from the shot's own. Returns (level, message) or None."""
    length = shot["end"] - shot["start"]

    def fault(start, end):
        prev, gap = start, False
        for a, b in shot["beats"]:
            if b <= a:
                return "FAIL", f"a beat runs backwards ({a:g}-{b:g} s)"
            if a < prev - EPS:
                return "FAIL", f"the beat {a:g}-{b:g} s overlaps what comes before it"
            if b > end + EPS:
                return "FAIL", f"the beat {a:g}-{b:g} s runs past the end of the shot ({end:g} s)"
            gap |= a > prev + EPS
            prev = b
        return ("WARN", "the beats leave seconds undescribed") if gap or prev < end - EPS else None

    results = [fault(shot["start"], shot["end"]), fault(0.0, length)]
    return min(results, key=lambda r: 0 if r is None else 1 if r[0] == "WARN" else 2)


def check(text, refs=None, seconds=None, limit=LIMIT):
    """List of (level, rule, message)."""
    f = []
    body = NEGATIVE.sub("", text)   # a ban list must not satisfy, or trip, a rule about what the prompt asks for
    if not text.strip():
        return [("FAIL", "empty", "the prompt is empty")]
    if limit and len(text) > limit:
        f.append(("FAIL", "length", f"{len(text)} characters, the limit is {limit}: cut the repeats first"))

    shots = timeline(body)
    clear, possible = stated_lengths(text)
    if any(x["start"] is not None for x in shots):
        prev = 0.0
        for x in shots:
            n, a, b = x["n"], x["start"], x["end"]
            if a is None:
                f.append(("FAIL", "timing", f"shot {n} has no time range, the others do"))
                continue
            if b <= a:
                f.append(("FAIL", "timing", f"shot {n} runs backwards ({a:g}-{b:g} s)"))
            elif x["beats"] and beat_faults(x):
                level, msg = beat_faults(x)
                f.append((level, "beats", f"shot {n}: {msg}"))
            if abs(a - prev) > EPS:
                f.append(("FAIL", "timing", f"shot {n} starts at {a:g} s but the one before ends at {prev:g} s"))
            prev = b
        lengths = {seconds} if seconds is not None else clear | possible
        if lengths and not any(abs(prev - v) <= EPS for v in lengths):
            level = "FAIL" if seconds is not None or clear else "WARN"
            f.append((level, "timing", f"the shots end at {prev:g} s, the clip is {min(clear or lengths):g} s"))
    elif not RANGE.search(body):
        f.append(("WARN", "timing", "no timed beats: say what happens in which seconds"))
    else:
        f.append(("WARN", "timing", "times are mentioned but no shot or line opens with one, so they can't be checked"))
    if sum(1 for line in body.splitlines() if SHOT.match(line)) > 1 and not CUTS.search(body):
        f.append(("WARN", "cuts", "several shots, but nothing says they are joined by cuts: models merge them"))
    if seconds is None and not clear and not possible:
        f.append(("WARN", "length-unknown", "clip length not stated: pass --seconds or write it in the first line"))

    used = tags(body)
    loose = {int(n) for n in UNTAGGED.findall(body)} - used
    if refs is not None:
        loose &= set(range(1, refs + 1))
        for n in sorted(loose):
            f.append(("WARN", "tag", f"picture {n} is named without a tag (@Image{n}): some tools won't link it"))
    if refs is not None:
        for n in sorted(set(range(1, refs + 1)) - used - loose):
            f.append(("FAIL", "refs", f"picture {n} is attached but the prompt never gives it a job"))
        for n in sorted(u for u in used if u > refs or u < 1):
            f.append(("FAIL", "refs", f"the prompt calls picture {n}, but only {refs} attached"))
    paragraphs = re.split(r"\n+", body)
    for n in sorted(used):
        mine = [p for p in paragraphs if n in tags(p)]
        if not any(LIMITS_REF.search(p) for p in mine):
            f.append(("WARN", "ref-role", f"picture {n}: say what to take from it and that nothing else is taken"))

    for rx, rule, msg in (
            (CAMERA, "camera", "the camera is left open: who holds it, from where, does it move"),
            (LIGHT, "light", "no light source named"),
            (SOUND, "sound", "sound is left open: list the real sounds, or say no music"),
            (ENDING, "ending", "the last frame is not described, so the next cut has nothing to match"),
            (RULES, "hard-rules", "no hard requirements: put the 3-5 likeliest failures first, as testable lines")):
        if not rx.search(body):
            f.append(("WARN", rule, msg))

    brands = sorted({m.group(1).lower() for m in BRANDS.finditer(body)})
    if brands:
        f.append(("WARN", "brands", "brand or character names can be refused or drawn as logos: " + ", ".join(brands)))
    low = body.lower()
    for word, why in TRAPS.items():
        if word in low:
            f.append(("WARN", "trap-word", f"'{word}': {why}"))
    return f


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--refs", type=int, help="how many reference pictures are attached")
    ap.add_argument("--seconds", type=float, help="clip length set in the tool")
    ap.add_argument("--limit", type=int, default=LIMIT, help="provider's prompt limit in characters, 0 = none")
    ap.add_argument("--json", help="write the findings here")
    a = ap.parse_args(argv)
    if (a.refs is not None and a.refs < 0) or (a.seconds is not None and a.seconds <= 0) or a.limit < 0:
        ap.error("--refs and --limit can't be negative, --seconds must be above 0")
    report, failed = {}, False
    for path in a.files:
        try:
            text = load(path)
        except (OSError, UnicodeDecodeError) as e:
            print(f"video_prompt_check: can't read {path}: {e}", file=sys.stderr)
            return 2
        found = check(text, a.refs, a.seconds, a.limit)
        status = "FAIL" if any(x[0] == "FAIL" for x in found) else "WARN" if found else "PASS"
        failed |= status == "FAIL"
        report[path] = {"status": status, "chars": len(text),
                        "findings": [{"level": l, "rule": r, "message": m} for l, r, m in found]}
        print(f"{status}  {path}  ({len(text)} characters, {sum(x['start'] is not None for x in timeline(text))} timed parts)")
        for level, rule, msg in found:
            print(f"  {level}  {rule}: {msg}")
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
