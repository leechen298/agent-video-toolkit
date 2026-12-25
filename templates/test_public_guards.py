"""Deliberately choose the wrong scripts or destinations in disposable toolkit copies."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import unittest

if __package__:
    from . import test_project_boundary as boundary
    from . import test_series_inventory as series
else:
    import test_project_boundary as boundary
    import test_series_inventory as series

SHOT = "S01_EP001_SQ010_SH0020"
COMPACT = "Make/SEQ01/open/Shots/drift/Processing/v002"
STAGE = "Tools/stage_release.py"
ADD = "Tools/add_shot.py"


class PublicGuardTests(unittest.TestCase):
    def setUp(self):
        self.series = series.Inventory()
        self.addCleanup(self.series.doCleanups)
        self.series.setUp()
        self.private = self.series.root
        self.base = self.private.parent
        self.kit = self.base / "Public 工具"
        boundary.kit_copy(self.kit)
        self.public = self.kit / "templates/series-project"
        self.demo = self.kit / "templates/series_demo.py"
        shutil.copyfile(Path(__file__).with_name("series_demo.py"), self.demo)

    def test_wrong_shot_script_stops_before_creating_pending_file(self):
        before = boundary.snapshot(self.kit)
        studio = self.public / "Studio"
        stamp = studio.stat().st_mtime_ns
        reason = boundary.run(self.private, self.public / ADD, SHOT, ok=False)
        self.assertIn("outside the toolkit", reason)
        self.assertEqual(studio.stat().st_mtime_ns, stamp)
        self.assertFalse((studio / ".add_shot.pending").exists())
        boundary.run(self.private, self.public / "Tools/check.py")
        # The script location decides the project in both directions.
        boundary.run(self.kit, self.private / ADD, SHOT)
        self.assertEqual(self.series.check()["units"]["shot"], 2)
        self.assertEqual(boundary.snapshot(self.kit), before)

    def test_boundary_is_based_on_markers_not_directory_names(self):
        for index, names in enumerate((("scripts/avt_cli.py",), ("avt", "catalog"),
                                       ("schemas/categories.json", "templates/new_project.py"))):
            home = self.base / f"marker-{index}"
            copy = shutil.copytree(self.public, home / "Show")
            for name in names:
                path = home / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            before = boundary.snapshot(home)
            boundary.run(copy, ADD, SHOT, ok=False)
            self.assertEqual(boundary.snapshot(home), before)
        (self.base / "avt").touch()  # A single unrelated filename is not a toolkit.
        detached = shutil.copytree(self.public, self.base / "templates/series-project")
        boundary.run(detached, ADD, SHOT)
        boundary.run(detached, "Tools/check.py")

    def test_both_stagers_block_public_tree_with_no_partial_output(self):
        self.series.release()
        compact = shutil.copytree(self.kit / "templates/video-project", self.base / "My compact")
        (self.kit / "output").mkdir()
        before = boundary.snapshot(self.kit)
        for project, draft in ((self.private, series.DRAFT), (compact, COMPACT)):
            boundary.run(project, STAGE, draft)
            for name in ("incoming", "templates/unused", "catalog/copy", "output/private"):
                target = self.kit / name
                self.assertIn("outside the toolkit", boundary.run(project, STAGE, draft, "--to", target, ok=False))
                self.assertFalse(target.exists())
            boundary.run(project, STAGE, draft, "--to", "../Reviewed " + project.name)
            self.assertTrue((self.base / ("Reviewed " + project.name)).is_dir())
        boundary.run(self.private, STAGE, series.RELEASE, "--inputs-only", "--to", self.kit / "restore", ok=False)
        # Compact demo is readable from the library without installing a bytecode cache.
        boundary.run(self.private, self.kit / "templates/video-project" / STAGE, COMPACT)
        self.assertEqual(boundary.snapshot(self.kit), before)

    @unittest.skipUnless(os.name == "posix", "link privileges vary on Windows")
    def test_aliases_cannot_redirect_stage_or_preview_into_toolkit(self):
        self.series.release()
        alias = self.base / "Shortcut"
        alias.symlink_to(self.kit / "catalog", target_is_directory=True)
        targets = [alias / "new"]
        case = self.kit.with_name(self.kit.name.swapcase())
        if case.exists() and case.samefile(self.kit):
            targets.append(case / "new")
        before = boundary.snapshot(self.kit)
        for target in targets:
            boundary.run(self.private, STAGE, series.DRAFT, "--to", target, ok=False)
            boundary.run(self.private, self.kit / "templates/video-project" / STAGE, COMPACT,
                         "--to", target, ok=False)
            boundary.run(self.private, self.demo, "--preview", target, ok=False)
        self.assertEqual(boundary.snapshot(self.kit), before)

    def test_only_demo_previews_can_use_own_dedicated_output_area(self):
        (self.kit / "output").mkdir()
        (self.kit / "catalog/output").mkdir()
        another = self.base / "Other"
        (another / "scripts").mkdir(parents=True)
        (another / "scripts/avt_cli.py").touch()
        (another / "output").mkdir()
        before = boundary.snapshot(self.base)
        for target in (self.kit / "watch", self.kit / "catalog/output/preview", another / "output/preview"):
            boundary.run(self.private, self.demo, "--preview", target, ok=False)
        self.assertEqual(boundary.snapshot(self.base), before)
        target = self.kit / "output/test"
        report = json.loads(boundary.run(self.private, self.demo, "--json", "--preview", target))
        self.assertTrue(report["synthetic"] and report["finished_rebuilt"])
        self.assertEqual({p.name for p in target.iterdir()}, {"01-dusk.png", "02-night.png"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
