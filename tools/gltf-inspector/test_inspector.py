"""Independent synthetic tests. All inputs and outputs live in temporary folders."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path, PureWindowsPath
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "examples/gltf-inspector"))
from triangle import glb, triangle
import inspector
from dependencies import document


class InspectorTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()
        self.source = self.root / "sample.glb"
        self.raw = glb(*triangle())
        self.source.write_bytes(self.raw)

    def invoke(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-B", HERE / "inspector.py", *args, "--root", self.root, "--json"],
            capture_output=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertFalse(result.stderr)
        self.assertNotIn(str(self.root), result.stdout)
        self.assertNotIn(str(HERE), result.stdout)
        return json.loads(result.stdout)

    def sidecar(self, uri):
        doc, binary = triangle(quantized=False)
        doc["buffers"][0]["uri"] = uri
        path = self.root / "sample.gltf"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path, binary

    def test_round_trip_and_coordinates(self):
        before = inspector.validate(self.root, self.source)
        self.assertEqual(before["errors"], 0)
        target = inspector.prepare(self.root, self.source.name, "dir/new")
        report = json.loads(target.with_name("prepare.json").read_text())
        self.assertEqual(target, self.root / "dir/new/model.glb")
        self.assertTrue(report["ok"] and report["after"]["ok"])
        self.assertEqual(report["after"]["extensions"], [])
        self.assertEqual(report["after"]["counts"], before["counts"])
        self.assertEqual(report["after"]["source"], "dir/new/model.glb")
        self.assertEqual(self.source.read_bytes(), self.raw)
        doc = document(target)
        original = doc["accessors"][0]
        self.assertEqual(original["componentType"], 5126)
        data = target.read_bytes()
        view = doc["bufferViews"][original["bufferView"]]
        offset = 28 + struct.unpack_from("<I", data, 12)[0] + view.get("byteOffset", 0)
        offset += original.get("byteOffset", 0)
        points = [struct.unpack_from("<3f", data, offset + i*view.get("byteStride", 12)) for i in range(3)]
        self.assertEqual(points, [(0, 0, 0), (1, 0, 0), (0, 1, 0)])

    def test_json_cli_success_no_overwrite(self):
        report = self.invoke("prepare", self.source.name, "--out", "new")
        self.assertTrue(report["ok"])
        target = self.root / "new/model.glb"
        self.assertEqual(self.invoke("validate", target)["source_sha256"], report["output_sha256"])
        existing = {p.name: p.read_bytes() for p in target.parent.iterdir()}
        second = self.invoke("prepare", self.source.name, "--out", "new", code=1)
        self.assertIn("exists", second["issues"][0]["message"])
        self.assertEqual({p.name: p.read_bytes() for p in target.parent.iterdir()}, existing)
        self.invoke("prepare", self.source.name, "--out", self.source, code=1)
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_boxed_source_and_target(self):
        for path in ("../sample.glb", "not-found.glb", self.root.parent / "sample.glb", "."):
            with self.subTest(path=path):
                result = inspector.validate(self.root, path)
                self.assertEqual(result["issues"][0]["code"], "INPUT")
        for path in ("../outside", self.root.parent, self.root, "sample.glb", "existing/../out"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                inspector.prepare(self.root, self.source, path)
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_local_buffers_and_encoded_filename(self):
        source, binary = self.sidecar("buffers/test%20mesh.bin")
        (self.root / "buffers").mkdir()
        (self.root / "buffers/test mesh.bin").write_bytes(binary)
        result = self.invoke("validate", source)
        self.assertTrue(result["ok"])
        self.assertEqual(result["dependencies"], [{"type": "buffers", "path": "buffers/test mesh.bin"}])
        self.invoke("prepare", source, "--out", "bad", code=1)
        self.assertFalse((self.root / "bad").exists())

    def test_embedded_data_uri(self):
        _, binary = triangle(quantized=False)
        source, _ = self.sidecar("data:application/octet-stream;base64," + base64.b64encode(binary).decode("ascii"))
        report = self.invoke("validate", source)
        self.assertTrue(report["ok"])
        self.assertFalse(report["dependencies"])

    @unittest.skipUnless(os.name == "posix", "Creating symlinks can require privileges")
    def test_no_symlinks_in_source_dependencies_or_output(self):
        link = self.root / "alias.glb"
        link.symlink_to(self.source)
        self.assertFalse(inspector.validate(self.root, link)["ok"])
        source, binary = self.sidecar("link.bin")
        buffer = self.root / "buffer.bin"
        buffer.write_bytes(binary)
        (self.root / "link.bin").symlink_to(buffer)
        self.assertFalse(inspector.validate(self.root, source)["ok"])
        (self.root / "other").mkdir()
        (self.root / "alias").symlink_to(self.root / "other")
        with self.assertRaises(ValueError):
            inspector.prepare(self.root, self.source, "alias/new")
        self.assertFalse((self.root / "other/new").exists())

    def test_invalid_input_does_not_start_node(self):
        with patch.object(inspector, "_node", side_effect=AssertionError):
            for uri in ("", "https://example.org/buf", "//example.org/buf", self.source.as_uri(),
                        "./a\\b", PureWindowsPath("C:", "/", "demo.bin").as_posix(), "%2fabsolute", "a%00b", "a%3fb", "../demo.bin",
                        "%2e%2e/demo.bin", "%252e%252e/test", "missing.bin", "%FF"):
                with self.subTest(uri=uri):
                    source, _ = self.sidecar(uri)
                    self.assertFalse(inspector.validate(self.root, source)["ok"])
            doc, binary = triangle()
            doc["images"] = [{"uri": "missing.png"}]
            self.source.write_bytes(glb(doc, binary))
            with self.assertRaises(ValueError):
                inspector.prepare(self.root, self.source, "new")
        self.assertFalse((self.root / "new").exists())

    def test_invalid_header_and_json(self):
        for payload in (b"glTF", bytes(20), self.raw[:-1], self.raw + bytes(4)):
            self.source.write_bytes(payload)
            self.assertFalse(inspector.validate(self.root, self.source)["ok"])
        path = self.root / "bad.gltf"
        for payload in ("[]", "{}", '{"asset": {"version": "1.0"}}',
                        '{"asset":{"version":"2.0"},"images":null}', '{"asset":0,"asset":{"version":"2.0"}}'):
            path.write_text(payload)
            self.assertFalse(inspector.validate(self.root, path)["ok"])

    def test_cli_input_and_output_diagnostics(self):
        denied = self.invoke("prepare", self.source.name, "--out", "../escape", code=1)
        self.assertEqual(denied["issues"][0]["code"], "INPUT")
        self.assertIn("root", denied["issues"][0]["message"])
        source, _ = self.sidecar("https://example.org/buf")
        denied = self.invoke("validate", source, code=1)
        self.assertIn("remote", denied["issues"][0]["message"])
        self.source.write_bytes(self.raw[:-1])
        denied = self.invoke("prepare", self.source.name, "--out", "broken", code=1)
        self.assertIn("header", denied["issues"][0]["message"])
        self.assertFalse((self.root / "broken").exists())

    def test_plain_and_unverified_extensions(self):
        self.source.write_bytes(glb(*triangle(quantized=False)))
        self.assertTrue(inspector.validate(self.root, self.source)["ok"])
        with self.assertRaises(ValueError):
            inspector.prepare(self.root, self.source, "plain")
        doc, binary = triangle()
        doc["extensionsUsed"].append("VENDOR_example")
        self.source.write_bytes(glb(doc, binary))
        report = inspector.validate(self.root, self.source)
        self.assertFalse(report["ok"])
        self.assertIn("VENDOR_example", report["unsupported"])
        with self.assertRaises(ValueError):
            inspector.prepare(self.root, self.source, "new")
        self.assertFalse((self.root / "new").exists())

    def test_material_extension_and_unknown_map(self):
        doc, binary = triangle()
        doc["extensionsUsed"].append("KHR_materials_emissive_strength")
        doc["materials"] = [{"name": "lamp", "emissiveFactor": [1, 1, 1],
                             "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 3}}}]
        doc["meshes"][0]["primitives"][0]["material"] = 0
        self.source.write_bytes(glb(doc, binary))
        target = inspector.prepare(self.root, self.source, "new")
        self.assertEqual(inspector._matprops(document(target)), inspector._matprops(doc))
        doc["materials"][0]["extensions"] = {"KHR_materials_transmission": {"transmissionTexture": {"index": 0}}}
        with self.assertRaises(ValueError):
            inspector._matprops(doc)

    def test_missing_node_or_failed_conversion(self):
        with patch.dict(os.environ, {"PATH": ""}):
            report = inspector.validate(self.root, self.source)
            self.assertEqual(report["issues"][0]["code"], "TOOL")
        worker = inspector._node
        def reject(name, **args):
            if name == "prepare.mjs":
                Path(args["target"]).write_bytes(b"broken")
                return {}
            return worker(name, **args)
        with patch.object(inspector, "_node", reject), self.assertRaises(ValueError):
            inspector.prepare(self.root, self.source, "failed")
        self.assertFalse((self.root / "failed/model.glb").exists())
        self.assertFalse(json.loads((self.root / "failed/prepare.json").read_text())["ok"])
        self.assertEqual(self.source.read_bytes(), self.raw)


if __name__ == "__main__":
    unittest.main()
