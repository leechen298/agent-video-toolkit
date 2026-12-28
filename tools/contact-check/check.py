#!/usr/bin/env python3
"""Compare opaque layer depths with the rendered ID and independent contact probes."""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

COLUMNS = "frame,x,y,z_a,z_b,visible,expected,gap".split(",")
IDS = {"A", "B", "empty"}


def number(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("expected a finite measurement")
    return result


def depth(value):
    if not value:
        return None
    result = number(value)
    if result <= 0:
        raise ValueError("depth must be positive or blank for a masked pixel")
    return result


def nearest(a, b, epsilon):
    if a is None:
        return "empty" if b is None else "B"
    if b is None:
        return "A"
    if math.isclose(a, b, rel_tol=0, abs_tol=epsilon):
        return "tie"
    return "A" if a < b else "B"


def inspect(stream, depth_epsilon, gap_epsilon):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != COLUMNS:
        raise ValueError("expected header " + ",".join(COLUMNS))
    counts = Counter()
    findings = []
    seen = set()
    frames = set()
    for row in reader:
        try:
            frame, x, y, za, zb, visible, expected, gap = row
            point = int(frame), int(x), int(y)
            if min(point) < 0 or point in seen:
                raise ValueError("negative or duplicate frame,x,y")
            if visible not in IDS | {"other", "unknown"} or expected not in IDS | {""}:
                raise ValueError("invalid visible or expected ID")
            front = nearest(depth(za), depth(zb), depth_epsilon)
            distance = number(gap) if gap else None
        except ValueError as exc:
            raise ValueError(f"row {reader.line_num}: {exc}") from exc
        seen.add(point)
        frames.add(point[0])
        flags = []
        # A third layer, transparency or ambiguous depth cannot establish an order.
        if visible not in IDS or front == "tie":
            flags.append("unresolved")
        elif front != visible:
            flags.append("depth_mismatch")
        if expected and visible not in ("unknown", "other") and expected != visible:
            flags.append("unexpected_id")
        # A signed world-space separation must be supplied by the geometry pass.
        # Subtracting depths along the camera ray does not measure contact.
        if distance is not None:
            counts["gap_samples"] += 1
            if distance > gap_epsilon:
                flags.append("floating")
            elif distance < -gap_epsilon:
                flags.append("penetrating")
        if flags:
            counts.update(flags)
            findings.append(dict(frame=point[0], x=point[1], y=point[2], nearest=front,
                                 visible=visible, expected=expected or None, gap=distance, flags=flags))
    if not seen:
        raise ValueError("no probe rows")
    return dict(frames=sorted(frames), samples=len(seen), gap_samples=counts["gap_samples"],
                depth_epsilon=depth_epsilon, gap_epsilon=gap_epsilon,
                counts={k: counts[k] for k in ("depth_mismatch", "unexpected_id", "unresolved",
                                              "floating", "penetrating")}, findings=findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probes", type=Path, help="CSV header: " + ",".join(COLUMNS))
    parser.add_argument("--depth-epsilon", type=number, default=0.0, help="absolute depth tie tolerance")
    parser.add_argument("--gap-epsilon", type=number, default=0.0, help="absolute contact tolerance")
    args = parser.parse_args()
    if min(args.depth_epsilon, args.gap_epsilon) < 0:
        parser.error("tolerances must be nonnegative")
    try:
        with args.probes.open("r", encoding="utf-8-sig", newline="") as stream:
            result = inspect(stream, args.depth_epsilon, args.gap_epsilon)
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
