#!/usr/bin/env python3
"""Probe local media. Opt in to video packet checks, a reference comparison or decoding."""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryFile

VERSION = "1.0.0"
FORMATS = "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,wav,flac,mp3,aac,srt"
FIELDS = (
    "stream=index,codec_type,codec_name,width,height,pix_fmt,time_base,avg_frame_rate,"
    "r_frame_rate,sample_rate,channels,start_pts,duration_ts,nb_frames,extradata_hash:"
    "stream_disposition=default,attached_pic:stream_tags=language:format=format_name,duration"
)


class MediaError(ValueError):
    """A diagnostic suitable for the CLI and structured callers."""


def local_file(name):
    path = Path(name)
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise MediaError("Expected a non-empty local file, not a symlink")
    return path.resolve(strict=True)


def input_args(path):
    return ["-protocol_whitelist", "file", "-format_whitelist", FORMATS, "-i", path]


def run(program, args, *, timeout=14400, stdout=subprocess.PIPE):
    """Run a local reader without a shell, user input, or inherited reporting options."""
    command = [program, "-hide_banner", "-loglevel", "error"]
    if program == "ffmpeg":
        command += ["-nostdin", "-n", "-xerror", "-nostats"]
    try:
        result = subprocess.run(
            [*command, *args], stdout=stdout, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
            env={"PATH": os.environ.get("PATH", "")}, timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise MediaError(f"Install {program} and add it to PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise MediaError(f"{program} timed out after {timeout} seconds") from exc
    if result.returncode or result.stderr.strip():
        diagnostics = result.stderr.decode("utf-8", "replace").casefold()
        reason = "invalid, unsupported or incomplete media"
        for message in ("unknown encoder", "unknown decoder", "no space left", "permission denied",
                        "invalid data", "not on whitelist", "not in whitelist", "unknown option"):
            if message in diagnostics:
                reason = message
                break
        raise MediaError(f"{program} failed ({reason})")
    return result.stdout


def probe(path):
    """Read bounded fields only. Header frame counts have not been verified."""
    raw = run("ffprobe", ["-show_entries", FIELDS, "-show_data_hash", "sha256",
                          "-of", "json", *input_args(local_file(path))], timeout=60)
    data = json.loads(raw)
    if not data.get("streams"):
        raise MediaError("No media streams")
    return data


def streams(data, kind):
    return [s for s in data["streams"] if s.get("codec_type") == kind]


def select_video(data, index):
    choices = streams(data, "video")
    if not 0 <= index < len(choices):
        raise MediaError("Video stream does not exist")
    stream = choices[index]
    if stream["disposition"]["attached_pic"]:
        raise MediaError("The selected stream is cover art")
    return stream


def time_base(stream):
    try:
        unit = Fraction(stream["time_base"])
    except (KeyError, ValueError, ZeroDivisionError) as exc:
        raise MediaError("Missing or invalid stream time base") from exc
    if unit <= 0:
        raise MediaError("Invalid stream time base")
    return unit


def packets(path, selector):
    """Spool only packet metadata, never the media payload. Ignore nested side data."""
    args = [
        "-select_streams", selector, "-show_packets", "-show_data_hash", "sha256",
        "-show_entries", "packet=pts,dts,duration,data_hash:packet_side_data=",
        "-of", "compact=p=1:nk=0", *input_args(path),
    ]
    with TemporaryFile(mode="w+b") as spool:
        run("ffprobe", args, stdout=spool)
        spool.seek(0)
        packet = None
        for line in spool:
            values = line.decode("utf-8", "replace").strip().split("|")
            if values[0] == "packet":
                if packet is not None:
                    yield packet
                packet = {}
            if packet is not None:
                for value in values:
                    key, _, item = value.partition("=")
                    if key in {"pts", "dts", "duration", "data_hash"}:
                        packet[key] = item
        if packet is not None:
            yield packet


def integer(packet, key):
    try:
        return int(packet[key])
    except (KeyError, ValueError, TypeError) as exc:
        raise MediaError(f"Missing packet {key}. Cannot verify the timeline") from exc


def timeline(rows, stream):
    """Compare in presentation order for PTS, file order for DTS and compressed bytes."""
    unit = time_base(stream)
    payload = hashlib.sha256()
    timing = hashlib.sha256()
    presentation = []
    previous = None
    bad_dts = 0
    for packet in rows:
        pts, dts, duration = (integer(packet, key) for key in ("pts", "dts", "duration"))
        if duration <= 0:
            raise MediaError("Cannot verify zero or negative packet duration")
        if previous is not None and dts <= previous:
            bad_dts += 1
        previous = dts
        presentation.append((pts, duration))
        digest = packet.get("data_hash", "")
        if not re.fullmatch(r"SHA256:[a-fA-F0-9]{64}", digest):
            raise MediaError("Missing packet data hash")
        payload.update(bytes.fromhex(digest[7:]))
        timing.update(f"{pts*unit},{dts*unit},{duration*unit}\n".encode("ascii"))
    if not presentation:
        raise MediaError("No video packets")
    # B frames can have earlier PTS than the preceding packet in decode order.
    presentation.sort()
    first = end = presentation[0][0]
    gaps, overlaps = 0, 0
    for pts, duration in presentation:
        gaps += pts > end
        overlaps += pts < end
        end = pts + duration
    count = len(presentation)
    matches_start = "start_pts" not in stream or first == int(stream["start_pts"])
    matches_duration = "duration_ts" not in stream or end - first == int(stream["duration_ts"])
    return {
        "ok": not (gaps or overlaps or bad_dts) and matches_start and matches_duration,
        "packets": count, "presentation_gaps": gaps, "presentation_overlaps": overlaps,
        "non_increasing_dts": bad_dts, "first_pts": first, "end_exclusive": end,
        "matches_start": matches_start, "matches_duration": matches_duration,
        "time_base": str(unit), "payload_sha256": payload.hexdigest(),
        "timing_sha256": timing.hexdigest(),
    }


def decode(path, index, stream):
    """Count emitted video frames and decode every audio stream to the null muxer."""
    progress = run("ffmpeg", [
        "-progress", "pipe:1", *input_args(path), "-map", f"0:v:{index}",
        "-map", "0:a?", "-sn", "-dn", "-fps_mode", "passthrough", "-f", "null", "-",
    ])
    fields = dict(line.split("=", 1) for line in progress.decode().splitlines() if "=" in line)
    count = int(fields.get("frame", 0))
    declared = int(stream["nb_frames"]) if "nb_frames" in stream else None
    if not count or fields.get("progress") != "end":
        raise MediaError("Decoder did not complete a video stream")
    return {"ok": declared is None or declared == count, "frames": count,
            "declared_frames": declared, "all_audio": True}


def compare(path, index, stream, current):
    ref = local_file(path)
    original = select_video(probe(ref), index)
    before = timeline(packets(ref, f"v:{index}"), original)
    matched = {
        "packet_count": before["packets"] == current["packets"],
        "packet_payloads": before["payload_sha256"] == current["payload_sha256"],
        "packet_timing": before["timing_sha256"] == current["timing_sha256"],
        "codec": all(stream.get(k) == original.get(k) for k in ("codec_name", "width", "height")),
        "extradata": stream.get("extradata_hash") == original.get("extradata_hash"),
    }
    return {"ok": current["ok"] and before["ok"] and all(matched.values()),
            "matches": matched, "reference": before}


def inspect(source, *, video=0, timestamps=False, full_decode=False, reference=None):
    """Default to metadata only. Null fields mean that check was not requested."""
    path = local_file(source)
    metadata = probe(path)
    selected = select_video(metadata, video)
    report = {
        "ok": True, "version": VERSION, "video": video, "metadata": metadata,
        "timestamps": None, "comparison": None, "decode": None,
    }
    if timestamps or reference is not None:
        report["timestamps"] = timeline(packets(path, f"v:{video}"), selected)
    if reference is not None:
        report["comparison"] = compare(reference, video, selected, report["timestamps"])
    if full_decode:
        report["decode"] = decode(path, video, selected)
    report["ok"] = all(report[key] is None or report[key]["ok"]
                       for key in ("timestamps", "comparison", "decode"))
    return report


def error_text(exc):
    if isinstance(exc, OSError):
        return exc.strerror or type(exc).__name__
    if isinstance(exc, MediaError):
        return str(exc)
    return "Malformed or incomplete stream information"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--video", type=int, default=0, help="Zero-based video stream ordinal")
    p.add_argument("--timestamps", action="store_true", help="Scan video packet PTS, DTS and durations")
    p.add_argument("--compare", type=Path, help="Compare video packets and timing with this original")
    p.add_argument("--decode", action="store_true", help="Decode selected video and all audio")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        report = inspect(args.file, video=args.video, timestamps=args.timestamps,
                         full_decode=args.decode, reference=args.compare)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report = {"ok": False, "error": error_text(exc)}
    print(json.dumps(report, indent=None if args.json else 2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
