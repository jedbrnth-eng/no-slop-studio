"""Offline tests for scripts/logo_check.py and scripts/vectorize.py (identity tooling).

Run: uv run --with pytest --with pillow --with numpy pytest tests/
Fixtures are drawn with Pillow, so only the SVG test needs a renderer (skipped when none is installed)."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import logo_check as lc  # noqa: E402
import vectorize as vz  # noqa: E402


def quiet(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        code = fn(*a)
    return code, buf.getvalue()


def bold_mark(path, size=1024):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([100, 100, 620, 620], fill="#1f3a8a")
    d.rectangle([660, 100, 920, 920], fill="#b5302a")
    d.rectangle([100, 680, 620, 920], fill="#1f3a8a")
    im.save(path)
    return path


def hairline_mark(path, size=1024):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for r in range(60, 500, 22):
        d.ellipse([512 - r, 512 - r, 512 + r, 512 + r], outline="#222222", width=3)
    im.save(path)
    return path


def levels(res):
    return {v["signal"]: v["level"] for v in res["verdicts"]}


class LogoCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def p(self, name):
        return os.path.join(self.tmp, name)

    def test_bold_mark_passes(self):
        logo = lc.Logo(bold_mark(self.p("bold.png")))
        res, _ = lc.analyse(logo)
        s = res["signals"]
        self.assertGreaterEqual(s["legibility_16"], 0.7)
        self.assertTrue(s["min_stroke_32"] == ">6" or s["min_stroke_32"] >= 1.5)
        self.assertEqual(s["colour_count"], 2)
        self.assertTrue(s["has_transparency"])
        self.assertNotEqual(res["result"], "FAIL", res["verdicts"])

    def test_hairlines_fail(self):
        res, _ = lc.analyse(lc.Logo(hairline_mark(self.p("thin.png"))))
        lv = levels(res)
        self.assertEqual(lv.get("legibility_16"), "FAIL")
        self.assertIn(lv.get("min_stroke_32"), ("WARN", "FAIL"))
        self.assertLess(res["signals"]["min_stroke_32"], 1.5)
        self.assertEqual(res["result"], "FAIL")

    def test_colour_only_separation_flagged(self):
        im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cols = ["#c0392b", "#2e7d32", "#1565c0", "#8e6c00"]  # similar lightness, separated by hue only
        for i, c in enumerate(cols):
            x, y = (i % 2) * 400 + 112, (i // 2) * 400 + 112
            d.rectangle([x, y, x + 400, y + 400], fill=c)
        im.save(self.p("quad.png"))
        res, _ = lc.analyse(lc.Logo(self.p("quad.png")))
        self.assertGreater(res["signals"]["one_colour_loss_solid"], 0.25)
        self.assertIn(levels(res).get("one_colour"), ("WARN", "FAIL"))

    def test_opaque_png_and_matte(self):
        im = Image.new("RGB", (800, 800), "white")
        ImageDraw.Draw(im).ellipse([150, 150, 650, 650], fill="#222222")
        im.save(self.p("opaque.png"))
        res, _ = lc.analyse(lc.Logo(self.p("opaque.png")))
        self.assertFalse(res["signals"]["has_transparency"])
        self.assertEqual(levels(res).get("alpha"), "WARN")
        # white-matte fringe: anti-aliased edge pixels carry white instead of the ink colour
        big = Image.new("L", (800, 800), 0)
        ImageDraw.Draw(big).ellipse([150, 150, 650, 650], fill=255)
        from PIL import ImageFilter
        a = big.filter(ImageFilter.GaussianBlur(3))
        arr = np.zeros((800, 800, 4), np.uint8)
        av = np.asarray(a)
        arr[..., :3] = np.where((av > 0) & (av < 250), 255, 34)[..., None]
        arr[..., 3] = av
        Image.fromarray(arr, "RGBA").save(self.p("matte.png"))
        res, _ = lc.analyse(lc.Logo(self.p("matte.png")))
        self.assertGreater(res["signals"]["edge_matte_offset"], 0.18)
        self.assertEqual(levels(res).get("alpha"), "WARN")

    def test_wide_lockup(self):
        im = Image.new("RGBA", (1240, 240), (0, 0, 0, 0))
        ImageDraw.Draw(im).rectangle([20, 20, 1219, 219], fill="#111111")
        im.save(self.p("wide.png"))
        res, _ = lc.analyse(lc.Logo(self.p("wide.png")))
        self.assertEqual(levels(res).get("aspect"), "WARN")
        self.assertEqual(levels(res).get("ink_height_16"), "FAIL")
        res, _ = lc.analyse(lc.Logo(self.p("wide.png")), lockup=True)
        self.assertEqual(levels(res).get("ink_height_16"), "WARN")
        self.assertNotIn("aspect", levels(res))

    def test_pill_has_no_gap_false_positive(self):
        """The open corners beside a pill are outside space, not a hairline gap between ink and the frame."""
        im = Image.new("RGBA", (800, 400), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([0, 0, 799, 399], 200, fill="#111111")
        im.save(self.p("pill.png"))
        res, _ = lc.analyse(lc.Logo(self.p("pill.png")))
        self.assertEqual(res["signals"]["min_gap_32"], ">3")
        self.assertNotIn("min_gap_32", levels(res))
        im = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([0, 0, 799, 799], fill="#111111")
        im.save(self.p("disc.png"))
        res, _ = lc.analyse(lc.Logo(self.p("disc.png")))
        self.assertNotIn("min_gap_32", levels(res))

    def test_pill_svg_if_renderer(self):
        svg = self.p("pill.svg")
        open(svg, "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100" width="200" height="100">'
                             '<rect width="200" height="100" rx="50" fill="#111"/></svg>')
        try:
            logo = lc.Logo(svg)
        except RuntimeError as e:
            self.skipTest(f"no SVG renderer here: {str(e).splitlines()[0]}")
        try:
            res, _ = lc.analyse(logo)
            self.assertNotIn("min_gap_32", levels(res))
        finally:
            logo.close()

    def test_real_narrow_gap_still_warns(self):
        # two solid blocks with a slit ~0.4 px wide at 32 px (1024 px master -> 32 px: 1 px = 32 master px)
        im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 505, 1023], fill="#111111")
        d.rectangle([518, 0, 1023, 1023], fill="#111111")
        im.save(self.p("slit.png"))
        res, _ = lc.analyse(lc.Logo(self.p("slit.png")))
        self.assertEqual(levels(res).get("min_gap_32"), "WARN", res["signals"].get("min_gap_32"))

    def test_cli_writes_sheet_and_exit_codes(self):
        out = self.p("qa")
        tok = self.p("tokens.json")
        json.dump({"bg": "#f1eadb", "surface": "#ffffff", "ink": "#1c1b19"}, open(tok, "w"))
        code, txt = quiet(lc.main, [bold_mark(self.p("b.png")), "--out", out, "--tokens", tok])
        self.assertEqual(code, 0, txt)
        rep = json.load(open(os.path.join(out, "report.json")))
        self.assertEqual({r["token"] for r in rep["signals"]["token_contrast"]}, {"bg", "surface"})
        sheet = Image.open(os.path.join(out, "sheet.png"))
        self.assertEqual(sheet.size[0], 1600)
        self.assertGreater(sheet.size[1], 1000)
        code, _ = quiet(lc.main, [hairline_mark(self.p("t.png")), "--out", self.p("qa2")])
        self.assertEqual(code, 1)

    def test_svg_render_if_available(self):
        svg = self.p("m.svg")
        open(svg, "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">'
                             '<rect x="0" y="0" width="100" height="50" fill="#1f3a8a"/></svg>')
        self.assertEqual(lc.svg_size(svg), (100.0, 50.0))
        try:
            logo = lc.Logo(svg)
        except RuntimeError as e:
            self.skipTest(f"no SVG renderer here: {str(e).splitlines()[0]}")
        try:
            self.assertAlmostEqual(logo.aspect, 2.0, delta=0.05)
            self.assertEqual(logo.fit(32).size, (32, 16))
        finally:
            logo.close()


class VectorizeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def p(self, name):
        return os.path.join(self.tmp, name)

    def test_contours_square_and_hole(self):
        m = np.zeros((40, 40), bool)
        m[10:30, 10:30] = True
        loops = vz.contours(m.astype(np.float32))
        self.assertEqual(len(loops), 1)
        self.assertAlmostEqual(abs(vz.area(loops[0])), 400, delta=25)
        m[17:23, 17:23] = False
        loops = vz.contours(m.astype(np.float32))
        self.assertEqual(len(loops), 2)
        areas = sorted(vz.area(lp) for lp in loops)
        self.assertTrue(areas[0] < 0 < areas[1])  # outer and hole run in opposite directions

    def test_rdp(self):
        line = [(x, 0.01 * (x % 2)) for x in range(50)]
        self.assertEqual(len(vz.rdp(line, 0.5)), 2)
        square = vz.simplify_loop(vz.contours(np.pad(np.ones((30, 30), np.float32), 5))[0], 0.8)
        self.assertLessEqual(len(square), 8)

    def test_round_trip_one_colour(self):
        src = self.p("draft.png")
        im = Image.new("RGB", (600, 600), "white")
        d = ImageDraw.Draw(im)
        d.ellipse([60, 60, 340, 340], fill="#111111")
        d.ellipse([150, 150, 250, 250], fill="white")  # counter
        d.rectangle([380, 60, 540, 540], fill="#111111")
        d.point([(560, 580), (561, 580)], fill="#111111")  # speck, must be dropped
        im.save(src)
        out = self.p("m.svg")
        r = vz.vectorize(src, out)
        svg = open(out).read()
        self.assertEqual(len(re.findall(r"<path ", svg)), 1)
        self.assertIn('viewBox="0 0 600 600"', svg)
        self.assertGreaterEqual(r["fidelity"][0], 0.97)
        self.assertEqual(svg.count("M"), 3)  # circle, its counter, bar; no speck
        self.assertLess(r["layers"][0][1], 200)

    def test_two_colours_and_smooth(self):
        src = self.p("two.png")
        im = Image.new("RGB", (500, 500), "#f4f1ea")
        d = ImageDraw.Draw(im)
        d.ellipse([40, 40, 300, 300], fill="#1f3a8a")
        d.rectangle([260, 200, 460, 460], fill="#b5302a")
        im.save(src)
        out = self.p("two.svg")
        r = vz.vectorize(src, out, colors=2, smooth=True)
        hexes = [h for h, _, _ in r["layers"]]
        self.assertEqual(len(hexes), 2)
        from colorlib import de
        self.assertTrue(any(de(h, "#1f3a8a") < 5 for h in hexes))
        self.assertTrue(any(de(h, "#b5302a") < 5 for h in hexes))
        svg = open(out).read()
        self.assertIn(" C", svg)
        self.assertTrue(all(f > 0.97 for f in r["fidelity"]))

    def test_cli_and_potrace_flag(self):
        src = self.p("c.png")
        Image.new("RGB", (100, 100), "white").save(src)
        im = Image.open(src)
        ImageDraw.Draw(im).rectangle([20, 20, 80, 80], fill="black")
        im.save(src)
        code, out = quiet(vz.main, [src, "--out", self.p("c.svg"), "--engine", "builtin"])
        self.assertEqual(code, 0)
        self.assertIn("total nodes", out)
        if not vz.shutil.which("potrace"):
            with self.assertRaises(SystemExit):
                vz.vectorize(src, self.p("x.svg"), engine="potrace")


if __name__ == "__main__":
    unittest.main()
