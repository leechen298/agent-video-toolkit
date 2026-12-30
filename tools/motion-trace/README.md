# Screen motion from tracked points

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

A distant object seems to swing back. Does a nearby landmark reverse with it? Compare the path on screen with the offset from a second point, then inspect how fast the object fills the frame.

## Try the synthetic example

Use Python 3.10+ with the standard library. From the toolkit root, run either command. Input stays unchanged, output goes to the terminal. The script and CSV can also travel together outside this repository.

```sh
python3 -B tools/motion-trace/trace.py tools/motion-trace/example.csv --fps 24
python3 -B tools/motion-trace/trace.py tools/motion-trace/example.csv --fps 24 --json
```

- In `[0, 6)` both points reverse horizontally on steps ending at 3 and 5. The offset keeps increasing by 2 px per frame. The size change peaks at 192 px/s against a median of 48 px/s. Check the sudden enlargement even if relative travel looks even.
- `[6, 8)` is missing. No velocity bridges that interval.
- In `[8, 14)` the screen point keeps going right while its offset changes direction at 11 and 13. The relative horizontal span is just 2 px. Play at delivery size before deciding to damp it.

## Prepare one take

```csv
frame,x,y,ref_x,ref_y,size
0,100,90,50,40,20
1,104,90,52,40,22
```

Export positions from your tracker or project marked 3D points through the actual camera. Use one UTF-8 CSV per target and continuous take. Keep one pixel grid, crop, origin and axis direction. Supply the playback rate as a positive decimal or integer ratio, e.g. `--fps 24000/1001`. For variable frame durations, resample to the delivery clock first.

- `frame` is a strictly increasing nonnegative integer. Keep the original indices. Omit rows when a point is hidden. Never renumber sparse samples as consecutive frames.
- `x,y` are required pixel coordinates. Offscreen projections may be negative. Include `ref_x,ref_y` together to measure a moving landmark or an attachment point.
- `size` is an optional positive length in pixels. Track the same diameter or stable feature throughout. An occluded bounding box can fake a rapid approach.

Use exactly these column names, in any order. Values must be finite, at most 1 billion pixels in magnitude, and frame rates at most 100,000 fps. Empty fields, stray columns, malformed samples or no adjacent pair stop the command with exit code 2. A complete report returns 0, including when reversals appear.

## What the numbers mean

`runs` and `missing` use `[start, stop)` with the end excluded. `isolated` lists single observations without velocity. Only gaps between supplied samples are visible. Each run measures `screen`, optional `reference`, and `relative` (target minus reference). Subtraction removes common translation. Camera roll, zoom, perspective and motion at different depths still affect the offset.

For each adjacent pair, speed is distance in pixels times fps. For size, use the absolute change in pixels times fps. `peak_end` is the final frame of the first fastest step. `signed_peak_px_s` retains growth (+) or shrinkage (−) on that step. `span_x_px` and `span_y_px` give the full range on each axis. In JSON, `extrema_x`, `extrema_y` and size `extrema` give the frame numbers of the first minimum and first maximum, in that order. Compare those frames with a turn to estimate the delay.

`reverse_x`, `reverse_y` and size `reverse` list the first step end in the opposite direction, even after a hold. With `--epsilon 0.25`, changes up to 0.25 px per frame on each axis or size are ignored only when detecting reversals. Check a stationary marker for jitter first. A smooth arc can reverse on one axis. These measurements identify frames to play back and cannot determine intent.

## Changes and checks

1.0.0 adds continuous runs, relative motion, axis reversals and projected size checks.

```sh
python3 -B tests/test_motion_trace.py -v
```
