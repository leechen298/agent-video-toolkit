# Choose a project template

English · [简体中文](project-starter.zh-CN.md) · [日本語](project-starter.ja.md) · [Production guide](../production-guide/README.md)

Run one path at a time from the toolkit root with Python 3.11+. Choose **series** to organize episodes, including a single pilot. Choose **compact** for the small stand-alone video exercise. Each generator needs a new destination. Existing commands without `--layout` still create the compact layout.

## Start a series

```sh
python3 -B templates/new_project.py --layout series ../MySeries
(cd ../MySeries && python3 -B Tools/check.py --json)
```

Read the [series guide](../templates/series-project/README.md) in the copy. One blank shot is registered. Plan at the season, episode and sequence levels. Keep the edit and delivery in the episode, and the draft and release in each shot. You can also copy the entire `templates/series-project/` folder, including hidden files.

## Rehearse without touching your series

```sh
python3 -B templates/series_demo.py --json
```

The two sailboat shots share the same palette. The exercise creates a temporary project, stages a release and rebuilds it in isolation. See [the release instructions](../templates/series-project/FORMAT.md). To watch both shots, append `--preview ../SailboatPreview` using a new directory.

## Compact project with a paper kite

The remaining steps use the [compact example](../templates/video-project/README.md). Its segment and shot layout belongs to this exercise.

### Trace one change

A red paper kite lifts off and glides through a sunset. The artist tests blue paper in the second shot. Before changing a shared material, find the edits that still need the red paper. Run these read-only commands.

```sh
python3 -B templates/video-project/Tools/check.py
python3 -B templates/video-project/Tools/check.py --cache-report
python3 -B templates/video-project/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

| ID | Consumers to preserve |
| --- | --- |
| `sky-v1` | Both released shots and the revision |
| `red-v1` | Both released shots |
| `blue-v1` | Only the second shot in progress |
| `gold-v1` | Held in [the archive](../templates/video-project/Archive/holds.json) even though no shot uses it |

The final command recalculates the 96 original RGB frames at 24 fps and compares the digest with [the locked cut](../templates/video-project/Make/SEQ01/open/Finished/v001/manifest.json). The [measured run](../benchmarks/starter.json) also tested video output. To make your own MP4, work in a separate copy and follow the example's video instructions. FFmpeg with libx264 is optional.

### Preview a release

```sh
python3 -B templates/video-project/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

This lists files for a possible release of the blue version. The approved cut stays pinned to the red version. The inventory lists direct dependencies. Inspect embedded paths, authorizations, active jobs and archive holds before retiring any original. A cache report only counts files and logical bytes.

### Start a blank short

Choose a new destination. These commands create a folder next to the toolkit, enter it and check the initial records. The generator refuses an existing destination.

```sh
python3 -B templates/new_project.py --layout compact ../MyFilm
cd ../MyFilm
python3 -B Tools/check.py
```

1. Read the generated `AGENTS.md`. Record the action, audience, framing, duration and acceptance test in the first shot's `Studio/status.json`.
2. Under `Processing/v001/`, put sources in `Research/`, options in `Plans/` and the selected procedure in `Build/`. Replace the placeholder timeline before work begins.
3. Give each original an ID in `Studio/assets.json` and register software in `Studio/tools.json`. Pin the exact inputs in each version. Keep the public library ID, rights evidence and local location distinct.
4. Leave the approved version alone while testing a change. Check [the manifest fields](../templates/video-project/FORMAT.md) and repeat the recovery test before cleanup.

Use the [first-shot checklist](../templates/START.md) and the [asset ledger](../tools/asset-ledger/README.md) when handing over a project.
