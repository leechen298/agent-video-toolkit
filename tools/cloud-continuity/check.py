"""Locate steps and sustained changes in paired, tracked luma measurements."""

import argparse
from collections import deque
import csv
from itertools import pairwise
import json
import math
from pathlib import Path
import sys


def samples(source):
    reader = csv.reader(source, strict=True)
    if next(reader, []) != ["frame", "before", "after"]:
        raise ValueError("expected CSV header frame,before,after")
    previous = None
    for row in reader:
        if len(row) != 3 or not row[0].isascii() or not row[0].isdecimal():
            raise ValueError(f"line {reader.line_num}: expected an unsigned frame and two means")
        frame = int(row[0])
        if previous is not None and frame != previous + 1:
            raise ValueError(f"line {reader.line_num}: expected consecutive frame {previous + 1}")
        previous = frame
        try:
            a, b = map(float, row[1:])
        except ValueError:
            raise ValueError(f"line {reader.line_num}: invalid mean") from None
        if not (0 <= a <= 255 and 0 <= b <= 255):
            raise ValueError(f"line {reader.line_num}: means must be finite and in [0,255]")
        yield frame, (a, b, b - a)


def peak(result, key, start, stop, delta):
    if result[key] is None or abs(delta) > abs(result[key]["delta"]):
        result[key] = {"start": start, "end": stop, "delta": delta}


def inspect(source, window=8, step=4, ramp=6):
    """Window length is measured in adjacent frame pairs. Endpoints are inclusive."""
    if type(window) is not int or not 3 <= window <= 600:
        raise ValueError("window must be an integer from 3 through 600")
    if not all(math.isfinite(v) and v > 0 for v in (step, ramp)):
        raise ValueError("step and ramp thresholds must be positive and finite")
    tracks = ("before", "after", "after_minus_before")
    series = {name: {"step_count": 0, "max_step": None, "ramp_windows": 0,
                     "strongest_ramp": None} for name in tracks}
    # Keep at most a window of samples. The first and last frames of each
    # finding belong to the input clock even when the clip starts mid-shot.
    history = deque(maxlen=window + 1)
    count = 0
    for frame, values in samples(source):
        count += 1
        history.append(values)
        if count < 2:
            continue
        for i, name in enumerate(tracks):
            report = series[name]
            jump = values[i] - history[-2][i]
            peak(report, "max_step", frame - 1, frame, jump)
            if abs(jump) >= step:
                report["step_count"] += 1
            if count <= window:
                continue
            delta = values[i] - history[0][i]
            if abs(delta) < ramp:
                continue
            # Exclude steps, concentrated jumps below the step threshold,
            # and oscillations that happen to end far from the start.
            changes = [abs(y[i] - x[i]) for x, y in pairwise(history)]
            largest = max(changes)
            if (largest < step and largest <= 2 * abs(delta) / window
                    and abs(delta) >= 0.8 * math.fsum(changes)):
                report["ramp_windows"] += 1
                peak(report, "strongest_ramp", frame - window, frame, delta)
    if count <= window:
        raise ValueError(f"provide at least {window + 1} consecutive samples")
    return {"frames": count, "start": frame - count + 1, "end": frame,
            "window": window, "step": step, "ramp": ramp, "series": series}


def describe(result):
    def summary(item):
        if item is None:
            return "none"
        return f"{item['delta']:+.4g} [{item['start']},{item['end']}]"

    print(f"Frames {result['start']} to {result['end']} inclusive. "
          f"Step >= {result['step']}, ramp >= {result['ramp']} over {result['window']} intervals.")
    for name, stat in result["series"].items():
        print(f"{name}: steps {stat['step_count']}, largest adjacent change {summary(stat['max_step'])}, "
              f"ramp windows {stat['ramp_windows']}, strongest {summary(stat['strongest_ramp'])}")
    print("Review candidates only. Check alignment, exposure, masks and playback.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("csv", nargs="?", type=Path, help="UTF-8 file with frame,before,after")
    source.add_argument("--demo", action="store_true", help="use the bundled synthetic example")
    parser.add_argument("--window", type=int, default=8, help="intervals in a ramp window (3-600, default 8)")
    parser.add_argument("--step", type=float, default=4, help="adjacent absolute threshold (default 4)")
    parser.add_argument("--ramp", type=float, default=6, help="absolute window threshold (default 6)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON on stdout")
    args = parser.parse_args()
    path = Path(__file__).with_name("demo.csv") if args.demo else args.csv
    try:
        if not path.is_file():
            raise ValueError("please supply a regular CSV file")
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            report = inspect(stream, args.window, args.step, args.ramp)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, allow_nan=False, indent=2))
    else:
        describe(report)


if __name__ == "__main__":
    main()
