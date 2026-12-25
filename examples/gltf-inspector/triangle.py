"""Create a quantized triangle, expand it, and clean up all generated files."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

TOOL = Path(__file__).resolve().parents[2] / "tools/gltf-inspector"
sys.path.insert(0, str(TOOL))
from inspector import prepare, validate


def triangle(*, quantized=True):
    coords = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
    if quantized:
        binary = b"".join(struct.pack("<4h", x*32767, y*32767, z*32767, 0) for x, y, z in coords)
    else:
        binary = b"".join(struct.pack("<3f", *v) for v in coords)
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(binary), "target": 34962}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
    }
    if quantized:
        doc["extensionsUsed"] = ["KHR_mesh_quantization"]
        doc["extensionsRequired"] = ["KHR_mesh_quantization"]
        doc["bufferViews"][0]["byteStride"] = 8
        doc["accessors"][0].update(componentType=5122, normalized=True, max=[32767, 32767, 0])
    return doc, binary


def glb(doc, binary):
    data = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    data += b" " * (-len(data) % 4)
    binary += bytes(-len(binary) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(data) + len(binary), len(data), b"JSON")
            + data + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def main():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        original = glb(*triangle())
        asset = root / "triangle.glb"
        asset.write_bytes(original)
        before = validate(root, asset.name)
        if before["errors"]:
            raise ValueError(before["issues"])
        target = prepare(root, asset.name, "expanded")
        after = validate(root, target)
        if not after["ok"] or after["extensions"] or asset.read_bytes() != original:
            raise ValueError("The model checks failed")
        print(json.dumps({
            "ok": True, "validator": after["validator"], "before": before["extensions"],
            "after": after["extensions"], "counts": after["counts"],
            "source_sha256": hashlib.sha256(original).hexdigest(),
            "output_sha256": after["source_sha256"],
        }, indent=2))


if __name__ == "__main__":
    main()
