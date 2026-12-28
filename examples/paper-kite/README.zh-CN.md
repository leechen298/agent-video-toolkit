# 用一只风筝练习定稿与恢复

[English](README.md) · [制作规则](Rules/Production.md) · [清单填写约定](FORMAT.md)

这是带模拟验收记录的练习工程（`example: true`）。制作自己的影片时，可以从工具库提供的空白工程开始。

先试一个常见的返工。第一镜是红风筝升起，第二镜是它掠过夕阳。两镜的红纸版已经剪好。现在想试试把第二镜换成蓝纸，**如何让已定稿的片子仍然能按原样重新生成？**

## 先看一次引用

复制整个示例目录，在副本根目录运行。检查和重算只需要 Python 3.11+，无需安装第三方包。

```sh
python3 -B Tools/check.py
python3 -B Tools/check.py --cache-report
python3 -B Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

第一条列出直接使用者。第二条单独统计在制缓存的文件数和逻辑字节。第三条从两镜的定稿方法重算原始画面，核对 96 帧的 RGB 摘要。三条都不写文件。

| 素材 | 从清单中读到的使用情况 |
| --- | --- |
| `sky-v1` | 两个定稿和第二镜的返工版共用同一份天空。 |
| `red-v1` | 仍有两镜的定稿依赖红纸。 |
| `blue-v1` | 只在第二镜的返工版使用。放弃返工后可以复查用途。 |
| `gold-v1` | 没有镜头引用，但在[归档保留表](Archive/holds.json)中，继续保留。 |

## 生成可播放的片子

安装了带 libx264 的 FFmpeg，且本地磁盘支持硬链接时，可以生成以下两份无声 MP4。程序只补缺少的文件，已有同名输出时会停止。

```sh
python3 -B Tools/kite_v1.py Make/SEQ01/open/Finished/v001 --write
python3 -B Tools/kite_v1.py Make/SEQ01/open/Shots/drift/Processing/v002 --write
```

第一份在 `Make/SEQ01/open/Finished/v001/Output/movie.mp4`，320×180，24 fps，共 4 秒。第二份在返工版的 `Output/movie.mp4`，只有后两秒。对比第二镜的[定稿方法](Make/SEQ01/open/Shots/drift/Finished/v001/Build/recipe.json)和[返工方法](Make/SEQ01/open/Shots/drift/Processing/v002/Build/recipe.json)，轨迹相同，纸张不同。[段落清单](Make/SEQ01/open/Finished/v001/manifest.json)仍然指定两个红纸镜头的 `v001`。

每份 `report.json` 都标记为教学示例。片子按需生成，仓库只存文本。不同编码器版本的 MP4 字节可能不同。脚本核对的是压缩前的 RGB 帧。

## 每个目录只做一件事

```text
Materials/                           每个素材版本只保留一份原件
Studio/                              项目、素材和工具总登记
Tools/                               只读检查器和示例生成脚本
Archive/                             保留项、归档凭据与恢复说明
Make/SEQ01/open/                     段落，固定子镜版本和顺序
├── Studio/status.json               当前目标、选用版本、待办
├── Finished/v001/                   定稿的组装方法和交付位置
├── Processing/                      本段目前没有待审的新剪辑
└── Shots/
    ├── lift/                        第一镜
    └── drift/                       第二镜
        ├── Studio/status.json
        ├── Finished/v001/            制作方法、三份清单、报告及输出位置
        └── Processing/v002/
            ├── manifest.json        格式、帧数、版本及目标文件
            ├── assets.json          用到的素材版本及摘要
            ├── tools.json           生成入口、版本及摘要
            ├── Build/               有效的参数、工程和步骤
            ├── Research/            本轮调研
            ├── Plans/               制作计划
            ├── Experiments/         试验及比较说明
            ├── Cache/
            │   ├── Simulation/      可重算的模拟
            │   ├── Renders/         中间帧
            │   └── Proxies/         低清代理
            ├── Previews/            临时试片
            ├── Logs/                运行日志
            ├── Reports/             测试记录及本次验收记录
            └── Output/              待交付的候选文件
```

## 演练定稿时会留下什么

在示例副本里运行。第一条只预览，第二条在新目录整理出第二镜的蓝纸版。原来的红纸版和返工文件都不受影响。

```sh
python3 -B Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
python3 -B Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002 --to ../review-drift
```

打开 `../review-drift/Make/SEQ01/open/Shots/drift/Finished/v002/`。这里有蓝纸版的制作方法、三份清单和一份验收记录，共五个文件。[演练记录](Make/SEQ01/open/Shots/drift/Processing/v002/Reports/release.json)未指定视频，方便练习缺片恢复。将示例的 `Materials/` 和 `Tools/` 复制到这个演练根目录后，在该目录执行以下命令。

```sh
python3 -B Tools/kite_v1.py Make/SEQ01/open/Shots/drift/Finished/v002
```

应核对通过 48 帧。真实项目还须在验收记录中列出主输出及必要的观看版，详见[定稿步骤](FORMAT.md)。

## 从这个例子转到自己的片子

用工具库里的 `templates/new_project.py` 另建空白工程。它从一集一镜开始，包含文件整理建议和可选的检查工具。示例的风筝脚本、素材、定稿和审片记录不会进入新项目。

定稿时先取得确认，在干净副本中演练恢复，再登记新定稿。定稿的输入包括它自己的方法、固定版本的子镜、原件、工具和运行环境。**仅备份视频或仅备份清单都不足以恢复。** 恢复通过后按授权清空对应在制版，其他并行版本继续保留。

检查器只读取登记的依赖。它不会识别工程文件内部的全部引用、运行中的任务或备份状态。整删 `Processing/` 可能丢掉唯一的修改。日常先查看 `--cache-report`，再核实任务已停止且缓存能重算。报告不会删除任何文件，逻辑字节也不代表实际回收空间。
