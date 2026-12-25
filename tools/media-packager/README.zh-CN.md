# 多语言 MP4 封装

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [视频核验](../video-qc/README.zh-CN.md) · [示例](../../examples/media/demo.py) · [实测结果](../../benchmarks/media.json)

复制 MOV 或 MP4 中的唯一画面，将指定混音编码为 AAC，可加可切换的文字字幕。主片原有音频、字幕和章节不会带入新文件。保留原件，需要切换翻译时请准备无烧录字幕的画面。

## 在仓库根目录运行

需要 Python 3.9 以上版本、相邻的 video-qc 目录和 PATH 中的新版 FFmpeg、FFprobe。无需 pip 安装。离线样例和测试使用原生 MPEG-4 编码器、lavfi 和两个测试音，结束后清理片源。本机实测 FFmpeg 9.1 支持 AAC、SRT 和 mov_text 编码。请检查本机编译选项和使用条款。

```sh
python3 -B examples/media/demo.py
python3 -B examples/media/test_media.py -v
```

替换文件名后，第一条命令默认只检查并预演。核对计划后，在第一条命令末尾追加 `--execute` 才会写文件。再用第二条独立核对成片。

```sh
python3 -B tools/media-packager/media_packager.py picture.mp4 --audio zho=zh.wav --audio eng=en.wav --default-audio eng --subtitle zho=zh.srt --out release.mp4 --json
python3 -B tools/video-qc/video_qc.py release.mp4 --compare picture.mp4 --decode --json
```

| 参数 | 用途 |
| --- | --- |
| `SOURCE` | MOV 或 MP4 主片有且只有一路视频。 |
| `--audio LANG=FILE` | 每个文件一个单声道或立体声混音。至少指定一项，可重复指定。 |
| `--subtitle LANG=FILE` | 可选，纯文本 UTF-8 SRT，每份最多 8 MiB。 |
| `--default-audio LANG`, `--default-subtitle LANG` | 每类默认选第一项，可分别改选。 |
| `--out NEW.mp4` | 现有目录须支持硬链接，文件名须未使用。 |
| `--execute` | 先写临时副本并复验，再创建成片，拒绝覆盖。 |
| `--json` | 输出紧凑 JSON。核对 `mode`、`written` 和 `qc`。 |
| `--version` | 显示版本并退出。 |

## Python 接口

将 `tools/media-packager` 加入模块路径，按语言和文件名成对传参。成功返回字典，失败抛出异常。预演时 `written` 为 false，`qc` 为 null。命令行预演或执行成功返回 0，失败返回 1，参数语法错误返回 2。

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

## 适用范围

- 同一类轨道中使用不同的三位小写语言代码。工具拒绝 `und`、`mul` 和 `zxx`，实际语言须自行确认。混音和画面要从零开始，已知时长相差不超过 50 ms。AAC 目标码率为 128 kb/s，不裁切或拉伸。
- SRT 字幕须带编号，文字非空，时间段不重叠且不超出画面时长。时间格式为 `HH:MM:SS,mmm --> HH:MM:SS,mmm`。
- 执行时检查视频包和时间，解码视频与音频，核对语言、默认标记，并回读字幕内容和时间。请在稳定目录使用可信本地输入，预留一份成片空间。预演无法保证编码兼容性，请在目标播放器检查声画同步、混音和选轨功能。
