# Motion, reels and video

The playbook for social posts, reels and short video, motion graphics, video ads, carousels and thumbnails. Load it for any job where something moves or sits in a feed. Sound has its own file: `references/sound.md`.

The two scripts that keep you honest:
- `scripts/sheet.py`: contact sheets. You cannot watch a video, so you read it as a grid of timestamped frames. Sheet every render before you judge it.
- `scripts/video_qa.py`: the export gate (size, aspect, fps, duration, audio, loudness, true peak, letterbox, black open, frozen frames, frame-0 text). Any FAIL blocks.

If installed, these companion skills go deeper: `social-reel-production` (reel hub and reach playbook), `huashu-motion` (HTML+GSAP films rendered frame by frame), `rossark-motion-skill` (calm character and illustration motion), `real-sound` and `earshot` (sound). Everything below works without them.

---

## 1. Reach mechanics: what the feed rewards

A reel is judged in the first 3 seconds and then by whether people send it. Design for that order.

**What the platforms say.** Instagram's Reel insights list what affects views in order: skip rate, share rate, like rate, save rate, repost rate, comment rate (as reported from the in-app insights screen and by Socialinsider, 2026). Skip rate is the share of viewers who swipe away inside the first 3 s. Adam Mosseri has named watch time, likes and sends as the top three signals, with **sends per reach** weighing most for reaching non-followers. Watch time is compared against reels of the same length, so a tight 12 s reel people rewatch beats a 40 s reel with a dead middle. Instagram says it shows less of: low-resolution or watermarked reels, muted reels, reels with borders, reels that are mostly text, and reposts of content already on the platform. (Signals as reported in Social Media Today, Jan 2025, and creator write-ups in 2026; Meta labels skip rate "estimated".)

What each signal needs from the edit:

| Signal | Lives in | What to build |
|---|---|---|
| Skip rate | frames 0-90 (first 3 s) | the strongest picture on frame 0, already moving; a hook that plants one question |
| Sends | the idea itself | a named send trigger (below) |
| Likes | the last 2 s | the payoff on the drop; end on the best moment, not an end card |
| Saves | a pause-worthy stretch | steps, settings, a list, a recipe, held long enough to screenshot |
| Watch time | the middle | something new every 3-5 s; cut 20% after the first cut feels done |
| Rewatches | the seam | the last frame flows into frame 0 |

### The hook is a question plus a payoff timestamp

After 1-3 seconds the viewer must be asking one specific question in their head: "where does he land?", "what is it going to be?", "can she do it in an hour?". The question is the hook; the answer is the payoff, held back until the end or the drop.

Write both into the brief as literal lines:
```
Q: does the $8 lamp survive the drop test?      (under 10 words, or there is no hook)
A: at 0:21, it lands, still lit                  (in the last third, on the music's drop)
```
Ways to plant the question: an action caught mid-motion with an unknown landing, a project with the end result hidden, a stated stake ("not leaving until..."), or the question said outright. The payoff must answer the question on screen. An unanswered or weak answer reads as bait and kills likes and sends. Mid-video re-hooks add small questions; they never give away the main answer early.

Frame-0 rules:
- Picture first, words second. The first frame is the most interesting image in the reel, fully formed: no fade-in, no black, no logo, no title card. `video_qa.py` FAILs a black open.
- Something changes before 1.5 s. A slow push on a still in the first 3 s reads as a slideshow.
- Hook text: 5 words or fewer, readable in 0.5-1 s, inside the safe zone, never over a face.
- Jargon loses the opening. Show the thing happening; put the product term in the caption.
- Sound starts on frame 0. No silent lead-in.

### The send trigger

People forward a reel when it says something about them or the friend they send it to. Name one in the brief, with the second where it lands. No trigger means the reel is a product demo; fix the concept before polishing.

| Trigger | Example shape |
|---|---|
| Tag-a-friend identity | "for the friend who still buys disposable cameras" |
| Useful to someone else | a tool, a trick, a price, a place their friend needs |
| "You have to see this" | one true, surprising reveal or before/after |
| Niche inside joke | specificity a small group recognises instantly |

No rage-bait and no debate starters: they buy comments and cost trust.

### The loop

End on the payoff, then let the last frame lead into frame 0 (matching position, colour or motion). Keep transitions and flashes in the last frames only: a transition's decay carried into frame 0 looks like a glitch on first play. Test the seam with `sheet.py <video> --fps native --start <dur-0.2>` plus a tile of frames 0-6.

Loop rules (the seam fails in one of six places: subject position, camera angle, motion direction, light, background, audio; CapCut's loop guide):
1. **Decide the last frame before the first shot.** It either matches frame 0, hides the reset (a hand passes the lens, a whip pan, an object crosses), or gives a story reason to restart (the plate empties, the bite leaves frame).
2. **Motion points back.** The final action travels toward the opening one: a can rotates back to its starting angle, a scroll returns to the first screen.
3. **Sound loops too.** No hard music ending, no clipped breath, no click at the seam; the bar at the end leads into the bar at frame 0.
4. **Captions don't linger.** The last caption is gone before the seam unless it also belongs on frame 0.
5. **Judge it played 3-4 times in a row**, not once: the first play shows whether it's interesting, the second and third show whether the seam is noticeable.

### Hooks: test openings, not whole videos

When a concept is strong, cut 2-3 different openings and post them as separate trial reels (Instagram trial reels go to non-followers first). Different openings are different reels; never post the identical file twice.

---

## 2. Story: the 5-beat arc

Any reel that tells a story (a challenge, a build, a trip, a launch) needs the middle, not only hook + payoff. The arc is compressed three-act structure:

| Beat | Where (30-60 s reel) | Job | Failure if missing |
|---|---|---|---|
| 1. Hook | 0-3 s | a goal or conflict, phrased as the Q the video will answer | swipe |
| 2. Confirmation | right after | make the stakes real: show why it might fail | the 5-10 s drop-off (about half of viewers leave here) |
| 3. Setback | ~halfway | one small, concrete thing goes wrong | the middle sags; it becomes a list of events |
| 4. Climax | last third | a near miss first, then the reveal that answers Q | no payoff, no likes |
| 5. Resolution | last 3-10 s | celebrate or one CTA; loop into frame 0 | a long outro kills the rewatch |

Script gate (check before any render or voiceover):
1. Can the hook be written as one question, and does the climax answer exactly that question?
2. Is there a line or shot where the outcome genuinely looks in doubt? Name it.
3. Is there one concrete setback? Name it and its timestamp. Small and specific beats big and vague.
4. Is there a near miss right before the reveal?
5. Is the resolution under ~10 s?

A script missing beats 2 or 3 is a list of events: fix it before rendering.

For explainers without a story, use the same spine on information: a question, why it matters, the misconception (the setback), the answer, the one takeaway.

---

## 3. Beat sheets

Write the beat sheet before touching an editor. It is the reel's spec: the crew, the critique and the QA all check against it.

```
REEL: <name>   TARGET: reels 1080x1920, 22 s, 120 BPM (one bar = 2.0 s)
Q: can a $40 lamp light a whole room?       A: at 0:17 on the drop
SEND TRIGGER: useful-to-someone (renters with dark flats), lands 0:17-0:20
STYLE PACK: paper-white #F4F1EA, ink #16161A, accent signal-orange #FF5A1F on numbers only;
            display: <brand display face>, captions: <brand text face> 64 px

t        beat         picture                              type on screen        sound
0.0-1.0  hook         dark room, hand clicks lamp on (moving)  "one lamp. whole room?"  click on frame 0, music in
1.0-4.0  confirm      wide: room still dim in corners       -                      music bar 1-2
4.0-8.0  build        3 angles, cut on beats 4.0/6.0         "1,200 lumens"         tick on the number
8.0-10.0 setback      bulb flickers, dies                   -                      music stops 0.5 s
10.0-16  near miss    swap bulb, still dim                  "warm white was wrong"  riser 14-16
16.0-17  climax       DROP: room floods with light          -                      music drop on 16.0
17.0-20  payoff       slow push on the lit room             "$40, link in bio"      ring out
20.0-22  loop         lamp hand-click from frame 0's angle  -                      click matches frame 0
```

Rules the sheet must satisfy:
- Every graphic and every move is tied to a word or a beat. A move with no reason gets cut.
- One style pack for the whole edit: 1 display face, 1 text face, a base pair plus one accent with a named job.
- Cut points are listed as times, computed from the BPM (`bar = 240 / BPM` seconds at 4/4), not eyeballed.
- The loudest moment of the sound sits on the climax, not on the logo.

---

## 4. Platform specs and safe zones

Checked against the platforms' own pages on 2026-12-11 unless marked. Specs move: re-check anything a deliverable depends on.

| Placement | Export | Hard limits (source) | Notes |
|---|---|---|---|
| Instagram Reels | 1080x1920, 9:16, 30 fps, H.264, AAC | aspect 1.91:1 to 9:16; min 30 fps; min 720 px (help.instagram.com) | reels up to 3 min are recommendable to non-followers; longer = followers only (Mosseri, Jan 2025, as reported). Cover: 420x654 recommended (1:1.55) and can't be edited after upload (help.instagram.com) |
| Instagram Reels ads | 1440x2560, 9:16 | 0 s to 15 min, 4 GB, H.264, AAC 128 kbps+ (Meta Ads Guide) | no licensed music in ads: use original audio or Meta Sound Collection |
| TikTok | 1080x1920, 9:16, 30 fps | uploads up to 60 min on web (TikTok support, via third-party spec sheets, Nov 2026; unverified on TikTok's page, which blocked scripted access) | |
| YouTube Shorts | 1080x1920, 9:16 (square also counts) | square or vertical up to 3 min uploaded after 15 Oct 2024 = a Short; app uploads max 1080p (support.google.com) | Shorts thumbnail 2160x3840 recommended, min height 640 |
| Instagram feed | 1080x1350, 4:5 | | the profile grid shows a 3:4 crop; carousels can be 1080x1440 3:4 (third-party spec sheets, Nov 2026; unverified) |
| Instagram carousel | same size every slide | up to 20 photos/videos; one orientation for all; carousel videos are not reels (help.instagram.com) | |
| YouTube thumbnail | 3840x2160 recommended; 1280x720 is fine | min width 640; JPG/PNG; 50 MB desktop (support.google.com) | design it to read at 320 px wide |

**Safe zones (9:16).** Meta's guide for Reels: keep at least **14% at the top, 35% at the bottom and 6% on each side** free of text, logos and key elements, so the profile row, caption, buttons and taller phones don't cover them. On 1080x1920 that is a live area of x 65-1015, y 269-1248. TikTok and Shorts overlays sit in similar places (right-side button rail, bottom caption block); using Meta's numbers for all three is a safe default (TikTok's own zone unverified). `video_qa.py` warns when frame-0 text lands in these zones.

Composition inside the live area:
- Faces and hero objects in the upper-middle third (y ~300-1000), so the caption block never covers them.
- Hook text above the face or on the shirt, never on the mouth or eyes.
- Right edge: nothing important in the last 120 px (button rail).

**One master per aspect.** Re-compose each aspect natively from the source (a 16:9 YouTube cut is its own edit). Never letterbox a 16:9 into 9:16 or post a bordered file: `video_qa.py` FAILs letterbox and pillarbox bars. Export at least the target size; never upscale a low-res export to pass the gate.

**Export defaults** (ffmpeg): `-c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow -r 30 -c:a aac -b:a 192k -ar 48000 -movflags +faststart`. Constant frame rate (`-r 30` or `fps=30`) because variable rate from phone footage judders after the platform's re-encode.

---

## 5. Captions and on-screen type

Text in a reel has two jobs: the hook (seen once, must land in 1 s) and captions (carry speech for the ~majority who watch muted at first). Both use the brand's type, set in a real layout engine (HTML/CSS, Remotion, After Effects, libass with a real font file). Never ship the editor's default caption style, and never let an image or video model draw the letters.

**Placement, chosen shot by shot.**
- Off faces: below the chin on the shirt, or in clear sky/wall. Reframe the shot (a 1.1-1.2x crop centred below the face) when there's no room. Captions at the top land on hair.
- Inside the safe zone (section 4). Default baseline around y = 1150-1250 on 1080x1920, above the caption block.
- Over busy or bright footage, use a backing: a dark chip at ~75% opacity with a radius that matches the brand, or a soft shadow (not a hard 1 px stroke).

**Style: word-by-word vs line.**

| Style | Use when | Rules |
|---|---|---|
| Word-by-word (1-3 words at a time) | fast talking head, hype, narrator comedy | each chunk >= 0.25 s on screen; break on phrases, never mid-name; one key word per sentence gets the accent colour or a bigger size |
| Karaoke line (full line, active word lit) | tutorials, slower speech | max 2 lines, max ~32 characters per line; dim the rest to ~50% |
| Static line (subtitle) | long-form 16:9, interviews | 42 characters per line, 2 lines max |

**Reading time.** Hold any text at least `0.5 s + 0.3 s per word`, and a meme-dialogue line at least 1.5 s. A text a viewer can't finish reading is worse than none.

**Sizes on 1080x1920.** Hook 90-140 px display face; captions 56-72 px text face (cap height >= 40 px); labels and fine print >= 40 px. If it isn't legible on a phone at arm's length on the 540x960 sheet tile, it's too small.

**Mixed-type hero words.** A good editorial pattern: a small plain caption line with one key word set 4-8x bigger in a contrasting face (italic serif or heavy condensed caps), in the single accent colour. Use it for one word per beat, not every line.

**Fonts.** Default open fonts read as AI to trained eyes when used as display faces (Inter, Poppins, Montserrat, and Playfair as the hero). Pick a display face with character from a licence-clean source (OFL/Google Fonts, Fontshare's ITF Free Font License, Velvetyne, League of Moveable Type). If the house file names a local font library, use it first. Check the licence file for commercial use before shipping a sponsored or business post.

---

## 6. Motion grammar

Motion has a grammar like type has a scale. Decide it once per project and write it into the style pack.

### Easing

| Use | Curve | cubic-bezier | GSAP |
|---|---|---|---|
| Arrive / enter (default) | ease-out quint | `0.22, 1, 0.36, 1` | `power4.out` |
| Hard tech arrive, snaps, numbers | ease-out expo | `0.16, 1, 0.3, 1` | `expo.out` |
| Travel across frame, camera move A to B | ease-in-out quart | `0.76, 0, 0.24, 1` | `power3.inOut` |
| Calm travel (illustration, brand film) | ease-in-out (strong) | `0.77, 0, 0.175, 1` | `power3.inOut` |
| Leave / exit | ease-in quart | `0.5, 0, 0.75, 0` | `power3.in` |
| Physical objects only (a card dropped, a ball) | ease-out back | `0.34, 1.56, 0.64, 1` | `back.out(1.4)` |
| Endless loops, scrolling backgrounds, rotating gears | linear | `0, 0, 1, 1` | `none` |

Rules: one ease family per film for each job; springs and overshoot only on things that should feel physical; soft 0.6-0.8 s ease-in-outs on everything make a film sleepy. Exits are faster than entrances.

### Durations at 30 fps

| Move | Duration |
|---|---|
| UI element, chip, toast | 150-300 ms (5-9 frames) |
| Word or line entering | 250-500 ms; stagger 40-80 ms per word or letter group |
| Card or image entering | 400-700 ms |
| Camera push, pan, scale change | 0.8-2.0 s (a slow push can run the whole shot) |
| Flash / invert accent on a cut | 2-3 frames; never under ~100 ms for anything meant to be seen |
| Hold before a reveal | 0.5-1.0 s of near-stillness |
| Hold on the final mark | >= 1.5 s |

### Holds, cuts and density

- **Holds are composition.** Every element lands, then holds long enough to read (section 5 formula). Nothing moves for the sake of moving.
- **Cut on beats inside montage bursts**, within 1 frame (±33 ms at 30 fps). Outside bursts, cut on phrases and new information. A sound accent reads in sync from about 45 ms early to 75 ms late.
- **Entering shots arrive already moving** (a slight push or drift), so cuts feel continuous.
- **Density by stretch** (events per 4-beat bar: a cut, an element landing, a move starting, a new word): hook 2-4, build 2-4 rising, stop 0-1, peak 4-8, resolve 1-2. No stretch longer than about two bars without something new, unless it's a planned stop.
- **Max moves per 10 s** (craft caps, not platform rules): calm brand or footage reel, at most 3 camera moves and 1 transition effect; designed explainer, a visual change every 0.6-1.0 s but at most 4 camera moves; montage burst, one cut per beat for no more than 4-8 beats, then release.
- **Contrast between sections.** At every section change, change at least two of: shot scale (detail vs wide), speed, camera (still vs travelling), density (one object vs a grid), ground colour, music texture. Change all of them at the drop.
- **Energy curve.** Draw 0-10 per stretch before animating. Good shapes: hook within 3 s, climb in steps, a burst around 30-60% of the runtime, the hero moment on the strongest musical point, a short resolve. Flat at 4 with one hit at the end is the boring default.

### Kinetic type rules

1. One idea per screen. If two lines fight, the second waits.
2. Words enter on their spoken syllable (land the move on the word, so start it 0.2-0.4 s earlier).
3. Motion follows reading direction: left to right, top to bottom. Nothing reveals right-to-left in a Latin script without a reason.
4. Never scale type from 0; start at 85-95% with opacity, or mask-reveal it. Scale-from-zero reads as PowerPoint.
5. No per-letter bounce on body copy; reserve letter-level animation for 1-3 word hero moments.
6. Track and kern the hero type at its final size; animate positions, not letter-spacing, unless the brand asks.
7. Leave the text still once it's readable; micro-drift (1-2% scale over the shot) is fine, wobble is not.
8. Rotation of a hero word: 90° on purpose or 0°. Small random tilts (2-7°) on everything read as templated.

### 6b. Hook, pacing, beat and product scale (the checkable rules)

**Hook (first 3 s).**
- Frame 0 is a picture already in motion, and the viewer's question (`Q:`) is planted by 3 s (section 1).
- For an ad or product reel, the product or brand is on screen inside the first 3 s. TikTok's own guidance structures an ad as hook, body and close, with the hook first (TikTok Creative Codes); Meta's "3-second rule" asks for the key message or branding inside 3 s (as summarised from Meta's Reels guidance).
- Show the thing happening, not a title about it. A hook that is only text over a still is a slide.

**Pacing.**
- Something new every 3-5 s in the body (a cut, a reveal, a new word, a change of scale). A stretch longer than two bars with nothing new must be a planned stop.
- Change at least two of shot scale, speed, camera, density, ground colour and music texture at every section change (section 6).
- Cut 20% after the first cut feels done; then check the energy curve again.

**Edit on the beat, but emotion first.**
- Walter Murch ranks what a cut must serve: emotion, story, rhythm, eye trace, 2D screen plane, 3D space, in that order, and says not to give up a higher one for a lower one. A cut on the snare that breaks the moment is a bad cut (Murch, *In the Blink of an Eye*, as summarised by Mixider and Cut Daily).
- Default grid: cut on bars (one bar = `240 / BPM` s at 4/4: 2.0 s at 120 BPM), on two-bar phrases, and on section downbeats. A cut on every beat at 120 BPM is a shot every 0.5 s: use it only for montage bursts of 4-8 beats, then release.
- The best cut in the video goes on the first downbeat of the biggest section (the drop or chorus). Songs move in 4, 8 and 16 bar phrases; edit decisions follow them.
- At 128 or 140 BPM beats fall between frames, so place cuts by onset (`sound.md` §6) or by ear, not by a frame counter; a sound accent reads in sync from about 45 ms early to 75 ms late.
- Write the cut list as times computed from the BPM in the beat sheet, then check them against the track's measured onsets.

**Product and can scale.**
- **Hero shot:** the product fills about 40-70% of the frame height, label facing camera within about 15° of front, sharp, inside the safe zone. On the 540x960 sheet tile, brand, variant and size must read without zooming (the phone-size test).
- **One scale per edit.** The product is not a different apparent size in every shot by accident: plan scale changes (detail, hero, in-hand, in-world) as moves in the beat sheet.
- **Real-world anchors.** A can next to a hand, a glass, a table edge. A standard 330 ml can is about 115 mm tall and 66 mm across; a 12 oz US can about 122 mm (approximate; measure the real product). In hand, a can is roughly two-thirds of the hand's length. Products drift to toy or giant size in generated shots without these anchors (section 8, rule 5).
- **Label truth.** Mid-pour or tilted shots lose the label: keep a second upright pack in frame, or cut back to the hero within a beat. Droplets, garnish and hands never cover the brand or flavour name.
- **The product shown is the real product** (real pack, real render from the real dieline). A generated lookalike is a fake.

**Music (rule from the owner).** Music is picked from real niche research, never from a mood word: what the top creators in the same niche are using now, plus the platform's trending charts (`references/music-sourcing.md`, and `scripts/music.py` when present). The edit is cut to the track's measured beat grid. On organic posts the track is licensed by attaching it in-platform when posting (the master carries SFX only, with the song's in-point noted); ads and off-platform use need a licence you have read (`sound.md` §3-4).

### Illustration and character motion (calm style)

Nothing teleports: interpolate everything. One main action per scene plus 2-3 small idle loops (breathing 1-2% over 3-5 s, a blink every 3-4 s, sway 1.5-4° around a pivot). Tips and trailing parts move later and further (overlap). Repeated items get seeded, non-synchronised phases. Under ~100 ms flickers at 30 fps, so render at 60 fps when the motion is fine. If `rossark-motion-skill` is installed, use its engine and recipes.

---

## 7. Routes: which tool makes which video

| Job | Route | Why |
|---|---|---|
| Motion graphics, kinetic type, explainers, app promos, launch films (no footage, or footage as layers) | **HTML + CSS + GSAP rendered frame by frame**: seek the timeline to each frame time, screenshot headless, encode with ffmpeg. Tools: HyperFrames (HeyGen, Apache-2.0), `huashu-motion` if installed, or a 40-line Playwright loop | real type with real kerning, brand tokens straight from CSS, deterministic frames; GSAP is now free including its plugins (gsap.com) |
| Same, but React-shaped or data-driven batches (100 variants from a CSV) | **Remotion** | components + props; free for individuals and companies of up to 3 people, a company licence above that (remotion.dev/docs/license) |
| 3D product shots, stylised 3D shorts | **three.js** (inside Remotion or the HTML route) for stylised and real-time looks; **Blender** headless (`blender -b`) for photoreal materials and lighting | composite 3D under graphics in ffmpeg with frame-exact trims; real 3D beats generated video for product accuracy |
| B-roll, atmosphere, animating a real still | **AI video generator** (image-to-video from a real frame first; text-to-video only for atmosphere) | fast plates; never for the product UI, a real website, text or a real person's face you don't have rights to |
| Real footage: talking head, vlog, B-roll montage, retiming to a song | **ffmpeg** (trim, scale, `fps=30`, concat after normalising size/fps/SAR, overlays, `loudnorm`) or an NLE | scriptable, repeatable; keep the edit as a script so a re-cut is a re-run |
| Captured product footage (web app, game) | headless browser with a virtual clock (`page.clock`), one screenshot per frame, encode | perfectly smooth 30/60 fps regardless of machine speed; no screen-recording judder |

Frame-by-frame rendering rules (any code route):
- Every animated value is a pure function of time `t`. No `Date.now()`, no random per frame (seed randomness), no CSS transitions that run on wall-clock time.
- Load fonts before the first frame (`document.fonts.ready`) and verify the render didn't fall back to a system font: check a still at 100%.
- Render at the delivery size with device scale factor 1 (or 540x960 at DSF 2), JPEG q95 frames are much faster than PNG for long clips; encode with `-crf 16-18 -pix_fmt yuv420p`.
- Render a transparent overlay (`--transparent` / PNG sequence or ProRes 4444) when graphics go over footage, and composite in ffmpeg with `setpts=N/30/TB` on both inputs so frames stay aligned.
- Gate every new effect with a real render, not a still: a 2 fps sheet plus a native-fps tile across the effect.

---

## 8. AI video: prompting and QA

Generators are B-roll machines. They make atmosphere, animate real stills and fill shots you can't film. They do not make the product, the UI, the type or the face of a real person who hasn't consented.

**Prompt rules** (see `references/prompt-craft.md` section 3 for the shot-list format):
1. **One shot per prompt** is the default. Subject, one action, camera move with speed, lens, light, duration, and how the shot ends. Most models blend several shots into mush. Exception: Seedance 2.5/2.6 with the cut times in the header and a time range per shot. Anything with a cast or more than one clip uses the full brief in `directed-video.md`, checked with `studio.py promptcheck` before it is paid for.
2. **Keyframe first.** Make or pick the start frame as a still (cheap), lock composition, character and props on it, then animate it. The video copies the keyframe, including its mistakes, so fix them there.
3. **Every prop in the start frame.** Props invented mid-clip pop in from the edge, duplicate or float.
4. **One action per clip.** "Drops in" is one clip; "carves" is the next. Multi-action clips teleport the subject and pass it through geometry. With timed shots on Seedance 2.5/2.6 the unit is the beat: one event each; sport and stunts stay one action per clip.
5. **Scale anchors.** Give real sizes and put known objects in frame (people, doors, cars, bleachers). Without anchors, subjects render giant or toy-sized.
6. **Spell out the effect.** "Trippy" gives generic hyperspace lines; name the actual visuals. Avoid particle words like "dust motes", which often become smoke.
7. **No text, no logos, no brand names** in the prompt. Generators garble lettering and many refuse brand names outright; describe gear generically. Add titles in the edit.
8. **Time-coded beats** when the model accepts them ("0-1 s hold, 1-3 s slow push, 3 s hand enters frame left").
9. **Short prompt first** for consumer apps with prompt-length caps: ~300 characters, plus a ~130-character fallback.
10. **Wide-angle, not "fisheye"**, for action-cam looks: fisheye prompts draw a round vignette a 9:16 crop can't save.

**Character consistency.** Feed 2-3 clean reference photos (front, profile, 3/4) and list the visible features to make one approved sheet, then point every shot at that sheet; when one feature is wrong, edit the best keyframe ("change ONLY the hair") rather than rerolling. After a location change, restate where every character is.

**QA every clip at 8 fps.** `sheet.py clip.mp4 --fps 8` and list every defect with its timestamp before calling it clean: warped hands, limbs through objects, morphing faces, props appearing, text-like smears, physics breaks, watermark or badge corners. Artefacts cluster in the last 0.5-1 s, so trim tails. Regenerate the weakest shot, not the whole set, and first try to cut around it with the good seconds of another take (`directed-video.md` §5).

**Budget.** Several generators bill per second of output. Lock keyframes as images before spending video credits, estimate the run (shots x seconds x rate, plus one reroll for the weakest shot), and get the owner's yes before any paid run.

**Assembly.** Normalise every clip (`scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1`) before concat; cut AI clips to the music by finding the clip's key moment and setting the song's in-point so it lands on the drop. Label AI-generated content where the platform or law requires it.

**Watermarks.** Removing a generator's watermark may break its free-tier terms; say so in one line if the clip will be published, or use a plan that exports clean.

---

## 9. Carousels and thumbnails

### Carousels

A carousel is a sequence with a cover. Instagram allows up to 20 items, one orientation for all.
- **Slide 1 is a hook**, not a title page: the question or the most surprising image, readable in the 3:4 grid crop (keep key content inside the centre 1080x1350 even on a 1080x1440 slide).
- **One idea per slide**, a visible progression (numbers, a running diagram, a filling bar), and a payoff slide near the end. Last slide: the save-worthy summary or the single CTA.
- **Swipe continuity:** an element that crosses the slide edge (a line, a photo, a shape cut in half) pulls the thumb to the next slide.
- **Grid and margins:** 6% side margins minimum (~64 px on 1080), the same baseline grid on every slide, type never smaller than 36 px.
- Saves are the carousel's main signal; build for re-reading (steps, settings, comparisons).
- Export every slide at the same size; `sheet.py slides/ --cols 5` shows the run as a strip, which is how you judge rhythm across slides.

### Thumbnails and covers

- **Read at 320 px wide** (and at the profile-grid crop for reel covers). Test by viewing it downscaled; if the idea doesn't survive, simplify.
- One subject, one emotion or object, max 3-5 words of text, and a contrast step between subject and ground of at least 4.5:1 in luminance.
- The thumbnail promises the payoff the video delivers. A thumbnail that over-promises raises the skip rate.
- Faces: a real expression, eyes visible, not a stock-shocked open mouth.
- The reel cover is the frame that states the idea, not a random mid-frame; IG covers can't be edited after upload.
- Put text in the centre-safe area so YouTube's timestamp badge (bottom right) and progress bar don't cover it.

---

## 10. Pre-publish gate

Run this on every reel and video ad before calling it ready. Report the results in 5-8 lines with the deliverable.

1. `video_qa.py <file> --target reels --out qa/` exits 0 (no FAIL). WARNs are named and justified ("freeze 4.0-6.5 s is the planned reading hold").
2. `sheet.py <file> --fps 1` viewed: something changes every 3-5 s; no stray black, flashes or caption cuts.
3. Frame 0 viewed at full size: strongest picture, hook readable in under 1 s, inside the safe zone.
4. First 3 s tile (`--start 0 --end 3 --frames 10`): change before 1.5 s, sound from frame 0. Write the `Q:` a cold viewer asks and the `A:` timestamp.
5. Send trigger named, with where it lands.
6. Payoff on the drop or the last 2 s; loop seam tile checked.
7. Captions: brand type, off faces, every chunk held long enough.
8. Rights: every clip, track, font and SFX has a known licence in `CREDITS.md`; no third-party or editor watermark.
9. Post copy: the first caption line restates the hook in plain searchable words; a one-word question if any; at most 5 hashtags.

---

## 11. Anti-slop table for motion

| Slop | Why it reads as slop | Fix |
|---|---|---|
| Black or fade-in open, logo first | the skip decision happens in 1 s on nothing | open on the strongest moving frame |
| Hook text of 12 words on frame 0 | nobody reads it; looks like a slide | 5 words max, or say it and show it |
| Default editor captions (white Montserrat/Poppins, black stroke, centred on the face) | the most common template look | brand type, chip or shadow, placed off faces per shot |
| Every word bouncing, every line popping with overshoot | motion with no hierarchy | one hero moment per beat; plain entries for the rest |
| Zoom, whoosh and transition on every cut | noise; signals "edited by preset" | cap moves per 10 s; tie each to a beat or word; most cuts are plain |
| Soft 0.7 s ease-in-out on everything | sleepy, uniform, "AI promo" | hard ease-out for arrivals, speed contrast between sections |
| Scale-from-zero entries, spinning logo reveals | PowerPoint grammar | mask reveals, 90% to 100% with opacity, or a cut |
| Ken Burns push on stills for the whole reel | slideshow | real motion in the first 3 s; stills get one move with a reason |
| Letterboxed 16:9 inside 9:16, blurred-copy background fill | bordered video, recommended less | re-compose natively for each aspect |
| AI clip with warping hands, melting props, garbled signage | the instant AI tell | 8 fps QA, regenerate or cut; real footage for anything that matters |
| AI-generated UI, website or product in a promo | false claim and fake | real screen captures; AI only for atmosphere |
| Stock "tech" B-roll (glowing circuits, globe, hands on keyboard) | median filler | the product's real output, real people, real place |
| Flat energy with one hit at the end | no rhythm | energy curve with a burst near the middle and a stop before the drop |
| Text in the bottom 35% or under the button rail | covered by platform UI | inside the safe zone (section 4) |
| Synthesised whooshes and beeps | sounds like code | real recorded SFX (`references/sound.md`) |
| Long end card with logo and socials | kills the loop and likes | 1-2 s mark at most, or none; loop to frame 0 |
| Watermarks from editors or generators | recommended less, looks borrowed | clean export, or a plan that exports clean |

---

## Sources

- A local companion skill for reels (not public): reach playbook, 5-beat story arc (after Mino Lee's framework), editorial explainer study, AI video generator lessons, duality beat-flash notes. Paraphrased.
- `huashu-motion` (github.com/alchaincyf/huashu-motion): rhythm, energy curve, density per bar, montage bursts, grammar templates.
- `rossark-motion-skill` (MOTION.md): calm illustration motion principles, curves, durations.
- `claude-animated-shorts` (github.com/mromidev/claude-animated-shorts, MIT) and local companion skills (not public) for free AI video, 3D shorts and game capture: AI-clip workflow, 3D short pipeline, deterministic capture.
- Instagram Help Center: Reels size and aspect ratios (help.instagram.com/1038071743007909), carousels up to 20 items (help.instagram.com/269314186824048). Read 2026-12-11.
- Meta Ads Guide, Instagram Reels (facebook.com/business/ads-guide/update/video/instagram-reels): 1440x2560, 15 min, safe zone 14/35/6%. Read 2026-12-11.
- YouTube Help: three-minute Shorts (support.google.com/youtube/answer/15424877), custom thumbnails (answer/72431), Shorts (answer/10059070). Read 2026-12-11.
- Remotion licence (remotion.dev/docs/license), HyperFrames (github.com/heygen-com/hyperframes, Apache-2.0), GSAP 3.13 free announcement (gsap.com/blog/3-13). Checked via search 2026-12-11.
- Easing values: the standard Penner curves as published on easings.net.
- Social Media Today and Socialinsider (2025-2026) for Mosseri's ranking statements and skip-rate definitions, as cited in the reach playbook.
- Walter Murch's Rule of Six and beat arithmetic: Mixider, "How to cut video on the beat" (Oct 2026, https://mixider.com/blog/how-to-cut-video-on-the-beat); Cut Daily #104 (https://www.cut-daily.com/what-walter-really-meant-with-the-rule-of-six/).
- Loop seam points: CapCut, "Seamless loop videos: continuity techniques" (Jun 2026, https://capcut.com/create/seamless-loop-videos-continuity-techniques).
- Hook, body, close: TikTok Creative Codes (https://ads.tiktok.com/business/en-US/blog/creative-best-practices-top-performing-ads). Meta's 3-second rule as summarised in third-party ad guides (Meta's own page blocked scripted reads; unverified wording).
- Phone-size test and label truth for drinks: designerbox.ai, "Drink photography" (https://designerbox.ai/blog/drink-photography). Can dimensions are common industry sizes, approximate.
