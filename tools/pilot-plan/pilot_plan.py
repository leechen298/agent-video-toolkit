#!/usr/bin/env python3
"""Plan frame reuse and continuous preview windows from an explicit approval list."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

VERSION = "1.0.0"
MAX_BYTES = 4 * 1024 * 1024


class PlanError(ValueError):
    """A selection that cannot be used without guessing."""


def require(ok, message):
    if not ok:
        raise PlanError(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def read(path):
    require(not path.is_symlink() and path.is_file(), "Expected a local regular file")
    with path.open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "Plan exceeds 4 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()),
            "Expected exactly these fields: " + names)


def integer(n, minimum=0):
    return type(n) is int and minimum <= n <= 2_147_483_647


def pair(seq, name, minimum=0):
    require(type(seq) is list and len(seq) == 2 and all(integer(n, minimum) for n in seq),
            f"{name} needs two integers in {minimum}..2147483647")
    return seq


def label(name):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", name),
            "Use a short, neutral edit, method or reel ID")


def approvals(doc, start, stop):
    """Map each destination to a distinct approved local frame."""
    require(isinstance(doc["reels"], list) and doc["reels"], "Missing reels")
    ids = set()
    by_frame = {}
    for reel in doc["reels"]:
        fields(reel, "id edit method frames approved")
        name = reel["id"]
        label(name)
        require(name not in ids, "Duplicate reel ID")
        ids.add(name)
        require(reel["edit"] == doc["edit"], "Mismatched edit")
        require(reel["method"] == doc["method"], "Mismatched method")
        require(integer(reel["frames"], 1), "Invalid reel frame count")
        pairs = reel["approved"]
        require(isinstance(pairs, list) and pairs, "List at least one approved frame per reel")
        used = set()
        for item in pairs:
            dst, src = pair(item, "Approved frame")
            require(start <= dst < stop, f"Destination {dst} falls outside the clip")
            require(src < reel["frames"], f"Frame {src} falls outside its reel")
            require(dst not in by_frame, f"Duplicate destination {dst}")
            require(src not in used, f"Reused local frame {src} in one reel")
            by_frame[dst] = (name, src)
            used.add(src)
    return by_frame


def plan(doc):
    fields(doc, "version edit method clip fps sample_rate reels")
    require(integer(doc["version"]) and doc["version"] == 1, "Expected version 1")
    label(doc["edit"])
    label(doc["method"])
    start, stop = pair(doc["clip"], "Clip")
    require(start < stop, "Empty or reversed clip")
    num, den = pair(doc["fps"], "Frame rate", 1)
    hz = doc["sample_rate"]
    require(integer(hz, 1) and hz * den >= num, "Require at least one audio sample per frame")
    selected = approvals(doc, start, stop)

    def boundary(frame):
        # Nearest sample from timeline origin, ties toward the later sample.
        return (2 * frame * den * hz + num) // (2 * num)

    def span(a, b):
        return {"frames": [a, b], "samples": [boundary(a), boundary(b)]}

    preview, stills, missing = [], [], []
    ordered = sorted(selected)
    cursor = start
    pos = 0
    while pos < len(ordered):
        first = ordered[pos]
        if cursor < first:
            missing.append(span(cursor, first))
        cursor = first
        pieces = []
        # Advance only over explicitly supplied frames. A wide gap costs one span.
        while pos < len(ordered) and ordered[pos] == cursor:
            name, src = selected[cursor]
            if pieces and pieces[-1]["reel"] == name and pieces[-1]["local"][1] == src:
                pieces[-1]["local"][1] += 1
            else:
                pieces.append({"reel": name, "local": [src, src + 1]})
            cursor += 1
            pos += 1
        dest = stills if cursor == first + 1 else preview
        dest.append(dict(span(first, cursor), pieces=pieces))
    if cursor < stop:
        missing.append(span(cursor, stop))

    return {**{k: doc[k] for k in ("version", "edit", "method", "fps", "sample_rate")},
            "clip": span(start, stop), "approved_count": len(ordered),
            "missing_count": stop - start - len(ordered),
            "preview": preview, "stills": stills, "missing": missing}


def interval(pair):
    return f"[{pair[0]},{pair[1]})"


def report(result):
    print(f'{result["edit"]} / {result["method"]}: {result["approved_count"]} approved, '
          f'{result["missing_count"]} missing. All ranges are half-open.')
    for kind in ("preview", "stills", "missing"):
        for run in result[kind]:
            row = f'{kind} {interval(run["frames"])} samples {interval(run["samples"])}'
            if "pieces" in run:
                row += " from " + " + ".join(
                    p["reel"] + interval(p["local"]) for p in run["pieces"])
            print(row)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", type=Path, help="local UTF-8 JSON approval list")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--json", action="store_true", help="print a JSON plan")
    args = parser.parse_args(argv)
    try:
        result = plan(read(args.selection))
    except (OSError, ValueError, RecursionError) as exc:
        message = str(exc) if isinstance(exc, PlanError) else "Cannot read a valid UTF-8 JSON plan"
        if args.json:
            print(json.dumps({"error": message}))
        else:
            print(message, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result))
    else:
        report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
