"""Synthetic measurements for the cloud continuity checker."""

import csv
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest


PROGRAM = Path(__file__).resolve().parents[1] / "tools/cloud-continuity/check.py"
DEMO = PROGRAM.with_name("demo.csv")
inspect = runpy.run_path(str(PROGRAM))["inspect"]
HEADER = "frame,before,after\n"


def track(before, after=None, **kwargs):
    if after is None:
        after = [0] * len(before)
    rows = (f"{frame},{a},{b}" for frame, (a, b) in enumerate(zip(before, after, strict=True), 20))
    return inspect(io.StringIO(HEADER + "\n".join(rows)), **kwargs)["series"]


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(PROGRAM), *args],
                          text=True, capture_output=True, timeout=15)


class CloudContinuityTests(unittest.TestCase):
    def test_synthetic_csv_and_json(self):
        trial = cli("--demo", "--json")
        self.assertEqual(trial.returncode, 0, trial.stderr)
        self.assertEqual(trial.stdout, cli(str(DEMO), "--json").stdout)
        result = json.loads(trial.stdout)
        self.assertEqual((result["start"], result["end"], result["frames"]), (0, 16, 17))
        before, after, diff = (result["series"][k] for k in ("before", "after", "after_minus_before"))
        self.assertEqual(before["max_step"], dict(start=11, end=12, delta=-8))
        self.assertEqual(before["strongest_ramp"], dict(start=0, end=8, delta=8))
        self.assertEqual((before["step_count"], before["ramp_windows"]), (1, 3))
        self.assertEqual((after["step_count"], after["ramp_windows"]), (0, 0))
        self.assertEqual(diff["max_step"]["delta"], 8)
        self.assertEqual(diff["strongest_ramp"]["delta"], -8)
        self.assertIn("Review candidates", cli("--demo").stdout)

    def test_shared_lighting_and_offset_cancel(self):
        traces = track(range(10, 21), range(25, 36))
        for name in ("before", "after"):
            self.assertEqual(traces[name]["strongest_ramp"], dict(start=20, end=28, delta=8))
        self.assertEqual(traces["after_minus_before"]["max_step"]["delta"], 0)
        self.assertIsNone(traces["after_minus_before"]["strongest_ramp"])

    def test_change_visible_only_in_difference(self):
        traces = track([1, 1, 3, 3], [12, 12, 10, 10], window=3)
        self.assertEqual(traces["before"]["step_count"], 0)
        self.assertEqual(traces["after"]["step_count"], 0)
        self.assertEqual(traces["after_minus_before"]["max_step"], dict(start=21, end=22, delta=-4))
        self.assertEqual(traces["after_minus_before"]["step_count"], 1)

    def test_isolated_jump_and_oscillation_are_not_ramps(self):
        for seq in ([0, 0, 0, 0, 10, 10, 10, 10, 10],
                    [0, 0, 0, 3, 6, 6, 6, 6, 6],
                    [0, 2, 4, 2, 4, 6, 4, 6, 8]):
            with self.subTest(seq=seq):
                self.assertEqual(track(seq)["before"]["ramp_windows"], 0)

    def test_direction_threshold_and_tie_break(self):
        data = track([12, 10, 8, 6, 4], window=3, ramp=6, step=3)["before"]
        self.assertEqual(data["strongest_ramp"], dict(start=20, end=23, delta=-6))
        self.assertEqual(data["ramp_windows"], 2)
        self.assertEqual(track(range(9), step=1)["before"]["step_count"], 8)
        self.assertEqual(track(range(9), step=1)["before"]["ramp_windows"], 0)
        self.assertEqual(track(range(9), ramp=9)["before"]["ramp_windows"], 0)

    def test_broken_samples_rejected(self):
        for invalid in ("4,0,0", "6,1,1", "3,4,3", "x,0,0", "-1,0,0", "5,1.2",
                        "5,1,2,3", "5,-1,0", "5,0,256", "5,,0", "5,NaN,0", "5,0,inf",
                        '5,"0,0', "5,foo,0", "5,0,1\n\n6,1,2"):
            with self.subTest(row=invalid), self.assertRaises((ValueError, csv.Error)):
                inspect(io.StringIO(HEADER + "1,1,1\n2,0,1\n3,1,0\n4,0,0\n" + invalid), window=3)
        for text in ("", HEADER, "before,after,frame\n", HEADER + "0,1,2\n1,1,2\n2,1,2"):
            with self.assertRaises(ValueError):
                inspect(io.StringIO(text), window=3)

    def test_cli_errors_emit_no_report(self):
        for args in [[], ["--demo", str(DEMO)], [str(DEMO.parent)], ["--demo", "--step", "nan"],
                     ["--demo", "--ramp", "inf"], ["--demo", "--window", "2"],
                     ["--demo", "--window", "601"], ["--demo", "--step", "0"],
                     ["--demo", "--ramp", "-1"], ["--demo", "--window", "17"]]:
            with self.subTest(args=args):
                result = cli(*args, "--json")
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
