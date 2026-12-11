"""Offline tests for scripts/slop_score.py: kNN maths, AUC, calibration, bank layout, scoring and the sheet.
No model download and no network: embeddings are tiny fakes (numpy vectors or the pixel-statistics FakeEmbedder).
Run: uv run --with pytest --with pillow --with numpy pytest tests/test_slop_score.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import slop_score as ss  # noqa: E402


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(*a, **k)
    return code, out.getvalue(), err.getvalue()


def clusters(n=30, d=8, sep=3.0, seed=0):
    """Two separable clouds: slop around +e0, pro around -e0. Returns emb, labels, groups, disciplines."""
    rng = np.random.default_rng(seed)
    slop = rng.normal(0, 1, (n, d)) + sep * np.eye(d)[0]
    pro = rng.normal(0, 1, (n, d)) - sep * np.eye(d)[0]
    emb = ss.normalise(np.vstack([slop, pro]))
    labels = [1] * n + [0] * n
    groups = [f"s{i // 2}" for i in range(n)] + [f"p{i}" for i in range(n)]  # slop: 2 variants per prompt
    discs = (["logo", "poster"] * n)[:2 * n]
    return emb, labels, groups, discs


class MathTest(unittest.TestCase):
    def test_auc_perfect_inverse_and_ties(self):
        self.assertEqual(ss.auc([0.9, 0.8, 0.1, 0.2], [1, 1, 0, 0]), 1.0)
        self.assertEqual(ss.auc([0.1, 0.2, 0.9, 0.8], [1, 1, 0, 0]), 0.0)
        self.assertEqual(ss.auc([0.5, 0.5, 0.5, 0.5], [1, 0, 1, 0]), 0.5)
        self.assertTrue(np.isnan(ss.auc([0.1, 0.2], [1, 1])))

    def test_topk_mean(self):
        sims = np.array([[0.1, 0.9, 0.5, 0.7]])
        self.assertAlmostEqual(float(ss.topk_mean(sims, 2)[0]), 0.8, places=6)
        self.assertAlmostEqual(float(ss.topk_mean(sims, 10)[0]), 0.55, places=6)  # k clipped to row length

    def test_knn_features_sign_and_vote(self):
        emb, labels, _, _ = clusters()
        lab = np.asarray(labels)
        q = ss.normalise(np.array([[3.0] + [0] * 7, [-3.0] + [0] * 7]))
        f = ss.knn_features(q, emb[lab == 1], emb[lab == 0], k=5)
        self.assertGreater(f["margin"][0], 0)
        self.assertLess(f["margin"][1], 0)
        self.assertEqual(f["vote"][0], 1.0)
        self.assertEqual(f["vote"][1], 0.0)

    def test_logistic_is_monotone_and_centred(self):
        x = [-1.0, -0.8, -0.5, -0.2, 0.2, 0.5, 0.8, 1.0]
        y = [0, 0, 0, 0, 1, 1, 1, 1]
        a, b, mu, sd = ss.fit_logistic(x, y)
        cal = {"a": a, "b": b, "mu": mu, "sd": sd}
        self.assertGreater(a, 0)
        self.assertLess(ss.apply_logistic(cal, -1.0), 0.2)
        self.assertGreater(ss.apply_logistic(cal, 1.0), 0.8)
        self.assertAlmostEqual(ss.apply_logistic(cal, 0.0), 0.5, delta=0.1)

    def test_balanced_logistic_ignores_bank_size(self):
        # 10 slop vs 90 pro, perfectly separated at 0: balanced fit puts p=0.5 near the boundary, not at the prior
        x = [0.1 + i / 100 for i in range(10)] + [-0.1 - i / 100 for i in range(90)]
        y = [1] * 10 + [0] * 90
        a, b, mu, sd = ss.fit_logistic(x, y)
        cal = {"a": a, "b": b, "mu": mu, "sd": sd}
        self.assertGreater(ss.apply_logistic(cal, 0.1), 0.5)
        self.assertLess(ss.apply_logistic(cal, -0.1), 0.5)

    def test_linear_probe_separates_clusters(self):
        emb, labels, _, _ = clusters()
        w = ss.fit_probe(emb, labels)
        p = ss.probe_prob(w, emb)
        self.assertGreater(ss.auc(list(p), labels), 0.95)

    def test_best_threshold_youden(self):
        thr, tpr, fpr = ss.best_threshold([0.1, 0.2, 0.7, 0.9], [0, 0, 1, 1])
        self.assertEqual((tpr, fpr), (1.0, 0.0))
        self.assertTrue(0.2 < thr <= 0.7)

    def test_density_percentile(self):
        self.assertEqual(ss.density_pct(0.5, [0.1, 0.4, 0.6, 0.9]), 0.5)
        self.assertEqual(ss.density_pct(1.0, [0.1, 0.4]), 1.0)

    def test_aspect_dims_multiples_of_64(self):
        self.assertEqual(ss.aspect_dims("1:1"), (1024, 1024))
        w, h = ss.aspect_dims("3:1")
        self.assertEqual((w % 64, h % 64), (0, 0))
        self.assertGreater(w / h, 2.5)
        w, h = ss.aspect_dims("3:4")
        self.assertEqual(h, 1024)
        self.assertLess(w, h)


class CalibrationTest(unittest.TestCase):
    def test_group_split_keeps_siblings_together_and_stratifies(self):
        _, labels, groups, _ = clusters()
        test = ss.group_split(groups, labels, 0.25, seed=1)
        by_group = {}
        for g, t in zip(groups, test):
            by_group.setdefault(g, set()).add(t)
        self.assertTrue(all(len(v) == 1 for v in by_group.values()))
        self.assertTrue(any(t and y == 1 for t, y in zip(test, labels)))
        self.assertTrue(any(t and y == 0 for t, y in zip(test, labels)))

    def test_loo_excludes_own_group(self):
        # two identical slop siblings and nothing else near them: with the sibling hidden, the margin must not be ~1
        emb = ss.normalise(np.array([[1, 0, 0], [1, 0, 0], [0, 1, 0], [0, 1, 0.1], [0, 0, 1], [0.1, 0, 1]], float))
        labels = [1, 1, 1, 1, 0, 0]
        groups = ["a", "a", "b", "b", "c", "d"]
        m, _ = ss.loo_margins(emb, labels, groups, k=1)
        self.assertLess(m[0], 0.5)

    def test_calibrate_separable(self):
        emb, labels, groups, discs = clusters()
        cal = ss.calibrate(emb, labels, groups, discs, k=3)
        self.assertGreater(cal["heldout_auc"], 0.95)
        self.assertGreater(cal["train_loo_auc"], 0.95)
        self.assertIn("logo", cal["per_discipline"])
        self.assertGreater(cal["heldout_at_threshold"]["accuracy"], 0.85)
        self.assertTrue(0 < cal["threshold"] < 1)

    def test_calibrate_random_is_near_chance(self):
        rng = np.random.default_rng(3)
        emb = ss.normalise(rng.normal(0, 1, (80, 16)))
        labels = [1] * 40 + [0] * 40
        groups = [str(i) for i in range(80)]
        cal = ss.calibrate(emb, labels, groups, ["logo"] * 80, k=5)
        self.assertLess(abs(cal["heldout_auc"] - 0.5), 0.3)

    def test_source_holdout_reports_each_generator(self):
        emb, labels, _, _ = clusters(n=20)
        sources = ["zimage"] * 10 + ["klein"] * 10 + ["brandnew"] * 20
        out = ss.source_holdout(emb, labels, sources, k=3)
        self.assertEqual(set(out), {"zimage", "klein"})
        self.assertGreater(out["klein"]["auc"], 0.9)


def make_img(path, colour, size=(96, 96), stripe=None):
    im = Image.new("RGB", size, colour)
    for x in range(size[0] // 3, 2 * size[0] // 3):  # a mark in the middle, so no image is an empty slide
        for y in range(size[1] // 3, 2 * size[1] // 3):
            im.putpixel((x, y), tuple(255 - c for c in colour))
    if stripe:
        for x in range(0, size[0], 8):
            for y in range(size[1]):
                im.putpixel((x, y), stripe)
    im.save(path)


class BankTest(unittest.TestCase):
    """End to end on a temp cache with the pixel-statistics embedder: slop = warm gradients, pro = striped greys."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"NO_SLOP_CACHE": self.tmp.name, "SLOP_SCORE_FAKE_EMBED": "1"})
        self.env.start()
        rng = np.random.default_rng(1)
        for d in ("logo", "banner"):
            sd, pd = ss.raw_dir("slop", d), ss.raw_dir("pro", d)
            os.makedirs(sd)
            os.makedirs(pd)
            ledger, refs = [], []
            for i in range(14):
                c = tuple(int(v) for v in (200 + rng.integers(0, 50), 80 + rng.integers(0, 40), 120 + rng.integers(0, 60)))
                f = f"{d}-p{i // 2:02d}-zimage-{i}.png"
                make_img(os.path.join(sd, f), c, (96, 32) if d == "banner" else (96, 96))
                ledger.append({"file": f, "model": "zimage" if i % 4 < 2 else "klein", "provider": "mflux",
                               "prompt": f"prompt {i // 2}"})
                g = int(rng.integers(20, 90))
                pf = f"{i:02d}_brandnew_x.jpg"
                make_img(os.path.join(pd, pf), (g, g, g), (96, 32) if d == "banner" else (96, 96), stripe=(250, 250, 250))
                refs.append({"file": pf, "url": f"https://example.org/{d}/{i}", "creator": f"Studio {i}",
                             "source": "brandnew:browser", "kind": "look-only"})
            json.dump(ledger, open(os.path.join(sd, "provenance.json"), "w"))
            json.dump(refs, open(os.path.join(pd, "refs.json"), "w"))

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_collect_reads_ledgers_and_refs(self):
        items = ss.collect_items()
        self.assertEqual(len(items), 56)
        pro = [i for i in items if i["bank"] == "pro"][0]
        self.assertEqual(pro["source"], "brandnew")
        self.assertTrue(pro["credit"].startswith("Studio"))
        slop = [i for i in items if i["bank"] == "slop"]
        self.assertEqual({i["source"] for i in slop}, {"zimage", "klein"})
        self.assertTrue(all(i["group"].startswith(("logo:", "banner:")) for i in slop))

    def test_build_status_score_sheet_json(self):
        code, out, err = quiet(ss.main, ["--model", "fake", "bank", "build", "--k", "3"])
        self.assertEqual(code, 0, err)
        self.assertIn("held-out AUC", out)
        bank_dir = ss.built_dir("fake")
        for f in ("emb.npy", "items.json", "calibration.json"):
            self.assertTrue(os.path.exists(os.path.join(bank_dir, f)))
        cal = json.load(open(os.path.join(bank_dir, "calibration.json")))
        self.assertGreater(cal["heldout_auc"], 0.9)
        code, out, _ = quiet(ss.main, ["--model", "fake", "bank", "build", "--k", "3"])  # second build: all cached
        self.assertIn("(56 cached)", out)
        code, out, _ = quiet(ss.main, ["--model", "fake", "bank", "status"])
        self.assertEqual(code, 0)
        self.assertIn("built bank (fake", out)

        q_slop = os.path.join(self.tmp.name, "my-icon.png")
        q_pro = os.path.join(self.tmp.name, "my-logo.png")
        make_img(q_slop, (230, 95, 150))
        make_img(q_pro, (50, 50, 50), stripe=(250, 250, 250))
        sheet = os.path.join(self.tmp.name, "qa", "sheet.jpg")
        js = os.path.join(self.tmp.name, "qa", "slop.json")
        code, out, err = quiet(ss.main, ["--model", "fake", "score", q_slop, q_pro, "--discipline", "logo",
                                         "--sheet", sheet, "--json", js, "--k", "3"])
        self.assertEqual(code, 0, err)
        res = json.load(open(js))["results"]
        self.assertGreater(res[0]["slop_score"], res[1]["slop_score"])
        self.assertEqual(res[0]["verdict"], "generic")
        self.assertEqual(res[1]["verdict"], "distinct")
        self.assertEqual(len(res[0]["nearest_slop"]), 5)
        self.assertEqual(len(res[0]["nearest_pro"]), 5)
        self.assertTrue(all(n["bank"] == "pro" for n in res[0]["nearest_pro"]))
        self.assertTrue(0 <= res[0]["median_ness"] <= 1)
        self.assertGreater(res[0]["probe"], res[1]["probe"])
        self.assertTrue(os.path.exists(sheet))
        self.assertEqual(Image.open(sheet).size[1] > 300, True)
        code, _, _ = quiet(ss.main, ["--model", "fake", "score", q_slop, "--discipline", "logo", "--k", "3",
                                     "--fail-on-generic"])
        self.assertEqual(code, 1)

    def test_score_without_bank_exits_3(self):
        q = os.path.join(self.tmp.name, "x.png")
        make_img(q, (1, 2, 3))
        code, _, err = quiet(ss.main, ["--model", "fake", "score", q])
        self.assertEqual(code, 3)
        self.assertIn("bank build", err)

    def test_build_refuses_thin_banks(self):
        empty = tempfile.TemporaryDirectory()
        with mock.patch.dict(os.environ, {"NO_SLOP_CACHE": empty.name}):
            code, _, err = quiet(ss.main, ["--model", "fake", "bank", "build"])
        empty.cleanup()
        self.assertEqual(code, 3)
        self.assertIn("pull-pro", err)

    def test_add_folder(self):
        src = os.path.join(self.tmp.name, "templates")
        os.makedirs(src)
        make_img(os.path.join(src, "t1.png"), (10, 200, 10))
        code, out, _ = quiet(ss.main, ["bank", "add", src, "--bank", "slop", "--discipline", "poster",
                                       "--source", "canva-templates"])
        self.assertEqual(code, 0)
        items = [i for i in ss.collect_items() if i["discipline"] == "poster"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["source"], "canva-templates")


class PrepTest(unittest.TestCase):
    def test_letterbox_keeps_whole_banner_and_flattens_alpha(self):
        im = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
        for x in range(300):
            im.putpixel((x, 50), (255, 0, 0, 255))
        out = ss.prep_image(im, 60)
        self.assertEqual(out.size, (60, 60))
        self.assertEqual(out.mode, "RGB")
        self.assertEqual(out.getpixel((0, 0)), (255, 255, 255))  # transparent -> white field
        self.assertGreater(out.getpixel((1, 30))[0], 200)  # the red line reaches the left edge: no centre crop

    def test_wide_images_are_tiled_not_letterboxed(self):
        im = Image.new("RGB", (300, 100), (10, 10, 10))
        vs = ss.views(im, 50)
        self.assertEqual(len(vs), 3)
        self.assertTrue(all(v.size == (50, 50) for v in vs))
        self.assertEqual(len(ss.views(Image.new("RGB", (120, 100)), 50)), 1)
        self.assertEqual(len(ss.views(Image.new("RGB", (100, 250)), 50)), 3)

    def test_banner_window_equalises_shapes(self):
        sq = ss.views(Image.new("RGB", (400, 400)), 32, window=2.0)
        wide = ss.views(Image.new("RGB", (1200, 400)), 32, window=2.0)
        self.assertEqual(len(sq), 2)
        self.assertEqual(len(wide), 2)

    def test_ink_share_flags_empty_slides(self):
        empty = Image.new("RGB", (200, 200), (0, 0, 0))
        empty.putpixel((100, 100), (255, 255, 255))
        mark = Image.new("RGB", (200, 200), (0, 0, 0))
        for x in range(60, 140):
            for y in range(60, 140):
                mark.putpixel((x, y), (250, 120, 0))
        self.assertLess(ss.ink_share(empty), ss.MIN_INK)
        self.assertGreater(ss.ink_share(mark), 0.1)

    def test_guess_discipline(self):
        with tempfile.TemporaryDirectory() as t:
            for name, size, want in (("icon-512.png", (64, 64), "logo"), ("banner.png", (300, 100), "banner"),
                                     ("hero.jpg", (300, 100), "banner"), ("hero2.jpg", (80, 120), "poster"),
                                     ("shot.jpg", (160, 100), "ui")):
                p = os.path.join(t, name)
                Image.new("RGB", size).save(p)
                self.assertEqual(ss.guess_discipline(p), want, name)

    def test_recipes_cover_every_discipline(self):
        rec = ss.load_recipes()
        for d in ss.DISCIPLINES:
            self.assertTrue(rec["pro"][d]["queries"])
            self.assertGreaterEqual(len(rec["slop"][d]["prompts"]), 10)
        self.assertTrue(any(r.get("per_prompt", 1) > 0 for r in rec["slop"]["routes"]))


if __name__ == "__main__":
    unittest.main()
