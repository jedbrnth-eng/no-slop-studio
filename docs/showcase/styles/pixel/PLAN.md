# PIXEL / BITMAP: landing page plan

## Audience
People who already run a coding agent (Claude Code, Codex, Hermes) and have watched it hand back the same
violet-gradient landing page three times. Mostly developers, some designers. They read READMEs on GitHub at about
880 px wide and on phones at 440. They decide in one screen whether a repo is serious.

## The one idea
**The logo is its own bitmap.** 63 pixels on a 9-row grid, every one placed by hand. The page works the same way:
a lit 1-bit screen where every image is either a real photo or a hand-placed bitmap, and nothing is smoothed,
glowed or generated to fill space. The tension: a pixel mark is the most expected look for a dev tool, so the
twist is to treat it like the original 1984 Mac (light phosphor, Atkinson dither, black-box selection) instead of
the amber-on-black terminal everyone defaults to.

## Sections and real copy
1. **Hero.** Menu strip: the mark at 3 px per pixel, then "How it works · The gate · Install · GitHub". The mark
   fills about 74% of the width (cell 36 px at 1440). Under it, in Departure Mono 88 px:
   **"Every pixel placed on purpose."**
   Body (24 px): "No-Slop Studio is a skill that makes your coding agent work like a small design studio. It pulls
   real references, sets real type, and has to pass a gate before it shows you anything."
   Action: a black selection block, "Install the skill", and a plain link, "See the six jobs".
2. **Proof.** Full-bleed Atkinson-dithered photo of the Mac (one bit, shown at 2.25x with no smoothing). Caption:
   "The mark, shown where bitmaps lived." Then the six showcase jobs from the README, one per line, big:
   SAMCHAN launch poster · HOTLINE delivery app · OO NOI MOTO garage identity · MOONSLOPE coffee pouch ·
   SAOFON landing page · SOUR SOI 14-second reel. Line under: "Each folder has the brief, the refs, the crit
   log and the QA report, so you can check every claim."
3. **How it works.** Four rows, numbers in Departure Mono 176 px:
   01 Refs: "It pulls real, licensed references and writes down what each one teaches."
   02 Idea: "It names one idea you can see in the work before it picks a colour."
   03 Make: "Words get set in a real layout engine. Photos are real or composited, never faked."
   04 Gate: "Scripts and a scored crit decide. Not vibes."
4. **The gate.** Inverted section (ink field, screen-white type). Headline: **"Nothing ships until it passes."**
   The mark shown at its real sizes 9, 18, 27 and 36 px tall, with the honest line from logo_check: "At 16 px it
   blurs. It is 9 pixels tall, so use it at 9, 18 or 27." Then four gate lines in mono: qa_gate, slop_score
   (0.28 distinct for this mark), logo_check (WARN at 16 px), crit (4+ on every line, plus an outside model).
5. **Install.** Two commands, 30 px mono:
   `git clone https://github.com/jedbrnth-eng/no-slop-studio`
   `cd no-slop-studio && ./install.sh`
   Then: "Brief it like a studio: 'Poster for my rave night, 4:5, Bangkok, no neon slop.'"
6. **Footer.** Room-brown field, platinum mark, "MIT licence. The mark and this page were made by running the
   skill on itself."

## Type (all OFL)
- Display: **Departure Mono** (Helena Zhang, OFL), set only at multiples of its 11 px grid (88, 176) so it lands on
  whole pixels like the mark.
- Text: **Hanken Grotesk** 400/600 (OFL), 24 px body at 1440, 19 px at 390. A plain grotesk keeps the bitmap the
  only "retro" voice on the page.
- Scale: 24 / 36 / 88 / 176 (about x1.5 then x2.4 then x2). No uppercase eyebrows.

## Palette (sampled from brand5/setB/photos/mac.jpg, the lit 1984 Mac)
| token | hex | job |
|---|---|---|
| lit glass | #E9EEF0 | page field (the screen sample #C5D7E3, lifted to paper white) |
| phosphor off | #141410 | all ink, the selection block, the gate section field |
| screen | #C5D7E3 | the proof band behind the dithered photo, quiet secondary field |
| platinum | #C2A276 | footer mark and the one warm moment (the case under tungsten) |
| room | #3C2C15 | footer field (the wall behind the Mac) |
No accent colour. The "accent" is inversion: black block, light type, the way System 1 showed a selection.

## Imagery
- Atkinson-dithered crop of `brand5/setB/photos/mac.jpg` (NB3 scene from round 5, blank screen) made with
  `_lib5/dither.py`, shown pixelated.
- The colour composite `brand6/setB/banners/b2_crt.png` in the deck only, as the one warm photo.
- Device shots: the rendered page composited into the same Mac's CRT and into CC0 laptop and phone photos.
- NB3 prompts for a better hero photo are queued in `../NB3_QUEUE.md` (not run: this worker is not Gemini-OK).

## Motion notes
- The only motion: on load the mark draws in row by row, 9 steps at 40 ms (steps(), no easing), like a slow
  screen refresh. Hover on the selection block inverts it back. Nothing fades up on scroll.
- `prefers-reduced-motion`: the mark is simply there.

## Why it fits
The skill's whole argument is "someone decided". A mark with 63 counted pixels and a page that refuses
anti-aliasing shows decisions you can count. The 1984 Mac (light screen, dither) is the less-used half of
bitmap culture; amber terminal is the median.

## What would make it slop
- Amber or green on near-black with a blinking cursor (the dev-tool default; brand6 b2b already went there).
- A pixel font for body copy, scanlines and CRT glow laid over everything, fake "terminal" chrome.
- Scaling the mark to sizes that aren't whole multiples of the grid, so the pixels go soft.
- Invented metrics ("used by 10,000 agents"), or a gradient anywhere.
