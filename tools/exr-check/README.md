# EXR Check

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [Example](../../examples/exr-check/demo.py) · [Test report](../../benchmarks/exr-check.json)

Inspect flat EXR channels before compositing. Read-only. Use an isolated Python environment with OpenEXR and NumPy. Tested on macOS arm64 with Python 3.12.13, OpenEXR 3.5.5 and NumPy 2.5.5. The reader uses the OpenEXR Python stream API.

## Try it

If needed, install the tested packages in your own virtual environment. Run from the repository root. The example and tests generate temporary files without a renderer.

```sh
python3 -m pip install OpenEXR==3.5.5 numpy==2.5.5
python3 -B examples/exr-check/demo.py
python3 -B examples/exr-check/test_exr.py -v
```

In the 6×4 example the Left layer passed. A full scan found infinity in Right.Depth.Z at (3, 1). The preset without a layer was ambiguous and did not pass.

## Check a local file

Start with all planes to see actual names. Replace the sample path, prefix and dimensions to match your delivery. A filtered run only tests its selection.

```sh
python3 -B tools/exr-check/exr_check.py frame.exr --json
python3 -B tools/exr-check/exr_check.py frame.exr --preset passes --prefix Left --size 1920x1080 --json
python3 -B tools/exr-check/exr_check.py frame.exr --prefix Left --channel Depth.Z --channel Combined.A --alpha Combined.A --json
```

| Option | Check |
| --- | --- |
| `--preset all` | Default. Check each channel for NaN and positive or negative infinity. |
| `--preset rgba` | Require R, G, B and A. Check alpha coverage. |
| `--preset passes` | Require float32 Combined.R/G/B/A, Normal.X/Y/Z and Depth.Z. Check Combined.A. |
| `--prefix NAME` | Omit the trailing dot. Select a layer explicitly for ambiguous rgba or passes sets. Use `.` for an unprefixed set. |
| `--channel NAME` | Repeat to select exact names relative to the prefix. Omit presets when using this option. |
| `--alpha NAME` | Test a selected channel as alpha in all or custom mode. |
| `--size WxH`, `--dtype TYPE` | Require a data-window size or type for selected planes. Types are float16, float32 and uint32. |
| `--max-mib N` | Limit the estimated channel arrays before decoding, default 1024 MiB. |
| `--json` | Compact JSON on stdout. Omit for indented JSON. |
| `--version` | Print the version and exit. |

## API and interpretation

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/exr-check").resolve()))
from exr_check import check, inspect

report = check("frame.exr", preset="passes", prefix="Left")
print(report["ok"], report["issues"])
```

- `check` returns a dictionary. `inspect(filename, *, prefix=None)` runs the strict eight-channel preset and returns a compact summary or raises `ValueError`. The CLI exits with 0 on success, 1 on a failed or unavailable check and 2 on argument syntax errors.
- `finite` applies only to selected planes. A null value means the check did not complete. Minima and maxima use finite samples. `first_xy` includes the data window offset. HDR colours may exceed 1. Infinite depth sentinels count as failures when depth is selected.
- Alpha must have positive coverage and remain within [0, 1] with tolerance 0.00001. Coverage counts alpha above zero and opaque counts alpha at least 0.999. Both fractions use all pixels in the data window. No alpha assumption is made in the default mode.
- Use trusted local, single-part, full-resolution scanline or single-level tiled files. Deep samples, multiple parts, subsampling and multi-level tiles are outside scope. The binding loads all planes even for a subset. The estimate uses four bytes per pixel per channel and excludes working memory. Native decode errors may also print to stderr. Results cannot establish visual quality.
