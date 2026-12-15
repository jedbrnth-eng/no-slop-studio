"""Offline tests for the Pinterest routes of inspo.py: widget/RSS/API v5 parsers, board discovery, pin ids, image
size ladder, maker credit (never the pinner), and the route order with fake HTTP and a fake browser."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(HERE, "fixtures", "inspo")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import inspo  # noqa: E402
import inspo_pinterest as pins  # noqa: E402


def fx(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def test_widget_board_parse_credits_maker_not_pinner():
    got = pins.parse_widget(fx("pinterest_widget_board.json"))
    assert len(got) == 6
    assert all(c["href"].startswith("https://www.pinterest.com/pin/") and c["href"].endswith("/") for c in got)
    assert all("/originals/" in c["src"] and c["fallbacks"][0].endswith(c["src"].split("/originals/")[1]) for c in got)
    beh = [c for c in got if c["extra"]["domain"] == "behance.net"][0]
    assert beh["maker"] == "Julia Schimautz"  # attribution.author_name, the maker
    assert beh["extra"]["pinner"] and beh["maker"] != beh["extra"]["pinner"]
    assert beh["extra"]["source_link"] == "https://www.behance.net/gallery/140523787/Risograph-Brushes-Cover-Art"
    up = [c for c in got if c["extra"]["domain"] == "Uploaded by user"]
    assert up and all(c["extra"]["source_link"] == "" for c in up)


def test_pin_info_parse_and_failure_status():
    got = pins.parse_widget(fx("pinterest_pin_info.json"))
    assert len(got) == 1 and got[0]["maker"] == "Julia Schimautz"
    assert pins.parse_widget(json.dumps({"status": "failure", "data": None})) == []


def test_board_rss_parse_upgrades_image_and_keeps_opaque_pin_links():
    got = pins.parse_rss(fx("pinterest_board.rss"))
    assert len(got) == 4
    for c in got:
        assert "/pin/" in c["href"] and c["src"].startswith("https://i.pinimg.com/originals/")
        assert c["fallbacks"][-1].startswith("https://i.pinimg.com/564x/")
        assert inspo.valid_link("pinterest", c["href"]), c["href"]  # /pin/<opaque id>/ from RSS counts


def test_api_v5_parse_skips_video_and_picks_largest():
    got = pins.parse_api_pins(fx("pinterest_api_pins.json"))
    assert len(got) == 1
    c = got[0]
    assert c["href"] == "https://www.pinterest.com/pin/813744226451234567/"
    assert c["src"].startswith("https://i.pinimg.com/originals/")
    assert "https://i.pinimg.com/1200x/0d/f6/f1/0df6f1f0bfe7aaca849c1bbc3607a34b.jpg" in c["fallbacks"]
    assert c["extra"]["source_link"] == "https://studio-example.com/riso-gig"
    boards = json.dumps({"items": [{"id": "1", "name": "Riso posters"}, {"id": "2", "name": "Kitchens"},
                                   {"id": "3", "name": "x", "description": "poster stuff"}]})
    assert pins.api_boards_matching(boards, "risograph poster") == ["3"]
    assert pins.api_boards_matching(boards, "riso posters") == ["1"]


def test_board_refs_and_discovery_from_rendered_links():
    assert pins.board_ref("boardowner1/risograph-poster") == ("boardowner1", "risograph-poster")
    assert pins.board_ref("https://uk.pinterest.com/boardowner6/risograph-print/") == ("boardowner6", "risograph-print")
    assert pins.board_ref("pinterest.com/delaneywong/risograph") == ("delaneywong", "risograph")
    assert pins.board_ref("https://uk.pinterest.com/boardowner7") == ("boardowner7", "")
    for bad in ("/pin/123/", "/ideas/x/1", "/search/boards/", "/_/_/policy/terms-of-service/",
                "https://evil.example/a/b/", "/password/reset/", "/someone/_saved/"):
        r = pins.board_ref(bad)
        assert r is None or not r[1], bad
    got = pins.boards_from_links(json.loads(fx("pinterest_board_search_hrefs.json")), limit=10)
    assert got[:4] == [("boardowner2", "risographposter-inspo"), ("boardowner1", "risograph-poster"),
                       ("boardowner3", "risographposters"), ("boardowner4", "risograph-poster")]
    assert ("boardowner5", "risograph-flyer-poster") in got and ("boardowner6", "risograph-print") in got
    assert all(u not in ("ideas", "_", "pin", "password", "shopping") for u, _ in got)
    assert ("someone", "board") not in got  # off-site links never count


def test_pin_ids_including_web_search_slug_form():
    assert pins.pin_id("https://www.pinterest.com/pin/536891047215882350/?n=1") == "536891047215882350"
    assert pins.pin_id("https://in.pinterest.com/pin/vertical-poster-with-riso-1--56295064087945339") == "56295064087945339"
    assert pins.pin_id("https://www.pinterest.com/pin/e1_AfqPShzsafwMC3zEh8VCdutn84cI39v/") == ""
    assert pins.pin_id("https://www.pinterest.com/boardowner1/risograph-poster/") == ""


def test_size_ladder_and_interleave():
    assert pins.size_ladder("https://i.pinimg.com/236x/aa/bb/cc/x.jpg") == [
        "https://i.pinimg.com/originals/aa/bb/cc/x.jpg", "https://i.pinimg.com/1200x/aa/bb/cc/x.jpg",
        "https://i.pinimg.com/736x/aa/bb/cc/x.jpg", "https://i.pinimg.com/564x/aa/bb/cc/x.jpg"]
    assert pins.size_ladder("https://other/x.jpg") == ["https://other/x.jpg"]
    assert pins.interleave([[1, 2, 3], ["a"], [10, 20]]) == [1, "a", 10, 2, 20, 3]


class FakeHttp(inspo.Http):
    def __init__(self, routes):
        super().__init__(1.0)
        self.routes, self.calls = routes, []

    def get(self, url, referer="", auth=False, accept=""):
        self.calls.append((url, auth))
        for key, (st, body) in self.routes.items():
            if key in url:
                if st == 429:
                    self.limited.add("x")
                return st, body.encode() if isinstance(body, str) else body, ""
        return 404, b"", ""


class FakeBrowser:
    def __init__(self, own=False, hrefs=(), found=(), title="Pinterest"):
        self.own_session, self.hrefs, self.found, self.title, self.rendered = own, list(hrefs), list(found), title, []

    def render(self, url, scrolls=2):
        self.rendered.append(url)
        return 200, self.title, self.found, self.hrefs


def _args(**kw):
    d = dict(board=[], max_boards=3, pinterest_route="auto", pause=1.0)
    d.update(kw)
    return argparse.Namespace(**d)


def test_route_discovers_boards_then_reads_widgets(monkeypatch):
    monkeypatch.delenv("PINTEREST_TOKEN", raising=False)
    http = FakeHttp({"pidgets/boards/boardowner1/risograph-poster": (200, fx("pinterest_widget_board.json")),
                     "pidgets/boards/boardowner2": (200, json.dumps({"status": "success", "data": {"pins": []}})),
                     "boardowner2/risographposter-inspo.rss": (200, fx("pinterest_board.rss"))})
    bm = FakeBrowser(hrefs=json.loads(fx("pinterest_board_search_hrefs.json")))
    items, st, note, page = inspo.route_pinterest("risograph poster", _args(max_boards=2), bm, http, 8)
    assert bm.rendered == ["https://www.pinterest.com/search/boards/?q=risograph%20poster"]
    assert len(items) == 8 and st == 200
    boards = [c["extra"]["board"] for c in items]
    assert set(boards) == {"boardowner2/risographposter-inspo", "boardowner1/risograph-poster"}  # widget, then RSS fallback
    assert boards[0] != boards[1]  # interleaved, not one board's whole page
    assert "boardowner2/risographposter-inspo: 4" in note and "boardowner1/risograph-poster: 6" in note
    assert not any(auth for _, auth in http.calls)  # no token, no auth header


def test_route_uses_named_boards_and_pins_without_discovery(monkeypatch):
    monkeypatch.delenv("PINTEREST_TOKEN", raising=False)
    http = FakeHttp({"pins/info/?pin_ids=710372541226977760": (200, fx("pinterest_pin_info.json")),
                     "pidgets/boards/boardowner1/risograph-poster": (200, fx("pinterest_widget_board.json"))})
    bm = FakeBrowser()
    items, _, note, _ = inspo.route_pinterest("thai signage", _args(
        board=["https://es.pinterest.com/pin/710372541226977760", "https://pinterest.com/boardowner1/risograph-poster"]),
        bm, http, 20)
    assert bm.rendered == []  # nothing rendered: the owner named the boards/pins
    assert "pins you named: 1" in note and len(items) == 6  # the named pin is also on the board: deduped


def test_route_api_first_when_token_set_and_never_leaks_it(monkeypatch, capsys):
    monkeypatch.setenv("PINTEREST_TOKEN", "tok-SECRET-123")
    http = FakeHttp({})
    api_calls = []

    class FakeApi(FakeHttp):
        def get(self, url, referer="", auth=False, accept=""):
            api_calls.append((url, auth, self.token))
            if "/search/pins" in url:
                return 200, fx("pinterest_api_pins.json").encode(), ""
            return 200, b'{"items": []}', ""

    monkeypatch.setattr(inspo, "Http", lambda pause, token=None: _with_token(FakeApi, token))
    items, _, note, page = inspo.route_pinterest("riso poster", _args(pinterest_route="api"), FakeBrowser(), http, 5)
    assert items and items[0]["href"].endswith("/813744226451234567/")
    assert api_calls[0][0].startswith("https://api.pinterest.com/v5/search/pins?query=riso%20poster")
    assert api_calls[0][1] and api_calls[0][2] == "tok-SECRET-123"  # the token goes in the header only
    assert "SECRET" not in note and "SECRET" not in page and "SECRET" not in capsys.readouterr().out


def _with_token(cls, token):
    o = cls({})
    o.token = token
    return o


def test_route_session_reads_pins_through_owners_browser(monkeypatch):
    monkeypatch.delenv("PINTEREST_TOKEN", raising=False)
    found = [{"src": "https://i.pinimg.com/236x/36/0e/89/360e892d4fbe05ff59c913ec31ad526e.jpg", "w": 236, "h": 157,
              "alt": "Risograph Brushes", "href": "https://www.pinterest.com/pin/368380444544234480/", "hrefs": []}]
    http = FakeHttp({"pins/info/?pin_ids=368380444544234480": (200, fx("pinterest_pin_info.json"))})
    bm = FakeBrowser(own=True, found=found)
    items, _, note, _ = inspo.route_pinterest("risograph", _args(pinterest_route="session"), bm, http, 5)
    assert bm.rendered == ["https://www.pinterest.com/search/pins/?q=risograph"]
    assert len(items) == 1 and items[0]["maker"] == "Julia Schimautz" and "/originals/" in items[0]["src"]
    gated = FakeBrowser(own=True, found=[], title="Log in | Pinterest")
    _, _, note2, _ = inspo.route_pinterest("risograph", _args(pinterest_route="session"), gated, http, 5)
    assert "log in to Pinterest" in note2


def test_route_stops_on_429(monkeypatch):
    monkeypatch.delenv("PINTEREST_TOKEN", raising=False)
    http = FakeHttp({"pidgets/boards/": (429, "")})
    items, _, note, _ = inspo.route_pinterest("x", _args(board=["anna/riso", "carl/signs", "eve/pack"]), FakeBrowser(),
                                              http, 5)
    assert items == [] and "429" in note
    assert len([u for u, _ in http.calls if "pidgets/boards" in u]) == 1  # no hammering after the 429


def test_pinterest_is_opt_in():
    for d in inspo.DISCIPLINES:
        assert "pinterest" not in inspo.sites_for(d)
    assert "pinterest" not in inspo.sites_for(None)
    assert inspo.sites_for(None, "pinterest,dribbble") == ["pinterest", "dribbble"]
