#!/usr/bin/env python3
"""Check a same-clock MP4/MOV picture revision without writing either file."""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import subprocess
import sys

VERSION = "1.0.0"
FIELDS = (
    "stream=index,codec_name,codec_type,codec_tag_string,width,height,pix_fmt,"
    "field_order,color_range,color_space,color_primaries,color_transfer,"
    "sample_aspect_ratio,profile,level,channels,channel_layout,sample_rate,"
    "start_pts,duration_ts,nb_frames,time_base,extradata_hash:"
    "stream_tags=language:stream_disposition:stream_side_data:"
    "packet=stream_index,pts,dts,duration,flags,data_hash:packet_side_data"
)


class GuardError(ValueError):
    """Unsupported input, missing evidence or a broken protection rule."""


def require(ok, message):
    if not ok:
        raise GuardError(message)


def digest_ok(value):
    return isinstance(value, str) and re.fullmatch(r"SHA256:[0-9a-fA-F]{64}", value)


def fingerprint(path):
    st = path.stat()
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def probe(path):
    cmd = [
        "ffprobe", "-v", "error", "-f", "mov", "-protocol_whitelist", "file",
        "-enable_drefs", "0", "-use_absolute_path", "0", "-show_streams",
        "-show_packets", "-show_data_hash", "sha256", "-show_entries", FIELDS,
        "-of", "json", "-i", str(path.resolve(strict=True)),
    ]
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                              env={"PATH": os.environ.get("PATH", "")}, timeout=1800)
    except FileNotFoundError as exc:
        raise GuardError("ffprobe is required on PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise GuardError("ffprobe timed out") from exc
    require(not proc.returncode and not proc.stderr.strip(),
            "ffprobe reported an error. Check the local MOV/MP4 and probe options.")
    return json.loads(proc.stdout)


def split_packets(report):
    """Require one complete picture packet per nominal frame and an intact AAC clock."""
    streams = report["streams"]
    require(len(streams) == 2 and {s["codec_type"] for s in streams} == {"video", "audio"},
            "Expected exactly one video stream and one audio stream")
    by_kind = {s["codec_type"]: s for s in streams}
    v, a = by_kind["video"], by_kind["audio"]
    require(v["codec_name"] in {"h264", "hevc"} and a["codec_name"] == "aac",
            "Expected H.264 or HEVC with AAC")
    require(not v["disposition"]["attached_pic"] and v["width"] > 0 and v["height"] > 0
            and v["pix_fmt"] and a["channels"] > 0 and int(a["sample_rate"]) > 0,
            "Invalid picture or audio configuration")
    indices = {s["index"]: s["codec_type"] for s in streams}
    require(len(indices) == 2, "Ambiguous stream indices")
    rows = {"video": [], "audio": []}
    for packet in report["packets"]:
        kind = indices[packet["stream_index"]]
        require(all(type(packet[k]) is int for k in ("pts", "dts", "duration"))
                and packet["duration"] > 0 and digest_ok(packet["data_hash"])
                and packet["flags"] and "C" not in packet["flags"],
                f"Invalid {kind} packet, timing or digest")
        track = rows[kind]
        if track:
            prev = track[-1]
            require(packet["dts"] == prev["dts"] + prev["duration"],
                    f"Discontinuous {kind} decode clock at packet {len(track)}")
        track.append(packet)
    for kind, track in rows.items():
        stream = by_kind[kind]
        require(track and len(track) == int(stream["nb_frames"])
                and stream["duration_ts"] > 0 and Fraction(stream["time_base"]) > 0
                and digest_ok(stream["extradata_hash"]),
                f"Missing or inconsistent {kind} packet count, clock or codec data")

    # All comparisons below retain each PTS-to-DTS association, even with B pictures.
    video = sorted(rows["video"], key=lambda p: p["pts"])
    step = video[0]["duration"]
    require(v["start_pts"] == 0 and v["duration_ts"] == len(video) * step
            and all(p["pts"] == i * step and p["duration"] == step and "D" not in p["flags"]
                    for i, p in enumerate(video)),
            "Require zero-based, contiguous constant-rate picture timestamps")
    audio = rows["audio"]
    require(all(p["pts"] == p["dts"] for p in audio),
            "Unsupported AAC timestamp order")
    return video, audio


def ranges(specs, count, video):
    spans = []
    for spec in specs:
        require(re.fullmatch(r"[0-9]+:[0-9]+", spec), "Use --patch START:STOP in frames")
        start, stop = map(int, spec.split(":"))
        require(0 <= start < stop <= count, "Empty or out-of-bounds patch")
        require(not spans or spans[-1][1] < start,
                "Order patches, merge adjacent patches and remove overlaps")
        for i in (start, stop):
            require(i == count or "K" in video[i]["flags"],
                    f"Boundary {i} is not flagged as a keyframe")
        spans.append((start, stop))
    require(sum(end - start for start, end in spans) < count, "Protect at least one picture")
    return spans


def compare(before, after, specs):
    old, sound = split_packets(before)
    new, other = split_packets(after)
    require(before["streams"] == after["streams"],
            "Stream configuration, clock or declared length changed")
    spans = ranges(specs, len(old), old)
    for i, (x, y) in enumerate(zip(sound, other, strict=True)):
        require(x == y, f"AAC packet {i} changed (zero-based, including preroll)")
    hits = [0] * len(spans)
    j = 0
    for i, (x, y) in enumerate(zip(old, new, strict=True)):
        if x == y:
            continue
        require(dict(x, data_hash=y["data_hash"]) == y,
                f"Video timing, flags or side data changed at display frame {i}")
        while j < len(spans) and i >= spans[j][1]:
            j += 1
        require(j < len(spans) and i >= spans[j][0],
                f"Protected video payload changed at display frame {i}")
        hits[j] += 1
    for span, changed in zip(spans, hits):
        require(changed, f"No packet changed within {span[0]}:{span[1]}")
    return {
        "ok": True, "frames": len(old),
        "protected_frames": len(old) - sum(b - a for a, b in spans),
        "changed_frames": sum(hits),
        "patches": [{"start": a, "stop": b, "changed": n}
                    for (a, b), n in zip(spans, hits)],
        "audio_packets": len(sound),
        "negative_audio_pts": sum(p["pts"] < 0 for p in sound),
        "reordered": any(p["dts"] < q["dts"] for q, p in zip(old, old[1:])),
    }


def check(paths, specs):
    for path in paths:
        require(path.is_file() and not path.is_symlink() and path.stat().st_size,
                "Expected a non-empty local file, no symlinks")
    original = [fingerprint(p) for p in paths]
    result = compare(probe(paths[0]), probe(paths[1]), specs)
    require(original == [fingerprint(p) for p in paths], "Input changed during inspection")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("revision", type=Path)
    parser.add_argument("--patch", metavar="START:STOP", action="append", default=[],
                        help="allow changed picture bytes only in these zero-based "
                             "display frames (exclusive stop, repeat in order)")
    parser.add_argument("--json", action="store_true", help="print a machine-readable report")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    try:
        result = check([args.reference, args.revision], args.patch)
    except GuardError as exc:
        result = {"ok": False, "error": str(exc)}
    except (OSError, KeyError, TypeError, IndexError, ValueError, ZeroDivisionError):
        result = {"ok": False, "error": "Cannot read both files or verify all required fields"}
    if args.json:
        print(json.dumps(result))
    elif result["ok"]:
        print("Matched {protected_frames}/{frames} protected pictures and {audio_packets} "
              "AAC packets. {changed_frames} picture packets changed inside patches.".format(**result))
    else:
        print(result["error"], file=sys.stderr)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
