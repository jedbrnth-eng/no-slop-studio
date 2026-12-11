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

## Look-only inspo: steal lessons, not pixels

Pinterest, Dribbble, Behance, Savee, Cosmos, Are.na, Mobbin and award sites are where designers actually look, so the
studio looks there too (`studio.py inspo pull`, `inspo links`). Everything from them is `kind: look-only`: it can teach
a lesson, never supply a pixel.

**What each site is good for, and its trap:**
- **Pinterest, Savee, Cosmos, Are.na:** curated taste and real-world print, often reposted with no maker. Trap: the
  repost chain. Follow the pin's link or reverse-search the image until you reach the maker, and credit them.
- **Dribbble:** craft and motion details. Trap: much of it is concept work for no client, with fake content and
  perfect conditions. Take a detail, not a system.
- **Behance:** whole brand systems and case studies, the best place to see how an identity holds across
  applications. Trap: the hero slide is the best case; read to the end where the system is tested.
- **Mobbin and App Store screenshots:** shipped product screens with real constraints. Trap: the median of a
  category; use them for the Avoid group as often as for Steal.
- **Award sites (Awwwards, Godly, SiteInspire):** ambition and motion. Trap: effects that wouldn't survive a real
  content load or a phone.

**Rules:**
1. **Write the lesson before you close the tab**: one concrete sentence ("the price is the biggest type on the
   page"), not "nice vibe". A look-only ref with no lesson gets deleted.
2. **Tokens never come from a look-only image.** Palette tokens are sampled from real-world or licence-clean refs
   of the subject's world (`palette.py --image`). A look-only ref can teach palette *logic* ("one saturated field,
   everything else ink"), not hex values.
3. **Transform, don't trace.** The made piece must differ from every single ref in at least two of: structure
   (grid, composition), surface (palette, texture, type), subject. Side-by-side check at thumbnail size: if a stranger
   would call it the same layout, change the structure. Austin Kleon's gut check: if you met the maker in a stalled
   lift, would they shake your hand or punch you? (austinkleon.com, "Good theft vs. bad theft").
4. **Credit the maker** on the board and in the presentation, by name and link, even though nothing was copied.
   Never credit a reposting account.
5. **Look-only stays private.** It never goes on a public board (`board --public` drops it), into a repo, a
   prompt as a style reference for a sold asset, or a client deck without credit.
6. **Scroll past page one** (page one is the median), and put the clones you scrolled past into the Avoid group with
   a named failure.
7. **Logged-in sites only through the owner's own browser, look-only.** No bulk scraping, no session tokens.

## Variants

- **Direction board:** your 2-3 mockups, each next to the refs it came from, with the direction's name and one-line concept on top.
- **Trend board:** one trend, where it came from (named origin and date), 6-10 refs, how long it will last, and your twist for this brand.
- **System board (L jobs):** the logo, colour, type, image treatment, one UI screen, one social post and one physical item, all in one sheet, to prove the brand holds together across media.
