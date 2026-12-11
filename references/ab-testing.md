# Does it actually work? Running a fair A/B

How to test whether this skill (or any change to it) beats a plain agent. Claims about the skill need this, not a
self-crit.

## Why

The first A/B had a skill-arm sweep on model scores, and the owner disagreed on two of four briefs (finish lost to
a clean plain answer; `finish-pass.md`). The judge was the model family the skill workers used for crit while
making, so it rewarded work it had steered: it gave a polished plain landing page "human 1/5". An unfair test
flatters the skill and teaches nothing. **Cost** of doing it fairly: 2 judges x 2 orders = 4x the judge calls,
plus the owner's time to look; no paid credits on a subscription CLI.

## Setup

1. **Same everything except the skill.** Same model, same tools and keys, same machine, same time budget, the same
   brief text word for word. One arm loads the skill; the other does not.
2. **The plain arm is told to do its best.** "Make the best design you can" with the same brief. A strawman arm
   ("quick draft") proves nothing.
3. **Briefs cover the range** (at least: poster, logo + banner, UI hero, social post), each a real-sounding one-liner
   with a named brand, place and audience.
4. **Each arm writes `<arm>/<brief>/final.png`** (plus its sources). Optional `brief.txt` per brief.

## Judging

5. **Blind.** `uv run scripts/abtest.py pair A_plain/ B_skill/ --out ab/` copies each pair as `X.png` / `Y.png`; the
   key stays in `ab/key.json`, never in the judge's folder.
6. **Both orders.** Every pair is judged skill-left and skill-right. A judge that picks the same side both times
   has position bias on that brief; the tool flags it as `order-flip`.
7. **Independent judges.** Not the model used for crit while making, ideally not its family. Two judges from
   different families before claiming any result (`--judge gemini=... --judge gpt=...`, `--maker-crit <family>` to
   flag a conflict). Record which model judged. Splits between judges are flagged `judge-split`.
8. **The judge prompt weighs finish as hard as idea** (type, grid, dead space, mark legibility, shipped-product
   look). `abtest.py` does this by default.
9. **The owner's verdict.** Show the owner the pairs blind and record their pick per brief (`--owner brief=arm`).
   It outranks the models and is printed beside them on the sheet; when they differ, the owner is right about
   taste and the models are a signal about what to inspect.

```
uv run scripts/abtest.py run A_plain/ B_skill/ --out ab/ \
  --judge "gemini=<model>" --judge "gpt=<model>" --maker-crit claude --owner 2_logo=A_plain
uv run scripts/abtest.py judge ab/ --judge "x=y" --dry-run     # see the exact commands, run nothing
```

## Reporting

- Report per brief, not only the total. Report the losses and the briefs where the owner overruled the models.
- Name the judges and models, the number of judgements, and every flag (order-flip, judge-split, missing replies).
- A result with one judge, one order, or a judge from the making family is "indicative", not "the skill wins".
- Turn each loss into a rule with its why and cost (the finish pass came from this), then rerun on fresh briefs.
