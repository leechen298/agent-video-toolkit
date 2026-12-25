# 新建多集动画工程

[English](README.md) · 简体中文 · [日本語](README.ja.md)

**[用 Codex 做一段 5 秒预演](START-HERE.zh-CN.md)**，或在副本里双击 `START-HERE.html`。指南从新电脑开始，讲到软件安装、改镜头、交付和恢复。

用空白 ZIP 时，在 Codex 里直接打开解压后改了名的工程文件夹。如果从完整工具库开始，把**整个空白目录**连同隐藏文件复制出来，或用 `--layout series` 创建工程。始终在工具库外自己的工程里工作。先填[创作目标](Design/Brief.md)和[第一集剧本](Make/S01/EP001/Studio/script.md)。第一镜处于规划期，定稿目录为空。

## 可选的工具库关联

用完整工具库创建工程时，本机位置和目录内容摘要会保存在 `Studio/toolkit.local.json`。Git 会忽略它，分享副本时也要排除。空白 ZIP 默认没有关联。工具库搬家后，可让 Codex 核实新位置和版本，再重新关联。查询只读，不关联也能继续制作，重新关联不会替换锁定的输入和工具。

使用 Python 3.11 或更新版本，在本工程运行 `python3 -B Tools/toolkit.py status` 查状态。把 `status` 换成 `link "PATH"` 可以关联或重新关联含 `avt` 的完整工具库目录，`search TERM` 搜索，`show ID` 查看条目，`unlink` 只解除本机关联。PATH、TERM 和 ID 分别换成实际路径、搜索词和条目编号。

## 检查副本

使用 Python 3.11 或更新版本，在副本根目录运行。先读 `AGENTS.md`，在[项目登记](Studio/project.json)填片名。无需额外安装软件包或连接工具库。

```sh
python3 -B Tools/check.py
python3 -B Tools/check.py --json
```

查看 JSON 报告的 `incomplete` 和 `versions.Finished`。最初应有一个处于规划期的镜头。交接前再运行 `python3 -B Tools/check.py --require-outputs`，检查已登记定稿的成片是否齐全。另做审片和重建演练。

## 各级目录分别管什么

| 层级 | 管理内容 | 入口 |
|---|---|---|
| 项目 | 故事、风格、素材和工具版本 | [创作规划](Design/) · [素材入库](Materials/AGENTS.md) · [登记](Studio/) |
| 季 | 整季剧情与跨集连续性 | [S01](Make/S01/) · [制片记录](Make/S01/Studio/) |
| 集 | 剧本、分镜、制片、连续性、剪辑和交付 | [EP001](Make/S01/EP001/) · [制片记录](Make/S01/EP001/Studio/) · [剪辑](Make/S01/EP001/Editing/) · [交付](Make/S01/EP001/Delivery/) |
| 段落 | 一段连贯的剧情，可以跨多个场景 | [SQ010](Make/S01/EP001/Sequences/SQ010/) · [布局](Make/S01/EP001/Sequences/SQ010/Studio/layout.md) |
| 镜头 | 一次连续的拍摄、镜头目的和前后衔接 | [SH0010](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/) · [镜头目标](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Studio/brief.md) |

逐级继承上级要求。各级 `AGENTS.md` 只补充例外，`README.md` 记意图和验收重点，`Studio/status.json` 记状态，空文件表示没有补充要求。单集的 `Editing/` 管剪辑工程、时间线、音轨、字幕和调色。只有镜头下设[在制](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/)和[定稿](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Finished/)目录。

## 新建镜头和下一集

第一条给首集加第二镜，第二条新建第二集及首段首镜。在副本内按需各执行一次。完整编号允许不同集使用相同的镜号，已有镜头不会被覆盖。

```sh
python3 -B Tools/add_shot.py S01_EP001_SQ010_SH0020
python3 -B Tools/add_shot.py S01_EP002_SQ010_SH0010
python3 -B Tools/check.py
```

如果加镜中断并留下 `Studio/.add_shot.pending`，先确认是否还有任务在写。对照待登记清单、`Studio/project.json` 和实际目录后再人工处理。不要覆盖在用的登记表。

## 开镜、续做与交接

1. **首次开镜**先读[单集和段落](Rules/Production.md)，[调研](Rules/Research.md)成熟工具、素材和限制。写[镜头计划](Rules/ShotPlanning.md)，对比小样，连同前后接点审看完整低成本预演。
2. **日常续做**从状态、计划和上次断点继续，只补新问题。已定稿镜头需要修改时[另开工作版](Rules/Revision.md)。
3. **审片**时对实际结果做[逐帧定位的记录](Rules/Review.md)。保留生效方法、依赖、验收记录和选定成片。采用新版前按[清单与恢复指引](FORMAT.zh-CN.md)复核。
4. **清理前**先查[归档保留](Archive/README.md)、共用原件、在写任务和[存储规则](Rules/Storage.md)。工具检查不能代替删除授权。Git 忽略渲染输出，交付件需另行备份。
