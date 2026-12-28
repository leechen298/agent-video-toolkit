"""Synthetic PNG fixtures and CLI integration checks. No project footage."""
import base64
import hashlib
import json
import re
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

CLI = Path(__file__).resolve().parents[1] / "tools/frame-compare/compare.py"


def png(path, rows, alpha=False):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", len(rows[0]) // (4 if alpha else 3), len(rows),
                         8, 6 if alpha else 2, 0, 0, 0)
    raw = b"".join(b"\0" + bytes(row) for row in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@unittest.skipUnless(shutil.which("ffmpeg"), "requires FFmpeg")
class FrameCompareTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.out = self.root / "review"
        png(self.root / "a&b.png", [[0] * 6, [0] * 6])
        png(self.root / "after.png", [[2, 0, 0, 0, 6, 0], [0, 0, 9, 180, 0, 0]])

    def cli(self, *flags, before="a&b.png", after="after.png", out="review", status=0):
        result = subprocess.run([sys.executable, "-B", str(CLI), before, after, "--out", out, *flags],
                                cwd=self.root, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, status, result.stderr)
        if status:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(self.out.exists())
            return result.stderr
        report = json.loads((self.out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(result.stdout), {k: v for k, v in report.items() if k != "frames"})
        return report

    def test_thresholds_regions_and_evidence(self):
        png(self.root / "repeat.png", [[0] * 6, [0, 0, 9, 0, 0, 0]])
        report = self.cli("--baseline", "repeat.png", "--tolerance", "2",
                          "--target", "0,0,1,2", "--target", "1,0,1,1",
                          "--protect", "0,1,1,1", "--protect", "1,1,1,1")
        self.assertEqual((report["frame_count"], report["target_unchanged"], report["protected_changed"]), (1, 1, 1))
        frame = report["frames"][0]
        self.assertEqual(frame["full"], dict(box=[0, 0, 2, 2], pixel_count=4, changed_pixels=2,
                                             mae=16.416667, max_delta=180, baseline_max_delta=9))
        self.assertEqual([r["changed_pixels"] for r in frame["targets"]], [0, 1])
        self.assertEqual([r["changed_pixels"] for r in frame["protected"]], [0, 1])
        self.assertIn("a&amp;b.png", (self.out / "index.html").read_text(encoding="utf-8"))
        for name in frame["evidence"].values():
            self.assertTrue((self.out / name).is_file())
        data = (self.out / frame["evidence"]["diff"]).read_bytes()
        pos = 8
        compressed = bytearray()
        while pos < len(data):
            length, tag = struct.unpack_from(">I4s", data, pos)
            if tag == b"IDAT":
                compressed.extend(data[pos + 8:pos + 8 + length])
            pos += 12 + length
        self.assertEqual(zlib.decompress(compressed), bytes([0, 8, 0, 0, 0, 24, 0, 0, 0, 0, 36, 255, 0, 0]))

    def test_offline_slider(self):
        self.cli()
        page = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('<details hidden>', page)
        self.assertIn('type="range"', page)
        self.assertEqual(page.count('loading="lazy"'), 3)
        self.assertEqual(page.count('data-src='), 2)
        self.assertIn("default-src 'none'", page)
        script, = re.findall(r"<script>(.*?)</script>", page, re.DOTALL)
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}';", page)
        self.assertNotIn("a&", script)
        self.assertNotIn("after.png", script)

    def test_languages_only_affect_report_html(self):
        options = ("--target", "0,0,1,1", "--protect", "1,0,1,1", "--tolerance", "2")
        self.cli(*options)
        english = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn("1 frame ·", english)
        self.assertNotIn("False", english)
        for lang, tag, alert, changed, slider in (
            ("en", "en", "Target unchanged", "Protected area changed", "Before image coverage"),
            ("zh", "zh-CN", "目标区未变化", "保护区有变化", "原版显示比例"),
            ("ja", "ja", "修正対象に変化なし", "保護範囲に変化あり", "元画像の表示割合"),
        ):
            self.cli(*options, "--lang", lang, out=lang)
            page = (self.root / lang / "index.html").read_text(encoding="utf-8")
            for value in (f'<html lang="{tag}">', alert, changed, f'aria-label="{slider}"', "a&amp;b.png"):
                self.assertIn(value, page)
            self.assertEqual(page.split("<script>")[1], english.split("<script>")[1])
            self.assertEqual((self.root / lang / "report.json").read_bytes(), (self.out / "report.json").read_bytes())

    def test_sequence(self):
        for folder in ("before", "after"):
            (self.root / folder).mkdir()
            for name in ("002.png", "001.png"):
                png(self.root / folder / name, [[0, 0, 0]])
        last = self.root / "after/002.png"
        last.rename(last.with_name("003.png"))
        self.assertIn("unmatched", self.cli(before="before", after="after", status=2))
        last.with_name("003.png").rename(last)
        png(last, [[0, 0, 0] * 2])
        self.assertIn("dimensions", self.cli(before="before", after="after", status=2))
        png(last, [[1, 0, 0]])
        report = self.cli("--target", "0,0,1,1", before="before", after="after")
        self.assertIn("2 frames ·", (self.out / "index.html").read_text(encoding="utf-8"))
        self.assertEqual([f["name"] for f in report["frames"]], ["001.png", "002.png"])
        self.assertEqual([f["full"]["changed_pixels"] for f in report["frames"]], [0, 1])
        self.assertEqual((report["target_unchanged"], report["protected_changed"]), (1, 0))

    def test_invalid_inputs(self):
        for flag, value in (("--tolerance", "256"), ("--target", "0,1,1,2"), ("--protect", "0,0,0,1")):
            self.cli(flag, value, status=2)
        path = self.root / "after.png"
        png(path, [[0, 0, 0, 254] * 2] * 2, alpha=True)
        self.assertIn("transparency", self.cli(status=2))
        original = path.read_bytes()
        for broken in (b"invalid", original[:-5], original[:-1] + b"\0"):
            path.write_bytes(broken)
            self.cli(status=2)

    def test_no_clobber(self):
        src = self.root / "a&b.png"
        original = src.read_bytes()
        self.cli(out=src.name, status=2)
        self.assertEqual(src.read_bytes(), original)
        (self.root / "src").mkdir()
        src.rename(self.root / "src/a.png")
        self.cli(before="src", after="src", out="src/review", status=2)
        self.assertFalse((self.root / "src/review").exists())


if __name__ == "__main__":
    unittest.main()
