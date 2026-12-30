"""Synthetic video checks. No external media required."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1] / "tools/motion-compare/compare.py"


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class MotionCompareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        encoders = subprocess.check_output(["ffmpeg", "-v", "error", "-encoders"], text=True)
        if "libx264 " not in encoders:
            raise unittest.SkipTest("libx264 required")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.before = cls.make("before")
        cls.after = cls.make("after", "drawbox=x=8:y=8:w=32:h=24:c=orange:t=fill:enable='gte(n,3)'")

    @classmethod
    def make(cls, name, vf="null", count=8, rate="24000/1001", tagged=True):
        path = cls.root / (name + ".mp4")
        if tagged:
            vf += ",setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
                        f"color=black:s=64x48:r={rate}", "-vf", vf, "-frames:v", str(count),
                        "-fps_mode", "passthrough", "-c:v", "libx264", "-threads", "1",
                        "-pix_fmt", "yuv420p", str(path)], check=True)
        return path

    def compare(self, *args, before=None, after=None, success=True):
        out = self.root / self._testMethodName
        result = subprocess.run([sys.executable, "-B", str(TOOL), str(before or self.before),
                                 str(after or self.after), "--out", str(out), "--roi", "8,8,32,24",
                                 *args], capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((out / "comparison.mp4").is_file())
            return json.loads((out / "report.json").read_text())
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return out

    def test_pulse(self):
        d = self.compare("--start", "1", "--end", "6")
        self.assertEqual((d["min_y"], d["min_unclipped_r_prime_minus_b_prime"]), (128, 64))
        self.assertEqual((d["fps"], d["output_frames"]), ("24000/1001", 5))
        self.assertEqual([r["source"] for r in d["frames"]], list(range(1, 6)))
        for k in ("before", "top"):
            self.assertEqual(d["medians"][k], {"lower_median_y": 16, "warm_fraction": 0})
        for k in ("after", "bottom"):
            self.assertEqual([r[k]["warm_fraction"] for r in d["frames"]], [0, 0, 1, 1, 1])
            self.assertGreater(d["medians"][k]["lower_median_y"], 128)

    def test_strip_audio_subtitles_and_chapters(self):
        subtitles = self.root / "test.srt"
        subtitles.write_text("1\n00:00:00,000 --> 00:00:00,300\nTEST\n", encoding="utf-8")
        chapters = self.root / "chapters.txt"
        chapters.write_text(";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=300\ntitle=Demo\n",
                            encoding="utf-8")
        mixed = self.root / "mixed.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(self.after),
                        "-f", "lavfi", "-i", "anullsrc=d=0.4", "-i", str(subtitles), "-i", str(chapters),
                        "-map", "0:v", "-map", "1:a", "-map", "2:s", "-map_chapters", "3", "-c:s", "mov_text",
                        "-c:v", "copy", "-c:a", "aac", str(mixed)], check=True)
        self.compare(before=mixed, after=mixed)
        movie = self.root / self._testMethodName / "comparison.mp4"
        types = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                         "stream=codec_type:chapter=id", "-of", "csv=p=0", str(movie)], text=True)
        self.assertEqual(types.strip(), "video")

    def test_one_frame(self):
        d = self.compare("--start", "7", "--min-y", "255")
        self.assertEqual(d["output_frames"], 1)
        self.assertEqual(d["medians"]["after"]["warm_fraction"], 0)

    def test_reject_short_input_even_with_short_selection(self):
        out = self.compare("--end", "2", after=self.make("short", count=7), success=False)
        self.assertFalse(out.exists())

    def test_reject_rate_mismatch(self):
        self.compare(after=self.make("different", rate="60"), success=False)

    def test_reject_variable_cadence(self):
        v = self.make("variable", "setpts='if(eq(N,3),4,if(eq(N,4),5,if(gt(N,4),N+1,N)))'")
        self.compare(before=v, after=v, success=False)

    def test_reject_untagged(self):
        u = self.make("untagged", tagged=False)
        self.compare(before=u, after=u, success=False)

    def test_reject_invalid_ranges(self):
        for args in [("--end", "9"), ("--roi", "1,2,4,4"), ("--roi", "8,8,64,24")]:
            self.assertFalse(self.compare(*args, success=False).exists())

    def test_preserve_output(self):
        out = self.root / self._testMethodName
        out.mkdir()
        path = out / "comparison.mp4"
        path.write_bytes(b"original")
        self.compare(success=False)
        self.assertEqual(path.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main()
