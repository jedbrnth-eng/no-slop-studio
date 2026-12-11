# Blackletter streetwear: landing page plan

## Audience
Designers and developers who run AI coding agents and care how things look. Many of them wear the brands this
borrows from. They arrive from the README or a repost, on a laptop or a phone.

## The one idea
**Wear the rule.** The studio's rules are strict enough to print on the back of a hoodie. The page is a drop page
for a piece of clothing that is really a skill: the lookbook is the proof, the care label is the method, and QC is
the gate.

## Sections and real copy
1. **Hero** (full-bleed photo: the blackletter mark printed on a black hoodie on a rail, white shop wall)
   - Nav: mark (black) · Lookbook · Care · QC · Get it · GitHub
   - H1 (Archivo 800, 156 px, on the white wall): "Wear the rule."
   - Sub (Archivo 400, 24 px): "No-Slop Studio is a skill for AI coding agents. It starts from real work, sets real
     type, and refuses to hand over anything generic."
   - Button: "Get it. It's free." -> #install
2. **Lookbook** "Shot with flash." One big photo (the hoodie on concrete, close) and two smaller ones (the tag on a
   pole, the tarot card). Captions: plain one-liners.
3. **Care** a woven care label, big, white on black, stitched edge:
   - "Start from real references. Never start blank."
   - "One idea per piece. Write it in one sentence."
   - "Set type in a browser. Don't let an image model spell."
   - "Don't hand it over until the gate passes."
4. **QC** (wall grey field) "Checked by a script, then by eye." The real `studio.py status` lines of the tarot job,
   with its one FAIL. Line: "The FAIL stays visible until someone outside the studio looks at the work."
5. **Get it** "Free. No drop date." `git clone ... && ./install.sh`, "Claude Code and Hermes. MIT."
6. **Footer** the blackletter mark full width in print white on garment black.

## Type (OFL)
- Mark: the traced blackletter master (brand5 setA). No blackletter font is used anywhere else: one gothic voice only.
- Everything else: **Archivo** (Omnibus-Type, OFL), wdth 100, wght 800 for headlines, 400 for text. Sentence case,
  no tracked caps labels.
- Code: **IBM Plex Mono** (IBM, OFL), only for real commands and status output.
- Scale: 156 / 96 / 44 / 24 / 19.

## Palette (sampled from the shop scenes)
| token | hex | job | source |
|---|---|---|---|
| garment | #171A19 | page field below the hero; the footer | hoodie body, brand6 `scene_3_blackletter_rack.jpg` |
| wall | #D2CFCA | QC section field, type on photo | the white shop wall, same scene |
| print white | #EEEDEA | type on garment; the care label | plastisol print on the brand6 composite |
| concrete | #968D7E | captions on light, hairlines | the counter in NB3 `blackletter_laptop_flash.jpg` |
No chromatic accent on purpose. The flash and the scale contrast do that job.

## Imagery
- Hero: brand6 rack composite (NB3 scene + the real vector, print follows the folds).
- Lookbook: brand5 hoodie-on-concrete composite, brand6 tag pole composite, brand7 tarot card.
- Deck: NB3 laptop on a concrete counter (this session), our screenshot warped into the screen.

## Motion
- None on load. The care label's stitched edge is static. Hover on lookbook photos: no zoom; the caption underlines.
- One thing moves: the "Get it" button inverts (white on black to black on white) on hover, 120 ms.

## Why it fits
Blackletter on clothing is a real language (from 90s rap merch to every skate brand); using it as merch for a tool
about taste is the joke and the claim at once. Black here is fabric, not a dark-mode dev-tool gradient.

## What would make it slop
- Gothic font on every heading, gold foil, fake "LIMITED 100 PCS" counters, a countdown timer.
- Dark gradient background with a glowing blackletter wordmark.
- Mono tracked-caps labels on every section ("01 / LOOKBOOK").
- AI-generated text on the garments; the print must be the real vector.
