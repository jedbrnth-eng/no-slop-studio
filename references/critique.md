# Critique: the bar

Score each line from 1 to 5, only on images, frames or screenshots you actually viewed. The work ships when every
line scores 4 or more **on the last round**, and on M and L jobs that last round includes an external reviewer (see
"The external crit"). A 1 on any line means rethink the direction, not polish it. Name the weakest line and fix it
first. Critique like a strict creative director: specific, and with no praise padding.

## Why self-scores can't be the gate

A model grading its own work agrees with itself. This is measured, not a hunch:
- LLM judges recognise their own outputs and score them higher than human raters do for work of equal quality, and
  the bias grows with how well the model recognises itself (Panickssery, Bowman and Feng, NeurIPS 2024).
- In rubric-based grading, a judge was more than 50% more likely to mark a *failed* criterion as satisfied when the
  output was its own or its model family's, even on objective criteria (arXiv 2604.06996, 2026).
- In our own SAMCHAN showcase, the maker scored a poster round at 4s; a cross-family reviewer scored the same file
  2 on seven lines ("polite, bloodless", "mechanically impossible pinto") and was right on five points. Earlier, the
  maker scored colour 5 on a palette the owner rejected on sight as "a bit Claude like"
  (`docs/showcase/samchan/CRIT.md`, rounds 2, 3, 5 and 5b).

So: score yourself honestly with the anchors below, and treat your own 4 as a hypothesis the external crit tests.

## Order of a crit

1. **Specificity verdict first, before any scoring** (impeccable): could this piece belong to a different brand or
   category unchanged? One line. If yes, concept and originality cannot score above 2.
2. **Slop count** (`anti-slop.md`, "Diagnose, then treat"): list the tells with where they are.
3. **Score the lines** against the anchors.
4. **Weakest line and the fix**, in the register the problem needs (re-layout, recolour or remove).
5. **Beat-the-ref**: better than which real ref at what; still worse at what.

## The lines, with anchors

Each line has what a 2, a 4 and a 5 look like. A 3 is "between": something specific holds it back from 4. A 1 is
broken or missing. A 4 means a working designer would ship it unchanged; a 5 means they would save it to their own
board. Most competent work is 3. Give a 5 only when you can name the thing that would make a designer save it.

1. **Concept:** a one-sentence idea you can see in the work.
   - 2: describes a style or layout ("bold editorial poster"); passes the swap test for a competitor.
   - 4: the idea line from `art-direction.md` is visible in one named element; fails the swap test.
   - 5: the idea is the first thing a stranger would describe, and it holds a tension ("A but B").
2. **Hierarchy:** the eye lands where it should within 1 second; one primary action; it reads at the size people
   see it.
   - 2: three or more elements of similar weight; the squint test shows a parking lot; the headline or captions
     can't be read when the file is shown 880 or 440 px wide.
   - 4: one dominant element, a clear second and third read; one primary action; headline, secondary line and
     captions all readable at 880 and 440 wide (`presentation.md` §3 minimums).
   - 5: the reading order is designed into the composition (scale jump, crop, direction) and works at thumbnail size.
3. **Type:** deliberate face(s), a real scale, measure and leading, real kerning, set in a real layout engine.
   - 2: default or saturated face as the voice with no reason (Inter, Poppins, Kanit Black by reflex); one weight;
     clipped or crowded marks; tracking errors visible at size.
   - 4: faces chosen for the voice, ratio stated, sizes matched by x-height, nothing clipped, script rules met.
   - 5: type is part of the image (it does the idea's work), with one considered detail (optical size, hanging
     punctuation, a custom kern) visible at the display size.
4. **Colour:** a base pair + one accent with a job, from refs or live tokens; contrast passes.
   - 2: violet ramp, house default, or a palette no Steal ref explains. (Cap colour and originality at 2 here.)
   - 4: every token cites a ref or live source; accent rare and doing its job; contrast table passes.
   - 5: the palette is recognisably the subject's world with names removed (name-removed test passes on colour alone).
5. **Space and composition:** a named grid, breathing room, concentric radii, nothing clipped at any target size.
   - 2: everything centred by default; uniform gaps; something clipped at a target size.
   - 4: a grid you can name, asymmetry with a reason, rhythm varies with the weight of each break.
   - 5: the crop and the empty space carry meaning (something leaves the frame on purpose).
6. **Craft details:** discipline-specific (below): shadows, states, alpha edges, bevels, captions, no artefacts at
   100% crop.
   - 2: a visible artefact at 100% (fake lettering, halo, waxy face, sharp CG edge, caption over a face).
   - 4: the discipline's pro tells in `anti-slop.md` are all present; nothing breaks at 100%.
   - 5: a detail nobody asked for that a specialist would notice (ink traps, an edge highlight, a hit on the
     landing frame).
7. **Originality:** the beat-the-ref line names what is better than the best *real* reference.
   - 2: you could swap in the best ref and lose nothing; or it's a known calibration look; or a logo/brand first
     round showed variants of one idea instead of range.
   - 4: better than the best ref on one named line, and the mirror test passes; on a brand or logo first round,
     8-12 distinct style worlds were shown on one card template before refining (`presentation.md` §1).
   - 5: better than the best ref on a line that matters to the idea, and still clearly this brand.
8. **Fit:** the brand book, the taste log, the owner's culture, the native reader's notes.
   - 2: off-brand tokens, a retired look, or copy a native reader would flag.
   - 4: live tokens used right; native-reader log present for every non-Latin string.
   - 5: it extends the brand in a way the owner would adopt as a rule.
9. **Scroll-stop:** would a working designer stop and save it? Say why in one line.
   - 2: you can't name why anyone would stop.
   - 4: one named reason a designer would stop.
   - 5: the reason is specific to this piece and would survive in a group chat.
10. **Reach** (anything posted to social): frame 0 or the cover wins within 3 s on a phone; a named send trigger.
    - 2: frame 0 is a logo, a black frame or a slide; no send trigger.
    - 4: frame 0 is the strongest moving picture, the hook reads in under 1 s, the send trigger has a timestamp.
    - 5: the hook question is one a cold viewer would actually ask, the payoff answers it, and the loop seam passes.
    No rage-bait or fake claims at any score.
11. **Benchmark:** the work set beside the researched best in `RESEARCH.md` ("Best work"), at the same size.
    - 2: no `RESEARCH.md`, or the best work listed is page-one inspo rather than renowned work; or beside the best
      it reads as the category median.
    - 4: it holds up beside the 2-3 strongest listed works on the lines that matter to the brief, and at least one
      "Insights" line is visibly used (name it).
    - 5: a juror who knows the listed winners would put it in the same room, and it does one thing none of them do.
    Score against what the best really did, not against your memory of them: reopen the links first. Why: without
    a named benchmark every score drifts toward "good for AI" (`niche-research.md`).

### Discipline checks for the craft line

- **UI:** every state seen; 360/390/768/1440; contrast in both modes; keyboard path (`ui-craft.md` §14).
- **Brand:** 16 px, one colour, reversed, busy photo, physical use (`brand-craft.md` §5).
- **Poster and packaging:** three reading distances; the phone-size thumbnail test; bleed and safe zones.
- **Banners, slides, landing pages:** downscale to 880 and 440 wide and read every line; headline >= 64 px,
  secondary >= 26 px, captions >= 18 px on a 1280-wide canvas (`presentation.md` §3).
- **Motion:** a 1 fps sheet for rhythm, 8 fps for any AI clip, frame 0 at full size, loop seam tile, LUFS.
- **3D:** clay render (form), then lit render (material and light), then a 100% crop of every face, hand, label and
  bevel. Plastic CG, floating objects with no contact shadow, sharp edges and default grey studio light score 2.
- **Generated imagery:** 100% crop of hands, text areas, jewellery and eyes; shadows agree with the light.
- **Multi-language:** native-reader log present; Thai headroom and clipping checked (`localisation.md`).

## The external crit (mandatory on M and L, and on anything public)

A different reviewer scores the same files cold. On M and L jobs at least one round in `CRIT.md` must be external,
and the shipping decision follows the external scores, not the maker's.

**Who.** In order of preference: a model from a different family than the maker (a Gemini model reviewing Claude
work, or the reverse); the owner; a fresh subagent of the same family with no access to the making conversation (it
catches less, so say so). Never the context that made the work.

**What they get.** The brief's one-line ask and audience, the rendered files (or a contact sheet), the best two real
refs, and this file's anchors. Not your idea sheet, your scores or your rationale: they anchor the reviewer the same
way detector output anchors a design review (impeccable runs its two assessments isolated for this reason). Ask for
blunt scores and the three worst problems with locations.

**Prompt shape** (adapt the role to the job's market):
```
You are a strict senior art director in <market> reviewing work for <audience>. You did not make it.
Brief: <one line>. Refs it must beat: <2 files>. Files: <list>.
Score 1-5 on: concept, hierarchy, type, colour, space, craft, originality, fit, scroll-stop, reach (n/a if not social),
benchmark (against the refs it must beat),
using these anchors: <paste the anchors>. A 4 means you would ship it unchanged.
Then: the three worst problems, each with where it is and the fix. Then: would a native <language> reader
flag anything? No praise.
```

**How to log it.** Append a round headed `## Round N · external, <reviewer family/model> · its scores, not ours`
with its Scores line and a Beat-the-ref line, then a `Fix (taken)` and `Not taken (why)` list. `studio.py status`
reads the last round's Scores line, so the external round counts toward the gate like any other.

**Ship rule.**
- If the external round has every line at 4+, it can be the last round.
- If it scores any line under 4, fix, then either get a second external round, or ship only after a maker round in
  which no line is scored more than 1 point above the external score for that line, every external problem is
  listed as fixed or as "not taken" with a reason, and the presentation says the final round wasn't re-reviewed.
- Disagree with the reviewer in writing, not by quietly ignoring it. SAMCHAN's log keeps "not taken: pick cream as
  the backdrop" with its reason (the house default the job existed to avoid). That's the format.

## Judge independence (final and external judges)

Why: in our blind A/B the judge was the model family the makers used for crit while working. It rewarded the work
it had steered and scored a polished plain landing page "human 1/5", which the owner, a designer, rejected outright
(`ab-testing.md`). A judge that shaped the work is grading its own notes. Cost: a second CLI or account and 2-4x the
judge calls; worth it whenever a result is claimed or the work is public.

- **The final or external judge is never the model used for crit during making**, and ideally not the same family.
  If only that family is available, say so in the round header and treat its scores as indicative.
- **Report which model judged**, by name and version, in the `## Round N · external, <model>` header and in any
  summary.
- **Claiming a result** (this beats that, the skill wins, ready to ship on M/L) needs **two judges from different
  families**. Where they split, the split is the finding; do not average it away.
- **Head-to-head judgments run both left/right orders.** A judge that picks the same position both times has
  position bias on that pair; the pair counts as a tie for that judge. `scripts/abtest.py` does this and flags it.
- **The owner's (human's) verdict outranks every model** and is recorded alongside the model scores, never instead
  of them, so the disagreement itself is visible and teaches the next rule.

## Crit format

```
## Round 2 · 2026-12-11 · out/hero.png (viewed full size; 100% crops of headline, hands, footer)
Specificity: authored for this brand (the livery split only makes sense for Bangkok taxis)
Slop count: 1 (eyebrow label above the price)
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 5 · type 3 · colour 4 · space 4 · craft 3 · originality 4 · fit 5 · scroll-stop 4 · reach n/a · benchmark 4
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS (or the FAIL lines)
```

## Rules

- Never score your own work from memory of what you meant to make. Score the rendered pixels.
- Motion is scored on frames: `scripts/sheet.py <video> --fps 1` for a whole reel, `--fps 8` for an AI clip or
  any range of 30 s or less (long runs split into several sheets), plus the first frame at full size. A still of a
  video proves nothing about timing.
- Type is scored at the real display size on the target device, not zoomed in.
- Run at least two make-crit-fix rounds on M and L work, one of them external.
- Before passing on a worker's claims, check them: open the files they name and rerun the gate yourself.
- A score with no named reason is not a score. Every 2 names the element; every 5 names why a designer would save it.
- Once an outside crit exists, your own score on any line is capped at the external score plus one. Why: the
  maker's eye agrees with itself (above). And never call a piece shipped, done or final while the gate fails on it;
  say "draft, gate fails on X". The trade-off is a less flattering report; the owner trusts the next one.

## Sources

- Panickssery, Bowman, Feng, "LLM Evaluators Recognize and Favor Their Own Generations", NeurIPS 2024:
  https://arxiv.org/abs/2404.13076
- "Self-Preference Bias in Rubric-Based Evaluation of Large Language Models" (2026): https://arxiv.org/html/2604.06996
- impeccable `reference/critique.md` (specificity verdict first; isolated assessments; "a 4 means genuinely
  excellent"; github.com/pbakaus/impeccable, Apache-2.0), paraphrased.
- huashu-motion (a separate agent reviews the film cold before delivery; github.com/alchaincyf/huashu-motion).
- Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", NeurIPS 2023 (position bias; swap
  orders): https://arxiv.org/abs/2306.05685
- SAMCHAN crit log in this repo: `docs/showcase/samchan/CRIT.md`.
