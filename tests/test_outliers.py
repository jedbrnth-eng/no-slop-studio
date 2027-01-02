"""outliers: ratio against the account's own other videos. No network."""
import json
import os
import sys

import pytest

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


def test_odd_records_do_not_crash_or_count():
    odd = [None, "x", {"account": ["@a"], "views": 5}, {"account": "a", "views": float("inf"), "url": "i"},
           {"account": "a", "views": True, "url": "t"}, {"account": "a", "views": "900", "url": "s"}]
    hits, _ = o.rank(posts("a", [100] * 9 + [5000], followers="500") + odd, 5)
    assert len(hits) == 1 and "views_per_follower" not in hits[0]
    for bad in (True, -100, float("nan")):
        assert o.clean(posts("a", [1], followers=bad))[0]["followers"] is None


def test_repeated_link_counts_once():
    p = posts("a", [100] * 9 + [5000])
    hits, _ = o.rank(p + [dict(p[-1]) for _ in range(9)], 5)
    assert [h["ratio"] for h in hits] == [50.0]


def test_number_title_prints(tmp_path, capsys):
    p = posts("a", [100] * 9 + [5000])
    p[-1]["title"] = 12345
    f = tmp_path / "p.json"
    f.write_text(json.dumps(p))
    assert o.main(["rank", str(f)]) == 0 and "12345" in capsys.readouterr().out


def test_mixed_playlist_keeps_creators_apart():
    data = {"uploader_id": "@curator", "entries": [{"url": str(i), "view_count": 100, "channel": "small"} for i in range(9)]
            + [{"url": "b", "view_count": 50000, "channel": "big"}]}
    hits, skipped = o.rank(o.posts_from_listing(data, "u"), 5)
    assert hits == [] and set(skipped) == {"big"}


def test_channel_tabs_are_flattened():
    data = {"uploader_id": "@a", "entries": [{"title": "Videos", "entries": [{"url": "1", "view_count": 5}]},
                                             {"title": "Shorts", "entries": [{"url": "2", "view_count": 6}]}, "junk", None]}
    assert [p["views"] for p in o.posts_from_listing(data, "u")] == [5, 6]
    assert o.posts_from_listing({"entries": 42}, "u") == []


@pytest.mark.parametrize("out", ['["a"]', "null", "", "42", "not json"])
def test_unusable_listing_is_an_error_not_a_crash(monkeypatch, out):
    class R:
        stdout, stderr = out, "ERROR: nope"
    monkeypatch.setattr(o.subprocess, "run", lambda *a, **k: R())
    with pytest.raises(ValueError):
        o.listing("HTTPS://x", 5)


def test_details_skips_null_lines(monkeypatch):
    class R:
        stdout, stderr = 'null\n{"view_count": 4}\nbroken', ""
    monkeypatch.setattr(o.subprocess, "run", lambda *a, **k: R())
    assert o.details("https://x", 2) == [{"view_count": 4}]


@pytest.mark.parametrize("views", [(None, 0), (0, None)])
def test_repeated_link_keeps_a_real_zero(views):
    assert [p["views"] for p in o.clean([{"account": "a", "url": "u", "views": v} for v in views])] == [0]


def test_followers_are_not_borrowed_from_the_playlist_owner():
    data = {"uploader_id": "@big", "channel_follower_count": 9, "entries": [{"url": "1", "uploader_id": "@small"}, {"url": "2"}]}
    assert [p["followers"] for p in o.posts_from_listing(data, "u")] == [None, 9]


def test_absurd_counts_are_dropped():
    assert o.number(1e308) is None and o.number(1e13) is None and o.number(12.0) == 12
