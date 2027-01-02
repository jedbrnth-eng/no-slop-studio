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
import math
import os
import shutil
import statistics
import subprocess
import sys

MIN_VIDEOS = 8
DETAIL_CAP = 30   # videos opened one by one when a listing shows no views


def number(v):
    """A whole count from 0 up, else None. Text, booleans, infinity and absurd sizes are not view counts."""
    ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0 <= v < 1e13
    return int(v) if ok else None


def clean(posts):
    """Well-formed posts, one per account and link (the highest count wins when a link is listed twice)."""
    out, seen = [], {}
    for p in posts:
        if not isinstance(p, dict) or not isinstance(p.get("account"), str) or not p["account"]:
            continue
        q = {"account": p["account"], "url": p["url"] if isinstance(p.get("url"), str) else None,
             "title": str(p["title"]) if p.get("title") is not None else None,
             "views": number(p.get("views")), "followers": number(p.get("followers")) or None}
        key = (q["account"], q["url"])
        if q["url"] and key in seen:
            old = seen[key]["views"]
            if q["views"] is not None and (old is None or q["views"] > old):
                seen[key].update(q)
            continue
        seen[key] = q
        out.append(q)
    return out


def rank(posts, min_ratio=5.0):
    """(ranked outliers, skipped accounts). Posts with no view count are ignored, not counted as zero."""
    accounts = {}
    for p in clean(posts):
        mine = accounts.setdefault(p["account"], [])
        if p["views"] is not None:
            mine.append(p)
    hits, skipped = [], {}
    for name, mine in accounts.items():
        if len(mine) < MIN_VIDEOS:
            skipped[name] = f"{len(mine)} videos with a view count, need {MIN_VIDEOS}"
            continue
        for i, p in enumerate(mine):
            base = statistics.median(q["views"] for j, q in enumerate(mine) if j != i)
            if base <= 0:
                continue
            ratio = p["views"] / base
            if ratio >= min_ratio:
                row = {"account": name, "url": p["url"], "title": p["title"], "views": p["views"],
                       "account_median": base, "ratio": round(ratio, 1), "mechanic": "", "our_version": ""}
                if p["followers"]:
                    row["views_per_follower"] = round(p["views"] / p["followers"], 1)
                hits.append(row)
    hits.sort(key=lambda r: -r["ratio"])
    return hits, skipped


def owner(d):
    return d.get("uploader_id") or d.get("channel") or d.get("uploader")


def videos(data):
    """Entries of a listing, with a channel's nested tabs (Videos, Shorts) flattened."""
    entries = data.get("entries")
    for e in entries if isinstance(entries, list) else []:
        if isinstance(e, dict):
            if isinstance(e.get("entries"), list):
                yield from videos(e)
            else:
                yield e


def posts_from_listing(data, url):
    """A playlist can mix creators, so each video belongs to its own uploader when the listing names one."""
    def followers(e):
        same = not owner(e) or owner(e) == owner(data)     # never lend the playlist owner's followers to someone else
        return e.get("channel_follower_count") or (data.get("channel_follower_count") if same else None)

    return [{"account": owner(e) or owner(data) or url, "url": e.get("webpage_url") or e.get("url"),
             "title": e.get("title"), "views": e.get("view_count"),
             "followers": followers(e)}
            for e in videos(data)]


FIELDS = "%(.{uploader_id,channel,uploader,webpage_url,title,view_count,channel_follower_count})j"


def details(url, limit):
    """Open each video for its view count: slow (a second or two each), for listings that leave views out."""
    r = subprocess.run(["yt-dlp", "--ignore-config", "--ignore-errors", "--skip-download", "--playlist-end", str(limit),
                        "--print", FIELDS, "--", url], capture_output=True, text=True, timeout=60 + 15 * limit)
    rows = []
    for line in r.stdout.splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def listing(url, limit):
    if not url.lower().startswith(("https://", "http://")):
        raise ValueError(f"not a link: {url}")
    r = subprocess.run(["yt-dlp", "--ignore-config", "--flat-playlist", "-J", "--playlist-end", str(limit), "--", url],
                       capture_output=True, text=True, timeout=180)
    try:
        data = json.loads(r.stdout or "null")
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        lines = r.stderr.strip().splitlines()
        raise ValueError(lines[-1] if lines else "yt-dlp returned nothing")
    found = list(videos(data))
    if found and not any(number(e.get("view_count")) is not None for e in found):
        rows = details(url, min(limit, DETAIL_CAP))    # YouTube Shorts tabs list no views
        if rows:
            data = {**data, "entries": rows}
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
        if not isinstance(posts, list):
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

    total, posts = len(posts), clean(posts)
    hits, skipped = rank(posts, a.min_ratio)
    for h in hits:
        print(f"{h['ratio']:>7.1f}x  {h['views']:>12,}  {h['account']}  {(h['title'] or '')[:60]}  {h['url']}")
    for k, v in {**skipped, **errors}.items():
        print(f"skipped  {k}: {v}", file=sys.stderr)
    ranked_any = len({p["account"] for p in posts}) > len(skipped)
    dropped = f" ({total - len(posts)} repeated or unreadable left out)" if total > len(posts) else ""
    print(f"{len(hits)} outliers at {a.min_ratio:g}x or more, from {len(posts)} videos{dropped}")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"min_ratio": a.min_ratio, "outliers": hits, "skipped": skipped, "errors": errors}, f, indent=2)
    return 0 if ranked_any else 1


if __name__ == "__main__":
    sys.exit(main())
