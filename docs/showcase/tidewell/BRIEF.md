# Creative brief: tidewell (shipped name: SOUR SOI)

- **Size:** M (why: one new reel style and one new can label from zero; no existing brand system)
- **Brand:** Fictional Thai-made canned sparkling tamarind soda. Working name in the job ticket was TIDEWELL. Source of truth read: no house brand exists (house file is the example, so no taste log applies); `SHOWCASE_COMMON.md` is the governing brief.
- **Name test (done before any art):**
  - TIDEWELL: reads as an English seaside spring water. Nothing about tamarind, Thailand or sour. Rejected.
  - MAKHAM: the Thai word for tamarind. Honest, but a generic word nobody can own. Rejected.
  - SOUR SOI: the taste (tamarind is sour) plus where it is drunk (a soi is a Bangkok side street). Two short words, alliterative. Risk: non-Thai readers may say "soy"; the Thai line มะขามโซดา under it carries the meaning. **Picked.**
- **Audience:** 20-35 year-olds in Bangkok and Thai-food fans abroad, scrolling Instagram Reels / TikTok on a phone, sound on or off.
- **The one thing:** in the first second, a big cut-paper tamarind pod swinging on a rose field, with one question: what's in the pod?
- **Proposition:** the can is the seed: crack the stubborn, sticky tamarind pod and a can of sparkling tamarind is inside.
- **Aesthetic direction(s):** atlas 46 Paper-cut and collage (structure: Saul Bass cut-paper rhythm, layered paper with real shadows) with a Thai-market surface (palette from tamarind and wycinanki rose, loopless Kanit Thai type after atlas 38's type logic). Twist: the paper theatre is built and lit in Blender, and the can is real 3D aluminium inside it.
- **Mandatories:** product facts on screen and can: sparkling tamarind soda, 330 ml, Thai line มะขามโซดา (tamarind soda), made in Bangkok (fictional). No real third-party marks.
- **Constraints:** 1080x1920, 9:16, 30 fps, 12-18 s, H.264 + AAC, under 6 MB; Meta safe zones (top 14%, bottom 35%, sides 6%) for all type; -14 LUFS, <= -1 dBTP; total Blender render under ~25 min, native 1080x1920 render; no paid APIs; OFL fonts only; CC0/CC BY sound only.
- **Must NOT look like:** the craft-soda Dribbble median (bubble-letter wordmark, hands clinking cans on blue sky), purple/lime "groovy" gig poster (ref 29), logo-less can on black under a spotlight (ref 49), cream paper + terracotta + serif/mono (the Claude house look), AI violet gradients, Inter/Poppins/Montserrat.
- **Deliverables:** `out/reel.mp4` 1080x1920 H.264 <6 MB ~14 s; `out/hero.jpg` 3-frame strip; `out/sheet.jpg` contact sheet; `out/label.png` flat label art; Blender + build scripts in `make/`.
- **Acceptance:** studio status PASS, QA gate PASS, crit 4+ on every line, beat-the-ref line every round
- **Refs plan:** families: Wikimedia Commons, Openverse, Met Open Access. Hunt: real tamarind (pod form, pulp, shell colour, Thai market), real paper-cut (wycinanki, Reynders, silhouettes, collage dioramas), psychedelic/concert posters for type-fills-form, Thai hand-painted type, real aluminium cans. Look-only: Art of the Title (Bass), Dribbble soda cans, Are.na paper cut, Wes Wilson, Fonts In Use.
- **Tools route:** 3D: Blender 5.2 headless (procedural build, EEVEE); label + on-screen type: HTML/CSS + Playwright with Kanit (OFL); sound: CC0 Freesound recordings (music loop + SFX) mixed in ffmpeg; QA: studio.py qa / sheet.
- **Reel spine (v5, early burst, after the external crit asked three times for the payoff inside 3 s):**
  - Q: what's inside the tamarind pod? (planted on frame 0: the pod is already straining, Thai hook ในฝักมีอะไร?)
  - A: at 0:02.0 (public cut, CC0 loop's bar-1 downbeat) / 0:01.74 (owner draft, the song's drop): the pod bursts
    and the can is the seed
  - Setback: 0:01.5-0:02.0 the seam cracks, strings stretch, it squeezes shut for 3 frames, then the hit
  - Send trigger: แท็กเพื่อน สายจิ้มพริกเกลือ (tag your chili-salt friend) over chili and salt falling, 0:06.0-0:10.0
  - Loop: from 0:13.0 the camera pulls back and the halves swing shut over the can into frame 0
  - Music: cut to the measured grid (`music.py analyze`). Public: josefpres CC0 loop, 120 BPM. Owner draft: a
    trending Thai chart song (138 BPM), DRAFT only, the song attached in-app when posting (`out_v4/POSTING.md`)
- **Owner decisions needed:** (1) name: SOUR SOI over TIDEWELL (recommend SOUR SOI); (2) the Thai line มะขามโซดา needs a native reader before anything ships (recommend: owner checks it; it was not native-checked here).
