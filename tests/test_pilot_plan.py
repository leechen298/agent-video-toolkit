"""Synthetic timelines and invalid registrations for the sparse pilot planner."""
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1] / "tools" / "pilot-plan"
TOOL = HERE / "pilot_plan.py"
EXAMPLE = HERE / "example.json"
SPEC = importlib.util.spec_from_file_location("pilot_plan", TOOL)
pilot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pilot)


class PilotPlan(unittest.TestCase):
    def setUp(self):
        self.doc = pilot.read(EXAMPLE)

    def test_demo(self):
        result = pilot.plan(self.doc)
        self.assertEqual(result["approved_count"], 6)
        self.assertEqual(result["missing_count"], 6)
        self.assertEqual(result["clip"], {"frames": [0, 12], "samples": [0, 19219]})
        self.assertEqual(result["preview"], [
            {"frames": [4, 8], "samples": [6406, 12813],
             "pieces": [{"reel": "alpha", "local": [1, 3]},
                        {"reel": "beta", "local": [0, 2]}]}])
        self.assertEqual([r["frames"] for r in result["stills"]], [[0, 1], [11, 12]])
        self.assertEqual([r["frames"] for r in result["missing"]], [[1, 4], [8, 11]])

    def test_every_nonempty_eight_frame_subset(self):
        doc = self.doc
        doc["clip"] = [100, 108]
        doc["reels"] = doc["reels"][:1]
        reel = doc["reels"][0]
        reel["frames"] = 8
        for mask in range(1, 256):
            # Rotate the local frame order. Pair ordering is intentionally reversed.
            pairs = [[100+i, (i+3) % 8] for i in range(7, -1, -1) if mask & (1 << i)]
            reel["approved"] = pairs
            result = pilot.plan(doc)
            self.assertEqual(result["missing_count"] + len(pairs), 8)
            runs = []
            mapped = {}
            for kind in ("preview", "stills", "missing"):
                for span in result[kind]:
                    a, b = span["frames"]
                    self.assertLess(a, b)
                    self.assertEqual(span["samples"], [
                        int(Fraction(t * 48000 * 1001, 30000) + Fraction(1, 2)) for t in (a, b)])
                    if kind != "missing":
                        self.assertEqual(kind == "stills", b == a + 1)
                        local = [i for piece in span["pieces"] for i in range(*piece["local"])]
                        mapped.update(zip(range(a, b), local, strict=True))
                    runs.append((a, b, kind == "missing"))
            runs.sort()
            self.assertEqual((runs[0][0], runs[-1][1]), (100, 108))
            for (_, stop, missing), (begin, _, next_missing) in zip(runs, runs[1:]):
                self.assertEqual(stop, begin)
                self.assertNotEqual(missing, next_missing)
            self.assertEqual(mapped, dict(pairs))

    def test_half_sample_rounds_up_and_uses_absolute_origin(self):
        doc = self.doc
        doc.update(clip=[5, 7], fps=[32, 1], sample_rate=44100)
        doc["reels"] = doc["reels"][:1]
        doc["reels"][0]["approved"] = [[5, 0], [6, 2]]
        run = pilot.plan(doc)["preview"][0]
        self.assertEqual(run["samples"], [6891, 9647])
        self.assertEqual(len(run["pieces"]), 2)
        # Frame 4 at this rate lies on an exact half-sample.
        doc["clip"][0] = 4
        self.assertEqual(pilot.plan(doc)["clip"]["samples"][0], 5513)

    def test_very_sparse(self):
        doc = self.doc
        doc["clip"] = [0, 2_000_000_000]
        r = pilot.plan(doc)
        self.assertEqual(r["missing"][-1]["frames"], [12, 2_000_000_000])
        self.assertEqual(r["missing_count"], 1_999_999_994)

    def test_invalid_header(self):
        for name, value in [
            ("clip", [3, 3]), ("clip", [-1, 12]), ("fps", [24, 0]),
            ("fps", [True, 1]), ("fps", [24, 1.0]), ("sample_rate", 0),
            ("sample_rate", 3), ("method", ""), ("edit", "a/b"), ("version", True),
            ("reels", []), ("extra", "unregistered"),
        ]:
            with self.subTest(name=name, value=value), self.assertRaises(pilot.PlanError):
                pilot.plan(dict(self.doc, **{name: value}))
        for name in self.doc:
            with self.subTest(missing=name), self.assertRaises(pilot.PlanError):
                pilot.plan({k: v for k, v in self.doc.items() if k != name})

    def test_invalid_reel(self):
        alpha, beta = self.doc["reels"]
        for key, value, pattern in [
            ("frames", 0, "frame count"), ("approved", [], "approved"),
            ("approved", [[5, 0]], "Duplicate destination"),
            ("approved", [[7, 1], [11, 1]], "Reused local frame"),
            ("approved", [[6, 3]], "outside its reel"),
            ("approved", [[12, 0]], "outside the clip"),
            ("id", "alpha", "Duplicate reel"), ("method", "light-2", "method"),
            ("edit", "pass-1", "edit"), ("approved", [[8, False]], "integers"),
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(pilot.PlanError, pattern):
                pilot.plan(dict(self.doc, reels=[alpha, dict(beta, **{key: value})]))

    def test_cli_and_bad_input(self):
        exe = [sys.executable, "-B", str(TOOL)]
        before = EXAMPLE.read_bytes()
        text = subprocess.check_output([*exe, str(EXAMPLE)], text=True)
        self.assertIn("alpha[1,3) + beta[0,2)", text)
        report = json.loads(subprocess.check_output([*exe, str(EXAMPLE), "--json"]))
        self.assertEqual(report, pilot.plan(self.doc))
        self.assertEqual(EXAMPLE.read_bytes(), before)
        with tempfile.TemporaryDirectory() as workspace:
            path = Path(workspace) / "bad.json"
            for data in (b'{"x":0,"x":0}', b'\xff', b'[' * 2000, b' ' * (pilot.MAX_BYTES+1)):
                path.write_bytes(data)
                proc = subprocess.run([*exe, str(path), "--json"], capture_output=True)
                self.assertEqual(proc.returncode, 1)
                self.assertTrue(json.loads(proc.stdout)["error"])
                self.assertEqual(path.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
