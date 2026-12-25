"""Review edit-only dependencies using the existing isolated inventory fixture."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

if __package__:
    from . import test_series_inventory as fixtures
else:
    import test_series_inventory as fixtures

ONE, TWO = "S01_EP001", "S01_EP002"
PENDING = "Archive.pending-edits"


def edit(episode=ONE):
    return "Make/" + episode.replace("_", "/") + "/Editing/"


class EditingTests(unittest.TestCase):
    def setUp(self):
        self.case = fixtures.Inventory()
        self.addCleanup(self.case.doCleanups)
        self.case.setUp()

    def pins(self, *ids):
        rows = self.case.read("Studio/assets.json")
        return {row["id"]: {field: row[field] for field in ("version", "path", "sha256", "depends_on")}
                for row in rows if row["id"] in ids}

    def review(self, episode=ONE):
        # Simulate the human save only after inspecting the read-only proposal.
        data = self.case.check("--edit-locks", episode)
        self.assertEqual(set(data), {"state", "files", "unresolved"})
        self.assertEqual(data["state"], "reviewed")
        self.assertEqual(data["unresolved"], [])
        self.assertTrue({"assets.json", "timeline.json"} <= data["files"].keys())
        self.case.put(edit(episode) + "inventory.json", data)
        return data

    def pending(self, *episodes):
        report = self.case.check("--require-outputs")
        self.assertEqual(report["pending_edits"], list(episodes))
        if episodes:
            self.assertEqual(report["review_candidates"], [])
        return report

    def test_unstarted_marker_is_explicit_on_first_and_new_episodes(self):
        self.case.inputs()
        self.case.command("Tools/add_shot.py", TWO + "_SQ010_SH0010")
        for episode in (ONE, TWO):
            path = self.case.root / edit(episode) / "inventory.json"
            self.assertEqual(path.read_bytes(), b'{\n  "state": "unstarted"\n}\n')
        self.assertEqual(self.pending()["review_candidates"], ["paint", "spare"])
        self.case.put(edit(ONE) + "Cache/preview.tmp", b"clip")
        self.pending()
        self.case.put(edit(TWO) + "timeline.json", {"tracks": [{"id": "picture", "clips": []}]})
        self.pending(TWO)
        self.case.put(edit(ONE) + "assets.json", {})
        self.pending(ONE, TWO)
        self.review(ONE)
        self.pending(TWO)
        self.case.put(edit(TWO) + "assets.json", {})
        self.review(TWO)
        self.assertEqual(self.pending()["review_candidates"], ["paint", "spare"])

    def test_missing_legacy_inventory_or_no_asset_declaration_cannot_clear_review(self):
        self.case.release()
        path = self.case.root / edit() / "inventory.json"
        path.unlink()
        self.assertEqual(self.pending(ONE)["incomplete"], [])
        self.assertIn("assets.json", self.case.invalid("--edit-locks", ONE))
        self.case.put(edit() + "assets.json", {})
        self.pending(ONE)
        data = self.review()
        self.assertEqual(self.pending()["review_candidates"], ["spare"])
        (self.case.root / edit() / "assets.json").unlink()
        del data["files"]["assets.json"]
        self.case.put(edit() + "inventory.json", data)
        self.pending(ONE)
        self.case.invalid("--edit-locks", "S01_EP999")
        self.case.invalid("--edit-locks", "../S01_EP001")

    def test_opaque_edit_file_suppresses_candidates_without_claiming_consumers(self):
        self.case.release()
        self.assertEqual(self.pending()["review_candidates"], ["spare"])
        self.case.put(edit() + "Project/edit.xml", b"<asset ref='spare'/>")
        pending = self.pending(ONE)
        self.assertEqual(pending["incomplete"], [])
        self.assertEqual(pending["users"]["spare"], [])
        self.assertIn("spare", pending["protected"])
        self.assertEqual(pending["holds"], [])
        self.assertIn('pending_edits: ["S01_EP001"]', self.case.command("Tools/check.py"))
        self.case.put(edit() + "assets.json", self.pins("base", "spare"))
        pending = self.pending(ONE)
        self.assertEqual(pending["users"]["spare"], [ONE + ".Editing"])
        self.assertIn(ONE + ".Editing", pending["users"]["base"])
        self.review()
        self.assertEqual(self.pending()["review_candidates"], [])

    def test_duplicate_clip_and_shared_derived_pins_form_one_edit_node(self):
        self.case.release()
        clip = {"unit": fixtures.UNIT, "version": "v001"}
        self.case.put(fixtures.TRACKS, {"tracks": [{"id": "picture", "clips": [clip, clip]}]})
        self.case.put(edit() + "assets.json", self.pins("base", "layer", "paint", "spare"))
        self.case.put(edit() + "tools.json", self.case.read("Studio/tools.json"))
        self.review()
        report = self.pending()
        self.assertEqual(report["users"][fixtures.EDITION], [ONE + ".Editing"])
        nodes = {row["id"]: row for row in self.case.check("--ledger")["assets"]}
        self.assertEqual(nodes[ONE + ".Editing"]["depends_on"],
                         sorted(["base", "layer", "paint", "spare", fixtures.EDITION]))
        self.assertNotIn(PENDING, nodes)

    def test_two_edits_no_clips_last_unpin_and_archive_hold(self):
        self.case.release()
        self.case.command("Tools/add_shot.py", TWO + "_SQ010_SH0010")
        for episode in (ONE, TWO):
            self.case.put(edit(episode) + "assets.json", self.pins("base", "spare"))
            self.review(episode)
        first, second = ONE + ".Editing", TWO + ".Editing"
        self.assertEqual(self.pending()["users"]["spare"], [first, second])
        self.case.put(edit(ONE) + "assets.json", {})
        self.assertEqual(self.pending(ONE)["users"]["spare"], [second])
        self.review(ONE)
        self.assertEqual(self.pending()["users"]["spare"], [second])
        self.assertIn("spare", self.pending()["protected"])
        self.case.put(edit(TWO) + "assets.json", {})
        self.assertEqual(self.pending(TWO)["users"]["spare"], [])
        self.review(TWO)
        self.assertEqual(self.pending()["review_candidates"], ["spare"])
        self.case.put("Archive/holds.json", ["spare"])
        final = self.pending()
        self.assertEqual(final["holds"], ["spare"])
        self.assertEqual(final["users"]["spare"], [])
        self.assertEqual(final["review_candidates"], [])
        self.assertTrue((self.case.root / self.pins("spare")["spare"]["path"]).is_file())

    def test_noncache_paths_and_contents_are_locked_including_nested_cache(self):
        self.case.inputs()
        self.case.put(edit() + "assets.json", {})
        sources = ("Audio/voice", "Color/grade", "Subtitles/音声.srt", "Project/cut",
                   "Project/Cache/input", "Project/inventory.json", "README.md", "new.bin")
        for name in sources:
            self.case.put(edit() + name, b"source")
        self.case.put(edit() + "Cache/temp", b"temporary")
        self.case.put(edit() + "Project/.DS_Store", b"finder")
        data = self.review()
        self.assertEqual(set(data["files"]), set(sources) | {"timeline.json", "assets.json"})
        for name in sources:
            self.assertEqual(data["files"][name], fixtures.sha(b"source"))
        self.case.put(edit() + "Cache/other", b"cache")
        self.pending()
        original = self.case.root / edit() / "Project/cut"
        moved = original.rename(original.with_name("renamed"))
        self.pending(ONE)
        moved.rename(original)
        original.unlink()
        self.pending(ONE)
        original.write_bytes(b"source")
        self.pending()
        original.write_bytes(b"change")
        self.pending(ONE)
        self.review()
        self.case.put(edit() + "Audio/new.wav", b"new")
        self.pending(ONE)
        self.review()
        self.case.put(edit() + "tools.json", {})
        self.pending(ONE)
        self.review()
        self.case.put(fixtures.TRACKS, {"tracks": [{"id": "music", "clips": []}]})
        self.pending(ONE)

    def test_locks_read_only_and_unresolved_references_survive_refresh(self):
        self.case.release()
        self.case.put(edit() + "assets.json", {})
        data = self.review()
        data["unresolved"] = ["Missing original for title music", "未核对的配音"]
        self.case.put(edit() + "inventory.json", data)
        self.pending(ONE)
        self.case.put(edit() + "Project/change", b"edit")
        def snapshot():
            return {p: (p.stat().st_mtime_ns, fixtures.sha(p.read_bytes()))
                    for p in self.case.root.rglob("*") if p.is_file()}
        before = snapshot()
        proc = subprocess.run([sys.executable, "-B", "Tools/check.py", "--edit-locks", ONE],
                              cwd=self.case.root, capture_output=True, text=True, timeout=20, check=True)
        self.assertIn("unresolved", proc.stderr)
        proposal = json.loads(proc.stdout)
        self.assertEqual(proposal, self.case.check("--edit-locks", ONE))
        self.assertEqual(proposal["unresolved"], data["unresolved"])
        self.assertIn("Project/change", proposal["files"])
        self.assertEqual(snapshot(), before)
        self.case.put(edit() + "inventory.json", proposal)
        self.pending(ONE)
        self.case.put(edit() + "inventory.json", proposal | {"unresolved": []})
        self.assertEqual(self.pending()["review_candidates"], ["spare"])

    def test_missing_upstream_or_stale_asset_and_tool_pins_stop_inspection(self):
        self.case.ready()
        self.case.put(edit() + "assets.json", self.pins("paint", "layer"))
        self.assertIn("missing asset dependency", self.case.invalid())
        self.case.invalid("--edit-locks", ONE)
        pins = self.pins("base", "layer", "paint")
        self.case.put(edit() + "assets.json", pins | {"layer": pins["layer"] | {"version": "2"}})
        self.assertIn("asset pin mismatch", self.case.invalid("--ledger"))
        self.case.put(edit() + "assets.json", pins)
        programs = self.case.read("Studio/tools.json")
        self.case.put(edit() + "tools.json", programs)
        self.review()
        programs["test-v1"]["environment"]["runtime"] = "different"
        self.case.put(edit() + "tools.json", programs)
        self.assertIn("tool pin mismatch", self.case.invalid("--require-outputs"))
        self.case.invalid("--edit-locks", ONE)
        self.case.invalid("--ledger")

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "ledger requires POSIX")
    def test_generic_ledger_holds_only_reviewable_orphans_and_keeps_real_edges(self):
        self.case.inputs()
        self.case.put(edit() + "assets.json", self.pins("base", "spare"))
        self.case.put("ledger.json", self.case.check("--ledger"))
        report = json.loads(self.case.command(str(fixtures.LEDGER), "ledger.json", "--json"))
        self.assertTrue(report["ok"])
        nodes = {row["id"]: row for row in report["nodes"]}
        self.assertEqual(nodes[PENDING]["depends_on"], ["paint"])
        self.assertEqual(nodes["spare"]["consumers"], [ONE + ".Editing"])
        self.assertEqual(nodes[ONE + ".Editing"]["depends_on"], ["base", "spare"])
        self.case.put("Archive/holds.json", ["paint"])
        nodes = {row["id"]: row for row in self.case.check("--ledger")["assets"]}
        self.assertNotIn(PENDING, nodes)
        self.assertEqual(nodes["Archive.holds"]["depends_on"], ["paint"])

    @unittest.skipUnless(os.name == "posix", "link privileges vary on Windows")
    def test_linked_edit_input_is_never_followed(self):
        self.case.put(edit() + "assets.json", {})
        link = self.case.root / edit() / "Project/link"
        link.symlink_to(self.case.root / "Studio")
        self.case.invalid("--edit-locks", ONE)
        self.case.invalid()
        link.unlink()
        link.hardlink_to(self.case.root / "Studio/tools.json")
        self.case.invalid()
        link.unlink()
        link.symlink_to(self.case.root / edit() / "Cache")
        self.case.invalid("--ledger")


if __name__ == "__main__":
    unittest.main(verbosity=2)
