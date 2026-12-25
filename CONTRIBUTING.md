# Contributing

English · [简体中文](CONTRIBUTING.zh-CN.md) · [日本語](CONTRIBUTING.ja.md) · [Toolkit](README.md) · [Data contract](guides/architecture.md)

## What to add

Choose one useful production question. Search existing IDs and original URLs before adding a record. Add an official link and a concrete next step even if you have never run the tool. Describe the exact task, input, environment and limits for a test. A failure or unresolved result can prevent repeated work.

1. Edit a JSON array in the appropriate collection. Use the [record schema](schemas/record.schema.json) and a nearby item. Give each entry a stable lowercase ID and an English original with synchronized Simplified Chinese and Japanese text. Keep claims, dates and units consistent. Use `related` for direct relationships. Never recycle an existing ID for a new version with incompatible semantics.
2. For third-party resources include author, original source, conditions, cost, platform, setup and a suggested small test. Use `Check source` for uncertain rights, and tag records that require special review with `manual-review`. Never put a public download recipe on a restricted lead. Follow upstream access terms. Do not scrape source sites.
3. For a portable adapter add source in `tools/<id>/`, a tool record, usage and dependencies, offline example, tests, failure cases, limitations and a version history. Use explicit input paths and protect outputs. Keep optional dependencies isolated.
4. For a measured run, add a separate `benchmarks/` entry with the date, setup, result, scope and a link to the item tested. Note variability and what was actually viewed or heard. A probe, a successful import and editorial approval are different results. Name an effect an author demonstrated only when the public source supports the claim.
5. Trim submissions to text, code and a few rights-cleared PNG or WebP previews. Limit each preview to 512 KiB and remove personal metadata. Link out to large videos, models, software and original projects. Leave out project identifiers, account details, private endpoints, raw datasets, caches, voices, render passes and unlicensed material. Put private project mapping in the consuming project only.
6. Rebuild the site after changing records or frontend code. Check new type names in [labels.ts](web/src/labels.ts). Preserve the original [license](LICENSE) and bundled dependency notices. Review the file list and thumbnails by hand before sharing.

## Review the three editions

Run `python3 -B scripts/check_languages.py`. Review each entry and manual it lists against the English source. Check names, quantities, commands, limits and failed tests. After reviewing all affected files, run `python3 -B scripts/check_languages.py --record-reviewed` once, then inspect the changes to [the review file](schemas/languages.lock.json). See [the language policy](guides/languages.md). The site build checks the file without updating it.

## Checks

Run from the repository root with Python 3.10+ and Node.js 22.18+.

```sh
python3 -B avt check
python3 -B scripts/check_languages.py
python3 -B -m unittest discover -s tests
npm ci --prefix web --ignore-scripts --no-audit --no-fund
npm test --prefix web
npm run build --prefix web
npm run check:site --prefix web
python3 -B scripts/check_site.py --json
```

Run each affected adapter’s own test suite and example. Review the website in a narrow viewport, on desktop, and at a nested path. Confirm a search, a failed report, a bookmarked item and a direct link in all three languages. Neither a successful build nor a clean automated check proves that every license, link or creative outcome has been reviewed.
