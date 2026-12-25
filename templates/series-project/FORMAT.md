# Shot files and release recovery

English · [简体中文](FORMAT.zh-CN.md) · [日本語](FORMAT.ja.md)

[Start here](README.md) · [Production rules](Rules/Production.md) · [Asset intake](Materials/AGENTS.md)

## Pin the inputs

Use UTF-8 JSON, project-relative paths with `/`, regular files and lowercase SHA-256 of the actual bytes. Give each revision its own ID and path. For a change, register a new revision and repin the working shot. Keep the version used by earlier releases intact.

Choose machine IDs using `[A-Za-z0-9][A-Za-z0-9._-]*`. Leave titles and notes in your production language. Assets, versions and edit nodes share an ID space in exports. For example, use `sky-v1` for the first sky and `sky-v2` for the revision.

1. [Studio/assets.json](Studio/assets.json) is a list. Each row has `id`, `version` (string), `path` under `Materials/<category>/<version-folder>/`, `bytes`, `sha256`, `kind` and `depends_on`. An `original` has an empty list. A `derived` item names all direct inputs by ID. Document both `source` and `rights` as objects with `status` set to `reviewed` and a factual `note` after review. Only mark `rebuildable: true` after a successful rebuild.

2. [Studio/tools.json](Studio/tools.json) maps each tool ID to `id`, `version`, `path`, `sha256`, `helpers` (path to digest map), `environment` (nonempty object with runtime versions) and `command` (for human review). Place trusted scripts and helpers under `Tools/`. Document external software separately. The package does not install it.

3. Inside `Processing/v001/`, copy the tool rows you use to `tools.json` under their IDs. In `assets.json` map each required ID, including every upstream input, to its exact `version`, `path`, `sha256` and `depends_on`. At least one tool and one asset are required for a ready version.

## From plan to review

Keep only the effective recipe, parameters and editable sources in `Build/`. Leave experiments, logs and caches outside it. In `manifest.json` set positive `frames`, `fps` as a rational pair, `size` as width and height, `children` to an empty list and `output` to the chosen `Output/` file. Complete `decision`, `steps` and `acceptance` in `Build/recipe.json` before setting `state` to `ready`.

```sh
shot=Make/S01/EP001/Sequences/SQ010/Shots/SH0010
draft=$shot/Processing/v001
python3 -B Tools/check.py --locks "$draft"
```

After actual sign-off, create `Reports/release.json` inside the draft. Use the returned `locks` object unchanged, `review` set to `approved`, `approval_ref` pointing to the decision and `outputs` mapping only the reviewed `Output/...` paths to their hashes. Keep that decision separately. A checksum verifies bytes. Human review establishes approval.

## Rehearse recovery

First preview the file list and keep the trusted `report_sha256` outside the rehearsal. Stage to a **new sibling directory**. Run these commands in the same shell. Use a different destination if `Review` already exists.

```sh
python3 -B Tools/stage_release.py "$draft"
python3 -B Tools/stage_release.py "$draft" --to ../Review
(cd ../Review && python3 -B Tools/verify_release.py "$shot/Finished/v001")
```

Add `--report-sha256` followed by the trusted digest to verify against your separate record. For a rebuild test use an isolated copy without the output. Verify with `--inputs-only`, review the code and environment, then rebuild from the released recipe using only the staged files. Run full verification again and inspect the result in motion. A mismatch requires investigation. Never change a lock to hide it.

Keep each rehearsal to one shot. Store notes, logs and digests outside. Unlisted files, including `.DS_Store`, fail verification. `--inputs-only` allows a missing delivery file or directory. Any outputs still present must match. A build should create a missing output directory and refuse to replace existing files.

## Adopt and retain

When approved, bring only the checked `Finished/v001/` back under its shot without overwriting any version. Add `v001` to the shot’s `Studio/status.json` list `Finished` and set `selected` if chosen. Keep working versions registered while they exist. Pin each episode edit to its exact shot version. A minimal track inside `Editing/timeline.json`’s `tracks` array looks like this.

```json
{"id":"picture","clips":[{"unit":"S01_EP001_SQ010_SH0010","version":"v001"}]}
```

```sh
python3 -B Tools/check.py --json
python3 -B Tools/check.py --require-outputs --json
python3 -B Tools/check.py --cache-report
```

Inspect `incomplete` even when `ok` is true. Ordinary inventory permits missing releases for recovery. `--require-outputs` checks every registered Finished output, even alternates. An empty project also passes, so check `versions.Finished` against the intended cut. Neither check proves that a scene can be rebuilt.

### Account for editing inputs

Work inside the episode’s `Editing/`. Check the actual edit for dependencies, including music, dialogue, sound effects, captions, fonts, color transforms and external media. Record every additional asset and its upstream inputs in `assets.json` using the shot pin format. Use `{}` only after confirming that the edit uses no extra assets. Copy any registered tool rows from `Studio/tools.json` to the optional `tools.json`. Keep editable sources under `Project/`. Check embedded and external links manually.

From the project root, run `python3 -B Tools/check.py --edit-locks S01_EP001` for a read-only proposal. Review the paths, hashes and references. Keep open questions as text in the `unresolved` list. Save the checked record to `Editing/inventory.json` for this episode. Never redirect the command to that file. It reads the previous record to preserve open questions. Recheck after any change. The inventory covers the timeline, declarations and non-cache inputs, excluding the inventory itself, blank instruction files and placeholder markers. Keep only replaceable cache files in the top-level `Editing/Cache/`.

Only a new, empty edit may use `{"state":"unstarted"}`. A missing record, an added, removed, renamed or changed input, or an unresolved link can put the episode in `pending_edits` even when `ok` is true. Any pending edit pauses shared asset suggestions for the entire project. The ledger still shows known users and protects otherwise unused inputs under `Archive.pending-edits`. `--require-outputs` checks shot releases. Verify the episode delivery separately.

[Holds](Archive/holds.json) protect inputs and their dependencies. Only unreferenced derivatives explicitly marked rebuildable reach `review_candidates`. Embedded references and running jobs need manual checks. Unpinning one shot never deletes a file. Cleanup requires separate authorization. For a registered asset list, `--ledger` exports a read-only dependency view for the toolkit’s `asset-ledger` at this project root.

## Recover a stored shot

If a draft is gone, start at its surviving `Finished` version. Keep the pinned `Materials/` and `Tools/` at their recorded paths. Use a fresh sibling directory. In the commands below set `REVIEW_SHA256` from the trusted record you saved during review.

```sh
shot=Make/S01/EP001/Sequences/SQ010/Shots/SH0010
release=$shot/Finished/v001
python3 -B Tools/stage_release.py "$release" --inputs-only --to ../Restore --report-sha256 "$REVIEW_SHA256"
(cd ../Restore && python3 -B Tools/verify_release.py "$release" --inputs-only --report-sha256 "$REVIEW_SHA256")
```

Only reviewed inputs are staged. Check `Build/recipe.json` and the locked tool configuration before running your own rebuild inside `Restore`. The verifier never executes commands from manifests. Then verify all output hashes. Keep existing versions intact until the rebuilt film has also passed playback review.

```sh
(cd ../Restore && python3 -B Tools/verify_release.py "$release" --report-sha256 "$REVIEW_SHA256")
```
