"""Build, package and check a temporary two-second clip. No external media or network."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parents[2] / "tools"
PACKAGER = TOOLS / "media-packager/media_packager.py"
QC = TOOLS / "video-qc/video_qc.py"
sys.path.insert(0, str(QC.parent))
import video_qc as qc


def fixture(root):
    # Native MPEG-4 Part 2 keeps the example independent of optional H.264 encoders.
    qc.run("ffmpeg", ["-f", "lavfi", "-i", "testsrc2=size=160x90:rate=24:duration=2",
                      "-c:v", "mpeg4", "-bf", "2", "-threads:v", "1", "-q:v", "5",
                      root / "picture.mp4"], timeout=30)
    for language, frequency, label in [("zho", 330, "测试"), ("eng", 440, "Test")]:
        qc.run("ffmpeg", ["-f", "lavfi", "-i", f"sine=frequency={frequency}:duration=2:sample_rate=48000",
                          "-c:a", "pcm_s16le", root / f"{language}.wav"], timeout=30)
        with (root / f"{language}.srt").open("x", encoding="utf-8") as srt:
            srt.write(f"1\n00:00:00,100 --> 00:00:00,750\n{label} A\n\n")
            srt.write(f"2\n00:00:01,000 --> 00:00:01,900\n{label} B\n")


def invoke(root, tool, *args, expected=0):
    result = subprocess.run([sys.executable, "-B", tool, *args, "--json"], cwd=root,
                            capture_output=True, text=True, timeout=60)
    data = json.loads(result.stdout)
    if result.returncode != expected or data["ok"] != (expected == 0) or result.stderr:
        raise ValueError(f"Unexpected {tool.name} result: {data}")
    if str(root.resolve()) in result.stdout:
        raise ValueError("Private location in CLI report")
    return data


ARGS = ["picture.mp4", "--audio", "zho=zho.wav", "--audio", "eng=eng.wav", "--default-audio", "eng",
        "--subtitle", "zho=zho.srt", "--subtitle", "eng=eng.srt", "--out", "result.mp4"]


def demo(root):
    fixture(root)
    original = {p.name: p.read_bytes() for p in root.iterdir()}
    plan = invoke(root, PACKAGER, *ARGS)
    if plan["written"] or {p.name: p.read_bytes() for p in root.iterdir()} != original:
        raise ValueError("Planning wrote to the working directory")
    job = invoke(root, PACKAGER, *ARGS, "--execute")
    checked = invoke(root, QC, "result.mp4", "--compare", "picture.mp4", "--decode")
    refused = invoke(root, PACKAGER, *ARGS, "--execute", expected=1)
    if "exists" not in refused["error"] or job["qc"] != checked:
        raise ValueError("Output protection or independent comparison failed")
    if any((root / name).read_bytes() != data for name, data in original.items()):
        raise ValueError("An original changed")
    if checked["decode"]["frames"] != 48 or checked["timestamps"]["packets"] != 48:
        raise ValueError("Expected 48 video frames and 48 video packets")
    return {
        "ok": True, "plan_written": plan["written"], "output_bytes": job["bytes"],
        "inputs_unchanged": True, "overwrite_refused": True, "video": job["video"],
        "audio": job["audio"], "subtitles": job["subtitles"], "decode": checked["decode"],
        "timestamps": checked["timestamps"], "matches": checked["comparison"]["matches"],
    }


if __name__ == "__main__":
    with TemporaryDirectory() as td:
        report = demo(Path(td))
    print(json.dumps(report, indent=2))
