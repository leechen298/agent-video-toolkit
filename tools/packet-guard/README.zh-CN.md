# 局部换画的保护区核验

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [CLI](packet_guard.py) · [Video QC](../video-qc/README.zh-CN.md) · [离线示例](demo.py) · [实测结果](../../benchmarks/packet-guard.json)

长镜头里只换了一小段画面，如何确认前后画面包和整条音频都没被改动？从工具库根目录运行，需要 Python 3.10 以上和可从 PATH 调用的 ffprobe。无需 pip 包。示例另需支持 libx264、AAC、lavfi 和 drawbox 的 ffmpeg。

```sh
python3 -B tools/packet-guard/demo.py
python3 -B -m unittest discover -s tests -p test_packet_guard.py
```

示例在临时目录生成三条 36 帧短片。检查中段换色，漏报换色区间，音调被改变，以及声明换画却没有变动的情况。同时核实 B 帧重排与 AAC 负时间戳。结束后自动移除示例临时文件。

## 对照两份本地文件

换成自己的两个文件名。不指定区间时保护所有包。第二条命令允许修改显示帧 12 至 23。多个区间按升序重复 --patch，紧邻的区间先合并。必须至少保护一帧。

```sh
python3 -B tools/packet-guard/packet_guard.py before.mp4 after.mp4 --json
python3 -B tools/packet-guard/packet_guard.py before.mp4 after.mp4 --patch 12:24 --json
```

按 PTS 排列的显示顺序从 0 起数。含起帧，不含止帧。起点与止点都要有关键帧标记，文件末尾的止点除外。每段至少有一个压缩包的内容要改变。即使观感完全一样，重新编码也可能改变包内容。

返回 0 表示匹配，1 表示不符或证据不足，先查首个错误并保留旧文件。2 表示命令行语法错误。JSON 报告的音频计数包含预滚。negative_audio_pts 是 PTS 为负的音频包数。音频错误位置从第 0 包起算，即使该包早于第一帧画面。

## 适用范围

- 适合已封装完成、来源可信的 MOV/MP4，要求单条从 PTS 0 开始的恒定帧率 H.264 或 HEVC 视频、每帧一个视频包，以及单条 AAC 音频。带字幕轨、多余轨道、变帧率、缺少包数或解码时间不连续的文件均不适用。
- 所查流字段、编解码配置摘要、时基、各包 PTS、DTS、时长、标记与探测器报告的附加数据必须一致。仅放开换画段内视频包内容的 SHA-256。即使在段内，B 帧时序和关键帧位置改变也会失败。
- 每份文件探测超时为 30 分钟。内存用量随包数增加。先关闭写入程序。工具在首尾核对文件身份、大小和时间戳，不写入媒体。

关键帧标记无法单独证明预测依赖封闭。核实编码设置，用 Video QC 解码两版，对照修改区两侧紧邻的解码画面，再带声音播放两个接点。其余容器元数据、播放器表现与艺术连续性另行复核。

## 版本记录

1.0.0 · 首版支持显示帧保护区间与 AAC 包检查。
