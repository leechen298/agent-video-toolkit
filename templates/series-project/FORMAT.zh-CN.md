# 镜头清单与定稿恢复

[English](FORMAT.md) · 简体中文 · [日本語](FORMAT.ja.md)

[从这里开始](README.zh-CN.md) · [制作规则](Rules/Production.md) · [素材入库](Materials/AGENTS.md)

## 固定输入

JSON 使用 UTF-8，路径从项目根目录起算，用 `/` 分隔。仅引用普通文件，按实际字节计算小写 SHA-256。每次改版使用独立 ID 和路径，更新在制镜头的引用，保留已有定稿所用版本。

机器读取的 ID 要符合 `[A-Za-z0-9][A-Za-z0-9._-]*`。片名和说明可用创作语言。导出时素材、镜头版本与剪辑节点的 ID 不可重复。例如第一版天空用 `sky-v1`，新版另用 `sky-v2`。

1. [Studio/assets.json](Studio/assets.json) 是列表。每项填 `id`、字符串 `version`、位于 `Materials/<类别>/<版本目录>/` 下的 `path`、`bytes`、`sha256`、`kind` 和 `depends_on`。原件 `original` 的依赖列表为空，衍生件 `derived` 列出所有直接输入的 ID。核实来源和授权后，`source` 与 `rights` 各填一个对象，含 `status` 为 `reviewed` 和实际依据 `note`。重建成功后才能标记 `rebuildable: true`。

2. [Studio/tools.json](Studio/tools.json) 按工具 ID 登记 `id`、`version`、`path`、`sha256`、`helpers`（路径到摘要的映射）、`environment`（记录运行环境版本的非空对象）和 `command`（供人审阅）。可信脚本和辅助文件放在 `Tools/`。外部软件另记安装方式，转存时不会自动安装。

3. 在 `Processing/v001/` 内，把用到的工具完整登记项按 ID 写入 `tools.json`。将每个必要素材及所有上游输入的 ID 映射到原样的 `version`、`path`、`sha256`、`depends_on`，写入 `assets.json`。就绪版至少要有一个工具和一项素材。

## 从计划到验收

只把生效做法、参数、可编辑源文件放进 `Build/`。实验、日志和缓存留在外面。`manifest.json` 填正整数 `frames`、分子与分母组成的 `fps`、宽高组成的 `size`、空列表 `children`，`output` 指向 `Output/` 中的选定成片。填写 `Build/recipe.json` 的 `decision`、`steps` 和 `acceptance` 后再将 `state` 改为 `ready`。

```sh
shot=Make/S01/EP001/Sequences/SQ010/Shots/SH0010
draft=$shot/Processing/v001
python3 -B Tools/check.py --locks "$draft"
```

实际验收后才在工作版内新建 `Reports/release.json`。原样写入命令返回的 `locks` 对象，填 `review` 为 `approved`、指向真实验收记录的 `approval_ref`，以及 `outputs`，后者只列已通过的 `Output/...` 路径与对应摘要。另存验收决定。摘要只能核对字节，是否通过由审片人决定。

## 独立演练恢复

先预览清单，将可信的 `report_sha256` 另存到演练目录外。以下命令在同一终端执行，目标要用**尚不存在的同级目录**。如已有 `Review`，请换个名字。

```sh
python3 -B Tools/stage_release.py "$draft"
python3 -B Tools/stage_release.py "$draft" --to ../Review
(cd ../Review && python3 -B Tools/verify_release.py "$shot/Finished/v001")
```

可追加 `--report-sha256` 和另存的可信摘要。要测重建，另用不含成片的隔离副本，先加 `--inputs-only` 验证输入。审阅代码、核对环境后，仅用转存的文件按定稿配方重建。再做完整验证并播放检查。结果不一致时查原因，保留原始锁定记录。

一个演练目录只放一镜。备注、日志和摘要另存。清单外文件（包括 `.DS_Store`）会使核验失败。`--inputs-only` 允许交付文件或整个交付目录缺失，仍会检查现存成片。重建程序应能补建输出目录，遇到已有文件就停止。

## 采用与留存

确认采用后，只将核实过的 `Finished/v001/` 放回对应镜头下，不能覆盖旧版。在镜头 `Studio/status.json` 的 `Finished` 列表加入 `v001`，选用时再设 `selected`。在制版本仍在就保留其登记。单集剪辑引用具体镜头版本。下例是 `Editing/timeline.json` 内 `tracks` 数组中的一条轨道。

```json
{"id":"picture","clips":[{"unit":"S01_EP001_SQ010_SH0010","version":"v001"}]}
```

```sh
python3 -B Tools/check.py --json
python3 -B Tools/check.py --require-outputs --json
python3 -B Tools/check.py --cache-report
```

即使 `ok` 为真也要读 `incomplete`。普通盘点允许定稿成片缺失，以便恢复。`--require-outputs` 严查所有登记的定稿文件，包括备选成片。空白工程也会通过，需另对照 `versions.Finished` 与预期剪辑。能否恢复仍需实际重建。

### 核对单集剪辑用到的文件

进入该集的 `Editing/`。打开剪辑工程，核对配乐、对白、音效、字幕、字体、调色文件及外部媒体。把剪辑另用的每项素材和上游输入按镜头的锁定格式写进 `assets.json`。确认没有额外素材后才能填 `{}`。如用到已登记的工具，把 `Studio/tools.json` 中对应的整条记录复制到可选的 `tools.json`。可编辑源文件放在 `Project/`。工程里的内嵌引用和外链需要人工检查。

回到项目根目录，运行 `python3 -B Tools/check.py --edit-locks S01_EP001` 查看盘点草稿。核对路径、摘要和引用。待查的问题逐条写进 `unresolved` 列表。把核对后的记录保存到该集的 `Editing/inventory.json`。不要把命令输出直接重定向到这个文件，程序要先读旧记录才能保留待查的问题。改动后重新盘点。检查范围包括时间线、依赖声明和非缓存输入，略过盘点文件本身、空白说明和占位标记。只有能替换的缓存才放入顶层 `Editing/Cache/`。

只有确认尚未开剪的空集可用 `{"state":"unstarted"}`。缺失盘点记录、增删文件、改名、内容变化或外链未查清，都可能让该集出现在 `pending_edits` 中，即使 `ok` 为真也要核对。只要有一集待核，全项目暂停提供共享素材清理候选。台账仍显示已知使用者，其他闲置输入受 `Archive.pending-edits` 保护。`--require-outputs` 检查各镜定稿，整集成片要另验。

[保留清单](Archive/holds.json) 保护登记的素材及其上游。只有零引用且明确可重建的衍生件才会进入 `review_candidates`。另查工程内嵌引用和运行中任务。解除单镜引用不会删除文件。清理需要另行授权。入库后可用 `--ledger` 导出依赖关系，在项目根目录配合工具库的 `asset-ledger` 核对。

## 找回已归档的镜头

如果在制版已清理，从保留的 `Finished` 版开始。固定的 `Materials/` 和 `Tools/` 必须仍在原路径。先将 `REVIEW_SHA256` 设为当时独立保留的验收报告摘要，目标用一个全新的同级目录。

```sh
shot=Make/S01/EP001/Sequences/SQ010/Shots/SH0010
release=$shot/Finished/v001
python3 -B Tools/stage_release.py "$release" --inputs-only --to ../Restore --report-sha256 "$REVIEW_SHA256"
(cd ../Restore && python3 -B Tools/verify_release.py "$release" --inputs-only --report-sha256 "$REVIEW_SHA256")
```

这里仅导出经核验的输入。查看定稿内的 `Build/recipe.json` 和工具配置，在 `Restore` 中按自己的工程方法重建。检查器不会执行清单内的命令。完成后核对全部成片摘要，复播通过前保留原版。

```sh
(cd ../Restore && python3 -B Tools/verify_release.py "$release" --report-sha256 "$REVIEW_SHA256")
```
