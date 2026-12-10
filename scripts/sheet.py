#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""Contact sheets: how an agent "views" motion, a folder of frames or a batch of images.

A model cannot watch a video. It can look at a grid of frames with timestamps on them, so every
motion, reel or AI clip gets sheeted before anyone calls it done.

Usage:
  sheet.py <video> [--out sheet.png] [--frames 12 | --fps 2 | --fps native]
                   [--start 0] [--end <dur>] [--cols 4] [--width 360]
  sheet.py <folder-or-images...> [--out sheet.png] [--cols 4] [--width 360]

Video mode:
  --frames N    N frames spread evenly over [start, end] (default 12). Each frame is taken at the
                middle of its slice, so the first tile is not a fade-in black and the last is not an outro.
  --fps F       one frame every 1/F seconds from --start (e.g. --fps 1 for a whole-reel read,
                --fps 8 for AI-clip QA, --fps native with --start/--end for a frame-exact tile across a cut).
  Tiles are labelled "#index  m:ss.ss" (and the frame number at the source fps).
Image mode:
  every PNG/JPG/WEBP in the folder (sorted by name) or the files given, labelled "#index  filename".

Needs ffmpeg + ffprobe on PATH for video. Writes one PNG of at most --max-tiles tiles (default 240). When more
tiles are asked for (say --fps 8 on a 60 s reel = 480), it writes several sheets instead of dropping frames:
--out sheet.png becomes sheet_01.png, sheet_02.png ... each titled "part i/n". --no-chunk keeps the old
behaviour (first --max-tiles only, with a warning).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
VID_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".gif"}
BG = (18, 18, 20)
FG = (236, 234, 228)
MUTED = (150, 150, 150)


def font(size):
    for name in ("DejaVuSans.ttf", "Arial.ttf", "Helvetica.ttc",
                 "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except (OSError, IOError):
            continue
    try:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def fmt_t(t):
    m, s = divmod(max(t, 0.0), 60)
    return "%d:%05.2f" % (m, s)


def need(tool):
    if not shutil.which(tool):
        sys.exit("sheet.py: %s not found on PATH (install ffmpeg: brew install ffmpeg / apt install ffmpeg)" % tool)


def probe(path):
    need("ffprobe")
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate,avg_frame_rate,nb_frames:format=duration",
         "-of", "json", path], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit("sheet.py: ffprobe failed on %s: %s" % (path, out.stderr.strip()[:300]))
    d = json.loads(out.stdout)
    if not d.get("streams"):
        sys.exit("sheet.py: no video stream in %s" % path)
    st = d["streams"][0]

    def rate(s):
        try:
            a, b = s.split("/")
            return float(a) / float(b) if float(b) else 0.0
        except Exception:
            return 0.0
    fps = rate(st.get("avg_frame_rate", "0/0")) or rate(st.get("r_frame_rate", "0/0")) or 30.0
    dur = float(d.get("format", {}).get("duration") or 0.0)
    return {"w": int(st["width"]), "h": int(st["height"]), "fps": fps, "dur": dur}


def video_times(info, args):
    start = max(0.0, args.start or 0.0)
    end = args.end if args.end is not None else info["dur"]
    end = min(end, info["dur"]) if info["dur"] else end
    if end <= start:
        sys.exit("sheet.py: --end must be after --start (video is %.2f s)" % info["dur"])
    if args.fps:
        step = 1.0 / (info["fps"] if args.fps == "native" else float(args.fps))
        times, t = [], start
        last = end - 0.5 / info["fps"]  # never ask for a frame past the last one
        while t <= last + 1e-9:
            times.append(t)
            t += step
    else:
        n = max(1, args.frames)
        sl = (end - start) / n
        times = [start + sl * (i + 0.5) for i in range(n)]
    return times


def chunk_paths(out, n):
    """sheet.png -> [sheet.png] for one part, [sheet_01.png, sheet_02.png, ...] for several."""
    if n <= 1:
        return [out]
    stem, ext = os.path.splitext(out)
    return ["%s_%02d%s" % (stem, i + 1, ext or ".png") for i in range(n)]


def plan_parts(n_items, max_tiles, no_chunk):
    """-> (index ranges per sheet, warning or None). Pure; tested offline."""
    if n_items <= max_tiles:
        return [(0, n_items)], None
    if no_chunk:
        return [(0, max_tiles)], ("sheet.py: %d tiles requested, kept the first %d (--no-chunk). Drop --no-chunk "
                                  "to get every frame on several sheets." % (n_items, max_tiles))
    parts = [(i, min(i + max_tiles, n_items)) for i in range(0, n_items, max_tiles)]
    return parts, ("sheet.py: %d tiles > --max-tiles %d: writing %d sheets" % (n_items, max_tiles, len(parts)))


def _grab(cmd, dst):
    if os.path.exists(dst):
        os.remove(dst)
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(dst), r.stderr.strip()


def grab_frames(path, times, width, tmp, fps=None, dur=None):
    """One PNG per time. Seeks a quarter frame early: a frame time printed as %.4f can round past the
    frame's own timestamp (13.96667 -> 13.9667), and on the last frame there is nothing after it, so the
    exact seek returned nothing. Near the end, falls back to the last decodable frame (-sseof)."""
    need("ffmpeg")
    files = []
    nudge = 0.25 / fps if fps else 0.001
    scale = ["-vf", "scale=%d:-2:flags=lanczos" % width]
    for i, t in enumerate(times):
        dst = os.path.join(tmp, "f%04d.png" % i)
        # -ss before -i is fast and frame-accurate when re-encoding (ffmpeg >= 2.1)
        ok, err = _grab(["ffmpeg", "-v", "error", "-y", "-ss", "%.4f" % max(0.0, t - nudge), "-i", path,
                         "-frames:v", "1", *scale, dst], dst)
        if not ok and dur and fps and t >= dur - 3.0 / fps:
            # last frame(s): decode the tail and keep the final frame
            ok, err = _grab(["ffmpeg", "-v", "error", "-y", "-sseof", "-%.4f" % (3.0 / fps), "-i", path,
                             *scale, "-update", "1", dst], dst)
        if not ok:
            files.append(None)
            print("sheet.py: no frame at %.3fs (%s)" % (t, err[:120]), file=sys.stderr)
        else:
            files.append(dst)
    return files


def build(tiles, labels, title, cols, width, out):
    imgs = []
    for p in tiles:
        if p is None:
            imgs.append(None)
            continue
        im = Image.open(p).convert("RGB")
        if im.width != width:
            im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
        imgs.append(im)
    real = [i for i in imgs if i is not None]
    if not real:
        sys.exit("sheet.py: nothing to put on the sheet")
    th = max(i.height for i in real)
    lab_h = max(18, width // 14)
    pad = 8
    head_h = lab_h + 2 * pad
    cols = max(1, min(cols, len(imgs)))
    rows = (len(imgs) + cols - 1) // cols
    W = cols * width + (cols + 1) * pad
    H = head_h + rows * (th + lab_h + pad) + pad
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    f_lab = font(int(lab_h * 0.72))
    d.text((pad, pad), title, fill=FG, font=f_lab)
    for k, (im, lab) in enumerate(zip(imgs, labels)):
        r, c = divmod(k, cols)
        x = pad + c * (width + pad)
        y = head_h + r * (th + lab_h + pad)
        d.text((x + 2, y + 1), lab, fill=FG if im is not None else MUTED, font=f_lab)
        if im is None:
            d.rectangle([x, y + lab_h, x + width - 1, y + lab_h + th - 1], outline=MUTED)
            d.text((x + 8, y + lab_h + 8), "no frame", fill=MUTED, font=f_lab)
        else:
            sheet.paste(im, (x, y + lab_h + (th - im.height) // 2))
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    sheet.save(out)
    return sheet.size


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="a video, a folder of images, or image files")
    ap.add_argument("--out", default="sheet.png")
    ap.add_argument("--frames", type=int, default=12, help="video: N evenly spaced frames (default 12)")
    ap.add_argument("--fps", default=None, help="video: frames per second to sample, or 'native'")
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--cols", type=int, default=None, help="default: 4 for vertical, 3 for wide frames")
    ap.add_argument("--width", type=int, default=360, help="tile width in px (default 360)")
    ap.add_argument("--max-tiles", type=int, default=240, help="tiles per sheet; more become extra sheets")
    ap.add_argument("--no-chunk", action="store_true", help="never split: keep only the first --max-tiles")
    args = ap.parse_args()

    first = args.inputs[0]
    is_video = len(args.inputs) == 1 and os.path.isfile(first) and os.path.splitext(first)[1].lower() in VID_EXTS
    with tempfile.TemporaryDirectory(prefix="sheet_") as tmp:
        if is_video:
            info = probe(first)
            times = video_times(info, args)
            parts, warn = plan_parts(len(times), args.max_tiles, args.no_chunk)
            if warn:
                print(warn, file=sys.stderr)
            times = times[parts[0][0]:parts[-1][1]]
            tiles = grab_frames(first, times, args.width, tmp, fps=info["fps"], dur=info["dur"])
            labels = ["#%d  %s  f%d" % (i + 1, fmt_t(t), int(round(t * info["fps"]))) for i, t in enumerate(times)]
            mode = ("every %s fps" % args.fps) if args.fps else ("%d frames" % len(times))
            title = "%s  |  %dx%d  %.3g fps  %.2fs  |  %s" % (
                os.path.basename(first), info["w"], info["h"], info["fps"], info["dur"], mode)
            cols = args.cols or (4 if info["h"] >= info["w"] else 3)
        else:
            files = []
            for p in args.inputs:
                if os.path.isdir(p):
                    files += [os.path.join(p, f) for f in sorted(os.listdir(p))
                              if os.path.splitext(f)[1].lower() in IMG_EXTS]
                elif os.path.splitext(p)[1].lower() in IMG_EXTS:
                    files.append(p)
                else:
                    print("sheet.py: skipping %s (not an image; pass one video on its own)" % p, file=sys.stderr)
            if not files:
                sys.exit("sheet.py: no images found")
            parts, warn = plan_parts(len(files), args.max_tiles, args.no_chunk)
            if warn:
                print(warn, file=sys.stderr)
            files = files[parts[0][0]:parts[-1][1]]
            tiles = files
            labels = ["#%d  %s" % (i + 1, os.path.basename(f)[:40]) for i, f in enumerate(files)]
            title = "%d images  |  %s" % (len(files), os.path.abspath(args.inputs[0]) if len(args.inputs) == 1
                                         else "%d inputs" % len(args.inputs))
            try:
                with Image.open(files[0]) as im0:
                    cols = args.cols or (4 if im0.height >= im0.width else 3)
            except Exception:
                cols = args.cols or 4
        outs = chunk_paths(args.out, len(parts))
        for k, ((a, b), out) in enumerate(zip(parts, outs)):
            t = title if len(parts) == 1 else "%s  |  part %d/%d" % (title, k + 1, len(parts))
            size = build(tiles[a:b], labels[a:b], t, cols, args.width, out)
            print("sheet: %s  (%d tiles, %dx%d)" % (out, b - a, size[0], size[1]))


if __name__ == "__main__":
    main()
