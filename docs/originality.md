# How the originality check was calibrated

`scripts/originality.py` looks for distinctive points (SIFT) shared by an output and a reference, and counts only the
points that agree on one placement. It flags a pair at 12 agreeing points and calls it strong at 25.

Measured on 2026-12-28 with images from this repo's showcases as outputs and 60 images from other open design-skill
repos as references:

| Test | Result |
|---|---|
| 400 random unrelated pairs | highest count: 5 points. None flagged |
| 180 planted copies, 30 each: plain, recoloured, mirrored, cropped, graded, part covered by a box | 169 strong (94%), 172 flagged |

The first version compared edges at fixed sizes. It called only about half of the planted copies strong, so it was
replaced.

**What this does not show.** The copies were pasted by a script, not made by a designer hiding a source. Misses were
images with little detail, such as flat colour or soft gradients. The check cannot see a borrowed layout, idea, headline
or animation, and it is not a legal opinion. The crit still asks what each piece took from each reference.
