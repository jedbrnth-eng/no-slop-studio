"""Offline tests for music.py: chart parsers, niche ranking, beat analysis on a synthetic track, and the DRAFT rule."""
import json
import math
import os
import sys
import wave

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import music  # noqa: E402
import provenance  # noqa: E402

TOKCHART = """<html><head>
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"Organization","name":"Tokchart"}]}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebPage","dateModified":"2026-12-10",
"mainEntity":{"@type":"ItemList","itemListElement":[
{"@type":"ListItem","position":1,"item":{"@type":"MusicRecording","name":"All I Want for Christmas Is You",
 "byArtist":[{"@type":"MusicGroup","name":"Mariah Carey"}],"genre":"Christmas: Pop"}},
{"@type":"ListItem","position":2,"item":{"@type":"MusicRecording","name":"Bonito, Bonito",
 "byArtist":{"@type":"MusicGroup","name":"Thiago Navarro Music"},"genre":"Pop in Spanish"}}]}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question"}]}</script>
</head></html>"""

KWORB = """<title>Spotify Daily Chart - Thailand</title><span>Last updated: 2026/12/10</span><table><tbody>
<tr><td class="np">1</td>
<td class="np">=</td>
<td class="text mp"><div><a href="../artist/x.html">GAVIN:D</a> - <a href="../track/y.html">อย่ามากกว่าฉันก็พอ (Jealous)</a> (w/ <a href="#">Violette Wautier</a>)</div></td>
<td>69</td>
<td>1</td><td class="np mini text">(x64)</td>
<td>199,765</td>
<td>-2,668</td></tr>
<tr><td class="np">2</td>
<td class="np">+1</td>
<td class="text mp"><div>PORZAX - ไม่ได้เลวขนาดนั้น</div></td>
<td>2</td>
<td class="newp">1</td><td class="np newp mini text">(x1)</td>
<td>5,835,819</td>
<td>+778,233</td></tr>
</tbody></table>"""

APPLE = json.dumps({"feed": {"updated": "2026-12-10T10:00:00-08:00", "results": [
    {"name": "เขียว เหลือง แดง (Get high)", "artistName": "PUN & THE TOYS", "url": "https://music.apple.com/th/x",
     "genres": [{"name": "Pop"}, {"name": "Music"}]}]}})

SHORT_PAGE = ('<meta name="title" content="Amazing Coca-Cola Slushy">'
              '..."viewCount":"2778492"..."ownerChannelName":"Thai Street Food"...'
              '"soundAttributionTitle":{"content":"Jazz In Paris","commandRuns":[]}')


def test_parse_tokchart_reads_jsonld_only_from_the_itemlist():
    rows = music.parse_tokchart(TOKCHART)
    assert [r["rank"] for r in rows] == [1, 2]
    assert rows[0]["artist"] == "Mariah Carey" and rows[1]["artist"] == "Thiago Navarro Music"
    assert rows[0]["chart_date"] == "2026-12-10"


def test_parse_kworb_and_apple():
    k = music.parse_kworb(KWORB)
    assert len(k) == 2
    assert k[0]["artist"] == "GAVIN:D" and k[0]["title"].startswith("อย่ามากกว่าฉันก็พอ") and k[0]["streams"] == 199765
    assert k[1]["streams"] == 5835819 and k[0]["chart_date"] == "2026/12/10"
    a = music.parse_apple(APPLE)
    assert a[0]["artist"] == "PUN & THE TOYS" and a[0]["genre"] == "Pop" and a[0]["chart_date"] == "2026-12-10"


def test_parse_short_page_and_original_audio():
    p = music.parse_short_page(SHORT_PAGE)
    assert p == {"sound": "Jazz In Paris", "original": False, "views": 2778492, "channel": "Thai Street Food",
                 "title": "Amazing Coca-Cola Slushy"}
    for s in ("Original Sound", "original audio", "Original sound - somebody", "เสียงต้นฉบับ", "", None):
        assert music.is_original(s)


def test_rank_songs_frequency_times_views_and_skips_original():
    uses = [
        {"title": "Song A", "views": 1000, "creator": "c1", "url": "u1", "source": "s"},
        {"title": "Song A (Official Video)", "views": 2000, "creator": "c2", "url": "u2", "source": "s"},
        {"title": "Viral B", "views": 900_000, "creator": "c3", "url": "u3", "source": "s"},
        {"title": "Original Sound", "views": 50_000_000, "creator": "c4", "url": "u4", "source": "s"},
    ]
    r = music.rank_songs(uses)
    # two small uses (2 x log10(3001) = 6.95) beat one big one (1 x log10(900001) = 5.95); original audio never counts
    assert [x["title"] for x in r] == ["Song A", "Viral B"]
    a = next(x for x in r if x["title"].startswith("Song A"))
    assert a["uses"] == 2 and a["views"] == 3000 and a["creators"] == ["c1", "c2"]
    assert a["score"] == round(2 * math.log10(3001), 2)
    assert all("Original" not in x["title"] for x in r)


def test_niche_tags_bpm_range_and_fit():
    assert music.niche_tags("thai street food reels") == ["thaistreetfood", "streetfood"]
    assert music.niche_tags("coffee", ["#latteart"]) == ["latteart", "coffee"]
    assert music.parse_bpm_range("city pop funk 115-125 bpm") == [115, 125]
    assert music.parse_bpm_range("about 120 BPM") == [117, 123]
    assert music.parse_bpm_range("dreamy") is None
    assert music.bpm_fits(60.5, [115, 125]) is True  # half time counts
    assert music.bpm_fits(100, [115, 125]) is False
    assert music.bpm_fits(None, [115, 125]) is None


def test_match_charts():
    charts = [{"title": "เขียว เหลือง แดง (Get high)", "artist": "PUN & THE TOYS", "source": "spotify:th", "rank": 2}]
    assert music.match_charts({"title": "เขียว เหลือง แดง (Get high)", "artist": "PUN"}, charts) == ["spotify:th #2"]
    assert music.match_charts({"title": "Something else"}, charts) == []


def test_parse_licensed_sources():
    fma = ("<div data-track-info='{&quot;title&quot;:&quot;Funk You&quot;,&quot;artistName&quot;:&quot;Ketsa&quot;,"
           "&quot;url&quot;:&quot;https://freemusicarchive.org/music/Ketsa/x/funk-you/&quot;,"
           "&quot;playbackUrl&quot;:&quot;https://freemusicarchive.org/track/funk-you/stream/&quot;}'></div>")
    r = music.parse_fma(fma)
    assert r[0]["artist"] == "Ketsa" and r[0]["audio"].endswith("/stream/")
    cc = json.dumps([{"upload_name": "Urbana", "user_name": "jlbrock44", "license_name": "Attribution (3.0)",
                      "license_url": "http://creativecommons.org/licenses/by/3.0/",
                      "file_page_url": "https://ccmixter.org/files/jlbrock44/33345",
                      "files": [{"download_url": "https://ccmixter.org/content/x.mp3"}]}])
    c = music.parse_ccmixter(cc)
    assert c[0]["licence"] == "Attribution (3.0)" and c[0]["audio"].endswith(".mp3")


def _click_track(path, bpm=120.0, dur=24.0, loud_from=12.0, sr=22050):
    t_beat = 60.0 / bpm
    x = np.zeros(int(sr * dur), dtype=np.float64)
    rng = np.random.RandomState(0)
    for i, b in enumerate(np.arange(0.25, dur, t_beat)):
        n, L = int(b * sr), int(0.12 * sr)
        tt = np.arange(L) / sr
        kick = np.sin(2 * np.pi * (60 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 25) * (1.0 if i % 4 == 0 else 0.45)
        hat = rng.randn(L) * np.exp(-tt * 80) * 0.2
        amp = 0.25 if b < loud_from else 0.8
        seg = amp * (kick + hat)
        x[n:n + L] += seg[:len(x) - n]
    x += 0.01 * rng.randn(len(x))
    y = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(y.tobytes())


@pytest.mark.parametrize("bpm", [120.0, 93.0, 140.0])
def test_analyze_finds_tempo_grid_and_drop(tmp_path, bpm):
    p = str(tmp_path / "click.wav")
    _click_track(p, bpm=bpm)
    r = music.analyze(p, use_ffmpeg_loudness=False)
    assert abs(r["bpm"] - bpm) / bpm < 0.01, r["bpm"]
    gaps = np.diff(r["beats"])
    assert abs(np.median(gaps) - 60 / bpm) < 0.03
    first_loud = min(b for b in r["beats"] if b >= 12.0 - 0.05)
    assert r["drops"], "no drop found"
    assert abs(r["drops"][0]["t"] - 12.0) < 240 / bpm + 0.1  # the first bar line at or after the change
    assert r["drops"][0]["t"] >= first_loud - 0.06
    assert r["drops"][0]["rise_db"] > 6
    # downbeats sit on the accented (kick) beats: every 4th beat starting at 0.25 s
    accents = 0.25 + np.arange(0, 30) * 4 * 60 / bpm
    assert min(abs(accents - r["downbeats"][1])) < 0.06


def test_analyze_target_bpm_reports_stretch(tmp_path):
    p = str(tmp_path / "c.wav")
    _click_track(p, bpm=118.0)
    r = music.analyze(p, target_bpm=120, use_ffmpeg_loudness=False)
    assert r["stretch_pct"] == pytest.approx((120 / r["bpm"] - 1) * 100, abs=0.01)
    assert 1.0 < r["stretch_pct"] < 2.5


def test_provenance_entry_is_music_reference(tmp_path):
    f = tmp_path / "song.m4a"
    f.write_bytes(b"fake audio")
    e = music.provenance_entry(str(f), {"webpage_url": "https://youtu.be/x", "title": "Song", "artist": "Band",
                                        "extractor_key": "Youtube"}, query="funk")
    assert e["kind"] == "music-reference" and e["licence"] == music.UNLICENSED
    assert e["licence"].startswith("unlicensed: preview only, add the track in-app")
    assert e["sha256"] == provenance.sha256_file(str(f)) and e["draft_only"] is True
    assert not [k for k in provenance.required_keys(e) if not e.get(k)]  # passes `provenance.py verify` cleanly


def test_mark_and_check_enforce_draft(tmp_path):
    ref = tmp_path / "ref"
    ref.mkdir()
    song = ref / "song.m4a"
    song.write_bytes(b"song")
    provenance.append(str(song), music.provenance_entry(str(song), {"webpage_url": "https://x", "title": "Hit"}))
    out = tmp_path / "out"
    out.mkdir()
    vid = out / "reel.mp4"
    vid.write_bytes(b"video")
    path, e = music.mark(str(vid), str(song))
    assert path.endswith("reel.DRAFT.mp4") and os.path.exists(path) and not vid.exists()
    assert e["status"] == "DRAFT" and e["music"]["title"] == "Hit"
    rows = music.check(str(out))
    assert rows and rows[0][0] == "DRAFT"
    assert music.main(["check", str(out)]) == 1
    # a licensed master passes
    clean = out / "master.mp4"
    clean.write_bytes(b"master")
    _, e2 = music.mark(str(clean), None, licence="CC BY 4.0")
    assert e2["status"] == "ok"
    assert music.check(str(clean)) == [("OK", str(clean), "-")]
    assert music.main(["check", str(clean)]) == 0


def test_check_catches_draft_named_file_without_ledger(tmp_path):
    (tmp_path / "cut.DRAFT.mp4").write_bytes(b"v")
    assert music.check(str(tmp_path))[0][0] == "DRAFT"


def test_edits_status_absent_or_installed(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("NSS_EDITS_MCP", raising=False)
    s = music.edits_status()
    assert s["state"] in ("absent", "installed-server-off", "server-on-not-wired", "live")
    assert s["port"] == 19501 and "how" in s


def test_sources_file_is_well_formed():
    src = music.load_sources()
    ids = {s["id"] for s in src["trend_sources"]}
    assert {"tokchart", "apple", "kworb-spotify", "yt-shorts-hashtag", "instagram-audio-page"} <= ids
    assert all(s["status"] in ("ok", "login", "broken", "paid") for s in src["trend_sources"] + src["licensed_sources"])
    assert any(m["id"] == "edits-mac" and m["endpoint"].endswith(":19501/mcp") for m in src["mcp_options"])


def test_render_md_escapes_pipes_and_keeps_fill_marker():
    doc = {"niche": "n", "vibe": "v", "bpm_range": None, "region": "TH", "date": "2026-12-11T10:00",
           "business_account": True, "hashtags": ["a"], "uses": [{"original": True}],
           "niche_songs": [{"title": "A | B", "artist": "", "uses": 1, "creators": [], "views": 5, "charts": [],
                            "examples": []}],
           "vibe_results": [{"rank": 1, "title": "x|y", "channel": None, "views": None, "duration": None, "url": "u"}],
           "analysed": []}
    md = music.render_md(doc)
    assert "A / B" in md and "x/y" in md and "<<fill:" in md and "Business/brand account" in md
