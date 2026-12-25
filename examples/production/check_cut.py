"""Read a small, single-track cut. Print event positions in frames and samples."""
import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def natural(value, name, minimum=0):
    require(type(value) is int and value >= minimum, f"{name} must be an integer >= {minimum}")
    return value


def label(value, name):
    require(isinstance(value, str) and value.strip(), f"invalid {name}")
    return value


def no_repeated_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"repeated field {key}")
        result[key] = value
    return result


def inspect_cut(cut):
    """Use zero-based half-open spans and round sample boundaries to nearest, ties up."""
    require(isinstance(cut, dict), "expected a cut")
    edit = label(cut["edit"], "edit")
    require(isinstance(cut["fps"], list), "fps must be a pair")
    numerator, denominator = cut["fps"]
    fps = Fraction(natural(numerator, "fps numerator", 1), natural(denominator, "fps denominator", 1))
    rate = natural(cut["sample_rate"], "sample_rate", 1)
    count = natural(cut["frames"], "frames", 1)
    require(isinstance(cut["shots"], list) and cut["shots"], "expected shots")

    def sample(frame):
        return int(frame * rate / fps + Fraction(1, 2))

    cursor = 0
    shots = {}
    for shot in cut["shots"]:
        require(isinstance(shot, dict), "expected a shot")
        name = label(shot["id"], "shot ID")
        require(name not in shots, f"duplicate shot {name}")
        start = natural(shot["in"], "in")
        end = natural(shot["out"], "out")
        require(start == cursor and end > start, f"{name} must start at {cursor} and have positive length")
        require(isinstance(shot["handles"], list), f"{name} needs a pair of handles")
        pre, post = shot["handles"]
        natural(pre, "leading handle")
        natural(post, "trailing handle")
        require(isinstance(shot["events"], dict), f"{name} needs an events object")
        events = {}
        for event, frame in shot["events"].items():
            label(event, "event")
            natural(frame, event)
            require(start <= frame < end, f"{name}/{event} outside [{start}, {end})")
            events[event] = {"frame": frame, "local": frame - start,
                             "with_handles": pre + frame - start, "sample": sample(frame)}
        shots[name] = {"frames": end - start, "render_frames": end - start + pre + post,
                       "samples": sample(end) - sample(start), "events": events}
        cursor = end
    require(cursor == count, f"last out must equal {count}")
    return {"edit": edit, "frames": count, "seconds": str(count / fps),
            "samples": sample(count), "shots": shots}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cut", type=Path, help="UTF-8 cut sheet such as cut.json")
    args = parser.parse_args()
    try:
        cut = json.loads(args.cut.read_text(encoding="utf-8"), object_pairs_hook=no_repeated_fields)
        print(json.dumps(inspect_cut(cut), ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError, RecursionError) as error:
        print(f"Invalid cut: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
