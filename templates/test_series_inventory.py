"""Exercise the series inventory on disposable copies, with no project or media dependencies."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent / "tools/asset-ledger/asset_ledger.py"
EPISODE = "Make/S01/EP001"
SHOT = EPISODE + "/Sequences/SQ010/Shots/SH0010"
UNIT = "S01_EP001_SQ010_SH0010"
DRAFT = SHOT + "/Processing/v001"
RELEASE = SHOT + "/Finished/v001"
STATUS = SHOT + "/Studio/status.json"
TRACKS = EPISODE + "/Editing/timeline.json"
EDITION = UNIT + ".Finished.v001"
NOTE = {"status": "reviewed", "note": "Synthetic test data only."}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Inventory(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="a-")
        self.addCleanup(area.cleanup)
        self.root = shutil.copytree(HERE / "series-project", Path(area.name).resolve() / "Show",
                                    symlinks=True)

    def read(self, name):
        return json.loads((self.root / name).read_text(encoding="utf-8"))

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())

    def update(self, name, **changes):
        self.put(name, self.read(name) | changes)

    def command(self, *args, expected=0):
        result = subprocess.run([sys.executable, "-B", *args], cwd=self.root, text=True,
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode, expected, (result.stderr, result.stdout))
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def check(self, *args):
        return json.loads(self.command("Tools/check.py", "--json", *args))

    def invalid(self, *args):
        error = json.loads(self.command("Tools/check.py", "--json", *args, expected=1))
        self.assertEqual(set(error), {"ok", "error"})
        self.assertFalse(error["ok"])
        return error["error"]

    def inputs(self):
        rows = []
        for key, parent, rebuild in (("base", None, None), ("layer", "base", True),
                                     ("paint", "layer", True), ("spare", "base", True),
                                     ("manual", "base", False), ("unknown", "base", None)):
            data = b"matching" if key in ("spare", "paint") else key.encode()
            path = f"Materials/Text/{key}-v1/sample.txt"
            self.put(path, data)
            row = dict(id=key, kind="derived" if parent else "original", version="1", path=path,
                       depends_on=[parent] if parent else [], bytes=len(data), sha256=sha(data),
                       source=NOTE, rights=NOTE)
            if rebuild is not None:
                row["rebuildable"] = rebuild
            rows.append(row)
        self.put("Studio/assets.json", rows)
        return {r["id"]: {k: r[k] for k in ("version", "path", "depends_on", "sha256")}
                for r in rows[:3]}

    def ready(self):
        self.put(DRAFT + "/assets.json", self.inputs())
        self.put("Tools/test.txt", b"tiny")
        self.put("Tools/helper.txt", b"support")
        programs = {"test-v1": dict(id="test-v1", version="1", path="Tools/test.txt",
                                     sha256=sha(b"tiny"), helpers={"Tools/helper.txt": sha(b"support")},
                                     environment={"runtime": "inert"}, command="Illustrative text only")}
        self.put("Studio/tools.json", programs)
        self.put(DRAFT + "/tools.json", programs)
        self.update(DRAFT + "/manifest.json", frames=1, size=[2, 2], fps=[24, 1], output="Output/one.bin")
        self.put(DRAFT + "/Build/recipe.json", dict(state="ready", decision="Use a synthetic sample",
                                                    steps=["Write test bytes"], acceptance=["Check bytes"]))
        self.put(DRAFT + "/Build/edit/source.txt", b"editable")
        self.put(DRAFT + "/Output/one.bin", b"one")

    def release(self):
        self.ready()
        names = ["manifest.json", "assets.json", "tools.json", "Build/recipe.json", "Build/edit/source.txt"]
        locks = {name: sha((self.root / DRAFT / name).read_bytes()) for name in names}
        self.assertEqual(self.check("--locks", DRAFT), {"locks": locks})
        report = dict(review="approved", approval_ref="Synthetic test fixture. No actual approval.",
                      locks=locks, outputs={"Output/one.bin": sha(b"one")})
        self.put(DRAFT + "/Reports/release.json", report)
        for name in names + ["Output/one.bin"]:
            self.put(RELEASE + "/" + name, (self.root / DRAFT / name).read_bytes())
        self.put(RELEASE + "/report.json", report)
        self.update(STATUS, Finished=["v001"], selected="v001")

    def clone_shot(self):
        new = SHOT[:-2] + "20"
        key = UNIT[:-2] + "20"
        shutil.copytree(self.root / SHOT, self.root / new)
        self.update(new + "/Studio/status.json", id=key)
        self.update(new + "/Processing/v001/manifest.json", unit=key)
        project = self.read("Studio/project.json")
        project["units"].append(dict(id=key, kind="shot", path=new))
        self.put("Studio/project.json", project)
        return key

    def test_blank_read_only(self):
        def snapshot():
            return {p.relative_to(self.root): (p.stat().st_mtime_ns, sha(p.read_bytes()))
                    for p in self.root.rglob("*") if p.is_file()}
        initial = snapshot()
        self.assertIn("Inventory OK", self.command("Tools/check.py"))
        summary = self.check()
        self.assertEqual(summary["units"], dict(season=1, episode=1, sequence=1, shot=1))
        self.assertFalse(summary["versions"]["Finished"])
        self.assertTrue(summary["incomplete"])
        self.assertEqual(summary, self.check())
        self.invalid("--ledger")
        self.invalid("--locks", DRAFT)
        self.invalid("--locks", "../other")
        self.assertEqual(self.check("--cache-report")["logical_bytes"], 0)
        self.assertEqual(initial, snapshot())

    def test_shared_across_shots_then_held(self):
        pins = self.inputs()
        self.put(DRAFT + "/assets.json", pins)
        other = self.clone_shot()
        self.put(DRAFT + "/assets.json", {})
        summary = self.check()
        self.assertEqual(summary["users"]["paint"], [other + ".Processing.v001"])
        self.assertEqual(summary["protected"], ["base", "layer", "manual", "paint", "unknown"])
        self.assertEqual(summary["review_candidates"], ["spare"])
        self.assertEqual(summary["indirect"], ["base", "layer"])
        self.assertEqual(summary["duplicate_content"][0]["ids"], ["paint", "spare"])
        self.put(DRAFT.replace("SH0010", "SH0020") + "/assets.json", {})
        self.assertEqual(self.check()["review_candidates"], ["paint", "spare"])
        self.put("Archive/holds.json", ["paint"])
        protected = self.check()
        self.assertEqual(protected["review_candidates"], ["spare"])
        self.assertEqual(protected["indirect"], ["base", "layer"])
        self.assertEqual(protected["holds"], ["paint"])
        self.assertEqual(protected["users"]["paint"], [])
        self.assertEqual(protected["users"]["unknown"], [])
        self.put("Archive/holds.json", ["missing"])
        self.invalid("--ledger")

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "asset-ledger requires POSIX")
    def test_actual_ledger_with_empty_plan_and_protected_materials(self):
        self.inputs()
        self.put("Archive/holds.json", ["paint"])
        self.put("ledger.json", self.check("--ledger"))
        checked = json.loads(self.command(str(LEDGER), "ledger.json", "--impact", "base", "--json"))
        self.assertTrue(checked["ok"])
        self.assertEqual(checked["summary"]["read_files"], 6)
        self.assertEqual(checked["summary"]["records"], 8)
        self.assertIn("Archive.holds", checked["impact"]["indirect"])
        users = {row["id"]: row["consumers"] for row in checked["nodes"]}
        self.assertEqual(users["unknown"], ["Archive.nonrebuildable"])
        self.assertEqual(users["manual"], ["Archive.nonrebuildable"])
        self.assertEqual(users["spare"], [])

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "asset-ledger requires POSIX")
    def test_ledger_tracks_release_and_edit(self):
        self.release()
        clip = {"unit": UNIT, "version": "v001"}
        self.put(TRACKS, {"tracks": [{"id": "picture", "clips": [clip, clip]}]})
        self.put("ledger.json", self.check("--ledger"))
        result = json.loads(self.command(str(LEDGER), "ledger.json", "--impact", "paint", "--json"))
        self.assertTrue(result["ok"])
        self.assertEqual(result["impact"]["direct"], [EDITION, UNIT + ".Processing.v001"])
        self.assertEqual(result["impact"]["indirect"], ["S01_EP001.Editing"])

    def test_reports_timeline_and_unselected_release(self):
        self.release()
        self.put("Studio/timeline.json", {"episodes": ["S01_EP001"]})
        clip = {"unit": UNIT, "version": "v001"}
        self.put(TRACKS, {"tracks": [{"id": "picture", "clips": [clip, clip]}]})
        summary = self.check()
        self.assertEqual(summary["users"][EDITION], ["S01_EP001.Editing"])
        self.assertEqual(summary["users"]["paint"], [EDITION, UNIT + ".Processing.v001"])
        self.assertEqual(summary["incomplete"], [])
        self.invalid("--locks", RELEASE)
        self.update(STATUS, selected=None, Processing=[])
        shutil.rmtree(self.root / SHOT / "Processing")
        self.assertEqual(self.check()["users"]["paint"], [EDITION])
        self.put(TRACKS, {"tracks": []})
        self.assertNotIn("paint", self.check()["review_candidates"])
        (self.root / RELEASE / "Output/one.bin").unlink()
        self.assertIn("restore", self.check()["incomplete"][0])
        self.put(RELEASE + "/Output/one.bin", b"bad")
        self.invalid()

    def test_require_outputs_ignores_unfinished_drafts(self):
        self.assertEqual(self.check("--require-outputs")["versions"]["Finished"], [])
        self.ready()
        (self.root / DRAFT / "Output/one.bin").unlink()
        summary = self.check("--require-outputs")
        self.assertTrue(summary["ok"])
        self.assertIn("output pending", summary["incomplete"][0])

    def test_require_outputs_checks_unselected_release_with_another_blank_shot(self):
        self.clone_shot()
        self.release()
        self.update(STATUS, selected=None)
        report = self.read(RELEASE + "/report.json")
        alt = "Output/alt/two.bin"
        report["outputs"][alt] = sha(b"two")
        for folder, name in ((DRAFT, "Reports/release.json"), (RELEASE, "report.json")):
            self.put(folder + "/" + alt, b"two")
            self.put(folder + "/" + name, report)
        summary = self.check("--require-outputs")
        self.assertEqual(summary["versions"]["Finished"], [EDITION])
        self.assertEqual(len(summary["incomplete"]), 1)
        self.assertIn("planning", summary["incomplete"][0])
        for name in (alt, "Output/one.bin"):
            path = self.root / RELEASE / name
            previous = path.read_bytes()
            path.unlink()
            self.assertIn(name, self.invalid("--require-outputs"))
            self.command("Tools/check.py", "--require-outputs", expected=1)
            self.assertFalse(path.exists())
            self.assertTrue(any(name in note for note in self.check()["incomplete"]))
            path.write_bytes(previous)
        self.assertIn("Inventory OK", self.command("Tools/check.py", "--require-outputs"))

    def test_isolated_load_and_output_checks(self):
        self.release()
        shutil.rmtree(self.root / "Studio")
        shutil.rmtree(self.root / SHOT / "Processing")
        program = ("import runpy; checker=runpy.run_path('Tools/check.py'); "
                   "loader=checker['load_version']; "
                   f"\ntry: assert loader('{RELEASE}')[0]['unit']=='{UNIT}'"
                   "\nexcept ValueError: raise SystemExit(1)")
        self.command("-c", program)
        shutil.rmtree(self.root / RELEASE / "Output")
        self.command("-c", program)
        self.put(RELEASE + "/Output/no.bin", b"other")
        self.command("-c", program, expected=1)
        (self.root / RELEASE / "Output/no.bin").unlink()
        self.put(RELEASE + "/Build/edit/source.txt", b"drift")
        self.command("-c", program, expected=1)

    def test_project_registry_and_version_placement(self):
        for folder in ("Make/S01/Finished", EPISODE + "/Studio/Processing",
                       EPISODE + "/Processing", SHOT + "/Processing/v002",
                       SHOT + "/Finished/v001", SHOT + "/v001", DRAFT + "/v001",
                       "Make/S02", EPISODE + "/Sequences/SQ020", SHOT[:-2] + "20"):
            with self.subTest(folder=folder):
                (self.root / folder).mkdir()
                self.invalid()
                (self.root / folder).rmdir()
        self.update(STATUS, Processing=["v001", "v001"])
        self.invalid()
        self.update(STATUS, Processing=["v001"], selected="v001")
        self.invalid()
        self.update(STATUS, selected=None)
        self.update(EPISODE + "/Studio/status.json", Finished=[])
        self.invalid()

    def test_bad_identifiers_and_status(self):
        document = self.read("Studio/project.json")
        for key in (UNIT.replace("S01", "S00"), UNIT.replace("EP001", "EP1"), UNIT + "_SH0010",
                    UNIT.replace("SH0010", "SH0000"), UNIT.lower()):
            with self.subTest(key=key):
                document["units"][-1]["id"] = key
                self.put("Studio/project.json", document)
                self.invalid()
        document["units"][-1]["id"] = UNIT
        self.put("Studio/project.json", document)
        self.update(STATUS, id=UNIT + "0")
        self.invalid()
        self.update(STATUS, id=UNIT)
        self.update(DRAFT + "/manifest.json", version="v002")
        self.invalid()

    def test_cross_episode_and_unreleased_references(self):
        cut = {"tracks": [{"id": "t", "clips": [{"unit": UNIT, "version": "v001"}]}]}
        self.put(TRACKS, cut)
        self.invalid()
        self.put(TRACKS, {"tracks": []})
        self.release()
        self.put(TRACKS, cut)
        self.check()
        episode = EPISODE + "0"
        shutil.copytree(self.root / EPISODE / "Editing", self.root / episode / "Editing")
        (self.root / episode / "Sequences").mkdir()
        (self.root / episode / "Delivery").mkdir()
        self.put(episode + "/Studio/status.json", dict(id="S01_EP0010", kind="episode"))
        project = self.read("Studio/project.json")
        project["units"].append(dict(id="S01_EP0010", kind="episode", path=episode))
        self.put("Studio/project.json", project)
        self.invalid()
        self.put(episode + "/Editing/timeline.json", {"tracks": []})
        self.check()
        self.put("Studio/timeline.json", {"episodes": ["S02_EP001"]})
        self.invalid()

    def test_dependency_cycles_missing_pins_and_pin_drift(self):
        pins = self.inputs()
        rows = self.read("Studio/assets.json")
        self.put(DRAFT + "/assets.json", {"paint": pins["paint"]})
        self.invalid()
        self.put(DRAFT + "/assets.json", pins | {"paint": pins["paint"] | {"version": "2"}})
        self.invalid()
        self.put(DRAFT + "/assets.json", {})
        for dep in ("paint", "missing"):
            rows[1]["depends_on"] = [dep]
            self.put("Studio/assets.json", rows)
            self.invalid()
        rows[1]["depends_on"] = ["base"]
        for field, value in (("rights", {"status": "pending", "note": "test"}), ("bytes", 0),
                             ("rebuildable", "yes"), ("path", "Materials/../test/data")):
            self.put("Studio/assets.json", [rows[0] | {field: value}, *rows[1:]])
            self.invalid()

    def test_asset_aliases_and_reserved_names(self):
        self.inputs()
        rows = self.read("Studio/assets.json")
        for changes in ({"id": "Archive.holds"}, {"id": UNIT + ".Processing.v001"},
                        {"id": "base"}, {"path": rows[2]["path"]}):
            self.put("Studio/assets.json", rows[:3] + [rows[3] | changes] + rows[4:])
            self.invalid("--ledger")
        alias = rows[2]["path"].replace("paint-v1", "PAINT-V1")
        self.put("Studio/assets.json", rows[:3] + [rows[3] | {"path": alias}] + rows[4:])
        self.invalid()

    def test_tool_helper_and_recipe_drift(self):
        self.ready()
        self.assertTrue(self.check()["ok"])
        programs = self.read("Studio/tools.json")
        programs["test-v1"]["environment"]["flag"] = True
        self.put("Studio/tools.json", programs)
        self.put(DRAFT + "/tools.json", programs)
        programs["test-v1"]["environment"]["flag"] = 1
        self.put(DRAFT + "/tools.json", programs)
        self.invalid()
        self.put(DRAFT + "/tools.json", self.read("Studio/tools.json"))
        for name, data in (("Tools/helper.txt", b"altered"), ("Tools/test.txt", b"altered"),
                           ("Studio/tools.json", {}), (DRAFT + "/tools.json", {})):
            initial = (self.root / name).read_bytes()
            self.put(name, data)
            self.invalid()
            self.put(name, initial)
        path = DRAFT + "/Build/recipe.json"
        before = self.read(path)
        for change in (dict(decision=" "), dict(steps=[]), dict(acceptance=[""]), dict(state="approved")):
            self.put(path, before | change)
            self.invalid()

    def test_frames_sizes_output_and_children(self):
        self.ready()
        (self.root / DRAFT / "Output/directory").mkdir()
        path = DRAFT + "/manifest.json"
        before = self.read(path)
        for change in (dict(frames=True), dict(frames=0), dict(fps=[24, 0]), dict(size=[None, 2]),
                       dict(output="Output/../../file"), dict(output="/tmp/name"),
                       dict(output="Output/directory"), dict(output="Output\\file"),
                       dict(output="Output//file"), dict(children=[UNIT])):
            self.put(path, before | change)
            self.invalid("--locks", DRAFT)

    def test_approval_and_build_locks(self):
        self.release()
        report = RELEASE + "/report.json"
        initial = self.read(report)
        for change in (dict(review="pending"), dict(approval_ref="  "), dict(locks={}),
                       dict(outputs={}), dict(approval_ref="different from draft")):
            self.put(report, initial | change)
            self.invalid()
        self.put(report, initial)
        (self.root / DRAFT / "Reports/release.json").unlink()
        self.invalid()
        self.put(DRAFT + "/Reports/release.json", initial)
        self.assertTrue(self.check()["ok"])
        self.put(RELEASE + "/Build/untracked.txt", b"additional")
        self.invalid()
        (self.root / RELEASE / "Build/untracked.txt").unlink()
        self.put(DRAFT + "/Build/edit/source.txt", b"changed")
        self.invalid()
        self.invalid("--locks", DRAFT)

    def test_relock_is_only_a_preview(self):
        self.ready()
        path = DRAFT + "/Reports/release.json"
        initial = dict(review="approved", approval_ref="Synthetic fixture only",
                       outputs={"Output/one.bin": sha(b"one")}, **self.check("--locks", DRAFT))
        self.put(path, initial)
        self.put(DRAFT + "/Build/other.txt", b"another")
        self.invalid()
        self.assertEqual(self.check("--locks", DRAFT)["locks"]["Build/other.txt"], sha(b"another"))
        self.assertEqual(self.read(path), initial)
        self.invalid("--ledger")

    def test_cache_scope_and_links(self):
        self.put(EPISODE + "/Editing/Cache/a", b"1234")
        self.put(DRAFT + "/Cache/Renders/frame", b"123")
        self.put(DRAFT + "/Cache/Proxies/.DS_Store", b"1")
        self.put(EPISODE + "/Delivery/Finished/v001/unmanaged", b"none")
        self.put(EPISODE + "/Editing/Project/Processing/v001/unmanaged", b"none")
        self.assertEqual(self.check("--cache-report")["logical_bytes"], 7)
        link = self.root / DRAFT / "Cache/Renders/link"
        try:
            link.symlink_to(self.root / DRAFT / "Cache/Renders/frame")
        except OSError:
            self.skipTest("symlinks unavailable")
        self.check()  # inventory never descends into cache payloads
        self.invalid("--cache-report")
        (self.root / DRAFT / "Build/indirect").symlink_to(self.root / "Studio", target_is_directory=True)
        self.invalid()

    def test_duplicate_keys_and_special_files(self):
        self.put("Studio/tools.json", b'{"tool":{}, "tool":{}}')
        self.invalid()
        self.put("Studio/tools.json", {})
        target = self.root / DRAFT / "Build/duplicate"
        os.link(self.root / DRAFT / "Build/recipe.json", target)
        self.invalid()
        target.unlink()
        if hasattr(os, "mkfifo"):
            os.mkfifo(target)
            self.invalid()

    def test_checker_does_not_load_neighbor_modules(self):
        self.put("Tools/json.py", b"raise RuntimeError('must not run')\n")
        self.assertTrue(self.check()["ok"])


if __name__ == "__main__":
    unittest.main()
