"""Independent tests for the read-only asset ledger. All project data is synthetic."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo import TOOL, fixture, ledger, sample


class LedgerTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.files = self.root / "files"
        self.manifest = fixture(self.root)
        self.data = sample()
        self.assets = self.data["assets"]

    def save(self):
        self.manifest.write_text(json.dumps(self.data), encoding="utf-8")

    def call(self, *params, expected=0, stdin=None):
        ran = subprocess.run(
            [sys.executable, "-B", TOOL / "asset_ledger.py", self.manifest, *params, "--json"],
            text=True, input=stdin, capture_output=True, timeout=10,
        )
        self.assertEqual(ran.returncode, expected, ran.stdout + ran.stderr)
        self.assertFalse(ran.stderr)
        self.assertNotIn(str(self.root), ran.stdout)
        result = json.loads(ran.stdout)
        self.assertEqual(result["ok"], expected == 0)
        return result

    def test_inventory_and_transitive_impact(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        report = self.call("--impact", "palette")
        self.assertEqual(report["summary"], {
            "records": 6, "listed_files": 3, "read_files": 3,
            "logical_bytes_read": 28, "unique_content_bytes": 21,
        })
        self.assertEqual(report["impact"]["direct"], ["outro", "swatch"])
        self.assertEqual(report["impact"]["indirect"], ["intro", "master"])
        self.assertEqual([d["ids"] for d in report["duplicate_candidates"]], [["palette", "reference"]])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertEqual(report, ledger.audit(self.manifest, impact="palette"))
        self.assertEqual(self.call("--impact", "master")["impact"]["indirect"], [])
        self.call("--impact", "unknown", expected=1)

    def test_order_independent_and_no_directory_scan(self):
        before = ledger.audit(self.manifest)
        self.assets.reverse()
        for row in self.assets:
            row["depends_on"].reverse()
        self.save()
        (self.files / "unlisted").write_text("Ignored", encoding="utf-8")
        real_regular = ledger.regular
        with (patch.object(ledger, "regular", wraps=real_regular) as reads,
              patch.object(os, "listdir", side_effect=AssertionError),
              patch.object(os, "scandir", side_effect=AssertionError)):
            after = ledger.audit(self.manifest)
        self.assertEqual(before, after)
        self.assertEqual(["/".join(call.args[1]) for call in reads.call_args_list],
                         ["ledger.json", "palette.txt", "reference.txt", "work/swatch.txt"])

    def test_size_hash_and_missing_dependency(self):
        (self.files / "palette.txt").write_text("0066cc\n", encoding="utf-8")
        (self.files / "reference.txt").write_text("changed size", encoding="utf-8")
        self.assets[2]["path"] = "work/new.txt"
        self.assets[3]["depends_on"] = ["missing"]
        self.save()
        result = self.call(expected=1)
        self.assertFalse(result["integrity_ok"])
        self.assertEqual([item["code"] for item in result["errors"]],
                         ["missing_dependency", "sha256_mismatch", "bytes_mismatch",
                          "sha256_mismatch", "missing_file"])
        self.assertFalse(result["duplicate_candidates"])
        self.assertEqual(result["summary"]["read_files"], 2)

    def test_reviews_and_unpinned_file(self):
        self.assets[0]["source"]["status"] = "pending"
        self.assets[0]["rights"]["status"] = "pending"
        self.assets[3]["rights"]["status"] = "restricted"
        del self.assets[0]["sha256"], self.assets[0]["bytes"]
        self.save()
        report = self.call(expected=1)
        self.assertTrue(report["integrity_ok"])
        self.assertEqual([v["code"] for v in report["reviews"]],
                         ["rights_restricted", "source_pending", "rights_pending", "baseline_pending"])
        self.assertEqual(report["files"][0]["sha256"], sample()["assets"][0]["sha256"])
        self.assertIsNone(report["files"][0]["matches"])
        self.assertEqual(json.loads(self.manifest.read_text()), self.data)

    def test_public_mapping_file_or_pipe(self):
        self.assets[0]["public_id"] = self.assets[1]["public_id"] = "demo-source"
        self.save()
        expected = {"public_id": "demo-source", "ids": ["palette", "reference"], "status": "found"}
        self.assertEqual(self.call(expected=1)["reviews"][0]["code"], "public_unchecked")
        catalogue = self.root / "catalogue.json"
        text = json.dumps({"version": 1, "items": [{"id": "demo-source"}]})
        catalogue.write_text(text, encoding="utf-8")
        matched = self.call("--catalog", catalogue)
        self.assertEqual(matched, self.call("--catalog", "-", stdin=text))
        self.assertEqual(matched["public_links"], [expected])
        failure = self.call("--catalog", "-", expected=1, stdin='{"version":1,"items":[]}')
        self.assertEqual(failure["errors"][0]["code"], "public_missing")
        self.call("--catalog", "-", expected=1,
                  stdin='{"version":1,"items":[{"id":"dup"},{"id":"dup"}]}')

    def test_multiple_cycles_without_incidental_nodes(self):
        self.assets[2]["depends_on"] = ["intro", "palette"]
        self.assets[3]["depends_on"] = ["swatch"]
        self.assets[4]["depends_on"] = ["outro"]
        self.save()
        result = self.call("--impact", "intro", expected=1)
        self.assertEqual(result["errors"], [{"code": "cycle", "ids": ["intro", "swatch"]},
                                            {"code": "cycle", "ids": ["outro"]}])
        self.assertEqual(result["impact"]["direct"], ["master", "swatch"])
        self.assertEqual(result["impact"]["indirect"], [])

    def test_deep_graph(self):
        self.assets[:] = self.assets[:1]
        for i in range(1250):
            row = deepcopy(sample()["assets"][3])
            row.update(id=f"step-{i}", depends_on=[self.assets[-1]["id"]])
            self.assets.append(row)
        self.save()
        result = ledger.audit(self.manifest, impact="palette")
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["impact"]["indirect"]), 1249)

    def test_schema_definitions_and_invalid_structure(self):
        schema = json.loads((TOOL / "manifest.schema.json").read_text())
        self.assertEqual(schema["properties"]["version"]["const"], self.data["version"])
        self.assertEqual(set(schema["required"]), set(self.data))
        for change in ({"kind": "invalid"}, {"id": "intro"}, {"id": "bad id"},
                       {"depends_on": ["intro"]}, {"public_id": "Noncanonical"},
                       {"sha256": "0000"}, {"bytes": True}, {"source": None},
                       {"notes": "unsupported"}, {"rights": {"status": "reviewed", "note": " "}},
                       {"path": "reference.txt"}):
            with self.subTest(change=change), self.assertRaises(ledger.LedgerError):
                doc = sample()
                doc["assets"][0].update(change)
                ledger.index(doc)
        for field in ("source", "rights", "path", "depends_on", "id"):
            with self.subTest(field=field), self.assertRaises(ledger.LedgerError):
                doc = sample()
                del doc["assets"][0][field]
                ledger.index(doc)
        for text in ('[]', 'broken', '{"version":1,"version":1}', '{"version":true}'):
            self.manifest.write_text(text, encoding="utf-8")
            self.call(expected=1)

    def test_paths_rejected_before_reading_assets(self):
        schema = json.loads((TOOL / "manifest.schema.json").read_text())
        pattern = schema["$defs"]["path"]["pattern"]
        for name in ("./input", "../x", "/outside", "", "sub/..", "x//y", "in/./x", "sub/../path",
                     "obj\\bad", "file:remote", "x\0y", "bad\ntest"):
            self.assertFalse(re.fullmatch(pattern, name))
            self.assets[0]["path"] = name
            self.save()
            with self.subTest(name=name), patch.object(ledger, "measure", side_effect=AssertionError):
                with self.assertRaises(ledger.LedgerError):
                    ledger.audit(self.manifest)
        self.assets[0]["path"] = "palette.txt"
        self.data["root"] = "../outside"
        self.save()
        self.call(expected=1)

    def test_symlinks_manifest_root_catalogue_folder_and_file(self):
        alias = self.root / "alias.json"
        alias.symlink_to(self.manifest)
        with self.assertRaises(ledger.LedgerError):
            ledger.audit(alias)
        with self.assertRaises(ledger.LedgerError):
            ledger.audit(self.manifest, catalog=alias)
        (self.root / "alias").symlink_to(self.files)
        self.data["root"] = "alias"
        self.save()
        self.call(expected=1)
        self.data["root"] = "files"
        (self.files / "shortcut").symlink_to(self.files / "work")
        (self.files / "alias").symlink_to(self.files / "palette.txt")
        self.assets[0]["path"] = "alias"
        self.assets[2]["path"] = "shortcut/swatch.txt"
        self.save()
        result = self.call(expected=1)
        self.assertEqual([e["code"] for e in result["errors"]], ["unsafe_or_unreadable"] * 2)
        self.assertEqual(result["summary"]["read_files"], 1)

    def test_reject_fifo_and_directory_without_reading_contents(self):
        os.mkfifo(self.files / "pipe")
        self.assets[0]["path"] = "pipe"
        self.assets[1]["path"] = "work"
        self.save()
        result = self.call(expected=1)
        self.assertEqual(result["summary"]["read_files"], 1)
        self.assertTrue(all(e["code"] == "unsafe_or_unreadable" for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
