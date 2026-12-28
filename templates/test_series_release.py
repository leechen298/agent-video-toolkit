"""Offline integration tests. Only temporary synthetic series are written."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/series_demo.py"
spec = importlib.util.spec_from_file_location("series_demo", EXAMPLE)
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)

DRAFT = demo.SEQ + "SH0010/Processing/v001"
RELEASE = demo.SEQ + "SH0010/Finished/v001"
STAGE = "Tools/stage_release.py"
VERIFY = "Tools/verify_release.py"


def cli(root, *args, fail=False, env=None):
    result = subprocess.run([sys.executable, "-B", *map(str,args)], cwd=root, capture_output=True,
                            text=True, encoding="utf-8", timeout=30, env=env)
    if fail:
        if result.returncode == 0 or "Traceback" in result.stderr or not result.stderr.strip():
            raise AssertionError("Expected a clean refusal: " + result.stdout + result.stderr)
        return result.stderr
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def tree(root):
    return {p.relative_to(root).as_posix():demo.sha(p) for p in root.rglob("*") if p.is_file()}


def apng_frames(data):
    """Read actual image chunks, including timing, checksums and complete scanlines."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("invalid PNG")
    i, frames, order, delays = 8, [], 0, []
    while i < len(data):
        length, tag = struct.unpack_from(">I4s", data, i)
        content = data[i+8:i+8+length]
        if zlib.crc32(tag+content) != struct.unpack_from(">I", data, i+8+length)[0]:
            raise ValueError("PNG checksum differs")
        if tag == b"IHDR" and struct.unpack(">IIBBBBB",content) != (480,270,8,3,0,0,0):
            raise ValueError("wrong image format")
        if tag in (b"fcTL",b"fdAT"):
            if int.from_bytes(content[:4],"big") != order:
                raise ValueError("nonsequential APNG frames")
            order += 1
        if tag == b"fcTL":
            delays.append(struct.unpack_from(">HH", content, 20))
        if tag in (b"IDAT", b"fdAT"):
            raw = zlib.decompress(content if tag == b"IDAT" else content[4:])
            if len(raw) != 481 * 270 or any(raw[::481]):
                raise ValueError("unexpected scanline layout")
            frames.append(hashlib.sha256(raw).digest())
        i += 12 + length
    if tag != b"IEND" or i != len(data):
        raise ValueError("missing PNG terminator")
    if delays != [(1, 24)] * len(frames):
        raise ValueError("missing or incorrect frame duration")
    return frames


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.seed = Path(tmp.name).resolve() / "Synthetic series"
        demo.prepare(cls.seed)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "练习"
        shutil.copytree(self.seed, self.project)
        self.draft = self.project / DRAFT
        self.report = self.draft / "Reports/release.json"
        self.stage = self.root / "rehearsal"
        self.release = self.stage / RELEASE

    def stage_shot(self):
        return cli(self.project, STAGE, DRAFT, "--json", "--to", self.stage)

    def adopt(self):
        """Register a checked Finished version, then take its indexes offline."""
        original = self.stage_shot()
        release = self.project / RELEASE
        shot = release.parent.parent
        shutil.copytree(self.release, release)
        status = shot / "Studio/status.json"
        (shot / "Processing").rename(self.root / "retired-draft")
        demo.put(status, dict(demo.get(status), Processing=[], Finished=["v001"], selected="v001"))
        self.assertTrue(cli(self.project, "Tools/check.py", "--json")["ok"])
        (self.project / "Studio").rename(self.root / "offline-index")
        (shot / "Studio").rename(self.root / "offline-shot")
        return original["report_sha256"]

    def rejected(self, draft=DRAFT):
        why = cli(self.project, STAGE, draft, "--to", self.stage, fail=True)
        self.assertFalse(self.stage.exists())
        return why

    def test_preview_is_read_only_and_selective(self):
        for name in ("Cache/Renders", "Previews", "Research", "Experiments", "Logs", "Output"):
            (self.draft / name / "trial.bin").write_bytes(b"leave behind")
        (self.project / "Tools/unrelated.py").write_text("raise SystemExit(1)", encoding="utf-8")
        before = tree(self.project)
        planned = cli(self.project, STAGE, DRAFT)
        self.assertFalse(self.stage.exists())
        self.assertFalse(planned["staged"])
        self.assertEqual(self.stage_shot(),dict(planned,staged=True))
        self.assertEqual(tree(self.project),before)
        expected = {"Tools/check.py", VERIFY, demo.ART, demo.RAMP, demo.PROGRAM, demo.HELPER}
        expected.update(RELEASE + "/" + name for name in
                        ("assets.json","manifest.json","tools.json","Build/recipe.json",
                         "Build/shot.json","report.json",demo.MOVIE))
        self.assertEqual(set(planned["files"]),expected)
        self.assertEqual(set(tree(self.stage)),expected)
        self.assertEqual(self.report.read_bytes(),(self.release / "report.json").read_bytes())
        self.assertFalse((self.stage / demo.ART).samefile(self.project / demo.ART))

    def test_reviewed_alternative_and_nested_editable_input(self):
        demo.put(self.draft / "Build/Cameras/key.json",{"speed":2})
        extra = "Output/Approval/frame.txt"
        demo.put(self.draft / extra,"second checked output")
        data = demo.get(self.report)
        data["locks"] = cli(self.project,"Tools/check.py","--locks",DRAFT)["locks"]
        data["outputs"][extra] = demo.sha(self.draft / extra)
        demo.put(self.report,data)
        self.stage_shot()
        self.assertTrue((self.release / "Build/Cameras/key.json").is_file())
        self.assertTrue((self.release / extra).is_file())
        (self.release / extra).unlink()
        cli(self.stage,VERIFY,RELEASE,fail=True)
        result = cli(self.stage,VERIFY,RELEASE,"--inputs-only","--json")
        self.assertEqual(result["missing_outputs"],[extra])

    def test_only_current_approval_can_stage(self):
        data = demo.get(self.report)
        self.report.unlink()
        self.rejected()
        for changes in ({"approval_ref":" "},{"review":"pending"},{"outputs":{}},
                        {"outputs":{"Previews/trial.png":"0"*64}},{"notes":"unreviewed field"}):
            with self.subTest(changes=changes):
                demo.put(self.report,dict(data,**changes))
                self.rejected()
        self.report.write_text('{"review":"approved","review":"approved"}',encoding="utf-8")
        self.assertIn("duplicate",self.rejected())

    def test_draft_must_match_locks_and_selected_outputs(self):
        for name in (demo.ART,demo.PROGRAM,demo.HELPER,DRAFT+"/Build/shot.json",DRAFT+"/"+demo.MOVIE):
            with self.subTest(name=name):
                source = self.project / name
                clean = source.read_bytes()
                source.write_bytes(clean+b" ")
                self.rejected()
                source.write_bytes(clean)
        (self.draft / "Build/accidental.bin").write_bytes(b"x")
        self.rejected()

    def test_paths_and_collision_are_refused(self):
        for name in ("../"+DRAFT, str(self.draft), RELEASE, DRAFT+"/../v001",DRAFT.replace("SH0010","SH0000")):
            with self.subTest(name=name):
                self.rejected(name)
        for path in (self.project/"release",self.project/"../other",self.root/"missing/child"):
            cli(self.project,STAGE,DRAFT,"--to",path,fail=True)
            self.assertFalse(path.exists())
        self.stage.mkdir()
        guard = self.stage / "keep.txt"
        guard.write_bytes(b"keep")
        cli(self.project,STAGE,DRAFT,"--to",self.stage,fail=True)
        self.assertEqual(guard.read_bytes(),b"keep")

    @unittest.skipUnless(os.name=="posix","link and FIFO support varies")
    def test_symlinks_hardlinks_and_pipes(self):
        link = self.root / "link"
        link.symlink_to(self.root,target_is_directory=True)
        cli(self.project,STAGE,DRAFT,"--to",link/"child",fail=True)
        self.assertFalse((self.root / "child").exists())
        real = self.root / "real"
        self.report.rename(real)
        self.report.symlink_to(real)
        self.rejected()
        self.report.unlink()
        self.report.hardlink_to(real)
        self.rejected()
        self.report.unlink()
        os.mkfifo(self.report)
        self.rejected()

    def test_standalone_restoration_detects_tampering(self):
        original = self.stage_shot()
        self.project.rename(self.root/"absent")
        before = tree(self.stage)
        cmd = [VERIFY,RELEASE,"--report-sha256",original["report_sha256"],"--json"]
        self.assertTrue(cli(self.stage,*cmd)["ok"])
        self.assertEqual(before,tree(self.stage))
        for path in (demo.ART,demo.RAMP,demo.PROGRAM,demo.HELPER,RELEASE+"/Build/shot.json",
                     RELEASE+"/report.json",RELEASE+"/"+demo.MOVIE):
            with self.subTest(path=path):
                file = self.stage / path
                clean = file.read_bytes()
                file.write_bytes(clean + b" ")
                cli(self.stage,*cmd,"--inputs-only",fail=True)
                file.write_bytes(clean)
        for path in ("Studio/secret.json","Tools/extra.txt",RELEASE+"/Output/other.png",RELEASE+"/Logs/t.log"):
            with self.subTest(extra=path):
                extra = self.stage / path
                demo.put(extra, {})
                cli(self.stage,*cmd,fail=True)
                extra.unlink()
                if not any(extra.parent.iterdir()):
                    extra.parent.rmdir()
        (self.release / demo.MOVIE).unlink()
        (self.release / "Output").rmdir()
        cli(self.stage,*cmd,fail=True)
        self.assertEqual(cli(self.stage,*cmd,"--inputs-only")["missing_outputs"],[demo.MOVIE])
        self.assertEqual(demo.draw(self.stage,RELEASE),original["outputs"][demo.MOVIE])
        unchanged = tree(self.stage)
        with self.assertRaises(ValueError):
            demo.draw(self.stage,RELEASE)
        self.assertEqual(tree(self.stage), unchanged)
        self.assertTrue(cli(self.stage,*cmd)["ok"])

    def test_finished_full_copy_and_explicit_input_filter(self):
        anchor = self.adopt()
        expected = tree(self.project)
        command = [STAGE, RELEASE, "--report-sha256", anchor, "--json"]
        copy = self.root / "complete"
        planned = cli(self.project, *command)
        self.assertFalse(planned["staged"])
        self.assertEqual(planned["mode"], "complete")
        self.assertEqual(cli(self.project, *command, "--to", copy), dict(planned, staged=True))
        self.assertEqual(tree(copy), tree(self.stage))
        self.assertTrue(cli(copy, VERIFY, RELEASE, "--report-sha256", anchor, "--json")["ok"])

        restore = self.root / "inputs"
        result = cli(self.project, *command, "--inputs-only", "--to", restore)
        self.assertEqual(result["mode"], "inputs")
        self.assertEqual(result["outputs"], planned["outputs"])
        self.assertEqual(set(planned["files"]) - set(result["files"]), {RELEASE + "/" + demo.MOVIE})
        self.assertEqual(set(tree(restore)), set(result["files"]))
        self.assertFalse((restore / RELEASE / "Output").exists())
        check = cli(restore, VERIFY, RELEASE, "--inputs-only", "--report-sha256", anchor, "--json")
        self.assertEqual(check["missing_outputs"], [demo.MOVIE])
        cli(self.project, *command, "--inputs-only", "--to", restore, fail=True)
        cli(self.project, *command, "--to", self.project / "forbidden", fail=True)
        self.assertEqual(tree(self.project), expected)

    def test_finished_without_output_directory_rebuilds_in_isolation(self):
        anchor = self.adopt()
        (self.project / RELEASE / "Output").rename(self.root / "offline-output")
        restore = self.root / "restore"
        command = [STAGE, RELEASE, "--report-sha256", anchor, "--to", restore, "--json"]
        cli(self.project, *command, fail=True)
        self.assertFalse(restore.exists())
        result = cli(self.project, *command, "--inputs-only")
        self.project.rename(self.root / "offline-project")
        self.stage.rename(self.root / "offline-first-stage")
        check = [VERIFY, RELEASE, "--report-sha256", anchor, "--json"]
        cli(restore, *check, fail=True)
        self.assertEqual(cli(restore, *check, "--inputs-only")["missing_outputs"], [demo.MOVIE])
        self.assertEqual(demo.draw(restore, RELEASE), result["outputs"][demo.MOVIE])
        self.assertTrue(cli(restore, *check)["ok"])

    def test_finished_inputs_only_still_checks_present_outputs_approval_and_inputs(self):
        anchor = self.adopt()
        restore = self.root / "restore"
        command = [STAGE, RELEASE, "--inputs-only"]
        self.assertEqual(cli(self.project, *command)["report_sha256"], anchor)
        release = self.project / RELEASE

        def rejects(*flags):
            cli(self.project, *command, "--to", restore, *flags, fail=True)
            self.assertFalse(restore.exists())

        rejects("--report-sha256", "0"*64)
        extra = release / "Output/unreviewed.txt"
        extra.write_bytes(b"ignore me")
        rejects()
        extra.unlink()
        (release / demo.MOVIE).write_bytes(b"changed")
        rejects()
        (release / demo.MOVIE).unlink()
        original = demo.get(release / "report.json")
        for change in ({"review": "pending"}, {"approval_ref": ""}, {"locks": {}}, {"outputs": {}}):
            demo.put(release / "report.json", dict(original, **change))
            rejects()
        demo.put(release / "report.json", original)
        for path in (demo.ART, demo.RAMP, demo.HELPER, demo.PROGRAM, RELEASE + "/Build/shot.json",
                     RELEASE + "/manifest.json", RELEASE + "/assets.json", RELEASE + "/tools.json"):
            with self.subTest(changed=path):
                source = self.project / path
                clean = source.read_bytes()
                source.write_bytes(clean + b" ")
                rejects()
                source.write_bytes(clean)
        self.assertEqual(cli(self.project, *command)["report_sha256"], anchor)
        (release / "report.json").unlink()
        rejects()

    def test_draft_requires_outputs_even_when_report_digest_matches(self):
        anchor = demo.sha(self.report)
        args = [STAGE, DRAFT, "--to", self.stage]
        cli(self.project, *args, "--inputs-only", fail=True)
        cli(self.project, *args, "--report-sha256", "0"*64, fail=True)
        self.assertFalse(self.stage.exists())
        self.assertEqual(cli(self.project, STAGE, DRAFT, "--report-sha256", anchor), cli(self.project, STAGE, DRAFT))
        (self.draft / demo.MOVIE).unlink()
        cli(self.project, *args, "--report-sha256", anchor, fail=True)
        self.assertFalse(self.stage.exists())

    def test_documented_commands_are_inert(self):
        other = self.project / demo.SEQ / "SH0020/Processing/v001"
        (other / "Reports/release.json").unlink()
        for path in [self.project / "Studio/tools.json", self.draft / "tools.json", other / "tools.json"]:
            tools = demo.get(path)
            tools["lantern-v1"]["command"] = "touch UNEXPECTED"
            demo.put(path,tools)
        data = demo.get(self.report)
        data["locks"] = cli(self.project,"Tools/check.py","--locks",DRAFT)["locks"]
        demo.put(self.report,data)
        self.stage_shot()
        cli(self.stage,VERIFY,RELEASE,"--json")
        for path in [self.stage, self.project]:
            self.assertFalse((path/"UNEXPECTED").exists())

    def test_only_adjacent_verifiers_with_or_without_safe_path(self):
        external = self.root / "other packages"
        external.mkdir()
        tripwire = 'raise SystemExit("Loaded an unrelated module")\n'
        for name in ("check.py", "verify_release.py"):
            (external / name).write_text(tripwire, encoding="utf-8")
        for name in ("json.py", "argparse.py"):
            (self.project / "Tools" / name).write_text(tripwire, encoding="utf-8")
        for i, option in enumerate(("", "1")):
            env = dict(os.environ, PYTHONPATH=str(external), PYTHONSAFEPATH=option)
            result = cli(self.project, STAGE, DRAFT, "--to", f"../copy-{i}", "--json", env=env)
            self.assertTrue(result["staged"])
            proof = cli(self.root / f"copy-{i}", VERIFY, RELEASE, "--json", env=env)
            self.assertEqual(proof["report_sha256"], result["report_sha256"])

    def test_preview_rejects_its_template_tree(self):
        # Exercise the guard in a disposable copy, even if the guard regresses.
        templates = self.root / "starter/templates"
        nested = templates / "video-project/Tools"
        nested.mkdir(parents=True)
        script = templates.parent / "examples/series_demo.py"
        script.parent.mkdir()
        shutil.copyfile(demo.HERE / script.name, script)
        for path in (script.parent / "watch", templates / "watch", nested / "watch"):
            reason = cli(self.root, script, "--preview", path, fail=True)
            self.assertIn("outside templates", reason)
            self.assertFalse(path.exists())

    def test_rehearsal_and_clean_animated_previews(self):
        preview = self.root / "watch"
        data = cli(self.project,demo.HERE/"series_demo.py","--json","--preview","../watch")
        self.assertTrue(data["ok"] and data["synthetic"] and data["shared"]["archive_only"])
        self.assertIs(data["finished_rebuilt"], True)
        self.assertEqual(len(data["shared"]["before"]),2)
        self.assertEqual(len(data["shared"]["after_unpin"]),1)
        self.assertIn(".Finished.",data["shared"]["after_release"][0])
        self.assertEqual(set(tree(preview)),{"01-dusk.png","02-night.png"})
        for name, shot in zip(data["previews"],data["shots"],strict=True):
            self.assertTrue(shot["identical"])
            self.assertEqual(demo.sha(preview/name),shot["sha256"])
            frames = apng_frames((preview/name).read_bytes())
            self.assertEqual(len(frames),48)
            self.assertGreater(len(set(frames)),40)
        before = tree(preview)
        cli(self.root,demo.HERE/"series_demo.py","--preview",preview,fail=True)
        self.assertEqual(before,tree(preview))


if __name__ == "__main__":
    unittest.main()
