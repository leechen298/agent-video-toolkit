# 视频核验

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [多语言封装](../media-packager/README.zh-CN.md) · [离线示例](../../examples/media/demo.py) · [实测结果](../../benchmarks/media.json)

检查本地视频的轨道、时间戳和解码帧数。重新封装后，可指定原件比对压缩视频包。

## 运行

在仓库根目录使用 Python 3.9 以上版本和 PATH 中的 FFprobe。解码和演示还需要 FFmpeg。无需 pip 安装。本机使用 macOS arm64 和 FFmpeg 9.1。

```sh
python3 -B examples/media/demo.py
python3 -B examples/media/test_media.py -v
```

2 秒示例解码出 48 帧，48 个视频包的内容和时间均保持一致。时间相同的替换画面未通过内容核对。以下示例请替换为本地文件名。第一条仅探测元数据，需要实测时再加入相应参数。

```sh
python3 -B tools/video-qc/video_qc.py release.mp4 --json
python3 -B tools/video-qc/video_qc.py release.mp4 --timestamps --decode --json
python3 -B tools/video-qc/video_qc.py release.mp4 --compare picture.mp4 --decode --json
```

| 参数 | 检查范围 |
| --- | --- |
| 默认 | 读取轨道元数据、语言、默认标记及已有的声明帧数。 |
| `--video N` | 两份文件都使用从 0 起算的视频流序号，默认 0。不能选择封面图。 |
| `--timestamps` | 按 PTS 排序后检查显示区间是否连续。文件顺序中的 DTS 须递增，允许 B 帧重排。 |
| `--compare ORIGINAL` | 同时检查两份文件的时间线。比对包数、按序有效载荷、有理数时间戳、编码格式、尺寸和额外配置数据。 |
| `--decode` | 用 FFmpeg 解码指定视频和全部音轨，若有声明帧数则与实测帧数比较。 |
| `--json` | 输出紧凑 JSON。值为 `null` 表示未执行该项检查。 |
| `--version` | 显示版本并退出。 |

## Python 接口

将 `tools/video-qc` 加入模块路径。检查返回字典中的 `ok`。输入和进程错误会抛出异常。命令行退出码为 0 表示所选检查全部通过，1 表示失败，2 表示参数语法错误。

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/video-qc").resolve()))
import video_qc

report = video_qc.inspect("release.mp4", video=0, timestamps=True,
                          full_decode=True, reference="picture.mp4")
print(report["ok"], report["comparison"])
```

## 解读报告

- 探测通过仅代表能读取元数据。视频包数和解码帧数分开统计。对每个视频包的二进制内容计算 SHA-256，再将摘要的原始字节按顺序合并计算 SHA-256。时间用每个包的 PTS、DTS 和时长换算为有理秒数。比对范围不含音频、字幕、容器元数据、旁数据和解码像素。
- 仅用于可信本地 MOV/MP4 或 Matroska/WebM。严格时间检查要求 PTS、DTS 和正时长齐全。字段缺失、有意剪跳或容器时钟精度不足均可能失败。临时元数据和内存占用随包数增加。元数据探测限时 60 秒，其他命令每个进程限时 4 小时。
- 输入文件须非空，文件本身不能是符号链接。`--decode` 作用于待检文件。画面缺陷、重复画面、响度、对白同步和播放器表现需另查。
