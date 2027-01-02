"""outliers: ratio against the account's own other videos. No network."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import outliers as o  # noqa: E402


def posts(account, views, **kw):
    return [{"account": account, "url": f"https://x/{account}/{i}", "title": str(i), "views": v, **kw}
            for i, v in enumerate(views)]


def test_small_account_hit_beats_big_account_normal():
    hits, skipped = o.rank(posts("small", [100] * 9 + [5000]) + posts("big", [1_000_000] * 10), 5)
    assert [(h["account"], h["ratio"]) for h in hits] == [("small", 50.0)]
    assert skipped == {}


def test_baseline_leaves_the_video_itself_out():
    # With itself in the list the median of these eight would be 300, not 100.
    hits, _ = o.rank(posts("a", [100, 100, 100, 100, 500, 500, 500, 1000]), 2)
    assert next(h for h in hits if h["views"] == 1000)["account_median"] == 100


def test_too_few_videos_and_missing_views():
    hits, skipped = o.rank(posts("a", [10] * 6 + [9000]) + posts("b", [None] * 20), 5)
    assert hits == [] and set(skipped) == {"a", "b"}


def test_zero_median_is_not_a_crash():
    assert o.rank(posts("a", [0] * 9 + [500]), 5)[0] == []


def test_followers_reported_when_known():
    hits, _ = o.rank(posts("a", [100] * 9 + [5000], followers=500), 5)
    assert hits[0]["views_per_follower"] == 10.0


def test_listing_falls_back_to_details(monkeypatch):
    class R:
        stdout = json.dumps({"uploader_id": "@a", "entries": [{"url": "u", "view_count": None}]})
        stderr = ""
    monkeypatch.setattr(o.subprocess, "run", lambda *a, **k: R())
    monkeypatch.setattr(o, "details", lambda url, n: [{"webpage_url": "u", "view_count": 7, "channel_follower_count": 3}])
    got = o.posts_from_listing(o.listing("https://x", 5), "https://x")
    assert got == [{"account": "@a", "url": "u", "title": None, "views": 7, "followers": 3}]


def test_cli(tmp_path, capsys):
    f, out = tmp_path / "p.json", tmp_path / "refs" / "o.json"
    f.write_text(json.dumps(posts("a", [100] * 9 + [5000])))
    assert o.main(["rank", str(f), "--out", str(out)]) == 0
    row = json.loads(out.read_text())["outliers"][0]
    assert row["ratio"] == 50.0 and row["mechanic"] == ""
    f.write_text(json.dumps(posts("a", [1, 2])))
    assert o.main(["rank", str(f)]) == 1
    f.write_text("{}")
    assert o.main(["rank", str(f)]) == 2


def test_only_links_reach_yt_dlp(monkeypatch):
    monkeypatch.setattr(o.shutil, "which", lambda n: "/x")
    monkeypatch.setattr(o.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran")))
    assert o.main(["scan", "--", "--exec=ls"]) == 1
