# Agent Video Toolkit web

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

Open [the prebuilt library](../docs/index.html) in a browser with JavaScript enabled. Keep the entire `docs/` directory together. To follow source links offline, keep the rest of the checkout in place too. On a web server the same buttons open the sources on the repository's `main` branch.

The interface starts in English. Use the language menu in the header or entry details to choose English, 简体中文 or 日本語. The entry link (e.g. `#/item/video-review?lang=ja`) takes precedence over the page query (e.g. `?lang=zh`). Both take precedence over the saved language. Changing language keeps the search, filters and selection. Explicit links alone do not overwrite browser preferences.

The homepage plays a four-second 3D demo with an English voice, road sounds and localized captions. Choose a paint color to change the prompt. The online version gives Codex two links with file hashes. Offline, copy `highland.py` and `highland.mp4` from `docs/examples/` to a new folder. Blender renders new frames and FFmpeg adds the soundtrack. The project ZIP stays blank.

We made the camper scene and the three illustrations in Blender. The MP4 includes an AI-generated English voice and vehicle sounds. The player adds captions during playback. The color controls change the prompt for your next render. The red example stays the same.

Select **Browse library** to open the catalog at `#/browse?lang=en`. Choose **Getting started** for **Create my animation with Codex**. The [beginner guide](../templates/series-project/START-HERE.md) explains which folder to open and how to replay the first shot. The folder browser lists the entries in the verified starter download. Your answers stay in the current page. Copy the request into Codex to start work in your own folder.

## Read the manuals offline

Open **Docs** in the library header for the 20 manuals, grouped into getting started, tool manuals and contributor information. Follow the manual link from a tool entry to go directly to its instructions. A production guide chapter links to the planning exercise, and the project starter recipe links to the project setup guide.

The [series guide](../templates/series-project/README.md) includes an offline download. The build packages only the reviewed template and its license into `docs/downloads/series-project.zip`. The ZIP has a 256 KiB limit. It excludes demonstration projects, test outputs and any extra files in a working copy.

The build converts the repository’s Markdown files into one page per language. Use the path `manuals/{en,zh,ja}.html#<id>` relative to `docs/`, choosing one language and a document ID. For example, open `manuals/en.html#production` for the planning exercise, `manuals/zh.html#asset-ledger` for the Chinese asset ledger manual or `manuals/ja.html#video-review` for the Japanese frame review manual. Use `#web` on any of these pages to return to this article.

Reading the bundled manuals works offline. To open source files locally, keep the full checkout. Links to GitHub or external resources require a network connection.

## Finding and sharing an entry

- Use **Export library · JSON** in the footer for a copy of the full public export, without local bookmarks or query history. The [CLI](../guides/cli.md) and website share this format.
- The video-review entry opens a self-contained page in the same language in a new tab. Choose a clip only in that tab. No clip or review data enters the catalog. The build copies this one reviewed HTML file and ignores other tool programs.
- Press `/` to search. Separate keywords with spaces to require each one. The index covers all three languages, tags, categories, commands and section text. Try `Street 街灯 街路灯 KTX2`. The reader shows relevant aliases for the current language. Search and export include them all.
- Filter by collection, production stage, type, platform, cost, evidence or result. A linked result means a **directly related local or production test**. A failed test remains searchable. An explicit note identifies entries without a linked test. Open the test to check what was measured and under which conditions.
- Browse **Production guide** in chapter order. Start at chapter one, use **Previous** and **Next**, or expand the chapter count in the reader to jump to another chapter. Search within the guide keeps the matching chapters in reading order.
- Save entries with the bookmark icon. Open **Bookmarks** and pick two to four names or use **Compare first two**. Compare sources, prices, licenses, platforms and tests side by side. On a phone, swipe across the table or use the arrow buttons to see additional columns. Click an entry or a report to read it. **Clear comparison** keeps your bookmarks.
- Test counts describe individual reports. When several apply, the first visible report prioritizes failures and caveats. Expand **More reports** for the others. **Check rights** flags material for manual review. Check the linked terms for your intended use before obtaining an asset.
- Press `Enter` in search to focus the first result. Open an entry and press `Esc` to return. The URL preserves your filters and page. The copy button in the title bar shares just the entry and language. Files opened locally copy a portable path relative to the repository.
- A web link ends with `#/item/<id>?lang=en`, `#/item/<id>?lang=zh` or `#/item/<id>?lang=ja`.
- Bookmarks and language preference use this browser's local storage, when available. Opening the page needs no accounts, external fonts, APIs or CDN. External resources and GitHub links require connectivity. Commands are displayed as text and never executed.

## Development

After editing the three `templates/series-project/START-HERE*.md` guides, run `node scripts/starter-page.mjs --write` from `web/`. Open the generated `START-HERE.html` in each language and check the steps. From the repository root, review the translations and follow [the language checklist](../guides/languages.md) before recording the review. The folder explorer is built from the verified blank ZIP member list. It never scans a creator’s project.

The optional five-second example lives in `web/examples/paper-plane.html`. It plays on request with English, Chinese or Japanese controls. Verify the three language links and the local preview before recording a review. The site build checks the file against the review record and keeps it out of the blank ZIP.

Use Node.js 22.18+ with npm and the Python interpreter required by the root CLI. Run the following commands from `web/`.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
npm run check:site
```

The build first checks that changes to English, Simplified Chinese and Japanese have been reviewed. Run `python3 -B scripts/check_languages.py` at the repository root to see pending items. Follow the [review steps](../guides/languages.md) before updating the checklist.

`npm run build` type-checks the React and Ant Design application, runs `python3 -B avt export` at the repository root, bundles classic scripts via esbuild and copies referenced preview images and the reviewed intro files. Set `PYTHON` to select a different interpreter. The build reads [canonical records](../guides/architecture.md) with no sample-data fallback. Update Simplified Chinese and Japanese names for new types in [labels.ts](src/labels.ts). Keep app markup and styles in `web/`. Maintain the manual IDs and source paths in [manuals.ts](src/manuals.ts). The build replaces the generated site in `../docs/`.

`npm test` uses small fixtures and a fresh CLI export to check search, comparison, type labels, test boundaries, local paths and chapter order. `npm run check:site` rebuilds in memory and compares every output byte, including the export, manuals, images, `.nojekyll` and [runtime notices](../docs/licenses.txt).

## Browser checks and hosting

Check all three languages on both an offline checkout and a site under a subpath such as `/agent-video-toolkit/`. Use desktop, 390 px and 320 px widths.

1. Open a direct link, a missing ID and a combined search. Check that the empty state offers a way back.
2. Bookmark five entries. Compare two, add the third and fourth, confirm a fifth cannot be selected, and follow a failed report. Press `Esc`, verify the selection survives, then clear the comparison and verify all five bookmarks remain.
3. Search for `manual-review`. Check the rights notice in both the results and the reader.
4. Open the first chapter, advance one chapter, jump to the last chapter and return to the list. The page and reader should fit the screen. Only the table with three or four columns should scroll sideways.
5. Change languages in the open entry and return to results. Verify a deep link overrides the saved language. Open the reviewer in each language and compare the JSON download with `python3 -B avt export`.
6. Open **Docs** from the header and a manual from a tool entry. Verify the document and language in each link. Repeat offline with the bundled manuals.

If the repository owner enables GitHub Pages, the publishing source can be `main` → `/docs`. Building the site does not publish it.
