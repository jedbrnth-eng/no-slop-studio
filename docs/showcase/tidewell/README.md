# Reproduce SOUR SOI

Files here: `label.html` (can label, flat file), `overlay.html` (on-screen type), `build_scene.py` (Blender scene +
animation, pure function of time), `mix.py` (sound), `assemble.sh` (composite, loudness, encode), `shoot.py`,
`render_overlay.py`, `kmeans.py` (palette sampling from refs), `ev_pub.json` (the cut points, from the music's beat
grid). Fonts: `fonts/Kanit` (OFL).

Put these in one folder with `assets/` and `audio/` beside them, then:

```
uv run scripts/assets.py polyhaven get studio_small_03 --res 1k --out assets/
uv run scripts/assets.py ambientcg get Paper005 --res 2K-JPG --out assets/
# audio/: Freesound HQ previews 572781 (music), 244100, 349702, 140461 (SFX), all CC0, saved as <id>.mp3
uv run scripts/music.py analyze audio/572781.mp3          # 120.0 BPM, downbeats 1.997 + 2.0k s -> the hit goes on 2.0 s
uv run shoot.py label.html label.png 4096 2058
blender -b --factory-startup -P build_scene.py -- --out frames --ev "$(cat ev_pub.json)" --samples 32   # ~7 min, Apple Silicon
uv run render_overlay.py overlay 30 14 --ev "$(cat ev_pub.json)"
uv run mix.py --ev "$(cat ev_pub.json)"
bash assemble.sh                                                                  # -> ../out/reel.mp4
```

Beat sheet v5 (early burst). Music: josefpres's CC0 disco-funk loop, 120 BPM, bar 2.0 s, 30 fps. Every cut sits on
the loop's measured grid (`ev_pub.json`); the same scripts take any song's grid through `--ev`.

| t (s) | picture | type | sound |
|---|---|---|---|
| 0.0-1.5 | the pod is already straining on frame 0: a tug on every beat, a 12 fps stepped tremble that grows, it bulges | ในฝัก**มีอะไร?** (what's in the pod?) | loop low-passed, rising; a paper take on each beat |
| 1.5-2.0 | the seam cracks open 30 deg, sticky strings stretch across pulp and seeds (no can yet); squeezes shut for 3 frames | hook slip leaves at 1.8 | crack tear; music stops at 1.75; squeeze snap at 1.9 |
| **2.0** | **HIT** (bar 1 downbeat): halves blow out, torn shell shards and pink/sugar fizz fly clear of the can, the can pops in front-facing; camera kick | | full band + paper rip, the loudest moment |
| 2.0-2.8 | push from wide to the hero can in 0.8 s | | |
| 2.8-6.0 | hero can, slow push | sparkling / **tamarind** / soda · 330 ml · Bangkok | groove |
| 6.0 | torn-paper wipe (chili red, bar 3), cut to the chili-salt shot: camera rolled 6 deg, dark chili flakes and salt fall beside the can | แท็กเพื่อน / สายจิ้ม**พริกเกลือ** (tag your chili-salt friend) | paper slide |
| 10.0 | torn-paper wipe (pulp brown, bar 5), end framing | **SOUR SOI** / มะขาม**โซดา** at 10.2, @soursoi.bkk a beat later; holds 2.5 s | paper slide |
| 13.0 | whip pull-back to wide while the halves swing shut over the can | ในฝักมีอะไร? returns once the pod has shut (13.64) | filter closes; halves meet at 13.9 into frame 0 |

`assemble.sh` reads `frames/` and `overlay/` and `audio/mix.wav` (override with `FR=... OV=... MIX=... OUT=...`). Can
label copy and the Thai lines need a native reader before anything ships.

An owner draft of the same structure is cut to a trending Thai chart song's grid (138 BPM, the burst on its drop at
1.74 s). That song is copyrighted, so the draft lives only on the owner's machine, marked DRAFT by `music.py mark`,
and the post gets the song in-app. Nothing from it is in this folder.
