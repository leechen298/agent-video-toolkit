"""Repeat the street-lamp benchmark with a local, catalogue-matched GLB. No network."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[2]
INSPECTOR = REPO / "tools/gltf-inspector/inspector.py"


def invoke(root, *args, expected=0):
    command = [sys.executable, "-B", INSPECTOR, *args, "--root", root, "--json"]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=380)
    report = json.loads(result.stdout)
    if result.returncode != expected or report.get("ok") != (expected == 0):
        raise ValueError(f"Unexpected {args[0]} result: {report}")
    return report


def verify(source):
    code = "tevy-street-lamp"
    records = json.loads((REPO / "catalog/tevy.json").read_text(encoding="utf-8"))
    reference = next(row for row in records if row["id"] == code)["download"]
    if source.is_symlink() or not source.is_file() or source.stat().st_size != reference["bytes"]:
        raise ValueError("Expected the original street-lamp GLB matching the catalogue size")
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
        raise ValueError("Source does not match the catalogue SHA-256")

    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        model = root / "sample.glb"
        model.write_bytes(raw)
        original = invoke(root, "validate", model.name, expected=1)
        if (original["errors"] or set(original["unsupported"]) !=
                {"KHR_texture_basisu", "EXT_meshopt_compression"}):
            raise ValueError(f"Source validation differs from the benchmark: {original}")
        args = ("prepare", model.name, "--out", "expanded")
        report = invoke(root, *args)
        final = invoke(root, "validate", "expanded/model.glb")
        folder = root / "expanded"
        saved = {p.name: p.read_bytes() for p in folder.iterdir()}
        refused = invoke(root, *args, expected=1)
        if ("already exists" not in refused["issues"][0]["message"]
                or saved != {p.name: p.read_bytes() for p in folder.iterdir()}
                or model.read_bytes() != raw or source.read_bytes() != raw):
            raise ValueError("Overwrite protection failed")
        if (original != report["before"] or final != report["after"] or final["extensions"]
                or final["counts"] != original["counts"] or len(report["conversion"]["textures"]) != 3
                or report["conversion"]["unpacked_accessors"] != 6):
            raise ValueError("Conversion or verification differs from the benchmark")

        return {
            "ok": True, "asset": code, "python": platform.python_version(),
            "node": subprocess.check_output(["node", "--version"], text=True).strip(),
            "platform": [platform.system(), platform.machine()], "validator": final["validator"],
            "input_sha256": reference["sha256"], "output_sha256": final["source_sha256"],
            "bytes": [original["bytes"], final["bytes"]],
            "errors": [original["errors"], final["errors"]],
            "warnings": [original["warnings"], final["warnings"]],
            "unsupported": [original["unsupported"], final["unsupported"]],
            "counts": final["counts"], "conversion": report["conversion"],
            "remaining_issues": final["issues"], "overwrite_refused": True,
            "prepare_seconds": report["seconds"],
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local v1-lod0 street lamp from tevy")
    try:
        print(json.dumps(verify(parser.parse_args().source), indent=2))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        reason = exc.strerror if isinstance(exc, OSError) else str(exc)
        sys.exit(json.dumps({"ok": False, "reason": reason}))
