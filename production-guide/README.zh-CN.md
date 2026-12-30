# 制片指引

[English](README.md) · 简体中文 · [日本語](README.ja.md) · [命令行用法](../guides/cli.zh-CN.md) · [本地复测报告](../guides/test-report.zh-CN.md) · [指南原文](handbook.json)

短片和系列动画共用一个[空白工程](../guides/project-starter.zh-CN.md)，短片按一集制作。帆船和风筝示例演示恢复方法，下方递卡练习侧重动作时序。

**把声音关掉，能看清接卡人握稳了，递卡人才松手吗？** 用一个六秒钟的递卡动作，练习如何立项、交接和审片。示例提供剪辑表和任务单，无需下载影片。时长和分工可以按项目调整。

## 跑一遍递卡练习

在仓库根目录运行以下命令。准备 Python 3.10 或更新版本即可，练习只用标准库。

```sh
python3 avt show production-start --lang zh
python3 -B examples/production/check_cut.py examples/production/cut.json
python3 -B examples/production/test_cut.py -v
```

[剪辑表](../examples/production/cut.json)先安排一个全景，再切到手部。全片每秒 24 帧，共 144 帧。每镜渲染 78 帧，实际使用 72 帧。全景片尾多留 6 帧，手部特写片头多留 6 帧。

| 动作 | 剪辑帧 | `hands` 镜内帧 | 带片头余量的素材帧 | 48 kHz 采样位置 |
|---|---:|---:|---:|---:|
| 指尖碰卡 | 84 | 12 | 18 | 168000 |
| 接卡人握稳 | 88 | 16 | 22 | 176000 |
| 递卡人松手 | 96 | 24 | 30 | 192000 |

帧号和采样位置从零开始，区间包含起点、不含终点。[检查脚本](../examples/production/check_cut.py)适用单轨、连续、恒帧率的剪辑。它按绝对帧边界换算到最近的采样位置，正好一半时向上取整。脚本只检查计划中的时间关系，成片的动作和声音还要回放确认。

可以在副本里试一次错误。把 `hands` 的 `touch` 改到第 71 帧，再把检查命令的最后一个参数换成副本的路径。脚本应报错，因为这一镜从第 72 帧才开始。恢复为 84 后再检查一次。

## 看一次改动会传到哪里

把[交接表](../examples/production/handoff.json)复制到自己的工程。改掉剪辑编号和镜号，分配制作人、复核人，写清能改的部分。示例只允许修改 `[84,96)` 区间内的手指姿势，保留第 96 帧松手姿势。复核时连续播放 `[66,108)`，看看两个镜头怎样衔接。审完再填结论，示例里的道具和姿势代号也要替换成自己工程的输入版本。

在支持目录文件描述符和 `O_NOFOLLOW` 的 POSIX 系统上，可以试用[资产清单](../tools/asset-ledger/manifest.schema.json)。

```sh
python3 -B tools/asset-ledger/asset_ledger.py examples/production/ledger.json --impact grip-brief
python3 -B tools/asset-ledger/asset_ledger.py examples/production/ledger.json --impact cut
```

[示例清单](../examples/production/ledger.json)只核对剪辑表和交接表的字节数和 SHA-256。另有两个计划镜头和一个预定审片版。改动 `grip-brief` 会影响 `hands`，继而影响 `review`。改动 `cut` 还会影响 `wide`。清单里的权利核对仅覆盖练习文本，制作任务仍待审。

每份资产或修订版可配一份[来源与使用核对表](../examples/production/source-review.json)，用 `asset_id` 对应清单的 `id`。记录条款、各项用途和交付时实际采用的署名。配套组件适用的条款不同时，给它们单独编号。未确认的用途保留待核状态。这张表可以选用，与清单分开保存，供人工复核。

实际制作时，给每份原件分配稳定编号，分别保存来源和条款链接。转换件和代理分别关联到上游版本。镜头、缓存和交付物也要登记依赖。核实新版本的大小和摘要，再锁定引用。遇到相同内容，先检查全部引用和使用条件，再决定是否合并。实际工程清单留在制片方本地。

## 按当前问题选读

在离线网站的制片指引中，从 `production-start` 开始阅读。命令行用 `python3 avt show` 加下表的编号。默认显示英文（`--lang en`），加 `--lang zh` 显示简体中文，加 `--lang ja` 显示日文。每一篇都可以找到相邻章节和所用的工具或资料。

| 步骤 | 指南编号 | 复核时带上什么 |
|---|---|---|
| 01 | `production-start` | 观众能说清的一个动作 |
| 02 | `production-clock` | 剪辑表和统一的事件位置 |
| 03 | `production-research` | 两次可比的短测、结论和备选方案 |
| 04 | `production-assets` | 来源、用途、署名和导入检查 |
| 05 | `production-dependencies` | 原件、代理和受影响的镜头 |
| 06 | `production-team` | 分工、允许改动的范围和保护帧 |
| 07 | `production-motion` | 跨越剪接点的静音预演 |
| 08 | `production-render` | 高难度样帧、预计占用和续算结果 |
| 09 | `production-sound` | 分轨、各语言混音和字幕方案 |
| 10 | `production-review` | 指向具体动作和剪辑版本的意见 |
| 11 | `production-qc` | 文件检查和实际播放记录 |
| 12 | `production-archive` | 恢复成功的镜头和复核过的保留清单 |
| 13 | `production-report` | 可复现的实测结果、可公开的输入和适用范围 |
| 14 | `long-take` | 跟踪运动，定位接缝，保护原声 |

## 长镜头制作与返修

在库根目录按指南试跑四项短测，或离线打开[沿笔画流动的墨色](../examples/stroke-flow/index.html)。练习采用合成数据。

```sh
python3 avt show long-take --lang zh
```

单独分享本章时，在完成语言复核的仓库根目录用 Python 3.11 或更高版本运行[导出示例](../examples/long-take/export.py)。选一个未占用的 ZIP 文件名。解压后打开 `zh.html`。包内有三语读本、四个工具及其测试和片头示例，外部数据只给出处。发送前检查包内内容。

```sh
python3 -B examples/long-take/export.py long-take-kit.zip
```

## 让 Agent 读取指南

```sh
python3 avt search --kind guide --json
python3 avt related production-dependencies --json
python3 avt show production-qc --json
```

JSON 结果保留三种语言。按编号阅读证据，逐条核对示例命令是否符合当前任务的权限和范围。工程路径、预算和验收记录留在本地。[两秒钟的封装练习](../examples/media/demo.py)需要 FFmpeg 和 FFprobe，在临时目录独立验证轨道和时钟，与六秒递卡练习分开运行。
