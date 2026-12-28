# Start a project

English · [简体中文](project-starter.zh-CN.md) · [日本語](project-starter.ja.md) · [Production guide](../production-guide/README.md)

Extract `video-project.zip` outside the toolkit. Rename and open the folder containing `AGENTS.md`, `Make/` and `Studio/`. Follow `START-HERE.html` to make the first preview without Python.

## From the full toolkit

Copy the entire `templates/video-project/` folder including hidden files outside the toolkit. Alternatively, run this from the toolkit root with Python 3.11+ and a new destination.

```sh
python3 -B templates/new_project.py ../MyFilm
(cd ../MyFilm && python3 -B Tools/check.py --json)
```

Open your copy and follow the [project guide](../templates/video-project/README.md). Start with one episode, one sequence and one shot. A short film uses that episode. Add shots or episodes as needed. Keep edits and deliveries in the episode, drafts and releases in each shot.

## Rehearse recovery from the toolkit root

```sh
python3 -B examples/series_demo.py --json
```

The two sailboat shots share the same palette. The exercise creates a temporary project, stages a release and rebuilds it in isolation. See [the release instructions](../templates/video-project/FORMAT.md). To watch both shots, append `--preview ../SailboatPreview` using a new directory.

## Independent paper kite example

The [kite example](../examples/paper-kite/README.md) has its own folder structure. Run these checks from the toolkit root.

### Trace one change

A red paper kite lifts off and glides through a sunset. The artist tests blue paper in the second shot. Before changing a shared material, find the edits that still need the red paper. Run these read-only commands.

```sh
python3 -B examples/paper-kite/Tools/check.py
python3 -B examples/paper-kite/Tools/check.py --cache-report
python3 -B examples/paper-kite/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

| ID | Consumers to preserve |
| --- | --- |
| `sky-v1` | Both released shots and the revision |
| `red-v1` | Both released shots |
| `blue-v1` | Only the second shot in progress |
| `gold-v1` | Held in [the archive](../examples/paper-kite/Archive/holds.json) even though no shot uses it |

The final command recalculates the 96 original RGB frames at 24 fps and compares the digest with [the locked cut](../examples/paper-kite/Make/SEQ01/open/Finished/v001/manifest.json). The [measured run](../benchmarks/starter.json) also tested video output. To make your own MP4, work in a separate copy and follow the example's video instructions. FFmpeg with libx264 is optional.

### Preview a release

```sh
python3 -B examples/paper-kite/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

This lists files for a possible release of the blue version. The approved cut stays pinned to the red version. The inventory lists direct dependencies. Inspect embedded paths, authorizations, active jobs and archive holds before retiring any original. A cache report only counts files and logical bytes.
