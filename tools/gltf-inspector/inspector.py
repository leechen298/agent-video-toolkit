#!/usr/bin/env python3
"""Offline glTF 2.0 checks and optional compatibility copies of embedded GLB files."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from dependencies import check_gltf, document

TOOLS = Path(__file__).resolve().parent
COMPRESSED = {"EXT_meshopt_compression", "KHR_mesh_quantization", "KHR_texture_basisu"}
MATERIALS = {
    "KHR_materials_clearcoat": {"clearcoatFactor": 0, "clearcoatRoughnessFactor": 0},
    "KHR_materials_specular": {"specularFactor": 1, "specularColorFactor": [1, 1, 1]},
    "KHR_materials_emissive_strength": {"emissiveStrength": 1},
    "KHR_materials_transmission": {"transmissionFactor": 0},
}
ERRORS = (RuntimeError, OSError, ValueError, TypeError, AttributeError, RecursionError)


def _matprops(doc):
    # Keep scalar and colour extension values. Reject untested extension texture maps.
    rows = []
    for mat in doc.get("materials", []):
        props = {}
        for ext, settings in mat.get("extensions", {}).items():
            if (ext not in MATERIALS or not isinstance(settings, dict)
                    or not settings.keys() <= MATERIALS[ext].keys()):
                raise ValueError("Unsupported material extension field or map: " + ext)
            props[ext] = {**MATERIALS[ext], **settings}
        rows.append([mat.get("name"), props])
    return rows


def _under(root, name):
    # Accept a system alias for the chosen root, never an alias inside that root.
    original = Path(root).absolute()
    base = original.resolve(strict=True)
    if not base.is_dir():
        raise ValueError("Select a directory as the working root")
    path = Path(name)
    if path.is_absolute():
        if path.is_relative_to(original):
            path = path.relative_to(original)
        elif path.is_relative_to(base):
            path = path.relative_to(base)
        else:
            raise ValueError("Path outside the selected root")
    if not path.parts or ".." in path.parts or path.anchor:
        raise ValueError("Expected a path beneath the selected root")
    target = base / path
    if target.resolve(strict=False) != target:
        raise ValueError("Rejected symlink in model or output path")
    return target


def _source(root, name):
    path = _under(root, name)
    if not path.is_file() or path.suffix.lower() not in (".glb", ".gltf"):
        raise ValueError("Expected a local .gltf or .glb file")
    return path


def _digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def _node(name, **kwargs):
    try:
        p = subprocess.run(
            ["node", TOOLS / name], input=json.dumps(kwargs), encoding="utf-8",
            capture_output=True, env={"PATH": os.environ.get("PATH", "")}, timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"{name} needs Node on PATH and must finish in 120 s") from exc
    if p.returncode:
        if "ERR_MODULE_NOT_FOUND" in p.stderr or "MODULE_NOT_FOUND" in p.stderr:
            raise RuntimeError("Install the locked dependencies in the glTF inspector folder")
        message = next((s for s in p.stderr.splitlines() if s.startswith(("Error:", "TypeError:", "RangeError:"))),
                       "Node worker failed")
        raise RuntimeError(f"{name} exited {p.returncode}. {message[:220]}")
    try:
        return json.loads(p.stdout.splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"{name} returned invalid JSON") from exc


def _metadata(doc):
    return {k: len(doc.get(k, [])) for k in ("meshes", "nodes", "materials", "textures", "animations", "skins")}


def _inspect(root, source, *, embedded_only=False):
    checks = {}
    doc = check_gltf(source, checks, embedded_only=embedded_only)
    for key in ("extensionsUsed", "extensionsRequired"):
        values = doc.get(key, [])
        if not isinstance(values, list) or not all(isinstance(x, str) for x in values):
            raise ValueError(f"Expected extension names in {key}")
    extensions = sorted(set(doc.get("extensionsUsed", [])) | set(doc.get("extensionsRequired", [])))
    original_hash = _digest(source)
    result = _node(
        "validate.mjs", source=str(source), extensions=extensions,
        dependencies=[item["path"] for item in checks["dependencies"]],
    )
    result.update(
        source=source.relative_to(Path(root).resolve()).as_posix(), bytes=source.stat().st_size,
        source_sha256=original_hash, extensions=extensions, dependencies=checks["dependencies"],
        counts=_metadata(doc),
    )
    return doc, result


def _failure(exc):
    if isinstance(exc, OSError):
        message = exc.strerror or type(exc).__name__
    else:
        message = str(exc)
    return {
        "ok": False, "validator": None, "errors": 1, "warnings": 0,
        "unsupported": [], "truncated": False,
        "issues": [{"code": "TOOL" if isinstance(exc, RuntimeError) else "INPUT",
                    "message": message[:300], "severity": 0}],
    }


def validate(root: Path, source: Path) -> dict:
    """Always inspect ok. Unsupported extensions can produce zero reported errors."""
    try:
        return _inspect(root, _source(root, source))[1]
    except ERRORS as exc:
        return _failure(exc)


def prepare(root: Path, source: Path, output: Path) -> Path:
    """Expand a compressed, embedded GLB under a new directory and return the checked path."""
    start = monotonic()
    source = _source(root, source)
    if source.suffix.lower() != ".glb":
        raise ValueError("Preparation requires a GLB file")
    folder = _under(root, output)
    if folder.exists() or folder.is_symlink():
        raise ValueError("Output already exists. Choose a new directory")
    doc, before = _inspect(root, source, embedded_only=True)
    extensions = set(before["extensions"])
    if not extensions & COMPRESSED or not extensions <= COMPRESSED | MATERIALS.keys():
        raise ValueError("Expected Meshopt, quantization or BasisU and only supported material extensions")
    if before["errors"] or before.get("truncated") or not set(before["unsupported"]) <= COMPRESSED:
        codes = ", ".join(i["code"] for i in before["issues"][:3])
        raise ValueError("Cannot adapt this input. Inspect its validation report. " + codes)
    original_materials = _matprops(doc)
    folder.mkdir(parents=True, exist_ok=False)
    target = folder / "model.glb"
    report = {
        "ok": False, "source": before["source"], "source_sha256": before["source_sha256"],
        "extensions": sorted(extensions), "before": before,
    }
    try:
        with TemporaryDirectory(dir=folder) as staging:
            candidate = Path(staging) / "model.glb"
            report["conversion"] = _node("prepare.mjs", source=str(source), target=str(candidate))
            after = report["after"] = validate(root, candidate)
            if not after["ok"]:
                raise ValueError("Post-conversion validation failed")
            adapted = document(candidate)
            retained = set(after["extensions"])
            report["preserved_materials"] = sorted(retained)
            if retained != extensions - COMPRESSED or original_materials != _matprops(adapted):
                raise ValueError("Material extension or value changed")
            if _metadata(doc) != _metadata(adapted):
                raise ValueError("Scene element counts changed")
            if _digest(source) != before["source_sha256"]:
                raise ValueError("Input changed during preparation")
            with candidate.open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            after["source"] = target.relative_to(Path(root).resolve()).as_posix()
            if _digest(target) != after["source_sha256"]:
                raise ValueError("Output failed the copy check")
            report.update(ok=True, output_sha256=after["source_sha256"])
        return target
    except Exception as exc:
        report["error"] = _failure(exc)["issues"][0]["message"]
        raise
    finally:
        report["seconds"] = round(monotonic() - start, 3)
        with (folder / "prepare.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("validate", "prepare"):
        p = actions.add_parser(action)
        p.add_argument("source", type=Path, help="Model path under the working root")
        p.add_argument("--root", type=Path, default=Path.cwd(), help="Working root, default cwd")
        if action == "prepare":
            p.add_argument("--out", required=True, type=Path, help="New directory under the working root")
        p.add_argument("--json", action="store_true", help="Print one JSON object")
    args = parser.parse_args()
    try:
        if args.action == "validate":
            result = validate(args.root, args.source)
        else:
            target = prepare(args.root, args.source, args.out)
            result = json.loads(target.with_name("prepare.json").read_text(encoding="utf-8"))
    except ERRORS as exc:
        result = _failure(exc)
    if args.json:
        print(json.dumps(result, ensure_ascii=True))
    else:
        summary = result.get("after", result)
        print("OK" if result["ok"] else "CHECK", summary.get("source", args.source.name))
        print(f"{summary['errors']} errors, {summary['warnings']} warnings")
        if summary["unsupported"]:
            print("Unsupported:", ", ".join(summary["unsupported"]))
        for issue in summary["issues"]:
            print(issue["code"], issue["message"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
