"""Security regression tests: path confinement, URL schemes, size caps, secret handling, agy sandboxing,
subprocess argument safety, HTML escaping in boards, installer behaviour. Offline: every network call is faked."""
import argparse
import io
import json
import os
import subprocess
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import safeio  # noqa: E402

# Built at runtime so secret scanners do not flag the test source itself.
FAKE_NV = "nvapi-" + "FAKE" * 5
FAKE_TOKEN = "tok" + "-FAKE-" + "0" * 12


# ---------------------------------------------------------------- safeio primitives

@pytest.mark.parametrize("raw,want", [
    ("../../etc/passwd", "passwd"),
    ("..", "file"),
    (".", "file"),
    ("--exec=rm -rf ~", "exec_rm -rf _"),
    ("a/b\\c.png", "c.png"),
    ("", "file"),
    ("ok name [1].jpg", "ok name [1].jpg"),
    ("\x00evil.png", "_evil.png"),
])
def test_safe_name(raw, want):
    assert safeio.safe_name(raw) == want


def test_safe_name_never_hidden_or_dash_and_bounded():
    for raw in (".bashrc", "-rf", "...x", "a" * 500 + ".png"):
        n = safeio.safe_name(raw)
        assert not n.startswith((".", "-")) and "/" not in n and len(n) <= 120


def test_confine(tmp_path):
    root = tmp_path / "out"
    root.mkdir()
    assert safeio.confine(str(root), "a/b.png") == os.path.join(os.path.realpath(root), "a", "b.png")
    for bad in ("../x", "/etc/passwd", "a/../../x", "", "a\x00b", "..\\..\\x"):
        with pytest.raises(safeio.UnsafeError):
            safeio.confine(str(root), bad)
    (root / "link").symlink_to(tmp_path)  # a symlink inside the folder that points out of it
    with pytest.raises(safeio.UnsafeError):
        safeio.confine(str(root), "link/escaped.txt")


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://x/y", "data:text/html,hi", "javascript:alert(1)",
                                 "/local/path", "http://", "chrome://settings"])
def test_check_url_refuses_non_http(url):
    with pytest.raises(safeio.UnsafeError):
        safeio.check_url(url)


def test_check_url_allows_http_and_https():
    assert safeio.check_url("https://a.example/x?y=1")
    assert safeio.check_url("http://a.example/")


def test_urlopen_refuses_file_url_before_opening(monkeypatch):
    def never(*a, **k):
        raise AssertionError("urlopen must not be reached")
    monkeypatch.setattr(safeio.urllib.request, "urlopen", never)
    with pytest.raises(safeio.UnsafeError):
        safeio.urlopen("file:///etc/passwd", timeout=5)
    with pytest.raises(ValueError):
        safeio.urlopen("https://a.example/", timeout=None)


def test_urlopen_refuses_redirect_to_other_scheme(monkeypatch):
    class R(io.BytesIO):
        def geturl(self):
            return "ftp://elsewhere/x"
    monkeypatch.setattr(safeio.urllib.request, "urlopen", lambda req, timeout=None: R(b"x"))
    with pytest.raises(safeio.UnsafeError):
        safeio.urlopen("https://a.example/", timeout=5)


def test_read_and_copy_capped():
    class R(io.BytesIO):
        headers = {}
    assert safeio.read_capped(R(b"abc"), 3) == b"abc"
    with pytest.raises(safeio.UnsafeError):
        safeio.read_capped(R(b"abcd"), 3)

    class Declared(io.BytesIO):
        headers = {"Content-Length": "999999999"}
    with pytest.raises(safeio.UnsafeError):
        safeio.read_capped(Declared(b"a"), 1000)
    out = io.BytesIO()
    with pytest.raises(safeio.UnsafeError):
        safeio.copy_capped(R(b"x" * 100), out, cap=50, chunk=10)


def test_image_kind():
    assert safeio.image_kind(b"\xff\xd8\xff\xe0rest") == "jpg"
    assert safeio.image_kind(b"\x89PNG\r\n\x1a\nrest") == "png"
    assert safeio.image_kind(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"
    assert safeio.image_kind(b"<?xml version='1.0'?><svg xmlns='x'/>") == "svg"
    assert safeio.image_kind(b"<!doctype html><title>blocked</title>") is None
    assert safeio.image_kind(b"#!/bin/sh\nrm -rf /") is None


def test_redact():
    s = safeio.redact("GET https://x/y?api_key=%s&q=1 Authorization: Bearer %s key %s"
                      % (FAKE_TOKEN, FAKE_TOKEN, FAKE_NV))
    assert FAKE_TOKEN not in s and FAKE_NV not in s and "q=1" in s


# ---------------------------------------------------------------- secrets: env vars only

def test_slop_score_never_reads_other_tools_env_files(tmp_path, monkeypatch, capsys):
    import slop_score
    prof = tmp_path / ".hermes" / "profiles" / "p"
    prof.mkdir(parents=True)
    (prof / ".env").write_text("NVIDIA_API_KEY=%s\n" % FAKE_NV)
    (tmp_path / ".hermes" / ".env").write_text("NVIDIA_API_KEY=%s\n" % FAKE_NV)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    env = slop_score.nvidia_env()
    assert "NVIDIA_API_KEY" not in env
    err = capsys.readouterr().err
    assert "export NVIDIA_API_KEY" in err and FAKE_NV not in err
    monkeypatch.setenv("NVIDIA_API_KEY", FAKE_NV)
    assert slop_score.nvidia_env()["NVIDIA_API_KEY"] == FAKE_NV
    assert FAKE_NV not in capsys.readouterr().err


def test_no_script_reads_another_tools_dotenv():
    import glob
    import re
    for p in glob.glob(os.path.join(ROOT, "scripts", "*.py")):
        src = open(p, encoding="utf-8").read()
        assert not re.search(r"\.hermes/(profiles/\*/)?\.env|\.claude/\.env|\.codex/\.env", src), p


def test_smithsonian_key_rides_in_a_header_not_the_url(monkeypatch):
    import ref_search as rs
    seen = {}

    def fake_get_json(url, *a, headers=None, **k):
        seen["url"], seen["headers"] = url, headers or {}
        return {"response": {"rows": []}}
    monkeypatch.setattr(rs, "get_json", fake_get_json)
    monkeypatch.setenv("SI_API_KEY", FAKE_TOKEN)
    rs.src_smithsonian("poster", 3, "any")
    assert FAKE_TOKEN not in seen["url"] and "api_key" not in seen["url"]
    assert seen["headers"].get("X-Api-Key") == FAKE_TOKEN


def test_hf_token_only_goes_to_the_space_host(monkeypatch):
    import gen_image as g
    calls = []
    monkeypatch.setattr(g, "http", lambda url, headers=None, **k: calls.append((url, headers)) or b"x")
    auth = {"Authorization": "Bearer " + FAKE_TOKEN}
    g.fetch_url("https://evil.example/file.png", auth, auth_host="space.hf.space")
    g.fetch_url("https://space.hf.space/file=/tmp/x.png", auth, auth_host="space.hf.space")
    assert calls[0][1] is None and calls[1][1] == auth


def test_music_config_scan_reads_only_mcp_entries(tmp_path, monkeypatch):
    import music
    cj = tmp_path / ".claude.json"
    cj.write_text(json.dumps({"oauthAccount": {"token": FAKE_TOKEN + ":19501"},
                              "mcpServers": {"x": {"command": "npx", "env": {"T": FAKE_TOKEN}}}}))
    assert music.config_mentions_port(str(cj), 19501) is False  # the port in a token field does not count
    cj.write_text(json.dumps({"projects": {"/p": {"mcpServers": {"edits": {"url": "http://127.0.0.1:19501/mcp"}}}}}))
    assert music.config_mentions_port(str(cj), 19501) is True
    assert music.config_mentions_port(str(tmp_path / "missing.json"), 19501) is False
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("NSS_NO_CONFIG_SCAN", "1")
    monkeypatch.delenv("NSS_EDITS_MCP", raising=False)
    assert music.edits_status()["configured_in"] == []


def test_doctor_config_scan_names_only_and_opt_out(tmp_path, monkeypatch):
    import doctor
    (tmp_path / ".claude.json").write_text(json.dumps(
        {"mcpServers": {"playwright": {"command": "npx", "env": {"TOKEN": FAKE_TOKEN}}}}))
    monkeypatch.setattr(doctor, "HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("NSS_NO_CONFIG_SCAN", raising=False)
    hits = doctor.mcp_status()
    assert FAKE_TOKEN not in json.dumps(hits) and hits["playwright"]
    monkeypatch.setenv("NSS_NO_CONFIG_SCAN", "1")
    assert not doctor.mcp_status()["playwright"]


# ---------------------------------------------------------------- agy: sandboxed, cold workspace

def test_agy_calls_are_sandboxed(tmp_path, monkeypatch):
    import abtest
    import gen_image as g
    import studio
    assert "--sandbox" in abtest.DEFAULT_CMD
    assert "--sandbox" in abtest.build_cmd(abtest.DEFAULT_CMD, "p", "m", str(tmp_path), 60)
    monkeypatch.setattr(g, "agy_bin", lambda: "/x/agy")
    r = g.build_request("agy", None, "a lime", [], None, None, 1, None, None, None)
    assert "--sandbox" in r["cmd"]
    img = tmp_path / "hero.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / "CRIT.md").write_text("# crit\n")
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["files"] = cmd, sorted(os.listdir(kw["cwd"]))
        return subprocess.CompletedProcess(cmd, 0, stdout="no scores", stderr="")
    monkeypatch.setattr(studio, "find_agy", lambda: "/fake/agy")
    monkeypatch.setattr(studio.subprocess, "run", fake_run)
    studio.cmd_crit_external([str(tmp_path), "--image", str(img)])
    assert "--sandbox" in seen["cmd"] and seen["files"] == ["hero.png"]


def test_agy_collect_ignores_symlinks(tmp_path):
    import time
    import gen_image as g
    secret = tmp_path / "secret.txt"
    secret.write_text("not an image")
    work = tmp_path / "work"
    work.mkdir()
    (work / "stolen.png").symlink_to(secret)
    (work / "real.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    got = g.agy_collect(str(work), [], None, time.time() - 60, 5)
    assert [os.path.basename(p) for p in got] == ["real.png"]
    assert g.agy_brain_dir("../../etc") == os.path.join(os.path.dirname(g.agy_brain_dir("x")), "etc")


# ---------------------------------------------------------------- subprocess argument safety

def test_ytdlp_target_goes_after_double_dash(monkeypatch):
    import music
    seen = []
    monkeypatch.setattr(music, "ytdlp_bin", lambda: "/x/yt-dlp")
    monkeypatch.setattr(music.subprocess, "run", lambda cmd, **k: seen.append(cmd) or
                        subprocess.CompletedProcess(cmd, 0, stdout='{"entries": []}', stderr=""))
    music.ytdlp_json(["--flat-playlist", "-J", "--exec=touch /tmp/pwned"])
    cmd = seen[0]
    assert "--ignore-config" in cmd and cmd[-2:] == ["--", "--exec=touch /tmp/pwned"]


def test_music_fetch_refuses_non_http_and_uses_double_dash(tmp_path, monkeypatch):
    import music
    monkeypatch.setattr(music, "ytdlp_bin", lambda: "/x/yt-dlp")
    with pytest.raises(safeio.UnsafeError):
        music.fetch("--exec=id", str(tmp_path))
    seen = []
    monkeypatch.setattr(music.subprocess, "run", lambda cmd, **k: seen.append(cmd) or
                        subprocess.CompletedProcess(cmd, 1, stdout="", stderr="nope"))
    with pytest.raises(RuntimeError):
        music.fetch("https://www.youtube.com/watch?v=x", str(tmp_path))
    assert seen[0][-2:] == ["--", "https://www.youtube.com/watch?v=x"]


# ---------------------------------------------------------------- downloads: confinement and sniffing

def _zip_bytes(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in members:
            z.writestr(name, data)
        info = zipfile.ZipInfo("link.jpg")
        info.external_attr = (0o120777 << 16)
        z.writestr(info, "/etc/passwd")
    return buf.getvalue()


def test_ambientcg_zip_slip_is_confined(tmp_path, monkeypatch):
    import assets
    out = tmp_path / "assets"
    blob = _zip_bytes([("../evil.txt", b"x"), ("/abs_evil.txt", b"x"), ("Paper001_2K_Color.jpg", b"\xff\xd8\xff")])
    monkeypatch.setattr(assets, "get_json", lambda url: {"assets": [
        {"id": "Paper001", "downloads": [{"attributes": "2K-JPG", "url": "https://x/get?file=Paper001_2K-JPG.zip"}]}]})

    def fake_download(url, dest, expect_md5=None):
        open(dest, "wb").write(blob)
        return dest
    monkeypatch.setattr(assets, "download", fake_download)
    ns = argparse.Namespace(asset_id="Paper001", res="2K-JPG", out=str(out), keep_zip=False)
    assets.acg_get(ns)
    assert not (tmp_path / "evil.txt").exists() and not os.path.exists("/abs_evil.txt")
    assert (out / "Paper001" / "Paper001_2K_Color.jpg").exists()
    assert not (out / "Paper001" / "link.jpg").is_symlink()
    monkeypatch.setattr(assets, "get_json", lambda url: {"assets": [
        {"id": "../../escape", "downloads": [{"attributes": "2K-JPG", "url": "https://x/a.zip"}]}]})
    with pytest.raises(SystemExit):
        assets.acg_get(ns)


def test_polyhaven_include_paths_are_confined(tmp_path, monkeypatch):
    import assets
    files = {"gltf": {"1k": {"gltf": {"url": "https://dl/a.gltf", "md5": None,
                                      "include": {"../../evil.bin": {"url": "https://dl/e"},
                                                  "textures/ok.jpg": {"url": "https://dl/ok"}}}}}}
    monkeypatch.setattr(assets, "get_json", lambda url: files if "/files/" in url else {"name": "A"})

    def fake_download(url, dest, expect_md5=None):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, "wb").write(b"data")
        return dest
    monkeypatch.setattr(assets, "download", fake_download)
    ns = argparse.Namespace(slug="chair_01", res="1k", format="gltf", maps=None, out=str(tmp_path / "a"))
    assets.ph_get(ns)
    assert (tmp_path / "a" / "chair_01" / "textures" / "ok.jpg").exists()
    assert not (tmp_path / "evil.bin").exists()
    with pytest.raises(SystemExit):
        assets.ph_get(argparse.Namespace(slug="../x", res="1k", format=None, maps=None, out=str(tmp_path)))


def test_meshy_task_id_cannot_escape(tmp_path, monkeypatch):
    import meshy
    task = {"id": "../../escaped", "type": "text-to-3d", "input": {},
            "output": {"model_urls": {"glb": "https://x/model.glb"}}}
    monkeypatch.setattr(meshy.urllib.request, "urlopen", lambda req, timeout=0: io.BytesIO(b"glTF"))
    out = tmp_path / "out"
    try:
        meshy.fetch(task, str(out), "glb")
    except SystemExit:
        pass
    assert not (tmp_path / "escaped").exists()
    assert (out / "escaped" / "model.glb").exists()
    task["output"]["model_urls"]["glb"] = "file:///etc/passwd"
    with pytest.raises(safeio.UnsafeError):
        meshy.fetch(dict(task, id="t2"), str(out), "glb")


def test_ref_search_refuses_non_images_and_local_urls():
    import ref_search as rs
    with pytest.raises(ValueError):
        rs.to_jpeg(b"<!doctype html><title>Access denied</title>")
    with pytest.raises(ValueError):
        rs.to_jpeg(b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>")
    with pytest.raises(safeio.UnsafeError):
        rs.get_bytes("file:///etc/passwd")


def test_inspo_http_refuses_file_urls():
    import inspo
    st, body, _ = inspo.Http(pause=0).get("file:///etc/passwd")
    assert st is None and b"root:" not in body


def test_fonts_metadata_names_are_sanitised():
    assert safeio.safe_name("../../.bashrc", default="font.ttf") == "bashrc"


# ---------------------------------------------------------------- boards: scraped text is inert

def test_board_html_escapes_scraped_text_and_drops_script_links(tmp_path):
    import make_board
    from PIL import Image
    im = Image.new("RGB", (40, 40), "red")
    items = [{"file": "a.jpg", "_img": im, "_pal": [("#ff0000", 1.0)], "url": "javascript:alert(1)",
              "creator": "<img src=x onerror=alert(1)>", "source": "\"><script>alert(2)</script>",
              "lesson": "</p><script>alert(3)</script>", "group": "g", "licence": "x", "score": 1}]
    out = tmp_path / "board.html"
    make_board.write_html(items, "<script>t</script>", str(out), [("#ff0000", 1.0)])
    doc = out.read_text()
    assert "<script>" not in doc and "javascript:" not in doc and "<img src=x" not in doc
    assert "Content-Security-Policy" in doc and "default-src 'none'" in doc


def test_board_refuses_refs_json_paths_outside_the_folder(tmp_path):
    import make_board
    assert make_board.inside(str(tmp_path), "sub/a.jpg")
    assert not make_board.inside(str(tmp_path), "../outside.jpg")


# ---------------------------------------------------------------- installer and ignore rules

def _run_install(home):
    env = dict(os.environ, HOME=str(home))
    return subprocess.run(["bash", os.path.join(ROOT, "install.sh")], env=env, capture_output=True, text=True,
                          timeout=30)


def test_install_never_overwrites_a_real_folder(tmp_path):
    real = tmp_path / ".claude" / "skills" / "no-slop-studio"
    real.mkdir(parents=True)
    (real / "mine.txt").write_text("keep me")
    r = _run_install(tmp_path)
    assert r.returncode == 0 and "skip" in r.stderr
    assert not real.is_symlink() and (real / "mine.txt").read_text() == "keep me"


def test_install_links_only_into_existing_agent_folders(tmp_path):
    (tmp_path / ".claude").mkdir()
    r = _run_install(tmp_path)
    assert r.returncode == 0
    link = tmp_path / ".claude" / "skills" / "no-slop-studio"
    assert link.is_symlink() and os.path.realpath(link) == os.path.realpath(ROOT)
    assert not (tmp_path / ".hermes").exists()  # never created an agent folder that was not there


def test_install_script_has_no_network_or_sudo():
    src = open(os.path.join(ROOT, "install.sh"), encoding="utf-8").read()
    code = "\n".join(line for line in src.splitlines() if not line.lstrip().startswith("#"))
    for bad in ("curl", "wget", "sudo ", "| sh", "|sh", "| bash", "rm -rf"):
        assert bad not in code, bad


def test_gitignore_covers_secrets_and_local_banks():
    lines = set(open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read().split())
    for want in (".env", ".env.*", "*.key", "jobs/", "scratch/", ".DS_Store", "__pycache__/", "refs/", "banks/"):
        assert want in lines, want
