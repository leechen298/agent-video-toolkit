"""Exercise legacy flags and the optional link in disposable, offline copies."""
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

ROOT = Path(__file__).resolve().parents[1]
START = "templates/new_project.py"
TOOL = "Tools/toolkit.py"
LOCAL = "Studio/toolkit.local.json"
PENDING = "Studio/.toolkit.pending"
LAYOUTS = ("series", "compact")
COLLECTIONS = ("catalog", "tools", "recipes", "benchmarks", "showcase", "production-guide")


def run(cwd, *args, ok=True, env=None):
    # Deliberately omit -B. Even normal invocation must leave the toolkit unchanged.
    environment = os.environ.copy()
    environment.pop("PYTHONDONTWRITEBYTECODE", None)
    environment.update(env or {})
    process = subprocess.run([sys.executable, *args], cwd=cwd, env=environment,
                             capture_output=True, text=True, encoding="utf-8", timeout=30)
    if (process.returncode == 0) != ok or "Traceback" in process.stderr:
        raise AssertionError(f"{args}: {process.returncode}, {process.stdout} {process.stderr}")
    return process.stdout if ok else process.stderr


def snapshot(root):
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            value = ("link", os.readlink(path))
        elif path.is_file():
            value = (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).digest())
        else:
            value = "directory"
        result[path.relative_to(root).as_posix()] = value
    return result


def kit_copy(kit):
    for name in ("avt", "scripts/avt_cli.py", "scripts/avt_catalog.py", "schemas/categories.json",
                 START):
        (kit / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, kit / name)
    for folder in COLLECTIONS:
        (kit / folder).mkdir()
        for path in (ROOT / folder).glob("*.json"):
            shutil.copyfile(path, kit / folder / path.name)
    for name in ("templates/video-project", "examples/paper-kite"):
        shutil.copytree(ROOT / name, kit / name, symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "toolkit.local.json"))


class ProjectBoundaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.kit = self.root / "Public 示例"
        self.project = self.root / "新作 with spaces"
        kit_copy(self.kit)

    def create(self, layout="series", ok=True):
        run(self.kit, START, "--layout", layout, "../" + self.project.name, ok=ok)
        self.assertEqual(self.project.exists(), ok)
        return self.project

    def test_library_root_descendants_and_lexical_aliases(self):
        before = snapshot(self.root)
        for layout in LAYOUTS:
            for name in (".", "bad", "templates/bad", "scripts/bad", "catalog/bad",
                         "catalog/../bad", "../Public 示例/bad", "outside/missing",
                         "../new/nonexistent", "templates/video-project/Make/bad"):
                with self.subTest(layout=layout, name=name):
                    run(self.kit, START, "--layout", layout, name, ok=False)
            run(self.kit / "scripts", self.kit / START, "--layout", layout, "../bad", ok=False)
        self.assertEqual(snapshot(self.root), before)

    def test_case_alias_of_library_root(self):
        alias = self.kit.with_name(self.kit.name.swapcase())
        if not alias.exists() or not alias.samefile(self.kit):
            self.skipTest("case-sensitive file system")
        before = snapshot(self.root)
        for layout in LAYOUTS:
            run(self.root, self.kit / START, "--layout", layout, alias / "scripts/Bad", ok=False)
        self.assertEqual(snapshot(self.root), before)

    @unittest.skipUnless(os.name == "posix", "link privileges vary on Windows")
    def test_parent_aliases_hard_links_existing_and_dangling_destinations(self):
        (self.root / "inside").symlink_to(self.kit / "catalog")
        (self.root / "alias").symlink_to(self.root / "inside")
        (self.root / "dangling").symlink_to(self.root / "missing")
        (self.root / "hard").hardlink_to(self.kit / "avt")
        (self.root / "existing").mkdir()
        (self.root / "existing/user.txt").write_bytes(b"keep")
        before = snapshot(self.root)
        for layout in LAYOUTS:
            for name in ("inside/project", "alias/project", "alias", "dangling", "dangling/project",
                         "hard", "hard/project", "existing", "existing/user.txt"):
                run(self.root, self.kit / START, "--layout", layout, self.root / name, ok=False)
        self.assertEqual(snapshot(self.root), before)

    def test_private_link_and_queries_write_nothing_to_library(self):
        before = snapshot(self.kit)
        for layout in LAYOUTS:
            project = self.root / ("作品 " + layout)
            run(self.kit, START, "--layout", layout, "../" + project.name)
            data = json.loads((project / LOCAL).read_bytes())
            self.assertEqual(Path(data["root"]), self.kit)
            self.assertRegex(data["sha256"], "^[a-f0-9]{64}$")
            self.assertEqual((project / TOOL).read_bytes(),
                             (self.kit / "templates/video-project" / TOOL).read_bytes())
            ignored = (project / ".gitignore").read_text(encoding="utf-8").splitlines()
            self.assertTrue({"/" + LOCAL, "/" + PENDING} <= set(ignored))
            if os.name == "posix":
                self.assertEqual((project / LOCAL).stat().st_mode & 0o777, 0o600)
            state = snapshot(project)
            self.assertEqual(json.loads(run(project, TOOL, "status"))["sha256"], data["sha256"])
            self.assertEqual(json.loads(run(project, TOOL, "search", "Blender"))[0]["id"], "blender")
            self.assertEqual(json.loads(run(project, TOOL, "show", "ffmpeg"))["id"], "ffmpeg")
            run(project, TOOL, "show", "../../Studio/project.json", ok=False)
            run(project, "Tools/check.py")
            self.assertEqual(snapshot(project), state)
        self.assertEqual(snapshot(self.kit), before)
        self.assertNotIn("__pycache__", str(before.keys()))

    def test_matches_public_multilingual_lookup(self):
        project = self.create()
        # This comparison runs the trusted original CLI only, never the recorded copy.
        for query in (["Ｂｌｅｎｄｅｒ"], ["配音"], ["音声"], ["video", "render"]):
            actual = json.loads(run(project, TOOL, "search", *query))
            expected = json.loads(run(ROOT, "avt", "search", *query, "--json"))
            self.assertTrue(expected)
            self.assertEqual([x["id"] for x in actual], [x["id"] for x in expected])
        self.assertEqual(json.loads(run(project, TOOL, "show", "blender")),
                         json.loads(run(ROOT, "avt", "show", "blender", "--json")))

    def test_changed_moved_and_absent_library_keep_independent_project(self):
        project = self.create().rename(self.root / "Renamed")
        baseline = snapshot(project)
        before = json.loads((project / LOCAL).read_bytes())
        record = self.kit / "catalog/applications.json"
        record.write_bytes(record.read_bytes() + b"\n")
        for args in (("status",), ("search", "blender"), ("show", "ffmpeg")):
            self.assertIn("changed", run(project, TOOL, *args, ok=False))
        self.assertEqual(snapshot(project), baseline)
        changed = json.loads(run(project, TOOL, "link", self.kit))
        self.assertNotEqual(before["sha256"], changed["sha256"])
        new_root = self.kit.rename(self.root / "Relocated")
        self.assertIn("link PATH", run(project, TOOL, "status", ok=False))
        state = snapshot(project)
        run(project, TOOL, "link", self.kit, ok=False)
        run(project, TOOL, "link", self.root, ok=False)
        run(project, "Tools/check.py")
        self.assertEqual(state, snapshot(project))
        self.assertEqual(json.loads(run(project, TOOL, "link", "../Relocated")), changed)
        self.assertEqual(json.loads(run(project, TOOL, "show", "blender"))["id"], "blender")
        self.assertEqual(Path(json.loads((project / LOCAL).read_bytes())["root"]), new_root)
        run(project, TOOL, "unlink")
        run(project, TOOL, "unlink")
        self.assertEqual(json.loads(run(project, TOOL, "status"))["status"], "unlinked")
        run(project, TOOL, "search", "blender", ok=False)
        run(project, "Tools/check.py")
        baseline.pop(LOCAL)
        self.assertEqual(snapshot(project), baseline)

    def test_detached_generator_and_blank_copy_do_not_register_parent(self):
        detached = self.root / "templates"
        shutil.copytree(self.kit / "templates", detached)
        for layout in LAYOUTS:
            project = self.root / ("Detached " + layout)
            run(self.root, START, "--layout", layout, project)
            self.assertFalse((project / LOCAL).exists())
            self.assertEqual(json.loads(run(project, TOOL, "status"))["status"], "unlinked")
            run(project, "Tools/check.py")
            run(self.root, START, "--layout", layout, self.kit / "bad", ok=False)
        blank = shutil.copytree(detached / "video-project", self.project)
        self.assertFalse((blank / LOCAL).exists())
        run(blank, "Tools/check.py")
        run(blank, TOOL, "link", self.kit)
        self.assertEqual(json.loads(run(blank, TOOL, "status"))["status"], "linked")
        (detached / "video-project").rename(self.root / "removed")
        run(self.root, START, "NoTemplate", ok=False)
        self.assertFalse((self.root / "NoTemplate").exists())

    def test_data_only_does_not_execute_recorded_code_or_shadow_modules(self):
        marker = self.root / "executed"
        script = f"from pathlib import Path\nPath({str(marker)!r}).write_bytes(b'ran')\n"
        for name in ("avt", "scripts/avt_cli.py", "scripts/avt_catalog.py"):
            (self.kit / name).write_text(script, encoding="utf-8")
        for name in ("toolkit.py", "add_shot.py"):
            (self.root / name).write_text(script, encoding="utf-8")
        path = self.kit / "catalog/applications.json"
        records = json.loads(path.read_bytes())
        row = records[0]
        row.update(command=script, entry="../../executed")
        path.write_text(json.dumps(records), encoding="utf-8")
        baseline = snapshot(self.kit)
        env = {"PYTHONPATH": str(self.root)}
        run(self.root, self.kit / START, "--layout", "series", self.project, env=env)
        self.assertEqual(json.loads(run(self.project, TOOL, "show", row["id"], env=env))["command"], script)
        self.assertFalse(marker.exists())
        self.assertEqual(snapshot(self.kit), baseline)

    def assert_unlinked_creation(self, kit, name, *args):
        project = self.root / name
        before = snapshot(kit)
        message = run(kit, START, *args, project)
        self.assertIn("continue without", message)
        self.assertFalse((project / LOCAL).exists())
        self.assertFalse((project / PENDING).exists())
        self.assertEqual(json.loads(run(project, TOOL, "status"))["status"], "unlinked")
        run(project, "Tools/check.py")
        self.assertEqual(snapshot(kit), before)

    def test_lone_marker_does_not_require_a_full_library(self):
        kit = self.root / "partial"
        shutil.copytree(self.kit / "templates", kit / "templates")
        (kit / "scripts").mkdir()
        (kit / "scripts/avt_cli.py").touch()
        self.assert_unlinked_creation(kit, "Independent")
        run(kit, START, "inside", ok=False)

    def test_missing_or_empty_catalog_does_not_block_creation(self):
        (self.kit / "catalog").rename(self.root / "moved")
        self.assert_unlinked_creation(self.kit, "Missing")
        (self.kit / "catalog").mkdir()
        self.assert_unlinked_creation(self.kit, "Empty")

    def test_invalid_catalog_skips_auto_link_and_protects_existing_link(self):
        project = self.create().rename(self.root / "independent")
        path = self.kit / "catalog/applications.json"
        for index, raw in enumerate((b'[{"id":"first","id":"second"}]', b'bad JSON', b'[{}]', b'[null]')):
            with self.subTest(raw=raw):
                path.write_bytes(raw)
                self.assert_unlinked_creation(self.kit, f"Blank-{index}")
                before = snapshot(self.root)
                run(project, TOOL, "link", self.kit, ok=False)
                self.assertEqual(snapshot(self.root), before)
        for layout in LAYOUTS:
            self.assert_unlinked_creation(self.kit, layout, "--layout", layout)

    def test_auto_link_write_failure_is_fatal(self):
        code = """
from pathlib import Path
import runpy, sys
from unittest.mock import patch
create = runpy.run_path(sys.argv[1])['create']
with patch.object(Path, 'replace', side_effect=OSError('failed write')):
    try:
        create(Path(sys.argv[2]))
    except OSError as exc:
        assert str(exc) == 'failed write'
    else:
        raise AssertionError('should have failed')
"""
        before = snapshot(self.root)
        run(self.root, "-c", code, self.kit / START, self.project)
        self.assertEqual(snapshot(self.root), before)

    def test_relink_preserves_existing_release_and_locked_inputs(self):
        project = shutil.copytree(self.kit / "examples/paper-kite", self.project)
        shutil.copyfile(self.kit / "templates/video-project" / TOOL, project / TOOL)
        before = snapshot(project)
        self.assertTrue(any("Finished/v001/report.json" in name for name in before))
        first = json.loads(run(project, TOOL, "link", self.kit))
        script = self.kit / "scripts/avt_cli.py"
        script.write_bytes(script.read_bytes() + b"\n")
        self.assertIn("changed", run(project, TOOL, "status", ok=False))
        second = json.loads(run(project, TOOL, "link", self.kit))
        self.assertNotEqual(first["sha256"], second["sha256"])
        run(project, "Tools/check.py")
        run(project, TOOL, "unlink")
        self.assertEqual(snapshot(project), before)

    def test_failed_relink_preserves_previous_metadata_and_releases_lock(self):
        project = self.create()
        baseline = snapshot(project)
        updated = self.kit.rename(self.root / "Updated")
        # Simulate a failure just as the new record is about to be adopted.
        code = """
from pathlib import Path
import runpy, sys
from unittest.mock import patch
link = runpy.run_path('Tools/toolkit.py')['link']
with patch.object(Path, 'replace', side_effect=OSError('failed write')):
    try:
        link(Path.cwd(), Path(sys.argv[1]))
    except OSError as exc:
        assert str(exc) == 'failed write'
    else:
        raise AssertionError('should have failed')
"""
        run(project, "-c", code, updated)
        self.assertEqual(snapshot(project), baseline)
        run(project, TOOL, "link", updated)
        self.assertEqual(json.loads(run(project, TOOL, "status"))["status"], "linked")

    def test_unrecognized_or_busy_metadata_is_left_intact(self):
        project = self.create()
        private = project / LOCAL
        (project / PENDING).write_bytes(b"user work")
        baseline = snapshot(project)
        run(project, TOOL, "unlink", ok=False)
        self.assertEqual(snapshot(project), baseline)
        (project / PENDING).unlink()
        for raw in (b'{}', b'not JSON', b'{"root":"../","format":"avt-local-v1","sha256":"abc"}'):
            private.write_bytes(raw)
            baseline = snapshot(project)
            run(project, TOOL, "unlink", ok=False)
            run(project, TOOL, "link", self.kit, ok=False)
            self.assertEqual(snapshot(project), baseline)

    def test_public_blank_refuses_private_write(self):
        before = snapshot(self.kit)
        run(self.kit / "templates/video-project", TOOL, "link", self.kit, ok=False)
        self.assertEqual(snapshot(self.kit), before)

    @unittest.skipUnless(os.name == "posix", "link privileges vary on Windows")
    def test_refuse_linked_files_and_directories_without_writes(self):
        project = self.create()
        for name in (LOCAL, "Studio", TOOL, "Tools"):
            path = project / name
            original = path.rename(self.root / "outside")
            path.symlink_to(original)
            before = snapshot(self.root)
            run(project, TOOL, "unlink", ok=False)
            run(project, TOOL, "link", self.kit, ok=False)
            self.assertEqual(snapshot(self.root), before)
            path.unlink()
            original.rename(path)
        (self.root / "external").hardlink_to(project / LOCAL)
        before = snapshot(self.root)
        run(project, TOOL, "unlink", ok=False)
        run(project, TOOL, "link", self.kit, ok=False)
        self.assertEqual(snapshot(self.root), before)

    @unittest.skipUnless(os.name == "posix", "link privileges vary on Windows")
    def test_linked_loader_and_catalog_are_refused(self):
        for name in ("templates/video-project/Tools/toolkit.py", "catalog/applications.json", "catalog"):
            path = self.kit / name
            moved = path.rename(self.root / "moved")
            path.symlink_to(moved)
            before = snapshot(self.root)
            for layout in LAYOUTS:
                self.create(layout, ok=False)
            self.assertEqual(snapshot(self.root), before)
            path.unlink()
            moved.rename(path)
        (self.root / "external").hardlink_to(self.kit / "templates/video-project/Tools/toolkit.py")
        before = snapshot(self.root)
        for layout in LAYOUTS:
            self.create(layout, ok=False)
        self.assertEqual(snapshot(self.root), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
