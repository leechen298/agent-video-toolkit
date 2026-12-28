# Organizing your project files

English · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

Describe what you want to see and the mood you like. The agent handles production, checks and file organization. Watch the preview, suggest changes and confirm the version you want to keep.

Keep your existing workflow. The folders below are one option. Start with one shot in one episode. A short film can stay in that episode. Add shots or episodes as the story grows.

When useful, the agent can look for `agent-video-toolkit` locally. If missing, it can ask where it is or suggest cloning the [public library](https://github.com/leechen298/agent-video-toolkit) with permission. Other sources are welcome. No download or link is required.

## Find a shot and resume work

Keep shot IDs stable even when the cut order changes. Find the full ID in [the project register](Studio/project.json) and follow its `path`. The first shot is here.

`Make/S01/EP001/Sequences/SQ010/Shots/SH0010/`

Use `feedback` in the shot’s `Studio/status.json` for a short handoff. Only set `selected` for an approved version. The highest number may still be a test.

> SH0010 · The cut uses v001. Review `Processing/v002/Previews/first-look.html` next. Hold the last pose a little longer, then compare the two versions.

## Keep versions separate

- Keep shared originals in [Materials](Materials/README.md). Save changes under a new ID and path so earlier cuts can still find their inputs.
- Keep editable work in `Processing/v001/Build/` and previews in `Processing/v001/Previews/`. For a [revision](Rules/Revision.md), use `Processing/v002/` and keep the earlier version.
- If you approve `v001`, keep the result, method, input versions and approval record in `Finished/v001/`. Record the actual shot versions in the episode’s `Editing/`. Export each cut separately to `Delivery/`.

## Protect the files you need

Back up deliveries. Keep originals, unfinished work and all approved versions, even after a shot is cut. Only consider unused, reproducible caches such as proxies in `Cache/Proxies/`. Check [other uses and holds](Rules/Storage.md), test recovery and get permission before deleting anything.

The optional [scripts](Tools/README.md) for checking files, adding shots and rehearsing recovery expect the standard folders and [manifest format](FORMAT.md). A check cannot approve a version or authorize deletion.
