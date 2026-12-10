# /// script
# requires-python = ">=3.9"
# dependencies = ["pytest", "pillow", "numpy"]
# ///
"""One provenance format across every writer and reader (offline).

Writers: provenance.py add, gen_image.py (via provenance.append), assets.py get, meshy.py download, blender_render.py.
Readers: provenance.py verify, assets.py verify/manifest, qa_gate.py --sold, studio.py status.
Also: the qa_gate palette threshold is on the 0-100 CIEDE2000 scale.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import sys
from unittest import mock

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)
import provenance as prov  # noqa: E402
import studio  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


assets = _load("assets")
meshy = _load("meshy")

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
GLB = b"glTF\x02\x00\x00\x00" + b"\x00" * 64


def quiet(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn(*a)
    return code, buf.getvalue()


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def test_assets_writer_is_the_shared_list_and_provenance_verify_reads_it(tmp_path):
    folder = str(tmp_path / "oak")
    put(os.path.join(folder, "textures", "oak_diff.jpg"), b"\xff\xd8\xff\xe0" + b"\x00" * 40)
    e = assets.entry_for(folder, "textures/oak_diff.jpg", source="polyhaven", licence="CC0-1.0",
                         source_url="https://polyhaven.com/a/oak", author="Rob")
    assets.add_provenance(folder, [e])
    data = json.load(open(os.path.join(folder, "provenance.json")))
    assert isinstance(data, list) and data[0]["file"] == "textures/oak_diff.jpg" and data[0]["kind"] == "asset"
    rows, ok = prov.verify(folder)
    assert ok, rows
    assert rows[0][0] == "PASS"  # asset entries need licence + source_url, not model/prompt
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 0, out


def test_gen_image_style_ledger_passes_assets_verify(tmp_path):
    folder = str(tmp_path / "gen")
    img = put(os.path.join(folder, "hero_01.png"), PNG)
    assert prov.main(["add", img, "--model", "flux.1-dev", "--provider", "nvidia", "--prompt", "a lamp"]) in (0, None)
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 0, out  # no licence/source_url demanded for a generated entry
    code, out = quiet(prov.main, ["verify", folder])
    assert code == 0, out


def test_generated_entry_still_needs_a_maker_and_hash(tmp_path):
    folder = str(tmp_path / "gen")
    put(os.path.join(folder, "x.png"), PNG)
    prov.save(os.path.join(folder, "provenance.json"), [{"file": "x.png", "kind": "generated"}])
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 1 and "model, provider or owner" in out
    # a licence stated on a generated entry is still checked
    prov.save(os.path.join(folder, "provenance.json"),
              [{"file": "x.png", "kind": "generated", "model": "m", "licence": "CC-BY-NC-4.0"}])
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 1 and "NonCommercial" in out


def test_legacy_schema_items_path_is_read_everywhere(tmp_path):
    folder = str(tmp_path / "legacy")
    put(os.path.join(folder, "model.glb"), GLB)
    sha = prov.sha256_file(os.path.join(folder, "model.glb"))
    legacy = {"schema": "no-slop-provenance/1", "items": [
        {"path": "model.glb", "sha256": sha, "source": "meshy-api", "model": "meshy-7.5", "provider": "meshy",
         "licence": "owned", "prompt": "a lamp", "date": "2026-12-11"}]}
    json.dump(legacy, open(os.path.join(folder, "provenance.json"), "w"))
    rows, ok = prov.verify(folder)
    assert ok and rows[0][2] == "model.glb", rows
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 0, out
    assert prov.load(os.path.join(folder, "provenance.json"))[0]["file"] == "model.glb"
    # the next write converts the ledger to the list format and keeps the old entry
    put(os.path.join(folder, "thumb.png"), PNG)
    prov.upsert(folder, [{"file": "thumb.png", "sha256": prov.sha256_file(os.path.join(folder, "thumb.png")),
                          "kind": "generated", "model": "meshy-7.5", "provider": "meshy"}])
    data = json.load(open(os.path.join(folder, "provenance.json")))
    assert isinstance(data, list) and [d["file"] for d in data] == ["model.glb", "thumb.png"]
    assert studio._count_provenance(os.path.join(folder, "provenance.json")) == 2


def test_meshy_download_writes_the_shared_list(tmp_path):
    task = {"id": "t1", "type": "text-to-3d", "input": {"ai_model": "meshy-7.5", "prompt": "a lamp"},
            "output": {"model_urls": {"glb": "https://x/model.glb"}, "thumbnail_url": "https://x/t.png"}}

    def fake_urlopen(req, timeout=0):
        return io.BytesIO(GLB if req.full_url.endswith(".glb") else PNG)

    with mock.patch.object(meshy.urllib.request, "urlopen", fake_urlopen):
        quiet(meshy.fetch, task, str(tmp_path), "glb")
    folder = str(tmp_path / "t1")
    data = json.load(open(os.path.join(folder, "provenance.json")))
    assert isinstance(data, list) and {d["file"] for d in data} == {"model.glb", "thumbnail.png"}
    assert all(d["kind"] == "generated" and d["provider"] == "meshy" and d["model"] == "meshy-7.5" for d in data)
    rows, ok = prov.verify(folder)
    assert ok and all(r[0] == "PASS" for r in rows), rows
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 0, out


def test_render_entry_shape_passes_both_verifiers(tmp_path):
    """blender_render.py needs bpy, so build the same entry it writes (kind=render) and check the readers."""
    folder = str(tmp_path / "render")
    hero = put(os.path.join(folder, "hero.png"), PNG)
    entry = {"file": "hero.png", "sha256": prov.sha256_file(hero), "kind": "render", "provider": "blender",
             "model": "blender 5.2 cycles", "date": prov.now_iso(), "prompt": None,
             "refs": ["/abs/model.glb", "/abs/studio.hdr"], "source_model": "/abs/model.glb", "hdri": "studio.hdr",
             "settings": {"engine": "cycles", "samples": 128}}
    prov.upsert(folder, [entry])
    rows, ok = prov.verify(folder)
    assert ok and rows[0][0] == "PASS", rows
    code, out = quiet(assets.main, ["verify", folder])
    assert code == 0, out


def test_blender_render_source_writes_render_entries():
    src = open(os.path.join(SCRIPTS, "blender_render.py")).read()
    assert '"--no-provenance"' in src and '"kind": "render"' in src and "provlib.upsert" in src


def test_qa_gate_sold_finds_hash_in_list_and_legacy(tmp_path):
    qa_gate = _load("qa_gate")
    img_p = str(tmp_path / "hero.png")
    Image.new("RGB", (64, 64), (200, 80, 40)).save(img_p)
    args = argparse.Namespace(display=None, min_scale=2.0, min_long=10, allow_violet=False, ocr=False,
                              slop=False, sold=True, generated=False, ui=False)
    prov.save(str(tmp_path / "provenance.json"), [{"file": "hero.png", "sha256": prov.sha256_file(img_p)}])
    lv = {c["check"]: c["level"] for c in qa_gate.check(img_p, args, None)["checks"]}
    assert lv["provenance"] == "PASS"
    json.dump({"items": [{"path": "hero.png", "sha256": prov.sha256_file(img_p)}]},
              open(tmp_path / "provenance.json", "w"))
    lv = {c["check"]: c["level"] for c in qa_gate.check(img_p, args, None)["checks"]}
    assert lv["provenance"] == "PASS"


def test_qa_gate_palette_threshold_is_ciede2000_18(tmp_path):
    qa_gate = _load("qa_gate")
    assert qa_gate.PALETTE_DE_MAX == 18.0
    img_p = str(tmp_path / "brand.png")
    a = np.zeros((400, 400, 3), np.uint8)
    a[:] = (0x24, 0x60, 0x42)          # dE ~2 from the token: on brand (the old 0.6 cut-off warned here)
    a[:, 300:] = (0xf2, 0xee, 0xe4)    # paper token exactly
    Image.fromarray(a).save(img_p)
    args = argparse.Namespace(display=None, min_scale=2.0, min_long=10, allow_violet=False, ocr=False,
                              slop=False, sold=False, generated=False, ui=False)
    tokens = {"green": "#1e5a3c", "paper": "#f2eee4"}
    lv = {c["check"]: c for c in qa_gate.check(img_p, args, tokens)["checks"]}
    assert lv["palette"]["level"] == "PASS", lv["palette"]
    a[:, :300] = (0xe0, 0x20, 0x90)    # hot pink: far from both tokens
    Image.fromarray(a).save(img_p)
    lv = {c["check"]: c for c in qa_gate.check(img_p, args, tokens)["checks"]}
    assert lv["palette"]["level"] == "WARN", lv["palette"]
