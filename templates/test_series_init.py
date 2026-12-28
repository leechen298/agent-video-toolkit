"""Exercise series setup and registration in disposable, independent projects."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
START = HERE / "new_project.py"
SERIES = HERE / "video-project"
ADD = "Tools/add_shot.py"
CHECK = "Tools/check.py"
INDEX = "Studio/project.json"
FIRST = Path("Make/S01/EP001/Sequences/SQ010/Shots/SH0010")
SECOND = "S01_EP001_SQ010_SH0020"


def run(cwd, *args, ok=True):
    p = subprocess.run([sys.executable, "-B", *args], cwd=cwd, capture_output=True,
                       text=True, encoding="utf-8", timeout=30)
    if (p.returncode == 0) != ok or "Traceback" in p.stderr:
        raise AssertionError(f"{args}: {p.returncode}, {p.stdout} {p.stderr}")
    return p.stdout if ok else p.stderr


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}


def read(path):
    return json.loads(path.read_bytes())


class SeriesInitTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "新しい作品 Test"

    def start(self):
        message = run(self.root, START, self.project)
        self.assertIn("README.md", message)
        self.assertNotIn("Tools/check.py", message)
        return self.project

    def test_series_matches_pristine_template_except_title_and_local_link(self):
        p = self.start()
        actual = snapshot(p)
        expected = snapshot(SERIES)
        doc = json.loads(expected[Path(INDEX)])
        self.assertEqual(doc["title"], "")
        doc["title"] = self.project.name
        self.assertEqual(json.loads(actual.pop(Path(INDEX))), doc)
        expected.pop(Path(INDEX))
        private = Path("Studio/toolkit.local.json")
        self.assertNotIn(private, expected)
        if (HERE.parent / "avt").is_file():
            self.assertEqual(Path(json.loads(actual.pop(private))["root"]), HERE.parent)
        self.assertEqual(set(actual), set(expected))
        self.assertEqual([str(k) for k in actual if actual[k] != expected[k]], [])
        self.assertEqual(len(doc["units"]), 4)
        self.assertEqual(len(list(p.rglob("manifest.json"))), 1)
        self.assertEqual(list(p.rglob("report.json")), [])
        self.assertEqual(list(p.rglob("release.json")), [])
        self.assertEqual(read(p / "Studio/timeline.json"), {"episodes": []})
        for row in doc["units"]:
            folder = p / row["path"]
            for stage in ("Processing", "Finished"):
                self.assertEqual((folder / stage).is_dir(), row["kind"] == "shot")
        self.assertEqual(snapshot(p / FIRST / "Finished"), {Path(".gitkeep"): b""})
        run(p, CHECK)

    def test_default_and_legacy_flags_make_identical_projects(self):
        help_text = run(self.root, START, "--help")
        self.assertNotIn("--layout", help_text)
        self.assertNotIn("compact", help_text)
        self.assertNotIn("series", help_text)
        original = self.start()
        expected = snapshot(original)
        self.assertEqual(list(original.rglob("AGENTS*.md")), [original / "AGENTS.md"])
        for name in ("series", "compact"):
            with self.subTest(name=name):
                folder = self.root / name
                folder.mkdir()
                other = folder / original.name
                run(self.root, START, "--layout", name, other)
                self.assertEqual(snapshot(other), expected)
                self.assertEqual(list(other.rglob("AGENTS*.md")), [other / "AGENTS.md"])
                run(other, CHECK)

    def test_default_project_can_grow_without_a_new_template(self):
        project = self.start()
        run(project, ADD, SECOND)
        run(project, ADD, "S01_EP002_SQ010_SH0010")
        result = json.loads(run(project, CHECK, "--json"))
        self.assertEqual(result["units"], {"season": 1, "episode": 2, "sequence": 2, "shot": 3})
        self.assertEqual(read(project / "Studio/assets.json"), [])
        self.assertEqual(list(project.rglob("release.json")), [])
        self.assertEqual(list(project.rglob("AGENTS*.md")), [project / "AGENTS.md"])

    def test_copy_alone_adds_shots_without_cloning_work(self):
        p = self.project
        shutil.copytree(SERIES, p, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        local_rule = p / "Make/S01/EP001/AGENTS.md"
        local_rule.write_text("Keep this episode's custom instructions.", encoding="utf-8")
        script = p / "Make/S01/EP001/Studio/script.md"
        script.write_text("Keep the story private.", encoding="utf-8")
        (p / FIRST / "Studio/brief.md").write_text("Handwritten notes", encoding="utf-8")
        (p / FIRST / "Processing/v001/Cache/Renders/trial.tmp").write_bytes(b"trial")
        before = snapshot(p)
        for key in (SECOND, "S01_EP001_SQ020_SH0010", "S01_EP002_SQ010_SH0010",
                    "S02_EP001_SQ010_SH0010", "S111_EP1234_SQ1234_SH12345"):
            run(p, ADD, key)
        run(p, CHECK, "--json")
        project = read(p / INDEX)
        self.assertEqual(project["title"], "")
        self.assertCountEqual(p.rglob("AGENTS*.md"), [p / "AGENTS.md", local_rule])
        self.assertEqual(len(project["units"]), 4 + 1 + 2 + 3 + 4 + 4)
        self.assertEqual(sum(row["kind"] == "shot" for row in project["units"]), 6)
        for name, data in before.items():
            if name != Path(INDEX):
                self.assertEqual((p / name).read_bytes(), data, name)
        for row in project["units"][4:]:
            unit = p / row["path"]
            self.assertEqual(read(unit / "Studio/status.json")["id"], row["id"])
            if row["kind"] == "episode":
                self.assertEqual((unit / "Studio/script.md").read_bytes(), b"")
                self.assertEqual(read(unit / "Editing/timeline.json"), {"tracks": []})
                self.assertEqual((unit / "Delivery/README.md").read_bytes(), b"")
            elif row["kind"] == "shot":
                self.assertEqual((unit / "Studio/brief.md").read_bytes(), b"")
                draft = unit / "Processing/v001"
                self.assertEqual(read(draft / "manifest.json"), dict(
                    unit=row["id"], version="v001", frames=0, fps=None, size=None, children=[], output=None))
                self.assertEqual(snapshot(draft / "Cache/Renders"), {Path(".gitkeep"): b""})
                self.assertEqual(snapshot(unit / "Finished"), {Path(".gitkeep"): b""})

    def test_refuse_existing_directory_missing_parent_and_bad_layout(self):
        p = self.start()
        (p / "Design/Story.md").write_text("Keep me", encoding="utf-8")
        before = snapshot(p)
        run(self.root, START, p, "--layout", "series", ok=False)
        run(self.root, START, p / "absent/project", "--layout", "series", ok=False)
        run(self.root, START, self.root / "unknown", "--layout", "other", ok=False)
        self.assertEqual(snapshot(p), before)
        self.assertFalse((p / "absent").exists())

    def test_sibling_destination_and_ambiguous_paths(self):
        folder = self.root / "current"
        folder.mkdir()
        run(folder, START, "--layout", "series", "../MySeries")
        run(self.root / "MySeries", CHECK)
        for name in ("nested/../elsewhere", "with:colon", "tab\t", "child\\name"):
            run(folder, START, "--layout", "series", name, ok=False)
        self.assertFalse(list(folder.iterdir()))

    @unittest.skipUnless(sys.platform == "darwin", "system aliases on macOS")
    def test_standard_macos_aliases_resolve_without_creating_any_files(self):
        destination = run_path(str(START))["series_destination"]
        for parent in (Path("/tmp"), Path("/var")):
            self.assertEqual(destination(parent / "ExampleSeries"), parent.resolve() / "ExampleSeries")

    @unittest.skipUnless(os.name == "posix", "POSIX mode bits")
    def test_registry_permissions_remain_private_and_read_only_is_respected(self):
        p = self.start()
        index = p / INDEX
        index.chmod(0o400)
        try:
            before = snapshot(p)
            run(p, ADD, SECOND, ok=False)
            self.assertEqual(snapshot(p), before)
        finally:
            index.chmod(0o600)
        run(p, ADD, SECOND)
        self.assertEqual(index.stat().st_mode & 0o777, 0o600)

    def test_bad_id_and_repeat_preserve_project(self):
        p = self.start()
        before = snapshot(p)
        for key in ("S01_EP001_SQ010_SH0010", "S01_EP001_SQ010", "S1_EP001_SQ010_SH0020",
                    "S01_EP001_SQ010_SH００２０", "S01_EP001_SQ010_SH0000", "S00_EP002_SQ010_SH0020",
                    "S01_EP000_SQ010_SH0020", "S01_EP001_SQ000_SH0020", SECOND + "/../other",
                    "../" + SECOND, SECOND + "\\more", SECOND + "\n"):
            with self.subTest(key=key):
                run(p, ADD, key, ok=False)
        self.assertEqual(snapshot(p), before)
        run(p, CHECK)

    def test_unregistered_path_and_duplicate_json_key_stop_before_write(self):
        p = self.start()
        orphan = p / FIRST.parent / "SH0020"
        orphan.mkdir()
        (orphan / "notes.md").write_bytes(b"unsaved")
        before = snapshot(p)
        run(p, ADD, SECOND, ok=False)
        self.assertEqual(snapshot(p), before)
        orphan.rename(self.root / "old")
        index = p / INDEX
        index.write_bytes(b'{"title":"other",' + index.read_bytes()[1:])
        before = snapshot(p)
        run(p, ADD, SECOND, ok=False)
        self.assertEqual(snapshot(p), before)

    def test_new_shot_version_cannot_shadow_an_existing_ledger_id(self):
        p = self.start()
        path = "Materials/Cards/card-v1/shape.txt"
        (p / path).parent.mkdir(parents=True)
        data = b"fixture"
        (p / path).write_bytes(data)
        reviewed = {"note": "fixture", "status": "reviewed"}
        row = dict(id=SECOND + ".Processing.v001", version="v1", kind="original",
                   path=path, source=reviewed, rights=reviewed, bytes=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), depends_on=[])
        (p / "Studio/assets.json").write_text(json.dumps([row]), encoding="utf-8")
        run(p, CHECK)
        before = snapshot(p)
        run(p, ADD, SECOND, ok=False)
        self.assertEqual(snapshot(p), before)
        run(p, CHECK)

    def test_parallel_writers_and_pending_edits(self):
        p = self.start()
        pending = p / "Studio/.add_shot.pending"
        pending.write_bytes(b"still writing")
        before = snapshot(p)
        run(p, ADD, SECOND, ok=False)
        self.assertEqual(snapshot(p), before)
        pending.unlink()
        with subprocess.Popen([sys.executable, "-B", ADD, SECOND], cwd=p,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as first:
            other = subprocess.run([sys.executable, "-B", ADD, SECOND], cwd=p,
                                   capture_output=True, timeout=30)
            first.communicate(timeout=30)
        self.assertEqual(sorted([first.returncode, other.returncode]), [0, 1])
        self.assertEqual([row["id"] for row in read(p / INDEX)["units"]].count(SECOND), 1)
        run(p, CHECK)

    def test_failed_registry_replace_rolls_back_new_branch(self):
        p = self.start()
        before = snapshot(p)
        script = """
from pathlib import Path
import runpy
from unittest.mock import patch
action = runpy.run_path("Tools/add_shot.py")["add_shot"]
with patch.object(Path, "replace", side_effect=OSError("write failed")):
    try:
        action("S02_EP001_SQ010_SH0010")
    except OSError as exc:
        assert str(exc) == "write failed"
    else:
        raise AssertionError("expected an I/O failure")
"""
        run(p, "-c", script)
        self.assertEqual(snapshot(p), before)
        self.assertFalse((p / "Make/S02").exists())
        run(p, CHECK)

    def test_concurrent_editor_keeps_their_new_title(self):
        p = self.start()
        script = """
from pathlib import Path
import json, runpy
action = runpy.run_path("Tools/add_shot.py")["add_shot"]
original = action.__globals__["write_fresh"]
def edit(*args):
    original(*args)
    index = Path("Studio/project.json")
    data = json.loads(index.read_bytes())
    data["title"] = "Another editor"
    index.write_text(json.dumps(data), encoding="utf-8")
action.__globals__["write_fresh"] = edit
try:
    action("S02_EP001_SQ010_SH0010")
except ValueError as exc:
    assert "changed" in str(exc)
else:
    raise AssertionError("expected a registry conflict")
"""
        run(p, "-c", script)
        self.assertEqual(read(p / INDEX)["title"], "Another editor")
        self.assertFalse((p / "Make/S02").exists())
        self.assertFalse((p / "Studio/.add_shot.pending").exists())
        run(p, CHECK)

    def test_generator_excludes_unlisted_files_and_creative_edits(self):
        template = self.root / "kit/video-project"
        template.parent.mkdir()
        shutil.copyfile(START, template.parent / START.name)
        run(self.root, START, template, "--layout", "series")
        for name in ("Tools/experiment.py", "Materials/local.txt", "Design/Story.md",
                     "Studio/decisions.md", FIRST / "Studio/brief.md",
                     FIRST / "Processing/v001/Cache/Simulation/local.tmp"):
            (template / name).write_bytes(b"PRIVATE")
        run(self.root, template.parent / START.name, "--layout", "series", self.project)
        self.assertNotIn(b"PRIVATE", snapshot(self.project).values())
        self.assertFalse((self.project / "Tools/experiment.py").exists())
        run(self.project, CHECK)

    @unittest.skipUnless(os.name == "posix", "symlink privileges vary by platform")
    def test_reject_linked_starter_parent_registry_and_shot(self):
        p = self.start()
        outside = self.root / "outside"
        outside.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(outside)
        run(self.root, START, alias / "linked", "--layout", "series", ok=False)
        (p / FIRST.parent / "SH0020").symlink_to(outside)
        run(p, ADD, SECOND, ok=False)
        self.assertFalse(list(outside.iterdir()))
        (p / FIRST.parent / "SH0020").unlink()
        (p / INDEX).rename(outside / "project.json")
        (p / INDEX).symlink_to(outside / "project.json")
        original = snapshot(outside)
        run(p, ADD, SECOND, ok=False)
        self.assertEqual(snapshot(outside), original)
        kit = self.root / "kit"
        kit.mkdir()
        shutil.copyfile(START, kit / START.name)
        (kit / "video-project").symlink_to(p)
        run(self.root, kit / START.name, self.root / "linked", "--layout", "series", ok=False)
        self.assertFalse((self.root / "linked").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
