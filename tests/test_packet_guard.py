"""Exercise metadata failures without FFmpeg, then the optional real media path."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

DIR = Path(__file__).resolve().parents[1] / "tools" / "packet-guard"
SPEC = importlib.util.spec_from_file_location("packet_guard", DIR / "packet_guard.py")
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


def digest(i):
    return "SHA256:" + format(i, "064x")


def fixture():
    common = dict(time_base="1/24", start_pts=0, duration_ts=8, extradata_hash=digest(0))
    streams = [
        dict(common, codec_type="video", index=0, codec_name="h264", width=64, height=48,
             disposition={"attached_pic": 0}, nb_frames="8", pix_fmt="yuv420p"),
        dict(common, codec_type="audio", index=1, codec_name="aac", time_base="1/48000",
             channels=2, sample_rate="48000", nb_frames="3", duration_ts=2048)
    ]
    packets = [
        dict(stream_index=0, pts=pts, dts=i-2, flags="K__" if pts % 4 == 0 else "___",
             duration=1, data_hash=digest(pts))
        for i, pts in enumerate([0, 3, 1, 2, 4, 7, 5, 6])
    ]
    for i in (-1024, 0, 1024):
        packets.append(dict(stream_index=1, pts=i, dts=i, duration=1024,
                            flags="KD_" if i < 0 else "K__", data_hash=digest(5000+i)))
    packets[8]["side_data_list"] = [{"side_data_type": "Skip Samples", "skip_samples": 1024}]
    return dict(streams=streams, packets=packets)


class PacketGuard(unittest.TestCase):
    def setUp(self):
        self.old = fixture()
        self.new = deepcopy(self.old)

    def test_identity_and_tail_patch(self):
        report = guard.compare(self.old, self.new, [])
        self.assertEqual((report["protected_frames"], report["negative_audio_pts"]), (8, 1))
        self.assertTrue(report["reordered"])
        self.new["packets"][6]["data_hash"] = digest(90)
        # Packet 6 in decode order belongs to display frame 5.
        with self.assertRaisesRegex(guard.GuardError, "display frame 5"):
            guard.compare(self.old, self.new, [])
        self.assertEqual(guard.compare(self.old, self.new, ["4:8"])["changed_frames"], 1)

    def test_patch_boundaries(self):
        for spans in (["0:8"], ["0:4", "4:8"], ["4:8", "0:4"], ["0:0"], ["4:9"],
                      ["0:4", "0:4"], ["0:3"], ["1:4"], ["-1:4"], ["0:"]):
            with self.subTest(spans=spans), self.assertRaises(guard.GuardError):
                guard.ranges(spans, 8, guard.split_packets(self.old)[0])

    def test_multiple_changes_and_no_op(self):
        packets = guard.split_packets(self.new)[0]
        for i in (2, 4, 6):
            packets[i]["flags"] = "K__"
        self.old = deepcopy(self.new)
        packets[0]["data_hash"] = digest(900)
        with self.assertRaisesRegex(guard.GuardError, "No packet changed within 4:6"):
            guard.compare(self.old, self.new, ["0:2", "4:6"])
        packets[5]["data_hash"] = digest(901)
        self.assertEqual(guard.compare(self.old, self.new, ["0:2", "4:6"])["changed_frames"], 2)
        packets[6]["data_hash"] = digest(902)
        with self.assertRaisesRegex(guard.GuardError, "display frame 6"):
            guard.compare(self.old, self.new, ["0:2", "4:6"])

    def test_audio_preroll_and_padding(self):
        for i in (8, 10):
            with self.subTest(i=i):
                m = deepcopy(self.old)
                m["packets"][i]["side_data_list"] = [{"discard_padding": 128}]
                with self.assertRaisesRegex(guard.GuardError, "AAC packet"):
                    guard.compare(self.old, m, [])
        self.new["packets"][8]["data_hash"] = digest(101)
        with self.assertRaisesRegex(guard.GuardError, "AAC packet 0"):
            guard.compare(self.old, self.new, ["4:8"])

    def test_unsupported_or_incomplete_input(self):
        for key, value in (("extradata_hash", ""), ("time_base", "0/1"), ("nb_frames", "7"),
                           ("width", 0), ("start_pts", 1), ("codec_name", "vp9")):
            with self.subTest(key=key):
                m = deepcopy(self.old)
                m["streams"][0][key] = value
                with self.assertRaises(guard.GuardError):
                    guard.compare(m, m, [])
        self.new["packets"].pop()
        with self.assertRaises(guard.GuardError):
            guard.compare(self.new, self.new, [])
        self.old["streams"].append(dict(index=2, codec_type="subtitle"))
        with self.assertRaises(guard.GuardError):
            guard.compare(self.old, self.old, [])

    def test_clock_and_flags_inside_patch(self):
        for key, value in (("pts", 1), ("dts", -2), ("flags", "K__"), ("duration", 2),
                           ("data_hash", "SHA256:invalid")):
            with self.subTest(key=key):
                m = deepcopy(self.old)
                m["packets"][1][key] = value
                with self.assertRaises(guard.GuardError):
                    guard.compare(self.old, m, ["0:4"])
        self.new["packets"][1]["pts"], self.new["packets"][2]["pts"] = 1, 3
        with self.assertRaisesRegex(guard.GuardError, "timing"):
            guard.compare(self.old, self.new, ["0:4"])

    def test_stream_configuration_and_extradata(self):
        for i in (0, 1):
            m = deepcopy(self.old)
            m["streams"][i]["extradata_hash"] = digest(200+i)
            with self.assertRaisesRegex(guard.GuardError, "Stream configuration"):
                guard.compare(self.old, m, [])

    def test_non_local_cli_input(self):
        p = subprocess.run([sys.executable, "-B", str(DIR / "packet_guard.py"), "--json",
                            "pipe:0", "pipe:1"], capture_output=True, check=False)
        self.assertEqual(p.returncode, 1)
        self.assertFalse(json.loads(p.stdout)["ok"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_software_encoder_demo(self):
        listing = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], check=True,
                                 capture_output=True).stdout
        if b" libx264 " not in listing or b" aac " not in listing:
            self.skipTest("Requires libx264 and AAC encoders")
        data = json.loads(subprocess.check_output([sys.executable, "-IB", str(DIR / "demo.py")]))
        result = data["comparison"]
        self.assertTrue(result["ok"] and result["reordered"])
        self.assertEqual(result["protected_frames"], 24)
        self.assertGreater(result["changed_frames"], 0)
        self.assertGreater(result["negative_audio_pts"], 0)
        self.assertEqual(len(data["expected_failures"]), 3)


if __name__ == "__main__":
    unittest.main()
