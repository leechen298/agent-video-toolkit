"""Public v1 fixtures exercise the real entry point without the production catalog."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import avt_catalog as catalog
import avt_cli as cli


def pair(en, zh):
    return {"en": en, "zh": zh, "ja": "日本語の例"}


def fixture():
    item = dict(
        id="ffprobe", kind="catalog", type="software",
        title=pair("FFprobe", "FFprobe"),
        summary=pair("Inspect audio streams.", "检查音轨。"),
        categories=["quality-control", "audio"], tags=["audio", "音轨"],
        evidence="research",
        links=[{"label": "FFmpeg", "url": "https://ffmpeg.org/ffprobe.html"}],
        related=[], license="Check source", platforms=["macOS", "Linux"], cost="free",
        sections=[{"heading": pair("Usage", "用法"), "body": pair("Read the time base.", "检查时基。")}],
        command="ffprobe -show_streams clip.mov"
    )
    report = dict(
        id="codec-report", kind="benchmark", type="media",
        title=pair("Bad fixture", "坏样本"), summary=pair("Expected failure.", "预期失败。"),
        categories=["quality-control"], tags=["codec"], evidence="local", links=[],
        related=["ffprobe"], verdict="fail", date="2024-02-29",
        sections=[
            {"heading": pair("Method", "方法"), "body": pair("Open an empty file.", "传入空文件。")},
            {"heading": pair("Result", "结果"), "body": pair("Reader failed.", "读取失败。")},
            {"heading": pair("Limits", "局限"), "body": pair("Only one fixture.", "仅限一个样本。")}
        ]
    )
    return item, report


class LibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "schemas").mkdir()
        shutil.copyfile(ROOT / "schemas/categories.json", self.root / "schemas/categories.json")
        self.item, self.report = fixture()
        self.save()

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def save(self):
        self.write("catalog/apps.json", [self.item])
        self.write("benchmarks/probes.json", [self.report])

    def run_cli(self, *args, code=0):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["avt", *args]), contextlib.redirect_stdout(stdout), \
                contextlib.redirect_stderr(stderr):
            status = cli.main(self.root)
        self.assertEqual(status, code, stderr.getvalue())
        if status:
            self.assertFalse(stdout.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            return stderr.getvalue()
        self.assertFalse(stderr.getvalue())
        return stdout.getvalue()

    def query(self, *args):
        return json.loads(self.run_cli(*args, "--json"))

    def test_real_executable_from_another_directory(self):
        (self.root / "scripts").mkdir()
        for name in ("avt", "scripts/avt_cli.py", "scripts/avt_catalog.py"):
            shutil.copyfile(ROOT / name, self.root / name)
        result = subprocess.run([sys.executable, "-B", str(self.root / "avt"), "export"],
                                cwd=self.root / "catalog", capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout), self.query("export"))
        self.assertNotIn(str(self.root), result.stdout.decode("utf-8"))

    def test_selection_order_and_consistent_json(self):
        self.write("catalog/aaa.json", [dict(self.item, id="ffmpeg")])
        self.write("tools/src/package.json", {"ignored": True})
        self.write("catalog/deep/test.json", [self.item])
        one = self.run_cli("export")
        self.assertEqual(self.run_cli("export"), one)
        data = json.loads(one)
        self.assertEqual(set(data), {"version", "categories", "items"})
        self.assertEqual(data["version"], 1)
        self.assertEqual([x["id"] for x in data["items"]], ["ffmpeg", "ffprobe", "codec-report"])
        self.assertEqual(self.query("check")["items"], 3)
        self.assertEqual(len(self.query("categories")), 18)
        self.assertEqual(data["items"][1], self.item)

    def test_english_default_with_explicit_language_switch(self):
        self.item["title"]["ja"] = "音声の確認"
        self.item["tags"].extend(["manual-review", "日文别名", "キーワード"])
        self.save()
        with patch.dict(os.environ, {"LANG": "zh_CN.UTF-8"}):
            self.assertIn("Inspect audio streams.", self.run_cli("show", "ffprobe"))
            self.assertNotIn("日文别名", self.run_cli("show", "ffprobe"))
            self.assertNotIn("キーワード", self.run_cli("show", "ffprobe"))
            self.assertIn("キーワード", self.run_cli("show", "ffprobe", "--lang", "ja"))
            self.assertIn("日文别名", self.run_cli("show", "ffprobe", "--lang", "zh"))
            self.assertEqual(self.query("search", "キーワード"), [self.item])
            self.assertIn("音声の確認", self.run_cli("show", "ffprobe", "--lang", "ja"))
            self.assertIn("利用条件", self.run_cli("search", "音声", "--lang", "ja"))
            self.assertEqual(self.query("search", "音声"), [self.item])
            self.assertEqual(self.query("search", "音声", "--lang", "zh"), [self.item])

    def test_languages_and_combined_filters(self):
        self.assertEqual(self.query("search", "ＴＩＭＥ", "音轨", "--category", "audio",
                                    "--kind", "catalog", "--type", "software", "--cost", "free",
                                    "--tag", "Audio", "--platform", "linux"), [self.item])
        self.assertEqual(self.query("search", "missing-tag"), [])
        self.assertEqual(self.query("search", "--verdict", "fail", "--evidence", "local"), [self.report])
        self.assertEqual(self.query("search", "--tested"), [self.item])
        self.assertEqual(self.query("search", "--evidence", "research"), [self.item])
        self.assertEqual(self.query("search", "--tested", "--verdict", "pass"), [])
        self.assertEqual(self.query("search", "--evidence", "local"), [self.report])
        self.assertEqual(self.query("search", "--limit", "1"), [self.item])
        self.assertIn("检查音轨", self.run_cli("show", "ffprobe", "--lang", "zh"))
        self.assertIn("Inspect audio", self.run_cli("show", "ffprobe", "--lang", "en"))
        self.assertEqual(self.query("search", "ffprobe")[0]["id"], "ffprobe")

    def test_bidirectional_navigation_preserves_negative_findings(self):
        self.assertEqual(self.query("show", "ffprobe"), dict(self.item, backlinks=["codec-report"]))
        self.assertEqual(self.query("related", "ffprobe", "--kind", "benchmark"), [self.report])
        self.assertEqual(self.query("related", "codec-report"), [self.item])
        self.assertEqual(self.query("related", "codec-report", "--kind", "benchmark"), [])
        self.item["related"] = ["codec-report"]
        self.save()
        self.assertEqual(self.query("related", "ffprobe"), [self.report])
        self.assertIn("Unknown ID", self.run_cli("show", "unknown", "--json", code=1))

    def test_not_a_command_runner_or_downloader(self):
        self.item.update(version="v1", command="echo example", download={
            "url": "https://example.org/asset.glb", "bytes": 1, "sha256": "a" * 64,
        })
        self.save()
        with patch("subprocess.Popen", side_effect=AssertionError), \
                patch("socket.getaddrinfo", side_effect=AssertionError), \
                patch("os.system", side_effect=AssertionError):
            self.assertEqual(self.query("show", "ffprobe")["command"], "echo example")
            self.assertEqual(self.query("export")["items"][0], self.item)
            self.assertIn("ffprobe", self.query("doctor")["on_path"])

    def test_bad_records(self):
        for change in (
            {"id": "bad_id"}, {"type": "not a slug"}, {"kind": "recipe"},
            {"title": {"en": "only"}}, {"summary": pair(" ", "测试")}, {"label": "unknown"},
            {"title": {"en": "Missing Japanese", "zh": "缺日文"}},
            {"tags": []}, {"tags": ["valid", {}]}, {"related": ["missing"]},
            {"related": ["ffprobe"]}, {"related": ["codec-report", "codec-report"]},
            {"categories": ["unknown"]}, {"sections": []}, {"sections": [{"body": 0}]},
            {"links": []}, {"links": [{"url": "https://example.org"}]},
            {"cost": "trial"}, {"license": None}, {"date": "2025-02-29"},
            {"date": "20240101"}, {"verdict": "conditional"}, {"evidence": "local"},
            {"evidence": "production"}, {"entry": "does-not-exist"},
            {"platforms": "macOS"}, {"title": pair("<iframe>", "示例")},
            {"tags": ["line" + chr(27)]}
        ):
            with self.subTest(change=change):
                self.write("catalog/apps.json", [dict(self.item, **change)])
                with self.assertRaises(ValueError):
                    catalog.load(self.root)
        for key in ("license", "platforms", "cost", "links"):
            self.write("catalog/apps.json", [{k: v for k, v in self.item.items() if k != key}])
            with self.assertRaises(ValueError):
                catalog.load(self.root)

    def test_structural_evidence_requirements(self):
        for change in ({"related": []}, {"verdict": "looks-great"}, {"evidence": "unknown"},
                       {"evidence": "official"}, {"evidence": "community"}):
            self.write("benchmarks/probes.json", [dict(self.report, **change)])
            with self.assertRaises(ValueError):
                catalog.load(self.root)
        for key in ("date", "verdict"):
            self.write("benchmarks/probes.json", [{k: v for k, v in self.report.items() if k != key}])
            with self.assertRaises(ValueError):
                catalog.load(self.root)

    def test_duplicate_ids_keys_and_unexpected_collection_shapes(self):
        self.write("tools/one.json", [dict(self.item, kind="tool")])
        self.assertIn("Duplicate ID", self.run_cli("export", code=1))
        file = self.write("tools/one.json", {"unexpected": True})
        self.assertIn("array", self.run_cli("export", code=1))
        file.write_text('[{"id":"one","id":"two"}]', encoding="utf-8")
        self.assertIn("Duplicate", self.run_cli("export", code=1))
        file.write_bytes(b"\xff")
        self.assertIn("UTF-8", self.run_cli("export", code=1))
        self.write("tools/one.json", [])
        self.write("schemas/categories.json", [])
        self.assertIn("category", self.run_cli("export", code=1))

    def test_human_review_filters_and_no_direct_download(self):
        self.item["tags"].append("manual-review")
        self.save()
        self.assertEqual(self.query("search", "--tag", "manual-review"), [self.item])
        self.assertEqual(self.query("search", "--exclude-manual"), [self.report])
        self.assertEqual(self.query("search", "--exclude-manual", "--kind", "catalog"), [])
        self.item.update(version="1", download={"bytes": 42, "url": "https://example.org/test.glb",
                                               "sha256": "0" * 64})
        self.save()
        self.assertIn("manual-review", self.run_cli("check", code=1))

    def test_invalid_downloads(self):
        valid = {"bytes": 42, "url": "https://example.org/sample.glb", "sha256": "0" * 64}
        self.item["download"] = valid
        self.save()
        self.assertIn("version", self.run_cli("check", code=1))
        for change in ({"bytes": 0}, {"bytes": True}, {"sha256": "x" * 64},
                       {"url": "file://invalid"}, {"unknown": 0}):
            with self.subTest(change=change):
                self.item.update(version="v1", download=dict(valid, **change))
                self.save()
                with self.assertRaises(ValueError):
                    catalog.load(self.root)

    def test_url_safety(self):
        for invalid in (
            "http://example.org", "https://", "javascript:void(0)", "https://localhost",
            "https://10.0.0.1", "https://[::1]", "https://user@example.org/",
            "https://example.org@localhost/", "https://127.1", "https://0x7f000001",
            "https://example.org?token=example", "https://example.org?si%67=example",
            "https://example.org:99999", "https://evil.local", "https://dev.internal",
            "https://example.org/bad url", "https://example.org\\file", "https://a%00/",
            "https://example.org/%0Apath", "https://example.org/%yy"
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                catalog.https(invalid)
        catalog.https("https://example.org/path/test?language=zh#chapter")

    def test_sensitive_locations_and_secrets_do_not_appear_in_diagnostics(self):
        for invalid in ("file://hidden", "private " + "/" + "Users/demo/work",
                        "C:\\demo\\work", "api_key=" + "demo", "cookie: demo"):
            self.item["sections"][0]["body"]["en"] = invalid
            self.save()
            self.assertNotIn(invalid, self.run_cli("export", code=1))

    def test_local_paths_directory_links_and_file_size(self):
        self.item["entry"] = "tools/source/script.py"
        script = self.root / self.item["entry"]
        script.parent.mkdir(parents=True)
        script.write_text("pass", encoding="utf-8")
        self.save()
        self.assertTrue(self.query("check")["ok"])
        for path in ("../script.py", "tools/../script.py", "/absolute", "tools/.cache/x",
                     "tools\\source\\script.py", "tools//source/script.py", "tools/source"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                catalog.safe_path(self.root, path)
        scan = self.root / "catalog" / "apps.json"
        with scan.open("wb") as stream:
            stream.truncate(catalog.MAX_JSON + 1)
        self.assertIn("large", self.run_cli("export", code=1))

    @unittest.skipUnless(os.name == "posix", "Symlink creation may need privileges")
    def test_no_symlinks(self):
        src = self.root / "catalog/apps.json"
        for target, dest in ((src, "catalog/link.json"), (src.parent, "tools"),
                             (src.parent, "code"), (src, "guide.md")):
            with self.subTest(dest=dest):
                path = self.root / dest
                path.symlink_to(target)
                if dest in ("code", "guide.md"):
                    self.item["entry"] = "code/apps.json" if dest == "code" else dest
                    self.save()
                self.assertIn("Symlink", self.run_cli("check", code=1))
                path.unlink()

    def test_image_folder_format_and_size(self):
        path = self.root / "benchmarks/images/demo.png"
        path.parent.mkdir()
        path.write_bytes(b"plain text")
        for thumb in ("benchmarks/images/demo.png", "demo.png", "benchmarks/images/demo.svg"):
            self.item["thumbnail"] = thumb
            self.save()
            with self.assertRaises(ValueError):
                catalog.load(self.root)
        with path.open("wb") as stream:
            stream.truncate(catalog.MAX_IMAGE + 1)
        self.item["thumbnail"] = "benchmarks/images/demo.png"
        self.save()
        self.assertIn("large", self.run_cli("check", code=1))

    def test_schema_and_cli_contract_remain_aligned(self):
        def schema(name):
            return json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8"))
        spec = schema("record.schema.json")
        fields = spec["properties"]
        self.assertEqual(set(spec["required"]), set(catalog.REQUIRED.split()))
        self.assertEqual(set(fields), set((catalog.REQUIRED + " " + catalog.OPTIONAL).split()))
        self.assertEqual(spec["$defs"]["stage"]["enum"], catalog.STAGES)
        self.assertEqual(fields["kind"]["enum"], list(catalog.COLLECTIONS.values()))
        self.assertEqual(set(fields["evidence"]["enum"]), set(catalog.EVIDENCE))
        self.assertEqual(set(fields["verdict"]["enum"]), set(catalog.VERDICTS))
        self.assertEqual(set(fields["cost"]["enum"]), set(catalog.COSTS))
        self.assertTrue(re.fullmatch(fields["entry"]["pattern"], "tools/source/demo.py"))
        self.assertTrue(re.fullmatch(spec["$defs"]["https"]["pattern"], self.item["links"][0]["url"]))
        self.assertEqual(schema("collection.schema.json")["items"]["$ref"], "record.schema.json")
        self.assertEqual(schema("export.schema.json")["properties"]["version"]["const"], 1)


if __name__ == "__main__":
    unittest.main()
