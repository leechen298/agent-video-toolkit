"""Test a missing locale, stale review and explicit acknowledgement in a temporary tree."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_languages as sync


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "schemas").mkdir()
        self.paths = [self.root / ("README" + s) for s in sync.SUFFIXES]
        for p, value in zip(self.paths, ("English manual", "使用说明", "使い方")):
            p.write_text(value, encoding="utf-8")
        self.categories = [{"id": "audio", "title": dict(en="Sound", zh="声音", ja="音声")}]
        with_test_docs = patch.multiple(sync, MANUALS=("README.md",), SHARED=(), EXAMPLES={})
        with_test_docs.start()
        self.addCleanup(with_test_docs.stop)
        catalog = patch.object(sync, "load", return_value={"categories": self.categories, "items": []})
        catalog.start()
        self.addCleanup(catalog.stop)

    def test_review_is_explicit_and_never_automatic(self):
        self.assertTrue(sync.check(self.root, reviewed=True)["ok"])
        old = (self.root / sync.LOCK).read_bytes()
        self.paths[0].write_text("Updated manual", encoding="utf-8")
        self.categories[0]["title"]["ja"] = "オーディオ"
        result = sync.check(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["needs_review"], ["categories/audio", "documents/README.md"])
        self.assertEqual(old, (self.root / sync.LOCK).read_bytes())
        self.assertTrue(sync.check(self.root, reviewed=True)["ok"])

    def test_missing_manual_stays_invalid_after_review(self):
        self.paths[2].unlink()
        with self.assertRaisesRegex(ValueError, "README.ja.md"):
            sync.check(self.root, reviewed=True)

    def test_shared_manual(self):
        with self.assertRaisesRegex(ValueError, "Missing language"):
            sync.manual_hashes(self.root, [], ["README.md"])
        self.paths[0].write_text("Tools 工具 ツール", encoding="utf-8")
        self.assertIn("README.md", sync.manual_hashes(self.root, [], ["README.md"]))

    def test_multilingual_example(self):
        path = self.root / "brief.json"
        with patch.object(sync, "EXAMPLES", {"brief.json": "brief"}):
            path.write_text('{"brief":{"en":"Action","zh":"动作","ja":"動作"}}', encoding="utf-8")
            self.assertTrue(sync.check(self.root, reviewed=True)["ok"])
            path.write_text('{"brief":{"en":"Action","zh":"动作"}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing fields"):
                sync.check(self.root, reviewed=True)

    def test_no_duplicate_manual(self):
        self.paths[1].write_bytes(self.paths[0].read_bytes())
        with self.assertRaisesRegex(ValueError, "Identical"):
            sync.check(self.root, reviewed=True)

    def test_incomplete_group(self):
        del self.categories[0]["title"]["ja"]
        with self.assertRaisesRegex(ValueError, "en, zh, ja"):
            sync.check(self.root, reviewed=True)

    def test_missing_or_new_ids_and_parameter_drift(self):
        before = {"format": 1, "categories": {}, "records": {"first":"a"}, "documents": {}}
        after = dict(before, records={"second":"a"})
        self.assertEqual(sync.differences(before, after), ["records/first", "records/second"])
        item = dict(id="tool", title=self.categories[0]["title"], command="example 1")
        self.assertNotEqual(sync.record_hash(item), sync.record_hash(dict(item, command="example 2")))

    def test_never_overwrite_a_symlink(self):
        path = self.root / sync.LOCK
        path.symlink_to(self.paths[0])
        with self.assertRaisesRegex(ValueError, "symlink"):
            sync.check(self.root, reviewed=True)
        self.assertEqual(self.paths[0].read_text(encoding="utf-8"), "English manual")


if __name__ == "__main__":
    unittest.main()
