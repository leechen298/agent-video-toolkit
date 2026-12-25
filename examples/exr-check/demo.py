"""Write two tiny temporary EXRs, test their passes, and remove both on exit."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

TOOL = Path(__file__).resolve().parents[2] / "tools/exr-check"
sys.path.insert(0, str(TOOL))
import exr_check


def planes(np, prefix="Base"):
    x = np.arange(24, dtype=np.float32).reshape(4, 6)
    result = {
        "Combined.R": x / 12, "Combined.G": x / 24, "Combined.B": x * 0.25,
        "Combined.A": np.tile(np.array([0, 0, 0.25, 0.5, 1, 1], dtype=np.float32), (4, 1)),
        "Normal.X": np.zeros_like(x), "Normal.Y": np.zeros_like(x), "Normal.Z": np.ones_like(x),
        "Depth.Z": x + 1,
    }
    return {(prefix + "." if prefix else "") + k: v for k, v in result.items()}


def demo():
    exr, np = exr_check.libraries()
    with TemporaryDirectory() as tmp:
        base = Path(tmp) / "base.exr"
        multi = Path(tmp) / "layers.exr"
        exr.File({}, planes(np)).write(str(base))
        original = base.read_bytes()
        strict = exr_check.inspect(base)
        values = {**planes(np, "Left"), **planes(np, "Right")}
        values["Right.Depth.Z"][1, 3] = np.inf
        exr.File({}, values).write(str(multi))
        source = multi.read_bytes()
        ambiguous = exr_check.check(multi, preset="passes")
        selected = exr_check.check(multi, preset="passes", prefix="Left", size=(6, 4))
        complete = exr_check.check(multi)
        if (strict["coverage"] != 0.666667 or strict["opaque"] != 0.333333
                or ambiguous["ok"] or ambiguous["issues"][0]["code"] != "ambiguous"
                or not selected["ok"] or complete["ok"] or complete["finite"]
                or complete["issues"] != [{"code": "nonfinite", "channel": "Right.Depth.Z",
                                            "count": 1, "first_xy": [3, 1]}]
                or base.read_bytes() != original or multi.read_bytes() != source):
            raise ValueError("Unexpected EXR result or an input changed")
        return {
            "ok": True, "openexr": exr.__version__, "numpy": np.__version__,
            "resolution": strict["resolution"], "coverage": strict["coverage"],
            "opaque": strict["opaque"], "ambiguous": ambiguous["issues"][0]["prefixes"],
            "selected": len(selected["selected"]), "all": len(complete["selected"]),
            "expected_failure": complete["issues"][0], "inputs_unchanged": True,
        }


if __name__ == "__main__":
    try:
        print(json.dumps(demo(), allow_nan=False, indent=2))
    except exr_check.CheckError as error:
        print(json.dumps({"ok": False, "issues": [error.issue]}))
        sys.exit(1)
