"""Black-box checks using projected positions, no footage or tracking software."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "tools/motion-trace"


class MotionTraceTests(unittest.TestCase):
    def run_cli(self, csv=None, *args, fps="24", error=False, as_json=True):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            path = TOOL / "example.csv"
            if csv is not None:
                path = base / "trace.csv"
                path.write_text(csv, encoding="utf-8")
            original = path.read_bytes()
            command = [sys.executable, "-B", str(TOOL / "trace.py"), str(path),
                       "--fps", fps, *args]
            if as_json:
                command.append("--json")
            result = subprocess.run(command, cwd=base, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(original, path.read_bytes())
            self.assertEqual(set(base.iterdir()), {path} if csv is not None else set())
            if error:
                self.assertEqual(result.stdout, "")
                self.assertIn("error:", result.stderr)
                return result.stderr
            return json.loads(result.stdout) if as_json else result.stdout

    def test_shared_drift_and_local_reversal(self):
        report = self.run_cli()
        self.assertEqual(report["missing"], [[6, 8]])
        a, b = report["runs"]
        self.assertEqual((a["start"], a["stop"]), (0, 6))
        self.assertEqual((b["start"], b["stop"]), (8, 14))
        self.assertEqual(a["screen"]["reverse_x"], [3, 5])
        self.assertEqual(a["reference"]["reverse_x"], [3, 5])
        self.assertEqual(a["relative"]["reverse_x"], [])
        self.assertEqual(a["relative"]["peak_px_s"], 48)
        self.assertEqual(a["size"]["peak_px_s"], 192)
        self.assertEqual(a["size"]["peak_end"], 3)
        self.assertEqual(a["size"]["extrema"], [0, 5])
        self.assertEqual(a["size"]["median_px_s"], 48)
        self.assertEqual(b["relative"]["reverse_x"], [11, 13])
        self.assertEqual(b["relative"]["span_x_px"], 2)
        self.assertEqual(b["relative"]["extrema_x"], [8, 10])
        self.assertEqual(b["relative"]["extrema_y"], [8, 8])
        self.assertEqual(b["size"]["extrema"], [13, 8])
        self.assertEqual(b["screen"]["reverse_x"], [])
        self.assertEqual(b["size"]["signed_peak_px_s"], -48)
        self.assertEqual(b["size"]["peak_end"], 9)

    def test_plateau_noise_and_axis(self):
        csv = "frame,x,y\n10,1,0\n11,1,2\n12,1,2\n13,1,1.75\n14,1,2\n15,1,0\n"
        raw = self.run_cli(csv)["runs"][0]
        filtered = self.run_cli(csv, "--epsilon", "0.25")["runs"][0]
        self.assertEqual(raw["screen"]["reverse_y"], [13, 14, 15])
        self.assertEqual(filtered["screen"]["reverse_y"], [15])
        self.assertEqual(raw["screen"]["median_px_s"], filtered["screen"]["median_px_s"])
        self.assertNotIn("size", filtered)
        self.assertNotIn("relative", filtered)

    def test_diagonal_fractional_fps_and_offscreen(self):
        report = self.run_cli("\ufeffx,y,frame\n-3,-4,1\n0,0,2\n", fps="24000/1001")
        self.assertAlmostEqual(report["runs"][0]["screen"]["peak_px_s"], 120000 / 1001)

    def test_singletons_have_no_speed(self):
        report = self.run_cli("frame,x,y\n0,3,3\n2,1,1\n3,1,1\n6,2,1\n")
        self.assertEqual(report["missing"], [[1, 2], [4, 6]])
        self.assertEqual(report["isolated"], [0, 6])
        self.assertEqual(report["runs"][0]["screen"]["peak_px_s"], 0)
        self.assertEqual(report["runs"][0]["screen"]["reverse_x"], [])

    def test_gap_cannot_cause_turn(self):
        runs = self.run_cli("frame,x,y\n0,1,1\n1,2,1\n3,99,1\n4,98,1\n")["runs"]
        self.assertEqual([r["screen"]["reverse_x"] for r in runs], [[], []])
        self.assertEqual([r["screen"]["peak_px_s"] for r in runs], [24, 24])

    def test_text_summary(self):
        output = self.run_cli(as_json=False)
        self.assertIn("relative", output)
        self.assertIn("[6, 8)", output)
        self.assertIn("192", output)

    def test_bad_input_failures(self):
        header = "frame,x,y\n"
        for csv in ["", header, header + "0,1,1\n3,1,1", header + "0,1,1\n0,2,1",
                    header + "2,1,1\n1,1,1", header + "0,0,1\n1,1",
                    header + "0,0,1\n1,1,2,3", header + "0,1,1\n1,NaN,1",
                    header + "-1,1,1\n0,2,1", header + "0,0,1\n1,1,inf",
                    "frame,x,y,x\n0,1,1,1\n1,1,1,1",
                    "frame,x,y,ref_x\n0,1,1,1\n1,1,1,1",
                    "frame,x,y,size\n0,1,1,0\n1,2,1,2"]:
            with self.subTest(csv=csv):
                self.run_cli(csv, error=True)

    def test_invalid_rates_and_noise(self):
        for fps in ("0", "-24", "30/0", "NaN", "1e400"):
            self.run_cli(fps=fps, error=True)
        for epsilon in ("-1", "inf", "NaN"):
            self.run_cli(None, "--epsilon", epsilon, error=True)


if __name__ == "__main__":
    unittest.main()
