# Media Packager

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [Video QC](../video-qc/README.md) · [Example](../../examples/media/demo.py) · [Measured results](../../benchmarks/media.json)

Copy a single MOV/MP4 picture stream, encode selected mixes as AAC and embed optional switchable subtitles. The original audio, subtitles and chapters are omitted. Keep the masters. Use a clean picture when translations must be switchable.

## Run from repository root

Use Python 3.9+, the adjacent video-qc folder and recent FFmpeg and FFprobe on PATH. No pip packages. The offline demo and tests generate temporary clips with the native MPEG-4 encoder, lavfi and two test tones. The tested FFmpeg 9.1 build has AAC, SRT and mov_text encoders. Review your local build's codec support and terms.

```sh
python3 -B examples/media/demo.py
python3 -B examples/media/test_media.py -v
```

Replace the paths below to plan your own file. Append `--execute` to the first command only after review. Then verify the new file with the second command.

```sh
python3 -B tools/media-packager/media_packager.py picture.mp4 --audio zho=zh.wav --audio eng=en.wav --default-audio eng --subtitle zho=zh.srt --out release.mp4 --json
python3 -B tools/video-qc/video_qc.py release.mp4 --compare picture.mp4 --decode --json
```

| Option | Meaning |
| --- | --- |
| `SOURCE` | A single video in MOV or MP4. |
| `--audio LANG=FILE` | Repeat for each mix, at least one. One mono or stereo track per file. |
| `--subtitle LANG=FILE` | Optional plain UTF-8 SRT, up to 8 MiB per file. |
| `--default-audio LANG`, `--default-subtitle LANG` | First entry of each type by default. |
| `--out NEW.mp4` | New filename in an existing directory supporting hard links. |
| `--execute` | Write and check a temporary copy, then create the result without replacing existing files. |
| `--json` | Compact JSON. Check `mode`, `written` and `qc`. |
| `--version` | Print the version and exit. |

## Python API

Add `tools/media-packager` to the module path. Pass language and file pairs. The API returns a dictionary on success and raises an exception on failure. In plan mode `written` is false and `qc` is null. The CLI exits with 0 for a successful plan or execution, 1 on failure and 2 on argument syntax errors.

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/media-packager").resolve()))
import media_packager

report = media_packager.package(
    "picture.mp4", "release.mp4", audio=[("zho", "zh.wav"), ("eng", "en.wav")],
    subtitles=[], default_audio="eng", execute=False,
)
print(report["mode"], report["written"], report["qc"])
```

## Limits

- Within each track type, use unique three-letter lowercase language codes. `und`, `mul` and `zxx` are rejected. Check the actual language yourself. Each mix and the video must start at zero with known durations within 50 ms. Audio targets 128 kb/s AAC without trimming or stretching.
- Use numbered, non-overlapping SRT cues within the picture duration. Use `HH:MM:SS,mmm --> HH:MM:SS,mmm` and nonempty text.
- Execution checks video packet hashes and timing, decodes video and audio, verifies track languages and defaults, then reads subtitle text and timing back. Use trusted local files in stable directories. Allow space for a full output copy. A plan cannot guarantee codec compatibility. Check sync, mix quality and language selection in your player.
