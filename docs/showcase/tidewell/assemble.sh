#!/usr/bin/env bash
# SOUR SOI reel v5: composite Blender plate + type overlay, two-pass loudness on the mix, encode H.264/AAC.
# usage (from make/):  bash assemble.sh                       -> ../out/reel.mp4 (public cut, CC0 mix)
#   env: FR=frames dir, OV=overlay dir, MIX=audio wav (or "none" for a silent track), OUT=output file, DUR=seconds
set -euo pipefail
cd "$(dirname "$0")"
FR=${FR:-frames}; OV=${OV:-overlay}; MIX=${MIX:-audio/mix.wav}; OUT=${OUT:-../out/reel.mp4}; DUR=${DUR:-14}
mkdir -p "$(dirname "$OUT")"
if [ "$MIX" = "none" ]; then
  # silent master (for posting with the song attached in-app): a real but silent AAC track keeps every app happy
  ffmpeg -v error -y -f lavfi -t "$DUR" -i anullsrc=r=48000:cl=stereo -c:a pcm_f32le audio/silence.wav
  NORM=audio/silence.wav
else
  # loudness: static gain to -14 LUFS, then a true-peak-safe limiter (keeps the arc's LRA). Measure, gain+limit,
  # re-measure, trim.
  meas(){ ffmpeg -hide_banner -nostats -i "$1" -af ebur128=peak=true -f null - 2>&1 | awk '/I:/{i=$2} END{print i}'; }
  B=${MIX%.wav}
  I0=$(meas "$MIX")
  G=$(python3 -c "print(-14.0-($I0))")
  ffmpeg -v error -y -i "$MIX" -af "volume=${G}dB,alimiter=limit=0.70:attack=4:release=60:level=disabled,aresample=192000,alimiter=limit=0.70:attack=1:release=40:level=disabled,aresample=48000" -ar 48000 -c:a pcm_f32le "${B}_g.wav"
  I1=$(meas "${B}_g.wav")
  G2=$(python3 -c "print(-14.0-($I1))")
  ffmpeg -v error -y -i "${B}_g.wav" -af "volume=${G2}dB,aresample=192000,alimiter=limit=0.72:attack=1:release=40:level=disabled,aresample=48000" -ar 48000 -c:a pcm_f32le "${B}_norm.wav"
  NORM="${B}_norm.wav"
  echo "loudness: in $I0 -> $(meas "$NORM") LUFS"
fi
# picture: plate frames + transparent type frames, both 30 fps, frame-exact
ffmpeg -v error -y -framerate 30 -i "$FR/f%04d.png" -framerate 30 -i "$OV/o%04d.png" -i "$NORM" \
  -filter_complex "[0:v]setpts=N/30/TB[p];[1:v]setpts=N/30/TB[o];[p][o]overlay=0:0:format=auto,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf ${CRF:-22} -r 30 -pix_fmt yuv420p -profile:v high \
  -c:a aac -b:a 160k -ar 48000 -movflags +faststart -t "$DUR" "$OUT"
ls -l "$OUT"
