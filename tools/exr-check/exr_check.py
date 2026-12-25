#!/usr/bin/env python3
"""Read-only checks for flat OpenEXR channels, selected render passes and alpha coverage."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import sys

VERSION = "1.0.0"
CHANNELS = {
    "passes": tuple(["Combined." + c for c in "RGBA"] + ["Normal." + c for c in "XYZ"] + ["Depth.Z"]),
    "rgba": tuple("RGBA"),
}
DTYPES = ("float16", "float32", "uint32")


class CheckError(ValueError):
    def __init__(self, code, message, **context):
        self.issue = {"code": code, "message": message, **context}
        super().__init__(message)


def libraries():
    try:
        import OpenEXR
        import numpy as np
    except (ImportError, OSError) as exc:
        raise CheckError("dependencies", "Use Python with OpenEXR and NumPy installed") from exc
    if not hasattr(OpenEXR, "File"):
        raise CheckError("dependencies", "OpenEXR.File support is required")
    return OpenEXR, np


def _header(exr, stream, limit):
    if stream.read(4) != b"v/1\x01":
        raise CheckError("format", "Invalid OpenEXR signature")
    stream.seek(0)
    with exr.File(stream, header_only=True, separate_channels=True) as image:
        if len(image.parts) != 1:
            raise CheckError("parts", "Expected one flat EXR part")
        header = image.header()
        if header["type"] not in (exr.scanlineimage, exr.tiledimage):
            raise CheckError("storage", "Deep EXR is outside the supported scope")
        if "tiles" in header and header["tiles"].mode != exr.ONE_LEVEL:
            raise CheckError("levels", "Mipmap and ripmap levels are unsupported")
        channels = header["channels"]
        if any(c.xSampling != 1 or c.ySampling != 1 for c in channels):
            raise CheckError("sampling", "All channels must have full-resolution sampling")
        (x0, y0), (x1, y1) = header["dataWindow"]
        width, height = int(x1) - int(x0) + 1, int(y1) - int(y0) + 1
        names = sorted(c.name for c in channels)
        if width < 1 or height < 1 or not names or len(set(names)) != len(names):
            raise CheckError("header", "Invalid data window or channel names")
        estimated = width * height * len(names) * 4
        if estimated > limit * 1024 * 1024:
            raise CheckError("budget", "Channel array estimate exceeds --max-mib",
                             estimated_bytes=estimated)
        return {"resolution": [width, height], "origin": [int(x0), int(y0)], "channels": names}


def _select(names, preset, requested, prefix, alpha, dtype):
    if prefix == ".":
        prefix = ""
    if prefix is not None and (not isinstance(prefix, str) or prefix.endswith(".")):
        raise CheckError("options", "Use a prefix without a trailing dot, or . for the root")
    if requested is not None:
        if preset is not None or not isinstance(requested, (tuple, list)) or not requested:
            raise CheckError("options", "Choose a preset or a non-empty list of channels")
        if any(not isinstance(x, str) or not x for x in requested) or len(set(requested)) != len(requested):
            raise CheckError("options", "Use unique non-empty channel names")
        preset = "selected"
    elif preset is None:
        preset = "all"
    elif preset not in ("all", "rgba", "passes"):
        raise CheckError("options", "Unknown preset")
    if dtype is not None and dtype not in DTYPES:
        raise CheckError("options", "Unsupported dtype")
    if preset in CHANNELS:
        if alpha is not None:
            raise CheckError("options", "This preset already chooses an alpha channel")
        requested = CHANNELS[preset]
        if prefix is None:
            candidates = set()
            for name in names:
                for suffix in requested:
                    if name == suffix:
                        candidates.add("")
                    elif name.endswith("." + suffix):
                        candidates.add(name[:-len(suffix)-1])
            if len(candidates) > 1:
                raise CheckError("ambiguous", "Choose a layer with --prefix",
                                 prefixes=sorted(x or "." for x in candidates))
            prefix = next(iter(candidates), "")
        alpha = "Combined.A" if preset == "passes" else "A"
    if preset == "passes":
        if dtype not in (None, "float32"):
            raise CheckError("options", "The passes preset requires float32")
        dtype = "float32"
    stem = prefix + "." if prefix else ""
    selected = ([name for name in names if name.startswith(stem)]
                if preset == "all" else [stem + name for name in requested])
    absent = sorted(set(selected) - set(names))
    if absent or not selected:
        raise CheckError("missing", "No matching channels or an incomplete selection", missing=absent)
    if alpha is not None:
        if not isinstance(alpha, str) or stem + alpha not in selected:
            raise CheckError("options", "The alpha channel must be in the selected set")
        alpha = stem + alpha
    return {"preset": preset, "prefix": prefix, "selected": sorted(selected),
            "alpha": alpha, "required_dtype": dtype}


def _measure(np, planes, report):
    width, height = report["resolution"]
    if sorted(planes) != report["channels"]:
        raise CheckError("changed", "Channels changed during reading")
    samples, issues = {}, []
    for name in report["selected"]:
        plane = planes[name].pixels
        dtype = str(plane.dtype)
        if plane.shape != (height, width) or dtype not in DTYPES:
            raise CheckError("plane", "Invalid channel dimensions or type", channel=name)
        if report["required_dtype"] and dtype != report["required_dtype"]:
            issues.append({"code": "dtype", "channel": name, "actual": dtype})
        finite = np.isfinite(plane)
        count = plane.size - int(np.count_nonzero(finite))
        usable = plane[finite] if count else plane
        low = usable.min().item() if usable.size else None
        high = usable.max().item() if usable.size else None
        samples[name] = {"dtype": dtype, "nonfinite": count, "min": low, "max": high}
        if count:
            row, col = divmod(int(finite.argmin()), width)
            x, y = report["origin"]
            issues.append({"code": "nonfinite", "channel": name, "count": count,
                           "first_xy": [x + col, y + row]})
        elif name == report["alpha"]:
            covered = int(np.count_nonzero(plane > 0))
            report["coverage"] = round(covered / plane.size, 6)
            report["opaque"] = round(int(np.count_nonzero(plane >= 0.999)) / plane.size, 6)
            if low < -1e-5 or high > 1.00001:
                issues.append({"code": "alpha_bounds", "channel": name})
            if not covered:
                issues.append({"code": "empty_alpha", "channel": name})
    report.update(samples=samples, issues=issues, ok=not issues,
                  finite=all(s["nonfinite"] == 0 for s in samples.values()))


def check(filename, *, preset=None, channels=None, prefix=None, alpha=None, dtype=None,
          size=None, max_mib=1024):
    """Return a JSON-safe report. Only the explicitly selected planes receive numerical checks."""
    report = {"version": VERSION, "ok": False, "coverage": None, "opaque": None, "finite": None}
    try:
        exr, np = libraries()
        report.update(openexr=exr.__version__, numpy=np.__version__)
        if type(max_mib) is not int or max_mib < 1:
            raise CheckError("options", "Use a positive MiB estimate limit")
        path = Path(filename)
        if path.is_symlink() or not path.is_file():
            raise CheckError("input", "Provide a local regular EXR file")
        # The stream API keeps the same input open and excludes filenames from native diagnostics.
        with path.open("rb") as stream:
            report.update(_header(exr, stream, max_mib))
            if size is not None and (not isinstance(size, (list, tuple)) or len(size) != 2
                                     or any(type(n) is not int or n < 1 for n in size)):
                raise CheckError("options", "Expected a positive width and height")
            if size is not None and list(size) != report["resolution"]:
                raise CheckError("resolution", "Unexpected data-window size", expected=list(size))
            report.update(_select(report["channels"], preset, channels, prefix, alpha, dtype))
            stream.seek(0)
            with exr.File(stream, separate_channels=True) as image:
                if len(image.parts) != 1:
                    raise CheckError("read", "Incomplete pixel data or part count changed")
                _measure(np, image.channels(), report)
    except CheckError as exc:
        report["issues"] = [exc.issue]
    except (OSError, RuntimeError, KeyError, TypeError, ValueError, OverflowError, MemoryError):
        report["issues"] = [{"code": "read", "message": "Cannot decode this EXR with the local bindings"}]
    return report


def inspect(filename, *, prefix=None):
    """Compatibility API for the float32 RGBA, normals and depth check. Raise on failure."""
    report = check(filename, preset="passes", prefix=prefix)
    if not report["ok"]:
        raise ValueError(json.dumps(report["issues"], ensure_ascii=True))
    return {key: report[key] for key in ("openexr", "channels", "resolution", "finite", "coverage", "opaque")}


def parse_size(value):
    if not re.fullmatch(r"[1-9][0-9]*[xX][1-9][0-9]*", value):
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT")
    return tuple(map(int, value.lower().split("x")))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--version", action="version", version=VERSION)
    selection = p.add_mutually_exclusive_group()
    selection.add_argument("--preset", choices=["all", "rgba", "passes"], help="Default checks every channel")
    selection.add_argument("--channel", action="append", help="One relative channel name, repeatable")
    p.add_argument("--prefix", help="Layer prefix without final dot, or . for the root")
    p.add_argument("--alpha", help="Check coverage of this selected channel")
    p.add_argument("--dtype", choices=DTYPES, help="Require this type on selected channels")
    p.add_argument("--size", type=parse_size, help="Expected data window WIDTHxHEIGHT")
    p.add_argument("--max-mib", type=int, default=1024, help="Estimated pixel-array limit in MiB")
    p.add_argument("--json", action="store_true", help="Compact JSON instead of indented JSON")
    args = p.parse_args()
    # Some binding errors print warnings to Python stdout. Keep the CLI JSON parseable.
    with redirect_stdout(io.StringIO()) as diagnostics:
        result = check(args.file, preset=args.preset, channels=args.channel, prefix=args.prefix,
                       alpha=args.alpha, dtype=args.dtype, size=args.size, max_mib=args.max_mib)
    if diagnostics.tell() and result["ok"]:
        result["ok"] = False
        result["issues"].append({"code": "binding_warning", "message": "Unexpected EXR reader diagnostic"})
    print(json.dumps(result, sort_keys=True, allow_nan=False, indent=None if args.json else 2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
