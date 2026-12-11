#!/usr/bin/env bash
# SOUR SOI reel: composite Blender plate + type overlay, two-pass loudnorm the CC0 mix, encode H.264/AAC.
# usage: bash assemble.sh  (from make/) -> ../out/reel.mp4
set -euo pipefail
cd "$(dirname "$0")"
OUT=../out; mkdir -p "$OUT"
# loudness: static gain to -14 LUFS, then a true-peak-safe limiter (keeps the arc's LRA; loudnorm's dynamic
# mode flattened it to 2.7 LU in round 1). Two passes: measure, gain+limit, re-measure, trim.
meas(){ ffmpeg -hide_banner -nostats -i "$1" -af ebur128=peak=true -f null - 2>&1 | awk '/I:/{i=$2} END{print i}'; }
I0=$(meas audio/mix.wav)
G=$(python3 -c "print(-14.0-($I0))")
ffmpeg -v error -y -i audio/mix.wav -af "volume=${G}dB,alimiter=limit=0.70:attack=4:release=60:level=disabled,aresample=192000,alimiter=limit=0.70:attack=1:release=40:level=disabled,aresample=48000" -ar 48000 -c:a pcm_f32le audio/mix_g.wav
I1=$(meas audio/mix_g.wav)
G2=$(python3 -c "print(-14.0-($I1))")
ffmpeg -v error -y -i audio/mix_g.wav -af "volume=${G2}dB,aresample=192000,alimiter=limit=0.72:attack=1:release=40:level=disabled,aresample=48000" -ar 48000 -c:a pcm_f32le audio/mix_norm.wav
echo "loudness: in $I0 -> $(meas audio/mix_norm.wav) LUFS"
# picture: plate frames + transparent type frames, both 30 fps, frame-exact
ffmpeg -v error -y -framerate 30 -i ${FR:-frames}/f%04d.png -framerate 30 -i ${OV:-overlay}/o%04d.png -i audio/mix_norm.wav \
  -filter_complex "[0:v]setpts=N/30/TB[p];[1:v]setpts=N/30/TB[o];[p][o]overlay=0:0:format=auto,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf ${CRF:-22} -r 30 -pix_fmt yuv420p -profile:v high \
  -c:a aac -b:a 160k -ar 48000 -movflags +faststart -t 14 "$OUT/reel.mp4"
ls -l "$OUT/reel.mp4"
