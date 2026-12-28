"""page_probe.py: each rule has a page that breaks it and the good page breaks none."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import page_probe as pp  # noqa: E402
import studio  # noqa: E402


def _chromium_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return os.path.exists(p.chromium.executable_path)
    except Exception:
        return False


browser = pytest.mark.skipif(not _chromium_ok(), reason="playwright Chromium not installed")

HEAD = ("<!doctype html><html lang=en><meta name=viewport content='width=device-width'><title>t</title><style>"
        "body{margin:0;font:16px sans-serif} a,button{display:inline-block;padding:14px}"
        "button:hover,a:hover{background:#dde} :focus-visible{outline:2px solid #036}"
        "@keyframes slide{to{transform:translateX(40px)}} section{height:1400px}</style>")
GOOD = HEAD + """<style>@media (prefers-reduced-motion:no-preference){.r{animation:slide 2s 3}}
.fade{opacity:0;transition:opacity .2s}.fade.in{opacity:1}</style>
<h1>Boats leaving today</h1><button>Book a seat</button><button>Save <span style="opacity:0">Saved</span></button>
<p>Read the <a href="#x" style="display:inline;padding:0">timetable</a> before you travel.</p>
<div role=menu style="opacity:0">hidden menu</div><section></section><p class=fade>The last ferry is at nine.</p>
<script>document.querySelectorAll('.fade').forEach(e=>new IntersectionObserver((x,o)=>x[0].isIntersecting&&
e.classList.add('in')).observe(e))</script>"""

BROKEN = {
    "overflow": HEAD + "<div style='width:2000px'>A very wide table of sailings</div>",
    "stuck-hidden": HEAD + "<section></section><p style='opacity:0'>Prices nobody will ever read</p>",
    "broken-image": HEAD + "<p>Photo</p><img src=nope.png alt=x>",
    "script-error": HEAD + "<p>Text</p><script>missing.call()</script>",
    "no-focus": HEAD + "<style>button:focus-visible{outline:none}</style><button>Book a seat</button>",
    "ignores-reduced-motion": HEAD + "<h1 style='animation:slide 2s infinite'>Always moving</h1>",
    "offscreen-motion": HEAD + "<section></section><h2 style='animation:slide 2s infinite'>Far below</h2><section></section>",
    "dead-hover": HEAD + "<style>button:hover{background:buttonface}</style><button style='background:buttonface'>Book</button>",
    "needs-js": HEAD + "<div id=a></div><script>a.textContent='The whole page is written by a script. '.repeat(9)</script>",
}


@pytest.fixture(autouse=True)
def _no_brake(monkeypatch):
    monkeypatch.setenv("NSS_LOAD_MAX", "0")


def _rules(tmp_path, html, widths=(1440,)):
    f = tmp_path / "p.html"
    f.write_text(html)
    rep = pp.run([str(f)], str(tmp_path / "qa"), widths)
    return rep, {x["rule"] for r in rep["results"] for x in r["findings"]}


@browser
def test_a_good_page_has_no_findings(tmp_path):
    rep, rules = _rules(tmp_path, GOOD, (1440, 390))
    assert rules == set() and rep["status"] == "PASS"


@browser
@pytest.mark.parametrize("rule", sorted(BROKEN))
def test_each_fault_is_caught_alone(tmp_path, rule):
    rep, rules = _rules(tmp_path, BROKEN[rule])
    assert rule in rules
    assert (rep["status"] == "FAIL") == bool(rules & set(pp.FAILS))


@browser
def test_small_target_on_phone_only(tmp_path):
    html = HEAD + "<button style='padding:0;width:16px;height:16px'>x</button>"
    assert "small-target" in _rules(tmp_path, html, (390,))[1]
    assert "small-target" not in _rules(tmp_path, html, (1440,))[1]


@browser
def test_invisible_spinner_is_not_motion(tmp_path):
    html = HEAD + "<button>Save<i style='opacity:0;animation:slide 1s infinite;display:block'>.</i></button>"
    assert "ignores-reduced-motion" not in _rules(tmp_path, html)[1]


@browser
def test_built_site_with_module_scripts_and_root_paths(tmp_path):
    """What `vite build` writes: a crossorigin module script at /assets. file:// would refuse to run it."""
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("document.querySelector('p').style.opacity = 1")
    html = HEAD + "<p style='opacity:0'>Shown by the module</p><script type=module crossorigin src=/assets/app.js></script>"
    assert "stuck-hidden" not in _rules(tmp_path, html)[1]


def test_a_page_cannot_read_secrets_or_leave_its_root(tmp_path):
    root = tmp_path / "site"
    (root / ".git").mkdir(parents=True)
    page = root / "index.html"
    page.write_text("x")
    (root / ".env").write_text("KEY=1")
    (tmp_path / "secret.txt").write_text("s")
    (root / "link.txt").symlink_to(tmp_path / "secret.txt")
    (root / "env.txt").symlink_to(root / ".env")
    (root / "sub").mkdir()
    (root / "sub" / ".env").write_text("KEY=2")
    (root / "esc").mkdir()
    (root / "esc" / "index.html").symlink_to(tmp_path / "secret.txt")
    assert pp.site_root(str(page)) == str(root.resolve())
    assert pp.local_file(str(page), str(root), "/index.html")
    for bad in ("/.env", "/%2eenv", "/../secret.txt", "/%2e%2e/secret.txt", "/link.txt", "/env.txt", "/a%5c..%5c.env", "/sub%5c.env",
                "/esc", "/esc/", "/nope.js"):
        assert pp.local_file(str(page), str(root), bad) is None, bad


GOOD_PATTERNS = {
    "accordion": "<div style='max-height:0;overflow:hidden'><p style='opacity:0'>Closed answer</p></div>",
    "fade-carousel": "<div style='display:grid'><h2 style='grid-area:1/1'>First slide</h2>"
                     "<h2 style='grid-area:1/1;opacity:0'>Second slide</h2></div>",
    "skip-link": "<style>.s{position:absolute;left:-9999px}.s:focus{left:16px;outline:none}</style>"
                 "<a class=s href=#m>Skip to content</a>",
    "dashed-focus": "<style>button{border:2px solid}button:focus-visible{outline:none;border-style:dashed}</style>"
                    "<button>Book a seat</button>",
    "svg-focus": "<style>button:focus-visible{outline:none}button:focus-visible svg{fill:red}</style>"
                 "<button aria-label=Star><svg width=20 height=20><circle r=9 cx=10 cy=10 /></svg></button>",
    "hidden-spinner": "<i style='visibility:hidden;display:block;width:20px;animation:slide 1s infinite'>o</i>",
    "scroll-widget-in-hero": "<div style='height:700px;overflow-y:auto;overscroll-behavior:contain'><div style='height:9000px'>"
                             "Log lines</div></div><section></section><p id=z style='opacity:0'>Below the fold</p>"
                             "<script>new IntersectionObserver(x=>x[0].isIntersecting&&(z.style.opacity=1)).observe(z)"
                             "</script>",
    "inner-scroll": "<style>html,body{height:100%;overflow:hidden}nav{position:fixed;width:200px;height:100%}"
                    "main{height:100%;overflow-y:auto;margin-left:200px}</style><nav>Menu</nav><main>"
                    "<section></section><section></section><section></section><p id=z style='opacity:0'>Last card</p></main>"
                    "<script>new IntersectionObserver(x=>x[0].isIntersecting&&(z.style.opacity=1)).observe(z)</script>",
}


@browser
@pytest.mark.parametrize("name", sorted(GOOD_PATTERNS))
def test_ordinary_patterns_do_not_fail(tmp_path, name):
    rep, _ = _rules(tmp_path, HEAD + GOOD_PATTERNS[name])
    assert rep["status"] == "PASS", rep["results"][0]["findings"]


@browser
def test_faults_that_hid_from_the_first_version(tmp_path):
    smooth = "<style>html{scroll-behavior:smooth}</style>" + BROKEN["overflow"]
    assert "overflow" in _rules(tmp_path, smooth)[1]
    late = HEAD + ("<section></section><h2 id=z>Far below</h2><script>new IntersectionObserver(x=>x[0].isIntersecting&&"
                   "(z.style.animation='slide 2s infinite')).observe(z)</script>")
    assert "ignores-reduced-motion" in _rules(tmp_path, late)[1]
    hero = HEAD + "<div style='position:relative;height:300px'><h1 style='position:absolute;opacity:0'>Lost title</h1></div>"
    assert "stuck-hidden" in _rules(tmp_path, hero)[1]
    over_photo = hero.replace("<h1", "<div style='position:absolute;inset:0;background:#246'></div><h1")
    assert "stuck-hidden" in _rules(tmp_path, over_photo)[1]
    section = HEAD + ("<div style='position:relative'><div style='position:absolute;inset:0;background:#eee'></div>"
                      "<h2 style='opacity:0'>Lost section heading</h2></div>")
    assert "stuck-hidden" in _rules(tmp_path, section)[1]


def test_usage_errors():
    assert pp.main(["/no/such.html"]) == 2
    assert pp.main(["file:///etc/hosts"]) == 2


def test_studio_status_blocks_ui_jobs_only(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "qa").mkdir()
    page = tmp_path / "out" / "index.html"
    page.write_text(GOOD)
    outs, ui, brand = [str(page)], {"discipline": "ui"}, {"discipline": "brand"}
    assert studio.probe_status(str(tmp_path), ui, outs)[0] == "FAIL"      # never probed
    assert studio.probe_status(str(tmp_path), brand, outs)[0] == "WARN"
    rep = {"status": "FAIL", "files": [str(page)], "results": [{"findings": [{"rule": "overflow", "level": "FAIL"}]}]}
    (tmp_path / "qa" / "page_probe.json").write_text(json.dumps(rep))
    st, detail = studio.probe_status(str(tmp_path), ui, outs)
    assert st == "FAIL" and "overflow" in detail
    rep.update(status="PASS", results=[{"findings": []}])
    (tmp_path / "qa" / "page_probe.json").write_text(json.dumps(rep))
    assert studio.probe_status(str(tmp_path), ui, outs)[0] == "PASS"
    (tmp_path / "out" / "app.css").write_text("x")
    os.utime(tmp_path / "out" / "app.css", (4e9, 4e9))
    assert "stale" in studio.probe_status(str(tmp_path), ui, outs)[1]
    os.utime(tmp_path / "qa" / "page_probe.json", (1, 1))
    assert "stale" in studio.probe_status(str(tmp_path), ui, outs)[1]


def test_a_poster_typeset_in_html_is_not_a_page(tmp_path):
    f = tmp_path / "poster.html"
    f.write_text("<body style='width:1080px'>POSTER</body>")
    assert studio.probe_pages([str(f)], {"discipline": "poster"}) == []
    assert studio.probe_pages([str(f)], {"discipline": "web"}) == [str(f)]
