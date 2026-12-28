# 遮挡与接触检查

[English](README.md) · 简体中文 · [日本語](README.ja.md)

在工具库根目录运行，需要 Python 3.10 以上版本。适合检查不透明物体重叠、开口何时露出，以及支撑处是否贴合。脚本读本地采样表，输出 JSON。深度必须实测，不能从成片颜色推断。

## 试跑样例

```sh
python3 -B tools/contact-check/check.py examples/contact-check/probes.csv --depth-epsilon 0.001 --gap-epsilon 0.01
```

在 (20,35)，第 1 帧 A 更近，实际却显示 B。另测的间距为 −0.03，触发穿模提示。第 2 帧深度过近，间距为正。第 4 帧开口本该露出，却仍有 B。参看[六行样例](../../examples/contact-check/probes.csv)。

## 准备 CSV

```csv
frame,x,y,z_a,z_b,visible,expected,gap
0,20,35,1,2,A,A,0
1,20,35,1,2,B,A,-0.03
```

- 原样保留表头。帧号和像素坐标都是非负整数，每组只写一行。各层的时刻、相机、分辨率和像素原点要一致。避开滤波后的边缘。
- 单独渲染 A 和 B。填入同一单位的正线性深度，离相机越远值越大。遮罩外留空。用未滤波的合并编号图填写 visible，取 A、B、empty（空）、other（第三个表面）或 unknown（不明确或半透明）。
- expected 可填计划看到的 A、B 或 empty。例如跟随移动的孔洞逐帧更换采样坐标。只检查深度时留空。
- 仅在应当接触的位置，沿支撑面法线用世界单位实测 gap。正值表示分离，负值表示穿入。不要把两层相机深度相减当作间距。刻意浸没或没有几何测量时留空。

## 读报告

两层深度之差在绝对容差以内，或可见编号为 other、unknown，均标为 unresolved。实际编号与最近层不符记 depth_mismatch。已知编号与预期不符记 unexpected_id。间距另设容差，超出时报告 floating（悬浮）或 penetrating（穿模）。两种容差默认均为零，应分别按实测单位用重复测量校准。

退出码 0 表示处理完成，仍需查看 counts 和 findings。同一行可能有多个标记。输入无效返回 2。检查 frames 和 gap_samples 是否覆盖所需采样。未采样的几何、两次采样之间的动作以及透明遮挡都无法据此验收。水和烟还要在原速下结合透过率与单独渲染的分层复查。
