# Video QC

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [Media Packager](../media-packager/README.md) · [Offline example](../../examples/media/demo.py) · [Measured results](../../benchmarks/media.json)

Check a local video's tracks, timestamps and decoded frame count. Supply a reference to compare compressed video packets after remuxing.

## Run

Run from the repository root with Python 3.9+ and FFprobe on PATH. Decoding and the demo also use FFmpeg. No pip packages. The reference test used macOS arm64 and FFmpeg 9.1.

```sh
python3 -B examples/media/demo.py
python3 -B examples/media/test_media.py -v
```

The 2-second example decoded 48 frames and preserved all 48 video packets and their timing. A different image with identical timing failed the payload check. Replace these names with local files. The first call only probes metadata. Add checks when you need evidence.

```sh
python3 -B tools/video-qc/video_qc.py release.mp4 --json
python3 -B tools/video-qc/video_qc.py release.mp4 --timestamps --decode --json
python3 -B tools/video-qc/video_qc.py release.mp4 --compare picture.mp4 --decode --json
```

| Option | Check |
| --- | --- |
| Default | Read stream metadata, languages, default flags and declared frame counts when available. |
| `--video N` | Video ordinal in both files, starting at 0. Default 0. Cover art is rejected. |
| `--timestamps` | Check consecutive display intervals after sorting by PTS. Require increasing DTS in file order. B-frame reordering is allowed. |
| `--compare ORIGINAL` | Include timing checks for both files. Compare counts, ordered payloads, rational timestamps, codec, dimensions and extradata. |
| `--decode` | Decode the selected video and all audio with FFmpeg. Compare the frame count with the declaration if available. |
| `--json` | Compact JSON. A check set to `null` was skipped. |
| `--version` | Print the version and exit. |

## Python API

Add `tools/video-qc` to your module path. Inspect `ok` in the returned dictionary. Input and process errors raise exceptions. The CLI exits with 0 when every requested check passes, 1 on failure and 2 on argument syntax errors.

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/video-qc").resolve()))
import video_qc

report = video_qc.inspect("release.mp4", video=0, timestamps=True,
                          full_decode=True, reference="picture.mp4")
print(report["ok"], report["comparison"])
```

## Interpretation

- A probe success covers metadata only. Packet count and decoded frame count are separate. The payload digest is SHA-256 over the ordered binary SHA-256 digests of individual video packets. Timing uses each packet's PTS, DTS and duration as exact rational seconds. The comparison excludes audio, subtitles, container metadata, track side data and decoded pixels.
- Use trusted local MOV/MP4 or Matroska/WebM files. Strict timing needs complete PTS, DTS and positive durations. Missing fields, intentional timeline edits or coarse container clocks may fail. Scanning uses temporary metadata storage and memory proportional to packet count. Header probes time out after 60 seconds and other commands after 4 hours each.
- Input files must be nonempty and cannot be symlinks. `--decode` applies to the inspected file. Review visual defects, repeated imagery, loudness, dialogue sync and player behavior separately.
