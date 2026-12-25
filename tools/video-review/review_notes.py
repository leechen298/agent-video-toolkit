"""Validate avt-review/1 and print aggregate counts. Never opens a clip."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

LIMIT = 2 * 1024 * 1024
FORMAT = "avt-review/1"
PATH = re.compile(r"file:|(?:^|\s)(?:[a-z]:[\\/]|\\\\|[~.]?/[^\s/])", re.IGNORECASE)


def require(condition, field):
    if not condition:
        raise ValueError(field)


def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def text(x, limit, optional=False):
    return (isinstance(x, str) and len(x) <= limit and (optional or bool(x.strip()))
            and not PATH.search(x) and not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", x))


def seconds(x, end):
    return type(x) in (int, float) and 0 <= x <= end and math.isfinite(x)


def validate(data):
    fields = {"format", "context", "fps", "frames", "width", "height", "cues", "notes"}
    require(isinstance(data, dict) and data.keys() == fields and data["format"] == FORMAT, "format")
    require(text(data["context"], 120, True), "context")
    for field in ("width", "height"):
        require(integer(data[field], 1, 65536), field)
    frames = data["frames"]
    require(integer(frames, 1, 2_147_483_647), "frames")
    fps = data["fps"]
    require(isinstance(fps, list) and len(fps) == 2
            and all(integer(v, 1, 1_000_000) for v in fps), "fps")
    num, den = fps
    require(den <= num <= 480 * den, "fps")
    end = (frames + 1) * den / num
    for group in ("cues", "notes"):
        entries = data[group]
        require(isinstance(entries, list) and len(entries) <= 4096, group)
        previous = -1
        for i, row in enumerate(entries):
            where = f"{group}[{i}]"
            cue = group == "cues"
            fields = {"frame", "title"} if cue else {"frame", "target", "presented", "text"}
            require(isinstance(row, dict) and row.keys() == fields, where)
            frame = row["frame"]
            require(integer(frame, 0, frames - 1) and frame >= previous
                    and (not cue or frame > previous), where + ".frame")
            previous = frame
            if cue:
                require(text(row["title"], 80), where + ".title")
            else:
                require(text(row["text"], 1000), where + ".text")
                require(seconds(row["target"], end)
                        and abs(row["target"] - frame * den / num) <= 0.000002, where + ".target")
                shown = row["presented"]
                require(shown is None or seconds(shown, end), where + ".presented")
    return data


def unique(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "duplicate key")
        data[key] = value
    return data


def read(path):
    require(path.is_file() and not path.is_symlink(), "file")
    with path.open("rb") as handle:
        contents = handle.read(LIMIT + 1)
    require(len(contents) <= LIMIT, "size")
    return validate(json.loads(contents.decode("utf-8-sig"), object_pairs_hook=unique))


def summary(data):
    validate(data)
    cues = [{"frame": cue["frame"], "notes": 0} for cue in data["cues"]]
    which, before = -1, 0
    errors = []
    notes = data["notes"]
    for note in notes:
        while which + 1 < len(cues) and cues[which + 1]["frame"] <= note["frame"]:
            which += 1
        if which < 0:
            before += 1
        else:
            cues[which]["notes"] += 1
        if note["presented"] is not None:
            errors.append(abs(note["presented"] - note["target"]))
    return {"format": FORMAT, "frames": data["frames"], "fps": data["fps"], "notes": len(notes),
            "before_first_cue": before, "by_cue": cues, "unreported": len(notes) - len(errors),
            "max_abs_delta_ms": round(max(errors) * 1000, 3) if errors else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="One local JSON review")
    parser.add_argument("--json", action="store_true", help="Print per-cue counts as JSON")
    args = parser.parse_args()
    try:
        result = summary(read(args.review))
    except (OSError, ValueError, RecursionError):
        print("Invalid or unreadable avt-review/1 file · 无法读取或格式错误 · "
              "ファイルを読み取れないか形式が無効です", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result))
    else:
        print(f"{result['frames']} frames / 帧 / フレーム · "
              f"{len(result['by_cue'])} cues / 镜头 / カット · "
              f"{result['notes']} notes / 意见 / メモ · "
              f"{result['unreported']} unreported / 无呈现时间 / 表示時刻なし")
    return 0


if __name__ == "__main__":
    sys.exit(main())
