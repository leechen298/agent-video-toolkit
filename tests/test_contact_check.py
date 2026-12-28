import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "tools/contact-check/check.py"
SAMPLE = ROOT / "examples/contact-check/probes.csv"
inspect = run_path(str(PROGRAM))["inspect"]
HEADER = "frame,x,y,z_a,z_b,visible,expected,gap\n"


class ContactCheck(unittest.TestCase):
    def test_sequence(self):
        run = subprocess.run([sys.executable, str(PROGRAM), str(SAMPLE), "--depth-epsilon", "0.001",
                              "--gap-epsilon", "0.01"], capture_output=True, check=True)
        report = json.loads(run.stdout)
        self.assertEqual(report["counts"], dict(depth_mismatch=1, unexpected_id=2, unresolved=1,
                                                floating=1, penetrating=1))
        self.assertEqual(report["gap_samples"], 3)
        self.assertEqual([row["frame"] for row in report["findings"]], [1, 2, 4])

    def test_ambiguous_depth_and_missing_masks(self):
        rows = ["0,0,0,1,2,other,A,", "1,0,0,2,2,B,,", "2,0,0,,,unknown,B,",
                "3,0,0,1,,B,,", "4,0,0,,,empty,empty,0.01"]
        report = inspect(io.StringIO(HEADER + "\n".join(rows)), 0, 0.01)
        self.assertEqual(report["counts"], dict(depth_mismatch=1, unresolved=3, unexpected_id=0,
                                                floating=0, penetrating=0))
        self.assertEqual(report["gap_samples"], 1)

    def test_reject_bad_measurements(self):
        good = "0,1,1,1,2,A,A,0"
        for row in ["", good + "\n" + good, "0,1,1,0,2,A,,", "0,1,1,NaN,2,A,,", "0,1,1,,,A,,inf",
                    "1,2", "1,-1,0,1,3,A,,", "1,1,1,1,2,x,,", "1,1,1,1,2,A,other,"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                inspect(io.StringIO(HEADER + row), 0, 0)

    def test_invalid_tolerance(self):
        for value in ("-1", "nan", "inf"):
            run = subprocess.run([sys.executable, str(PROGRAM), str(SAMPLE), "--gap-epsilon", value],
                                 capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(run.stdout)
