# Directed AI video: the brief, the fix, the cut

For AI clips that must look filmed and hold one cast across shots: short films, story reels, memory or "impossible
world" pieces. Blank form: `templates/directed-video.md`. Before any paid run: `studio.py promptcheck`.

Where it comes from: a public four-hour build by the creator kaye.creatives (YouTube, 23 Dec 2026), her published
prompts and her free prompt skill, read in full on 2027-01-01 and rewritten here in our own words. Her view counts are
her own figures. The stream was sponsored by the video platform she used, so its tool praise is left out. We have not
yet run a paid clip with this form: treat it as a strong starting method and log what your own takes show.

## 1. Order of work

1. **Idea and story in five lines**, no prompts yet. List the cast, places and props it needs.
2. **Cast sheets**, then **places**, then **video**. Anything that appears in two shots gets its own approved still. A
   place that exists only in words changes at every cut; that is acceptable only for a one-off shot of 2-3 seconds.
3. **Prompt check**, then a cheap take (lowest resolution, or a flash model). Spend on the final only when the motion
   and the acting are right.
4. **Cut from the best parts of several takes** (section 5) before paying for another.

**Cast sheet:** one image, three panels on plain grey: face front, full body head to shoe, strict profile (add a 3/4 view if the camera moves around them). Same light
and outfit in all three. Swap the profile for a back view when most shots follow the person. State height and age, or
they drift between sheets. If one panel's face is off, cover that panel: the model can't tell which face is right.
**Place still:** empty of people, camera position stated, objects listed wall by wall and "nothing else", a clear patch
of floor where the cast will stand. When two places share something (a window seen from both sides), feed the first
still into the second and take only that thing.

## 2. The brief, in this order

| Part | What to write | What goes wrong without it |
|---|---|---|
| Header | ratio, length, number of shots, cut times | shots get merged into one take |
| Hard requirements | the 3-5 likeliest failures of this clip, each checkable on a frame | the one thing that mattered is buried in paragraph nine |
| Pictures | one job per reference, then "take nothing else" | the sheet's grey backdrop, pose or studio light leaks into the scene |
| Camera | who holds it, where, height, lens, move or no move | the smooth drifting push that marks a clip as generated |
| Light | only the source that is in the place; the person no brighter than what is next to them | a beauty-lit face pasted on a background |
| Shots | framing plus a test ("wrong if the sink is visible"), then timed beats, one event each | three things happen at once, or nothing does |
| Mechanism | which hand, which side of the glass, which way the door swings, what is hinged where | hands through glass, doors that fold |
| Performance | small and physical; hands stop, then the face changes | wide eyes, dropped jaw |
| Sound | the real sounds, and "no music" | a stock score baked under the edit |
| Last frame | exactly what it shows and where the subject sits | the next cut has nothing to match |
| Negative | this clip's specific failures | a stock list that costs length and fixes nothing |

- **Faces come from the picture, clothes from words.** List the real features once, while building or repairing the
  sheet. In the shot prompt write "the exact face and hair from @Image1" and stop: a second description competes with
  the picture. Describe the outfit every time, because it has to stay the same.
- **Write what the lens sees, not what the plot says.** Not "the house flies up" but "the view sinks past the window
  frame".
- **Give big things weight:** size in metres, what strains, what falls off, how slowly it starts.
- **Hide what the model can't hold.** Show the face in the steady shot and film fast action from behind.
- **Repeat continuity facts word for word** in every prompt that shows them.
- **Length has a ceiling.** Seedance 2.6 through the Lumina CLI takes 15,000 characters, and two of the source's own
  examples are longer than that. Consumer apps take far less: lead with the short version (`prompt-craft.md` §2).
- Brand, film and camera names: describe the thing instead. Some providers refuse them.

**One shot or several?** One shot, one action stays the rule for sport, stunts, and any model that ignores cut times.
Seedance 2.5/2.6 can hold several shots in one clip when the header says so and each shot has its own time range: the
source's film is a 3-shot and a 6-shot clip. Keep one event per beat either way.

## 3. What makes a generated shot look filmed

The operator is late: a move starts after the action, overshoots a little, settles. Light has one source and every
shadow agrees. Objects sit unevenly, not in a tidy row. Materials are named. The impossible part obeys the same
sun, distance and haze as the ordinary part. Nobody performs for the lens.

## 4. Fix one thing

1. Name the single fault with its timestamp. Leave what works alone.
2. Is it the prompt or the dice? One odd moment: run the same prompt once more. The same fault twice: fix the text.
3. Turn the fault into physical words: size, shape, where, when, caused by what. A picture that only explains the fault
   to you stays out of the generation.
4. Change only those lines: one requirement, one beat, the matching ban, and later shots if the detail lasts.
5. Keep every other sentence word for word, and save the whole prompt as the next version. A loose patch gets lost.
6. If a performance looks wrong, make it smaller. Her robot laughing out loud looked eerie; the same robot sitting
   still with a slight smile worked.

## 5. Cut from several takes

- Run the **same prompt on two models** when the scene needs both acting and likeness. In the source, one model acted
  better and lost the face, the other kept the face and moved stiffly. The final cut used both: the faithful model
  where the face is large, the livelier one where it is turned away or small.
- Grade and grain the pieces together afterwards, or the switch shows.
- **Bookend match cut:** end clip A on a centred close-up, start and end clip B on the same framing, then repeat
  3-4 s of A's close-up as the ending. Present, memory, present, from two clips.
- Generated effects that sound fake get replaced with recorded ones (`sound.md`).

## 6. Ideas that suit this medium

Something everyone knows, something impossible inside it, a real person, and a private wish. An ordinary door opens on
a valley. Checks:
- The ordinary part is truly boring. A magical room makes the magic behind the door worth nothing.
- Hold before the reveal, then one cut, on the beat.
- The viewer can picture themselves in it.
- It grows from a real memory. Ask the owner: what did you love as a kid, and how exactly did you do it? The exact
  detail is the picture.
- Find the mechanic with `studio.py outliers`, say it in one line with no nouns from the original, then rebuild it
  with your own subject. If the original's subject has to stay for it to work, it is a copy.
- Borrowing a famous character lends recognition and risk: not for anything sold or sponsored.
