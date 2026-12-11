# Groovy 70s: landing page plan

## Audience
Designers and developers who run AI coding agents (Claude Code, Hermes, Codex) and are tired of every generated
page looking the same. They land from the GitHub README or a link someone sent them, on a laptop first.

## The one idea
**Taste is a thing you collect.** The studio flips through real work before it makes anything, the way you dig a
crate before you play a record. The page is a record shop in late sun: the wordmark is printed on a sleeve on the
wall, the method is the tracklist on the back cover, and the proof is the crate.

## Sections and real copy
1. **Hero** (chocolate field left, sleeve photo bleeding off the right edge)
   - Nav: noslop mark (cream) · Proof · How it works · The gate · Install · GitHub
   - H1 (Fraunces SOFT 100, 900, 128 px at 1440): "Taste is a thing you collect."
   - Sub (Hanken Grotesk 26 px): "No-Slop Studio is a skill for AI coding agents. It looks at real work first,
     picks an idea, sets real type, and won't hand anything over until the checks pass."
   - Command (Martian Mono 22 px, cream on darker chocolate): `git clone https://github.com/jedbrnth-eng/no-slop-studio`
2. **Proof** "Pulled from the crate." Four real outputs from this week, square like sleeves: the XXII tarot card, the
   tag on a pole, the blackletter hoodie, the sign-painter window. Caption under each: what it is, one line.
3. **How it works** set as the back of an LP sleeve: "Side A".
   - A1 Look first. "Fifteen real references from three kinds of places, each with a note on what to steal."
   - A2 One idea. "A sentence you can see in the work. If a competitor's name fits, it's not the idea."
   - A3 Real type, real light. "Words set in a browser with real fonts. Photos and scans before generated filler."
   - A4 The gate. "Scripts and eyes decide. Nothing ships on the agent's own say-so."
4. **The gate** (orange field): "It says no a lot." Real `studio.py status` output from the tarot job, with the
   one FAIL left in: "no external round". Line under it: "That FAIL is still there. We left it in."
5. **Install** "Put it on." Two commands, then "Works with Claude Code and Hermes. MIT licence."
6. **Footer** the mark at full width in cream on chocolate, swash running off the bottom edge. Small line:
   "MIT · made by Jed Brown · github.com/jedbrnth-eng/no-slop-studio".

## Type (OFL)
- Display: **Fraunces** (Undercase Type, OFL), SOFT 100, WONK 0, opsz 144, wght 800-900. Soft ball terminals echo the
  mark's fat monoline without copying it.
- Text: **Hanken Grotesk** (Alfredo Marco Pradil, OFL), 400/600, 20-26 px.
- Code only: **Martian Mono** (Evil Martians, OFL), for the commands and the real terminal output. No mono labels.
- Scale: 128 / 72 / 40 / 26 / 20 (ratio ~1.78 at the top, 1.3 below).

## Palette (each colour has a job)
| token | hex | job | source |
|---|---|---|---|
| chocolate | #4A2816 | the field; the page is dark brown, not black | brand5 groovy card ink |
| cream | #F1E4C8 | the mark and all type on chocolate; never a page field | brand5 groovy card |
| sleeve orange | #CB6B37 | one job: the gate section field and the install button | sampled from the orange sleeve in brand6 `scene_5_groovy_recordwall.jpg` |
| teak | #9D5520 | photo-only; borders of the sleeve tiles | sampled from the same wall |

## Imagery
- Hero: `raw/sleeve_wall_comp.jpg` (brand8: the real vector master printed on a blank sleeve, golden-hour wall;
  scene by Nano Banana 3 in brand6).
- Proof: four existing composites from brand5/brand7 (no new generation).
- Deck device shot: NB3 `groovy_laptop_teak.jpg` (blank screen) with our desktop screenshot warped into the screen.
- No generated lettering anywhere; the mark is the traced vector master.

## Motion notes
- The sleeve on the hero slides 24 px out of the wall on load (300 ms, ease-out), once. Nothing else animates.
- Tracklist rows get a cream underline that draws left to right on hover, like a needle on a groove.
- Respect prefers-reduced-motion: no slide.

## Why it fits
The audience lives in code, but the thing they're tired of is "dark gradient dev tool". A brown 70s record shop is
warm and odd for a dev tool, and it carries the actual method (digging before making) instead of decorating it.

## What would make it slop
- A Cooper Black lookalike headline with an orange-to-brown gradient and a sunburst behind it.
- Fake vinyl texture overlays, a spinning record GIF, "groovy" puns in every heading.
- Cream as the page background (that's the house default: oatmeal + serif).
- Invented download counts or logo walls.
