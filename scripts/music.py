#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy"]
# ///
"""music: find the real song an edit should use, prove it fits, cut to its beat, and keep the licence honest.

  uv run scripts/music.py sources [--live]                       what works here: Edits MCP, yt-dlp, ffmpeg, chart sites
  uv run scripts/music.py trends --platform tiktok|charts|youtube|reels|all --region TH --limit 20 --out trends.json
  uv run scripts/music.py search --vibe "city pop funk 115-125 bpm" --niche "thai street food reels" --region TH \
        [--hashtag thaistreetfood] [--urls links.txt] [--trends trends.json] [--analyze-top 3] --out jobs/x/music
  uv run scripts/music.py licensed --vibe "funk" --source fma,ccmixter --limit 10      CC tracks you can bake in
  uv run scripts/music.py fetch <url|"ytsearch1:artist title"> --out jobs/x/music/ref   local preview + provenance
  uv run scripts/music.py analyze <audio> [--target-bpm 120] [--out beats.json]       BPM, beat grid, drops, loudness
  uv run scripts/music.py mark <video> --uses <audio>      record which song a cut carries; unlicensed -> DRAFT
  uv run scripts/music.py check <video|dir>                exit 1 if any export still carries an unlicensed song

The licence rule this tool enforces:
  - A trending song found here is copyrighted. It is for PICKING and BEAT-SYNCING on this Mac only. `fetch` saves it
    with kind "music-reference" and licence "unlicensed: preview only, add the track in-app (Instagram/TikTok
    library) when posting".
  - The published post gets the song through the platform's own library (Instagram / Edits / TikTok "add sound").
    That is what licenses it. Export the master with SFX only, and hand over the song name and in-point.
  - Any file exported with an unlicensed song inside is a DRAFT: `mark` names it *.DRAFT.<ext> and writes that into
    provenance.json; `check` fails on it. Use drafts for the owner's review, never for posting or ads.
  - Business / brand accounts: Instagram business accounts can't use most popular music, and ads can't use it at
    all. Pick from the platform's commercial library (Meta Sound Collection, TikTok Commercial Music Library) or a
    CC0 / CC BY track (`licensed`), whose licence you read on the track's own page.

Instagram / Edits: when Meta's Edits for Mac automation server is on (127.0.0.1:19501), the AGENT uses its MCP tools
to search Instagram's licensed library, check `licensedMusicStatus`, and add the picked song to the project. This
script only detects it (`sources`); it never needs it. Instagram's trending list itself is phone-only; the owner can
read it, or paste reel links into --urls.

No API keys, no logins, no cookies. Network is only used by trends/search/licensed/fetch.
"""
import argparse
import html
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import urllib.parse
import urllib.request
import wave
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safeio  # noqa: E402  (same folder; stdlib only)
DATA = os.path.join(HERE, "data", "music_sources.json")

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
UNLICENSED = "unlicensed: preview only, add the track in-app (Instagram/TikTok library) when posting"
BUSINESS_NOTE = ("Business/brand account: Instagram business accounts can't use most popular music and ads can't use "
                 "it at all. Use Meta Sound Collection, TikTok Commercial Music Library, or a CC0/CC BY track.")
EDITS_PORT = 19501
ORIGINAL_RE = re.compile(r"^(original (sound|audio)|sonido original|som original|son original|suara asli|"
                         r"เสียงต้นฉบับ|オリジナル楽曲)\b", re.I)
STOP_WORDS = {"reels", "reel", "shorts", "short", "tiktok", "tiktoks", "instagram", "ig", "videos", "video",
              "content", "edits", "edit", "posts", "post", "for", "the", "a", "an", "of", "and", "in", "on"}


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_sources():
    with open(DATA, encoding="utf-8") as fh:
        return json.load(fh)


def http_get(url, timeout=25, headers=None, retries=1):
    last = None
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
                                                       **(headers or {})})
            with safeio.urlopen(req, timeout=timeout) as r:
                return r.status, safeio.read_capped(r, safeio.MAX_PAGE_BYTES).decode("utf-8", "replace")
        except Exception as e:  # network errors are reported, never raised to the user as a traceback
            last = e
            if isinstance(e, safeio.UnsafeError):
                break
    return getattr(last, "code", 0) or 0, safeio.redact(str(last))


def ytdlp_bin():
    return shutil.which("yt-dlp") or (os.path.expanduser("~/.local/bin/yt-dlp")
                                      if os.path.exists(os.path.expanduser("~/.local/bin/yt-dlp")) else None)


def ffmpeg_bin():
    return shutil.which("ffmpeg") or ("/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else None)


def ytdlp_json(args, timeout=120):
    """args = options..., target. The target (URL or ytsearch query, often from scraped data) goes after `--` so
    a value like `--exec=...` is never read as an option; --ignore-config keeps a user's yt-dlp config out of it."""
    exe = ytdlp_bin()
    if not exe:
        raise RuntimeError("yt-dlp not found (brew install yt-dlp, or uv tool install yt-dlp)")
    r = subprocess.run([exe, "--ignore-config", "--no-warnings", "--socket-timeout", "20"] + args[:-1]
                       + ["--", args[-1]], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError((r.stderr or "yt-dlp failed").strip().splitlines()[-1][:300])
    return json.loads(r.stdout.strip().splitlines()[-1]) if "-j" in args else json.loads(r.stdout)


# ---------------------------------------------------------------- normalising songs

def norm_key(title, artist=""):
    t = (title or "").lower()
    t = re.sub(r"[\(\[][^\)\]]*(official|video|audio|lyric|visuali[sz]er|mv|remaster|hd|4k)[^\)\]]*[\)\]]", "", t)
    t = re.sub(r"\b(feat\.?|ft\.?)\s.*$", "", t)
    a = (artist or "").lower().split(",")[0]
    a = re.sub(r"\b(feat\.?|ft\.?)\s.*$", "", a)
    key = re.sub(r"[^\w]+", " ", (a + " - " + t) if a else t, flags=re.U).strip()
    return re.sub(r"\s+", " ", key)


def is_original(sound):
    s = (sound or "").strip()
    return not s or bool(ORIGINAL_RE.match(s)) or s.lower().startswith("original sound -")


def niche_tags(niche, extra=None):
    words = [w for w in re.findall(r"[\w']+", (niche or "").lower(), flags=re.U) if w not in STOP_WORDS]
    tags = []
    if words:
        tags.append("".join(words))
        if len(words) >= 3:
            tags.append("".join(words[-2:]))
    for t in extra or []:
        t = t.lstrip("#").strip().lower()
        if t:
            tags.insert(0, t)
    out = []
    for t in tags:
        if t not in out:
            out.append(t)
    return out


def parse_bpm_range(text):
    m = re.search(r"(\d{2,3})\s*(?:-|–|to)\s*(\d{2,3})\s*bpm", text or "", re.I)
    if m:
        a, b = sorted((int(m.group(1)), int(m.group(2))))
        return [a, b]
    m = re.search(r"(\d{2,3})\s*bpm", text or "", re.I)
    if m:
        v = int(m.group(1))
        return [v - 3, v + 3]
    return None


def bpm_fits(bpm, rng, tol=0.06):
    """A track fits when it, its half or its double sits in the range (allowing a ~6% stretch)."""
    if not bpm or not rng:
        return None
    lo, hi = rng[0] * (1 - tol), rng[1] * (1 + tol)
    return any(lo <= b <= hi for b in (bpm, bpm / 2, bpm * 2))


# ---------------------------------------------------------------- trend parsers (pure, tested offline)

def parse_tokchart(page):
    """Tokchart chart pages carry the visible top 10 as schema.org JSON-LD (ItemList of MusicRecording)."""
    out = []
    for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            d = json.loads(blob)
        except ValueError:
            continue
        ent = d.get("mainEntity") if isinstance(d, dict) else None
        if not isinstance(ent, dict) or ent.get("@type") != "ItemList":
            continue
        for li in ent.get("itemListElement", []):
            it = li.get("item", {})
            arts = it.get("byArtist") or []
            if isinstance(arts, dict):
                arts = [arts]
            out.append({"rank": li.get("position"), "title": html.unescape(it.get("name", "")),
                        "artist": ", ".join(html.unescape(a.get("name", "")) for a in arts),
                        "genre": it.get("genre")})
        date = d.get("dateModified")
        for o in out:
            o["chart_date"] = date
    return out


def parse_apple(text):
    d = json.loads(text)
    feed = d.get("feed", {})
    return [{"rank": i + 1, "title": r.get("name"), "artist": r.get("artistName"), "url": r.get("url"),
             "genre": ", ".join(g.get("name", "") for g in r.get("genres", []) if g.get("name") != "Music"),
             "chart_date": (feed.get("updated") or "")[:10]} for i, r in enumerate(feed.get("results", []))]


def _strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def parse_kworb(page):
    """kworb Spotify daily / YouTube weekly tables: rank, 'Artist - Title', first number column = streams."""
    title = _strip((re.findall(r"<title>(.*?)</title>", page, re.S) or [""])[0])
    week = re.findall(r"(?:Week ending|Last updated:?)\s*([\d/.-]+)", page)
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 4 or not cells[0].strip().isdigit():
            continue
        name = _strip(cells[2])
        artist, _, song = name.partition(" - ")
        nums = [int(_strip(c).replace(",", "")) for c in cells[3:] if re.fullmatch(r"[\d,]{4,}", _strip(c))]
        out.append({"rank": int(cells[0]), "title": song or name, "artist": artist if song else "",
                    "streams": nums[0] if nums else None, "chart": title, "chart_date": week[0] if week else None})
    return out


def parse_short_page(page):
    """A YouTube Short's watch page: the sound line shown under the video, its view count, owner, title."""
    def first(pat):
        m = re.search(pat, page)
        return html.unescape(json.loads('"%s"' % m.group(1))) if m else None
    sound = first(r'"soundAttributionTitle":\{"content":"((?:[^"\\]|\\.)*)"')
    views = re.search(r'"viewCount":"(\d+)"', page)
    title = (first(r'<meta name="title" content="([^"]*)"') or first(r'"title":\{"simpleText":"((?:[^"\\]|\\.)*)"'))
    return {"sound": sound, "original": is_original(sound), "views": int(views.group(1)) if views else None,
            "channel": first(r'"ownerChannelName":"((?:[^"\\]|\\.)*)"'), "title": title}


def rank_songs(uses):
    """uses: [{title, artist, views, source, url, creator}]. Score = distinct uses x log10(1 + summed views),
    so ten small creators beat one viral outlier and a song nobody watched scores near 0."""
    agg = {}
    for u in uses:
        if is_original(u.get("title")):
            continue
        k = norm_key(u.get("title"), u.get("artist"))
        if not k:
            continue
        a = agg.setdefault(k, {"title": u.get("title"), "artist": u.get("artist") or "", "uses": 0, "views": 0,
                               "creators": set(), "examples": [], "sources": set()})
        a["uses"] += 1
        a["views"] += int(u.get("views") or 0)
        if u.get("creator"):
            a["creators"].add(u["creator"])
        a["sources"].add(u.get("source", "?"))
        if u.get("url") and len(a["examples"]) < 3:
            a["examples"].append(u["url"])
    out = []
    for k, a in agg.items():
        a["score"] = round(a["uses"] * math.log10(1 + a["views"]), 2)
        a["creators"] = sorted(a["creators"])
        a["sources"] = sorted(a["sources"])
        a["key"] = k
        out.append(a)
    return sorted(out, key=lambda x: (-x["score"], -x["views"]))


def match_charts(song, charts):
    """Which trend entries name the same song (title match, artist match when both sides have one)."""
    t = norm_key(song.get("title"))
    a = norm_key(song.get("artist") or "")
    hits = []
    for c in charts:
        ct = norm_key(c.get("title"))
        if not t or not ct or not (t == ct or (len(t) > 5 and (t in ct or ct in t))):
            continue
        ca = norm_key(c.get("artist") or "")
        if a and ca and a.split()[0] not in ca and ca.split()[0] not in a:
            continue
        hits.append("%s #%s" % (c.get("source"), c.get("rank")))
    return hits


# ---------------------------------------------------------------- Edits / MCP detection

def config_mentions_port(path, port):
    """True when an agent config wires an MCP server at 127.0.0.1/localhost:<port>. Reads only what it needs:
    for ~/.claude.json the mcpServers entries (global and per project); for YAML/TOML the lines that name the
    port. Returns a bool; nothing from the file is kept, printed, logged or sent. NSS_NO_CONFIG_SCAN=1 skips it."""
    needle = ":%d" % port
    try:
        if path.endswith(".json"):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            servers = list((data.get("mcpServers") or {}).values())
            for proj in (data.get("projects") or {}).values():
                servers += list(((proj or {}).get("mcpServers") or {}).values())
            for sv in servers:
                sv = sv if isinstance(sv, dict) else {}
                fields = [sv.get("url"), sv.get("command")] + list(sv.get("args") or [])
                if any(isinstance(f, str) and needle in f and ("127.0.0.1" in f or "localhost" in f)
                       for f in fields):
                    return True
            return False
        with open(path, encoding="utf-8", errors="ignore") as fh:
            return any(needle in line and ("127.0.0.1" in line or "localhost" in line) for line in fh)
    except (OSError, ValueError, AttributeError):
        return False


def edits_status():
    apps = [p for p in ("/Applications/Edits.app", os.path.expanduser("~/Applications/Edits.app"))
            if os.path.isdir(p)]
    version = None
    if apps:
        try:
            import plistlib
            with open(os.path.join(apps[0], "Contents", "Info.plist"), "rb") as fh:
                pl = plistlib.load(fh)
            if pl.get("CFBundleIdentifier") != "com.burbn.basel.mac":
                apps = []
            version = pl.get("CFBundleShortVersionString")
        except Exception:
            pass
    listening = False
    try:
        with socket.create_connection(("127.0.0.1", EDITS_PORT), timeout=0.5):
            listening = True
    except OSError:
        pass
    configured = []
    if os.environ.get("NSS_EDITS_MCP"):
        configured.append("env NSS_EDITS_MCP")
    if not os.environ.get("NSS_NO_CONFIG_SCAN"):
        for p in ("~/.claude.json", "~/.hermes/config.yaml", "~/.codex/config.toml"):
            if config_mentions_port(os.path.expanduser(p), EDITS_PORT):
                configured.append(p)
    state = ("live" if listening and configured else "server-on-not-wired" if listening
             else "installed-server-off" if apps else "absent")
    how = {
        "live": "Agent: use the Edits MCP tools (search the music library by artist + title, check "
                "licensedMusicStatus, addSongToComposition). Trend data still comes from `trends`.",
        "server-on-not-wired": "Edits server is on but no client config points at it. Owner: copy the Claude Code "
                               "command from Edits > Settings > Automation and run it in Terminal.",
        "installed-server-off": "Edits is installed. Owner: Edits > Settings > Automation > Enable Automation "
                                "Server, then run the copied Claude Code command (it holds a token: keep it out of chat).",
        "absent": "No Edits app. Everything here works without it: add the song in the Instagram app when posting.",
    }[state]
    return {"state": state, "app": apps[0] if apps else None, "version": version, "port": EDITS_PORT,
            "listening": listening, "configured_in": configured, "how": how,
            "other_ig_mcp": os.environ.get("NSS_IG_DATA_MCP") or None}


def cmd_sources(a):
    src = load_sources()
    es = edits_status()
    print("Edits for Mac MCP: %s%s" % (es["state"], (" (v%s)" % es["version"]) if es["version"] else ""))
    print("  " + es["how"])
    if es["other_ig_mcp"]:
        print("  Instagram data MCP named in NSS_IG_DATA_MCP: %s (agent calls it; this script does not)" % es["other_ig_mcp"])
    print("yt-dlp: %s   ffmpeg: %s" % (ytdlp_bin() or "MISSING", ffmpeg_bin() or "MISSING"))
    print("\nTrend sources (status from %s):" % DATA.replace(os.path.expanduser("~"), "~"))
    for s in src["trend_sources"] + src["licensed_sources"]:
        line = "  %-24s %-7s %s" % (s["id"], s["status"], s.get("notes", "")[:90])
        if a.live and s["status"] == "ok" and "{" not in s["url"]:
            st, _ = http_get(s["url"], timeout=15, retries=0)
            line += "  [live http %s]" % st
        print(line)
    print("\nMCP options (none required):")
    for m in src["mcp_options"]:
        print("  %-20s %-5s %s" % (m["id"], m["cost"], m["url"]))
    return 0


# ---------------------------------------------------------------- trends

def fetch_trends(platform, region, limit):
    src = load_sources()
    region = (region or "US").upper()
    out, notes = [], []
    tok = next(s for s in src["trend_sources"] if s["id"] == "tokchart")
    if platform in ("tiktok", "reels", "all"):
        path = tok["regions"].get(region)
        if not path:
            notes.append("tokchart has no %s chart: using worldwide" % region)
            path = tok["regions"]["WW"]
        st, page = http_get("https://tokchart.com" + path)
        rows = parse_tokchart(page) if st == 200 else []
        notes.append("tokchart %s: http %s, %d songs" % (path, st, len(rows)))
        out += [dict(r, source="tiktok:tokchart", region=region if path != tok["regions"]["WW"] else "WW") for r in rows]
    if platform in ("charts", "reels", "all"):
        cc = region.lower()
        st, txt = http_get("https://rss.marketingtools.apple.com/api/v2/%s/music/most-played/%d/songs.json"
                           % (cc, min(max(limit, 10), 100)), retries=2)
        rows = parse_apple(txt) if st == 200 else []
        notes.append("apple %s: http %s, %d songs" % (cc, st, len(rows)))
        out += [dict(r, source="apple-music:" + cc, region=region) for r in rows[:limit]]
        st, page = http_get("https://kworb.net/spotify/country/%s_daily.html" % cc)
        rows = parse_kworb(page) if st == 200 else []
        notes.append("kworb spotify %s: http %s, %d songs" % (cc, st, len(rows)))
        out += [dict(r, source="spotify:" + cc, region=region) for r in rows[:limit]]
    if platform in ("youtube", "reels", "all"):
        cc = region.lower()
        st, page = http_get("https://kworb.net/youtube/insights/%s.html" % cc)
        rows = parse_kworb(page) if st == 200 else []
        notes.append("kworb youtube %s: http %s, %d songs%s" % (
            cc, st, len(rows), (" (chart %s)" % rows[0]["chart_date"]) if rows and rows[0].get("chart_date") else ""))
        out += [dict(r, source="youtube:" + cc, region=region) for r in rows[:limit]]
    if platform == "reels":
        es = edits_status()
        notes.append("Instagram has no logged-out trend list. Proxies above: TikTok chart + local streaming and "
                     "YouTube charts. Edits MCP: %s. Owner check: Instagram app > Reels > audio, or the "
                     "Professional Dashboard trending audio (US only)." % es["state"])
    return out, notes


def cmd_trends(a):
    rows, notes = fetch_trends(a.platform, a.region, a.limit)
    for n in notes:
        print("# " + n)
    for r in rows:
        extra = r.get("genre") or (("%s streams" % format(r["streams"], ",")) if r.get("streams") else "")
        print("%-18s #%-3s %s - %s  %s" % (r["source"], r["rank"], r.get("artist", ""), r.get("title", ""), extra))
    doc = {"date": now_iso(), "platform": a.platform, "region": a.region, "notes": notes, "items": rows,
           "licence": UNLICENSED}
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
        print("-> " + a.out)
    return 0 if rows else 1


# ---------------------------------------------------------------- search (vibe + niche research)

def shorts_for_tag(tag, n):
    d = ytdlp_json(["--flat-playlist", "-J", "--playlist-end", str(n),
                    "https://www.youtube.com/hashtag/%s/shorts" % urllib.parse.quote(tag)], timeout=120)
    return [e.get("url") for e in d.get("entries") or [] if e.get("url")]


def niche_uses(tags, per_tag, urls, log):
    uses, seen = [], set()
    for tag in tags:
        try:
            links = shorts_for_tag(tag, per_tag)
        except Exception as e:
            log("#%s shorts: %s" % (tag, e))
            continue
        log("#%s: %d shorts" % (tag, len(links)))
        for u in links:
            if u in seen:
                continue
            seen.add(u)
            st, page = http_get(u, headers={"Cookie": "CONSENT=YES+1"}, retries=0)
            if st != 200:
                continue
            p = parse_short_page(page)
            uses.append({"title": p["sound"], "artist": "", "views": p["views"], "creator": p["channel"], "url": u,
                         "source": "yt-shorts#" + tag, "original": p["original"], "video_title": p["title"]})
    for u in urls or []:
        try:
            safeio.check_url(u)
            j = ytdlp_json(["-j", "--skip-download", u], timeout=90)
        except Exception as e:
            log("url %s: %s" % (u[:60], e))
            continue
        uses.append({"title": j.get("track") or j.get("alt_title"), "artist": j.get("artist") or
                     ", ".join(j.get("artists") or []), "views": j.get("view_count"), "url": u,
                     "creator": j.get("channel") or j.get("uploader"), "source": j.get("extractor_key", "url"),
                     "original": not j.get("track")})
    return uses


def vibe_results(vibe, n, max_len=420):
    """Single tracks only: DJ mixes and hour-long compilations (> max_len s) are dropped."""
    q = re.sub(r"\d{2,3}\s*(?:-|–|to)?\s*\d{0,3}\s*bpm", "", vibe, flags=re.I).strip()
    d = ytdlp_json(["--flat-playlist", "-J", "ytsearch%d:%s song" % (n * 2, q)], timeout=120)
    out = []
    for e in d.get("entries") or []:
        dur = e.get("duration")
        mixy = re.search(r"\bmix\b|compilation|playlist|\d+ tracks", e.get("title") or "", re.I)
        if mixy or (dur and (dur > max_len or dur < 45)):
            continue
        if len(out) >= n:
            break
        out.append({"rank": len(out) + 1, "title": e.get("title"), "channel": e.get("channel") or e.get("uploader"),
                    "views": e.get("view_count"), "duration": e.get("duration"), "url": e.get("url"),
                    "source": "yt-vibe"})
    return out


def cmd_search(a):
    os.makedirs(a.out, exist_ok=True)
    log_lines = []

    def log(s):
        log_lines.append(s)
        print("# " + s, flush=True)

    rng = parse_bpm_range(a.vibe)
    tags = niche_tags(a.niche, a.hashtag)
    log("vibe %r -> bpm range %s; niche %r -> hashtags %s" % (a.vibe, rng, a.niche, tags))
    urls = []
    if a.urls:
        with open(a.urls, encoding="utf-8") as fh:
            urls = [x.strip() for x in fh if x.strip() and not x.startswith("#")]
    uses = niche_uses(tags, a.per_tag, urls, log) if (tags or urls) else []
    n_orig = sum(1 for u in uses if u.get("original"))
    log("niche: %d videos read, %d with a named song, %d original audio" % (len(uses), len(uses) - n_orig, n_orig))
    ranked = rank_songs(uses)
    charts = []
    if a.trends:
        with open(a.trends, encoding="utf-8") as fh:
            charts = json.load(fh).get("items", [])
    elif not a.no_trends:
        charts, notes = fetch_trends("all", a.region, 30)
        for n in notes:
            log(n)
    for s in ranked:
        s["charts"] = match_charts(s, charts)
    vibe = []
    try:
        vibe = vibe_results(a.vibe, a.vibe_n, a.max_length)
    except Exception as e:
        log("vibe search: %s" % e)
    for v in vibe:
        v["charts"] = match_charts({"title": v["title"]}, charts)

    analysed = []
    if a.analyze_top:
        picks = [("ytsearch1:%s %s" % (s["artist"], s["title"])).strip() for s in ranked[:a.analyze_top]]
        picks += [v["url"] for v in vibe[:max(0, a.analyze_top - len(picks))]]
        for p in picks:
            try:
                f = fetch(p, os.path.join(a.out, "previews"), query=a.vibe, max_seconds=a.preview_seconds)
                r = analyze(f["path"], target_bpm=(sum(rng) / 2 if rng else None))
                fits = bpm_fits(r["bpm"], rng)
                analysed.append({"query": p, "file": f["path"], "title": f["title"], "bpm": r["bpm"],
                                 "fits_range": fits, "first_drop": (r["drops"] or [{}])[0].get("t"),
                                 "lufs": r["loudness"].get("integrated_lufs")})
                log("analysed %s: %.1f bpm, fits %s" % (f["title"][:50], r["bpm"], fits))
            except Exception as e:
                log("analyse %s: %s" % (p[:60], e))

    doc = {"date": now_iso(), "vibe": a.vibe, "bpm_range": rng, "niche": a.niche, "hashtags": tags,
           "region": a.region, "business_account": a.business, "licence": UNLICENSED,
           "niche_songs": ranked[:a.limit], "vibe_results": vibe, "analysed": analysed,
           "uses": uses, "chart_items": len(charts), "log": log_lines,
           "edits_mcp": edits_status()["state"]}
    jp = os.path.join(a.out, "music_search.json")
    with open(jp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
    mp = os.path.join(a.out, "MUSIC.md")
    with open(mp, "w", encoding="utf-8") as fh:
        fh.write(render_md(doc))
    print("-> %s, %s" % (jp, mp))
    return 0


def cell(x):
    return str(x if x is not None else "-").replace("|", "/").replace("\n", " ")


def render_md(doc):
    L = ["# Music shortlist: %s" % (doc["niche"] or doc["vibe"]), "",
         "Vibe: %s (bpm range %s). Region %s. Searched %s." % (doc["vibe"], doc["bpm_range"] or "not given",
                                                             doc["region"], doc["date"][:16]),
         "", "**Licence:** every song below is copyrighted. Use it here to pick and to cut to the beat. The post "
         "gets the song from the platform's own library when it is published. A file exported with the song "
         "inside is a DRAFT (`music.py mark`).", ""]
    if doc.get("business_account"):
        L += ["**%s**" % BUSINESS_NOTE, ""]
    L += ["## What the niche actually uses", "",
          "Hashtags read: %s. Score = uses x log10(1 + views)." % ", ".join("#" + t for t in doc["hashtags"]), "",
          "| # | song | uses | creators | views | on charts | example |", "|---|---|---|---|---|---|---|"]
    for i, s in enumerate(doc["niche_songs"], 1):
        L.append("| %d | %s%s | %d | %d | %s | %s | %s |" % (
            i, cell(s["title"]), (" - " + cell(s["artist"])) if s["artist"] else "", s["uses"], len(s["creators"]),
            format(s["views"], ","), ", ".join(s.get("charts") or []) or "-", (s["examples"] or ["-"])[0]))
    if not doc["niche_songs"]:
        L.append("| - | no named songs found (most niche videos used original audio) | | | | | |")
    n_orig = sum(1 for u in doc["uses"] if u.get("original"))
    L += ["", "%d of %d niche videos used original audio." % (n_orig, len(doc["uses"])), "",
          "## Vibe search (title match only, BPM unverified)", "",
          "Single tracks only (mixes dropped). Under 5,000 views is marked *low*: often a stock or AI-generated "
          "upload with a keyword title. Prefer songs people actually play.", "",
          "| # | title | channel | views | length | url |", "|---|---|---|---|---|---|"]
    for v in doc["vibe_results"]:
        L.append("| %d | %s | %s | %s | %s | %s |" % (v["rank"], cell(v["title"]), cell(v.get("channel")),
                                                     (format(v["views"], ",") + (" *low*" if v["views"] < 5000 else ""))
                                                     if v.get("views") else "-",
                                                     v.get("duration") or "-", v["url"]))
    if doc["analysed"]:
        L += ["", "## Measured previews", "", "| title | bpm | fits range | first drop (s) | LUFS |",
              "|---|---|---|---|---|"]
        for r in doc["analysed"]:
            L.append("| %s | %.1f | %s | %s | %s |" % (cell(r["title"]), r["bpm"], r["fits_range"], r["first_drop"],
                                                       r["lufs"]))
    L += ["", "## Pick (agent fills)", "",
          "<<fill: 3 candidates. For each: why it fits the picture (tempo, energy shape, mood), the niche/chart "
          "evidence above, the in-point, and whether it is in the Instagram/TikTok library for this account>>", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- licensed (CC) search

def parse_fma(page):
    out = []
    for raw in re.findall(r"data-track-info='([^']+)'", page):
        try:
            d = json.loads(html.unescape(raw))
        except ValueError:
            continue
        out.append({"title": d.get("title"), "artist": d.get("artistName"), "url": d.get("url"),
                    "audio": d.get("playbackUrl"), "source": "fma",
                    "licence": "CC (filtered: commercial-allowed); read the track page"})
    return out


def parse_ccmixter(text):
    out = []
    for d in json.loads(text):
        files = d.get("files") or []
        out.append({"title": d.get("upload_name"), "artist": d.get("user_real_name") or d.get("user_name"),
                    "url": d.get("file_page_url"), "licence": d.get("license_name"),
                    "licence_url": d.get("license_url"), "source": "ccmixter",
                    "audio": (files[0].get("download_url") if files else None)})
    return out


def cmd_licensed(a):
    q = re.sub(r"\d{2,3}\s*(?:-|–|to)?\s*\d{0,3}\s*bpm", "", a.vibe, flags=re.I).strip()
    rows = []
    for s in a.source.split(","):
        if s == "fma":
            st, page = http_get("https://freemusicarchive.org/search/?adv=1&quicksearch=%s"
                                "&music-filter-CC-attribution-only=1&music-filter-public-domain=1"
                                "&music-filter-commercial-allowed=1&pageSize=%d" % (urllib.parse.quote(q), a.limit))
            rows += parse_fma(page)[:a.limit] if st == 200 else []
            print("# fma: http %s" % st)
        elif s == "ccmixter":
            tags = ",".join(re.findall(r"[a-z]+", q.lower())[:3])
            st, txt = http_get("https://ccmixter.org/api/query?tags=%s&lic=by&f=json&limit=%d&sort=rank"
                               % (urllib.parse.quote(tags), a.limit))
            rows += parse_ccmixter(txt) if st == 200 else []
            print("# ccmixter tags=%s: http %s" % (tags, st))
    for r in rows:
        print("%-9s %s - %s  [%s]  %s" % (r["source"], r["artist"], r["title"], r["licence"], r["url"]))
    print("# Read the licence on each track page and log it in CREDITS.md. NC, ND and SA tracks are out for "
          "branded work. FMA: reject 'AI generated? Yes' when the brief wants human-made music.")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump({"date": now_iso(), "vibe": a.vibe, "items": rows}, fh, indent=2, ensure_ascii=False)
    return 0 if rows else 1


# ---------------------------------------------------------------- fetch

def provenance_entry(path, info, query=None):
    import provenance
    return {"file": os.path.basename(path), "sha256": provenance.sha256_file(path), "kind": "music-reference",
            "licence": UNLICENSED, "source_url": info.get("webpage_url") or info.get("url"),
            "title": info.get("track") or info.get("title"), "author": info.get("artist") or info.get("channel")
            or info.get("uploader"), "provider": "yt-dlp", "model": info.get("extractor_key") or "download",
            "prompt": query or "", "date": now_iso(), "draft_only": True,
            "notes": "Copyrighted reference for picking and beat-sync. Do not publish a file containing it."}


def fetch(url, out, query=None, max_seconds=None):
    os.makedirs(out, exist_ok=True)
    exe = ytdlp_bin()
    if not exe:
        raise RuntimeError("yt-dlp not found")
    safeio.check_url(url)  # http(s) only; and it goes after `--` below so it can never be an option
    args = [exe, "--ignore-config", "--no-warnings", "--no-playlist", "-f", "bestaudio/best", "-x",
            "--audio-format", "m4a",
            "--max-downloads", "1", "-o", os.path.join(out, "%(title).60B [%(id)s].%(ext)s"),
            "--print-json", "--no-simulate"]
    if ffmpeg_bin():
        args += ["--ffmpeg-location", os.path.dirname(ffmpeg_bin())]
    if max_seconds:
        args += ["--download-sections", "*0-%d" % int(max_seconds)]
    r = subprocess.run(args + ["--", url], capture_output=True, text=True, timeout=600)
    lines = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if not lines:
        raise RuntimeError((r.stderr or "download failed").strip().splitlines()[-1][:300])
    info = json.loads(lines[-1])
    base = os.path.splitext(info.get("_filename") or info.get("filename") or "")[0]
    cands = [base + ".m4a", info.get("filepath") or "", info.get("_filename") or ""]
    path = next((c for c in cands if c and os.path.exists(c)), None)
    if not path:
        hits = sorted((os.path.join(out, f) for f in os.listdir(out) if info.get("id", "@@") in f),
                      key=os.path.getmtime)
        path = hits[-1] if hits else None
    if not path:
        raise RuntimeError("downloaded file not found")
    import provenance
    provenance.append(path, provenance_entry(path, info, query))
    return {"path": path, "title": info.get("title"), "url": info.get("webpage_url"), "licence": UNLICENSED,
            "track": info.get("track"), "artist": info.get("artist"), "duration": info.get("duration")}


def cmd_fetch(a):
    f = fetch(a.url, a.out, query=a.query, max_seconds=a.max_seconds)
    print("saved %s\n  %s\n  licence: %s\n  provenance.json updated (kind music-reference)" % (
        f["path"], f["url"], UNLICENSED))
    return 0


# ---------------------------------------------------------------- analyze (numpy only)

def load_audio(path, sr=22050):
    import numpy as np
    if path.lower().endswith(".wav"):
        try:
            with wave.open(path, "rb") as w:
                n, ch, sw, fr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
                raw = w.readframes(n)
            if sw == 2:
                x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
                x = x.reshape(-1, ch).mean(axis=1)
                if fr != sr:
                    idx = np.arange(0, len(x), fr / sr)
                    x = np.interp(idx, np.arange(len(x)), x).astype(np.float32)
                return x, sr
        except wave.Error:
            pass
    ff = ffmpeg_bin()
    if not ff:
        raise RuntimeError("ffmpeg needed to decode %s" % path)
    r = subprocess.run([ff, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, timeout=300)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[-300:])
    return np.frombuffer(r.stdout, dtype="<f4").copy(), sr


def onset_envelope(x, sr, hop=512, n_fft=2048):
    import numpy as np
    if len(x) < n_fft:
        x = np.pad(x, (0, n_fft - len(x)))
    n = 1 + (len(x) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    win = np.hanning(n_fft).astype(np.float32)
    frames = x[idx] * win
    mag = np.abs(np.fft.rfft(frames, axis=1))
    logm = np.log1p(100.0 * mag)
    flux = np.maximum(0.0, np.diff(logm, axis=0)).sum(axis=1)
    flux = np.concatenate([[0.0], flux])
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    low = (freqs >= 30) & (freqs <= 150)
    lowflux = np.concatenate([[0.0], np.maximum(0.0, np.diff(logm[:, low], axis=0)).sum(axis=1)])
    k = max(1, int(round(0.5 * sr / hop)))
    kern = np.ones(k) / k
    flux = np.maximum(0.0, flux - np.convolve(flux, kern, mode="same"))
    if flux.max() > 0:
        flux = flux / flux.max()
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    return flux, lowflux, rms, sr / hop, (n_fft / 2) / sr  # last: frame-centre offset in seconds


def estimate_tempo(env, fps, lo=60.0, hi=200.0, prior=120.0):
    """Autocorrelation with harmonic support (k=1..4) and a log-normal prior around 120 BPM (sd 1 octave).
    Returns (bpm, confidence, scores)."""
    import numpy as np
    e = env - env.mean()
    n = len(e)
    if n < 8:
        return 0.0, 0.0, {}
    ac = np.correlate(e, e, mode="full")[n - 1:]
    ac = ac / (ac[0] + 1e-9)

    def at(lag):
        i = int(lag)
        if i + 1 >= n:
            return 0.0
        f = lag - i
        return ac[i] * (1 - f) + ac[i + 1] * f

    bpms = np.arange(lo, hi + 0.01, 0.25)
    sc = []
    for b in bpms:
        lag = 60.0 * fps / b
        s = sum(at(k * lag) / k for k in (1, 2, 3, 4))
        w = math.exp(-0.5 * (math.log2(b / prior)) ** 2)
        sc.append(max(0.0, s) * w)
    sc = np.array(sc)
    i = int(sc.argmax())
    bpm = float(bpms[i])
    conf = float((sc[i] - sc.mean()) / (sc[i] + 1e-9)) if sc[i] > 0 else 0.0  # 0..1: how far the winner stands out
    return bpm, conf, dict(zip(bpms.tolist(), sc.tolist()))


def track_beats(env, fps, bpm, tightness=100.0):
    """Ellis (2007) dynamic-programming beat tracker on the onset envelope."""
    import numpy as np
    period = 60.0 * fps / bpm
    n = len(env)
    score = env.astype(float).copy()
    back = -np.ones(n, dtype=int)
    lo, hi = int(round(period / 2)), int(round(2 * period))
    for t in range(n):
        a, b = t - hi, t - lo
        if b < 0:
            continue
        a = max(0, a)
        prev = np.arange(a, b + 1)
        pen = -tightness * (np.log((t - prev) / period)) ** 2
        cand = score[prev] + pen
        j = int(cand.argmax())
        if cand[j] > 0:
            score[t] = env[t] + cand[j]
            back[t] = prev[j]
    tail = max(1, int(period))
    t = int(np.argmax(score[-tail:])) + n - tail
    beats = []
    while t >= 0:
        beats.append(t)
        t = back[t]
    return np.array(beats[::-1])


def ebur128(path):
    ff = ffmpeg_bin()
    if not ff:
        return {}
    r = subprocess.run([ff, "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=300)
    s = r.stderr[r.stderr.rfind("Summary:"):]

    def num(pat):
        m = re.search(pat, s)
        return float(m.group(1)) if m else None
    return {"integrated_lufs": num(r"I:\s+(-?[\d.]+) LUFS"), "lra_lu": num(r"LRA:\s+(-?[\d.]+) LU"),
            "true_peak_dbtp": num(r"Peak:\s+(-?[\d.]+) dBFS")}


def analyze(path, target_bpm=None, lo=60.0, hi=200.0, use_ffmpeg_loudness=True):
    import numpy as np
    x, sr = load_audio(path)
    env, lowflux, rms, fps, t0 = onset_envelope(x, sr)
    bpm, conf, _ = estimate_tempo(env, fps, lo, hi, prior=target_bpm or 120.0)
    if target_bpm:  # an octave error is the classic mistake: choose the octave nearest the brief
        bpm = min((bpm / 2, bpm, bpm * 2), key=lambda b: abs(math.log2(b / target_bpm)) if lo / 2 <= b <= hi * 2 else 9)
    bf = track_beats(env, fps, bpm) if bpm else np.array([], dtype=int)
    beats = bf / fps + t0
    if len(beats) > 8:  # refine the tempo from the tracked grid itself: least-squares slope of time vs beat index
        k = np.arange(len(beats))
        bpm = float(60.0 / np.polyfit(k, beats, 1)[0])
    phase_scores = [float(lowflux[bf[p::4]].sum() + 0.5 * env[bf[p::4]].sum()) if len(bf) else 0.0 for p in range(4)]
    phase = int(np.argmax(phase_scores)) if len(bf) else 0
    downbeats = beats[phase::4]
    rms_db = 20 * np.log10(rms + 1e-9)
    bars = []
    for i, d0 in enumerate(downbeats):
        d1 = downbeats[i + 1] if i + 1 < len(downbeats) else len(x) / sr
        a = int(max(0.0, d0 - t0) * fps)
        b = max(a + 1, int(max(0.0, d1 - t0) * fps))
        seg = rms[a:b]
        if bpm and (d1 - d0) < 0.75 * 240.0 / bpm:  # a partial bar at the end is not a section
            continue
        bars.append({"bar": i + 1, "t": round(float(d0), 3),
                     "db": round(float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)), 2) if len(seg) else -120.0})
    drops = []
    for i in range(2, len(bars)):
        # a drop is louder than the bar before it AND the two before it on average
        rise = min(bars[i]["db"] - bars[i - 1]["db"], bars[i]["db"] - (bars[i - 1]["db"] + bars[i - 2]["db"]) / 2)
        if rise >= 3.0:
            drops.append({"t": bars[i]["t"], "bar": bars[i]["bar"], "rise_db": round(rise, 2)})
    drops.sort(key=lambda d: -d["rise_db"])
    drops = drops[:3]
    full = [b for b in bars[:-1]] or bars
    peak = max(full, key=lambda b: b["db"]) if full else None
    brk = min(full[1:] or full, key=lambda b: b["db"]) if full else None
    loud = ebur128(path) if use_ffmpeg_loudness else {}
    loud["peak_dbfs"] = round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 2)
    loud["rms_dbfs"] = round(float(rms_db.mean()), 2)
    lic = None
    try:
        import provenance
        for it in provenance.load(os.path.join(os.path.dirname(os.path.abspath(path)), "provenance.json")):
            if it.get("file") == os.path.basename(path):
                lic = it.get("licence")
    except Exception:
        pass
    bar_s = 240.0 / bpm if bpm else None
    res = {"file": os.path.abspath(path), "duration_s": round(len(x) / sr, 3), "bpm": round(bpm, 2),
           "bpm_alternatives": [round(bpm / 2, 2), round(bpm * 2, 2)], "confidence": round(conf, 2),
           "beat_s": round(60.0 / bpm, 4) if bpm else None, "bar_s": round(bar_s, 4) if bar_s else None,
           "beats": [round(float(b), 3) for b in beats], "downbeats": [round(float(b), 3) for b in downbeats],
           "downbeat_phase": phase, "drops": drops, "peak_bar": peak, "quietest_bar": brk,
           "energy_per_bar": bars, "loudness": loud, "licence": lic,
           "edit_notes": ("Cut on downbeats; hero frame on drops[0].t; shorten by whole bars (%.3f s). "
                          "Tempo estimators can report double/half time: check the snare lands on the grid late "
                          "in the track." % bar_s) if bar_s else ""}
    if target_bpm:
        res["target_bpm"] = target_bpm
        res["stretch_pct"] = round((target_bpm / bpm - 1) * 100, 2) if bpm else None
    if lic and lic.startswith("unlicensed"):
        res["warning"] = "DRAFT ONLY: " + UNLICENSED
    return res


def cmd_analyze(a):
    r = analyze(a.file, target_bpm=a.target_bpm, use_ffmpeg_loudness=not a.no_lufs)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.file)), "beats.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=2)
    print("bpm %.2f (alt %s, confidence %.1f)  bar %.3fs  beats %d  downbeats %d" % (
        r["bpm"], r["bpm_alternatives"], r["confidence"], r["bar_s"] or 0, len(r["beats"]), len(r["downbeats"])))
    for d in r["drops"]:
        print("drop  t=%.2fs bar %d  +%.1f dB" % (d["t"], d["bar"], d["rise_db"]))
    if r["peak_bar"]:
        print("peak  t=%.2fs bar %d  %.1f dB" % (r["peak_bar"]["t"], r["peak_bar"]["bar"], r["peak_bar"]["db"]))
    print("loudness %s" % r["loudness"])
    if r.get("stretch_pct") is not None:
        print("to hit %s bpm: stretch %+.2f%%%s" % (r["target_bpm"], r["stretch_pct"],
                                                   "" if abs(r["stretch_pct"]) <= 6 else "  (over 6%: pick another track)"))
    if r.get("warning"):
        print(r["warning"])
    print("-> " + out)
    return 0


# ---------------------------------------------------------------- mark / check (the DRAFT rule)

def audio_licence(audio):
    import provenance
    for it in provenance.load(os.path.join(os.path.dirname(os.path.abspath(audio)), "provenance.json")):
        if it.get("file") == os.path.basename(audio):
            return it
    return None


def mark(video, uses, rename=True, licence=None):
    import provenance
    ent = audio_licence(uses) if uses and os.path.exists(uses) else None
    lic = licence or (ent or {}).get("licence") or "unknown"
    unlicensed = lic.startswith("unlicensed") or lic == "unknown" or (ent or {}).get("kind") == "music-reference"
    path = video
    if unlicensed and rename and ".DRAFT." not in os.path.basename(video):
        root, ext = os.path.splitext(video)
        path = root + ".DRAFT" + ext
        os.replace(video, path)
    folder = os.path.dirname(os.path.abspath(path))
    lp = os.path.join(folder, "provenance.json")
    items = provenance.load(lp)
    old = next((it for it in items if it.get("file") == os.path.basename(video)), None)
    entry = dict(old or {"kind": "manual"})
    entry.update({"file": os.path.basename(path), "sha256": provenance.sha256_file(path),
                  "music": {"file": os.path.abspath(uses) if uses else None, "title": (ent or {}).get("title"),
                            "source_url": (ent or {}).get("source_url"), "licence": lic},
                  "status": "DRAFT" if unlicensed else "ok", "date": entry.get("date") or now_iso()})
    if unlicensed:
        entry["notes"] = ("DRAFT: carries an unlicensed song (%s). Not for posting or ads. Publish the SFX-only "
                          "master and add the song in the Instagram/TikTok library." % ((ent or {}).get("title") or uses))
    items = [it for it in items if it.get("file") not in (os.path.basename(video), os.path.basename(path))]
    items.append(entry)
    provenance.save(lp, items)
    return path, entry


def cmd_mark(a):
    path, e = mark(a.video, a.uses, rename=not a.no_rename, licence=a.licence)
    print("%s  %s  music licence: %s" % (e["status"], path, e["music"]["licence"]))
    if e["status"] == "DRAFT":
        print("  " + e["notes"])
    return 0


VIDEO_EXTS = (".mp4", ".mov", ".webm", ".m4v")


def check(target):
    import provenance
    rows = []
    for lp in provenance.ledgers_under(target):
        base = os.path.dirname(lp)
        for it in provenance.load(lp):
            f = it.get("file") or ""
            if not f.lower().endswith(VIDEO_EXTS):
                continue
            if os.path.isfile(target) and os.path.basename(target) != f:
                continue
            lic = ((it.get("music") or {}).get("licence") or "")
            draft = it.get("status") == "DRAFT" or lic.startswith("unlicensed") or ".DRAFT." in f
            rows.append(("DRAFT" if draft else "OK", os.path.join(base, f), (it.get("music") or {}).get("title") or "-"))
    folder = target if os.path.isdir(target) else os.path.dirname(os.path.abspath(target))
    for root, _d, names in os.walk(folder):
        for n in names:
            p = os.path.join(root, n)
            if ".DRAFT." in n and n.lower().endswith(VIDEO_EXTS) and not any(r[1] == p for r in rows):
                if os.path.isfile(target) and os.path.abspath(target) != os.path.abspath(p):
                    continue
                rows.append(("DRAFT", p, "named .DRAFT"))
    return rows


def cmd_check(a):
    rows = check(a.target)
    for st, p, t in rows:
        print("%-5s %s  (music: %s)" % (st, p, t))
    drafts = [r for r in rows if r[0] == "DRAFT"]
    if drafts:
        print("%d DRAFT export(s): an unlicensed song is baked in. Review copies only. %s" % (len(drafts), UNLICENSED))
    elif not rows:
        print("no video exports with music records found")
    return 1 if drafts else 0


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sources")
    p.add_argument("--live", action="store_true")
    p.set_defaults(fn=cmd_sources)
    p = sub.add_parser("trends")
    p.add_argument("--platform", default="all", choices=["reels", "tiktok", "youtube", "charts", "all"])
    p.add_argument("--region", default="US")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_trends)
    p = sub.add_parser("search")
    p.add_argument("--vibe", required=True)
    p.add_argument("--niche", default="")
    p.add_argument("--hashtag", action="append", default=[])
    p.add_argument("--urls", help="file of reel/TikTok/Short links the owner collected (one per line)")
    p.add_argument("--region", default="US")
    p.add_argument("--per-tag", type=int, default=20)
    p.add_argument("--vibe-n", type=int, default=12)
    p.add_argument("--max-length", type=int, default=420, help="drop vibe results longer than this (mixes)")
    p.add_argument("--limit", type=int, default=15)
    p.add_argument("--trends", help="reuse a trends.json instead of fetching charts")
    p.add_argument("--no-trends", action="store_true")
    p.add_argument("--analyze-top", type=int, default=0, help="download and measure the top N (local previews)")
    p.add_argument("--preview-seconds", type=int, default=90)
    p.add_argument("--business", action="store_true", help="brand/business account: flag the commercial-library rule")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_search)
    p = sub.add_parser("licensed")
    p.add_argument("--vibe", required=True)
    p.add_argument("--source", default="fma,ccmixter")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_licensed)
    p = sub.add_parser("fetch")
    p.add_argument("url")
    p.add_argument("--out", required=True)
    p.add_argument("--query")
    p.add_argument("--max-seconds", type=int)
    p.set_defaults(fn=cmd_fetch)
    p = sub.add_parser("analyze")
    p.add_argument("file")
    p.add_argument("--target-bpm", type=float)
    p.add_argument("--out")
    p.add_argument("--no-lufs", action="store_true")
    p.set_defaults(fn=cmd_analyze)
    p = sub.add_parser("mark")
    p.add_argument("video")
    p.add_argument("--uses", help="the audio file baked into the video")
    p.add_argument("--licence", help="override, e.g. 'CC BY 4.0' for a licensed track without a ledger entry")
    p.add_argument("--no-rename", action="store_true")
    p.set_defaults(fn=cmd_mark)
    p = sub.add_parser("check")
    p.add_argument("target")
    p.set_defaults(fn=cmd_check)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except RuntimeError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
