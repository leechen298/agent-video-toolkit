# Production guide

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Command line](../guides/cli.md) · [Local test reports](../guides/test-report.md) · [Guide records](handbook.json)

Use the same [blank project](../guides/project-starter.md) for a short film or a series. A short film takes one episode. The sailboat and kite examples demonstrate recovery. This card exercise focuses on timing.

**With the sound off, can a viewer see the receiver grip the card before the giver lets go?** Use this six-second exercise to practice planning, handoff and review. It includes a cut sheet and work order. There is no footage to download. Adapt the timing and roles to your project.

## Run the exercise

Start in the repository root with Python 3.10 or newer. These steps use the standard library.

```sh
python3 avt show production-start
python3 -B examples/production/check_cut.py examples/production/cut.json
python3 -B examples/production/test_cut.py -v
```

The [cut sheet](../examples/production/cut.json) places a wide view before a close view of two hands. Its 144 frames at 24 fps span six seconds. Each shot renders 78 frames, of which 72 reach the edit. The wide shot has 6 extra frames at the end and the hand close-up has 6 at the start.

| What happens | Edit frame | Frame in `hands` | Source frame including the leading handle | Sample offset at 48 kHz |
|---|---:|---:|---:|---:|
| First contact | 84 | 12 | 18 | 168000 |
| Grip is secure | 88 | 16 | 22 | 176000 |
| Giver lets go | 96 | 24 | 30 | 192000 |

Frames and sample offsets start at zero. Each range includes its start and excludes its end. The [checker](../examples/production/check_cut.py) accepts one continuous, fixed-rate track. It converts absolute boundaries to the nearest sample, rounding halves up. It checks the planned timing only. Scrub actual picture and sound separately.

Try a deliberate mistake in a copy. Move `touch` in `hands` to 71. Run the checker on that copy. It should reject the event because the shot starts at 72. Restore 84 and rerun.

## Follow a change through the crew

Copy the [handoff sheet](../examples/production/handoff.json) into your production workspace. Change the edit and shot IDs, assign a maker and reviewer and mark what the maker can touch. Edit only the finger poses in `[84,96)`. Preserve the release pose at frame 96. Preview `[66,108)` across both shots. Keep the decision pending until someone sees that cut. Replace the symbolic prop and pose references with your own versioned inputs.

On a POSIX host with directory file descriptors and `O_NOFOLLOW`, try the [asset ledger](../tools/asset-ledger/manifest.schema.json) from the same checkout.

```sh
python3 -B tools/asset-ledger/asset_ledger.py examples/production/ledger.json --impact grip-brief
python3 -B tools/asset-ledger/asset_ledger.py examples/production/ledger.json --impact cut
```

The [sample ledger](../examples/production/ledger.json) checks the bytes and SHA-256 of the cut sheet and handoff sheet only. The two shots and the review cut are planned consumers. A change to `grip-brief` reaches `hands` and then `review`. Replacing `cut` also reaches `wide`. The rights review covers the exercise text only. The planned work has no approval.

Keep one [source review sheet](../examples/production/source-review.json) per asset or revision. Match its `asset_id` to the ledger `id`. Record terms, intended uses and the actual credit as delivered. Give bundled components with different terms separate IDs. Leave unknown decisions pending. This optional worksheet sits beside the ledger and gets a human review.

For a real inventory, give each original a stable ID and keep separate links to sources and terms. Pin each converted copy or proxy to its parent. Add dependencies for shots, caches and deliverables. Review the bytes and digest of each new revision before pinning it. A match can indicate a duplicate. Inspect all uses and rights before consolidating files. Keep production manifests outside the public library.

## Choose the next decision

In the offline site, open the production guides and start at `production-start`. Run `python3 avt show` followed by any ID in the table. English is the default (`--lang en`). Use `--lang zh` for Simplified Chinese or `--lang ja` for Japanese. Each chapter links to its neighbors, tools or supporting evidence.

| Step | Guide ID | What to bring to review |
|---|---|---|
| 01 | `production-start` | One action a viewer can describe |
| 02 | `production-clock` | A cut sheet and shared event positions |
| 03 | `production-research` | Two comparable trials, findings and a fallback |
| 04 | `production-assets` | Source, use, credits and an import check |
| 05 | `production-dependencies` | Original, proxy and affected shot list |
| 06 | `production-team` | Owner, changes allowed, protected frames |
| 07 | `production-motion` | A muted preview through the cut |
| 08 | `production-render` | Difficult frames, storage estimate and restart test |
| 09 | `production-sound` | Stems, language mixes and subtitle plan |
| 10 | `production-review` | A note tied to an event and edit version |
| 11 | `production-qc` | File checks and actual playback observations |
| 12 | `production-archive` | A restored shot and a reviewed retention list |
| 13 | `production-report` | A reproducible result with cleared inputs and limits |
| 14 | `long-take` | Trace motion, isolate a visual seam and protect the original sound |

## Repair a continuous shot

Run the four short checks from the repository root or open the [lettering demo](../examples/stroke-flow/index.html) offline. The practice inputs are synthetic.

```sh
python3 avt show long-take --lang en
```

To share this chapter by itself, run the [export example](../examples/long-take/export.py) from a reviewed checkout with Python 3.11+. Choose a new ZIP name. Extract it and open `index.html`. It includes three languages, four tools with tests and the lettering demo. External data stays at the source. Inspect the package before sharing.

```sh
python3 -B examples/long-take/export.py long-take-kit.zip
```

## Use the guide with an agent

```sh
python3 avt search --kind guide --json
python3 avt related production-dependencies --json
python3 avt show production-qc --json
```

The JSON results keep all three languages. Read the evidence for each ID and check the proposed commands against the task scope. Keep production paths, budgets and sign-off local. The [two-second media demo](../examples/media/demo.py) uses FFmpeg and FFprobe in a temporary folder. It tests track packaging and timing independently of this six-second planning exercise.
