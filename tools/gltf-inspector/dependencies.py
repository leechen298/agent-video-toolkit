"""Inspect glTF file references before passing an allowlist to the local reader."""
from __future__ import annotations

import json
from pathlib import Path
import struct
from urllib.parse import unquote


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key in model")
    return result


def document(source: Path) -> dict:
    """Read only the JSON chunk of a GLB, or the JSON in a glTF sidecar."""
    if source.suffix.lower() == ".glb":
        with source.open("rb") as stream:
            header = stream.read(20)
            if len(header) != 20:
                raise ValueError("Incomplete GLB header")
            magic, version, size, length, kind = struct.unpack("<4sIII4s", header)
            if ((magic, version, kind) != (b"glTF", 2, b"JSON")
                    or size != source.stat().st_size or length > size - 20 or length % 4):
                raise ValueError("Incorrect GLB v2 header or JSON length")
            raw = stream.read(length).decode("utf-8")
    else:
        raw = source.read_text(encoding="utf-8-sig")
    doc = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(doc, dict) or not isinstance(doc.get("asset"), dict) or doc["asset"].get("version") != "2.0":
        raise ValueError("Expected glTF asset version 2.0")
    return doc


def check_gltf(source: Path, report: dict, *, embedded_only=False) -> dict:
    """Restrict external buffers and images to regular files under the model's folder."""
    doc = document(source)
    report["dependencies"] = dependencies = []
    report["missing"] = missing = []
    for name in ("buffers", "images"):
        items = doc.get(name, [])
        if not isinstance(items, list):
            raise ValueError(f"Expected {name} to be an array")
        for item in items:
            if not isinstance(item, dict):
                raise ValueError(f"Expected objects in {name}")
            if "uri" not in item:
                continue
            if embedded_only:
                raise ValueError("Preparation accepts only GLB chunks without URI references")
            uri = item["uri"]
            if not isinstance(uri, str):
                raise ValueError("Invalid buffer or image URI")
            if uri.startswith("data:"):
                continue
            path = unquote(uri, errors="strict")
            if (not path or path.startswith("/") or ".." in path.split("/")
                    or any(c in path for c in ("\\", ":", "#", "?", "%"))
                    or any(ord(c) < 32 for c in path)):
                raise ValueError("Rejected absolute, remote, ambiguous or escaping glTF reference")
            dependency = source.parent / path
            if dependency.resolve() != dependency:
                raise ValueError("Rejected symlink in glTF dependency path")
            dependencies.append({"type": name, "path": path})
            if not dependency.is_file() or not dependency.stat().st_size:
                missing.append(path)
    if missing:
        raise ValueError("Missing or empty buffer or image: " + ", ".join(missing[:4]))
    return doc
