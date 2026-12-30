# 原速视频对照

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[1.0.0](compare.py) · [test_motion_compare.py](../../tests/test_motion_compare.py)

原版在上，候选在下，同步原速播放。对照两支源片和编码后的画面，检查局部亮度和暖亮区域。

## 匹配两支源片

需要 Python 3 和带 ffprobe、libx264 的 FFmpeg。使用等帧数、同帧率、同尺寸的本地 MP4 或 MOV。仅含一条逐行视频流，方形像素，标记为 BT.709 限幅 yuv420p。时间戳从零开始，每帧占固定整数个时基单位。先对齐动作和机位。

使用可信的已完成素材，预先应用旋转。输入可以含音轨，输出排除音轨、字幕轨和章节。默认取全片，--end 所指的帧不计入。输出父目录须存在。工具逐帧探测且多次解码，建议用短片。时间戳正确也可能有重复画面或动作错位。对照片有损压缩且高度加倍，另查播放设备兼容性。

## 用合成素材试跑

在仓库根目录执行。示例在临时目录生成两支 60 fps 短片，打印静音 64 × 96 H.264 文件的路径。下栏色块从第 12 帧变为橙色。先看原速，再逐帧看第 11、12 帧。

```sh
(
  set -e
  work=$(mktemp -d)
  tags="setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
  for version in before after; do
    vf=null
    if [ "$version" = after ]; then
      vf="drawbox=x=8:y=8:w=32:h=24:color=orange:t=fill:enable='gte(n,12)'"
    fi
    ffmpeg -nostdin -n -v error -f lavfi -i color=black:s=64x48:r=60 -vf "$vf,$tags" -frames:v 24 -c:v libx264 -threads 1 -pix_fmt yuv420p "$work/$version.mp4"
  done
  python3 -B tools/motion-compare/compare.py "$work/before.mp4" "$work/after.mp4" --start 0 --end 24 --roi 8,8,32,24 --out "$work/review"
)
```

## 导出静音对照

使用新目录。示例截取第 0 到 23 帧。按单幅左上角为原点指定 x、y、宽、高，四项均用偶数。工具逐帧检查两支输入与 comparison.mp4 的解码帧数和时间戳。

```sh
python3 -B tools/motion-compare/compare.py before.mp4 after.mp4 --start 0 --end 24 --roi 8,8,32,24 --out review
```

## 读懂报告

取样框固定在画面上。report.json 的 frames 给出源片与输出的零基帧序号。分别比较 before 和 top、after 和 bottom，可以看到每一支源片与对应成片解码后的差异。中位数稳定也可能漏掉闪烁。示例中下栏的 warm_fraction 从 0 跳到 1，跨帧中位数为 0.5，即使没有任何一帧正好覆盖一半。

lower_median_y 对 8 位限幅 Y 码值取中位数，偶数样本取中间较小值。warm_fraction 是同时达到两项阈值的像素数除以框内总像素数。min_unclipped_r_prime_minus_b_prime 为 R′ − B′ 的阈值。该差值按 BT.709 以全幅码值计算，通道不裁切，每 2 × 2 像素共享色度。medians 对各指标沿时间取中位数，偶数帧时取中间两值的平均数。--min-y 和 --min-rb 可在 0–255 之间调整。

## 定位暖亮区域减少的环节

在 report.json 里对比 before 和 after 看源片变化，对比 after 和 bottom 查编码影响。合成色卡的默认暖亮区域同时满足 Y ≥ 128 和 R′ − B′ ≥ 64。根据基准画面调整两项阈值。用原速检查闪烁、曝光和遮挡。仅凭占比无法判断温度或表面材质。

```sh
python3 -B tests/test_motion_compare.py -v
```
