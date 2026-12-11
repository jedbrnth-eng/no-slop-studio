# No-Slop Studio: brand

![No-Slop Studio banner: a black snap gauge shaped like a lowercase n, with a red NO GO anvil in its jaw, on gauge-yellow](banner.png)

## The idea

**The mark is a snap gauge whose jaw is the letter n: No-Slop checks work, it doesn't generate it.**

A snap gauge is the machinist's pass/fail tool. The part slides into the jaw: if it passes the GO anvil at the mouth
and stops at the NO-GO anvil deeper in, it ships; if not, it goes back. That is what this skill does to design work
(`studio.py status` exits 1 until the gates pass). Seen face-on with the jaw pointing down, the gauge is also a lowercase
n, for No.

- **Tension:** a taste tool, but built like an inspection gauge: soft judgement held to a hard tolerance.
- **World:** machinist go/no-go gauging, not software chrome (refs 04, 06, 07, 10, 13, 17).
- **Signature:** the red NO-GO anvil one step inside the jaw.
- **Line:** "Nothing ships until it passes the gauge."

Tests (from `references/art-direction.md`), with results:
- *Competitor swap:* put another design skill's name under it; the gauge could fit any quality tool, but the n (No)
  and the NO GO stop are this skill's mechanism. Pass.
- *Opposite:* "taste is measured against a gate" flips to "taste is a vibe you prompt for once", a real position held
  by most AI design tools. Pass.
- *Would another prompt get this?* Asked for "an icon for an anti-AI-slop design skill", models draw a crossed-out
  sparkle, a rubber stamp or a shield with a check (the QC-logo median on Dribbble). Not a snap gauge. Pass.

### Taglines considered
1. "Design like a studio, not a prompt." (the owner's example; clear, but an external crit flagged the
   "X like a Y, not a Z" cadence twice as an LLM tell)
2. "Real refs, real type, and a gate that says no." (says what it does; a three-beat list, the other LLM cadence)
3. **"Nothing ships until it passes the gauge."** (chosen: names the mechanism and explains the mark in one line)

## Files

| File | Use |
|---|---|
| `icon.svg` | master app icon / avatar: mark on gauge-yellow, square (platforms apply their own mask) |
| `icon-512.png`, `icon-1024.png` | raster exports of `icon.svg` |
| `icon-128.png`, `favicon-32.png` | favicon-size exports (every edge sits on the 64-unit grid, so 16 and 32 px render on whole pixels) |
| `mark.svg` | the mark on a transparent ground (light backgrounds only) |
| `mark-one-colour.svg` | one-colour / reversed version: the anvil joins the frame, the stepped throat carries the gauge |
| `banner.png` | README header and GitHub social preview, 1280x640 |
| `banner@2x.png` | 2560x1280 for HiDPI |
| `board.jpg` | the public reference board (licensed refs + labelled Nano Banana studies) |
| `src/banner.html` | the banner source; type is set by the browser, nothing is drawn by a generator |
| `studies/` | the four Nano Banana study frames, kept as process evidence |

## Mark construction

- 512-unit canvas, 8-unit grid (u = 64). Frame 6u x 6u (ink 64..448). Legs 2u, back 2u, throat 2u.
- NO-GO anvil: 1u x 2u in the top of the throat, against the right leg. GO is the full throat width at the mouth.
- Mouth: 48-unit lead-in chamfers on both inner corners, like the jaw of a real gauge (refs 04, 07, 17).
- Top corners: radius 1.5u (96).
- At 16 px every feature is 2 px or more. `logo_check.py` PASS on `mark.svg`, `icon.svg` and `mark-one-colour.svg`
  (16 px legibility 0.86, one-colour edge loss 2%, reversed and on a busy photo above 4:1).
- Clear space: 1u (1/6 of the mark's width) on every side. Minimum size: 16 px as the yellow tile; 24 px for
  `mark.svg` on its own.

## Colour

Strategy: drenched. The yellow field is the brand; black carries the mark and type; red appears once, as the NO-GO anvil.

| Token | Hex | Job | Sampled from |
|---|---|---|---|
| `--gauge-yellow` | `#E5B638` | field | ref 10, *Snap gages* (Tom8442, CC BY-SA 3.0): median of the yellow baked enamel |
| `--enamel-black` | `#0A1112` | mark, type | ref 10: the black enamel frame cluster |
| `--no-go-red` | `#C32025` | the NO-GO anvil only | ref 06, *Thread plug gauge Go/No-Go* (Glenn McKechnie, CC BY-SA 3.0): the red NO-GO band, value 0.74-0.80 |
| `--ground-steel` | `#AAABAD` | neutral ground when yellow can't be used | ref 06: ground steel |

Contrast: black on yellow 10.1:1. Red is 3.1:1 on yellow and 3.2:1 on black (WCAG 1.4.11 needs 3:1 for graphics);
no red can beat that on both at once, because yellow and black are only 10.1:1 apart. The shape of the step carries
the meaning anyway, so the mark works in one colour.

## Type

- **Archivo** (Omnibus-Type, SIL OFL 1.1), one family with its width axis doing the pairing:
  - Name: wdth 125, weight 800, -0.015em, set as two lines on the mark's grid (cap top on the mark top, "Studio"
    baseline on the throat ceiling).
  - Line: wdth 100, weight 600. Context line: wdth 100, weight 500.
  - Stamps on the frame: wdth 112, weight 700, caps, +0.06em, in gauge-yellow, like the GO / NO GO stamped on real
    gauges (refs 04, 05).
- Voice from the wide Victorian grotesque specimens (refs 48-51): width, not decoration, makes it loud.
- Words are always set by a real text engine (browser, layout app). Never inside a generated image.

## Do

- Use the yellow tile as the avatar and favicon.
- Keep the red to the anvil. One red thing per surface.
- Let the mark be big and crop it on purpose, or keep it whole with 1u of clear space. Nothing in between.
- Put real product words next to it: what it checks, what fails.

## Don't

- No cream or oatmeal field, no clay or terracotta, no editorial serif with mono micro-caps, no hairline rules
  (the house default this skill exists to fight).
- No hazard stripes. The yellow is an inspection tool's enamel, not a caution sign (ref 53 is on the Avoid list).
- No gradients, glows, 3D renders, bevels or drop shadows on the mark.
- Don't rotate the mark into a C; the n is the only-us part.
- Don't recolour the anvil green, or add a green GO: the mouth is the GO.
- Don't use `mark.svg` on dark grounds; use `mark-one-colour.svg` filled with gauge-yellow or white.

## How it was made

The No-Slop Studio loop, run on itself: brief and competitor teardown, 28 licensed refs from 6 source families plus
11 look-only refs, a board, two directions (Inspection Bench, chosen; Papers, rejected because guilloche dies at
16 px and paper certificates drift toward the house default), four Nano Banana studies via the agy subscription
route, a hand-built mark, a typeset banner, the QA gate and logo stress test, and three external crit rounds by a
Gemini-family reviewer (scores and verbatim notes in `CRIT.md`). The final round was a maker round after the third
external one; it was not re-reviewed externally.
