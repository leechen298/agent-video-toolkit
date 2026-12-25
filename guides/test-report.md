# Local reproduction reports

English · [简体中文](test-report.zh-CN.md) · [日本語](test-report.ja.md) · [Production guide](../production-guide/README.md) · [Command line](cli.md)

Run from the root of a trusted checkout with Python 3.10 or newer. The two default checks use the standard library. The ledger check also requires a POSIX host with directory file descriptors and `O_NOFOLLOW`. No media, account or network connection is needed. Each example runs in its own temporary directory. The runner prints the report to standard output.

~~~sh
python3 -B scripts/test_report.py
python3 -B scripts/test_report.py --json
python3 -B scripts/test_report.py --all --json
~~~

## What runs

| Example | Requirements | Observations for a pass |
| --- | --- | --- |
| [cut-clock](../examples/production/check_cut.py) | Python | The [card pass](../examples/production/cut.json) spans 144 frames and 288,000 audio samples. Contact falls on frame 84 and sample 168,000, both counted from zero. |
| [asset-ledger](../examples/asset-ledger/demo.py) | Python on POSIX | 6 records reference 3 files. The audit reads 28 bytes, finds 21 unique content bytes and 1 duplicate group. The palette has 2 direct and 2 indirect consumers. |
| [gltf-inspector](../examples/gltf-inspector/triangle.py) | `--all` · Node.js and the [locked packages](../tools/gltf-inspector/README.md) | The generated triangle retains 1 mesh and 1 node. After dequantization the required extension count falls from 1 (`KHR_mesh_quantization`) to 0. |
| [media-packager](../examples/media/demo.py) | `--all` · [FFmpeg and FFprobe](../tools/media-packager/README.md) on PATH | The copy retains 48 video packets and decodes 48 frames, with 2 audio and 2 subtitle tracks. The example compares timing and packet data, then verifies refusal to overwrite existing output. |
| [exr-check](../examples/exr-check/demo.py) | `--all` · [OpenEXR and NumPy](../tools/exr-check/README.md) in the selected interpreter | The 6×4 base image has 0.666667 coverage and a 0.333333 opaque fraction. In the multilayer file, the 8 selected channels pass. Scanning all 16 finds 1 deliberately non-finite depth value at `[3, 1]`. |

### Additional series rehearsal

For an episodic production, run the [series rehearsal](../templates/series-project/FORMAT.md) separately with Python 3.11+. The five checks in the v1 report stay comparable. Inspect `finished_rebuilt`, both `identical` values and `shared.archive_only` in the exercise’s JSON.

~~~sh
python3 -B templates/series_demo.py --json
~~~

The runner calls fixed programs with literal arguments. It never runs commands from the catalog or installs dependencies. Child Python interpreters run in isolated mode and ignore user site packages and `PYTHONPATH`. Use an existing virtual environment for optional Python packages. External programs must be trusted and reachable through absolute `PATH` entries.

## How to read a result

- **passed** means the example exited successfully and its measurements matched this test case.
- **skipped** gives the reason an optional dependency is unavailable. A skipped check provides no evidence of a pass. The EXR message can also mean the binding failed to load or lacks the `File` interface.
- **failed** indicates a failed child process, a timeout, an environment error or an unexpected result. The time limits are 8 seconds per binary version check and 90 seconds per example. For more detail, run the linked example separately on your machine.

Exit code 1 indicates at least one failure. Invalid arguments return 2. An exit code of 0 allows optional checks to be skipped. To require full coverage, also check for `scope` equal to `all`, 5 passes and zero skips.

~~~python
import json
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-B", "scripts/test_report.py", "--all", "--json"],
    capture_output=True, text=True,
)
report = json.loads(result.stdout)
complete = (result.returncode == 0 and report["scope"] == "all" and
            report["summary"] == {"passed": 5, "failed": 0, "skipped": 0})
print(complete)
~~~

## Limits and sharing

The [v1 JSON Schema](../schemas/test-report.schema.json) uses Draft 2020-12. Each report includes the UTC date (`date_utc`), OS family, architecture and Python version (`environment`), and one row per requested example (`results`). Each row’s `duration_ms` includes setup and dependency probes. Unrecognized version strings become `unknown`. A single run’s timing depends on system load.

The report excludes host names, paths, accounts, raw logs and tracebacks. Review even aggregate details before sharing. These synthetic checks cannot assess a project's visual quality, data or delivery approval. The command leaves the catalog unchanged. See the [production guide](../production-guide/README.md) to prepare a separate benchmark after review.

~~~sh
python3 -B -m unittest discover -s tests -p test_reproduction_report.py -v
~~~
