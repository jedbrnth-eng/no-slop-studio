"""Offline tests for scripts/gen_image.py: request building, auto-routing, spend gate, refs.json append.
No network: every test either builds requests or stubs run_provider. Run: uv run --with pytest pytest tests/"""
import base64
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import gen_image as g  # noqa: E402
import provenance as prov  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(*a, **k)
    return code, out.getvalue(), err.getvalue()


class RoutingTest(unittest.TestCase):
    def test_auto_free_first_no_spend(self):
        avail = lambda p: p in ("nvidia", "hf", "gemini")  # noqa: E731
        self.assertEqual(g.choose_routes("auto", [], False, avail), ["nvidia", "hf"])

    def test_auto_with_spend_full_preference_order(self):
        avail = lambda p: True  # noqa: E731
        self.assertEqual(g.choose_routes("auto", [], True, avail), ["gemini", "agy", "nvidia", "hf", "openai", "fal"])

    def test_auto_without_spend_prefers_agy_subscription(self):
        avail = lambda p: True  # noqa: E731
        self.assertEqual(g.choose_routes("auto", [], False, avail), ["agy", "nvidia", "hf"])

    def test_auto_gemini_key_beats_agy_only_with_spend(self):
        avail = lambda p: p in ("gemini", "agy", "hf")  # noqa: E731
        self.assertEqual(g.choose_routes("auto", [], True, avail), ["gemini", "agy", "hf"])
        self.assertEqual(g.choose_routes("auto", [], False, avail), ["agy", "hf"])

    def test_auto_without_nvidia_key_uses_keyless_hf(self):
        avail = lambda p: p == "hf"  # noqa: E731
        self.assertEqual(g.choose_routes("auto", [], False, avail), ["hf"])

    def test_auto_with_refs_only_ref_capable(self):
        avail = lambda p: True  # noqa: E731
        self.assertEqual(g.choose_routes("auto", ["a.png"], True, avail), ["gemini", "agy", "openai", "fal"])
        self.assertEqual(g.choose_routes("auto", ["a.png"], False, avail), ["agy"])
        no_agy = lambda p: p != "agy"  # noqa: E731
        self.assertEqual(g.choose_routes("auto", ["a.png"], False, no_agy), [])

    def test_explicit_provider_is_respected(self):
        self.assertEqual(g.choose_routes("openai", [], False, lambda p: False), ["openai"])

    def test_available_reads_env_names_only(self):
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "x"}, clear=False):
            os.environ.pop("GEMINI_API_KEY", None)
            self.assertTrue(g.available("gemini"))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(g.available("nvidia"))
            self.assertTrue(g.available("hf"))  # keyless route

    def test_agy_available_via_path_or_env(self):
        with mock.patch.object(g.shutil, "which", lambda c: "/x/agy" if c == "agy" else None):
            self.assertTrue(g.available("agy"))
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(g.shutil, "which", lambda c: None):
            self.assertFalse(g.available("agy"))


class RequestBuildTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ref = os.path.join(self.tmp, "style.png")
        open(self.ref, "wb").write(PNG)

    def test_nvidia_klein_respects_pixel_cap_and_enum(self):
        r = g.build_request("nvidia", "flux.2-klein-4b", "p", [], None, "16:9", 1, None, None, None, key="K")
        w, h = r["json"]["width"], r["json"]["height"]
        self.assertLessEqual(w * h, 1062400)
        self.assertIn(w, g.NVIDIA_DIMS)
        self.assertIn(h, g.NVIDIA_DIMS)
        self.assertGreater(w, h)
        self.assertEqual(r["json"]["steps"], 4)
        self.assertTrue(r["url"].endswith("/black-forest-labs/flux.2-klein-4b"))
        self.assertEqual(r["headers"]["Authorization"], "Bearer K")

    def test_nvidia_flux3_square_default(self):
        r = g.build_request("nvidia", "flux.3-image-klein", "p", [], None, None, 2, 5, None, None)
        self.assertEqual((r["json"]["width"], r["json"]["height"]), (1344, 1344))
        self.assertEqual(r["calls"], 2)
        self.assertEqual(r["json"]["seed"], 5)

    def test_nvidia_klein_never_sends_seed(self):
        for seed in (None, 0, 7):
            r = g.build_request("nvidia", "flux.2-klein-4b", "p", [], None, "1:1", 1, seed, None, None)
            self.assertNotIn("seed", r["json"])

    def test_gemini_inline_refs_and_image_config(self):
        r = g.build_request("gemini", "gemini-nano-banana-3", "p", [self.ref], None, "4:5", 1, None, "2K", None)
        parts = r["json"]["contents"][0]["parts"]
        self.assertEqual(parts[0], {"text": "p"})
        self.assertEqual(parts[1]["inlineData"]["mimeType"], "image/png")
        self.assertEqual(base64.b64decode(parts[1]["inlineData"]["data"]), PNG)
        ic = r["json"]["generationConfig"]["imageConfig"]
        self.assertEqual(ic, {"aspectRatio": "4:5", "imageSize": "2K"})
        self.assertIn("gemini-nano-banana-3:generateContent", r["url"])
        self.assertIn("x-goog-api-key", r["headers"])

    def test_gemini_snaps_odd_aspect(self):
        self.assertEqual(g.gemini_aspect("7:5", None), "4:3")

    def test_openai_generation_vs_edit(self):
        r = g.build_request("openai", "gpt-image-2.6-flare", "p", [], None, "9:16", 3, None, None, "high")
        self.assertTrue(r["url"].endswith("/images/generations"))
        self.assertEqual(r["json"]["size"], "1024x1536")
        self.assertEqual(r["json"]["n"], 3)
        r = g.build_request("openai", "gpt-image-2.6-flare", "p", [self.ref], (1000, 1250), None, 1, None, None, None)
        self.assertTrue(r["url"].endswith("/images/edits"))
        self.assertEqual(r["files"], [("image[]", self.ref)])
        self.assertEqual(r["multipart"]["size"], "992x1248")  # snapped to multiples of 16

    def test_multipart_body(self):
        body, ctype = g.multipart({"model": "m"}, [("image[]", self.ref)])
        self.assertIn(b'name="model"', body)
        self.assertIn(b'name="image[]"; filename="style.png"', body)
        self.assertTrue(ctype.startswith("multipart/form-data; boundary="))

    def test_fal_flux_size_and_edit_data_uris(self):
        r = g.build_request("fal", "fal-ai/flux/dev", "p", [], None, "3:2", 2, None, None, None, key="F")
        self.assertEqual(r["url"], "https://fal.run/fal-ai/flux/dev")
        self.assertEqual(r["headers"]["Authorization"], "Key F")
        self.assertEqual(r["json"]["image_size"]["width"], 1024)
        r = g.build_request("fal", "fal-ai/nano-banana-pro/edit", "p", [self.ref], None, "1:1", 1, None, None, None)
        self.assertTrue(r["json"]["image_urls"][0].startswith("data:image/png;base64,"))
        self.assertEqual(r["json"]["aspect_ratio"], "1:1")

    def test_hf_space_host_and_args(self):
        r = g.build_request("hf", "black-forest-labs/FLUX.1-schnell", "p", [], None, "4:5", 1, 7, None, None,
                            key="<none>")
        self.assertEqual(r["base"], "https://black-forest-labs-flux-1-schnell.hf.space")
        self.assertEqual(r["json"]["data"][0], "p")
        self.assertEqual(r["json"]["data"][1], 7)
        self.assertFalse(r["json"]["data"][2])  # fixed seed => no randomize
        self.assertNotIn("Authorization", r["headers"])

    def test_cost_estimates(self):
        req = g.build_request("fal", "fal-ai/flux/dev", "p", [], (1536, 1024), None, 2, None, None, None)
        usd, txt = g.estimate_cost("fal", "fal-ai/flux/dev", req, 2, None)
        self.assertAlmostEqual(usd, 0.025 * 2 * 2)  # 1.57 MP rounds up to 2
        usd, _ = g.estimate_cost("gemini", "gemini-3-pro-image", {}, 3, "4K")
        self.assertAlmostEqual(usd, 0.72)
        self.assertEqual(g.estimate_cost("nvidia", "flux.1-dev", {}, 1, None)[0], 0.0)

    def test_redact_truncates_base64(self):
        r = g.redact({"data": "A" * 5000, "prompt": "short prompt"})
        self.assertLess(len(r["data"]), 80)
        self.assertEqual(r["prompt"], "short prompt")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_dry_run_redacts_key(self):
        with mock.patch.dict(os.environ, {"NVIDIA_API_KEY": "nvapi-SECRET123"}):
            code, out, _ = quiet(g.main, ["--provider", "nvidia", "--prompt", "p", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertNotIn("SECRET123", out)
        self.assertIn("<redacted>", out)

    def test_paid_needs_yes_spend(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-SECRET"}):
            with mock.patch.object(g, "run_provider") as rp:
                code, out, err = quiet(g.main, ["--provider", "openai", "--prompt", "p", "--out", self.tmp])
        self.assertEqual(code, 3)
        rp.assert_not_called()
        self.assertNotIn("sk-SECRET", out + err)

    def test_refs_without_paid_route_exits_2(self):
        ref = os.path.join(self.tmp, "r.png")
        open(ref, "wb").write(PNG)
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(g, "agy_bin", lambda: None):
            code, _, err = quiet(g.main, ["--prompt", "p", "--ref", ref])
        self.assertEqual(code, 2)
        self.assertIn("reference", err)

    def test_generate_writes_provenance(self):
        out = os.path.join(self.tmp, "make")
        with mock.patch.object(g, "available", lambda p: p == "hf"), \
                mock.patch.object(g, "run_provider", return_value=[(PNG, {"seed": 3}), (PNG + b"1", {"seed": 4})]):
            code, stdout, _ = quiet(g.main, ["--prompt", "lamp study", "-n", "2", "--out", out, "--name", "lamp"])
        self.assertEqual(code, 0)
        items = json.load(open(os.path.join(out, "provenance.json")))
        self.assertEqual(len(items), 2)
        for it in items:
            self.assertEqual(it["provider"], "hf")
            self.assertEqual(it["sha256"], prov.sha256_file(os.path.join(out, it["file"])))
            self.assertEqual(it["prompt"], "lamp study")
        self.assertEqual(prov.verify(out)[1], True)

    def test_synthetic_ref_appends_refs_json(self):
        refs = os.path.join(self.tmp, "job", "refs")
        os.makedirs(refs)
        json.dump([{"file": "01.jpg", "kind": "real", "source": "openverse:flickr"}], open(os.path.join(refs, "refs.json"), "w"))
        with mock.patch.object(g, "available", lambda p: p == "hf"), \
                mock.patch.object(g, "run_provider", return_value=[(PNG, {"seed": 1})]):
            code, _, _ = quiet(g.main, ["--prompt", "colour script", "--synthetic-ref", refs])
        self.assertEqual(code, 0)
        items = json.load(open(os.path.join(refs, "refs.json")))
        self.assertEqual(len(items), 2)
        s = items[1]
        self.assertEqual(s["kind"], "synthetic")
        self.assertEqual(s["group"], "Synthetic")
        self.assertEqual(s["source"], "synthetic:hf")
        self.assertEqual(s["lesson"], "")
        self.assertEqual(s["prompt"], "colour script")
        self.assertTrue(s["file"].startswith("synthetic/"))
        self.assertTrue(os.path.exists(os.path.join(refs, s["file"])))
        self.assertTrue(os.path.exists(os.path.join(refs, "synthetic", "provenance.json")))

    def test_quota_error_switches_route(self):
        calls = []

        def fake(provider, model, req, timeout):
            calls.append(provider)
            if provider == "nvidia":
                raise g.QuotaError("HTTP 429")
            return [(PNG, {})]
        with mock.patch.dict(os.environ, {"NVIDIA_API_KEY": "k"}), \
                mock.patch.object(g, "available", lambda p: p in ("nvidia", "hf")), \
                mock.patch.object(g, "run_provider", side_effect=fake):
            code, _, err = quiet(g.main, ["--prompt", "p", "--out", os.path.join(self.tmp, "o")])
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["nvidia", "hf"])  # nvidia's default is klein (flux.1-dev is dead), then next route
        self.assertIn("switching route", err)


class DeadModelTest(unittest.TestCase):
    """NVIDIA retired flux.1-dev and flux.1-schnell on 2026-12-06 (HTTP 410)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_dead_models_marked_and_not_defaults(self):
        for m in ("flux.1-dev", "flux.1-schnell"):
            self.assertIn(("nvidia", m), g.DEAD_MODELS)
            self.assertIn("410", g.DEAD_MODELS[("nvidia", m)])
            self.assertNotIn(m, g.PROVIDERS["nvidia"]["models"])
        self.assertNotIn(("nvidia", g.PROVIDERS["nvidia"]["default"]), g.DEAD_MODELS)
        self.assertEqual(g.PROVIDERS["nvidia"]["default"], "flux.2-klein-4b")

    def test_explicit_dead_model_refuses_without_sending(self):
        with mock.patch.dict(os.environ, {"NVIDIA_API_KEY": "k"}), \
                mock.patch.object(g, "run_provider") as rp:
            code, _, err = quiet(g.main, ["--provider", "nvidia", "--model", "flux.1-dev", "--prompt", "p",
                                          "--out", self.tmp])
        self.assertEqual(code, 2)
        rp.assert_not_called()
        self.assertIn("end of life", err)
        self.assertIn("flux.2-klein-4b", err)

    def test_auto_skips_dead_model_route_with_message(self):
        calls = []
        with mock.patch.dict(os.environ, {"NVIDIA_API_KEY": "k"}), \
                mock.patch.object(g, "available", lambda p: p in ("nvidia", "hf")), \
                mock.patch.object(g, "run_provider", side_effect=lambda p, *a: calls.append(p) or [(PNG, {})]):
            code, _, err = quiet(g.main, ["--model", "flux.1-schnell", "--prompt", "p",
                                          "--out", os.path.join(self.tmp, "o")])
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["hf"])
        self.assertIn("skipping nvidia/flux.1-schnell", err)

    def test_http_410_is_a_dead_route_and_auto_moves_on(self):
        import urllib.error
        e = urllib.error.HTTPError("u", 410, "Gone", {}, io.BytesIO(b'{"detail":"model reached end of life"}'))
        with mock.patch.object(g.urllib.request, "urlopen", side_effect=e):
            with self.assertRaises(g.DeadRouteError):
                g.http("https://x", {"a": 1})
        calls = []

        def fake(provider, model, req, timeout):
            calls.append(provider)
            if provider == "nvidia":
                raise g.DeadRouteError("HTTP 410 gone")
            return [(PNG, {})]
        with mock.patch.dict(os.environ, {"NVIDIA_API_KEY": "k"}), \
                mock.patch.object(g, "available", lambda p: p in ("nvidia", "hf")), \
                mock.patch.object(g, "run_provider", side_effect=fake):
            code, _, err = quiet(g.main, ["--prompt", "p", "--out", os.path.join(self.tmp, "o2")])
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["nvidia", "hf"])
        self.assertIn("retired", err)


class AgyTest(unittest.TestCase):
    """The subscription CLI route, fully offline: a fake `agy` script stands in for the real one."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ref = os.path.join(self.tmp, "style.JPG")
        open(self.ref, "wb").write(b"\xff\xd8\xff" + b"0" * 32)

    def fake_agy(self, body):
        path = os.path.join(self.tmp, "agy")
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)
        return path

    def test_request_copies_refs_and_names_them_in_order(self):
        with mock.patch.object(g, "agy_bin", lambda: "/x/agy"):
            r = g.build_request("agy", "Gemini 4 Neon (High)", "a lime", [self.ref], None, "7:5", 2, 9, None, None)
        self.assertEqual(r["refs"], [(self.ref, "ref_01.jpg")])
        text = r["cmd"][r["cmd"].index("-p") + 1]
        self.assertIn("ref_01.jpg", text)
        self.assertIn("aspect ratio 4:3", text)  # snapped to the tool's enum
        self.assertEqual(g.agy_aspect("4:5", None), "3:4")  # 4:5 is not in agy's generate_image enum
        self.assertEqual(g.agy_aspect(None, (1920, 1080)), "16:9")
        self.assertIsNone(g.agy_aspect(None, None))
        self.assertIn("exactly 2 images", text)
        self.assertIn("a lime", text)
        self.assertIn("do not convert", text)
        self.assertIn("launch a browser", text)
        self.assertEqual(r["cmd"][r["cmd"].index("--model") + 1], "Gemini 4 Neon (High)")
        self.assertIn("--dangerously-skip-permissions", r["cmd"])
        self.assertEqual(g.estimate_cost("agy", "m", r, 2, None)[0], 0.0)

    def test_no_pinned_driver_model(self):
        self.assertIsNone(g.PROVIDERS["agy"]["default"])
        with mock.patch.object(g, "agy_bin", lambda: "/x/agy"):
            r = g.build_request("agy", None, "a lime", [], None, None, 1, None, None, None)
        self.assertNotIn("--model", r["cmd"])
        self.assertEqual(g.agy_driver(r["cmd"]), "agy default")

    def test_flash_image_price_is_60_per_million(self):
        # ai.google.dev/gemini-api/docs/pricing (checked 2026-12-11): $60/1M image tokens = $0.067 per 1K image
        self.assertEqual(g.GEMINI_COST["gemini-3.1-flash-image"]["1K"], 0.067)
        self.assertEqual(g.GEMINI_COST["gemini-3.1-flash-image"]["4K"], 0.151)
        self.assertEqual(g.GEMINI_COST["gemini-nano-banana-3"]["1K"], 0.0336)

    def test_parse_takes_last_json_line(self):
        out = 'noise\n{"status":"SUCCESS","conversation_id":"c1","response":"image_01.png"}\n'
        self.assertEqual(g.agy_parse(out)["conversation_id"], "c1")
        self.assertEqual(g.agy_parse("no json"), {})

    def test_run_collects_workdir_copy_and_writes_provenance(self):
        exe = self.fake_agy('test -f ref_01.jpg || exit 9\nprintf "\\211PNG\\r\\n\\032\\nDATA" > image_01.png\n'
                            'echo \'{"status":"SUCCESS","conversation_id":"cid-1","response":"image_01.png"}\'')
        refs = os.path.join(self.tmp, "refs")
        with mock.patch.dict(os.environ, {"AGY_BIN": exe, "AGY_BRAIN_DIR": os.path.join(self.tmp, "brain")}):
            code, out, err = quiet(g.main, ["--provider", "agy", "--prompt", "lime study", "--ref", self.ref,
                                            "--synthetic-ref", refs, "--name", "lime"])
        self.assertEqual(code, 0, err)
        items = json.load(open(os.path.join(refs, "synthetic", "provenance.json")))
        self.assertEqual(len(items), 1)
        it = items[0]
        self.assertEqual(it["provider"], "agy")
        self.assertEqual(it["model"], "gemini-image via agy (unverified id)")
        self.assertEqual(it["agy_driver"], "agy default")  # no --model: agy picks its own default
        self.assertEqual(it["agy_conversation"], "cid-1")
        self.assertEqual(it["refs"], [self.ref])
        self.assertTrue(it["file"].startswith("lime_agy_") and it["file"].endswith(".png"))
        rj = json.load(open(os.path.join(refs, "refs.json")))
        self.assertEqual(rj[0]["source"], "synthetic:agy")
        self.assertEqual(rj[0]["kind"], "synthetic")

    def test_run_falls_back_to_brain_dir(self):
        brain = os.path.join(self.tmp, "brain")
        os.makedirs(os.path.join(brain, "cid-2"))
        exe = self.fake_agy('printf "\\377\\330\\377JPEG" > "%s/cid-2/lime_123.jpg"\n'
                            'echo \'{"status":"SUCCESS","conversation_id":"cid-2","response":"done"}\'' % brain)
        with mock.patch.dict(os.environ, {"AGY_BIN": exe, "AGY_BRAIN_DIR": brain}):
            imgs = g.run_provider("agy", "m", g.build_request("agy", "m", "p", [], None, None, 1, None, None, None),
                                  30)
        self.assertEqual(len(imgs), 1)
        self.assertTrue(imgs[0][0].startswith(b"\xff\xd8\xff"))

    def test_quota_text_raises_quota_error_so_auto_switches(self):
        exe = self.fake_agy('echo \'{"status":"SUCCESS","conversation_id":"cid-3","response":"RESOURCE_EXHAUSTED '
                            '(code 429): You have exhausted your capacity on this model."}\'')
        with mock.patch.dict(os.environ, {"AGY_BIN": exe, "AGY_BRAIN_DIR": os.path.join(self.tmp, "b")}):
            req = g.build_request("agy", "m", "p", [], None, None, 1, None, None, None)
            with self.assertRaises(g.QuotaError):
                g.run_provider("agy", "m", req, 30)
            calls = []
            real = g.run_provider

            def spy(provider, model, rq, timeout):
                calls.append(provider)
                if provider == "agy":
                    return real(provider, model, rq, timeout)
                return [(PNG, {})]
            with mock.patch.object(g, "available", lambda p: p in ("agy", "hf")), \
                    mock.patch.object(g, "run_provider", side_effect=spy):
                code, _, err = quiet(g.main, ["--prompt", "p", "--out", os.path.join(self.tmp, "o")])
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["agy", "hf"])
        self.assertIn("switching route", err)

    def test_no_image_and_no_quota_text_is_gen_error(self):
        exe = self.fake_agy('echo \'{"status":"SUCCESS","conversation_id":"c","response":"I could not do that."}\'')
        with mock.patch.dict(os.environ, {"AGY_BIN": exe, "AGY_BRAIN_DIR": os.path.join(self.tmp, "b")}):
            req = g.build_request("agy", "m", "p", [], None, None, 1, None, None, None)
            with self.assertRaises(g.GenError):
                g.run_provider("agy", "m", req, 30)

    def test_dry_run_prints_command_without_running(self):
        with mock.patch.object(g, "agy_bin", lambda: "/x/agy"), mock.patch.object(g, "run_provider") as rp:
            code, out, _ = quiet(g.main, ["--provider", "agy", "--prompt", "p", "--ref", self.ref, "--dry-run"])
        self.assertEqual(code, 0)
        rp.assert_not_called()
        self.assertIn("ref_01.jpg <- ", out)
        self.assertIn("subscription quota", out)


if __name__ == "__main__":
    unittest.main()
