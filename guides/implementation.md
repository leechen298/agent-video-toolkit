# v1 acceptance checks

English · [简体中文](implementation.zh-CN.md) · [日本語](implementation.ja.md) · [Portable adapters](adapters.md)

Use these checks with the [public data contract](architecture.md) and [contribution checklist](../CONTRIBUTING.md).

## Canonical data and privacy

Maintain six public collections in the source tree. A resource and an observation have different IDs. Reference a technique or an inspection from a report only when it was actually used. Public links, upstream requirements and license notes belong with the resource. Keep local file locations, project-specific settings and approvals with the consumer. The library reads no consumer directory. During import, review each public field manually and relate public IDs to legacy names only on the consumer side. Keep originals outside this repository.

| Entry point | Expected result |
|---|---|
| [`./avt search`, `show`, `related`, `doctor`, `check`, `export`](cli.md) | Local, scriptable discovery and source checks. No downloads during queries. |
| `web/` | Standalone React, TypeScript and Ant Design project with pinned packages and its own tests. |
| `docs/index.html` | Prebuilt static search with relative assets and hash links. File URLs and project subpaths both work. |
| A local consumer | Lookup by stable ID, optional digest-checked imports. Disconnecting the catalog preserves the local inventory. |
| [`production-guide/`](../production-guide/README.md) | Actionable guidance on planning, acquiring assets, dependency tracking, creative review, release and recovery. |

## Portable adapters

Promote tools when they can be explained, run and checked independently. Expose explicit paths and deterministic JSON output. Use argv arrays for child processes. No automatic installation of weights or executables. Never overwrite a source or a prior completed output. Keep commands in catalog records as inert examples. Each adapter has bounded tests, an example and a candid record of what the test covered.

- [glTF inspection](../tools/gltf-inspector/README.md) validates a local file and its dependencies. A separate conversion path can make a compatible copy while preserving material properties. Report unsupported features and never silently discard a material.
- [Media inspection](../tools/video-qc/README.md) reads stream metadata by default. For a selected video stream, `--timestamps` scans packet timing and `--decode` decodes the video and all audio tracks. [Packaging](../tools/media-packager/README.md) maps a single common picture track, explicitly chosen audio tracks and optional subtitles to a new file. A deterministic, short synthetic fixture allows offline reproduction.
- [Asset tracking](../tools/asset-ledger/README.md) can use a small project-local manifest. Validate identifiers, source provenance, file checksums, rights review, dependencies, missing files and cycles. List duplicates and consumers before anyone removes a file. This tool does not delete files.
- [Multi-pass image tests](../tools/exr-check/README.md) can check resolution, channels, numerical values and alpha coverage. Use portable fixtures and refuse ambiguous layer selection.

## Production workflow

For each new task, state the intended effect, search the library and check original sources before planning. Compare alternatives using the same input, scene scale, timing and camera. Record measured cost, result, known limitations and the next smallest discriminating test. Only a scoped production review can approve an actual shot. Publish reusable evidence separately from that private decision.

## Release review

Run `python3 -B scripts/check_languages.py --json` from the repository root. Review each change against the English source in both Simplified Chinese and Japanese. Check units, commands, permissions and negative findings. After reviewing **all** pending changes, run `python3 -B scripts/check_languages.py --record-reviewed`, inspect the diff for `schemas/languages.lock.json` and repeat the read-only check. The [language review](languages.md) records the reviewer's decision. The site build checks the file without updating it and stops if the review is out of date.

Check CLI and adapter tests, the compiled website, mobile navigation, direct links, English, Simplified Chinese and Japanese search, failures, empty states and local consumer compatibility. Review file sizes and third-party notices. A build or a link template does not publish the website. Publishing requires a separate explicit decision.
