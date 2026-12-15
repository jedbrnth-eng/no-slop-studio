# Does it beat a plain agent?

Two blind A/B runs, December 2026. The method is in [`references/ab-testing.md`](../../references/ab-testing.md) and
the tool is `scripts/abtest.py`.

## Setup

- Same model, same tools, same machine, same brief text for both arms. One arm loaded No-Slop Studio; the plain
  arm had design skills turned off and was told to make the best design it could.
- Four briefs, each a one-liner:
  1. 4:5 launch poster for Spoke & Wrench, a volunteer bike-repair co-op in Portland.
  2. Logo and 1280x640 banner for Kumo Roastery, a tiny coffee roaster in an Osaka back street.
  3. Landing-page hero for Ledgerly, a budgeting app for freelancers with irregular income.
  4. Instagram carousel cover for Soi Seven, a Thai street-food pop-up in East London.
- Each pair was copied out as `X.png` / `Y.png` with the key kept elsewhere, and judged in both left/right orders.
  Every score below is the mean of those judgements.

## Run 1: four briefs, one judge

![Four briefs, plain agent on the left, No-Slop Studio on the right, with average scores](run1.jpg)

| Brief | Plain agent (avg / 5) | No-Slop Studio (avg / 5) | Owner's pick |
|---|---|---|---|
| Poster | 2.78 | 4.61 | No-Slop Studio |
| Logo + banner | 2.17 | 4.61 | Plain agent (as good or cleaner) |
| Landing hero | 2.22 | 4.83 | Plain agent (as good or cleaner) |
| Carousel cover | 2.78 | 4.56 | No-Slop Studio |

Judge: Gemini 4 Neon (High), both orders, the skill arm won every judgement. The owner looked at the same
pairs and agreed on the poster and the carousel only. The plain logo was a calm, well-set minimal mark; the
skill's mark read as a "?". The plain landing page looked like a shipped product, while the skill's had the sharper
idea in a flat layout with empty bands.

Caveat: the skill arm had used the same model family for its own crits while making, so the judge was rating work
it had helped steer. That is why the second run added a judge from another family.

## Run 2: the two lost briefs, after a finish pass

The losses became a new loop step, the [finish pass](../../references/finish-pass.md): build the plain competent
version yourself and match or beat it on finish before the crit. Then the two lost briefs were remade.

![Plain agent, No-Slop v1 and No-Slop v2 for the Kumo banner and the Ledgerly hero](run2-finish-pass.jpg)

| Brief | Plain agent (avg, wins) | No-Slop v2 (avg, wins) | Owner's pick |
|---|---|---|---|
| Logo + banner | 2.47, 0 of 4 | 4.36, 4 of 4 | Plain agent |
| Landing hero | 2.39, 0 of 4 | 4.67, 4 of 4 | Plain agent |

Judges: Claude Opus 5.5 (High) and Gemini 4 Neon (High), both orders, 4 judgements per brief. The Claude judge
shares a family with the model that critted during making, so its scores lean toward the skill arm; Gemini was
independent this time and agreed with it.

## What we take from it

- The owner's verdict outranks the model judges. By that measure the skill won the poster and the carousel clearly,
  and the plain agent was as good on the minimal logo and the clean landing page, even after the finish pass.
- Model judges reward concept and atmosphere. They did not catch the finish problems a person saw at once.
- Two rules came out of it: data that must be read stays plain (the plain bar chart beat the themed payslip), and
  minimal is a valid answer when it is well set (`references/finish-pass.md`).

This is one small test: four briefs, one owner, two judges. Read it as a signal, not a benchmark. Image credits are
in [CREDITS.md](CREDITS.md).
