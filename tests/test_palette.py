"""Offline tests for scripts/palette.py. Run: uv run --with pytest --with pillow --with numpy pytest tests/"""
import contextlib
import io
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import palette as pl  # noqa: E402


def quiet(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn(*a)
    return code, buf.getvalue()


class OklabTest(unittest.TestCase):
    def test_reference_values(self):
        # Ottosson's published reference: sRGB red -> OKLab (0.627955, 0.224863, 0.125846)
        L, a, b = pl.srgb_to_oklab((255, 0, 0))
        self.assertAlmostEqual(L, 0.627955, places=4)
        self.assertAlmostEqual(a, 0.224863, places=4)
        self.assertAlmostEqual(b, 0.125846, places=4)
        L, a, b = pl.srgb_to_oklab((255, 255, 255))
        self.assertAlmostEqual(L, 1.0, places=4)
        self.assertAlmostEqual(a, 0.0, places=4)
        self.assertAlmostEqual(b, 0.0, places=4)

    def test_round_trip(self):
        rng = random.Random(4)
        for _ in range(200):
            hx = "#%02x%02x%02x" % (rng.randrange(256), rng.randrange(256), rng.randrange(256))
            self.assertEqual(pl.oklch_to_hex(pl.hex_to_oklch(hx)), hx)

    def test_gamut_clip_keeps_l_and_h(self):
        lch = (0.7, 0.4, 150.0)
        self.assertFalse(pl.in_gamut(lch))
        L, C, H = pl.clip_chroma(lch)
        self.assertTrue(pl.in_gamut((L, C, H)))
        self.assertEqual((L, H), (0.7, 150.0))
        self.assertLess(C, 0.4)
        self.assertGreater(C, 0.1)


class ApcaTest(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(pl.apca_lc("#000000", "#ffffff"), 106.04, delta=0.05)
        self.assertAlmostEqual(pl.apca_lc("#ffffff", "#000000"), -107.88, delta=0.05)
        self.assertAlmostEqual(pl.apca_lc("#888888", "#ffffff"), 63.06, delta=0.05)
        self.assertEqual(pl.apca_lc("#777777", "#777777"), 0.0)


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.pal = pl.build(["#b5302a", "#1f3a8a"])

    def test_ramps_even_and_ordered(self):
        for name, ramp in self.pal["ramps"].items():
            self.assertEqual(list(ramp), pl.STEPS)
            Ls = [pl.hex_to_oklch(ramp[s])[0] for s in pl.STEPS]
            self.assertEqual(Ls, sorted(Ls, reverse=True), name)
        for hx in self.pal["ramps"]["neutral"].values():
            self.assertLessEqual(pl.hex_to_oklch(hx)[1], 0.022)

    def test_seed_is_pinned(self):
        self.assertIn("#b5302a", self.pal["ramps"]["accent"].values())
        self.assertEqual(self.pal["ramps"]["accent"][self.pal["pins"]["accent"]], "#b5302a")

    def test_every_pair_passes(self):
        rows = pl.contrast_table(self.pal)
        self.assertTrue(rows)
        self.assertEqual([r for r in rows if not r["pass"]], [])
        for m in ("light", "dark"):
            for k in ("bg", "surface", "text", "text-muted", "accent", "accent-fill", "on-accent", "error", "success"):
                self.assertIn(k, self.pal[m])

    def test_dark_is_not_an_inversion(self):
        self.assertLess(pl.hex_to_oklch(self.pal["dark"]["bg"])[0], 0.3)
        self.assertGreater(pl.hex_to_oklch(self.pal["dark"]["bg"])[0], 0.1)  # tinted near-black, not #000

    def test_red_accent_moves_error(self):
        self.assertTrue(any("error" in n for n in self.pal["notes"]))

    def test_violet_band(self):
        self.assertTrue(pl.is_violet("#6366f1"))   # Tailwind indigo-500
        self.assertTrue(pl.is_violet("#8b5cf6"))   # Tailwind violet-500
        self.assertFalse(pl.is_violet("#1f3a8a"))  # deep cobalt, chroma < 0.15
        self.assertFalse(pl.is_violet("#b5302a"))


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_outputs(self):
        code, out = quiet(pl.main, ["--seed", "#b5302a", "--seed", "#1f3a8a", "--out", self.tmp])
        self.assertEqual(code, 0, out)
        for f in ("tokens.json", "tokens.css", "swatches.png", "report.txt"):
            self.assertTrue(os.path.getsize(os.path.join(self.tmp, f)) > 100, f)
        data = json.load(open(os.path.join(self.tmp, "tokens.json")))
        self.assertIn("oklch", data["ramps"]["neutral"]["500"])
        css = open(os.path.join(self.tmp, "tokens.css")).read()
        for needle in (":root {", "--neutral-50:", "prefers-color-scheme: dark", '[data-theme="dark"]', "oklch("):
            self.assertIn(needle, css)

    def test_violet_fails_unless_allowed(self):
        code, out = quiet(pl.main, ["--seed", "#7c3aed", "--out", self.tmp])
        self.assertEqual(code, 1)
        self.assertIn("violet", out)
        code, _ = quiet(pl.main, ["--seed", "#7c3aed", "--allow-violet", "--out", self.tmp])
        self.assertEqual(code, 0)

    def test_seeds_from_image(self):
        from PIL import Image
        im = Image.new("RGB", (200, 100), "#c0392b")
        im.paste(Image.new("RGB", (100, 100), "#1f6f8b"), (100, 0))
        p = os.path.join(self.tmp, "ref.png")
        im.save(p)
        seeds = pl.seeds_from_image(p, 2)
        hues = sorted(round(pl.hex_to_oklch(s)[2]) for s in seeds)
        self.assertEqual(len(seeds), 2)
        self.assertLess(abs(hues[0] - pl.hex_to_oklch("#c0392b")[2]), 8)
        self.assertLess(abs(hues[1] - pl.hex_to_oklch("#1f6f8b")[2]), 8)


if __name__ == "__main__":
    unittest.main()
