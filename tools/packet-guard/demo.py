"""Local synthetic packet experiment. Discards the temporary MP4s on exit."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

# Isolated Python omits the script directory from the module search path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packet_guard as guard


def encode(path, color, hz=880):
    box = f"drawbox=x=11:y=9:w=74:h=52:c={color}@0.7:t=fill:enable='between(n,12,23)'"
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
        "-i", "testsrc2=s=128x96:r=24:d=1.5", "-f", "lavfi",
        "-i", f"sine=frequency={hz}:sample_rate=48000:duration=1.5", "-vf", box,
        "-c:v", "libx264", "-threads:v", "1", "-pix_fmt", "yuv420p", "-bf", "2",
        "-g", "12", "-x264-params", "b-adapt=0:scenecut=0:open-gop=0:rc-lookahead=0",
        "-qp", "18", "-c:a", "aac", str(path.resolve())
    ], timeout=60, check=True)


def demo(directory):
    before, after, wrong = [directory / name for name in ("base.mp4", "edit.mp4", "tone.mp4")]
    encode(before, "red")
    encode(after, "blue")
    encode(wrong, "blue", hz=660)
    result = guard.check([before, after], ["12:24"])
    if not result["reordered"] or result["negative_audio_pts"] < 1:
        raise RuntimeError("This encoder did not exercise B pictures and AAC preroll")
    errors = {}
    for name, path, spans, expected in [
        ("undeclared_patch", after, [], "Protected video"),
        ("changed_sound", wrong, ["12:24"], "AAC packet"),
        ("no_change", before, ["12:24"], "No packet changed"),
    ]:
        try:
            guard.check([before, path], spans)
        except guard.GuardError as exc:
            if not str(exc).startswith(expected):
                raise
            errors[name] = str(exc)
        else:
            raise RuntimeError("Missed " + name)
    return {"comparison": result, "expected_failures": errors}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        print(json.dumps(demo(Path(directory)), indent=2))
