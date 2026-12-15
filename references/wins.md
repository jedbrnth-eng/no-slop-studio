# Wins: what made the owner's 10/10s

The taste log records every reaction. This file keeps only the top ones: work the owner called a 10/10 (or
said the same in other words: "perfect", "one of the best you've made"). Each entry names the moves that made it
work, so the next job can start from them. It is the studio's best-practice file and is read in step 5 (the idea)
and step 7 (make).

## The 10/10 rule (every agent, every time)

When the owner calls a result a 10/10, before the turn ends:
1. **Freeze it.** The rated version is the baseline. Do not deploy a "fix round" over it (including fixes from an
   outside crit) unless the owner asks for those fixes. Park unrated work on a branch and say so. Fix only what
   the owner points at.
2. **Log it** in the house taste log: date, the work, link, their exact words.
3. **Extract the moves.** Add an entry below: the brief in one line, what was made, 3-8 moves that transfer to
   other jobs (method, not subject), what the crits said and where the owner disagreed, and any bug the owner
   still caught. Keep it generic: no private data, no client names the owner hasn't made public.
4. **Promote the moves.** If a move is new and general, also patch the reference it belongs in (`ui-craft.md`,
   `style-from-reference.md`, `finish-pass.md`...) or SKILL.md itself, in the same change. A win that only lives
   in this file teaches nothing to an agent that never opens it.
5. **Count it.** When two wins share a move, mark it **proven** here and make it a default in the loop.

## Proven moves (seen in 2+ wins)

None yet. Promote a move here when a second win repeats it.

## Wins

### 2026-12 · No-Slop Studio landing page (chalkboard XXII), first try

- **Brief:** a launch site for this skill, from one owner reference (a Chicano fine-line chalkboard drawing:
  white chalk on green slate, lace filigree, pinstripe halo, tears). "Make it look like the world's best team made it."
- **Made:** a one-page static site (Vite, Lenis, GSAP) on a green slate. The brand's own mascot (tarot card XXII,
  the fool refusing slop) is redrawn in that chalk method as the hero and draws itself on with a hatching mask. A
  crying lace eye stands over a "graveyard" of retired slop looks. Real showcase work is taped to the board, and
  the footer is a chalkboard you can draw on. Owner: "10/10 ... one of the best sites I've seen you make."
- **Moves that transfer:**
  1. **The owner's reference supplies the medium; the brand supplies the subject.** The mascot was redrawn in the
     reference's method, using the brand card as the generator's character reference. That gives continuity and
     novelty at once. The reference's sacred figures (a Madonna, crosses) were left out; the method carried the look
     (`style-from-reference.md`).
  2. **Commit the whole page to one material.** Everything lives on the slate: chalk type, chalk strike-throughs,
     a red-chalk X, masking tape on photos, a working chalkboard. One world, held from hero to footer.
  3. **Lift generated art onto the page's own surface.** Generate on the medium's native ground, then in code
     estimate the background (min filter + blur) and turn "brighter than the board" into alpha. The art then sits
     on the site's texture with no rectangle edge and no mismatched green (`ui-craft.md`).
  4. **Textures in code, palette from the hero.** Tileable slate dust, mottling and a chalk-fill mask were made
     from FFT noise, with no stock. Slate and chalk tokens were sampled from the generated hero; accents came from
     the brand book.
  5. **Copy written in the concept's world, facts from the repo only.** "Today's lesson", "In loving memory",
     "Homework", "Written on the board, honestly". Every claim, number and weak spot was quoted from the README and
     showcase notes, including the A/B briefs the skill lost.
  6. **Proof straight after the hero.** The real work came first, each piece with its own honest weak spot.
  7. **One signature interaction that is the medium itself.** The hero draws on once per visit and you can
     draw on the footer board. Both have reduced-motion fallbacks and a scripted flow test.
- **Crit vs owner:** an outside crit (Gemini) scored v1 about 3/5 (type 2, craft 2) and called the blackletter
  illegible and the tape repetitive. The owner rated the same v1 a 10/10. The crit fix round was parked on a
  branch, not shipped. Lesson: model crits find bugs; they don't decide taste.
- **Bug the owner still caught:** the SVG cross-out drew only halfway on iPhone. `pathLength="1"` together with
  `vector-effect: non-scaling-stroke` gives the wrong dash length in iOS Safari. Use dash lengths in user units
  (the path's real length, `getTotalLength()`) and test the animation in Playwright WebKit, not only Chromium.
