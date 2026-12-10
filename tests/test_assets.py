# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Offline tests for scripts/assets.py manifest + verify. No network.

Run:  uv run tests/test_assets.py      (or: python -m pytest tests/test_assets.py)
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("assets", os.path.join(HERE, "..", "scripts", "assets.py"))
assets = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(assets)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
HDR = b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n" + b"\x00" * 32
GLB = b"glTF\x02\x00\x00\x00" + b"\x00" * 64
HTML = b"<!DOCTYPE html><html><body>403 Forbidden</body></html>"
TTF = b"\x00\x01\x00\x00" + b"\x00" * 64


class AssetsTestCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="nss-assets-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def put(self, rel, data):
        p = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        return p

    def prov(self, folder, items, with_sha=True):
        d = os.path.join(self.root, folder)
        os.makedirs(d, exist_ok=True)
        for it in items:
            p = os.path.join(d, it["path"])
            if with_sha and os.path.exists(p) and "sha256" not in it:
                it["sha256"] = assets.sha256(p)
        with open(os.path.join(d, "provenance.json"), "w") as f:
            json.dump({"items": items}, f)

    def verify(self, *extra):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = assets.main(["verify", self.root, *extra])
        return code, buf.getvalue()

    def manifest(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = assets.main(["manifest", self.root])
        return code, buf.getvalue()

    def good(self, folder="hdri", name="studio_1k.hdr", data=HDR, **over):
        self.put(f"{folder}/{name}", data)
        item = {"path": name, "source_url": "https://polyhaven.com/a/studio", "author": "Greg Zaal",
                "licence": "CC0-1.0", "title": "Studio"}
        item.update(over)
        self.prov(folder, [item])

    # ---------------------------------------------------------------- verify
    def test_clean_folder_passes(self):
        self.good()
        self.good("model", "chair.glb", GLB, source_url="https://polyhaven.com/a/chair")
        code, out = self.verify()
        self.assertEqual(code, 0, out)
        self.assertIn("PASS", out)

    def test_noncommercial_licence_fails(self):
        self.good(licence="CC BY-NC 4.0")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("NonCommercial", out)

    def test_sharealike_and_nd_fail(self):
        self.good(licence="CC-BY-SA-4.0")
        self.good("b", "x.png", PNG, licence="Attribution-NoDerivatives 4.0")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("ShareAlike", out)
        self.assertIn("NoDerivatives", out)

    def test_editorial_and_unknown_fail(self):
        self.good(licence="editorial use only")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("editorial", out)

    def test_old_cc_by_needs_explicit_allow(self):
        self.good(licence="CC BY 3.0")
        self.assertEqual(self.verify()[0], 1)
        self.assertEqual(self.verify("--allow", "CC-BY-3.0")[0], 0)

    def test_missing_source_url_fails(self):
        self.good(source_url="")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("source_url", out)

    def test_search_page_url_fails(self):
        self.good(source_url="https://example.com/search?q=chair")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("search page", out)

    def test_html_saved_as_zip_fails(self):
        self.good("pack", "pack.zip", HTML)
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("html", out.lower())

    def test_png_saved_as_jpg_fails(self):
        self.good("img", "photo.jpg", PNG)
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn(".jpg file holds png bytes", out)

    def test_orphan_file_fails(self):
        self.good()
        self.put("hdri/extra.png", PNG)
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("extra.png: no provenance entry", out)

    def test_changed_bytes_fail_sha(self):
        self.good()
        self.put("hdri/studio_1k.hdr", HDR + b"tampered")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("sha256 changed", out)

    def test_cc_by_needs_author(self):
        self.good("font", "Face.ttf", TTF, licence="CC-BY-4.0", author="")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("author", out)

    def test_ofl_mit_apache_isc_pass(self):
        for i, lic in enumerate(["OFL", "MIT License", "Apache 2.0", "ISC"]):
            self.good(f"f{i}", f"a{i}.ttf", TTF, licence=lic, source_url=f"https://github.com/x/y{i}")
        code, out = self.verify()
        self.assertEqual(code, 0, out)

    def test_owned_generation_needs_model(self):
        self.put("gen/hero.png", PNG)
        self.prov("gen", [{"path": "hero.png", "licence": "owned"}])
        self.assertEqual(self.verify()[0], 1)
        self.prov("gen", [{"path": "hero.png", "licence": "owned", "model": "meshy-7.5", "prompt": "a lamp"}])
        code, out = self.verify()
        self.assertEqual(code, 0, out)

    def test_listed_but_missing_file_fails(self):
        self.good()
        self.prov("hdri", [{"path": "studio_1k.hdr", "source_url": "https://polyhaven.com/a/s", "licence": "CC0"},
                           {"path": "gone.hdr", "source_url": "https://polyhaven.com/a/g", "licence": "CC0"}])
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("missing on disk", out)

    def test_strict_requires_sha(self):
        self.put("hdri/s.hdr", HDR)
        self.prov("hdri", [{"path": "s.hdr", "source_url": "https://polyhaven.com/a/s", "licence": "CC0"}],
                  with_sha=False)
        self.assertEqual(self.verify()[0], 0)
        self.assertEqual(self.verify("--strict")[0], 1)

    # ---------------------------------------------------------------- manifest
    def test_manifest_writes_table_credits_and_orphans(self):
        self.good()
        self.good("font", "Face.ttf", TTF, licence="CC BY 4.0", author="Jane Doe",
                  source_url="https://example.org/face", title="Face Sans")
        self.put("loose/orphan.png", PNG)
        self.put("hdri/copy.hdr", HDR)  # byte-identical duplicate, also an orphan
        code, out = self.manifest()
        self.assertEqual(code, 0)
        with open(os.path.join(self.root, "manifest.json")) as f:
            man = json.load(f)
        paths = {f["path"]: f for f in man["files"]}
        self.assertEqual(len(man["files"]), 4)
        self.assertIn(os.path.join("loose", "orphan.png"), man["orphans"])
        self.assertEqual(paths[os.path.join("font", "Face.ttf")]["licence"], "CC-BY-4.0")
        self.assertTrue(paths[os.path.join("hdri", "studio_1k.hdr")]["licence_ok"])
        self.assertTrue(any("duplicate_of" in f for f in man["files"]))
        with open(os.path.join(self.root, "LICENSES.md")) as f:
            md = f.read()
        self.assertLess(md.index("Credits (CC BY"), md.index("## All files"))
        self.assertIn("\"Face Sans\" by Jane Doe", md)
        self.assertIn("Orphans", md)
        for f in man["files"]:
            self.assertEqual(len(f["sha256"]), 64)

    def test_manifest_files_are_ignored_by_verify(self):
        self.good()
        self.manifest()
        code, out = self.verify()
        self.assertEqual(code, 0, out)

    # ---------------------------------------------------------------- helpers
    def test_norm_licence(self):
        cases = {"cc0": "CC0-1.0", "CC0 1.0 Universal": "CC0-1.0", "Creative Commons Zero": "CC0-1.0",
                 "CC Attribution": "CC-BY-4.0", "CC BY 4.0": "CC-BY-4.0",
                 "CC Attribution-NonCommercial-NoDerivs": "CC-BY-NC-ND-4.0",
                 "CC-BY-SA-3.0": "CC-BY-SA-3.0", "SIL Open Font License": "OFL-1.1", "OFL": "OFL-1.1",
                 "MIT": "MIT", "Apache-2.0": "Apache-2.0", "public domain": "PDM-1.0"}
        for raw, want in cases.items():
            self.assertEqual(assets.norm_licence(raw), want, raw)

    def test_sniff_kinds(self):
        for name, data, kind in (("a.hdr", HDR, "hdr"), ("a.glb", GLB, "glb"), ("a.png", PNG, "png"),
                                 ("a.jpg", JPG, "jpg"), ("a.zip", HTML, "html"), ("a.ttf", TTF, "ttf")):
            self.assertEqual(assets.sniff(self.put(name, data)), kind, name)

    def test_gltf_text_ok_but_html_gltf_fails(self):
        p = self.put("m/a.gltf", b'{"asset": {"version": "2.0"}}')
        self.assertIsNone(assets.magic_problem(p))
        p2 = self.put("m/b.gltf", HTML)
        self.assertIn("HTML", assets.magic_problem(p2))


if __name__ == "__main__":
    unittest.main(verbosity=1)
