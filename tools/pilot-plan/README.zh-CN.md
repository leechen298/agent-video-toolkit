# 按已认可的试拍帧安排补拍

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [CLI](pilot_plan.py) · [示例](example.json) · [实测记录](../../benchmarks/pilot-plan.json)

试拍中已认可的画面可以留用，只补缺口。试拍卷里挨着的两张画面，在剪辑里可能隔了很远。此工具按放映时间线列出可连续播放的片段、零散单帧与待补区间。

## 运行随附示例

在工具库根目录运行，使用 Python 3.10 或更高版本，只需标准库。

```sh
python3 -B tools/pilot-plan/pilot_plan.py tools/pilot-plan/example.json
python3 -B tools/pilot-plan/pilot_plan.py tools/pilot-plan/example.json --json
python3 -B -m unittest discover -s tests -p test_pilot_plan.py
```

共 12 帧，已认可 6 帧。alpha 的最后两张入选帧与 beta 的前两张相接。只有这四帧在放映时间线上连续。第 0、11 帧应按单帧看。如果把六张按标称帧率连放，会凭空多出两次跳动。

```text
preview [4,8) samples [6406,12813) from alpha[1,3) + beta[0,2)
stills [0,1) samples [0,1602) from alpha[0,1)
stills [11,12) samples [17618,19219) from beta[2,3)
missing [1,4) samples [1602,6406)
missing [8,11) samples [12813,17618)
```

## 编写入选清单

复制示例并沿用全部字段。输入为本地 UTF-8 JSON 文件，最大 4 MiB。帧号和音频样本号都从 0 起算，所有区间均含起点、不含终点。

- version 为 1。edit 标识剪辑版，method 标识认可的渲染方案。每卷都要重复同一组标识。使用代号或摘要字符串，长度 1 至 96，以英文字母或数字开头，之后只可用英文字母、数字、连字符和下划线。
- clip 是绝对放映帧范围。fps 依次填正整数分子、分母，sample_rate 填整数采样率，单位 Hz。数值输入只接收 0 至 2147483647 的整数，每帧至少要对应一个样本。
- reels 至少有一卷，每卷使用不同的 id。frames 填该卷完整帧数。approved 每项按 [放映帧号, 卷内帧号] 填写，排序不限。每卷至少有一对认可帧。卷内编号要计入前后余量。放映帧号不能重复，同一卷的同一源帧也不能复用两次。

## 读懂结果

preview 只列至少两帧连续的放映区间。按 pieces 所列顺序读取卷内区间。切换卷或卷内编号跳变会另起一段。stills 列孤立帧，missing 是 clip 内所有未入选区间。把未认可的草稿填进来会掩盖缺口。

音画共用零点时，用绝对帧号分别计算各个边界。帧号乘采样率和帧率分母，再除以帧率分子，最后才按最近样本取整，恰好一半时向上取。30000/1001 帧/秒、48000 Hz 下，[4,8) 对应 6407 个样本。如果先把每帧样本数取整，就会得到 6408。

返回 0 表示已算出计划，即使仍缺帧也会返回 0。1 表示输入无效，2 表示命令行语法错误。工具只读取清单，结果输出到标准输出，不核验媒体或摘要，不排期也不删除。另行确认原件、参数、原帧率、音频偏移、编码预滚与实际播放效果。

## 版本记录

1.0.0 · 首版支持卷内映射与音频采样边界。
