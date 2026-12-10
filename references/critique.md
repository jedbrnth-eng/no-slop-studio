# Critique: the bar

Score each line from 1 to 5, only on images or screenshots you actually viewed. The work ships when every line scores 4 or more. A 1 on any line means rethink the direction, not polish it. Name the weakest line and fix it first. Critique like a strict creative director: specific, and with no praise padding.

1. **Concept:** a one-sentence idea you can see in the work.
2. **Hierarchy:** the eye lands where it should within 1 second; there's one primary action.
3. **Type:** a deliberate pairing or a single-family contrast, a real scale, a comfortable line length, real kerning (set in a real layout engine).
4. **Colour:** the base pair + one accent with a job, taken from the live brand tokens; contrast passes.
5. **Space and composition:** a grid you can name, breathing room, concentric radii, nothing clipped at any target size.
6. **Craft details:** tinted layered shadows, one icon set, empty/loading/error states, motion with a purpose, clean alpha edges, no artefacts at 100% crop.
7. **Originality:** the beat-the-ref line names what is better than the best reference. If nothing is better, it's a copy, so go again.
   Cap originality and colour at 2 when the palette could belong to any AI-made page (violet ramp, or the
   oatmeal + clay house default in `anti-slop.md`) and no Steal ref explains it.
8. **Fit:** the brand book, the taste log and the owner's culture, where it fits.
9. **Scroll-stop:** would a working designer stop and save it? Say why in one line.
10. **Reach** (anything posted to social): frame 0 or the cover wins within 3 seconds on a phone, and there's a named send trigger (why a viewer forwards it to a friend). No rage-bait or fake claims.

## Crit format

```
Weakest: <line> (<score>) - <what exactly is wrong, where>
Fix: <the specific change>
Scores: concept 4 · hierarchy 5 · type 3 · colour 4 · space 4 · craft 3 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than <ref NN> at <x>; still worse at <y>
QA gate: PASS (or the FAIL lines)
```

## Rules

- Never score your own work from memory of what you meant to make. Score the rendered pixels.
- Motion is scored on frames: `scripts/sheet.py <video> --fps 1` for a whole reel, `--fps 8` for an AI clip or
  any range of 30 s or less (long runs split into several sheets), plus the first frame at full size. A still of a video proves nothing about timing.
- 3D is scored on a clay render (form), then the lit render (material and light), then a 100% crop of any face,
  hand or label. Plastic CG, floating objects with no contact shadow and default grey studio light score 2 on craft.
- Type is scored at the real display size on the target device, not zoomed in.
- Run at least two make-crit-fix rounds on M and L work.
- Use a cross-family reviewer (a different model family from the maker) on L work and on anything public.
- Before passing on a worker's claims, check them: open the files they name and rerun the gate yourself.
