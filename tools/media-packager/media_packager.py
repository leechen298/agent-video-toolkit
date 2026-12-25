#!/usr/bin/env python3
"""Create a multilingual MP4 with one shared video. Default mode only plans the job."""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video-qc"))
import video_qc as qc
from video_qc import MediaError

VERSION = "1.0.0"
AUDIO_TOLERANCE = Fraction(50, 1000)


def tracks(items, default, kind):
    rows = []
    for lang, path in items:
        if not re.fullmatch("[a-z]{3}", lang) or lang in {"und", "mul", "zxx"}:
            raise MediaError(f"Use a three-letter lowercase language code for each {kind}")
        rows.append((lang, qc.local_file(path)))
    languages = [lang for lang, _ in rows]
    if len(languages) != len(set(languages)):
        raise MediaError(f"Duplicate {kind} language")
    if default is not None and default not in languages:
        raise MediaError(f"Unknown default {kind} language")
    if not rows and kind == "audio":
        raise MediaError("Supply at least one audio track")
    return rows, default or (languages[0] if rows else None)


def duration(stream):
    if stream.get("start_pts", 0) != 0 or int(stream.get("duration_ts", 0)) <= 0:
        raise MediaError("Each video and audio track needs a zero start and known positive duration")
    return int(stream["duration_ts"]) * qc.time_base(stream)


def audio_check(stream, length):
    if stream.get("channels") not in (1, 2):
        raise MediaError("Use mono or stereo audio")
    if abs(duration(stream) - length) > AUDIO_TOLERANCE:
        raise MediaError("Audio and video durations differ by more than 50 ms")


def cues(data, length):
    """Restrict v1 to simple UTF-8 SRT. Refuse silent text or timing changes."""
    def milliseconds(stamp):
        match = re.fullmatch(r"([0-9]{2,}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})", stamp)
        if not match:
            raise MediaError("Expected SRT timestamps with millisecond precision")
        h, m, s, ms = map(int, match.groups())
        return ((h * 60 + m) * 60 + s) * 1000 + ms

    try:
        text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").strip()
    except UnicodeDecodeError as exc:
        raise MediaError("Expected a UTF-8 SRT file") from exc
    result = []
    for block in re.split(r"\n[ \t]*\n+", text):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].isdigit() or lines[1].count(" --> ") != 1:
            raise MediaError("Expected numbered, non-empty SRT cues")
        start, end = map(milliseconds, lines[1].split(" --> "))
        if end <= start or (result and start < result[-1][1]) or end > length * 1000:
            raise MediaError("SRT cue overlaps, runs backwards or exceeds the video")
        body = "\n".join(lines[2:]).strip()
        if not body or "\0" in body:
            raise MediaError("Invalid subtitle text")
        result.append((start, end, body))
    return result


def validate_inputs(source, audio, subtitles):
    meta = qc.probe(source)
    if "mp4" not in meta["format"]["format_name"].split(","):
        raise MediaError("Supply a MOV or MP4 video master")
    video = qc.select_video(meta, 0)
    if len(qc.streams(meta, "video")) != 1:
        raise MediaError("Expected exactly one source video stream")
    length = duration(video)
    for _, path in audio:
        matches = qc.streams(qc.probe(path), "audio")
        if len(matches) != 1:
            raise MediaError("Expected a single audio stream in each external track")
        audio_check(matches[0], length)
    captions = []
    for _, path in subtitles:
        if path.suffix.lower() != ".srt" or path.stat().st_size > 8 * 1024 * 1024:
            raise MediaError("Use a simple SRT file up to 8 MiB")
        captions.append(cues(path.read_bytes(), length))
    return video, captions


def mux(video, audio, subtitles, default_audio, default_subtitle, output):
    args = qc.input_args(video)
    for _, path in audio + subtitles:
        args += qc.input_args(path)
    args += ["-map", "0:v:0", "-map_metadata", "-1", "-map_chapters", "-1",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-disposition:v:0", "default"]
    if subtitles:
        args += ["-c:s", "mov_text"]
    n = 1
    for group, marker, default in ((audio, "a", default_audio), (subtitles, "s", default_subtitle)):
        for i, (lang, _) in enumerate(group):
            args += ["-map", f"{n}:{marker}:0", f"-metadata:s:{marker}:{i}", f"language={lang}",
                     f"-disposition:{marker}:{i}", "default" if lang == default else "0"]
            n += 1
    qc.run("ffmpeg", [*args, "-movflags", "+faststart", output])


def verify(output, source, audio, subtitles, default_audio, default_subtitle, captions):
    report = qc.inspect(output, reference=source, full_decode=True)
    if not report["ok"]:
        raise MediaError("Output failed frame count, timestamp or packet comparison")
    meta = report["metadata"]
    if len(qc.streams(meta, "video")) != 1 or len(meta["streams"]) != 1 + len(audio) + len(subtitles):
        raise MediaError("Unexpected output stream count")
    length = duration(qc.select_video(meta, 0))
    for kind, group, default, codec in (
        ("audio", audio, default_audio, "aac"), ("subtitle", subtitles, default_subtitle, "mov_text")
    ):
        checked = qc.streams(meta, kind)
        actual = [(s["tags"].get("language"), bool(s["disposition"]["default"]), s["codec_name"])
                  for s in checked]
        if actual != [(lang, lang == default, codec) for lang, _ in group]:
            raise MediaError(f"Output {kind} language, default or codec mismatch")
        if kind == "audio":
            for track in checked:
                audio_check(track, length)
    for i, expected in enumerate(captions):
        data = qc.run("ffmpeg", [*qc.input_args(output), "-map", f"0:s:{i}", "-f", "srt", "-"])
        if expected != cues(data, length):
            raise MediaError("Subtitle text or timing changed during packaging")
    return report


def signature(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def package(source, output, *, audio, subtitles=(), default_audio=None, default_subtitle=None,
            execute=False):
    """Pass (language, file) pairs. Only execute=True can write a new MP4."""
    source = qc.local_file(source)
    out = Path(output)
    if out.suffix.lower() != ".mp4" or not out.parent.is_dir():
        raise MediaError("Use a new .mp4 path in an existing directory")
    if out.is_symlink() or out.exists():
        raise MediaError("Output already exists. Choose a new file")
    out = out.parent.resolve(strict=True) / out.name
    audio, default_audio = tracks(audio, default_audio, "audio")
    subtitles, default_subtitle = tracks(subtitles, default_subtitle, "subtitle")
    inputs = [source] + [path for _, path in audio + subtitles]
    before = [signature(path) for path in inputs]
    stream, captions = validate_inputs(source, audio, subtitles)
    result = {
        "ok": True, "version": VERSION, "mode": "execute" if execute else "plan",
        "written": False, "video": {"codec": stream["codec_name"], "mode": "copy",
                                    "seconds": str(duration(stream))},
        "audio": [{"language": lang, "default": lang == default_audio, "codec": "aac"}
                  for lang, _ in audio],
        "subtitles": [{"language": lang, "default": lang == default_subtitle,
                       "codec": "mov_text", "cues": len(captions[i])}
                      for i, (lang, _) in enumerate(subtitles)],
        "qc": None,
    }
    if not execute:
        return result
    with TemporaryDirectory(prefix=".avt-", dir=out.parent) as td:
        candidate = Path(td) / "candidate.mp4"
        mux(source, audio, subtitles, default_audio, default_subtitle, candidate)
        result["qc"] = verify(candidate, source, audio, subtitles, default_audio,
                              default_subtitle, captions)
        if before != [signature(path) for path in inputs]:
            raise MediaError("One or more inputs changed during packaging")
        result["bytes"] = candidate.stat().st_size
        # Same filesystem, atomic no-replace. Never fall back to rename or overwrite.
        try:
            os.link(candidate, out)
        except FileExistsError as exc:
            raise MediaError("Output appeared during packaging. It was left intact") from exc
        except OSError as exc:
            raise MediaError("Publication requires write access and local hard-link support") from exc
        result["written"] = True
    return result


def parse_track(value):
    lang, separator, location = value.partition("=")
    if not separator or not location:
        raise argparse.ArgumentTypeError("Expected LANGUAGE=FILE")
    return lang, Path(location)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="MOV or MP4 with one video stream")
    p.add_argument("--out", type=Path, required=True, help="New MP4 in an existing directory")
    p.add_argument("--version", action="version", version=VERSION)
    for name in ("audio", "subtitle"):
        p.add_argument("--" + name, type=parse_track, action="append", metavar="LANG=FILE",
                       required=name == "audio", default=[], help="Repeat for each language")
        p.add_argument("--default-" + name, metavar="LANG", help="Default is the first entry")
    p.add_argument("--execute", action="store_true", help="Mux, verify and publish locally")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        report = package(args.source, args.out, audio=args.audio, subtitles=args.subtitle,
                         default_audio=args.default_audio, default_subtitle=args.default_subtitle,
                         execute=args.execute)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report = {"ok": False, "error": qc.error_text(exc)}
    print(json.dumps(report, indent=None if args.json else 2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
