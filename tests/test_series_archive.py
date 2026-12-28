"""Verify the offline project download without ever writing to the real starter."""
from __future__ import annotations

import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from series_archive import build_archive

PROJECT = "video-project"
TEMPLATE = Path("templates") / PROJECT
SHOT = "Make/S01/EP001/Sequences/SQ010/Shots/SH0010"
DRAFT = SHOT + "/Processing/v001"


class ProjectDownload(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="a-")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.root = self.folder / "copy"
        self.starter = self.root / TEMPLATE
        self.original = build_archive(ROOT)
        with zipfile.ZipFile(io.BytesIO(self.original)) as archive:
            for name in archive.namelist():
                path = PurePosixPath(name)
                self.assertEqual(path.parts[0], PROJECT)
                self.assertNotIn("..", path.parts)
                self.assertNotIn("\\", name)
                self.assertNotIn(":", name)
            archive.extractall(self.root / "templates")
        (self.starter / "LICENSE").rename(self.root / "LICENSE")

    def test_plain_files_exact_metadata_and_contents(self):
        self.assertLessEqual(len(self.original), 256 * 1024)
        with zipfile.ZipFile(io.BytesIO(self.original)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.comment, b"")
            self.assertEqual(len(archive.namelist()), 92)
            self.assertEqual(json.loads(archive.read(PROJECT + "/Make/S01/EP001/Editing/inventory.json")),
                             {"state": "unstarted"})
            for name in ("Tools/toolkit.py", "START-HERE.html", "START-HERE.md",
                         "START-HERE.zh-CN.md", "START-HERE.ja.md"):
                self.assertIn(PROJECT + "/" + name, archive.namelist())
            self.assertNotIn(PROJECT + "/Studio/toolkit.local.json", archive.namelist())
            self.assertEqual(archive.namelist(), sorted(set(archive.namelist())))
            for item in archive.infolist():
                self.assertEqual(item.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(item.compress_type, zipfile.ZIP_STORED)
                self.assertEqual((item.create_system, item.create_version, item.extract_version), (3, 20, 20))
                self.assertEqual(item.external_attr, (stat.S_IFREG | 0o644) << 16)
                self.assertEqual((item.flag_bits, item.extra, item.comment), (0, b"", b""))
                rel = item.filename.removeprefix(PROJECT + "/")
                source = ROOT / "LICENSE" if rel == "LICENSE" else ROOT / TEMPLATE / rel
                self.assertEqual(archive.read(item), source.read_bytes())
            self.assertEqual(archive.read(PROJECT + "/LICENSE"), (ROOT / "LICENSE").read_bytes())
            for suffix in (".md", ".ja.md", ".zh-CN.md"):
                self.assertIn(PROJECT + "/README" + suffix, archive.namelist())
                self.assertIn(PROJECT + "/FORMAT" + suffix, archive.namelist())
            self.assertIn(PROJECT + "/README.zh-TW.md", archive.namelist())
            instructions = [path for path in archive.namelist()
                            if PurePosixPath(path).match("AGENTS*.md")]
            self.assertEqual(instructions, [PROJECT + "/AGENTS.md"])
            project = json.loads(archive.read(PROJECT + "/Studio/project.json"))
            self.assertEqual(project["title"], "")
            self.assertIs(project["example"], False)
            self.assertEqual(archive.read(PROJECT + "/Studio/assets.json").strip(), b"[]")
            self.assertFalse(any("kite" in path or "/SEQ01/" in path for path in archive.namelist()))
            self.assertEqual(archive.read(PROJECT + "/" + SHOT + "/Finished/.gitkeep"), b"")

    @unittest.skipUnless(sys.version_info >= (3, 11), "The standalone shot tools require Python 3.11+")
    def test_extracted_project_runs_without_repository(self):
        with zipfile.ZipFile(io.BytesIO(self.original)) as archive:
            archive.extractall(self.folder / "standalone")
        project = self.folder / "standalone" / PROJECT
        data = subprocess.check_output([sys.executable, "-I", "-B", "Tools/check.py",
                                        "--require-outputs", "--json"], cwd=project, timeout=20)
        result = json.loads(data)
        self.assertTrue(result["ok"])
        self.assertEqual(result["units"], {"season": 1, "episode": 1, "sequence": 1, "shot": 1})
        self.assertEqual(result["versions"]["Finished"], [])
        self.assertEqual(result["review_candidates"], [])
        subprocess.check_output([sys.executable, "-I", "-B", "Tools/add_shot.py",
                                 "S01_EP002_SQ010_SH0010"], cwd=project, timeout=20)
        self.assertEqual(list(project.rglob("AGENTS*.md")), [project / "AGENTS.md"])
        self.assertFalse((project / "Studio/toolkit.local.json").exists())
        self.assertFalse(list(project.rglob("*.pyc")))

    def test_reproducible_bytes_ignore_file_times_modes_and_environment(self):
        for filename in ("README.md", "Tools/check.py", "Studio/project.json"):
            file = self.starter / filename
            os.utime(file, times=(1000000000, 1000000000))
            file.chmod(0o700)
        self.assertEqual(build_archive(self.root), self.original)
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/series_archive.py"), "--stdout"],
                                env={**os.environ, "TZ": "Pacific/Auckland",
                                     "SOURCE_DATE_EPOCH": "1060010000", "PYTHONHASHSEED": "753"},
                                cwd=self.folder, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, self.original)

    def test_unlisted_files_never_join_the_download(self):
        sentinel = b"PRIVATE TEST DATA"
        for rel in (".DS_Store", ".env", "LICENSE", "Tools/__pycache__/sample.pyc",
                    "Design/notes.txt", "Archive/Records/old.json", DRAFT + "/Cache/Renders/image.bin",
                    DRAFT + "/Reports/release.json", SHOT + "/Finished/v001/old.txt"):
            extra = self.starter / rel
            extra.parent.mkdir(exist_ok=True, parents=True)
            extra.write_bytes(sentinel)
        if os.name == "posix":
            (self.starter / "self-link").symlink_to(self.starter, target_is_directory=True)
            os.mkfifo(self.starter / "unlisted-pipe")
        data = build_archive(self.root)
        self.assertEqual(data, self.original)
        self.assertNotIn(sentinel, data)

    def test_every_placeholder_is_byte_exact(self):
        for source in self.starter.rglob("*"):
            if source.is_file() and (source.suffix == ".json" or source.stat().st_size == 0):
                with self.subTest(file=source.relative_to(self.starter)):
                    data = source.read_bytes()
                    source.write_bytes(data + b" ")
                    with self.assertRaisesRegex(ValueError, "pristine"):
                        build_archive(self.root)
                    source.write_bytes(data)
        self.assertEqual(build_archive(self.root), self.original)

    def test_no_archive_on_dirty_title_or_missing_stdout_flag(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("avt_catalog.py", "series_archive.py"):
            shutil.copyfile(ROOT / "scripts" / name, scripts / name)
        project = self.starter / "Studio/project.json"
        project.write_bytes(project.read_bytes().replace(b'"title": ""', b'"title": "Personal work"'))
        command = [sys.executable, "-B", "scripts/series_archive.py"]
        for args in ([], ["--stdout"]):
            result = subprocess.run(command + args, cwd=self.root, capture_output=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
            self.assertTrue(result.stderr)
            self.assertNotIn(b"Personal work", result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)
        self.assertFalse(list(self.root.rglob("*.zip")))

    def test_template_programs_are_read_as_text_only(self):
        # Publication compares the whole result with the separately reviewed digest.
        script = self.starter / "Tools/add_shot.py"
        script.write_bytes(b"raise AssertionError('Do not import this file')\n")
        data = build_archive(self.root)
        self.assertNotEqual(data, self.original)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(archive.read(PROJECT + "/Tools/add_shot.py"), script.read_bytes())

    def test_missing_sources_and_replaced_metadata(self):
        for file in (self.root / "LICENSE", self.starter / "FORMAT.ja.md",
                     self.starter / "Tools/check.py", self.starter / "Design/Brief.md"):
            data = file.read_bytes()
            file.unlink()
            with self.assertRaises(ValueError):
                build_archive(self.root)
            file.write_bytes(data)
        for file in (self.root / "LICENSE", self.starter / ".gitignore", self.starter / ".gitattributes"):
            data = file.read_bytes()
            file.write_bytes(data + b"\n")
            with self.assertRaises(ValueError):
                build_archive(self.root)
            file.write_bytes(data)

    def test_text_and_size_limits(self):
        for contents in (b"", b"\x00unrelated", b"\xff", b"file://private", b"A" * (256 * 1024)):
            with self.subTest(size=len(contents)):
                (self.starter / "README.md").write_bytes(contents)
                with self.assertRaises(ValueError):
                    build_archive(self.root)
        # The ZIP directory and file headers count against the limit too.
        file = self.starter / "README.md"
        file.write_bytes((ROOT / TEMPLATE / "README.md").read_bytes())
        file.write_bytes(file.read_bytes() + b"A" * (256 * 1024 + 1 - len(self.original)))
        with self.assertRaisesRegex(ValueError, "256 KiB"):
            build_archive(self.root)

    @unittest.skipUnless(os.name == "posix", "POSIX links and pipes")
    def test_links_and_special_files_are_rejected(self):
        for path in (self.starter / "Tools/check.py", self.starter / "Design",
                     self.root / "LICENSE", self.starter, self.root / "templates", self.root):
            original = self.folder / "moved"
            path.rename(original)
            path.symlink_to(original, target_is_directory=original.is_dir())
            with self.assertRaises(ValueError):
                build_archive(self.root)
            path.unlink()
            original.rename(path)
        source = self.starter / "Design/Story.md"
        alias = self.folder / "same"
        os.link(source, alias)
        with self.assertRaises(ValueError):
            build_archive(self.root)
        source.unlink()
        os.mkfifo(source)
        with self.assertRaises(ValueError):
            build_archive(self.root)


if __name__ == "__main__":
    unittest.main()
