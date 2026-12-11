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

Beat sheet (120 BPM, bar 2.0 s, 30 fps), v4 after three external crit rounds:

| t (s) | picture | type | sound |
|---|---|---|---|
| 0.0-4.0 | layered paper pod swings and strains on every beat from 0.5 s; tacky strings stretch across the seam on each tug | "what's in the **pod?**" / ในฝักมีอะไร? then "sour, sticky, **stubborn.**" | music low-passed; paper takes on the tugs |
| 4.0-5.2 | setback: halves crack 28 deg, strings stretch across pulp and seeds (no can yet), snap shut at 5.0 | "nope. **too sticky.**" | crack tear, snap |
| 5.2-6.0 | hold | none | music stops at 5.5 |
| 6.0 | DROP: halves burst, strings snap one by one, the can appears and spins; push-in to 7.5 | | full band + paper rip |
| 7.5 | torn-paper wipe (maroon) on the beat, hard cut to the tight can (58-61% of frame height) | "sparkling **tamarind**" + facts | paper slide |
| 8.5-10.75 | chili-salt paper flakes fall past the can | แท็กเพื่อน / สายจิ้ม**พริกเกลือ** + "for the friend who salts their fruit." | groove |
| 11.0 | wipe (pulp brown), end framing | end card: มะขาม**โซดา** slip + @soursoi.bkk | paper slide |
| 13.0 | wipe (leaf green), cut to the wide pod; halves close into frame 0 | "what's in the pod?" returns at 13.55 | filter closes; halves meet at 13.86 |

`assemble.sh` reads `frames/` and `overlay/` (override with `FR=... OV=...`). Can label copy and both Thai lines need a native
reader before anything ships (แท็กเพื่อนสายจิ้มพริกเกลือ was suggested by the external reviewer).
