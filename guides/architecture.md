# Library and publishing contract · v1

English · [简体中文](architecture.zh-CN.md) · [日本語](architecture.ja.md) · [CLI](cli.md) · [Language review](languages.md) · [Website](../web/README.md)

Creators, agents and the offline website share one public record per ID. The library reads its own data only. Consumers keep project files, aliases, selections and execution permissions in their own workspaces.

## 1. Canonical inputs

Read the six collections in table order. Within each directory, sort immediate `*.json` files by name and preserve the order of each UTF-8 array. Skip absent directories. Nested source and test fixtures stay outside the index.

| Source | `kind` | Purpose |
| --- | --- | --- |
| `catalog/*.json` | `catalog` | Third-party software, models, assets and services |
| `tools/*.json` | `tool` | Standalone tools and adapters |
| `recipes/*.json` | `recipe` | Reproducible techniques and workflows |
| `benchmarks/*.json` | `benchmark` | Test reports, results and limitations |
| `showcase/*.json` | `showcase` | Published work and technical breakdowns |
| `production-guide/*.json` | `guide` | Production planning and resource management |

A record can span several production stages. [The category list](../schemas/categories.json) contains `id` and localized `title` pairs in this fixed order.

    pre-production generative-ai 3d-modeling asset-libraries materials environments
    characters animation simulation vfx 2d-animation cinematography rendering
    compositing audio post-production quality-control pipeline

## 2. Record format

See the [record](../schemas/record.schema.json), [collection](../schemas/collection.schema.json) and [export](../schemas/export.schema.json) schemas. This shortened example shows one object inside a collection array. The ID `ffprobe` already exists. Use `python3 -B avt show ffprobe --json` to inspect the full entry.

```json
{
  "id": "ffprobe",
  "kind": "catalog",
  "type": "software",
  "title": {"en": "FFprobe", "zh": "FFprobe", "ja": "FFprobe"},
  "summary": {
    "en": "Inspect a container and its media streams.",
    "zh": "检查容器及其中的媒体流。",
    "ja": "コンテナと各メディアストリームを確認する。"
  },
  "categories": ["quality-control"],
  "tags": ["FFmpeg", "音轨"],
  "evidence": "research",
  "links": [{"label": "FFprobe manual", "url": "https://ffmpeg.org/ffprobe.html"}],
  "related": [],
  "sections": [
    {
      "heading": {"en": "Usage", "zh": "用法", "ja": "使い方"},
      "body": {
        "en": "Check the time base of each stream first.",
        "zh": "先检查各条流的时基。",
        "ja": "まず各ストリームのタイムベースを確認する。"
      },
      "code": "ffprobe -v error -show_streams -of json input.mp4"
    }
  ],
  "license": "LGPL / GPL by build",
  "cost": "free",
  "platforms": ["macOS", "Linux", "Windows"]
}
```

Every record requires `id`, `kind`, `type`, `title`, `summary`, `categories`, `tags`, `evidence`, `links`, `related` and `sections`. Reject duplicate JSON keys and unknown fields.

- `id` is unique across collections. `kind` matches the directory. `type` refines the classification. Both `id` and `type` use lowercase ASCII letters and digits with single hyphens between words.
- Write `title`, `summary` and each section’s `heading` and `body` as nonblank strings in the order `en`, `zh`, `ja`. English is primary. Include at least one section. Keep line breaks and use plain text without HTML. The optional section `code` and record `command` are literal examples for review. Never execute catalog data automatically.
- `categories`, `tags`, `related` and `platforms` each contain unique strings. The first two require at least one value. Use stage IDs for `categories`. Each `related` ID points to another existing record. The list can be empty unless required below.
- Each `links` item contains a plain `label` and a public HTTPS `url` without credentials or signed parameters. Require at least one source for `catalog` records and for any record with `official` or `community` evidence. Otherwise the links array may be empty.
- `catalog` also requires `license` (use `Check source` when unclear), `cost` (`free`, `paid`, `mixed`, `unknown`) and `platforms` (an empty array is allowed). These fields are optional elsewhere. Verify redistribution rights separately.

## 3. Evidence and files

`evidence` distinguishes `research`, `official` and `community` sources from `local` tests and `production` use. Only a `benchmark` can carry `verdict` (`pass`, `conditional`, `fail`, `inconclusive`). For `local` or `production` require a `benchmark` with a valid `date` (`YYYY-MM-DD`), a verdict and at least one related ID. Document the procedure, result and limits so others can assess the test independently. Keep failed tests visible. Check each verdict and its scope before approving use.

- Optional `entry` points to an existing repository file. Collection files and entries are limited to 4 MiB each. Optional `thumbnail` refers to a cleared PNG or WebP in `benchmarks/images/` up to 512 KiB. Use lowercase ASCII letters, digits and hyphens for its stem. Use repository-relative paths with `/`, no hidden segments, traversal or symlinks. Keep private material, weights, installers and caches outside the library.
- `date` and the string `version` are optional unless required. An optional `download` needs a fixed record version and exactly three fields, a public HTTPS `url`, positive integer `bytes` and a 64-digit hexadecimal `sha256`. The `manual-review` tag forbids `download`. Exclude tagged records from automated selection even if tested.

## 4. Read and verify

Run these commands from the repository root.

```sh
python3 -B avt check --json
python3 -B avt search FFmpeg --kind catalog --tested --exclude-manual --json
python3 -B avt show ffprobe --json
python3 -B avt related ffprobe --json
python3 -B avt export
python3 -B scripts/check_languages.py --json
```

- `check` validates the local data, references and paths. It screens for common private strings and checks image headers. It cannot confirm remote availability, license rights, test quality or translation accuracy. The separate language check verifies key order and compares content with the last recorded review.
- `search --tested` selects targets of `local` or `production` reports regardless of outcome. `--evidence` filters the record’s own evidence. `--exclude-manual` skips records tagged `manual-review`. `show` adds `backlinks`. `related` combines incoming and outgoing links without duplicates.
- `export` writes a single deterministic object to standard output with numeric `version` 1 and arrays `categories` and `items`. No build timestamp, absolute paths or client state. Derive search indexes and backlinks from this export or the canonical inputs. Keep one source of truth.

## 5. Offline site and release checks

[The React and Ant Design project](../web/README.md) lives in `web/`. After language review, run `npm run build` there to generate `docs/`. The build checks language review before generating the site. `npm run check:site` compares the expected files with the local build byte for byte. Keep editable manuals in `guides/`.

The static build includes `.nojekyll`, relative assets, notices, referenced previews and a classic script with the export. Opening `docs/index.html` requires no network. GitHub Pages can serve the same directory under a project path. Check deep links such as `#/item/ffprobe?lang=ja` and the footer’s JSON export.

The homepage (`?lang=en` or `#/home?lang=en`) and the earlier `#start` link show the same silent 15-second animation and the prompt you can copy into Codex. The browser draws the example locally. Both homepage previews use the same dialog layout with playback and controls to view and copy each example’s Codex prompt. **Mountain drive** shares its four-second 3D film with English dialogue, road sounds and music, MP4 download and prompt to recreate the film with **Browse library → Recipes → 3D camper example** (`#/browse?kind=recipe&lang=en`). **Paper Flight** remains available on its standalone page. The five-second 2D animation and its music share one offline file, `paper-plane.html`. Both examples start audio only on playback. The four-step project wizard retains its direct step links.

The build embeds 24 offline articles from reviewed Markdown. Four appear in the project wizard under **Browse library → Recipes → Create my animation with Codex** (`#start/ready`), eleven cover tools, one accompanies the production guide and eight are available from **Developer docs** in the homepage and library footers. The build also retains `docs/manuals/{en,zh,ja}.html#<id>` for existing links. These pages use stable article IDs and the same language review digest.

The only bundled tool must match `id` `video-review`, `kind` `tool` and `entry` `tools/video-review/index.html` and fit within 512 KiB. Other source entries stay outside the build. Before release, test all three languages, narrow layouts, independent examples and existing consumer integrations. Installation, upload, repository operations and deployment each require separate authorization.
