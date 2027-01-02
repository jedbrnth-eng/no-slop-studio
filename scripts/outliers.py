#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""outliers: find the videos that beat their own account, so a format is judged on evidence.

  uv run scripts/outliers.py scan "https://www.youtube.com/@handle/shorts" [more accounts] --limit 60 --out refs/outliers.json
  uv run scripts/outliers.py rank posts.json --min-ratio 5          posts you collected yourself (Instagram, TikTok)

Why: a big account's hit may only prove the account is big. A small account's video at 20 times its own normal proves
the video did something. Collect 20-30 of those, write down why each worked, and look for what repeats.

ratio = views / the median views of the account's OTHER listed videos.
An account with fewer than 8 listed videos gets no ratio: the median would be noise.
`rank` reads a JSON list of {"account", "url", "views", optional "title", "followers"}.

Views are what the platform shows. They don't say who watched, whether it was boosted, or how old the video is, so a
fresh upload can look weak. Reads public listings through yt-dlp, no login. Study the mechanic; never repost the clip.
Exit 0 when something was ranked, 1 when nothing could be, 2 on a usage error.
"""
import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys

MIN_VIDEOS = 8
DETAIL_CAP = 30   # videos opened one by one when a listing shows no views


def rank(posts, min_ratio=5.0):
    """(ranked outliers, skipped accounts). Posts with no view count are ignored, not counted as zero."""
    accounts = {}
    for p in posts:
        v = p.get("views")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 and p.get("account"):
            accounts.setdefault(p["account"], []).append(p)
    hits, skipped = [], {}
    for name in {p.get("account") for p in posts if p.get("account")}:
        mine = accounts.get(name, [])
        if len(mine) < MIN_VIDEOS:
            skipped[name] = f"{len(mine)} videos with a view count, need {MIN_VIDEOS}"
            continue
        for i, p in enumerate(mine):
            base = statistics.median(q["views"] for j, q in enumerate(mine) if j != i)
            if base <= 0:
                continue
            ratio = p["views"] / base
            if ratio >= min_ratio:
                row = {"account": name, "url": p.get("url"), "title": p.get("title"), "views": p["views"],
                       "account_median": base, "ratio": round(ratio, 1), "mechanic": "", "our_version": ""}
                if p.get("followers"):
                    row["views_per_follower"] = round(p["views"] / p["followers"], 1)
                hits.append(row)
    hits.sort(key=lambda r: -r["ratio"])
    return hits, skipped


def posts_from_listing(data, url):
    name = data.get("uploader_id") or data.get("channel") or data.get("uploader") or url
    return [{"account": name, "url": e.get("webpage_url") or e.get("url"), "title": e.get("title"),
             "views": e.get("view_count"),
             "followers": e.get("channel_follower_count") or data.get("channel_follower_count")}
            for e in data.get("entries") or [] if e]


FIELDS = "%(.{uploader_id,channel,uploader,webpage_url,title,view_count,channel_follower_count})j"


def details(url, limit):
    """Open each video for its view count: slow (a second or two each), for listings that leave views out."""
    r = subprocess.run(["yt-dlp", "--ignore-config", "--ignore-errors", "--skip-download", "--playlist-end", str(limit),
                        "--print", FIELDS, "--", url], capture_output=True, text=True, timeout=60 + 15 * limit)
    rows = []
    for line in r.stdout.splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def listing(url, limit):
    if not url.startswith(("https://", "http://")):
        raise ValueError(f"not a link: {url}")
    r = subprocess.run(["yt-dlp", "--ignore-config", "--flat-playlist", "-J", "--playlist-end", str(limit), "--", url],
                       capture_output=True, text=True, timeout=180)
    try:
        data = json.loads(r.stdout or "null")
    except json.JSONDecodeError:
        data = None
    if not data:
        lines = r.stderr.strip().splitlines()
        raise ValueError(lines[-1] if lines else "yt-dlp returned nothing")
    if data.get("entries") and not any(e and e.get("view_count") is not None for e in data["entries"]):
        rows = details(url, min(limit, DETAIL_CAP))    # YouTube Shorts tabs list no views
        if rows:
            data = {**rows[0], **{k: v for k, v in data.items() if v is not None}, "entries": rows}
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("urls", nargs="+")
    s.add_argument("--limit", type=int, default=60)
    r = sub.add_parser("rank")
    r.add_argument("file")
    for p in (s, r):
        p.add_argument("--min-ratio", type=float, default=5.0)
        p.add_argument("--out")
    a = ap.parse_args(argv)
    if a.min_ratio <= 0 or (a.cmd == "scan" and a.limit < 1):
        ap.error("--min-ratio and --limit must be above 0")

    posts, errors = [], {}
    if a.cmd == "rank":
        try:
            with open(a.file, encoding="utf-8") as f:
                posts = json.load(f)
        except (OSError, ValueError) as e:
            print(f"outliers: can't read {a.file}: {e}", file=sys.stderr)
            return 2
        if not isinstance(posts, list) or not all(isinstance(p, dict) for p in posts):
            print("outliers: expected a JSON list of posts", file=sys.stderr)
            return 2
    else:
        if not shutil.which("yt-dlp"):
            print("outliers: yt-dlp is not installed", file=sys.stderr)
            return 2
        for url in a.urls:
            try:
                posts += posts_from_listing(listing(url, a.limit), url)
            except (ValueError, subprocess.TimeoutExpired) as e:
                errors[url] = str(e)[:300]

    hits, skipped = rank(posts, a.min_ratio)
    for h in hits:
        print(f"{h['ratio']:>7.1f}x  {h['views']:>12,}  {h['account']}  {(h['title'] or '')[:60]}  {h['url']}")
    for k, v in {**skipped, **errors}.items():
        print(f"skipped  {k}: {v}", file=sys.stderr)
    ranked_any = len({p.get("account") for p in posts if p.get("account")}) > len(skipped)
    print(f"{len(hits)} outliers at {a.min_ratio:g}x or more, from {len(posts)} videos")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"min_ratio": a.min_ratio, "outliers": hits, "skipped": skipped, "errors": errors}, f, indent=2)
    return 0 if ranked_any else 1


if __name__ == "__main__":
    sys.exit(main())
