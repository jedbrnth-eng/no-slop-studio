# Music sourcing: real songs, honest licences

Load this when a reel, short or ad needs a song, when the owner asks for "trending audio", or when an edit should cut to a beat. `references/sound.md` covers mixing, SFX and levels; this file covers which song, why, and how it gets onto the post legally. The tool is `scripts/music.py`.

## 1. The licence rule (read this first)

A trending song is copyrighted. Downloading it does not license it, and neither does a credit line.

1. **Pick and beat-sync locally.** `music.py fetch` saves a preview with kind `music-reference` and licence `unlicensed: preview only, add the track in-app (Instagram/TikTok library) when posting`. Use it to choose the track, find the drop and cut the picture to its grid. Nothing else.
2. **The platform attaches the song.** The post gets the track from Instagram's, Edits' or TikTok's own audio library when it is published. That library use is what licenses it, and it is what lets the post show up on the song's audio page.
3. **Export the master with SFX only**, then hand over the song title, artist and in-point (e.g. "Get high, PUN & THE TOYS, start at 0:15.7, drop on the reveal") to whoever posts.
4. **Anything exported with the song baked in is a DRAFT.** Run `music.py mark <video> --uses <preview>`: it renames the file `*.DRAFT.mp4` and records `status: DRAFT` in `provenance.json`. `music.py check <dir>` exits 1 while any draft exists. Drafts are for the owner's review. They never get posted, sold or used in ads. When you report on a video (video QA, crit log, hand-off note), say "DRAFT: unlicensed song baked in" next to the result.
5. **Business and brand accounts are different.** Instagram business accounts can't use most popular music, and ads can't use it at all (Meta's Reels ads guide). For them, pick from Meta Sound Collection or TikTok's Commercial Music Library, or bake in a CC0 / CC BY track (section 6). Pass `--business` to `search` so the shortlist says so.
6. **Edits caps licensed music at 60 seconds** on export (field notes in the ig-edits skill, below). Trim to 59.5 s plus a fade, or post a shorter cut.

## 2. What exists for Instagram (checked 2026-12-11)

| Option | What it does | Cost | How the studio uses it |
|---|---|---|---|
| **Edits for Mac automation server** ([edits.instagram.com/desktop](https://edits.instagram.com/desktop/), Meta, launched 2026-11-05) | A local MCP server inside the Edits app (`com.burbn.basel.mac`) at `http://127.0.0.1:19501/mcp`, bearer token. About 274 editor tools: media, trims, text, captions, export, and Instagram's licensed music library (`addSongToComposition`, `licensedMusicStatus`, track `highlights`). **No trend data.** | free | When `music.py sources` says `live`, the agent searches the library by artist + title (it has no mood tags), checks the track is available, adds it at the chosen highlight, and leaves posting to the owner. |
| [insta-edits](https://github.com/faisalkhanzemi/insta-edits-for-claude) | Community stdio wrapper around the same server (`pipx install insta-edits`). | free | Same as above, for clients that only speak stdio. |
| [claude-edits-skill](https://github.com/iamjeeth/claude-edits-skill) | Field notes for the Edits MCP: the 60 s music cap, track highlights, ducking levels. One public test saw library adds fail with a download error, so expect to add the song by hand sometimes. | free | Read before driving Edits. |
| [Reels Research MCP](https://github.com/jindratilk/reels-research-mcp) | Keyless reader for public Reels: details, transcript, frames. | free | Reading a competitor's Reel; it doesn't list trends. |
| [FastSocial instagram-data-mcp](https://github.com/FastSocialCo/instagram-data-mcp), [herascrape-mcp](https://github.com/herascrape/herascrape-mcp), [EveryInfra](https://everyinfra.com/en/blog/instagram-edits-mcp-trending-audio-hashtags) | Paid data APIs: an audio track and the reels that use it, audio search, hashtag reels, TikTok charts. | paid | Never used without the owner saying yes. If one is connected, name it in `NSS_IG_DATA_MCP` and the agent calls it directly. |

Instagram's own trending-audio list (up to 50 tracks, the up-arrow next to a song) is **US only, phone only** ([Help Center](https://help.instagram.com/637936641677566/)). The Edits phone app also has a trending Reels tab with a "Use audio" button. Neither is open to a script, so the owner reads them on the phone, or pastes reel links into `search --urls`.

**Turning on Edits on this Mac.** `music.py sources` reports the state:
- `installed-server-off`: open Edits, go to Settings > Automation > Enable Automation Server, then copy the Claude Code command shown there and run it in Terminal yourself. The command carries a token, so keep it out of chat.
- `server-on-not-wired`: the server answers on 19501 but no client config points at it. Run the copied command.
- `live`: the agent can use the Edits tools.
- `absent`: fine. Everything else works, and the song gets added in the Instagram app.

The detection never prints a config file. It tests for the port in `~/.claude.json`, `~/.hermes/config.yaml` and `~/.codex/config.toml`, or the env var `NSS_EDITS_MCP`.

## 3. Trend sources that work logged out

Verified 2026-12-11 from Thailand, no keys, no cookies. The list lives in `scripts/data/music_sources.json` and `music.py sources --live` re-checks it.

| Source | What you get | Status |
|---|---|---|
| Tokchart (`tokchart.com/tiktok-trending-songs`) | Top 10 TikTok songs, worldwide plus 11 country charts (US, UK, CA, AU, ID, BR, DE, MX, FR, PH, NG), from the page's JSON-LD | ok. No Thailand chart, so TH uses worldwide |
| Apple Music RSS (`rss.marketingtools.apple.com/api/v2/<cc>/music/most-played/<n>/songs.json`) | Top songs per country with genre | ok, slow from TH at times |
| kworb Spotify daily (`kworb.net/spotify/country/<cc>_daily.html`) | Spotify daily chart with streams | ok, current |
| kworb YouTube weekly (`kworb.net/youtube/insights/<cc>.html`) | YouTube music chart | ok, but TH was 10 weeks stale: read the date |
| YouTube hashtag Shorts (`youtube.com/hashtag/<tag>/shorts` via yt-dlp) | The Shorts in a niche; each Short page names its sound and view count | ok |
| TikTok Creative Center song chart | | gone logged out since the TikTok One move (Sep-Oct 2026) |
| Instagram audio pages, instagram:tag in yt-dlp | | login wall / broken |
| yt-dlp `tiktok:tag`, `tiktok:sound` | | marked broken by yt-dlp; single TikTok URLs still give track/artist |

`music.py trends --platform reels` returns the proxies Instagram has: the TikTok chart plus the local streaming and YouTube charts. Songs that chart on TikTok and in the local market are the safest picks for Reels.

## 4. Finding the song: the workflow

1. **Write the sound brief before searching.** Tempo range, energy shape (where the drop must land), texture, vocals or not, and the audience's market. "Funky" is a mood word: turn it into "70s Thai funk horns, 110-125 bpm, drop at 12-16 s, Thai audience".
2. **Charts:** `music.py trends --platform reels --region TH --out trends.json`.
3. **Niche evidence:** `music.py search --vibe "<brief>" --niche "<niche>" --hashtag <tag> ... --region TH --trends trends.json --out jobs/x/music`. It reads up to `--per-tag` Shorts per hashtag, keeps the named songs, and ranks them by uses x log10(1 + views). Many small creators using a song beat one viral outlier. It also runs a title search for the vibe, dropping DJ mixes, and marks uploads under 5,000 views as *low* (often stock or AI-generated tracks with keyword titles). The result is `MUSIC.md` and `music_search.json`.
4. **Measure, don't guess:** `--analyze-top 3`, or `fetch` + `analyze` for specific candidates. The BPM, drop time and loudness decide whether a song fits the picture.
5. **Pick three, with reasons.** Fill the `<<fill>>` block in `MUSIC.md`: why each fits (tempo, where its drop lands against the edit, mood), the evidence (chart rank, niche uses), its in-point, and whether the account can use it (library availability, business account).
6. **Check availability in the app.** With Edits live, search the library by artist + title. Without it, the owner checks the Instagram/TikTok song picker. A song missing from the library can't be used, however well it fits.

Most niche videos use original audio (54 of 60 Shorts across four Thai food and drink hashtags on 2026-12-11). That is normal: it means the niche has no house song, so pick on the charts plus the brief.

## 5. Cutting to the beat

`music.py analyze <file> --target-bpm 120` writes `beats.json` next to the file:

- `bpm`, `bpm_alternatives` (half and double), `beats`, `downbeats`, `bar_s`;
- `drops`: bar lines where the level jumps at least 3 dB over the bar before and the two before on average (strongest first);
- `peak_bar`, `quietest_bar`, `energy_per_bar`, and EBU R128 loudness through ffmpeg;
- `stretch_pct` to reach the target tempo. Over 6% means pick another track or, better, re-time the picture to the song.

It is numpy only (onset envelope, autocorrelation tempo with a prior near the brief, Ellis dynamic-programming beat tracking). On 2026-12-11 it matched librosa within 2-4% on three real tracks (138 vs 136, 140 vs 143.6, 142 vs 143.6; librosa's tempo grid is coarse) and was within 0.1% on synthetic click tracks. Tempo estimators still flip octaves on hip-hop and half-time: check that the snare lands on the grid late in the track. Downbeat choice comes from kick-band energy and can be a beat off on sparse intros, so look at the first drop.

Put section changes on `downbeats`, the hero frame on `drops[0].t`, and shorten only by whole bars. The brief's BPM is a starting point. If the right song is 138, cut at 138.

## 6. The licensed path (bake-in allowed)

For ads, brand accounts, YouTube, websites, or anything that must carry its own music:

- `music.py licensed --vibe "funk" --source fma,ccmixter` searches Free Music Archive with the commercial-allowed licence filter, and ccMixter's JSON API with `lic=by`. Both are keyless and verified live.
- Read the licence on the track page, every time, and log it in `CREDITS.md`. FMA: reject `AI generated? Yes` when the brief wants human-made music. The `fma-music-sourcing` skill has the page-scraping details.
- Pixabay Music blocks scripts (the owner downloads by hand), and some of its tracks sit in Content ID. Freesound needs a free API key and is mostly SFX.
- Register the file with `assets.py` or `provenance.py add` with its real licence. `music.py mark <video> --uses <file>` then records the export as `ok`, not DRAFT.

## 7. Cheap tells

Picking from a mood word alone. A "trending" song with no chart or niche evidence. A song baked into a file that gets posted. Stretching a track 10% to fit a pre-cut edit. A stock upload with a keyword title ("Retro Thai Funk Groove Revival", 400 views) passed off as a real song. A business account planning on a chart hit.
