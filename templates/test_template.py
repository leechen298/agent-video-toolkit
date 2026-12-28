"""Exercise only disposable copies. Run with python3 -B templates/test_template.py."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent / "examples/paper-kite"
TEMPLATE = HERE / "video-project"
FIRST = Path("Make/S01/EP001/Sequences/SQ010/Shots/SH0010")
CHECK = "Tools/check.py"
DRAW = "Tools/kite_v1.py"
STAGE = "Tools/stage_release.py"
SEGMENT = Path("Make/SEQ01/open")
CUT = SEGMENT / "Finished/v001"
SHOT = SEGMENT / "Shots/drift"
DRAFT = SHOT / "Processing/v002"
SKY = Path("Materials/Skies/sky-v1/palette.json")


def run(cwd, *args, ok=True):
    proc = subprocess.run([sys.executable, "-B", *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8", timeout=30)
    if ok != (proc.returncode == 0):
        raise AssertionError(f"{args}: {proc.returncode}, {proc.stdout} {proc.stderr}")
    return proc.stdout if ok else proc.stderr


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def put(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


class TemplateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "demo"
        shutil.copytree(SAMPLE, self.project, symlinks=True,
                        ignore=shutil.ignore_patterns("Cache", "Output", "__pycache__", "*.generated.json"))

    def test_agent_links_work_in_new_project_without_toolkit(self):
        p = self.root / "Independent"
        run(self.root, HERE / "new_project.py", p)
        self.assertEqual(list(p.rglob("AGENTS*.md")), [p / "AGENTS.md"])
        pending = [p / "AGENTS.md"]
        for suffix in ("", ".zh-CN", ".zh-TW", ".ja"):
            name = f"README{suffix}.md"
            self.assertTrue((p / name).read_bytes())
            self.assertEqual((p / name).read_bytes(), (TEMPLATE / name).read_bytes())
            pending.append(p / name)
        seen = set()
        while pending:
            path = pending.pop()
            if path in seen:
                continue
            seen.add(path)
            for ref in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if ref in ("https://github.com/leechen298/agent-video-toolkit",
                           "https://leechen298.github.io/agent-video-toolkit/"):
                    continue
                if path.name.startswith("START-HERE") and ref.startswith("https://"):
                    continue
                local = ref.split("#", 1)[0]
                linked = (path.parent / local).resolve() if local else path
                self.assertTrue(linked.is_relative_to(p), (path, ref))
                self.assertTrue(linked.is_dir() if local.endswith("/") else linked.is_file(), (path, ref))
                if linked.suffix == ".md":
                    pending.append(linked)

    def test_first_asset_defines_its_own_category(self):
        p = self.root / "Titles"
        run(self.root, HERE / "new_project.py", p)
        materials = p / "Materials"
        self.assertEqual([x.name for x in materials.iterdir()], ["README.md"])
        self.assertEqual((materials / "README.md").read_bytes(), (TEMPLATE / "Materials/README.md").read_bytes())
        path = materials / "Lettering/title-v1/title.svg"
        path.parent.mkdir(parents=True)
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Title</text></svg>', encoding="utf-8")
        row = dict(id="title-v1", version="1", kind="original", path=path.relative_to(p).as_posix(),
                   bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   depends_on=[], source={"status": "reviewed", "note": "Original test text"},
                   rights={"status": "reviewed", "note": "Local fixture"})
        for key in ("kind", "bytes"):
            with self.subTest(missing=key):
                put(p / "Studio/assets.json", [{k: v for k, v in row.items() if k != key}])
                self.assertIn("Inventory incomplete", run(p, CHECK, ok=False))
        put(p / "Studio/assets.json", [row])
        pin = {"title-v1": {key: row[key] for key in ("version", "path", "depends_on", "sha256")}}
        put(p / FIRST / "Processing/v001/assets.json", pin)
        self.assertIn("title-v1 -> S01_EP001_SQ010_SH0010.Processing.v001", run(p, CHECK))
        self.assertEqual([x for x in materials.iterdir() if x.is_dir()], [materials / "Lettering"])

    def test_clean_start_refuses_overwrite(self):
        p = self.root / "新工程 Video"
        run(self.root, HERE / "new_project.py", p)
        self.assertEqual((p / "AGENTS.md").read_bytes(), (TEMPLATE / "AGENTS.md").read_bytes())
        self.assertEqual(load(p / "Studio/assets.json"), [])
        self.assertEqual(load(p / "Archive/holds.json"), [])
        self.assertFalse((p / DRAW).exists())
        self.assertTrue((p / STAGE).is_file())
        project = load(p / "Studio/project.json")
        self.assertIs(project["example"], False)
        self.assertEqual([row["kind"] for row in project["units"]], ["season", "episode", "sequence", "shot"])
        self.assertEqual(load(p / "Studio/tools.json"), {})
        self.assertFalse((p / SEGMENT).exists())
        draft = p / FIRST / "Processing/v001"
        for path in ("Research", "Plans", "Experiments", "Cache/Simulation", "Cache/Renders",
                     "Cache/Proxies", "Previews", "Reports", "Logs", "Build", "Output"):
            self.assertTrue((draft / path).is_dir(), path)
        self.assertFalse((draft / "Reports/release.json").exists())
        self.assertEqual(load(draft / "Build/recipe.json")["state"], "planning")
        self.assertFalse(list(p.rglob("report.json")))
        self.assertEqual(len(list(p.rglob("manifest.json"))), 1)
        self.assertIn("Inventory OK", run(p, CHECK))
        self.assertIn("register materials", run(p, CHECK, "--ledger", ok=False))
        (p / "README.md").write_text("keep", encoding="utf-8")
        self.assertIn("already exists", run(self.root, HERE / "new_project.py", p, ok=False))
        self.assertEqual((p / "README.md").read_text(encoding="utf-8"), "keep")

    def test_shared_material_is_preserved_when_a_draft_is_retired(self):
        p = self.project
        before = (p / SKY).read_bytes()
        self.assertIn("gold-v1 -> no declared consumers [archive hold]", run(p, CHECK))
        status = p / SHOT / "Studio/status.json"
        (p / DRAFT).rename(self.root / "retired")
        self.assertIn("missing version", run(p, CHECK, ok=False))
        put(status, {**load(status), "Processing": []})
        usage = run(p, CHECK)
        self.assertIn("sky-v1 -> lift.Finished.v001, drift.Finished.v001", usage)
        self.assertIn("blue-v1 -> no declared consumers", usage)
        self.assertEqual(before, (p / SKY).read_bytes())

    def test_missing_shot_stops_report(self):
        (self.project / SHOT).rename(self.root / "missing")
        self.assertIn("STOP", run(self.project, CHECK, "--cache-report", ok=False))

    def test_unknown_version_blocks_check(self):
        (self.project / SHOT / "Processing/v777").mkdir()
        self.assertIn("unregistered", run(self.project, CHECK, ok=False))

    def test_changed_input_blocks_rebuild_and_inventory(self):
        p = self.project
        (p / SKY).write_text("{}", encoding="utf-8")
        self.assertIn("changed material", run(p, CHECK, ok=False))
        self.assertIn("changed asset", run(p, DRAW, CUT, ok=False))

    def test_example_cannot_be_promoted_as_real_approval(self):
        p = self.project
        plan = p / "Studio/project.json"
        put(plan, {**load(plan), "example": False})
        self.assertIn("record real approval", run(p, CHECK, ok=False))

    def test_release_drift_stops_recovery(self):
        p = self.project
        path = p / SHOT / "Finished/v001/Build/recipe.json"
        put(path, {**load(path), "curve": [[1, 1], [2, 2], [3, 3]]})
        self.assertIn("changed", run(p, CHECK, ok=False))
        self.assertIn("changed", run(p, DRAW, CUT, ok=False))

    def test_draft_locks_cover_nested_build_inputs_but_never_approve(self):
        p = self.project
        extra = p / DRAFT / "Build/camera/key.json"
        extra.parent.mkdir()
        put(extra, [1, 2, 3])
        doc = json.loads(run(p, CHECK, "--locks", DRAFT))
        self.assertEqual(set(doc), {"locks"})
        self.assertEqual(doc["locks"]["Build/camera/key.json"], hashlib.sha256(extra.read_bytes()).hexdigest())
        self.assertNotIn("Experiments/README.md", doc["locks"])
        self.assertFalse((p / DRAFT / "report.json").exists())
        self.assertIn("choose a registered", run(p, CHECK, "--locks", CUT, ok=False))

    def test_cache_report_is_scoped_and_read_only(self):
        p = self.project
        cache = p / DRAFT / "Cache/Renders"
        cache.mkdir(parents=True)
        (cache / "test").write_bytes(b"123")
        (p / DRAFT / "Experiments/note").write_bytes(b"preserve")
        report = json.loads(run(p, CHECK, "--cache-report"))
        self.assertEqual(report["logical_bytes"], 3)
        self.assertEqual(report["caches"][0]["path"], (DRAFT / "Cache").as_posix())
        self.assertEqual((cache / "test").read_bytes(), b"123")

    def test_releasing_a_shot_keeps_old_cut_pinned(self):
        p = self.project
        original = run(p, DRAW, CUT)
        output = run(p, DRAW, DRAFT).strip().split()[-1]
        release = SHOT / "Finished/v002"
        candidate = self.root / "candidate"
        run(p, STAGE, DRAFT, "--to", candidate)
        (candidate / release).rename(p / release)
        (p / DRAFT).rename(self.root / "archived-work")
        status = p / SHOT / "Studio/status.json"
        put(status, {**load(status), "Processing": [], "Finished": ["v001", "v002"], "selected": "v002"})
        self.assertIn("blue-v1 -> drift.Finished.v002", run(p, CHECK))
        self.assertIn(output, run(p, DRAW, release))
        self.assertEqual(run(p, DRAW, CUT), original)

    def test_stage_only_approved_method_and_deliverables_and_rebuild_in_isolation(self):
        p = self.project
        draft = p / DRAFT
        for sub in ("Research", "Plans", "Experiments", "Cache/Simulation", "Cache/Renders",
                    "Cache/Proxies", "Logs", "Reports", "Previews", "Output"):
            (draft / sub).mkdir(parents=True, exist_ok=True)
            (draft / sub / "discard.tmp").write_bytes(b"trial")
        report = draft / "Reports/release.json"
        files = {"Output/movie.mp4": b"mock delivery", "Output/preview.mp4": b"mock preview"}
        for name, data in files.items():
            (draft / name).write_bytes(data)
        put(report, {**load(report), "outputs": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}})
        expected = {"Build/recipe.json", "manifest.json", "assets.json", "tools.json", "report.json", *files}
        plan = json.loads(run(p, STAGE, DRAFT))
        self.assertEqual(set(plan["files"]), expected)
        candidate = self.root / "candidate"
        release = SHOT / "Finished/v002"
        self.assertFalse((p / release).exists())
        run(p, STAGE, DRAFT, "--to", candidate)
        out = candidate / release
        self.assertEqual({x.relative_to(out).as_posix() for x in out.rglob("*") if x.is_file()}, expected)
        for name, data in files.items():
            self.assertEqual((out / name).read_bytes(), data)
        self.assertTrue((draft / "Cache/Renders/discard.tmp").exists())
        self.assertIn("already exists", run(p, STAGE, DRAFT, "--to", candidate, ok=False))
        for sub in ("Materials", "Tools"):
            shutil.copytree(p / sub, candidate / sub)
        (out / "Output").rename(self.root / "excluded-outputs")
        self.assertEqual(run(candidate, DRAW, release), run(p, DRAW, DRAFT))

    def test_stage_stops_on_unreviewed_method_or_unsafe_output(self):
        p = self.project
        target = self.root / "candidate"
        report = p / DRAFT / "Reports/release.json"
        put(report, {**load(report), "outputs": {"Previews/discard.mp4": "bad"}})
        self.assertIn("unverified delivery", run(p, STAGE, DRAFT, "--to", target, ok=False))
        (p / DRAFT / "Build/unreviewed.txt").write_text("trial", encoding="utf-8")
        self.assertIn("reviewed inputs differ", run(p, STAGE, DRAFT, "--to", target, ok=False))
        self.assertFalse(target.exists())

    def test_approved_record_requires_the_exact_primary_delivery(self):
        p = self.project
        report = p / DRAFT / "Reports/release.json"
        data = {**load(report), "review": "approved", "approval_ref": "test-only"}
        put(report, data)
        self.assertIn("primary output", run(p, STAGE, DRAFT, ok=False))
        name = "Output/movie.mp4"
        movie = p / DRAFT / name
        movie.parent.mkdir()
        movie.write_bytes(b"mock")
        put(report, {**data, "outputs": {name: hashlib.sha256(movie.read_bytes()).hexdigest()}})
        self.assertIn(name, json.loads(run(p, STAGE, DRAFT))["files"])
        movie.write_bytes(b"changed")
        self.assertIn("unverified delivery", run(p, STAGE, DRAFT, ok=False))

    @unittest.skipUnless(os.name == "posix", "link privileges vary on Windows")
    def test_outside_link_under_cache_is_rejected(self):
        p = self.project
        (p / DRAFT / "Cache").mkdir()
        (p / DRAFT / "Cache/other").symlink_to(self.root)
        self.assertIn("linked cache", run(p, CHECK, "--cache-report", ok=False))

    @unittest.skipUnless(os.name == "posix", "AVT ledger requires POSIX")
    def test_toolkit_ledger_tracks_both_levels(self):
        p = self.project
        ledger = p / "ledger.generated.json"
        ledger.write_text(run(p, CHECK, "--ledger"), encoding="utf-8")
        program = HERE.parent / "tools/asset-ledger/asset_ledger.py"
        report = json.loads(run(p, program, ledger, "--impact", "sky-v1", "--json"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["impact"]["direct"],
                         ["drift.Finished.v001", "drift.Processing.v002", "lift.Finished.v001"])
        self.assertEqual(report["impact"]["indirect"], ["open.Finished.v001"])

    def test_rebuild_without_unfinished_work_indexes_or_existing_outputs(self):
        p = self.project
        self.assertIn("48 frames", run(p, DRAW, DRAFT))
        expected = load(p / CUT / "report.json")["rgb_sha256"]
        clean = self.root / "restore"
        shutil.copytree(p, clean, ignore=shutil.ignore_patterns("Studio", "Archive", "Processing", "Output"))
        self.assertIn("96 frames at 24 fps, RGB SHA-256 " + expected, run(clean, DRAW, CUT))
        self.assertFalse(list(clean.rglob("*.mp4")))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "optional video tools missing")
    def test_missing_video_can_be_replaced_without_overwriting_a_delivery(self):
        if b"libx264 " not in subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"]):
            self.skipTest("optional libx264 missing")
        p = self.project
        movie = p / CUT / "Output/movie.mp4"

        def build():
            run(p, DRAW, CUT, "--write")
            info = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", movie]))
            stream, = info["streams"]
            self.assertEqual((stream["width"], stream["height"], stream["avg_frame_rate"],
                              stream["nb_read_frames"]), (320, 180, "24/1", "96"))
            raw = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", movie,
                                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
            self.assertEqual(len(raw), 320 * 180 * 3 * 96)
            return hashlib.sha256(raw).digest()

        first = build()
        before = movie.read_bytes()
        self.assertIn("already exists", run(p, DRAW, CUT, "--write", ok=False))
        self.assertEqual(movie.read_bytes(), before)
        movie.unlink()  # Only this test's freshly generated output in its private temporary tree.
        (p / SHOT / "Processing").rename(self.root / "excluded")
        self.assertEqual(first, build())


if __name__ == "__main__":
    unittest.main(verbosity=2)
