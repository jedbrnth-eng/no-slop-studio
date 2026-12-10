"""Offline tests for scripts/provenance.py. Run: uv run --with pytest pytest tests/ (or python -m unittest)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import provenance as prov  # noqa: E402


def write(path, data=b"\x89PNG\r\n\x1a\nfake"):
    with open(path, "wb") as fh:
        fh.write(data)
    return path


class ProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.img = write(os.path.join(self.tmp, "hero_01.png"))

    def run_cli(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = prov.main(list(argv))
        return code, buf.getvalue()

    def test_add_writes_list_with_required_keys(self):
        code, _ = self.run_cli("add", self.img, "--model", "flux.1-dev", "--provider", "nvidia",
                               "--prompt", "a lamp", "--ref", "refs/01.jpg")
        self.assertEqual(code, 0)
        items = json.load(open(os.path.join(self.tmp, "provenance.json")))
        self.assertIsInstance(items, list)
        e = items[0]
        for k in ("file", "sha256", "model", "provider", "date", "prompt", "refs"):
            self.assertIn(k, e)
        self.assertEqual(e["file"], "hero_01.png")
        self.assertEqual(e["sha256"], prov.sha256_file(self.img))
        self.assertEqual(e["refs"], ["refs/01.jpg"])

    def test_verify_pass_then_tamper_fails(self):
        self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "x")
        self.assertEqual(self.run_cli("verify", self.tmp)[0], 0)
        with open(self.img, "ab") as fh:
            fh.write(b"edited")
        code, out = self.run_cli("verify", self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("mismatch", out)

    def test_verify_missing_file_and_strict(self):
        self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "x")
        write(os.path.join(self.tmp, "orphan.png"), b"other")
        self.assertEqual(self.run_cli("verify", self.tmp)[0], 0)
        self.assertEqual(self.run_cli("verify", self.tmp, "--strict")[0], 1)
        os.remove(self.img)
        self.assertEqual(self.run_cli("verify", self.tmp)[0], 1)

    def test_verify_single_file_and_no_ledger(self):
        self.assertEqual(self.run_cli("verify", self.img)[0], 1)  # no ledger yet
        self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "x")
        self.assertEqual(self.run_cli("verify", self.img)[0], 0)

    def test_readd_same_file_does_not_duplicate(self):
        for _ in range(2):
            self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "x")
        self.assertEqual(len(prov.load(os.path.join(self.tmp, "provenance.json"))), 1)

    def test_readd_edited_file_replaces_entry(self):
        lp = os.path.join(self.tmp, "provenance.json")
        self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "v1")
        with open(self.img, "ab") as fh:
            fh.write(b"edited")
        self.run_cli("add", self.img, "--model", "m2", "--provider", "p", "--prompt", "v2")
        items = prov.load(lp)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["sha256"], prov.sha256_file(self.img))
        self.assertEqual(items[0]["prompt"], "v2")
        self.assertEqual(self.run_cli("verify", self.tmp)[0], 0)  # no stale entry left to mismatch
        other = write(os.path.join(self.tmp, "other.png"), b"other")
        self.run_cli("add", other, "--model", "m", "--provider", "p", "--prompt", "x")
        json.dump(prov.load(lp) + [dict(items[0], file="./hero_01.png")], open(lp, "w"))
        self.run_cli("add", self.img, "--model", "m3", "--provider", "p", "--prompt", "v3")
        self.assertEqual(sorted(it["file"] for it in prov.load(lp)), ["hero_01.png", "other.png"])

    def test_legacy_items_dict_is_read(self):
        lp = os.path.join(self.tmp, "provenance.json")
        json.dump({"items": [prov.make_entry(self.img, "m", "p", "x")]}, open(lp, "w"))
        self.assertEqual(len(prov.load(lp)), 1)
        self.assertEqual(self.run_cli("verify", self.tmp)[0], 0)

    def test_qa_gate_compatible(self):
        """qa_gate --sold looks for this file's sha256 anywhere in the same-folder ledger."""
        self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "x")
        items = json.load(open(os.path.join(self.tmp, "provenance.json")))
        digest = prov.sha256_file(self.img)
        self.assertTrue(any(digest in json.dumps(it) for it in items))

    def test_show(self):
        self.run_cli("add", self.img, "--model", "m", "--provider", "p", "--prompt", "a long prompt")
        code, out = self.run_cli("show", self.tmp)
        self.assertEqual(code, 0)
        self.assertIn("hero_01.png", out)


if __name__ == "__main__":
    unittest.main()
