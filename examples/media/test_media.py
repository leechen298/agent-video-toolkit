"""Run independent, offline failure cases and an actual MP4 round trip."""
from __future__ import annotations

import array
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo import ARGS, PACKAGER, QC, demo, fixture, invoke, qc
sys.path.insert(0, str(PACKAGER.parent))
import media_packager as mp


class TestMedia(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()
        self.source = self.root / "picture.mp4"
        self.out = self.root / "result.mp4"
        self.audio = [(lang, self.root / f"{lang}.wav") for lang in ("zho", "eng")]

    def test_demo_and_decoded_language_mapping(self):
        result = demo(self.root)
        self.assertEqual(result["decode"]["frames"], 48)
        self.assertTrue(all(result["matches"].values()))
        self.assertEqual(result["timestamps"]["presentation_gaps"], 0)
        self.assertFalse(result["plan_written"])
        report = invoke(self.root, QC, self.out)
        self.assertIsNone(report["decode"])
        self.assertIsNone(report["comparison"])
        self.assertIsNone(report["timestamps"])
        streams = report["metadata"]["streams"]
        self.assertEqual([s["codec_type"] for s in streams],
                         ["video", "audio", "audio", "subtitle", "subtitle"])
        self.assertEqual([(s["tags"]["language"], s["disposition"]["default"]) for s in streams[1:]],
                         [("zho", 0), ("eng", 1), ("zho", 1), ("eng", 0)])
        for i, hertz in enumerate([330, 440]):
            samples = qc.run("ffmpeg", [*qc.input_args(self.out), "-map", f"0:a:{i}",
                                       "-ss", "0.5", "-t", "1", "-ar", "48000",
                                       "-ac", "1", "-f", "s16le", "-"], timeout=30)
            pcm = array.array("h")
            pcm.frombytes(samples)
            if sys.byteorder == "big":
                pcm.byteswap()
            self.assertEqual(len(pcm), 48000)
            rising = sum(a <= 0 < b for a, b in zip(pcm, pcm[1:]))
            self.assertLessEqual(abs(hertz - rising), 1)

    def test_no_subtitles_and_input_collision(self):
        fixture(self.root)
        original = self.source.read_bytes()
        report = mp.package(self.source, self.out, audio=self.audio, execute=True)
        self.assertEqual(report["subtitles"], [])
        self.assertEqual(len(report["qc"]["metadata"]["streams"]), 3)
        self.assertTrue(report["audio"][0]["default"])
        existing = self.out.read_bytes()
        for dest in (self.source, self.out):
            with self.assertRaisesRegex(qc.MediaError, "exists"):
                mp.package(self.source, dest, audio=self.audio, execute=True)
        self.assertEqual(existing, self.out.read_bytes())
        self.assertEqual(original, self.source.read_bytes())

    def test_language_defaults_and_subtitle_text(self):
        fixture(self.root)
        result = invoke(self.root, PACKAGER, *ARGS, "--default-subtitle", "eng", "--execute")
        self.assertEqual([x["default"] for x in result["subtitles"]], [False, True])
        for i, lang in enumerate(("zho", "eng")):
            raw = qc.run("ffmpeg", [*qc.input_args(self.out), "-map", f"0:s:{i}", "-f", "srt", "-"])
            self.assertEqual(raw.decode().strip(), (self.root / f"{lang}.srt").read_text().strip())

    def test_three_audio_tracks_one_subtitle(self):
        fixture(self.root)
        silent = self.root / "silent.wav"
        qc.run("ffmpeg", ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2",
                          "-c:a", "pcm_s16le", silent])
        result = invoke(self.root, PACKAGER, "picture.mp4", "--audio", "zho=zho.wav",
                        "--audio", "eng=eng.wav", "--audio", "jpn=silent.wav",
                        "--subtitle", "eng=eng.srt", "--default-audio", "zho",
                        "--out", "result.mp4", "--execute")
        self.assertEqual([row["language"] for row in result["audio"]], ["zho", "eng", "jpn"])
        self.assertEqual([row["default"] for row in result["audio"]], [True, False, False])
        self.assertEqual(len(result["subtitles"]), 1)
        self.assertTrue(result["subtitles"][0]["default"])
        self.assertEqual(result["qc"]["decode"]["frames"], 48)

    def test_reject_duplicate_unknown_or_empty_track(self):
        fixture(self.root)
        for extra in (["--audio", "zho=eng.wav"], ["--subtitle", "zh=zho.srt"],
                      ["--default-audio", "jpn"], ["--default-subtitle", "fra"],
                      ["--audio", "jpn=missing.wav"], ["--audio", "jpn=picture.mp4"]):
            with self.subTest(extra=extra):
                invoke(self.root, PACKAGER, *ARGS, *extra, "--execute", expected=1)
        with self.assertRaisesRegex(qc.MediaError, "at least one"):
            mp.package(self.source, self.out, audio=[])
        self.assertFalse(self.out.exists())

    def test_audio_duration_and_bad_caption(self):
        fixture(self.root)
        short = self.root / "short.wav"
        qc.run("ffmpeg", ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=0.25", short])
        with self.assertRaisesRegex(qc.MediaError, "durations"):
            mp.package(self.source, self.out, audio=[("zho", short)], execute=True)
        for invalid in (b"", b"\xfe\xff", b"1\n00:00:00,000 --> 00:00:02,001\nOver",
                        b"1\n00:00:00,250 --> 00:00:01,000\nA\n\n2\n00:00:00,500 --> 00:00:01,100\nB"):
            (self.root / "zho.srt").write_bytes(invalid)
            invoke(self.root, PACKAGER, *ARGS, "--execute", expected=1)
        self.assertFalse(self.out.exists())

    def test_postflight_failure_never_publishes(self):
        fixture(self.root)
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        with patch.object(mp, "verify", side_effect=qc.MediaError("rejected")), self.assertRaises(qc.MediaError):
            mp.package(self.source, self.out, audio=self.audio, execute=True)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_output_race_does_not_replace_an_existing_file(self):
        fixture(self.root)
        real_link = os.link
        def competing_output(candidate, dest):
            self.out.write_bytes(b"other")
            return real_link(candidate, dest)
        with patch.object(os, "link", competing_output), self.assertRaisesRegex(qc.MediaError, "appeared"):
            mp.package(self.source, self.out, audio=self.audio, execute=True)
        self.assertEqual(self.out.read_bytes(), b"other")
        self.assertFalse(list(self.root.glob(".avt-*")))

    @unittest.skipUnless(os.name == "posix", "Symlinks can require privileges")
    def test_refuse_links_and_bad_outputs(self):
        fixture(self.root)
        link = self.root / "other.mp4"
        link.symlink_to(self.source)
        with self.assertRaises(qc.MediaError):
            qc.inspect(link)
        for dest in (link, self.root / "absent/out.mp4", self.root / "out.mov"):
            with self.assertRaises(qc.MediaError):
                mp.package(self.source, dest, audio=self.audio)
        self.assertTrue(link.is_symlink())

    def test_corrupt_file_tool_missing_and_invalid_stream(self):
        fixture(self.root)
        malformed = self.root / "bad.mp4"
        malformed.write_bytes(self.source.read_bytes()[:80])
        invoke(self.root, QC, malformed, "--decode", expected=1)
        invoke(self.root, QC, self.source, "--video", "1", expected=1)
        invoke(self.root, QC, self.audio[0][1], expected=1)
        with patch.dict(os.environ, {"PATH": ""}), self.assertRaisesRegex(qc.MediaError, "PATH"):
            qc.inspect(self.source)
        self.assertFalse(self.out.exists())

    def test_same_duration_different_picture_fails_comparison(self):
        fixture(self.root)
        qc.run("ffmpeg", ["-f", "lavfi", "-i", "color=c=blue:s=160x90:r=24:d=2",
                          "-c:v", "mpeg4", "-bf", "2", "-threads:v", "1", "-q:v", "5", self.out])
        report = invoke(self.root, QC, self.out, "--compare", self.source, "--decode", expected=1)
        self.assertEqual(report["decode"]["frames"], 48)
        checks = report["comparison"]["matches"]
        self.assertTrue(checks["packet_count"] and checks["packet_timing"])
        self.assertFalse(checks["packet_payloads"])

    def test_presentation_reordering_gaps_overlaps_and_clock(self):
        rows = [{"pts": p, "dts": d, "duration": 1, "data_hash": "SHA256:" + "ab" * 32}
                for p, d in [(0, -1), (2, 0), (1, 1)]]
        clock = {"time_base": "1/24", "start_pts": 0, "duration_ts": 3}
        original = qc.timeline(rows, clock)
        self.assertTrue(original["ok"])
        doubled = [dict(r, pts=r["pts"]*2, dts=r["dts"]*2, duration=2) for r in rows]
        self.assertEqual(original["timing_sha256"],
                         qc.timeline(doubled, {"time_base": "1/48"})["timing_sha256"])
        for field, value, issue in (("pts", 3, "presentation_gaps"), ("pts", 1, "presentation_overlaps"),
                                    ("dts", -1, "non_increasing_dts")):
            changed = [rows[0], dict(rows[1], **{field: value}), rows[2]]
            report = qc.timeline(changed, clock)
            self.assertFalse(report["ok"])
            self.assertEqual(report[issue], 1)
        for key in ("pts", "dts", "duration", "data_hash"):
            with self.assertRaises(qc.MediaError):
                qc.timeline([{k: v for k, v in rows[0].items() if k != key}], clock)


if __name__ == "__main__":
    unittest.main()
