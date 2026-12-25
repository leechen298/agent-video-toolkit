# glTF Inspector · 1.0.0

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Offline example](../../examples/gltf-inspector/triangle.py) · [Measured results](../../benchmarks/gltf-inspector.json)

Check local glTF 2.0 assets before importing them. If the importer cannot read Meshopt geometry, quantized vertices or BasisU textures, prepare a separate unpacked GLB. Keep the original for future imports.

## Install and try it

Run these commands from the repository root. Use Python 3.9+ and a recent Node.js with ESM, WebAssembly and synchronous `import.meta.resolve` on PATH. The measured environment used Python 3.14.7, Node.js 26.0.0 and npm 11.12.1 on arm64 macOS. Other versions and platforms remain unverified.

```sh
npm ci --prefix tools/gltf-inspector --ignore-scripts --no-fund --no-audit
python3 -B examples/gltf-inspector/triangle.py
python3 -B tools/gltf-inspector/test_inspector.py -v
```

The install retrieves the versions in [package-lock.json](package-lock.json) and replaces this tool's local node_modules. No pip packages, renderer or network access are needed for the example or tests. They generate files inside temporary directories and remove them on exit. The example prints JSON with `ok` set to true and an empty `after` list. Tests also check decoded coordinates, external buffers, invalid paths, missing dependencies, unsupported materials and overwrite protection.

## Inspect an asset

Replace `assets` with a local working folder and use model names relative to that folder.

```sh
python3 -B tools/gltf-inspector/inspector.py validate scene.gltf --root assets --json
python3 -B tools/gltf-inspector/inspector.py validate model.glb --root assets --json
python3 -B tools/gltf-inspector/inspector.py prepare model.glb --root assets --out expanded --json
python3 -B tools/gltf-inspector/inspector.py validate expanded/model.glb --root assets --json
```

| Argument | Meaning |
| --- | --- |
| `validate SOURCE` | Read a GLB or glTF without creating files. Check structure, declared extensions and local resources. |
| `prepare SOURCE` | Expand an eligible compressed GLB, check the result and return a conversion report. |
| `--root DIR` | Working directory, default current directory. Both paths resolve under this root. Absolute paths must stay inside it. |
| `--out DIR` | Required by prepare. Select a fresh directory. Existing files and directories are refused. |
| `--json` | Print one JSON object. Omit for a human-readable summary. |

Exit 0 means `ok` is true. Exit 1 signals invalid input, unsupported extensions, incomplete checks or a tool error. Exit 2 signals malformed CLI arguments and prints usage to stderr. A validator with zero errors can still lack coverage for an extension. Inspect `unsupported`, `truncated` and `warnings`. Counts cover the validator run and `issues` lists up to 12 samples, prioritizing errors. Validator collection stops at 400 issues. A truncated run cannot pass.

A successful preparation creates `model.glb` and `prepare.json` inside the new folder. The report includes input and output SHA-256, `before` and `after` checks, converted accessors and textures, material extension names and elapsed seconds. A late failure can leave a folder and a failed report. Inspect it and choose a different empty destination name before retrying. Use a copy only when the command succeeds and the report says `ok`.

## Python API

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/gltf-inspector").resolve()))
from inspector import validate, prepare

root = Path("assets")
result = validate(root, Path("model.glb"))
print(result["ok"], result["unsupported"], result["issues"])
# Only for an eligible compressed asset, with a fresh destination.
copy = prepare(root, Path("model.glb"), Path("expanded-python"))
print(copy, validate(root, copy)["ok"])
```

`validate` returns a dictionary including failures. `prepare` returns the checked path or raises an exception. The adjacent Node workers are internal interfaces for trusted callers. They accept one JSON object on stdin and emit the result on the final stdout line. Validation takes a canonical absolute source, decoded approved relative dependency names and extension names in `{source, dependencies, extensions}`. Conversion takes absolute paths in `{source, target}`. The Python entry point handles preflight, postflight, timeout and output checks.

## Limits and safe use

- Use trusted, stable work directories. The checks reject path traversal and symlinks beneath the selected root. Local buffer and image references must stay under the model's own folder. Validation accepts embedded data URIs. Preparation accepts only GLB chunks without URI references. The tool is intended for local input and provides no process sandbox. Large models can use substantial RAM. Each Node worker has a 120-second timeout.
- Preparation requires at least one of `EXT_meshopt_compression`, `KHR_mesh_quantization` and `KHR_texture_basisu`. It rejects unlisted extensions and plain files. Draco is outside scope. A validator coverage gap for a supported compression extension can be resolved by expanding it. Validator errors block conversion.
- Converted attributes include integer POSITION, NORMAL, TANGENT and TEXCOORD sets. Normals and tangents on base primitives are normalized. Node transforms remain in the scene. KTX2 conversion supports a single 2D image up to 16,777,216 pixels and decodes its highest-resolution mip to RGBA PNG. Plan for a larger copy.
- The tool compares counts of meshes, nodes, materials, textures, animations and skins. It checks names and scalar or colour extension values for clearcoat, specular, emissive strength and transmission. Extension texture maps and unrecognized extension fields are refused. These tests cannot establish visual equivalence or an importer's handling of normals, colour, animation, dimensions or scale. Inspect those in your target application.
- Reports can contain asset names and diagnostics. Review them before sharing. The repository license covers the tool. Review each dependency and asset license separately.

## Repeat the optional real-model test

Use `python3 -B avt show tevy-street-lamp --json` to review the source and pinned download metadata. Supply your own matching v1-lod0 GLB. The script reads the local file, verifies size and digest and runs on a temporary copy. The file stays with you. No file is downloaded by the script.

```sh
python3 -B examples/gltf-inspector/verify_lamp.py street-lamp.glb
```

The initial check should find two unsupported extensions. The expanded copy passed with two tangent-space warnings in the measured environment. The repeat write must fail without changing any file. The benchmark covers file compatibility only.

## Release history

**1.0.0 · 2026-12-25** — Initial CLI and Python API, local dependency checks, optional GLB compatibility copies, offline tests and a reproducible catalogue benchmark.
