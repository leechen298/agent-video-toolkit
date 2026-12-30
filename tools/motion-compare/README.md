# Native-speed motion comparison

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[1.0.0](compare.py) · [test_motion_compare.py](../../tests/test_motion_compare.py)

Stack matching clips with the reference above the candidate. Check luma and warm highlights in both sources and in the encoded result.

## Match the two sources

Use Python 3 and FFmpeg with ffprobe and libx264. Prepare local MP4 or MOV clips of the same length, frame rate and size with one progressive video track, square pixels and limited-range BT.709 yuv420p tags. Each frame must occupy a fixed integer number of ticks starting at zero. Align the action and camera first.

Use trusted, finished clips with rotation baked in. Inputs can have audio. Output excludes audio, subtitle tracks and chapters. With no bounds the full clip is used. --end is exclusive. Keep the parent directory present. Use short clips for review because every frame is probed and the clips are decoded several times. An exact clock can still contain repeated pictures or mismatched action. The lossy stack doubles the height, so check delivery devices separately.

## Try a synthetic change

From the repository root, run the example below. It creates two temporary 60 fps clips and prints the path to a silent 64 × 96 H.264 file. The lower patch turns orange on frame 12. First watch at normal speed, then step through frames 11 and 12.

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

## Export a silent comparison

Use a new directory. This example includes frames 0 through 23. Specify even x, y, width and height in one panel, starting at the top left. The tool checks decoded frame counts and timestamps for both inputs and comparison.mp4.

```sh
python3 -B tools/motion-compare/compare.py before.mp4 after.mp4 --start 0 --end 24 --roi 8,8,32,24 --out review
```

## Read the report

The fixed patch stays in screen space. In report.json, frames maps zero-based source indices to output indices. Compare before with top and after with bottom. Those pairs measure each source against its decoded panel. A stable median can still hide a flash. For this example the bottom patch changes from 0 to 1 in warm_fraction and the median over time is 0.5. No frame needs to have half coverage.

lower_median_y uses the lower middle 8-bit limited-range Y code. warm_fraction counts pixels meeting both cutoffs, divided by patch area. min_unclipped_r_prime_minus_b_prime sets the threshold for R′ − B′, which uses the unclipped BT.709 difference in full-range code units with shared chroma per 2 × 2 block. medians takes the temporal median of each statistic, averaging the two middle values for even lengths. Adjust --min-y and --min-rb in 0–255.

## Isolate a loss of visible highlights

In report.json compare before with after to see source changes. Compare after with bottom to check encoding. The sample mask for the synthetic chart requires Y ≥ 128 and R′ − B′ ≥ 64. Tune both thresholds on a reference. Check 1× playback for flicker, exposure changes and occlusion. Coverage alone cannot identify temperature or surface material.

```sh
python3 -B tests/test_motion_compare.py -v
```
