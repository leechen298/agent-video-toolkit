# Start an animated series

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**[Make a five-second preview with Codex](START-HERE.md)** or double-click `START-HERE.html` in your copy. The guide starts with a new computer and includes software setup, revisions, delivery and recovery.

Open your extracted, renamed project directly in Codex. If starting from the toolkit, copy the **entire blank folder** including hidden files or use `--layout series`. Work outside the toolkit. Fill in [the creative brief](Design/Brief.md) and [episode one’s script](Make/S01/EP001/Studio/script.md) in your own project. The first shot is in planning and has no approved version.

## Optional library access

The full generator saves a local path and catalog fingerprint in `Studio/toolkit.local.json`. Git ignores it. Exclude it when sharing a copy. The ZIP starts unlinked. Ask Codex to check or reconnect a moved toolkit after reviewing the new location and version. Catalog access is read-only. You can work without it. A new link leaves locked inputs and tools intact.

With Python 3.11+, run `python3 -B Tools/toolkit.py status` in this project. Replace `status` with `link "PATH"` to connect or reconnect using the full folder containing `avt`, `search TERM` to search, `show ID` to open a record, or `unlink` to remove only the local link. Replace PATH, TERM and ID with your own values.

## Check the copy

Run from the copied project root with Python 3.11 or later. Check `AGENTS.md` and set the title in [the project register](Studio/project.json). No package installation or connection to the toolkit is required.

```sh
python3 -B Tools/check.py
python3 -B Tools/check.py --json
```

Read `incomplete` and `versions.Finished` in the JSON report. The first shot should still be planning. Before handoff also run `python3 -B Tools/check.py --require-outputs`. It checks files for registered releases. Review and a rebuild rehearsal remain separate.

## Where each decision belongs

| Level | Responsibility | Open |
|---|---|---|
| Project | Story, style, assets and tool versions | [Design](Design/) · [Materials](Materials/AGENTS.md) · [Studio](Studio/) |
| Season | Dramatic arc and cross-episode continuity | [S01](Make/S01/) · [Notes](Make/S01/Studio/) |
| Episode | Script, storyboard, production, continuity, edit and delivery | [EP001](Make/S01/EP001/) · [Notes](Make/S01/EP001/Studio/) · [Editing](Make/S01/EP001/Editing/) · [Delivery](Make/S01/EP001/Delivery/) |
| Sequence | A connected action that can span several locations | [SQ010](Make/S01/EP001/Sequences/SQ010/) · [Layout](Make/S01/EP001/Sequences/SQ010/Studio/layout.md) |
| Shot | A single camera view, its intent and joins | [SH0010](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/) · [Brief](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Studio/brief.md) |

Read the parent rules on the way down. Each level has `AGENTS.md` for exceptions, `README.md` for intent and acceptance and `Studio/status.json` for progress. A blank file adds no instructions. Keep the edit project, timeline, audio, subtitles and color in the episode’s `Editing/`. Only a shot owns [work in progress](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/) and [releases](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Finished/).

## Add shots and episodes

The first command adds a second shot to episode one. The second creates episode two and its first sequence and shot. Run only the commands you need, once, in your copy. The full ID allows the same shot number in another episode. Existing shots are never overwritten.

```sh
python3 -B Tools/add_shot.py S01_EP001_SQ010_SH0020
python3 -B Tools/add_shot.py S01_EP002_SQ010_SH0010
python3 -B Tools/check.py
```

If adding a shot is interrupted and `Studio/.add_shot.pending` remains, first check for an active writer. Compare the pending list with `Studio/project.json` and the actual folders before resolving it manually. Never overwrite a live register.

## Start, resume and hand over

1. **Start** with the [episode and sequence](Rules/Production.md). [Research](Rules/Research.md) existing methods, sources and limits. Write a [shot plan](Rules/ShotPlanning.md), compare a small sample and review a low-cost preview of the entire shot with both joins.
2. **Resume** from the status, plan and last checkpoint. Revisit only new problems. [Create a revision](Rules/Revision.md) to change an approved shot.
3. **Review** the actual result using [frame-specific notes](Rules/Review.md). Keep the working method, dependencies, acceptance record and approved outputs together. Follow [the manifest and recovery guide](FORMAT.md) before adopting a cut.
4. **Before cleanup** check [holds](Archive/README.md), shared inputs, ongoing work and [storage rules](Rules/Storage.md). The checker never authorizes removal. Keep a separate backup of deliveries. Git ignores rendered output.
