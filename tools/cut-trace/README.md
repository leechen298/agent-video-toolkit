# Trace review notes to source frames

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

Use Python 3.10+ from the repository root. Keep the sibling video-review folder with this tool. It reads only the review JSON and the CSV you name.

## Try the example

```sh
python3 -B tools/cut-trace/trace.py examples/video-review/review.json examples/cut-trace/ranges.csv
python3 -B tools/cut-trace/trace.py examples/video-review/review.json examples/cut-trace/ranges.csv --expect-look glaze
```

The first command prints JSON. The second intentionally returns 1. Frame 24 uses insert frame 6 with glaze. Frame 71 uses plate frame 79 with base. The look reverts at 44 before the source changes at 48.

## Prepare a cut list

Export avt-review/1 from [Frame review](../video-review/README.md). Confirm the same edit and rate independently. Use UTF-8 CSV up to 4 MiB. Copy this header exactly.

```csv
start,end,source,first,look,fps_num,fps_den
0,24,plate,8,base,24000,1001
24,44,insert,6,glaze,24000,1001
44,48,insert,26,base,24000,1001
48,72,plate,56,base,24000,1001
```

Use contiguous zero-based [start,end) ranges for the entire edit. first is the source frame at start, including handles. Split at every source or look change. Labels start with an ASCII letter or digit and allow letters, digits, _ and - up to 64 characters. Use neutral aliases. Numeric fields take 1–10 unsigned digits. The final two fields give the frame rate as a fraction.

## Interpret the report

notes uses the requested frame and zero-based note index. check lists the two frames across each boundary. For the same source, source_step of 1 means continuous, 0 repeats, larger values skip ahead and negative values go back. A source change yields null. Check the actual cut before judging a hold or a jump.

Exit 0 means processed, 1 means a note missed --expect-look and 2 means invalid input. Without a requested look or with no notes, 0 gives no evidence of coverage. Only unit-speed single-source spans are supported. Check dissolves, retiming, clip hashes and actual image changes separately.

```sh
python3 -B -m unittest discover -s tests -p test_cut_trace.py -v
```

## Find the next check

Use these IDs in the library or run the example below. The recipes describe trials. Open the related benchmarks for the conditions actually tested.

```sh
python3 -B avt search "shot revision" --kind recipe --lang en
```

| Symptom | Recipe IDs |
| --- | --- |
| Stills and motion disagree | `motion-review-loop` · `motion-false-alarms` |
| Melt looks solid, fragments repeat | `crater-uplift` · `melt-visibility` · `fragment-silhouettes` |
| Clouds pop in or a ridge shows a seam | `cloud-entry` · `ridge-haze` · `plume-overturn` |
| Repeated crowns and facades | `forest-fire-occlusion` · `settlement-repetition` |
| A second impact leaves no spray | `water-recontact` · `visibility-accounting` |
| Batches differ or spend too long waiting | `repeat-render-isolation` · `render-admission-order` |
| Another editor needs to resume or rebuild | `revision-handoff` · `archive-rebuild-map` |

## Material and lighting failures

Follow the IDs in the full library or the offline guide. Look for the rejected variant, the controlled comparison and the remaining uncertainty.

| Symptom | Entries |
| --- | --- |
| Hot cracks merge into a gold sheet | `melt-root` · `glint-zones` · `emission-bridges` · `basalt-reference` |
| Glossy paint, dark glass or a black opening | `canopy-reflection` · `imported-dark-glass` · `intake-contrast` · `emitter-overwrite` |
| The wrong part of a building changed | `roof-target` · `window-span` · `wood-reveal` |
| Highlights run across the sea or jump on restart | `sunglint-breakup` · `glow-on-water` · `reflection-restart` · `crest-rejection` |
| Cloud shadows, trees and haze | `cloud-shadow-receiver` · `foliage-light-trial` · `snow-leaf` · `ridge-path` |
| Shimmer and misleading measurements | `glint-footprint` · `compression-pulse` · `sample-interval` · `finish-controls` |

Run the synthetic exercises from either root. A failed verdict applies to the proposed shortcut.

```sh
python3 -B examples/finish-controls/demo.py
```

Only in the full repository, use a new output directory to rebuild the offline guide and ZIP.

```sh
python3 -B scripts/shot_revision_pack.py --out output/shot-review-new
```
