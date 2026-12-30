# 审片意见与源帧追溯

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

在库根目录用 Python 3.10 以上版本运行。保留相邻的 video-review 文件夹。工具只读取指定的意见 JSON 和 CSV。

## 试跑示例

```sh
python3 -B tools/cut-trace/trace.py examples/video-review/review.json examples/cut-trace/ranges.csv
python3 -B tools/cut-trace/trace.py examples/video-review/review.json examples/cut-trace/ranges.csv --expect-look glaze
```

第一条命令输出 JSON。第二条故意返回 1。第 24 帧取 insert 第 6 帧，使用 glaze。第 71 帧取 plate 第 79 帧，使用 base。第 44 帧已经切回旧着色，第 48 帧才换片源。

## 准备剪辑表

从[逐帧审片](../video-review/README.zh-CN.md)导出 avt-review/1。另核剪辑版本与帧率。使用不超过 4 MiB 的 UTF-8 CSV，保留以下表头。

```csv
start,end,source,first,look,fps_num,fps_den
0,24,plate,8,base,24000,1001
24,44,insert,6,glaze,24000,1001
44,48,insert,26,base,24000,1001
48,72,plate,56,base,24000,1001
```

从 0 起按 [start,end) 连续覆盖整版，末帧不计入。first 是 start 对应的源帧号，包含片头余量。片源或着色一变就拆行。用中性代号，首位为英文字母或数字，其余可加下划线和连字符，最长 64 字符。数字栏填 1–10 位无符号数字，末两栏是帧率分子与分母。

## 读报告

notes 按目标帧及从零开始的意见索引列出。check 列出边界两帧。同源时 source_step 为 1 表示连续，0 表示重复，大于 1 表示前跳，负数表示回退。换源时为 null。先回看实际剪辑再判断停顿或跳帧。

0 表示处理完成，1 表示有意见未命中 --expect-look，2 表示输入无效。未指定着色或没有意见时，0 无法说明覆盖情况。仅支持单一来源、等速的区间。叠化、变速、片源摘要与画面变化另核。

```sh
python3 -B -m unittest discover -s tests -p test_cut_trace.py -v
```

## 按症状继续排查

在工具库中搜索下表编号，或运行下面的命令。制作方案给出试验步骤，实际测过的条件请查关联的测评记录。

```sh
python3 -B avt search "镜头返修" --kind recipe --lang zh
```

| 现象 | 方案编号 |
| --- | --- |
| 静帧好看，播放失真 | `motion-review-loop` · `motion-false-alarms` |
| 熔体结块、碎石雷同 | `crater-uplift` · `melt-visibility` · `fragment-silhouettes` |
| 云突然出现、山脊有硬边 | `cloud-entry` · `ridge-haze` · `plume-overturn` |
| 树林和建筑像复制品 | `forest-fire-occlusion` · `settlement-repetition` |
| 二次接水缺少水花 | `water-recontact` · `visibility-accounting` |
| 复拍结果不一、等待过长 | `repeat-render-isolation` · `render-admission-order` |
| 换人接手或复建 | `revision-handoff` · `archive-rebuild-map` |

## 材质、光照与反光的失败复盘

在完整库或离线手册中搜索下列编号。先看落选稿，再看对照条件和未验证的部分。

| 现象 | 条目编号 |
| --- | --- |
| 热缝连成金色薄片 | `melt-root` · `glint-zones` · `emission-bridges` · `basalt-reference` |
| 漆面像塑料、车窗发暗、开口发黑 | `canopy-reflection` · `imported-dark-glass` · `intake-contrast` · `emitter-overwrite` |
| 楼房改错位置、亮了却更平 | `roof-target` · `window-span` · `wood-reveal` |
| 海面整条反光、跳转后倒影变了 | `sunglint-breakup` · `glow-on-water` · `reflection-restart` · `crest-rejection` |
| 云影漏光、树林塑料感、雾下亮边 | `cloud-shadow-receiver` · `foliage-light-trial` · `snow-leaf` · `ridge-path` |
| 高光闪烁、测量误判 | `glint-footprint` · `compression-pulse` · `sample-interval` · `finish-controls` |

在工具库或分享包根目录运行合成反例。「失败」指单指标验收判据被推翻。

```sh
python3 -B examples/finish-controls/demo.py
```

以下命令仅在完整工具库根目录使用。指定一个尚不存在的目录，生成三语离线手册和 ZIP。

```sh
python3 -B scripts/shot_revision_pack.py --out output/shot-review-new
```
