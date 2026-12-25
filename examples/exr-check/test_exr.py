"""Exercise the API and CLI with temporary flat EXRs. No renderer or source plates."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo import TOOL, demo, exr_check, planes

exr, np = exr_check.libraries()


class EXRTests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.path = self.root / "image.exr"

    def write(self, values, header=None):
        exr.File(header or {}, values).write(str(self.path))

    def run_cli(self, *options, code=0, no_packages=False):
        command = [sys.executable, "-B"]
        if no_packages:
            command.append("-S")
        command += [TOOL / "exr_check.py", self.path, *options, "--json"]
        result = subprocess.run(command, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn(str(self.root), result.stdout + result.stderr)
        self.assertNotIn(str(self.root.resolve()), result.stdout + result.stderr)
        self.assertNotIn(str(TOOL), result.stdout + result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        data = json.loads(result.stdout, parse_constant=lambda token: self.fail(token))
        self.assertEqual(data["ok"], code == 0)
        return data

    def test_example_reports_expected_infinity(self):
        self.assertEqual(demo()["expected_failure"]["first_xy"], [3, 1])

    def test_float_passes_and_compatibility_api(self):
        self.write(planes(np, "Group.View"))
        before = self.path.read_bytes()
        report = self.run_cli("--preset", "passes", "--size", "6x4")
        self.assertEqual(report["prefix"], "Group.View")
        self.assertEqual(report["coverage"], 0.666667)
        self.assertEqual(report["opaque"], 0.333333)
        self.assertEqual(report["samples"]["Group.View.Combined.B"]["max"], 5.75)
        strict = exr_check.inspect(self.path)
        self.assertEqual(set(strict), {"openexr", "channels", "resolution", "finite", "coverage", "opaque"})
        self.assertEqual(strict, {k: report[k] for k in strict})
        self.assertEqual(before, self.path.read_bytes())

    def test_multiple_prefixes_no_silent_fallback(self):
        self.write({**planes(np, ""), **planes(np, "View")})
        ambiguous = self.run_cli("--preset", "passes", code=1)
        self.assertEqual(ambiguous["issues"][0]["prefixes"], [".", "View"])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            exr_check.inspect(self.path)
        self.assertEqual(self.run_cli("--preset", "passes", "--prefix", ".")["alpha"], "Combined.A")
        chosen = self.run_cli("--preset", "passes", "--prefix", "View")
        self.assertEqual(chosen["alpha"], "View.Combined.A")
        self.assertEqual(len(chosen["selected"]), 8)
        self.assertEqual(len(chosen["channels"]), 16)
        self.assertEqual(len(self.run_cli()["selected"]), 16)

    def test_arbitrary_channels_and_alpha(self):
        self.write({"utility.height": np.arange(12, dtype=np.float16).reshape(3, 4),
                    "utility.mask": np.ones((3, 4), dtype=np.float16),
                    "ID": np.ones((3, 4), dtype=np.uint32)})
        self.assertEqual(self.run_cli()["samples"]["ID"]["dtype"], "uint32")
        report = self.run_cli("--prefix", "utility", "--channel", "height", "--channel", "mask",
                              "--alpha", "mask", "--dtype", "float16")
        self.assertEqual(report["coverage"], 1.0)
        self.assertEqual(report["samples"]["utility.height"]["max"], 11)
        self.assertEqual(report["selected"], ["utility.height", "utility.mask"])
        self.assertEqual(self.run_cli("--channel", "ID", "--alpha", "Z", code=1)["issues"][0]["code"],
                         "options")

    def test_nonfinite_beyond_selection(self):
        values = planes(np)
        values["Base.bad"] = np.full((4, 6), np.nan, dtype=np.float32)
        values["Base.bad"][0, 0] = -np.inf
        self.write(values)
        report = self.run_cli(code=1)
        self.assertFalse(report["finite"])
        self.assertIsNone(report["samples"]["Base.bad"]["min"])
        self.assertEqual(report["issues"][0]["count"], 24)
        self.assertEqual(self.run_cli("--preset", "passes")["finite"], True)
        self.assertEqual(self.run_cli("--channel", "Base.Depth.Z")["selected"], ["Base.Depth.Z"])
        self.assertFalse(self.run_cli("--prefix", "Base", "--channel", "bad", code=1)["finite"])

    def test_resolution_and_missing_channels(self):
        data = planes(np)
        del data["Base.Depth.Z"]
        self.write(data)
        self.assertEqual(self.run_cli("--preset", "passes", code=1)["issues"][0]["missing"],
                         ["Base.Depth.Z"])
        bad = self.run_cli("--size", "4x6", code=1)
        self.assertEqual(bad["issues"][0]["code"], "resolution")
        self.assertEqual(bad["resolution"], [6, 4])
        self.assertIsNone(bad["finite"])
        self.run_cli("--channel", "unknown", code=1)

    def test_half_is_valid_unless_float32_is_required(self):
        data = planes(np)
        data["Base.Depth.Z"] = data["Base.Depth.Z"].astype(np.float16)
        self.write(data)
        result = self.run_cli("--preset", "passes", code=1)
        self.assertEqual(result["issues"], [{"code": "dtype", "channel": "Base.Depth.Z", "actual": "float16"}])
        self.assertTrue(result["finite"])
        self.assertTrue(self.run_cli()["ok"])

    def test_alpha_empty_out_of_bounds_and_nan(self):
        for value, problem in [(0.0, "empty_alpha"), (1.01, "alpha_bounds"),
                               (-0.01, "alpha_bounds"), (np.nan, "nonfinite")]:
            with self.subTest(value=value):
                self.write({k: np.full((3, 4), value if k == "A" else 1, dtype=np.float32) for k in "RGBA"})
                report = exr_check.check(self.path, preset="rgba")
                self.assertFalse(report["ok"])
                self.assertEqual(report["issues"][0]["code"], problem)
                if np.isnan(value):
                    self.assertIsNone(report["coverage"])

    def test_data_window_coordinates_and_tiled(self):
        data = np.ones((3, 5), dtype=np.float32)
        data[2, 4] = np.nan
        header = {"dataWindow": (np.array([-7, 10], dtype=np.int32), np.array([-3, 12], dtype=np.int32)),
                  "type": exr.tiledimage, "tiles": exr.TileDescription()}
        self.write({"luma": data}, header)
        result = self.run_cli(code=1)
        self.assertEqual(result["origin"], [-7, 10])
        self.assertEqual(result["resolution"], [5, 3])
        self.assertEqual(result["issues"][0]["first_xy"], [-3, 12])

    def test_reject_multipart(self):
        layer = {"Y": np.ones((2, 2), dtype=np.float32)}
        exr.File([exr.Part({}, layer, "one"), exr.Part({}, layer, "two")]).write(str(self.path))
        report = self.run_cli(code=1)
        self.assertEqual(report["issues"][0]["code"], "parts")

    def test_reject_subsampling_and_large_estimate(self):
        self.write({"Y": exr.Channel(np.ones((4, 3), dtype=np.float32), 2, 1)},
                   {"dataWindow": (np.array([0, 0], dtype=np.int32), np.array([5, 3], dtype=np.int32))})
        self.assertEqual(self.run_cli(code=1)["issues"][0]["code"], "sampling")
        self.write({"R": np.zeros((520, 520), dtype=np.float16)})
        report = self.run_cli("--max-mib", "1", code=1)
        self.assertEqual(report["issues"][0]["code"], "budget")
        self.assertIsNone(report["finite"])

    def test_missing_corrupt_and_truncated_input(self):
        self.assertEqual(self.run_cli(code=1)["issues"][0]["code"], "input")
        self.path.write_bytes(b"not an EXR")
        self.assertEqual(self.run_cli(code=1)["issues"][0]["code"], "format")
        self.write(planes(np))
        original = self.path.read_bytes()
        for truncated in (original[:64], original[:-10]):
            self.path.write_bytes(truncated)
            report = self.run_cli(code=1)
            self.assertIsNone(report["finite"])

    def test_missing_dependencies(self):
        self.write(planes(np))
        result = self.run_cli(no_packages=True, code=1)
        self.assertEqual(result["issues"][0]["code"], "dependencies")


if __name__ == "__main__":
    unittest.main()
