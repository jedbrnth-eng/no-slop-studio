# Sound for video

Sound is half of what makes a reel feel made by a person. A cut that feels abrupt in silence feels intended when a note starts on it; a card that lands without a sound looks weightless. Load this for any video, reel, motion piece or ad. Picture rules are in `references/motion-and-reels.md`.

You cannot hear. So every claim about sound in this studio comes from a measurement (loudness, peaks, onsets, a spectrogram) or from the owner's ears, never from "it sounds good". If the `earshot` skill is installed, use it to rank, trim and judge recordings and to check whether audio reads as real or synthesised; `real-sound` covers a full sound-design pipeline. Both are optional: the ffmpeg commands below work alone.

## 1. The bar

- **Every sound has a visible cause**, at a loudness that matches it: a caret blink whispers, the reveal hits. Once a class of action has a sound (every card landing), every instance gets it, at one level.
- **Real recordings over synthesised.** Code-made beeps, sine pings and noise sweeps are the audio version of AI slop. Use real recorded SFX; synthesise only when nothing real fits, and say so.
- **One palette.** One material family per film (paper + wood, glass + soft plastic, metal + air), one click voice, one keyboard, one music track.
- **The music carries the film.** Effects punctuate. The music's own events (drop, stop, re-entry) carry the big moments and most cuts.
- **Restraint.** Around 5 designed effects per 10 s in a product or launch film (measured norm across pro launch films, range 0-28); an edit-house explainer runs denser (1-2 per second) but stays one family. About 85% of hard cuts in pro films have no sound of their own.

## 2. Picture event to sound

| Picture | Sound (real source) | Sync point | Level |
|---|---|---|---|
| cursor moves, scrolls, progress bars, counters rolling | nothing | | music carries continuous motion |
| click or tap | one real click for the whole film (mouse, trackpad, glass tap) | the press frame, 10-30 ms early | same level every time |
| typing | sliced real keyboard, one board per film; space/return deeper | each sounded key; max ~12 keys/s | most on-screen typing in pro films is silent |
| card, chip, badge appears | soft real pop or tick (cork, wood block, plastic click) | ~50% of its travel / the landing frame | a run climbs in pitch (+1..+3 semitones) |
| counter locks on a value | one tick on the final value | the lock frame | ~8 dB under the music |
| camera whip, zoom, big move | real swish (stick, cloth, air past the mic) | its loudest moment on the velocity peak | about 2 per film, never on every cut |
| tension into a reveal | cymbal roll, orchestral swell, or the music's own build | ends on the hit or 30-250 ms before it | never a crash cymbal on the hit |
| hero reveal | the music's drop on the frame; optionally one real impact (drum, kick, felt sub) | contact / cut frame | the loudest moment of the film |
| logo / end mark | music stops or filters down, 0.2-0.7 s near-silence, one soft tuned note in the track's key | the frame the mark becomes readable | well under the peak; tail to silence |

**Placing hits:** on the landing frame, not the start of the tween. With an `expo.out` ease most of the travel happens in the first 30% of the duration; with `back.out` the element first reaches its spot at about 45%. Snapshot the frame if unsure.

**Variation without randomness:** a repeated action draws from 4+ takes, never the same one twice in a row, with ±1-2 dB level jitter. Pitch: vary the take, not the pitch (real keyboards don't change pitch per key). One sample machine-gunned on every event is the second-fastest cheap tell after synthesised tones.

## 3. Music

**Pick music for the structure, not the mood word.** The track needs a shape that fits the film: an intro you can open on, a groove, a break or stop around 40-80% of the runtime, a drop for the reveal, and an ending (a ring-out or a button). Steady tempo, instrumental under speech, professionally mastered. Calm brand: 80-100 BPM. Tech and energetic: 100-130. Speed comes from the cutting, not the BPM.

**Avoid:** vocals under narration, corporate ukulele and whistling, trailer braams on a product film, lo-fi hiss as "texture", the three tracks everyone used last year.

**On the platform vs baked in.** For organic Instagram/TikTok posts, the trending-but-not-mainstream track from the app's own library, attached in the app, is licensed and discoverable; a song baked into the file shows as "original audio" and can be muted on a claim. Post a master with SFX only, and note the song and its in-point for the person posting. For ads, the web, YouTube and anything commercial, bake in a track whose licence you have read (below). Meta's Reels ads guide rules out licensed music in ads: use original audio or Meta Sound Collection.

**Editing music to picture:**
- Build the picture on the music's grid: at 4/4, one bar = `240 / BPM` seconds (120 BPM = 2.0 s). Section changes on bar lines; the hero frame on the drop's downbeat.
- Cut music on downbeats, with splices that keep the harmony (same chord, or V into I). Shorten by removing whole bars or phrases, never mid-bar.
- Stretch tempo only when it's off by more than ~0.2%, and by at most ~6%. Never `atempo` a voice to fit picture: re-time the picture instead.
- Find the drop: an RMS curve in 0.1 s steps shows it as the jump after the quietest bar. Tempo estimators often report double time on hip-hop; halve it and check the snare lands on the grid two minutes in.

## 4. Sourcing, licences

Read the licence on the item's own page, every time, and record it (title, author, URL, licence, date read) in `CREDITS.md`. Aggregator sites and search snippets are not the source. When two sources disagree, the strictest reading wins.

| Licence | Use in a commercial or branded video? |
|---|---|
| CC0, Public Domain | yes, no conditions |
| CC BY 4.0 | yes, with credit (title, author, source link, licence link, "edited") |
| CC BY 3.0 and older | with the same credit, after reading that version's attribution terms; `assets.py verify` rejects it by default, so log the manual check with `--allow` |
| CC BY-NC | no: branded and monetised posts are commercial |
| CC BY-ND | no: trimming and syncing to picture is a derivative |
| CC BY-SA | inspiration only: the whole film would have to be CC BY-SA |
| "free for personal use", "free with credit on social", no licence text, rips | no |

Where to look (checked 2026-12-11 unless marked):
- **SFX: Freesound** (freesound.org). Licence is per sound: CC0, Attribution, or Attribution-NonCommercial (Freesound FAQ). Prefer CC0; read the description for credit wording the author asks for.
- **SFX and music: Mixkit** (mixkit.co/license). Separate "Sound Effects Free License" and "Stock Music Free License" exist; terms as summarised by the real-sound skill: commercial video use without attribution, no redistributing raw files, no registering the result with Content ID (unverified: the licence text sits in a modal that didn't load in a scripted read; read it before use).
- **Music: Free Music Archive** (freemusicarchive.org). Most tracks are Creative Commons, chosen per track by the artist; FMA itself can't license anything, so the track page's licence is the only authority (FMA licence guide). Filter search to commercial-allowed licences. Many hip-hop and trap tracks are NC or ND. Track pages carry an "AI generated?" field: reject "Yes" if the brief wants human-made music (unverified on today's pages).
- **Music: YouTube Audio Library** (YouTube Studio > Audio library). YouTube says its tracks are copyright-safe on YouTube and won't be claimed through Content ID; Creative Commons tracks in it need the credit in the video description (support.google.com/youtube/answer/3376882). Treat the standard library licence as YouTube-only: use outside YouTube is not covered on that page.
- **Music: ccMixter** (dig.ccmixter.org). Credit is always required. Commercial use only for tracks whose download window shows the CC BY badge; otherwise non-commercial only (dig.ccmixter.org/faq).
- **Music and SFX: Pixabay.** The Pixabay Content License allows free commercial use without attribution, but forbids distributing the audio on its own (e.g. to music streaming services), and some tracks are registered in YouTube Content ID, so legal use can still draw a claim (unverified: pixabay.com sits behind a bot wall; summary from Pixabay's FAQ snippet and third-party write-ups). The site blocks scripted downloads; the owner downloads by hand.
- **Composer libraries with CC BY music**: the credit line on the composer's own page, used verbatim. Some register CC BY tracks with Content ID; warn the owner that a claim can arrive and is disputed by citing the licence.
- **House library first.** If the house file names a local, licence-checked SFX or music library, use it before searching the web.

## 5. Levels and mix

| Target | Value |
|---|---|
| Integrated loudness, social and web | **-14 LUFS** (±1.5 passes the gate) |
| True peak after the AAC encode | **<= -1 dBTP** |
| Loudness range for a film with an arc | 5-9 LU (1-2 LU = crushed, no drop) |
| Music under narration | ~12 LU below the voice, ducked under every word |
| Music alone with SFX on top | music around -18 LUFS, effects over it |
| Web page background or deck | -16 LUFS is calmer |

- The loudest moment sits on the drop or the reveal, at 30-60% of the runtime, not on the logo and not in the last 15%.
- Effects dry, mono and centred; only whooshes, risers, ambiences and music go wide. Low end under ~120 Hz mono; cut under 30 Hz.
- Keep the 2-6 kHz band from spiking above the music's own presence peaks: it hurts first on phone speakers.
- Intro: present from frame 0 but 5-12 LU under the body for the first 2-3 s; no fade over the first bar, no click on sample 0.

**Ducking** (music under voice), ffmpeg:
```
ffmpeg -i music.wav -i voice.wav -filter_complex \
 "[0:a][1:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[duck];\
  [duck][1:a]amix=inputs=2:normalize=0[mix]" -map "[mix]" mix.wav
```
Release 250-400 ms so the music breathes back between phrases rather than pumping. For SFX-only post masters, skip ducking and leave headroom for the song added in-app.

**Normalise** with a two-pass loudnorm: measure first (`loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json`), then apply with the measured values (`measured_I=...:measured_TP=...:measured_LRA=...:measured_thresh=...:offset=...:linear=true`). Target TP -1.5 in the mix so the AAC encode lands at or under -1.

## 6. Sync on onsets

- A sound's **onset** (where the main transient crosses half its local peak) goes on the contact frame: hits, clicks, pops, stamps, shutters, ticks. Whooshes put their **loudest moment** on the cut or the move's peak velocity. Risers put their **end** on (or just before) the hit. Beds start on their cut.
- Measure onsets, don't trust the file start: most SFX files have 5-80 ms before the transient. Trim leading silence, or offset placement by the measured onset.
- Tolerance: an accent reads in sync from about 45 ms early to 75 ms late. Earlier reads as "sound first"; later reads as lag. Move picture to the beat, not the sound off its cause.
- Compute cue times from the picture code or the edit decision list. Typed-in guesses land 8-11 frames off.
- Find a video's real cut times with `ffmpeg -i v.mp4 -vf "select='gt(scene,0.3)',showinfo" -f null -` and compare them to the music's beat times.

## 7. Listening and QA method

Agents check what they can measure; the owner checks taste.

1. **Loudness and peak:** `video_qa.py <video>` (integrated LUFS, true peak, LRA), or alone: `ffmpeg -i v.mp4 -af ebur128=peak=true -f null -`. Quote the numbers when reporting ("-14.1 LUFS, -1.6 dBTP, LRA 6.8").
2. **Shape per section:** short-term loudness should follow the energy curve (stop quietest, drop loudest). `ebur128` with `framelog=info` prints momentary and short-term values every 100 ms.
3. **Spectrogram:** `ffmpeg -i mix.wav -lavfi "showspectrumpic=s=1600x400:legend=0:scale=log:fscale=log" spec.png`. Vertical stripes are hits: they should line up with picture events, not pile into one second.
4. **Waveform under the contact sheet:** `ffmpeg -i v.mp4 -filter_complex "showwavespic=s=1600x200:split_channels=0" wave.png` next to `sheet.py v.mp4 --fps 2` shows dead air and sound-before-picture at a glance.
5. **Realness:** with earshot installed, `earshot realness` on each SFX trim; reject "likely synthesised" when the brief wants real sound. Without it, say that real-vs-synthetic was not checked.
6. **Phone check:** the owner listens once on a phone speaker and once on earbuds. Phone speakers drop everything under ~150 Hz: if the drop only works on sub-bass, add a mid-range layer.
7. **Silence check:** no audio stream, or integrated loudness under -50 LUFS, is a FAIL (muted videos are shown less).

## 8. Cheap tells

Code-synthesised beeps and sweeps. One sample machine-gunned. A whoosh on every cut. A boom on every logo. Sparkle sweeps standing in for "magic". Reverb on tiny UI sounds. Random pitch on typing. Music that ends mid-phrase. The loudest moment on the end card. A drop promised ("wait for it") with no measurable level jump after it.

## Sources

- `real-sound` skill (Claude): sound-design rules, launch-film norms, licence table, Freesound and Mixkit notes. Paraphrased.
- `earshot` skill and repo (MIT): listening workflow, realness, onset trims.
- `huashu-motion` (sound.md): composer mode, sync points, levels.
- Local companion skills for reels and music sourcing (not public): SFX library practice, trending audio, in-app music.
- Freesound FAQ (freesound.org/help/faq), Free Music Archive licence guide (freemusicarchive.org/License_Guide), ccMixter FAQ (dig.ccmixter.org/faq), YouTube Audio Library help (support.google.com/youtube/answer/3376882), Meta Ads Guide for Reels. Read 2026-12-11.
- Pixabay licence and FAQ (pixabay.com/service/license): blocked to scripted reads; summary unverified.
- EBU R128 / ITU-R BS.1770 loudness measurement as implemented in ffmpeg's `ebur128` and `loudnorm` filters.
