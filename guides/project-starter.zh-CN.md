# 新建工程

[English](project-starter.md) · 简体中文 · [日本語](project-starter.ja.md) · [制片指南](../production-guide/README.zh-CN.md)

把 `video-project.zip` 解压到工具库外。找到同时含有 `AGENTS.md`、`Make/` 和 `Studio/` 的文件夹，改名后直接打开。双击 `START-HERE.html` 跟着做首镜预演，无需 Python。

## 从完整工具库创建

将 `templates/video-project/` 连同隐藏文件完整复制到工具库外。也可以在工具库根目录用 Python 3.11 或更新版本运行以下命令，目标目录必须尚不存在。

```sh
python3 -B templates/new_project.py ../MyFilm
(cd ../MyFilm && python3 -B Tools/check.py --json)
```

打开自己的工程，按[工程指南](../templates/video-project/README.zh-CN.md)从一集、一个段落、一个镜头开始。短片用这一集即可，按需增加镜头或集数。剪辑和交付放在单集里，在制和定稿版本放在各自的镜头里。

## 在工具库根目录演练恢复

```sh
python3 -B examples/series_demo.py --json
```

帆船的两段原创动画共用同一份调色板。演练会临时建项目、转存定稿，在隔离目录重建。可对照[镜头清单与定稿恢复](../templates/video-project/FORMAT.zh-CN.md)。如需观看，追加 `--preview ../SailboatPreview`，使用尚不存在的目录。

## 独立参考案例 · 纸风筝

[风筝示例](../examples/paper-kite/README.zh-CN.md)有自己的目录结构。以下检查从工具库根目录执行。

### 查一次变更会影响哪里

一只红纸风筝升空，接着在夕阳中滑行。制作人员在第二镜试用了蓝纸。替换共用素材前，先查清哪些定稿还要用红纸。以下操作只读。

```sh
python3 -B examples/paper-kite/Tools/check.py
python3 -B examples/paper-kite/Tools/check.py --cache-report
python3 -B examples/paper-kite/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

| 编号 | 需要保留的用途 |
| --- | --- |
| `sky-v1` | 两镜定稿和返工共用 |
| `red-v1` | 两镜定稿 |
| `blue-v1` | 只有第二镜返工使用 |
| `gold-v1` | 没有镜头在用，但[归档记录](../examples/paper-kite/Archive/holds.json)要求保留 |

最后一条命令按每秒 24 帧重算原始的 96 帧 RGB，并与[定稿清单](../examples/paper-kite/Make/SEQ01/open/Finished/v001/manifest.json)比对摘要。[实测记录](../benchmarks/starter.json)还验证了视频输出。需要 MP4 时，在副本里按示例说明操作，另需支持 libx264 的 FFmpeg。

### 预览定稿内容

```sh
python3 -B examples/paper-kite/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

该命令列出蓝纸版将要保留的文件。原剪辑仍指向红纸版。清单只列直接依赖。停用原件前，另查文件内部引用、许可、在跑任务和归档保留项。缓存报告只统计文件数和逻辑字节数。
