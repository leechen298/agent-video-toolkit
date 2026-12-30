"""Inspect screen motion on a constant frame grid. Reads a CSV, writes stdout only."""
import argparse
import csv
from fractions import Fraction
from itertools import pairwise
import json
import math
from pathlib import Path
import re
from statistics import median


def frame_rate(text):
    if not re.fullmatch(r"[0-9]+(?:[./][0-9]+)?", text):
        raise ValueError("use a decimal frame rate or an integer ratio")
    rate = float(Fraction(text))
    if not 0 < rate <= 100000:
        raise ValueError("invalid frame rate")
    return rate


def read_points(stream):
    reader = csv.reader(stream, strict=True)
    columns = next(reader, [])
    required = {"frame", "x", "y"}
    reference = {"ref_x", "ref_y"}
    names = set(columns)
    if (names - required - reference - {"size"} or not required <= names
            or len(names) != len(columns) or len(names & reference) == 1):
        raise ValueError("expected frame,x,y with optional ref_x,ref_y pair and/or size")
    last = -1
    for row in reader:
        if len(row) != len(columns):
            raise ValueError(f"line {reader.line_num}: wrong column count")
        fields = dict(zip(columns, row))
        number = fields.pop("frame").strip()
        if not re.fullmatch("[0-9]+", number) or int(number) <= last:
            raise ValueError(f"line {reader.line_num}: frame must be a strictly increasing integer >= 0")
        last = int(number)
        try:
            values = {k: float(v) for k, v in fields.items()}
        except ValueError:
            raise ValueError(f"line {reader.line_num}: expected numeric pixel values") from None
        if any(not math.isfinite(x) or abs(x) > 1e9 for x in values.values()):
            raise ValueError(f"line {reader.line_num}: pixel value is non-finite or out of range")
        if "size" in values and values["size"] <= 0:
            raise ValueError(f"line {reader.line_num}: size must be positive")
        yield last, values


def reversals(axis, start, epsilon):
    """Flag the first opposite step after any hold or sub-threshold jitter."""
    hits = []
    direction = 0
    for end, (a, b) in enumerate(pairwise(axis), start + 1):
        if abs(b - a) <= epsilon:
            continue
        sign = 1 if b > a else -1
        if direction and sign != direction:
            hits.append(end)
        direction = sign
    return hits


def speeds(distances, start, fps):
    peak = max(range(len(distances)), key=distances.__getitem__)
    return {"peak_px_s": distances[peak] * fps, "peak_end": start + peak + 1,
            "median_px_s": median(distances) * fps}


def summarize(points, start, fps, epsilon):
    result = {"start": start, "stop": start + len(points)}

    def extremes(axis):
        return [start + axis.index(min(axis)), start + axis.index(max(axis))]

    def motion(x, y):
        lengths = [math.dist(a, b) for a, b in pairwise(zip(x, y))]
        return {**speeds(lengths, start, fps),
                "span_x_px": max(x) - min(x), "span_y_px": max(y) - min(y),
                "extrema_x": extremes(x), "extrema_y": extremes(y),
                "reverse_x": reversals(x, start, epsilon),
                "reverse_y": reversals(y, start, epsilon)}

    x, y = [p["x"] for p in points], [p["y"] for p in points]
    result["screen"] = motion(x, y)
    if "ref_x" in points[0]:
        rx, ry = [p["ref_x"] for p in points], [p["ref_y"] for p in points]
        result["reference"] = motion(rx, ry)
        result["relative"] = motion([a - b for a, b in zip(x, rx)],
                                    [a - b for a, b in zip(y, ry)])
    if "size" in points[0]:
        sizes = [p["size"] for p in points]
        changes = [b - a for a, b in pairwise(sizes)]
        stats = speeds([abs(d) for d in changes], start, fps)
        result["size"] = {**stats, "extrema": extremes(sizes),
                          "signed_peak_px_s": changes[stats["peak_end"] - start - 1] * fps,
                          "reverse": reversals(sizes, start, epsilon)}
    return result


def consecutive(rows):
    points = []
    start = 0
    for number, values in rows:
        if points and number != start + len(points):
            yield start, points
            points = []
        if not points:
            start = number
        points.append(values)
    if points:
        yield start, points


def analyze(stream, fps, epsilon):
    runs, missing, isolated = [], [], []
    previous_stop = None
    for start, points in consecutive(read_points(stream)):
        if previous_stop is not None:
            missing.append([previous_stop, start])
        previous_stop = start + len(points)
        if len(points) == 1:
            isolated.append(start)
        else:
            runs.append(summarize(points, start, fps, epsilon))
    if not runs:
        raise ValueError("include at least one pair of adjacent frames")
    return {"fps": fps, "epsilon_px": epsilon, "missing": missing,
            "isolated": isolated, "runs": runs}


def show(report):
    print(f"{report['fps']:g} fps, reversal tolerance {report['epsilon_px']:g} px/frame")
    for a, b in report["missing"]:
        print(f"Missing [{a}, {b})")
    if report["isolated"]:
        print("Isolated frames", report["isolated"])
    for run in report["runs"]:
        print(f"[{run['start']}, {run['stop']})")
        for key in ("screen", "reference", "relative", "size"):
            if key not in run:
                continue
            t = run[key]
            if key == "size":
                details = f"signed peak {t['signed_peak_px_s']:+g} px/s, reversals {t['reverse']}"
            else:
                details = (f"span ({t['span_x_px']:g}, {t['span_y_px']:g}) px, "
                           f"reversals x {t['reverse_x']}, y {t['reverse_y']}")
            print(f"  {key}: peak {t['peak_px_s']:g} px/s ending at {t['peak_end']}, "
                  f"median {t['median_px_s']:g} px/s, {details}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 frame,x,y, optional ref_x,ref_y and/or size")
    parser.add_argument("--fps", required=True, help="fixed rate, e.g. 24 or 30000/1001")
    parser.add_argument("--epsilon", type=float, default=0.0,
                        help="ignore steps this small (px/frame) only when counting reversals")
    parser.add_argument("--json", action="store_true", help="print JSON instead of plain text")
    args = parser.parse_args()
    if not math.isfinite(args.epsilon) or args.epsilon < 0:
        parser.error("--epsilon must be finite and nonnegative")
    try:
        fps = frame_rate(args.fps)
        if not args.csv.is_file():
            raise ValueError("provide a regular CSV file")
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            report = analyze(stream, fps, args.epsilon)
    except (OSError, ValueError, ZeroDivisionError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, allow_nan=False))
    else:
        show(report)


if __name__ == "__main__":
    main()
