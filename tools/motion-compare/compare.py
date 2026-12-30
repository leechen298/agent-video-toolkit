#!/usr/bin/env python3
"""Stack matching CFR clips at native speed and compare a fixed patch before and after encoding."""
import argparse
import json
import statistics
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory


INPUT = ["-protocol_whitelist", "file", "-format_whitelist", "mov", "-threads", "2"]
FF = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n"]
TAGS = dict(color_space="bt709", color_transfer="bt709", color_primaries="bt709",
            color_range="tv", pix_fmt="yuv420p", sample_aspect_ratio="1:1")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def probe(path, fields, video=False):
    cmd = ["ffprobe", "-v", "error", *INPUT]
    if video:
        cmd.extend(["-select_streams", "v:0"])
    cmd.extend(["-show_entries", fields, "-of", "json", "-i", str(path)])
    result = subprocess.run(cmd, capture_output=True, check=True)
    require(not result.stderr, "Decoder reported an error")
    return json.loads(result.stdout)


def inspect(path, silent=False):
    require(path.is_file(), "Expected a local movie file")
    fields = "codec_type,width,height,nb_frames,time_base,avg_frame_rate,duration_ts," + ",".join(TAGS)
    streams = probe(path, "stream=" + fields + ":stream_side_data=rotation")["streams"]
    videos = [s for s in streams if s["codec_type"] == "video"]
    require(len(videos) == 1 and (not silent or len(streams) == 1), "Unexpected stream layout")
    s = videos[0]
    require(all(s.get(k) == v for k, v in TAGS.items()), "Need square-pixel BT.709 limited yuv420p")
    require(not any(t.get("rotation") for t in s.get("side_data_list", [])), "Flatten rotation first")
    w, h, count = s["width"], s["height"], int(s["nb_frames"])
    require(w % 2 == h % 2 == 0 and count > 0, "Expected even dimensions and a positive frame count")
    fps = Fraction(s["avg_frame_rate"])
    ticks = 1 / (fps * Fraction(s["time_base"]))
    require(ticks.denominator == 1 and ticks > 0, "Need a whole number of ticks per frame")
    step = int(ticks)
    frames = probe(path, "frame=pts,duration,pkt_duration,width,height,interlaced_frame,pix_fmt",
                   video=True)["frames"]
    require(len(frames) == count and int(s["duration_ts"]) == count * step, "Frame count or duration mismatch")
    for n, f in enumerate(frames):
        require(f.get("pts") == n * step and f.get("duration", f.get("pkt_duration")) == step,
                f"Expected zero-based constant cadence at frame {n}")
        require((f["width"], f["height"], f["pix_fmt"], f["interlaced_frame"]) == (w, h, "yuv420p", 0),
                f"Picture format changed or interlaced at frame {n}")
    return w, h, count, fps


def encode(paths, movie, start, end, rate):
    cmd = [*FF, "-filter_complex_threads", "2"]
    filters = []
    for i, path in enumerate(paths):
        cmd.extend([*INPUT, "-i", str(path)])
        filters.append(f"[{i}:v:0]trim=start_frame={start}:end_frame={end},"
                       f"settb=expr={rate.denominator}/{rate.numerator},setpts=N[p{i}]")
    filters.append("[p0][p1]vstack=inputs=2:shortest=1,"
                   "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[stack]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[stack]", "-an", "-sn", "-dn", "-map_metadata", "-1",
                "-map_chapters", "-1", "-c:v", "libx264", "-threads", "2", "-crf", "15",
                "-pix_fmt", "yuv420p", "-fps_mode", "passthrough",
                "-color_trc", "bt709", "-video_track_timescale", str(rate.numerator),
                "-movflags", "+faststart", str(movie)])
    subprocess.run(cmd, check=True)


def measure(patch, w, h, min_y, min_rb):
    area = w * h
    y = patch[:area]
    u, v = patch[area:area + area // 4], patch[area + area // 4:]
    levels = Counter(y)
    total = 0
    for level in sorted(levels):
        total += levels[level]
        if total * 2 >= area:
            break
    warm = 0
    # BT.709 limited range. Compare unclipped R' minus B' in 8-bit full-range units.
    for j, (cb, cr) in enumerate(zip(u, v)):
        if (15748 * (cr - 128) - 18556 * (cb - 128)) * 255 >= min_rb * 2240000:
            row, col = divmod(j, w // 2)
            k = row * 2 * w + col * 2
            warm += ((y[k] >= min_y) + (y[k + 1] >= min_y) +
                     (y[k + w] >= min_y) + (y[k + w + 1] >= min_y))
    return {"lower_median_y": level, "warm_fraction": warm / area}


def series(path, start, length, roi, min_y, min_rb, offset=0):
    x, y, w, h = roi
    graph = f"trim=start_frame={start}:end_frame={start+length},crop={w}:{h}:{x}:{y+offset}"
    cmd = [*FF, *INPUT, "-i", str(path), "-map", "0:v:0", "-vf", graph, "-fps_mode", "passthrough",
           "-threads", "1", "-pix_fmt", "yuv420p", "-f", "rawvideo", "pipe:1"]
    rows = []
    size = w * h * 3 // 2
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            for i in range(length):
                patch = proc.stdout.read(size)
                require(len(patch) == size, f"Incomplete patch at frame {start+i}")
                rows.append(measure(patch, w, h, min_y, min_rb))
            require(not proc.stdout.read(1), "Extra frame data")
        finally:
            proc.stdout.close()
    require(proc.returncode == 0, "Patch extraction failed")
    return rows


def snapshot(paths):
    return [(s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns) for s in map(Path.stat, paths)]


def compare(a):
    paths = [p.resolve(strict=True) for p in (a.before, a.after)]
    originals = snapshot(paths)
    spec = inspect(paths[0])
    require(inspect(paths[1]) == spec, "Input size, length or rate differs")
    width, height, count, rate = spec
    end = count if a.end is None else a.end
    require(0 <= a.start < end <= count, "Invalid half-open frame range")
    n = end - a.start
    roi = tuple(map(int, a.roi.split(",")))
    x, y, w, h = roi
    require(min(x, y) >= 0 and min(w, h) > 0 and x + w <= width and y + h <= height
            and all(i % 2 == 0 for i in roi), "ROI must be in bounds and aligned to 2x2 chroma blocks")
    require(0 <= a.min_y <= 255 and 0 <= a.min_rb <= 255, "Thresholds must be in 0..255")
    require(not a.out.exists() and not a.out.is_symlink(), "Choose a new output directory")
    with TemporaryDirectory(dir=a.out.parent) as tmp:
        movie = Path(tmp) / "comparison.mp4"
        encode(paths, movie, a.start, end, rate)
        require(inspect(movie, silent=True) == (width, height * 2, n, rate), "Output clock or size mismatch")
        params = (n, roi, a.min_y, a.min_rb)
        data = {"before": series(paths[0], a.start, *params), "after": series(paths[1], a.start, *params),
                "top": series(movie, 0, *params), "bottom": series(movie, 0, *params, offset=height)}
        medians = {k: {metric: statistics.median(r[metric] for r in rows) for metric in rows[0]}
                   for k, rows in data.items()}
        report = dict(version=1, fps=str(rate), input_frames=count, width=width, height=height,
                      start=a.start, end_exclusive=end, output_frames=n, roi=roi,
                      min_y=a.min_y, min_unclipped_r_prime_minus_b_prime=a.min_rb, medians=medians,
                      frames=[dict(source=a.start+i, output=i, **{k: v[i] for k, v in data.items()})
                              for i in range(n)])
        report_file = Path(tmp) / "report.json"
        report_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        require(snapshot(paths) == originals, "Input changed during comparison")
        a.out.mkdir()
        movie.rename(a.out / movie.name)
        report_file.rename(a.out / report_file.name)
    print(a.out / "comparison.mp4")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="Reference clip (top)")
    parser.add_argument("after", type=Path, help="Candidate clip (bottom)")
    parser.add_argument("--start", type=int, default=0, help="First frame, zero-based")
    parser.add_argument("--end", type=int, help="Exclusive frame limit, default full length")
    parser.add_argument("--roi", required=True, help="Even x,y,width,height within one input")
    parser.add_argument("--min-y", type=int, default=128, help="Minimum limited-range Y code (default 128)")
    parser.add_argument("--min-rb", type=int, default=64, help="Minimum unclipped R′ minus B′ (default 64)")
    parser.add_argument("--out", required=True, type=Path, help="New directory under an existing parent")
    try:
        compare(parser.parse_args())
    except (ValueError, OSError, KeyError, ZeroDivisionError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
