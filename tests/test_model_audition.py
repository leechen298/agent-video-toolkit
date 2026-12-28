"""Portable checks and tiny CPU renders for the model audition tool."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/model-audition/audition.py"
TOOL = runpy.run_path(str(SCRIPT))
BLENDER = shutil.which("blender")


def triangle(uri=None):
    # Reuse the inspector's synthetic, uncompressed fixture without installing Node packages.
    original = sys.path.copy()
    try:
        fixture = runpy.run_path(str(ROOT / "examples/gltf-inspector/triangle.py"))
    finally:
        sys.path[:] = original
    doc, binary = fixture["triangle"](quantized=False)
    if uri is not None:
        doc["images"] = [{"uri": uri}]
    return fixture["glb"](doc, binary)


class AuditionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_usage_rejects_ambiguous_source_and_unbounded_settings(self):
        for args in ([], ["--demo", "--glb", "test.glb"], ["--demo", "--samples", "0"],
                     ["--demo", "--width", "99"], ["--demo", "--frames", "1"],
                     ["--demo", "--frames", "241"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                TOOL["options"](["--out", "output", *args])

    def test_input_requires_local_glb_chunks(self):
        model = self.root / "sample.glb"
        for payload in (b"BLENDER", triangle("../texture.png"), triangle("https://example.org/image.png")):
            model.write_bytes(payload)
            with self.assertRaises(ValueError):
                TOOL["preflight"](model)
        model.write_bytes(triangle())
        self.assertEqual(TOOL["preflight"](model)["kind"], "glb")
        alias = self.root / "alias.glb"
        alias.symlink_to(model)
        with self.assertRaises(ValueError):
            TOOL["preflight"](alias)
        renamed = model.rename(self.root / "sample.blend")
        with self.assertRaises(ValueError):
            TOOL["preflight"](renamed)

    def test_destination_must_be_new(self):
        output = self.root / "audition"
        folder = TOOL["new_output"](output)
        source = folder / "near-original.png"
        source.write_bytes(b"keep")
        alias = self.root / "alias"
        alias.symlink_to(folder, target_is_directory=True)
        for path in (output, source, alias):
            with self.assertRaises(FileExistsError):
                TOOL["new_output"](path)
        self.assertEqual(source.read_bytes(), b"keep")

    def render(self, *args):
        output = self.root / "out"
        result = subprocess.run(
            [BLENDER, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
             "-P", str(SCRIPT), "--", *args, "--out", str(output), "--width", "160", "--samples", "2"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120, cwd=self.root,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-2000:])
        raw = (output / "report.json").read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), raw)
        report = json.loads(raw)
        self.assertEqual((report["width"], report["height"]), (160, 90))
        self.assertEqual(report["review"]["appearance"], "manual_review")
        shots = report["stills"]
        self.assertEqual(len(shots), 9)
        width = 0
        for i, framing in enumerate(("far", "mid", "near")):
            original, gray, side = shots[3*i:3*i+3]
            self.assertEqual(original["framing"], framing)
            self.assertEqual(original["camera"], gray["camera"])
            self.assertEqual(original["camera"], side["camera"])
            self.assertEqual(original["key_location"], gray["key_location"])
            self.assertNotEqual(original["key_location"], side["key_location"])
            self.assertGreater(original["projected_width_px"], width)
            width = original["projected_width_px"]
        rendered = set()
        for shot in shots + report["motion"]:
            self.assertTrue(shot["inside_frame"])
            self.assertAlmostEqual(shot["projected_width_px"], 160 * shot["width_fraction"], delta=.001)
            image = (output / shot["file"]).read_bytes()
            self.assertTrue(image.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(struct.unpack(">II", image[16:24]), (160, 90))
            rendered.add(image)
        self.assertEqual(len(rendered), len(shots) + len(report["motion"]))
        return report

    @unittest.skipUnless(BLENDER, "requires Blender with Cycles and the glTF importer")
    def test_demo_orbit(self):
        report = self.render("--demo", "--frames", "2")
        self.assertEqual(report["review"]["format"], "not_applicable")
        self.assertEqual(report["review"]["motion"], "manual_review")
        self.assertEqual(report["fps"], 24)
        first, last = report["motion"]
        self.assertEqual(first["camera"]["distance"], last["camera"]["distance"])
        self.assertEqual(last["camera"]["azimuth_deg"] - first["camera"]["azimuth_deg"], 30)

    @unittest.skipUnless(BLENDER, "requires Blender with Cycles and the glTF importer")
    def test_glb_triangle(self):
        model = self.root / "triangle.glb"
        source = triangle()
        model.write_bytes(source)
        report = self.render("--glb", str(model))
        self.assertEqual(model.read_bytes(), source)
        self.assertEqual(report["source"]["sha256"], hashlib.sha256(source).hexdigest())
        self.assertEqual(report["review"]["format"], "not_validated")
        self.assertEqual(report["review"]["motion"], "not_rendered")
        self.assertEqual(report["motion"], [])


if __name__ == "__main__":
    unittest.main()
