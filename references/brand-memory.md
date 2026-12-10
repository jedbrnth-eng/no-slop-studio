# Brand memory: how the studio remembers and reuses brands

The most common source of slop isn't a bad model. It's a wrong brand: an old palette from a stale note, the owner's personal look pasted onto a product, or a generic "modern SaaS" brand invented because nobody looked anything up. This file keeps the brand right.

## Three layers

1. **House file** (`house/HOUSE.md`, or the path in `NO_SLOP_HOUSE`). One page per owner: who they are, their brands and where each brand's source of truth lives, their taste log, banned looks, and tool routes. It's private, so it never goes in a public repo.
2. **Brand book per brand.** Every product gets its own brand, the way real companies do. If ten apps share one look, they blur together. Use the 12 sections below and keep a token file next to the book.
3. **Live tokens.** What actually shipped and is live is the truth. Books and notes are summaries that go stale.

When two layers disagree, the order is: live tokens, then the most recent dated decision in the taste log, then the brand book, then everything else. Say out loud which one you used.

## Derive brand facts from what shipped

1. Merged design PRs: `gh pr list -R <owner>/<repo> --state all --json number,title,state,mergedAt`. Merged PRs are approved directions; closed ones are rejected directions. Read both.
2. Tokens on main: `git show origin/main:<stylesheet>` and `grep -E '\-\-[a-z-]+:\s*#'`, plus the font imports in the layout file. Read stylesheets in load order, because a value a later file overrides isn't the brand.
3. Screenshot the live site or app at 1440x900 and 390x844, in 6-8 scroll steps (two common real viewports are enough to read the brand; build QA still checks 360, 390, 768 and 1440). Contact-sheet them, view the sheet and run `scripts/brand_check.py palette` on it. That confirms what actually renders.
4. Across many repos, sparse-clone only style files:
   `git clone -q --depth 1 --filter=blob:none --sparse <url> <dir> && git -C <dir> sparse-checkout set --no-cone '*.css' '*Theme*.swift' '*Color*.swift' '*tokens*' '*theme*' '/README.md' 'docs/brand/*'`

## Stale-brand check (run before every M or L job)

- Grep the house file's **Retired** list against every token you plan to use. A hit is a blocker.
- If the brand book's date is older than the newest merged design PR, the book is stale. Use the live tokens and note in your report that the book needs updating.
- Never paste a palette from a skill, an old prompt or memory into a brief. Paste it from the live source, with the path you read it from.

## Retiring a token

When the owner kills a colour, font or motif:
1. Add it to the house file's **Retired** list, with the date and their words.
2. Grep every brand book, note and skill for the hex value or font name. Strike it through and point to the new source.
3. Record it in the taste log. One leftover mention is enough for the next agent to bring it back.

## The 12-section brand book

Template: `templates/brand-book.md`. Ship a token file (`tokens.css`, `tokens.json` or `BrandColors.swift`) next to it.

1. **Core:** the promise, the audience, 3 words, and what it is NOT
2. **Name and logo:** construction, clear space, minimum size, misuse
3. **Colour:** hex values, usage ratios, light and dark modes, and a contrast table from `brand_check.py contrast`
4. **Type:** families with their licence (OFL, Apache-2.0, UFL or MIT (or a system font, or a licence the owner holds) for anything shipped), the scale, and pairing rules
5. **Imagery:** photo, illustration and 3D treatment, with 3 reference images
6. **Motion and sound:** easing curves, durations, signature moves, and what never moves
7. **Voice:** 5 example lines, plus words to use and words to avoid
8. **UI tokens:** radius, spacing, shadows (tinted and layered), icon set and weight
9. **Do and don't:** 6 of each, with images
10. **Differentiation:** competitors and sibling brands, and the CIEDE2000 distance from each
11. **Evolution:** what to keep and what to change, with effort sized S, M or L
12. **References:** the board and the credited refs

Rules for every brand: take the brand from the product's real world (a radio dial, a flight recorder, a grow tent, a casino chip), not from a SaaS template. Body text needs at least 4.5:1 contrast. No third-party marks.

## Many brands at once

For a portfolio of products, run the fan-out in `studio-scale.md`, with these extra rules:
- Give each worker 3 related brands, so one worker has to keep neighbouring brands apart.
- Put a **Taken** list in the COMMON brief: the hex values already used by other brands, the owner's personal accent, the retired list, and template violets.
- Afterwards, run `brand_check.py clash` over every brand's signature colour. A distance below 5 looks the same side by side, so flag it and move the unreleased brand first. A distance of 5 to 8 is acceptable when the fonts and motifs differ.
- Make one contact sheet of every board and view it, looking for duplicates, garbled text and template violet.
