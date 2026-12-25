# 选择工程模板

[English](project-starter.md) · 简体中文 · [日本語](project-starter.ja.md) · [制片指南](../production-guide/README.zh-CN.md)

在工具库根目录使用 Python 3.11 或更新版本，按需要选择一种。制作多集作品或试播集时用 **series**。练习独立短片时用 **compact**。生成目标必须尚不存在。为兼容原命令，省略 `--layout` 仍创建精简工程。

## 新建多集工程

```sh
python3 -B templates/new_project.py --layout series ../MySeries
(cd ../MySeries && python3 -B Tools/check.py --json)
```

在副本里读[多集动画指南](../templates/series-project/README.zh-CN.md)。初始登记一个空白镜头。季、集和段落分别记录创作意图，单集管理剪辑与交付，镜头各自管理在制和定稿。也能直接复制整个 `templates/series-project/`，包括隐藏文件。

## 在工程外试一次恢复

```sh
python3 -B templates/series_demo.py --json
```

帆船的两段原创动画共用同一份调色板。演练会临时建项目、转存定稿，在隔离目录重建。可对照[镜头清单与定稿恢复](../templates/series-project/FORMAT.zh-CN.md)。如需观看，追加 `--preview ../SailboatPreview`，使用尚不存在的目录。

## 精简短片的风筝练习

下文使用[精简短片示例](../templates/video-project/README.zh-CN.md)。其中的段落和镜头目录仅用于这种结构。

### 查一次变更会影响哪里

一只红纸风筝升空，接着在夕阳中滑行。制作人员在第二镜试用了蓝纸。替换共用素材前，先查清哪些定稿还要用红纸。以下操作只读。

```sh
python3 -B templates/video-project/Tools/check.py
python3 -B templates/video-project/Tools/check.py --cache-report
python3 -B templates/video-project/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

| 编号 | 需要保留的用途 |
| --- | --- |
| `sky-v1` | 两镜定稿和返工共用 |
| `red-v1` | 两镜定稿 |
| `blue-v1` | 只有第二镜返工使用 |
| `gold-v1` | 没有镜头在用，但[归档记录](../templates/video-project/Archive/holds.json)要求保留 |

最后一条命令按每秒 24 帧重算原始的 96 帧 RGB，并与[定稿清单](../templates/video-project/Make/SEQ01/open/Finished/v001/manifest.json)比对摘要。[实测记录](../benchmarks/starter.json)还验证了视频输出。需要 MP4 时，在副本里按示例说明操作，另需支持 libx264 的 FFmpeg。

### 预览定稿内容

```sh
python3 -B templates/video-project/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

该命令列出蓝纸版将要保留的文件。原剪辑仍指向红纸版。清单只列直接依赖。停用原件前，另查文件内部引用、许可、在跑任务和归档保留项。缓存报告只统计文件数和逻辑字节数。

### 创建精简短片工程

选一个尚不存在的目录。下面的命令会在工具库旁新建文件夹、进入工程并检查初始记录。生成器会拒绝已有目标目录。

```sh
python3 -B templates/new_project.py --layout compact ../MyFilm
cd ../MyFilm
python3 -B Tools/check.py
```

1. 先读新工程的 `AGENTS.md`。在第一镜的 `Studio/status.json` 里写明动作、观众、画幅、时长和验收条件。
2. 在 `Processing/v001/` 下用 `Research/` 存出处，`Plans/` 存备选方案，`Build/` 存选定的做法。开工前换掉占位时间表。
3. 在 `Studio/assets.json` 为每个原件登记编号，在 `Studio/tools.json` 登记软件。每版固定实际输入。公开条目编号、授权凭据和本机位置分别保管。
4. 返工保留原定稿。对照[清单字段](../templates/video-project/FORMAT.md)，清理前再做一次恢复演练。

交接时参考[第一镜检查单](../templates/START.md)和[资源清单工具](../tools/asset-ledger/README.zh-CN.md)。
