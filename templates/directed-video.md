# Directed video prompt

Fill the block, delete what the shot doesn't need, then run `studio.py promptcheck <this file> --refs N --seconds S`.
Method and reasons: `references/directed-video.md`.

```text
<ratio>, 10 seconds, two shots joined by one hard cut at 4 s. Real footage of <what this is, in plain words>.

HARD REQUIREMENTS (the likeliest failures in this clip, each one checkable on a frame)
1. Exactly <count> <subject> in the whole film.
2. <the prop, door, hand or mark that must behave>.
3. <what must stay identical between the shots>.

PICTURES
@Image1 is <the person>: take the face, hair and outfit (<the outfit in words>). Take nothing else, not the panels, backdrop or studio light.
@Image2 is <the place>: take the room, its materials and its light. Take nothing else, the framing is ours.

CAMERA: <who holds it, where they stand, height, lens in mm>. <handheld and breathing / locked off>. <moves, or none>.
LIGHT: the only light is <the window, sun or lamp that is in the place>. The person is no brighter than the wall beside them.

SHOT 1 (0-4 s). <framing>. Wrong if <the thing that proves the framing failed> is visible.
0-2 s: <one event>.
2-4 s: <one event, with the mechanism: which hand, which side, which way it swings>.

SHOT 2 (4-10 s). <framing>.
4-7 s: <one event>.
7-10 s: <one event, unhurried>.

PERFORMANCE: small and physical. The hands stop first, then the face changes.
SOUND: only <the real sounds of each shot>. No music.
LAST FRAME: <exactly what it shows, where the subject sits>, so the next clip can cut from it.

Negative: <the specific failures of this clip, not a stock list>.
```
