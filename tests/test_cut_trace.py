"""Exercise the review-to-cut adapter on the public pattern example."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = (ROOT / "examples/cut-trace/ranges.csv").read_text(encoding="utf-8")


class CutTrace(unittest.TestCase):
    def run_trace(self, text=EXAMPLE, *args, status=0):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "ranges.csv"
            source.write_text(text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-IB", ROOT / "tools/cut-trace/trace.py",
                 ROOT / "examples/video-review/review.json", source, *args],
                cwd=tmp, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, status, result.stderr)
        if status == 2:
            self.assertFalse(result.stdout)
            return
        self.assertNotIn("Pattern", result.stdout)
        self.assertNotIn("Compare with", result.stdout)
        return json.loads(result.stdout)

    def test_mixed(self):
        r = self.run_trace()
        self.assertIsNone(r["mismatches"])
        self.assertEqual([h["source_frame"] for h in r["notes"]], [6, 79])
        self.assertEqual(r["boundaries"][1], dict(check=[43, 44], look_change=True,
                                                  source_change=False, source_step=1))
        self.assertIsNone(r["boundaries"][2]["source_step"])

    def test_expect(self):
        r = self.run_trace(EXAMPLE, "--expect-look", "glaze", status=1)
        self.assertEqual(r["mismatches"], 1)
        self.assertEqual([n["matches"] for n in r["notes"]], [True, False])
        self.run_trace(EXAMPLE.replace("base", "glaze"), "--expect-look", "glaze")

    def test_repeat(self):
        r = self.run_trace(EXAMPLE.replace("insert,26", "insert,25"))
        self.assertEqual(r["boundaries"][1]["source_step"], 0)

    def test_invalid(self):
        for old, new in [("start", "begin"), ("24,44", "25,44"), ("24,44", "23,44"),
                         ("24,44", "24,24"), ("48,72", "48,71"), ("48,72", "48,73"),
                         ("24000", "24"), ("1001", "0"), ("plate", "../plate"),
                         ("insert,6", "insert,-6"), ("insert,6", "insert")]:
            with self.subTest(new=new):
                self.run_trace(EXAMPLE.replace(old, new), status=2)
