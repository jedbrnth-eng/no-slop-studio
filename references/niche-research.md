# Niche research (step 0, every job)

Before refs, boards or a single prompt: expand the owner's one-line ask into a real brief, research the niche, and
find the best work ever made in it. Then use that research for the idea, the script and copy, and the prompts, not
only for the look. Output: `jobs/<name>/RESEARCH.md` (template: `templates/RESEARCH.md`).

**Why it is mandatory.** An agent that starts from the one-line ask produces the median of everything it has seen:
the category cliché, the stock hook, the default prompt. A human designer at a good studio spends the first hours
learning the niche and looking at the best work in it, and that is most of the difference between their output and
ours. The owner's words: references are for "script and idea building, not just designing", and the research should
happen "every time before making designs". **The cost:** 15-30 minutes per job (5-10 on XS). That is cheap next to a
round the owner rejects as slop. Skip it only when the owner says to, and say in the report that you did.

## 1. Expand the ask into a brief

Take the owner's line ("logo for my coffee cart") and write what a strategist would ask, then answer it from what
you know and what you can find, flagging guesses:
- Who is it for, exactly (age, place, what they already buy), and where will they see it (street, phone, shelf)?
- What is the job of the piece: be remembered, be chosen over a named rival, be shared, be trusted?
- What is true and specific about this business that a competitor couldn't claim?
- What does "good" mean here: a named benchmark, a metric, or the owner's taste log?
Put the expanded brief at the top of `RESEARCH.md` and carry it into `BRIEF.md`. Ask the owner only the questions
you can't answer and that change the work (`SKILL.md` Hard limits: ask once).

## 2. Research the niche

- **Audience:** what they read, watch and buy; the language they use about the category (reviews, forums, comments).
- **Competitors:** 3-5 real ones, local and category leaders (`competitor-teardown.md` has the method).
- **Category codes:** the visual and verbal conventions everyone uses (coffee: kraft, beans, steam, script type).
  Codes aren't bad: some are what makes the category legible. Name which to keep and which are clichés to refuse.
- **Clichés:** the moves that make work read as "another one" (and as AI: `anti-slop.md`).

## 3. Find the highest-quality and most renowned work

Look for work juries and peers have praised, not page one of an inspo site (page one is the median).

| Kind of work | Where the renowned work is |
|---|---|
| Identity, logo, packaging | D&AD (Pencils), ADC Awards, TDC (Type Directors Club), Brand New (UnderConsideration) reviews and awards, Communication Arts annuals, Pentawards, Dieline Awards, named studios' case studies (Pentagram, Collins, DIA, Koto, Mucho, Studio Dumbar, Order) |
| Campaigns, posters, ads | Cannes Lions, D&AD, One Show, ADC, Communication Arts, Clio |
| Web, landing pages, product UI | Awwwards (Site of the Day/Year), FWA, CSS Design Awards, Behance featured, studio sites (Locomotive, Active Theory, Basic/Dept) |
| Type and lettering | TDC, Fonts In Use, foundry specimens |
| Reels, short video, scripts | most-praised pieces in the niche (top saves/shares by creators people in the niche name), Cannes Lions Social & Creator, Webby, D&AD Branded Content; creators' own breakdowns of why a piece worked |
| Illustration, 3D | ADC, Communication Arts Illustration Annual, 3D World features, named artists' studios |

Rules:
- **Link every work and write one line on WHY it is good**, specific enough to copy the method: "Collins' Mailchimp:
  the wink-mark keeps a mascot's warmth at 16 px" not "great branding".
- **Range of domains.** The best idea often comes from next door: a coffee brand learns from a record label or a
  railway signage system. M/L jobs need >= 8 works from >= 3 distinct domains (e.g. the niche itself, an adjacent
  category, a different medium or era). S/XS jobs need >= 3 works.
- **Renowned beats viral.** An award, a jury, a respected publication or studio, or sustained peer praise counts.
  A big view count alone doesn't: virality rewards things other than craft.
- **For reels, add outliers.** Renowned work teaches craft; it doesn't show what a small account can reach.
  `studio.py outliers scan <account url>` ranks videos against their own account's median. Collect 20-30 and write the
  mechanic of each in one line, then look for what repeats. Keep them in their own list: they don't count toward
  Best work.
- **Look-only.** Renowned work is almost always copyrighted: study it, link it, never sample it or put it on a public
  board (`boards.md`, "Look-only inspo"; `style-from-reference.md`).
- Can't reach a site (wall, login)? Say so and use the next source; never invent a work, an award or a link.
  Every link in `RESEARCH.md` must be one you opened.

## 4. Use the research for more than the look

- **Idea.** Before writing the idea sentence (`art-direction.md`), read how 3 of the best works state theirs: what
  tension they hold, what single true fact they turn into a picture.
- **Script and copy.** Before writing a hook, headline or tagline, study how the top pieces structure theirs: the
  hook's first words, the length, the turn, where the payoff lands, what they leave unsaid. Write yours to that
  structure with our content. For reels, note the second the hook lands and the send trigger
  (`motion-and-reels.md`).
- **Prompt design.** Write image prompts from what makes the best refs work: name their medium, process, light,
  lens, palette logic and composition move (`prompt-craft.md`), never "in the style of" a living designer and never
  a pasted look-only ref.
- **Benchmark.** The strongest 2-3 works become the "refs it must beat" in the crit (`critique.md` line 11).

## 5. RESEARCH.md: required sections

Use exactly these section headings; `studio.py status` checks them:
- `## Best work`: the linked list, one line of why each, domain tagged (>= 8 works from >= 3 domains on M/L;
  >= 3 on S/XS).
- `## Insights`: what the best do that the median doesn't, 3-7 lines, each a move you could apply.
- `## How this brief uses it`: which insights this job applies to the idea, the copy/script, the prompts and the
  look, and which category codes it keeps or refuses.

The expanded brief and niche notes (audience, competitors, codes, clichés) go above these sections.

**The trade-off.** Research can become procrastination. Time-box it (15-30 minutes), stop when new finds stop
changing the insights, and make something. Research that doesn't change a decision in "How this brief uses it"
wasn't needed.
