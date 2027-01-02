# Changelog

All notable changes, newest first. Built from the git history; numbers in brackets are pull requests.

## v1.16 · 2027-01-01

- `references/directed-video.md` and its template: a brief for AI clips with a cast, how to fix one fault without
  losing the rest, and cutting one scene from several takes. Method learned from kaye.creatives, rewritten.
- `video_prompt_check.py` (`studio.py promptcheck`): fails a video prompt with broken shot times, a reference with no
  job, or too many characters for the provider, before it costs credits.
- `outliers.py` (`studio.py outliers`): ranks videos against their own account's median.
- `anti-slop.md`: four new tells for generated video and photos.

## v1.15 · 2026-12-28

- `page_probe.py`: opens each page and uses it (slow scroll, keyboard focus, hover, reduced motion, JavaScript off).
  FAILs block UI, web and app jobs in `studio.py status`; posters typeset in HTML are left alone.
- `originality.py`: compares `out/` with the job's own refs. Reusing a look-only ref blocks the job; reusing an
  openly licensed one asks for the credit. Calibration in `docs/originality.md`.
- `techniques.py`: search 310 build recipes from MengTo/Skills (MIT) at a pinned commit, with sha256-checked downloads.
- `anti-slop.md`: the removal test, adapted from the same repo.

## v1.14 · 2026-12-15

- `references/wins.md`: the owner's 10/10s and the moves behind each, plus the 10/10 rule (freeze the rated version, log it, extract the moves, promote them into the right reference). SKILL.md step 11 points to it.
- `references/ui-craft.md`: generated art lifted onto a textured page, textures made in code, and SVG dash animations tested in WebKit.
- `references/style-from-reference.md`: redraw the brand's own subject in the reference's medium.
- README: "Every look, in full" shows each style's desktop page, phone page and deck (`docs/showcase/styles/build_kits.py`).

## v1.13.1 · 2026-12-15

- README: one-line pitch with a strip of the eight style covers above the fold; the collage look now shows its full identity banner; tables and gate list made consistent.
- CI: the test suite runs on every push and pull request (`.github/workflows/tests.yml`, pinned actions, read-only token).
- Fixed a stale-report test that depended on the filesystem clock and failed on Linux.
- `references/generators.md`: the agy route documents `--sandbox`.

## v1.13 · 2026-12-15

- README rewritten for a first-time reader: what it is, proof, quick start, how it works, limits.
- A/B results published in `docs/ab/`, with the owner's verdict next to the model judges.
- Reference sources, music and 3D routes moved to `docs/sources.md`; `docs/README.md` indexes the docs.
- Added `CHANGELOG.md`, `CONTRIBUTING.md` and missing `CREDITS.md` files for the style showcase and OO NOI MOTO.
- `SKILL.md` and references: owner anecdotes turned into general rules, personal routes made generic.

## v1.12 · 2026-12-11

- HOTLINE, OO NOI MOTO and SAOFON showcases rebuilt, each with a text-contrast table [#21].
- Presentation rules from owner feedback: keep the product as the hero in product shots, change only what was
  pointed at, and tidy is not automatically better [#18, #19, #20].

## v1.11 · 2026-12-11

- `text_contrast.py`: WCAG contrast of text against the real pixels behind it (worst 10%), run by `studio.py qa`;
  a FAIL blocks UI, banner and poster jobs. New "Text on photos" rule [#17].

## v1.10 · 2026-12-12

- Finish pass (loop step 7b): build the plain competent version and match or beat it on finish [#15].
- `abtest.py`: blind A/B of two arms, both orders, two judges, owner verdict; judge-independence rules [#15].
- Owner verdict from the A/B folded in: data stays plain, minimal is a valid answer [#16].

## v1.9 · 2026-12-11

- Step 0 niche research (`RESEARCH.md`), checked by `studio.py status` [#12].
- New tools: `readability.py` (text size at 880/440 px), `device_shot.py`, `deck.py`, `load_brake.py`; slop score
  reported in `qa` and `status` [#13].
- Fixes in `print_check`, `qa_gate` (upscale check on low-texture frames), `logo_lab`, `gen_image`, `video_qa`
  (stories and Canvas targets); Playwright pinned to 1.65.3 [#13].
- README: honest status per showcase; new art for the Newtype style [#14].

## Between v1.2 and v1.9 · 2026-12-11

- SOUR SOI reel re-cut, outside crit logged [#4].
- Snap-gauge identity, later replaced by the tarot card XXII identity, a collage runner-up and the eight-style
  showcase [#5, #10, #11].
- `ref_search.py`: Cooper Hewitt, V&A, Rijksmuseum, Wellcome and Library of Congress; 429/5xx handling [#6].
- `studio.py status` requires an outside crit for M, L and public jobs; new `crit-external` command [#7].
- Logo Lab: volume sketches, trace-and-redraw, glyph surgery, print texture, logofolio sheet [#8].
- `slop_score.py`: CLIP nearest-neighbour scorer calibrated on professional vs generated banks [#9].

## v1.2 · 2026-12-11

- `inspo.py`: data-driven site registry, Pinterest routes, RSS and API routes, `doctor` and `import` [#3].
- `music.py`: logged-out trend charts, niche song research, beat analysis, draft marking for unlicensed songs [#3].
- `competitors.py`: find and teardown into `TEARDOWN.md` [#3].
- New references: art direction, localisation; mandatory outside crit for public work [#3].

## v1.1 · 2026-12-11

- House-default (oatmeal and clay) slop signal in `qa_gate` and a clay warning in `palette.py` [#2].
- First look-only inspiration connector [#2].
- Showcase: SAMCHAN v3 with v1 kept, HOTLINE, OO NOI, MOONSLOPE, SAOFON, SOUR SOI [#2].
- 13 script fixes [#2].

## v1.0 · 2026-12-11

- `studio.py` front door: `doctor`, `init`, `status` loop checker, `qa` router [#1].
- 13 new references, including the 48-entry aesthetics atlas [#1].
- 15 new scripts, each with a PEP 723 header [#1].
- SAMCHAN showcase and 141 offline tests [#1].
- Fixes from a cross-family review: status counting, `qa` routing, one provenance format [#1].

## v0.1 · 2026-12-10

- First version: merged three earlier art skills into one studio skill, with a scripted QA gate (resolution,
  upscale detection, AI-violet, palette drift, OCR text, provenance) and brand checks.
