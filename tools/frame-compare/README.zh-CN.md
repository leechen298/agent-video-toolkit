# 同帧画面对照

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [测试](../../tests/test_frame_compare.py)

对照修改前后的同帧 PNG，找出没有变化的目标区和发生变化的保护区，供人工复核。

## 试跑一帧

需要 Python 3，且 PATH 中有 FFmpeg。在仓库根目录运行。示例在黑图左侧增加一个白色矩形。打开终端输出的本地路径，左侧应有 640 个像素变化，右侧为零，两类提醒均为零。

用 `--lang zh` 生成简体中文 HTML 报告，也可选择 `--lang en`（默认英语）或 `--lang ja`（日语）。不同语言的 JSON 数据完全一致。

```sh
(
  set -e
  work=$(mktemp -d)
  ffmpeg -v error -f lavfi -i "color=black:s=320x180" -frames:v 1 "$work/a.png"
  ffmpeg -v error -i "$work/a.png" -vf "drawbox=x=40:y=60:w=32:h=20:color=white:t=fill" "$work/b.png"
  python3 -B tools/frame-compare/compare.py "$work/a.png" "$work/b.png" --out "$work/review" --target 0,0,160,180 --protect 160,0,160,180 --tolerance 2 --lang zh
  echo "$work/review/index.html"
)
```

## 配对序列

锁定机位、时刻、分辨率和显示变换。输入两张本地 PNG，或两个无子目录的文件夹，其中的 PNG 须逐一同名，大小写一致。可用 --baseline 加入同样形式的原版复渲。按文件名排序，忽略普通非 PNG 文件。工具无法发现所有目录共同缺失的帧，也不会自动对齐镜头。

```sh
python3 -B tools/frame-compare/compare.py before after --out review --target 0,0,160,180 --protect 160,0,160,180 --tolerance 2 --baseline repeat
```

## 设置复核范围

可重复传入 --target 和 --protect，各框独立统计。按 x,y,宽,高 填像素值，左上角为零点。不传框时仅统计全帧。单个像素的 RGB 三通道绝对差取最大值，同时大于 --tolerance（0–255，默认 0）和原版对复渲在该像素的最大通道差才计为变化。复渲噪声过大会掩盖小改动。

```sh
python3 -B tools/frame-compare/compare.py a.png b.png --out check --target 40,60,32,20 --protect 0,0,40,60 --protect 160,0,160,180
```

## 读懂证据

离线打开 index.html 并排查看 RGB 预览和原始绝对差图。差图放大 4 倍，最高截到 255。report.json 中 target_unchanged 统计至少一个目标框变化像素为零的帧数，protected_changed 统计至少一个保护框出现变化的帧数。结合修改意图逐帧核对标记和区域。像素变化不能证明画质提升。

展开帧下方的 **滑动对比** 才会加载叠图。用鼠标或手指在图上左右拖动，也可按 Tab 聚焦滑杆后用方向键调整。左侧是原版，右侧是同一比例的修改版。即使禁用脚本，也能点开三张并排预览图查看原尺寸。

## 指标与限制

逐帧查看 full、targets 和 protected 下的变化像素数 changed_pixels 与总数 pixel_count。mae 为全部 RGB 样本绝对差的平均值，max_delta 为最大差，均在阈值过滤前统计。baseline_max_delta 为复渲最大差或 null。按解码后的 8 位 RGB 码值计算，无色彩配置匹配、线性光或感知比较。请先用统一背景和显示变换导出不透明图像。

## 命令何时停止

使用可信的静态 PNG，每通道不超过 8 位，每张不超过 96 MiB、16,777,216 像素，单边最多 32,768 像素。--out 指向输入目录之外的新目录，父目录须已存在。缺少配对、尺寸不符、文件损坏、画面透明、序列含符号链接或框无效时退出码为 2。报告生成成功即返回 0，包括有提醒的情况。
