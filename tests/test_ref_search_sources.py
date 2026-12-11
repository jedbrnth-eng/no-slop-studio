"""Offline tests for ref_search's museum/design sources (Cooper Hewitt, V&A, Rijksmuseum, Wellcome, Library of
Congress), the 429 / 5xx handling, and the licence filter. Fixtures are trimmed live API responses (2026-12-11)."""
import email.message
import io
import json
import os
import sys
import urllib.error

import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(HERE, "fixtures", "ref_search")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import ref_search as rs  # noqa: E402


def fx(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return json.load(fh)


def route(url):
    """Map an API url to its saved fixture."""
    if "api.vam.ac.uk/v2/objects/search" in url:
        return fx("vam_search.json")
    if "api.vam.ac.uk/v2/object/" in url:
        return fx("vam_object.json")
    if "data.rijksmuseum.nl/search/collection" in url:
        return fx("rijks_search.json") if "title=" in url else {"orderedItems": []}
    if "data.rijksmuseum.nl/" in url and "_profile=dc" in url:
        return fx("rijks_dc_%s.json" % url.split("data.rijksmuseum.nl/")[1].split("?")[0])
    if "api.wellcomecollection.org" in url:
        return fx("wellcome_images.json")
    if "loc.gov/photos" in url:
        return fx("loc_photos.json")
    raise AssertionError("unexpected url " + url)


@pytest.fixture
def offline(monkeypatch):
    calls = []

    def gj(url, *a, **k):
        calls.append(url)
        return route(url)

    def pj(url, payload, *a, **k):
        calls.append((url, payload["query"]))
        assert url == "https://api.cooperhewitt.org/"
        return fx("cooperhewitt_search.json")

    monkeypatch.setattr(rs, "get_json", gj)
    monkeypatch.setattr(rs, "post_json", pj)
    monkeypatch.setattr(rs.time, "sleep", lambda s: None)
    return calls


def jpeg_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 60, 20)).save(buf, "JPEG")
    return buf.getvalue()


REQUIRED = ("image_url", "url", "title", "creator", "licence", "licence_url")


def check_shape(cands):
    assert cands
    for c in cands:
        for k in REQUIRED:
            assert k in c, (k, c)
        assert c["image_url"].startswith("https://")
        assert c["url"].startswith("https://")
        assert c["creator"]


# ---------------------------------------------------------------- per-source parsers

def test_cooperhewitt_uses_cc0_flag(offline):
    cands = rs.src_cooperhewitt("wallpaper", 3, "cc0")
    check_shape(cands)
    q = offline[0][1]
    assert 'general: "wallpaper"' in q and "hasImages: true" in q and "size: 100" in q
    cc0 = [c for c in cands if rs.allowed(c["licence"], "cc0")]
    look = [c for c in cands if not rs.allowed(c["licence"], "any") or rs.lic_class(c["licence"]) == "look"]
    assert len(cc0) == 3 and len(look) == 3
    for c in cc0:
        assert c["licence_url"] == "https://creativecommons.org/publicdomain/zero/1.0/"
        assert c["url"].startswith("https://www.si.edu/object/chndm_")
        assert "/large_" in c["image_url"]
    for c in look:
        assert c["licence_url"] == ""
    # duplicate agent names collapse
    assert all(len(c["creator"].split(", ")) == len(set(c["creator"].split(", "))) for c in cands)


def test_cooperhewitt_graphql_error_raises(monkeypatch):
    monkeypatch.setattr(rs, "post_json", lambda *a, **k: {"errors": [{"message": "Unknown argument"}]})
    with pytest.raises(ValueError):
        rs.src_cooperhewitt("x", 2, "cc0")


def test_vam_is_look_only_with_per_record_holder(offline):
    cands = rs.src_vam("poster", 2, "any")
    check_shape(cands)
    assert len(cands) == 3
    assert any("/v2/object/" in u for u in offline)  # per-record rights lookup
    for c in cands:
        assert rs.lic_class(c["licence"]) == "nc"
        assert not rs.allowed(c["licence"], "by")
        assert "Victoria and Albert Museum" in c["licence"]
        assert c["url"].startswith("https://collections.vam.ac.uk/item/O")
        assert c["image_url"].endswith("/full/!1200,1200/0/default.jpg")
        assert c["licence_url"] == rs.VAM_TERMS


def test_rijks_reads_dc_profile_and_rights(offline):
    cands = rs.src_rijks("tulip", 5, "cc0")
    check_shape(cands)
    by_id = {c["detail"]: c for c in cands}
    inc = by_id["NG-2011-18-18-36"]
    assert inc["creator"] == "Vincent Mentzel" and not rs.allowed(inc["licence"], "by")
    pd = [c for c in cands if rs.allowed(c["licence"], "cc0")]
    assert len(pd) == 3
    for c in pd:
        assert "publicdomain" in c["licence_url"]
        assert c["url"].startswith("https://www.rijksmuseum.nl/en/collection/")
        assert "/full/1200,/0/default.jpg" in c["image_url"]
    assert all("imageAvailable=true" in u for u in offline if "search/collection" in u)


@pytest.mark.parametrize("rights,cls", [
    ("https://creativecommons.org/publicdomain/zero/1.0/", "cc0"),
    ("https://creativecommons.org/publicdomain/mark/1.0/", "cc0"),
    ("https://creativecommons.org/licenses/by/4.0/", "by"),
    ("https://rightsstatements.org/vocab/InC/1.0/", "look"),
    ("", "look"),
])
def test_rijks_licence_classes(rights, cls):
    assert rs.lic_class(rs.rijks_licence(rights)) == cls


def test_wellcome_licence_per_image(offline):
    cands = rs.src_wellcome("anatomy", 3, "any")
    check_shape(cands)
    classes = {c["detail"]: rs.lic_class(c["licence"]) for c in cands}
    assert classes == {"pdm": "cc0", "cc-by": "by", "cc-by-nc": "nc"}
    for c in cands:
        assert c["licence_url"].startswith("http")
        assert c["url"].startswith("https://wellcomecollection.org/works/")
        assert c["image_url"].endswith("/full/!1200,1200/0/default.jpg")


def test_wellcome_passes_licence_filter_to_api(monkeypatch):
    seen = []
    monkeypatch.setattr(rs, "get_json", lambda url, *a, **k: seen.append(url) or {"results": []})
    rs.src_wellcome("x", 2, "cc0")
    rs.src_wellcome("x", 2, "by")
    rs.src_wellcome("x", 2, "any")
    assert "locations.license=cc-0%2Cpdm&" in seen[0] + "&"
    assert "cc-by" in seen[1] and "locations.license" not in seen[2]


def test_loc_keeps_only_no_known_restrictions(offline):
    cands = rs.src_loc("poster", 3, "any")  # strict even with --licence any
    check_shape(cands)
    urls = [c["url"] for c in cands]
    assert len(cands) == 6
    assert all("/item/" in u for u in urls)
    assert not any("musnagrin" in u or "2014646655" in u or "2023860281" in u for u in urls)
    for c in cands:
        assert rs.lic_class(c["licence"]) == "cc0"
        assert "#" not in c["image_url"] and c["image_url"].endswith(".jpg")
        assert c["licence_url"] == rs.LOC_RIGHTS_URL


def test_loc_picks_largest_jpeg():
    urls = ["https://x/a_150px.jpg#h=150&w=96", "https://x/at.gif#h=150&w=96", "https://x/ar.jpg#h=640&w=410"]
    assert rs._loc_best_image(urls) == "https://x/ar.jpg"
    assert rs._loc_best_image(["https://x/a.gif"]) is None


# ---------------------------------------------------------------- HTTP handling

def http_error(code, retry_after=None):
    h = email.message.Message()
    if retry_after is not None:
        h["Retry-After"] = str(retry_after)
    return urllib.error.HTTPError("https://api.example.org/x", code, "err", h, io.BytesIO(b"{}"))


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def scripted(monkeypatch, steps):
    calls = []

    def fake(req, timeout=None):
        calls.append(req.full_url)
        step = steps[len(calls) - 1]
        if isinstance(step, Exception):
            raise step
        return FakeResp(json.dumps(step).encode())

    monkeypatch.setattr(rs.urllib.request, "urlopen", fake)
    sleeps = []
    monkeypatch.setattr(rs.time, "sleep", sleeps.append)
    return calls, sleeps


def test_openverse_5xx_retries_once_then_succeeds(monkeypatch):
    calls, sleeps = scripted(monkeypatch, [http_error(503), {"results": [
        {"url": "https://i/x.jpg", "foreign_landing_url": "https://f/x", "title": "t", "creator": "c",
         "license": "by", "license_version": "4.0", "license_url": "https://cc/by"}]}])
    out = rs.src_openverse("poster", 1, "by")
    assert len(calls) == 2 and sleeps == [rs.RETRY_SLEEP]
    assert out[0]["licence"] == "CC BY 4.0" and rs.allowed(out[0]["licence"], "by")


def test_5xx_twice_raises(monkeypatch):
    calls, _ = scripted(monkeypatch, [http_error(504), http_error(502)])
    with pytest.raises(urllib.error.HTTPError):
        rs.get_json("https://api.openverse.org/v1/images/?q=x")
    assert len(calls) == 2


def test_4xx_not_retried(monkeypatch):
    calls, _ = scripted(monkeypatch, [http_error(404)])
    with pytest.raises(urllib.error.HTTPError):
        rs.get_json("https://api.example.org/x")
    assert len(calls) == 1


def test_429_long_retry_after_is_rate_limited_without_waiting(monkeypatch):
    calls, sleeps = scripted(monkeypatch, [http_error(429, 25755)])
    with pytest.raises(rs.RateLimited):
        rs.src_smithsonian("poster", 2, "cc0")
    assert len(calls) == 1 and sleeps == []


def test_429_short_retry_after_waits_once(monkeypatch):
    calls, sleeps = scripted(monkeypatch, [http_error(429, 2), {"ok": 1}])
    assert rs.get_json("https://api.example.org/x") == {"ok": 1}
    assert sleeps == [2]
    calls, sleeps = scripted(monkeypatch, [http_error(429, 1), http_error(429, 1)])
    with pytest.raises(rs.RateLimited):
        rs.get_json("https://api.example.org/x")


# ---------------------------------------------------------------- run(): skips, licence filter, records

def run_args(tmp_path, **kw):
    a = rs.argparse.Namespace(query="poster", source="cooperhewitt", limit=2, licence="cc0",
                              out=str(tmp_path / "refs"), sheet=None, no_sheet=True)
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def test_run_smithsonian_429_skips_cleanly_and_continues(tmp_path, monkeypatch, offline, capsys):
    def limited(*a, **k):
        raise rs.RateLimited("HTTP 429 from api.si.edu (Retry-After 25755s)")

    monkeypatch.setitem(rs.FUNCS, "smithsonian", limited)
    monkeypatch.setattr(rs, "get_bytes", lambda *a, **k: jpeg_bytes())
    code = rs.run(run_args(tmp_path, source="smithsonian,cooperhewitt"))
    out = capsys.readouterr().out
    assert "smithsonian: rate-limited, skipped" in out and "SI_API_KEY" in out
    assert "smithsonian=rate-limited:0" in out and "cooperhewitt=ok:2" in out
    assert code == 0


def test_run_vam_skipped_unless_licence_any(tmp_path, monkeypatch, offline, capsys):
    monkeypatch.setattr(rs, "get_bytes", lambda *a, **k: jpeg_bytes())
    assert rs.run(run_args(tmp_path, source="vam", licence="by")) == 1
    assert "vam: skipped" in capsys.readouterr().out and not offline
    assert rs.run(run_args(tmp_path, source="vam", licence="any")) == 0


@pytest.mark.parametrize("level,expect", [("cc0", {"cc0"}), ("by", {"cc0", "by"}), ("any", {"cc0", "by", "nc", "look"})])
def test_run_licence_filter_and_record_fields(tmp_path, monkeypatch, offline, level, expect):
    monkeypatch.setattr(rs, "get_bytes", lambda *a, **k: jpeg_bytes())
    rs.run(run_args(tmp_path, source="wellcome,rijks,loc,cooperhewitt", licence=level, limit=5))
    refs = json.loads((tmp_path / "refs" / "refs.json").read_text())
    assert refs
    assert {rs.lic_class(r["licence"]) for r in refs} <= expect
    fams = {r["source"].split(":")[0] for r in refs}
    assert {"wellcome-collection", "rijksmuseum", "library-of-congress", "cooper-hewitt"} <= fams
    for r in refs:
        assert r["creator"] and r["licence"] and r["url"].startswith("https://") and r["kind"] == "real"
        assert "licence_url" in r and (r["licence_url"] or rs.lic_class(r["licence"]) not in ("cc0", "by"))
        assert (tmp_path / "refs" / r["file"]).exists()


def test_run_image_host_429_stops_that_source(tmp_path, monkeypatch, offline, capsys):
    n = []

    def gb(*a, **k):
        n.append(1)
        raise http_error(429)

    monkeypatch.setattr(rs, "get_bytes", gb)
    rs.run(run_args(tmp_path, source="wellcome", licence="any"))
    assert len(n) == 1 and "rate-limited (429): stopping" in capsys.readouterr().out


def test_new_sources_registered():
    for s in ("cooperhewitt", "vam", "rijks", "wellcome", "loc"):
        assert s in rs.SOURCES and s in rs.FUNCS and s in rs.FAMILY
        assert s in rs.__doc__
    assert rs.lic_class("No known restrictions on publication.") == "cc0"
