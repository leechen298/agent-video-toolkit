"""Offline format tests. Run from the repository root with Python 3.10+."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TOOL = HERE.parents[1] / "tools" / "video-review"
sys.path.insert(0, str(TOOL))
import review_notes as review  # noqa: E402

SAMPLE = json.loads((HERE / "review.json").read_text("utf-8"))


class ReviewTest(unittest.TestCase):
    def test_fractional_and_missing_presentation(self):
        data = review.read(HERE / "review.json")
        summary = review.summary(data)
        self.assertEqual(summary["fps"], [24000, 1001])
        self.assertEqual(summary["unreported"], 2)
        self.assertEqual(summary["by_cue"], [
            {"frame": 0, "notes": 0}, {"frame": 24, "notes": 1}, {"frame": 48, "notes": 1},
        ])
        self.assertEqual(data["notes"][-1]["frame"], 71)
        self.assertNotIn("context", summary)

    def test_duplicate_notes_and_measured_offset(self):
        data = copy.deepcopy(SAMPLE)
        data["notes"][0]["presented"] = 1
        data["notes"].append(dict(data["notes"][-1]))
        data["cues"] = data["cues"][2:]
        review.validate(data)
        summary = review.summary(data)
        self.assertEqual(summary["before_first_cue"], 1)
        self.assertEqual(summary["by_cue"][0]["notes"], 2)
        self.assertEqual(summary["max_abs_delta_ms"], 1)
        data["cues"] = []
        self.assertEqual(review.summary(data)["before_first_cue"], 3)

    def test_bad_fields(self):
        invalid = [
            ("format", 2), ("fps", [24, 0]), ("fps", [1, 2]), ("fps", [True, 1]),
            ("fps", "24/1"), ("fps", [481, 1]), ("frames", 71), ("width", -1),
            ("height", None), ("frames", 0), ("context", "x" * 121), ("filename", "private"),
            ("cues", {}), ("notes", [None]), ("cues", [SAMPLE["cues"][0]] * 2),
            ("notes", SAMPLE["notes"][::-1]), ("cues", SAMPLE["cues"][::-1]),
            ("context", "file:" + "/" * 3 + "clip"), ("context", "C:\\media\\clip"),
        ]
        for key, value in invalid:
            with self.subTest(key=key), self.assertRaises(ValueError):
                review.validate({**SAMPLE, key: value})

    def test_bad_rows(self):
        for field, changes in (
            ("cues", [{"frame": 72}, {"frame": 1.5}, {"title": " "}, {"title": "\0"}]),
            ("notes", [{"frame": False}, {"frame": -1}, {"target": 0}, {"target": float("nan")},
                       {"presented": -1}, {"presented": float("inf")}, {"presented": 3.5},
                       {"text": " "}, {"text": "x" * 1001}, {"path": "hidden"}]),
        ):
            for change in changes:
                data = copy.deepcopy(SAMPLE)
                data[field][0].update(change)
                with self.subTest(row=field, change=list(change)), self.assertRaises(ValueError):
                    review.validate(data)

    def test_bounded_read_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp) / "review.json"
            src.write_text(json.dumps(SAMPLE), encoding="utf-8")
            command = [sys.executable, "-B", str(TOOL / "review_notes.py"), str(src), "--json"]
            p = subprocess.run(command, capture_output=True, text=True, timeout=10, check=True)
            self.assertEqual(json.loads(p.stdout)["notes"], 2)
            self.assertNotIn(SAMPLE["context"], p.stdout)
            self.assertNotIn(str(src), p.stdout)
            for content in (b"{", b"\xff", b" " * (review.LIMIT + 1), b'{"context":"bad","context":"more"}'):
                src.write_bytes(content)
                with self.assertRaises(ValueError):
                    review.read(src)
            p = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(p.returncode, 0)
            self.assertNotIn(str(src), p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
