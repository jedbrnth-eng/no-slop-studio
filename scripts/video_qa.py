#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""No-Slop Studio video gate. Nothing exported gets called "ready to post" until this passes.

Usage:
  video_qa.py <video> [--out DIR] [--target reels|tiktok|shorts|stories|canvas|feed45|square|youtube]
              [--lufs -14] [--lufs-tol 1.5] [--tp-max -1.0] [--allow-silent] [--max-duration S]
              [--freeze-warn 2.0] [--no-ocr]

Writes <DIR>/video_qa.json and <DIR>/video_qa.md (default DIR=qa). Every check's status is the
literal string PASS, WARN or FAIL. Exit code 1 if any check FAILs, else 0.

Checks (ffprobe + ffmpeg filters, no other deps):
  probe        the file decodes; video codec, pixel format (yuv420p expected), SAR 1:1, no rotation tag
  resolution   size and aspect vs the target (9:16 1080x1920 for reels/tiktok/shorts/stories, 9:16 720x1280
               for a Spotify Canvas, 4:5 1080x1350,
               1:1 1080x1080, 16:9 1920x1080). Wrong aspect = FAIL; right aspect but under the target = WARN
               (under 720 on the short side = FAIL)
  fps          >= 30 PASS, 24-29.9 WARN (Instagram asks for 30+), < 24 FAIL; variable frame rate = WARN
  duration     over the platform's hard limit = FAIL; over its reach limit (e.g. 3 min for non-follower
               Reels reach) = WARN; under 1 s = FAIL (canvas: 3-8 s, outside = FAIL)
  audio        no audio stream = FAIL (muted reels are shown less; --allow-silent makes it WARN);
               stories may be silent (PASS); a Spotify Canvas must have no audio track (FAIL if present)
  loop-seam    canvas only: the last frame against the first, as a multiple of the median frame-to-frame
               change. <= 2.5x PASS, <= 5x WARN, else FAIL (a visible jump every loop)
  loudness     ebur128 integrated loudness: within --lufs +/- --lufs-tol PASS, within 2x tol WARN, else FAIL;
               below -50 LUFS = FAIL (effectively silent)
  true-peak    ebur128 true peak <= --tp-max (default -1.0 dBTP) PASS, else FAIL (AAC re-encode clips it)
  borders      cropdetect (sampled at 2 fps): symmetric letterbox/pillarbox bars >= 2% a side = FAIL,
               asymmetric dark edges = WARN (platforms push bordered video down)
  black        blackdetect: black at frame 0 = FAIL (fade-in or black open loses the first second);
               other black runs >= 0.5 s = WARN
  freeze       freezedetect: frozen run > --freeze-warn s = WARN; frozen time > 50% of the runtime = FAIL
               (a slideshow); a planned hold is fine, say so in the report
  frame0-text  optional, needs tesseract: OCR on frame 0. > 8 words = WARN (hook should read in 1 s);
               any word inside the platform UI zones (top 14%, bottom 35%, sides 6%) = WARN
Checks that cannot run (no tesseract, no audio for loudness) are listed under "skipped".
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# w, h, hard max seconds (None = no practical cap), reach max seconds (WARN above)
TARGETS = {
    "reels":   {"w": 1080, "h": 1920, "max": 20 * 60, "reach": 180, "label": "Instagram Reels 9:16"},
    "tiktok":  {"w": 1080, "h": 1920, "max": 60 * 60, "reach": None, "label": "TikTok 9:16"},
    "shorts":  {"w": 1080, "h": 1920, "max": 180, "reach": None, "label": "YouTube Shorts 9:16"},
    # Stories: each card up to 60 s; often watched muted, so silence is fine.
    "stories": {"w": 1080, "h": 1920, "max": 60, "reach": None, "label": "Stories 9:16", "audio": "optional"},
    # Spotify Canvas: 9:16, 720x1280 or more, 3-8 s, loops behind the track, no audio track.
    "canvas":  {"w": 720, "h": 1280, "max": 8, "min": 3, "reach": None, "label": "Spotify Canvas 9:16",
                "audio": "forbidden", "loop": True},
    "feed45":  {"w": 1080, "h": 1350, "max": 60 * 60, "reach": 180, "label": "Instagram feed 4:5"},
    "square":  {"w": 1080, "h": 1080, "max": 60 * 60, "reach": 180, "label": "Square 1:1"},
    "youtube": {"w": 1920, "h": 1080, "max": None, "reach": None, "label": "YouTube 16:9"},
}
# Meta's Reels ad guide: keep 14% top, 35% bottom, 6% each side free of text and key elements.
SAFE = {"top": 0.14, "bottom": 0.35, "side": 0.06}


def run(cmd, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def ratio(s):
    try:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else 0.0
    except Exception:
        return 0.0


def add(checks, name, status, value, expected, detail=""):
    assert status in ("PASS", "WARN", "FAIL")
    checks.append({"check": name, "status": status, "value": value, "expected": expected, "detail": detail})


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], 120)
    if r.returncode != 0:
        return None, r.stderr.strip()[:300]
    return json.loads(r.stdout), ""


def video_pass(path, has_video):
    """One decode for cropdetect (2 fps), blackdetect and freezedetect."""
    if not has_video:
        return ""
    fc = ("[0:v]split=3[a][b][c];"
          "[a]fps=2,cropdetect=limit=0.09:round=2:reset=1[ao];"
          "[b]blackdetect=d=0.1:pic_th=0.98:pix_th=0.10[bo];"
          "[c]freezedetect=n=0.003:d=0.5[co]")
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-i", path, "-filter_complex", fc,
           "-map", "[ao]", "-f", "null", "-", "-map", "[bo]", "-f", "null", "-", "-map", "[co]", "-f", "null", "-"]
    return run(cmd).stderr


def audio_pass(path):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-i", path, "-map", "0:a:0",
           "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"]
    err = run(cmd).stderr
    i_m = re.findall(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", err)
    lra = re.findall(r"LRA:\s+(-?[\d.]+)\s+LU", err)
    tp = re.findall(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", err)

    def f(x):
        return float("-inf") if x == "-inf" else float(x)
    if not i_m:
        return None
    return {"lufs": f(i_m[-1]), "lra": f(lra[-1]) if lra else None, "tp": f(tp[-1]) if tp else None}


def parse_crops(log, w, h):
    crops = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", log)
    if not crops:
        return None
    from collections import Counter
    cw, ch, cx, cy = map(int, Counter(crops).most_common(1)[0][0])
    return {"w": cw, "h": ch, "x": cx, "y": cy,
            "left": cx, "right": w - cx - cw, "top": cy, "bottom": h - cy - ch, "samples": len(crops)}


def parse_ranges(log, kind):
    out = []
    if kind == "black":
        for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", log):
            out.append((float(m.group(1)), float(m.group(2))))
    else:
        starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", log)]
        ends = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", log)]
        for i, s in enumerate(starts):
            out.append((s, ends[i] if i < len(ends) else None))
    return out


def ocr_frame0(path, tmp):
    if not shutil.which("tesseract"):
        return None, "tesseract not installed (brew install tesseract / apt install tesseract-ocr)"
    png = os.path.join(tmp, "frame0.png")
    r = run(["ffmpeg", "-v", "error", "-y", "-i", path, "-frames:v", "1", png], 60)
    if r.returncode != 0 or not os.path.exists(png):
        return None, "could not extract frame 0"
    r = run(["tesseract", png, "-", "--psm", "11", "tsv"], 120)
    if r.returncode != 0:
        return None, "tesseract failed: " + r.stderr.strip()[:120]
    words = []
    for line in r.stdout.splitlines()[1:]:
        p = line.split("\t")
        if len(p) < 12:
            continue
        txt = p[11].strip()
        try:
            conf = float(p[10])
        except ValueError:
            continue
        if conf >= 60 and len(re.sub(r"[^A-Za-z0-9]", "", txt)) >= 2:
            words.append({"text": txt, "conf": conf, "x": int(p[6]), "y": int(p[7]), "w": int(p[8]), "h": int(p[9])})
    return words, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--out", default="qa")
    ap.add_argument("--target", default="reels", choices=sorted(TARGETS))
    ap.add_argument("--lufs", type=float, default=-14.0, help="integrated loudness target (default -14)")
    ap.add_argument("--lufs-tol", type=float, default=1.5)
    ap.add_argument("--tp-max", type=float, default=-1.0, help="max true peak in dBTP (default -1.0)")
    ap.add_argument("--allow-silent", action="store_true", help="no audio track is a WARN, not a FAIL")
    ap.add_argument("--max-duration", type=float, default=None, help="override the target's hard limit (s)")
    ap.add_argument("--freeze-warn", type=float, default=2.0, help="WARN on frozen runs longer than this (s)")
    ap.add_argument("--no-ocr", action="store_true")
    args = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit("video_qa.py: %s not found on PATH (install ffmpeg first)" % tool)
    if not os.path.isfile(args.video):
        sys.exit("video_qa.py: no such file: %s" % args.video)

    tgt = dict(TARGETS[args.target])
    if args.max_duration:
        tgt["max"] = args.max_duration
    checks, skipped = [], []
    meta, err = probe(args.video)
    if meta is None:
        add(checks, "probe", "FAIL", None, "decodable video", err)
        return finish(args, tgt, checks, skipped, {})
    vs = [s for s in meta["streams"] if s.get("codec_type") == "video"]
    aus = [s for s in meta["streams"] if s.get("codec_type") == "audio"]
    dur = float(meta.get("format", {}).get("duration") or 0)
    if not vs:
        add(checks, "probe", "FAIL", None, "a video stream", "no video stream")
        return finish(args, tgt, checks, skipped, {"duration": dur})
    v = vs[0]
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    if (v.get("tags") or {}).get("rotate"):
        rot = int(v["tags"]["rotate"])
    if rot % 180:
        w, h = h, w  # displayed size
    fps = ratio(v.get("avg_frame_rate", "0/0")) or ratio(v.get("r_frame_rate", "0/0"))
    rfps = ratio(v.get("r_frame_rate", "0/0"))
    info = {"width": w, "height": h, "fps": round(fps, 3), "duration": round(dur, 3), "vcodec": v.get("codec_name"),
            "pix_fmt": v.get("pix_fmt"), "acodec": aus[0].get("codec_name") if aus else None,
            "size_mb": round(os.path.getsize(args.video) / 1e6, 2), "rotation": rot}

    # probe hygiene
    issues = []
    if v.get("codec_name") not in ("h264", "hevc", "vp9", "av1", "prores"):
        issues.append("codec %s (export H.264 for social)" % v.get("codec_name"))
    if v.get("pix_fmt") not in ("yuv420p", "yuvj420p", None):
        issues.append("pix_fmt %s (yuv420p plays everywhere; 4:2:2/4:4:4/10-bit can fail or shift colour)" % v.get("pix_fmt"))
    sar = v.get("sample_aspect_ratio", "1:1")
    if sar not in ("1:1", "0:1", None):
        issues.append("SAR %s (non-square pixels; scale and setsar=1)" % sar)
    if rot:
        issues.append("rotation tag %d (bake the rotation in; some uploaders ignore the tag)" % rot)
    add(checks, "probe", "WARN" if issues else "PASS", "%s %s" % (v.get("codec_name"), v.get("pix_fmt")),
        "h264 yuv420p, SAR 1:1, no rotation tag", "; ".join(issues))

    # resolution / aspect
    tw, th = tgt["w"], tgt["h"]
    ar, tar = w / h, tw / th
    if abs(ar - tar) / tar > 0.01:
        add(checks, "resolution", "FAIL", "%dx%d (%.3f)" % (w, h, ar), "%dx%d (%.3f)" % (tw, th, tar),
            "wrong aspect for %s: re-compose natively, never letterbox or stretch" % tgt["label"])
    elif min(w, h) < 720:
        add(checks, "resolution", "FAIL", "%dx%d" % (w, h), "%dx%d" % (tw, th), "short side under 720 px")
    elif w < tw or h < th:
        add(checks, "resolution", "WARN", "%dx%d" % (w, h), "%dx%d" % (tw, th),
            "right aspect, under target size: the platform upscales and it looks soft")
    else:
        add(checks, "resolution", "PASS", "%dx%d" % (w, h), "%dx%d" % (tw, th))

    # fps
    vfr = rfps and fps and abs(rfps - fps) / rfps > 0.02
    if fps < 23.9:
        st = "FAIL"
    elif fps < 29.9 or vfr:
        st = "WARN"
    else:
        st = "PASS"
    add(checks, "fps", st, round(fps, 3), ">= 30, constant",
        ("variable frame rate (r=%.3f avg=%.3f): re-encode with -r 30 / fps=30" % (rfps, fps)) if vfr else "")

    # duration
    if dur < tgt.get("min", 1.0):
        add(checks, "duration", "FAIL", round(dur, 2), ">= %g s" % tgt.get("min", 1.0),
            "too short for %s" % tgt["label"] if tgt.get("min") else "too short to be a video")
    elif tgt["max"] and dur > tgt["max"]:
        add(checks, "duration", "FAIL", round(dur, 2), "<= %ds" % tgt["max"], "over the %s limit" % tgt["label"])
    elif tgt["reach"] and dur > tgt["reach"]:
        add(checks, "duration", "WARN", round(dur, 2), "<= %ds for reach" % tgt["reach"],
            "over %ds: shown to followers only / less recommendable" % tgt["reach"])
    else:
        add(checks, "duration", "PASS", round(dur, 2),
            "<= %ss" % (tgt["reach"] or tgt["max"]) if (tgt["reach"] or tgt["max"]) else "any")

    # audio + loudness
    audio_rule = tgt.get("audio", "required")
    if audio_rule == "forbidden":
        if aus:
            add(checks, "audio", "FAIL", "%s track" % aus[0].get("codec_name"), "no audio track",
                "%s plays muted under the song: strip the track (ffmpeg -an)" % tgt["label"])
        else:
            add(checks, "audio", "PASS", "none", "no audio track")
        skipped.append({"check": "loudness", "reason": "%s has no audio by spec" % tgt["label"]})
        skipped.append({"check": "true-peak", "reason": "%s has no audio by spec" % tgt["label"]})
    elif not aus and audio_rule == "optional":
        add(checks, "audio", "PASS", "none", "audio optional", "%s may be silent" % tgt["label"])
        skipped.append({"check": "loudness", "reason": "no audio stream"})
        skipped.append({"check": "true-peak", "reason": "no audio stream"})
    elif not aus:
        add(checks, "audio", "WARN" if args.allow_silent else "FAIL", "none", "an audio track",
            "no audio: muted videos are recommended less; add sound from frame 0")
        skipped.append({"check": "loudness", "reason": "no audio stream"})
        skipped.append({"check": "true-peak", "reason": "no audio stream"})
    else:
        add(checks, "audio", "PASS", "%s %sHz %sch" % (aus[0].get("codec_name"), aus[0].get("sample_rate"),
                                                         aus[0].get("channels")), "an audio track")
        lo = audio_pass(args.video)
        if lo is None:
            add(checks, "loudness", "FAIL", None, "%.1f LUFS" % args.lufs, "ebur128 could not measure the audio")
        else:
            info.update({"lufs": lo["lufs"], "lra": lo["lra"], "true_peak": lo["tp"]})
            d = abs(lo["lufs"] - args.lufs)
            if lo["lufs"] < -50:
                st, det = "FAIL", "effectively silent"
            elif d <= args.lufs_tol:
                st, det = "PASS", ""
            elif d <= 2 * args.lufs_tol:
                st, det = "WARN", "off target by %.1f LU" % d
            else:
                st, det = "FAIL", "off target by %.1f LU: normalise (loudnorm 2-pass) and re-check" % d
            if lo["lra"] is not None:
                det = "; ".join(x for x in (det, "LRA %.1f LU" % lo["lra"]) if x)
            add(checks, "loudness", st, lo["lufs"], "%.1f +/- %.1f LUFS" % (args.lufs, args.lufs_tol), det)
            if lo["tp"] is None:
                skipped.append({"check": "true-peak", "reason": "ebur128 printed no peak"})
            else:
                add(checks, "true-peak", "PASS" if lo["tp"] <= args.tp_max else "FAIL", lo["tp"],
                    "<= %.1f dBTP" % args.tp_max,
                    "" if lo["tp"] <= args.tp_max else "limit to %.1f dBTP (alimiter / loudnorm TP)" % args.tp_max)

    # one decode for borders, black, freeze
    log = video_pass(args.video, True)
    c = parse_crops(log, w, h)  # ffmpeg autorotates, so filters see the displayed size
    if c is None:
        skipped.append({"check": "borders", "reason": "cropdetect printed nothing"})
    else:
        fw, fh = w, h
        tb = min(c["top"], c["bottom"]) / fh
        lr = min(c["left"], c["right"]) / fw
        any_edge = max(c["top"], c["bottom"]) / fh > 0.02 or max(c["left"], c["right"]) / fw > 0.02
        val = "top %d, bottom %d, left %d, right %d px" % (c["top"], c["bottom"], c["left"], c["right"])
        if c["w"] < 16 or c["h"] < 16:
            add(checks, "borders", "WARN", val, "no bars", "frame mostly black; cropdetect inconclusive")
        elif tb >= 0.02 or lr >= 0.02:
            kind = "letterbox" if tb >= 0.02 else "pillarbox"
            add(checks, "borders", "FAIL", val, "no bars",
                "%s bars detected: re-compose full-bleed for the target aspect" % kind)
        elif any_edge:
            add(checks, "borders", "WARN", val, "no bars", "dark band on one edge: check it is content, not a border")
        else:
            add(checks, "borders", "PASS", val, "no bars")

    blacks = parse_ranges(log, "black")
    if blacks and blacks[0][0] < 0.05:
        add(checks, "black", "FAIL", "%.2f-%.2fs" % blacks[0], "frame 0 is picture",
            "black open / fade-in: the first second is the skip decision, start on the strongest frame")
    elif any(e - s >= 0.5 for s, e in blacks):
        runs = ["%.2f-%.2fs" % (s, e) for s, e in blacks if e - s >= 0.5]
        add(checks, "black", "WARN", ", ".join(runs), "no black runs", "black stretches mid-video")
    else:
        add(checks, "black", "PASS", len(blacks), "no black runs")

    freezes = [(s, e if e is not None else dur) for s, e in parse_ranges(log, "freeze")]
    frozen_total = sum(e - s for s, e in freezes)
    long = [(s, e) for s, e in freezes if e - s > args.freeze_warn]
    if dur and frozen_total / dur > 0.5:
        add(checks, "freeze", "FAIL", "%.1fs frozen of %.1fs" % (frozen_total, dur), "< 50% frozen",
            "mostly static: reads as a slideshow; add motion or cut")
    elif long:
        add(checks, "freeze", "WARN", ", ".join("%.2f-%.2fs" % r for r in long), "no frozen run > %.1fs" % args.freeze_warn,
            "long static hold: fine if planned (a reading hold), otherwise a stuck render")
    else:
        add(checks, "freeze", "PASS", "%.1fs frozen total" % frozen_total, "no frozen run > %.1fs" % args.freeze_warn)

    # loop seam (looping targets)
    if tgt.get("loop"):
        seam = loop_seam(args.video)
        if seam is None:
            skipped.append({"check": "loop-seam", "reason": "could not decode frames"})
        else:
            info["loop_seam"] = seam
            r = seam["ratio"]
            st = "PASS" if r <= 2.5 else ("WARN" if r <= 5 else "FAIL")
            add(checks, "loop-seam", st, "%.1fx" % r, "<= 2.5x the median frame step",
                "" if st == "PASS" else "last frame -> first frame jumps %.1fx a normal frame step: "
                "end on the frame before frame 0 (cycle the motion, or crossfade the tail into the head)" % r)

    # frame-0 text
    if args.no_ocr:
        skipped.append({"check": "frame0-text", "reason": "--no-ocr"})
    else:
        with tempfile.TemporaryDirectory(prefix="vqa_") as tmp:
            words, why = ocr_frame0(args.video, tmp)
        if words is None:
            skipped.append({"check": "frame0-text", "reason": why})
        else:
            unsafe = [wd["text"] for wd in words
                      if wd["y"] < SAFE["top"] * h or wd["y"] + wd["h"] > (1 - SAFE["bottom"]) * h
                      or wd["x"] < SAFE["side"] * w or wd["x"] + wd["w"] > (1 - SAFE["side"]) * w]
            text = " ".join(wd["text"] for wd in words)
            probs = []
            if len(words) > 8:
                probs.append("%d words on frame 0: a hook should be <= ~5 words, readable in 1 s" % len(words))
            if unsafe and tgt["h"] > tgt["w"]:
                probs.append("text in the platform UI zone: %s" % " ".join(unsafe[:8]))
            add(checks, "frame0-text", "WARN" if probs else "PASS", text[:200] or "(no text)",
                "<= 8 words, inside the safe zone", "; ".join(probs))
            info["frame0_words"] = len(words)

    return finish(args, tgt, checks, skipped, info)


def loop_seam(path, width=32):
    """Last-frame -> first-frame change against the median frame-to-frame change, on tiny grey frames.
    {'seam': mean abs diff, 'step': median step, 'ratio': seam / step} or None when decoding fails."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=%d:%d,format=gray" % (width, width * 16 // 9),
                        "-f", "rawvideo", "-"], capture_output=True, timeout=300)
    n = width * (width * 16 // 9)
    data = r.stdout
    frames = [data[i:i + n] for i in range(0, len(data) - n + 1, n)]
    if r.returncode != 0 or len(frames) < 3:
        return None

    def diff(a, b):
        return sum(abs(x - y) for x, y in zip(a, b)) / n
    steps = sorted(diff(frames[i], frames[i + 1]) for i in range(len(frames) - 1))
    step = steps[len(steps) // 2]
    seam = diff(frames[-1], frames[0])
    # a floor of 0.5 grey levels keeps near-static loops from turning sensor noise into a huge ratio
    return {"seam": round(seam, 3), "step": round(step, 3), "ratio": round(seam / max(step, 0.5), 2),
            "frames": len(frames)}


def draft_music(video):
    """Return a reason when the video carries an unlicensed song (music.py mark), else ''."""
    if ".DRAFT." in os.path.basename(video):
        return "file name marks it DRAFT"
    d = os.path.dirname(os.path.abspath(video))
    for folder in (d, os.path.dirname(d)):
        p = os.path.join(folder, "provenance.json")
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            continue
        items = data.get("items", []) if isinstance(data, dict) else data
        for e in items if isinstance(items, list) else []:
            f = str(e.get("file", "")) if isinstance(e, dict) else ""
            if f and os.path.basename(f) == os.path.basename(video) and str(e.get("status", "")).upper() == "DRAFT":
                return "provenance marks it DRAFT"
    return ""


def finish(args, tgt, checks, skipped, info):
    why = draft_music(args.video)
    if why:
        add(checks, "music-licence", "WARN", "DRAFT", "song attached in-platform when posting",
            why + ": it has an unlicensed song baked in; preview only, post with the platform's audio library")
    statuses = [c["status"] for c in checks]
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    rep = {"file": os.path.abspath(args.video), "target": args.target, "target_label": tgt["label"],
           "target_size": "%dx%d" % (tgt["w"], tgt["h"]), "overall": overall, "info": info,
           "checks": checks, "skipped": skipped,
           "counts": {s: statuses.count(s) for s in ("PASS", "WARN", "FAIL")}}
    os.makedirs(args.out, exist_ok=True)
    jp, mp = os.path.join(args.out, "video_qa.json"), os.path.join(args.out, "video_qa.md")
    with open(jp, "w") as f:
        json.dump(rep, f, indent=2, default=str)
    lines = ["# Video QA: %s" % os.path.basename(args.video), "",
             "Target: %s (%s). **Overall: %s** (%d PASS, %d WARN, %d FAIL)" % (
                 tgt["label"], rep["target_size"], overall, rep["counts"]["PASS"], rep["counts"]["WARN"],
                 rep["counts"]["FAIL"]), "",
             "| check | status | value | expected | detail |", "|---|---|---|---|---|"]
    for c in checks:
        lines.append("| %s | %s | %s | %s | %s |" % (c["check"], c["status"], str(c["value"]).replace("|", "/"),
                                                    c["expected"], str(c["detail"]).replace("|", "/")))
    if skipped:
        lines += ["", "Skipped: " + "; ".join("%s (%s)" % (s["check"], s["reason"]) for s in skipped)]
    lines += ["", "Info: " + ", ".join("%s=%s" % kv for kv in info.items()), "",
              "Still to do by eye: a 1 fps sheet (`sheet.py <video> --fps 1`), a 10-frame tile across every cut, "
              "the loop seam, captions off faces."]
    with open(mp, "w") as f:
        f.write("\n".join(lines) + "\n")
    for c in checks:
        print("%-12s %-4s  %s%s" % (c["check"], c["status"], c["value"], ("  -- " + c["detail"]) if c["detail"] else ""))
    for s in skipped:
        print("%-12s SKIP  %s" % (s["check"], s["reason"]))
    print("overall: %s  -> %s, %s" % (overall, jp, mp))
    return 1 if overall == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
