"""Map local review notes to unit-speed source ranges without opening media."""
import argparse
from bisect import bisect_right
import csv
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video-review"))
from review_notes import read

HEADER = ["start", "end", "source", "first", "look", "fps_num", "fps_den"]
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def number(value):
    if not re.fullmatch("[0-9]{1,10}", value):
        raise ValueError("unsigned integer required")
    return int(value)


def read_ranges(path, review):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("expected a regular CSV up to 4 MiB")
    spans = []
    edge = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != HEADER:
            raise ValueError("unexpected CSV header")
        for row in rows:
            if len(row) != len(HEADER):
                raise ValueError(f"row {rows.line_num} has missing or extra fields")
            start, end, source, first, look, num, den = row
            a, b, offset, n, d = map(number, [start, end, first, num, den])
            if a != edge or b <= a or b > review["frames"]:
                raise ValueError(f"expected a nonempty span starting at {edge}")
            if not (LABEL.fullmatch(source) and LABEL.fullmatch(look)):
                raise ValueError("expected short source and look labels")
            if not d or Fraction(n, d) != Fraction(*review["fps"]):
                raise ValueError("frame rate mismatch")
            spans.append((a, b, source, offset, look))
            edge = b
    if edge != review["frames"]:
        raise ValueError("incomplete timeline")
    return spans


def trace(review, spans, wanted):
    starts = [row[0] for row in spans]
    hits = []
    for index, note in enumerate(review["notes"]):
        frame = note["frame"]
        start, end, source, first, look = spans[bisect_right(starts, frame) - 1]
        hits.append(dict(note=index, frame=frame, source=source,
                         source_frame=first + frame - start, look=look,
                         span=[start, end], matches=look == wanted if wanted else None))
    cuts = []
    for left, right in zip(spans, spans[1:]):
        start = right[0]
        same_source = left[2] == right[2]
        cuts.append(dict(check=[start - 1, start], source_change=not same_source,
                         look_change=left[4] != right[4],
                         source_step=right[3] - (left[3] + start - left[0] - 1)
                         if same_source else None))
    return dict(frames=review["frames"], fps=review["fps"], notes=hits,
                boundaries=cuts, mismatches=sum(h["matches"] is False for h in hits)
                if wanted else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("ranges", type=Path)
    parser.add_argument("--expect-look", help="check every note against this look label")
    args = parser.parse_args()
    if args.expect_look is not None and not LABEL.fullmatch(args.expect_look):
        parser.error("invalid look label")
    try:
        review = read(args.review)
        report = trace(review, read_ranges(args.ranges, review), args.expect_look)
    except (ValueError, OSError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 1 if report["mismatches"] else 0


if __name__ == "__main__":
    sys.exit(main())
