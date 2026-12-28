# Frame comparison

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [Tests](../../tests/test_frame_compare.py)

Compare matched PNGs before and after an edit. Flag untouched targets and changes to protected areas for visual review.

## Try one frame

Use Python 3 and FFmpeg on PATH. Run from the repository root. This example adds a white rectangle to the left of a black image. Open the printed local path. Expect 640 changed pixels on the left, zero on the right and no alerts.

Choose the HTML report language with `--lang en` (default), `--lang zh` (Simplified Chinese) or `--lang ja` (Japanese). The JSON data is identical in every language.

```sh
(
  set -e
  work=$(mktemp -d)
  ffmpeg -v error -f lavfi -i "color=black:s=320x180" -frames:v 1 "$work/a.png"
  ffmpeg -v error -i "$work/a.png" -vf "drawbox=x=40:y=60:w=32:h=20:color=white:t=fill" "$work/b.png"
  python3 -B tools/frame-compare/compare.py "$work/a.png" "$work/b.png" --out "$work/review" --target 0,0,160,180 --protect 160,0,160,180 --tolerance 2 --lang en
  echo "$work/review/index.html"
)
```

## Match the frames

Lock the camera, timing, resolution and display transform. Supply two local PNGs or two flat directories of identically named PNGs, including case. An optional --baseline takes a repeat render of the original in the same form. The tool sorts filenames and ignores regular non-PNG files. It cannot spot a frame missing from every directory or align shots.

```sh
python3 -B tools/frame-compare/compare.py before after --out review --target 0,0,160,180 --protect 160,0,160,180 --tolerance 2 --baseline repeat
```

## Set review regions

Repeat --target and --protect for independent boxes. Use x,y,width,height in pixels from the top left, starting at zero. With neither option only the whole frame is measured. A pixel counts if its largest absolute RGB channel change exceeds both --tolerance (0–255, default 0) and the corresponding original-to-repeat change. A noisy repeat can hide small edits.

```sh
python3 -B tools/frame-compare/compare.py a.png b.png --out check --target 40,60,32,20 --protect 0,0,40,60 --protect 160,0,160,180
```

## Read the evidence

Open index.html offline for side-by-side RGB previews and the raw absolute difference amplified 4× and clipped at 255. In report.json, target_unchanged counts frames with any target at zero changed pixels. protected_changed counts frames with any protected region above zero. Check the per-frame flags and boxes against the intended edit. Pixel changes alone cannot establish visual quality.

Expand **Slide A/B** below a frame to load its overlay. Drag across the image with a mouse or finger, or press Tab to focus the slider and use the arrow keys. The left side shows the original and the right shows the edit at the same scale. With scripting disabled, the three previews still open at full size.

## Metrics and limits

For each frame, full, targets and protected give changed_pixels out of pixel_count. mae averages absolute differences over all RGB samples and max_delta gives the largest difference, both before thresholds. baseline_max_delta is the largest repeat difference or null. Values use decoded 8-bit RGB codes. There is no profile matching, linear-light or perceptual comparison. Export opaque images with a common background and display transform first.

## When the command stops

Use trusted still PNGs up to 8 bits per channel, 96 MiB, 16,777,216 pixels and 32,768 pixels per side. Choose a new --out directory under an existing parent outside input folders. Missing pairs, different dimensions, corrupt files, transparency, symlinks in the sequence or invalid boxes stop the run with exit code 2. A completed report returns 0 even with alerts.
