"""Exercise the fixed reproduction suite without installing optional dependencies."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("avt_reproduction", ROOT / "scripts/test_report.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class ReproductionTests(unittest.TestCase):
    def cli(self, *args):
        with TemporaryDirectory() as temp:
            env = dict(os.environ, TMPDIR=temp, TEMP=temp, TMP=temp, PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run(
                [sys.executable, "-B", ROOT / "scripts/test_report.py", *args],
                cwd=temp, env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.stderr, "")
            self.assertNotIn(temp, result.stdout)
            self.assertNotIn(str(ROOT), result.stdout)
            self.assertEqual(list(Path(temp).iterdir()), [])
            return result

    def test_basic_examples(self):
        result = self.cli("--json")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report["scope"], "basic")
        self.assertEqual(report["summary"], {"passed": 2, "failed": 0, "skipped": 0})
        cut, ledger = report["results"]
        self.assertEqual(cut["measurements"]["frames"], 144)
        self.assertEqual(cut["measurements"]["touch_sample"], 168000)
        self.assertEqual(ledger["measurements"]["records"], 6)
        self.assertEqual(ledger["measurements"]["unique_bytes"], 21)
        self.assertEqual(ledger["measurements"]["duplicate_groups"], 1)
        self.assertIn("asset-ledger", ledger["versions"])
        self.assertEqual(report["environment"]["python"], ".".join(map(str, sys.version_info[:3])))
        self.assertTrue(all(r["duration_ms"] >= 0 for r in report["results"]))

    def test_summary_and_argument_privacy(self):
        result = self.cli()
        self.assertEqual(result.returncode, 0)
        self.assertIn("touch_sample=168000", result.stdout)
        bad = self.cli("--command", "private-flag-value")
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("private-flag-value", bad.stdout)

    def test_no_catalog_commands_or_host_overrides(self):
        seen = []

        def capture(argv, *, env, cwd, **kwargs):
            self.assertFalse(kwargs.get("shell", False))
            self.assertTrue(Path(cwd).is_dir())
            self.assertEqual(cwd, env["TMPDIR"])
            self.assertNotIn("PYTHONPATH", env)
            self.assertNotIn("NODE_OPTIONS", env)
            self.assertNotIn("HOME_OVERRIDE", env)
            self.assertNotIn("", env["PATH"].split(os.pathsep))
            seen.append((argv, cwd))
            return subprocess.CompletedProcess(argv, 9, b"private-result", b"private-error")

        with patch.object(runner.subprocess, "run", side_effect=capture), \
                patch.dict(os.environ, {"PATH": os.defpath + os.pathsep, "HOME_OVERRIDE": "private", "NODE_OPTIONS": "ignored"}):
            report = runner.report()
            with self.assertRaises(KeyError):
                runner.run_example("other-command")
        self.assertEqual([item[0] for item in seen], [[sys.executable, "-I", "-B", *cmd] for cmd in runner.BASIC.values()])
        self.assertTrue(all(not Path(cwd).exists() for _, cwd in seen))
        self.assertEqual(report["summary"]["failed"], 2)
        self.assertNotIn("private-", json.dumps(report))
        self.assertIn("exit_code=9", runner.human(report))

    def test_failure_is_nonzero_with_no_traces(self):
        output = io.StringIO()
        errors = io.StringIO()
        with patch.object(runner, "call", side_effect=[subprocess.TimeoutExpired("private-command", 90),
                                                     PermissionError("private-directory")]), \
                patch.object(runner.platform, "machine", return_value="private-account"), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(runner.main(["--json"]), 1)
        data = json.loads(output.getvalue())
        self.assertEqual([r["reason"] for r in data["results"]], ["timeout", "environment-error"])
        self.assertEqual(errors.getvalue(), "")
        self.assertEqual(data["environment"]["arch"], "other")
        self.assertNotIn("private", output.getvalue())

    def test_broken_results_are_failures(self):
        for raw in (b"not-json", b"{}", b'{"ok":true}', b'{"edit":"private-input"}'):
            with self.subTest(raw=raw), patch.object(runner, "call", return_value=subprocess.CompletedProcess([], 0, raw)):
                row = runner.run_example("cut-clock")
                self.assertEqual(row["status"], "failed")
                self.assertEqual(row["reason"], "unexpected-result")
                self.assertNotIn("measurements", row)
        bad = {"edit":"card-pass-v1", "frames":144, "samples":288000,
               "shots":{"hands":{"events":{"touch":{"frame":84, "sample":168001}}}}}
        with self.assertRaises(ValueError):
            runner.measurements("cut-clock", bad, {})

    def test_optional_dependencies_do_not_look_like_passes(self):
        real_call = runner.call

        def missing_exr(cmd, env, timeout):
            if cmd[3] == runner.OPTIONAL["exr-check"][0]:
                return subprocess.CompletedProcess([], 1, b'{"ok":false,"issues":[{"code":"dependencies"}]}')
            return real_call(cmd, env, timeout)

        with patch.object(runner.shutil, "which", return_value=None), patch.object(runner, "call", side_effect=missing_exr):
            data = runner.report(True)
        self.assertEqual(data["scope"], "all")
        self.assertEqual(data["summary"], {"passed":2, "failed":0, "skipped":3})
        gltf, media, exr = data["results"][2:]
        self.assertIn(gltf["reason"], ("missing-node", "missing-gltf-dependencies"))
        self.assertEqual(media["reason"], "missing-ffmpeg")
        self.assertEqual(exr["reason"], "missing-openexr-or-numpy")
        with patch.object(runner, "call", return_value=subprocess.CompletedProcess([], 1, b"no-json")):
            self.assertEqual(runner.run_example("exr-check")["status"], "failed")

    def test_fixture_numbers_and_version_strings_match_schema(self):
        schema = json.loads((ROOT / "schemas/test-report.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["properties"]["limits"]["const"], runner.LIMITS)
        rows = schema["properties"]["results"]["allOf"][0]["prefixItems"]
        self.assertEqual([r["properties"]["id"]["const"] for r in rows], [*runner.BASIC, *runner.OPTIONAL])
        expected = [r["properties"]["measurements"]["const"] for r in rows]
        self.assertEqual([r["measurements"] for r in runner.report()["results"]], expected[:2])
        responses = [
            dict(ok=True, before=["KHR_mesh_quantization"], after=[], validator="2.0.0-dev.3.10",
                 counts=dict(meshes=1, nodes=1)),
            dict(ok=True, video={"mode":"copy"}, timestamps=dict(ok=True, packets=48), decode=dict(ok=True, frames=48),
                 audio=[{},{}], subtitles=[{},{}], inputs_unchanged=True, overwrite_refused=True,
                 matches=dict(packet_count=True, packet_payloads=True, packet_timing=True, codec=True, extradata=True)),
            dict(ok=True, resolution=[6,4], coverage=0.666667, opaque=0.333333, selected=8, all=16,
                 openexr="3.5.5", numpy="2.5.5+private-account", inputs_unchanged=True,
                 expected_failure=dict(code="nonfinite", first_xy=[3,1], count=1)),
        ]
        versions = {}
        for name, response, values in zip(runner.OPTIONAL, responses, expected[2:], strict=True):
            self.assertEqual(runner.measurements(name, response, versions), values)
        self.assertEqual(versions, {"gltf-validator":"2.0.0-dev.3.10", "openexr":"3.5.5", "numpy":"unknown"})
        responses[1]["matches"]["packet_payloads"] = False
        with self.assertRaises(ValueError):
            runner.measurements("media-packager", responses[1], {})


if __name__ == "__main__":
    unittest.main()
