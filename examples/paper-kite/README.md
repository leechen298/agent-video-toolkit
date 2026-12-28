# Learn release and recovery with a paper kite

[简体中文](README.zh-CN.md) · [Production rules](Rules/Production.md) · [Manifest fields](FORMAT.md)

This is a practice project with fictional approvals (`example: true`). To start your own film, use the blank project from the toolkit.

A red kite lifts off in the first shot and glides past the sunset in the second. A red cut is ready. Try blue paper in the second shot while keeping the original cut reproducible.

## See who uses each asset

Copy this example directory and run the following from the copy. The checks and raw frame exercise require only Python 3.11+.

```sh
python3 -B Tools/check.py
python3 -B Tools/check.py --cache-report
python3 -B Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

These read-only commands list direct consumers, measure draft caches in files and logical bytes, then recompute and check all 96 raw RGB frames from the two released recipes.

| Material | Declared use |
| --- | --- |
| `sky-v1` | Both releases and the second shot's revision share the same sky. |
| `red-v1` | Both released shots still need red paper. |
| `blue-v1` | Only the revision uses blue paper. Review its use if that draft is retired. |
| `gold-v1` | No shot uses it. An [archive hold](Archive/holds.json) protects it. |

## Watch the result

With FFmpeg, libx264 and a local volume supporting hard links, make two silent MP4 files. The script refuses to replace an existing output.

```sh
python3 -B Tools/kite_v1.py Make/SEQ01/open/Finished/v001 --write
python3 -B Tools/kite_v1.py Make/SEQ01/open/Shots/drift/Processing/v002 --write
```

Open `Make/SEQ01/open/Finished/v001/Output/movie.mp4` for four seconds at 320×180 and 24 fps. The draft's `Output/movie.mp4` shows only the last two seconds. Compare the [released](Make/SEQ01/open/Shots/drift/Finished/v001/Build/recipe.json) and [draft](Make/SEQ01/open/Shots/drift/Processing/v002/Build/recipe.json) recipes. They share a path and use different paper. The [assembly](Make/SEQ01/open/Finished/v001/manifest.json) still pins the red v001 pair.

Every report is marked as an exercise. The repository ships text only. MP4 bytes may vary across encoders. Verification covers uncompressed RGB frames.

## Find each record

```text
Materials/                           One original per material version
Studio/                              Project, asset and tool registries
Tools/                               Read-only inspector and example renderer
Archive/                             Holds, receipts and recovery notes
Make/SEQ01/open/                     Segment with an ordered cut
├── Studio/status.json               Current intent, selection and feedback
├── Finished/v001/                   Released assembly and delivery location
├── Processing/                      No new segment cut under review
└── Shots/
    ├── lift/                        First shot
    └── drift/                       Second shot
        ├── Studio/status.json
        ├── Finished/v001/            Recipe, three manifests, report and output
        └── Processing/v002/
            ├── manifest.json        Format, frames, version and destination
            ├── assets.json          Pinned material versions and digests
            ├── tools.json           Build entry point, version and digests
            ├── Build/               Effective settings, project and steps
            ├── Research/            Working references
            ├── Plans/               Current production plan
            ├── Experiments/         Trials and comparison notes
            ├── Cache/
            │   ├── Simulation/      Reproducible simulations
            │   ├── Renders/         Intermediate frames
            │   └── Proxies/         Low-resolution proxies
            ├── Previews/            Rough cuts
            ├── Logs/                Run logs
            ├── Reports/             Tests and release record
            └── Output/              Candidate deliverables
```

## Rehearse a release

Run these in your copy. The first command lists the selection. The second prepares a fresh tree for the blue shot. Both the red release and the draft stay intact.

```sh
python3 -B Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
python3 -B Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002 --to ../review-drift
```

In `../review-drift/Make/SEQ01/open/Shots/drift/Finished/v002/` you should find five files. They contain the recipe, three manifests and a review record. The [example record](Make/SEQ01/open/Shots/drift/Processing/v002/Reports/release.json) omits the video for a missing-output exercise. Copy the example's `Materials/` and `Tools/` into the review root. Run this command from that root.

```sh
python3 -B Tools/kite_v1.py Make/SEQ01/open/Shots/drift/Finished/v002
```

Expect 48 verified frames. Real productions must list the approved primary output and any required viewing copy. See the [release steps](FORMAT.md).

## Move to your own production

Run the toolkit's `templates/new_project.py` for a clean project with one episode, a first shot, a file organization guide and an optional inspector. The fictional history, sample renderer, palettes and releases stay behind.

Obtain sign-off and rehearse a clean rebuild before recording a release. Recovery needs the recipe, pinned child versions, source materials, tools and environment. Back up all of them. Once verified and authorized, retire only the corresponding draft. Keep parallel work intact.

The checker reads declared references. It cannot discover all embedded links, running jobs or backup state. Deleting Processing can discard unique work. Start with `--cache-report`, verify idle jobs and prove reproducibility. The report deletes nothing. Logical bytes may differ from space actually reclaimed.
