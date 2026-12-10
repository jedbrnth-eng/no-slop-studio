# Reproduce SOUR SOI

Files here: `label.html` (can label, flat file), `overlay.html` (on-screen type), `build_scene.py` (Blender scene +
animation, pure function of time), `mix.py` (sound), `assemble.sh` (composite, loudness, encode), `shoot.py`,
`render_overlay.py`, `kmeans.py` (palette sampling from refs). Fonts: `fonts/Kanit` (OFL).

Put these in one folder with `assets/` and `audio/` beside them, then:

```
uv run scripts/assets.py polyhaven get studio_small_03 --res 1k --out assets/
uv run scripts/assets.py ambientcg get Paper005 --res 2K-JPG --out assets/
# audio/: Freesound HQ previews 572781 (music), 244100, 349702, 140461 (SFX), all CC0, saved as <id>.mp3
uv run shoot.py label.html label.png 4096 2058
blender -b --factory-startup -P build_scene.py -- --out frames --samples 32     # ~7-8 min on Apple Silicon
uv run render_overlay.py overlay 30 14
uv run mix.py
bash assemble.sh                                                                  # -> ../out/reel.mp4
```

Beat sheet (120 BPM, bar 2.0 s, 30 fps):

| t (s) | picture | type | sound |
|---|---|---|---|
| 0.0-2.4 | pod swings on its stem (already moving), tug at 1.0 cracks the seam | "what's in the **pod?**" | music low-passed, ~8 LU under |
| 2.0-4.0 | tugs on 2.0 and 3.0, bigger each time | "sour, sticky, **stubborn.**" | paper takes on each tug, rising |
| 4.0-5.2 | setback: halves crack 28°, can glimpsed, snap shut at 5.0 | "nope. **too sticky.**" | crack tear, snap |
| 5.2-6.0 | hold, near-still | none | music stops at 5.5 |
| 6.0 | DROP: halves burst out, can spins, camera pushes in | | full band + paper rip (loudest) |
| 6.5-9.3 | can turns one revolution, settles front-on | "sparkling **tamarind**" + facts | groove |
| 9.3-12.7 | chili-salt paper flakes fall past the can | "for the friend who **salts their fruit.**" (send trigger) | groove |
| 12.8-14.0 | pull back, halves close, swing resumes = frame 0 | hook slip returns at 13.55 | filter closes, soft paper tap at 13.86 |
