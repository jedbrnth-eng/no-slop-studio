# Boards

A board is how the studio and the owner agree on taste before anyone builds. Every S job and up gets one.

## Recipe

1. Save the refs into `refs/` (see `reference-hunt.md`).
2. Write `refs/refs.json` (schema in `templates/refs.example.json`). Give each ref one concrete lesson. Use `group` for the section names: `Steal: type`, `Steal: colour`, `Steal: layout`, `Avoid: median`.
3. Build it: `python3 scripts/make_board.py refs --title "<job> board" --cols 3`. That writes `board.html` (self-contained and shareable), `board.png` (a contact sheet) and `palette.txt`.
4. The last line of the output reports `missing_lesson` and `missing_url`. Get both to 0.
5. View `board.png` yourself. Check the tile count with `grep -o '<figure>' board.html | wc -l`. The HTML is one line, so `grep -c` always prints 1.
6. Store boards in the project's `docs/brand/boards/` or in scratch. Keep them out of public repos unless every ref's licence allows it.

## Synthetic refs on the board

Self-made references (`synthetic-refs.md`) go in their own `Synthetic` group with the model and prompt in the
caption, so nobody mistakes them for found work. They show a direction's material, light or colour script; they
never stand in for the real refs a direction cites, and the beat-the-ref line always names a real ref.

## The avoid group is half the value

Put 3-6 "median" refs in it: the look every competitor and every AI default produces. Give each one a named failure ("violet-to-blue glass gradient", "Inter at one weight everywhere", "floating 3D blob"). On a redesign, frames of the current live work go here too, which makes the board an honest audit the owner can see.

## Variants

- **Direction board:** your 2-3 mockups, each next to the refs it came from, with the direction's name and one-line concept on top.
- **Trend board:** one trend, where it came from (named origin and date), 6-10 refs, how long it will last, and your twist for this brand.
- **System board (L jobs):** the logo, colour, type, image treatment, one UI screen, one social post and one physical item, all in one sheet, to prove the brand holds together across media.
