# Art direction: the idea before the style

Load this at step 5 of the loop, after the board and before any direction is written. It is the step that
separates a studio from a template: deciding what the piece *says* before deciding what it *looks like*.

Why it has to be a step of its own: a model left alone samples from the centre of everything it has seen.
Anthropic's own team calls this distributional convergence: safe choices dominate the training data, so without
direction the output lands on Inter, a purple gradient and minimal motion (claude.com, "Improving frontend design
through Skills", 2025). Style words don't fix it ("clean", "modern", "premium" are already inside the average).
An idea does, because an idea rules things out.

Real studios work the same way. Michael Bierut describes the idea arriving first and the strategic justification
being worked out after, so the client can be persuaded without relying on taste (Design Observer, via kottke.org,
2006). Paula Scher drew the Citi mark on a napkin in a meeting and said it was "done in a second and 34 years": the
sketch is fast because the looking took decades (The Marginalian, 2010). Sagmeister's studio hung a "Style = Fart"
sign for years to stop themselves dressing up an empty idea (AIGA; Ad Age). The point for an agent: research
(steps 3-4) is the 34 years, the idea is the second, and the style comes last.

## 1. The idea sheet

Write this into `DIRECTIONS.md` above the directions (or at the top of each direction when they come from different
ideas). Every line is checkable; a line you can't fill is the next thing to work on, not something to skip.

```
Idea:      <one sentence you can see in the work, with a verb or a noun only this subject has>
Tension:   <the two things the work holds at once: "<A> but <B>">
World:     <the place, object or ritual the look comes from, with the ref number>
Rut:       <what the category always ships> / <its predictable opposite>
Signature: <the one element only this piece would have>
Spend:     <the one place the boldness goes; everything else is quiet>
Tests:     only-us PASS · opposite PASS · name-removed PASS · mirror PASS · first-palette-spent PASS
```

### The idea line

- One sentence, under about 15 words, that names what the piece *does*, not how it looks. "The lyrics are the
  interface", "the enamel lunch carrier is the product's grandparent", "every price is painted by hand".
- It must be visible: point at the pixel that carries it. If you can't, it's a slogan, not an idea.
- No adjectives doing the work. "A bold, premium, modern identity" has no idea in it.

### The tension line

Work people remember usually holds two things that pull against each other: serious but funny, cheap but proud,
technical but warm, old object in a new job. Scher's phrase for one version of it is "serious, not solemn". Write it
as "A but B". A piece with no tension resolves to the median, because the median is what you get when nothing pulls.

Examples: "a clinical spec sheet, but for a lunchbox"; "a night-market sign, but for a bank"; "a toy, but it
survives a drop test". The tension tells every later decision which side to favour where.

### The world line

Before any palette or face, list **seven** concrete things from the audience's world: objects, places, rituals,
publications, signage, uniforms, packaging, the interfaces they already read daily. One line each on why it
resonates and how it looks (ground, main colours, type voice, the one detail that makes it recognisable). Order them
by resonance.

- If more than three of the seven come from one material family (all paper, all neon, all metal), you stopped at
  the most obvious artefact. Keep digging until the list spans at least three families.
- Ask what the thing would look like as a physical object, and what its world looked like before the web.
- For a tool people *operate*, don't take the look from the tool itself (a terminal for a dev tool, a cockpit for a
  dashboard). It comes back as a costume of that tool.
- The pick goes into `brand-craft.md` step 4 (the real-world object) when the job is a brand.

(Method adapted from impeccable's new-work flow and interface-design's product-domain exploration.)

### The rut line

Name the page, pack, poster or reel this category always ships, and its predictable opposite. Both are the rut. "Dev
tool: dark page, mono labels, code block hero. Opposite: playful pastel with a mascot." Neither may be a direction
unless the brief pins it. Add both to the board's Avoid group.

### Signature and spend

- **Signature:** one element, visual, structural or behavioural, that could only exist for this subject. A live
  route line for a delivery app, keycaps for a keyboard tool, a hand-painted numeral for a market stall. One, used
  consistently, not five.
- **Spend:** the one place the boldness goes (the hero image, the type, one colour field, one motion moment).
  Everything around it stays disciplined. Before calling a direction done, take one thing off (Chanel's "remove one
  accessory", quoted in Anthropic's frontend-design skill).

## 2. The five tests (run on every direction, write the result)

1. **Only-us test.** Replace the brand name in the concept line, headline and hero with the nearest competitor's.
   If it still reads true, it isn't an idea yet. Rewrite with a noun, object or fact only this subject has. Same
   test for positioning lines in `brand-craft.md` ("if a competitor could sign it, it isn't positioning").
2. **Opposite test.** Flip the claim. "We make quality work" flips to "we make bad work": nobody would say that, so
   the original says nothing. "Only aluminium, runs under 500" flips to "any material, any volume": a real
   alternative, so the original is a position (dropup.com, "If your competitor could say it").
3. **Name-removed test.** Show the direction (palette swatches, type specimen, one layout) with every name and logo
   removed. Could a stranger guess what it's for? If not, the look came from habit (interface-design).
4. **Mirror test.** Would a neighbouring brief (same category, different client) get this exact combination of
   palette, type and layout? Would another model given the same prompt make substantially the same thing? If yes,
   change at least one decision and say which (hallmark; interface-design).
5. **First-palette-spent test.** The first palette, face and layout that came to mind are the model's prior. Write
   them down, then treat them as spent: the direction may only use them if a Steal ref independently argues for
   them. Models land on cream + serif + clay for anything "warm", "bookish" or "premium" even when nothing asked for
   it (impeccable's measured rendition prior; our own SAMCHAN v1 did exactly this, see `anti-slop.md`).

A direction that fails any test is rewritten before anything is made. Write the result line as
`Tests: only-us PASS · opposite PASS · name-removed FAIL (reads as any coffee brand) -> rewritten`.

## 3. Decisions the idea forces

Once the idea and world are set, these follow from them rather than from taste:

- **Light or dark.** Write one sentence of physical scene: who uses this, where, under what light. "A grower
  checking a reading at 2 am in a tent lit by grow LEDs" forces dark; "a cook reading a recipe by a kitchen window"
  forces light. Dark is never a default for "premium" or "tech" (impeccable).
- **Colour strategy, before colours.** Pick one and say why (impeccable):
  - *Restrained:* neutrals tinted from the world plus one accent with a job. Default for screens people operate or read.
  - *Committed:* one saturated colour owns 30-60% of the surface.
  - *Full palette:* 3-4 named roles, each with a job.
  - *Drenched:* the surface is the colour.
  Persuade and poster work can take the bolder strategies. Then sample the actual colours from the world's refs
  (`palette.py --image`), each token citing its ref.
- **Type voice.** Name the voice as a physical thing ("the stamp on a paper bread bag", "a 1970s train timetable"),
  then pick faces with `type-library.md`. A subject association is never enough on its own (books don't need a
  serif, code doesn't need a mono).
- **Token names.** Name tokens after the world, not the template: `--enamel`, `--chipped-black`, `--rim-cobalt` say
  what product this is; `--gray-700` and `--surface-2` say nothing (interface-design).
- **The hero stage.** Decide what fills the first frame: a field, a subject on a field, or the field alone, and how
  they relate (shadow only, glow, reflection). Never fake a physical product in CSS or with a generic blob; hold the
  slot with a real render or photo, or leave a labelled placeholder (hue's hero-stage rule).

## 4. Three routes means three ideas

The directions step needs 2-3 directions on M and 3 on L. Each one starts from a different idea sentence, not a
different colourway. Quick check: cover the palettes and read only the idea lines. If two say the same thing in
different words, merge them and find a third.

A useful spread, borrowed from how identity studios pitch: one route that is the most *literal* reading of the
world (the obvious object, done better than anyone), one that is *lateral* (an object from a neighbouring world
that carries the same meaning), and one that is *the risk* (the version the owner wouldn't have asked for). Spend at
most one route on the brief's own literal metaphor (impeccable).

## 5. Naming (when the job includes a name)

`brand-craft.md` §3 has the generation method and the screening table. Two rules from real failures:

- **Native-meaning check in every market language, by a native speaker, logged.** Collisions happen in a language
  the team doesn't speak, so attention doesn't catch them: Honda's planned "Fitta" was renamed Jazz before the
  Nordic launch, Mitsubishi sells the Pajero as Montero in Spanish-speaking markets, and IKEA adjusted Swedish
  product names before its 2012 Bangkok launch because some read as slang in Thai (namingstudio.ai, "10 product
  naming fails", with press sources). The Chevrolet Nova "no va" story is a myth (Snopes, same source): don't use it
  as an example.
- **Check the regional and political reading, and recheck before launch.** Kia's "Provo" cleared language checks and
  still collided with a street name for the Provisional IRA in the UK and Ireland; "Isis Wallet" was fine at launch
  and became unusable later (same source). A name's screen has a shelf life: date it.

The full protocol (who checks, what they check, what to log) is in `localisation.md` §1.

## 6. Worked example: how SAMCHAN's idea changed

- **v1 idea (failed):** "the product is the poster, labelled like a catalogue page". That is a layout, not an
  idea: no tension, no only-us noun. So the style came from habit: a paper field that no ref supplied, a rust serif
  numeral, mono micro-caps. The owner called it "a bit Claude like" on sight. The model's own crit had scored
  colour 5.
- **v2 idea:** "the tiffin wears Bangkok taxi paint, and the poster wears the taxi livery". Tension: *a kitchen
  heirloom, but dressed like the street*. World: taxi livery (ref 41), taxi pink (ref 40), benjarong cobalt
  (ref 43). Signature: the livery's green-yellow split falls exactly on the middle rim. Only-us: it only makes sense
  in Bangkok. Every token now cites a ref, and the house-default signal went to 0%.
- **v3:** a cross-family crit then found what the maker missed: สามชั้น reads as หมูสามชั้น (pork belly) to every
  Thai reader, and the English line was carrying the message while Thai was garnish. A native-reader pass
  (`localisation.md`) would have caught both before the render.

The lesson: when the crit says "colour", the fault is often in the idea line. Fix the sentence, then the swatches.

## Sources

- Anthropic, "Improving frontend design through Skills" (distributional convergence):
  https://claude.com/resources/articles/improving-frontend-design-through-skills
- Anthropic frontend-design skill (plan, then review the plan against the brief; spend boldness in one place):
  https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md
- Michael Bierut on his process, quoted at https://kottke.org/06/09/how-design-works
- Paula Scher on the Citi napkin: https://themarginalian.org/2010/11/19/paula-scher-on-combinatorial-creativity
- Stefan Sagmeister, "Style = Fart": https://aiga.org/stefan-sagmeister-style-fart-language and
  http://adage.com/article/news/s-style-content-stefan-sagmeister/92758 (search snippets; AIGA blocked scripted fetch)
- Positioning swap and opposite tests: https://www.dropup.com/blog/competitor-could-say-it-positioning
- Naming failures with press sources: https://namingstudio.ai/en/insights/10-product-naming-fails
- Paraphrased from local companion skills (licences in their repos): impeccable `reference/new-work.md`
  (seven-candidate world list, rut and opposite, colour strategies, physical-scene sentence, rendition prior;
  github.com/pbakaus/impeccable, Apache-2.0), interface-design (domain exploration, signature, token names,
  name-removed test; github.com/Dammyjay93/interface-design), hallmark (mirror test; github.com/Nutlope/hallmark),
  hue (hero stage; github.com/dominikmartn/hue), unslop (five-line direction; Damir Sokolovsky, CC BY 4.0).
- SAMCHAN example: `docs/showcase/samchan/DIRECTIONS.md` and `CRIT.md` in this repo.
