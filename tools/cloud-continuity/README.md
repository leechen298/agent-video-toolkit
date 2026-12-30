# Cloud continuity

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Sample](demo.csv)

A cloud bank becomes obvious only when the camera gets close. Did it brighten in a single frame, fade in over several frames, or merely gain detail? Check a tracked region before and after the edit. The command reads paired measurements and lists frames for visual review.

## Try the offline sample

Use Python 3.10 or later from the toolkit root. The script uses the standard library, reads local CSV and writes to standard output.

```sh
python3 -B tools/cloud-continuity/check.py --demo
python3 -B tools/cloud-continuity/check.py tools/cloud-continuity/demo.csv --window 8 --step 4 --ramp 6 --json
```

In the synthetic example the original gains 8 codes between frames 0 and 8, then drops 8 codes between frames 11 and 12. The revision is flat. Three overlapping windows flag the same rise. Play the whole interval, including a few frames on either side of a change.

## Prepare a track

1. Match camera, exposure, shutter, playback clock, output transform, range and resolution. For a moving camera, project a fixed grid on a cloud layer into each image. Use the same points in both versions. For moving clouds, follow the same material or describe the measurement as a fixed-location sample.
2. Keep only points visible throughout this interval. Split at occlusions or cuts. Do a separate run on nearby clear ground or water to check for changes in lighting, grade or reflections. Use a separate height for each cloud layer.
3. Measure mean 8-bit luma code at those points in each frame. Provide a UTF-8 CSV with exactly the header below. The script takes precomputed means. Image decoding, projection and tracking are left to your pipeline.

```csv
frame,before,after
20,74.25,78
21,75,78.125
22,76,78
23,76.875,78
```

Use nonnegative integer frame numbers with no skips, repeats or reordering. Means must be finite and in [0,255]. The four-row excerpt works with `--window 3`. With the default window supply at least nine samples.

## Read the report

The checker measures `before`, `after` and the signed difference `after_minus_before`. A common exposure change can remain visible in both tracks and disappear in the difference. A constant offset can also disappear from the change metrics.

- `step_count` counts adjacent changes with absolute size at least `--step` (default 4 codes). `max_step` includes the largest adjacent change even below threshold.
- `ramp_windows` counts sliding windows of `--window` intervals (default 8, allowed 3–600). A window spans one more sample than intervals. Absolute net change must reach `--ramp` (default 6 codes) and at least 80% of total absolute change. Every step must stay below the step threshold and at most twice the absolute net change divided by the window length. This rejects isolated jumps and strong oscillation. Both thresholds must be positive and finite.
- `strongest_ramp` identifies the largest qualifying net change, or null. Both maxima use absolute size, keep the first tie and report signed delta with inclusive frame endpoints.

Adjust the window to the expected fade length at delivery frame rate. Calibrate thresholds using an unchanged repeat render. One window length can miss a slower transition. A stable mean can hide displaced detail, and intentional lighting changes may trigger alerts. Review the original motion and shadows at speed.

Exit 0 means the report completed, including with alerts. Exit 2 indicates an input or option error. No reports are saved automatically.

## Test and history

```sh
python3 -B -m unittest discover -s tests -p 'test_cloud_continuity.py'
```

1.0.0 adds paired luma tracks, step and ramp checks, a synthetic sample and JSON output.
