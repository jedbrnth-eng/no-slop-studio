# Discipline playbooks

Each playbook gives the deliverables a real studio ships for that discipline, the specs, and the checks. Pick the ones the brief needs. The deep craft lives in the dedicated files: identity in `brand-craft.md`, UI in `ui-craft.md`, type in `type-library.md`, social and motion in `motion-and-reels.md` and `sound.md`, imagery in `generators.md`, 3D in `3d-pipeline.md` and `free-assets.md`, and the visual languages in `aesthetics-atlas.md`.

## Identity

- **Deliverables:** strategy page (promise, audience, 3 words, what it isn't), logo plus lockups, colour, type, image treatment, a pattern or motif system, the 12-section brand book, a token file, and a system board.
- **Process:** 3 routes, each from a different idea (not 3 colourways of one idea). Sketch first, then vector. Test the logo at 16 px, in one colour, reversed, and on a busy photo.
- **Checks:** the mark works without its colour; no third-party marks; fonts licensed for the use; `brand_check.py clash` against sibling brands.

## UI and web

- **Deliverables:** tokens first, then the key screens at 360, 390, 768 and 1440 widths, every component state, empty/loading/error states, motion specs, and dark mode if the brand has it.
- **Process:** derive the tokens from the brand book. Build in code (HTML/CSS or the app's framework), not as a picture of a UI. Compare screenshots against the board side by side. Use `refmatch.py` when matching an approved mockup.
- **Checks:** WCAG contrast (`brand_check.py contrast`); nothing clipped at 360 px; Lighthouse/axe for web; one primary action per screen.

## Social, reels and motion

- **Deliverables:** a cover or frame 0, a hook line, the edit, captions in brand type, end card, platform cuts (9:16 at 1080x1920, 4:5 at 1080x1350, 1:1 at 1080x1080), and a thumbnail.
- **Process:** write the beat sheet first (hook at 0-1 s, payoff, send trigger). One style pack. Every graphic is tied to a word or beat. Caption placement is chosen shot by shot, off faces.
- **Checks:** frame 0 reads in 1 second on a phone; platform-safe zones; no borders or watermarks; audio levels; the QA gate on the exported frames.

## Poster, cover and thumbnail

- **Deliverables:** the master at print or feed size, crops per placement (4:5, 9:16, 1:1, 320 px thumbnail), and a print PDF if it's printed.
- **Process:** the idea sheet first (`art-direction.md`); one dominant element at least 3x the next; type set over the image in a layout engine, on space the composition left for it.
- **Checks:** three reading distances (across the street: the idea; arm's length: what, when, where; close: the detail); readable at 320 px wide; stacked-script headroom (`localisation.md`); bleed and safe zone when printed.

## Photo and generated imagery

- **Deliverables:** the hero image plus 2-3 alternates, crops per placement, and a provenance file if anything is generated.
- **Process:** real photos of the real subject first; generators for scenes you can't shoot; a shot-list prompt (`prompt-craft.md`); 3-4 deliberate variants; a 100% crop review.
- **Checks:** native resolution at least 2x the display size, not upscaled (`qa_gate.py`); no fake lettering; colour graded toward the brand palette.

## Packaging, print and merch

- **Deliverables:** dielines, front, back and sides, a print-ready PDF (CMYK, 3 mm bleed, outlined or embedded fonts), mockups on real materials, and specs (stock, finish, Pantone).
- **Process:** start from real packaging refs in the category, then break one category convention on purpose and say which.
- **Checks:** minimum type size of 6 pt; barcode and legal areas; the gamut fits the print process; artwork at 300 dpi at final size; provenance for any generated art.

## 3D

- **Deliverables:** the model, materials, a lighting setup, renders (hero plus turntable), and an export in the target format (GLB/USDZ/FBX).
- **Process:** check asset libraries first; then Blender or procedural; image-to-3D last, within the credit budget.
- **Checks:** polycount for the target, clean UVs, PBR materials, a real light setup (not just an HDRI), and rig suitability if the model animates.

## Type

- **Pairing:** one family with real weight contrast, or a display face plus a text face whose x-heights and stroke contrast relate. Say why they pair.
- **Scale:** a ratio (1.25 or 1.333) with at least 3 steps used; a line length of 45-75 characters for body text; leading of 1.3-1.6 for body and tighter for display.
- **Licensing:** OFL, Apache-2.0, UFL or MIT (or a system font, or a licence the owner holds) for anything shipped. Bundle fonts locally for offline apps.

## Copy (inside designs)

- Write in the brand's voice from the brand book. Keep it short and specific. No hype words. Real product facts only; never invent numbers or testimonials.
