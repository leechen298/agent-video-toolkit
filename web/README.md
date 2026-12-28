# Agent Video Toolkit web

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

Open [the prebuilt library](../docs/index.html) in a browser with JavaScript enabled. Keep the entire `docs/` directory together. To follow source links offline, keep the rest of the checkout in place too. On a web server the same buttons open the sources on the repository's `main` branch.

The interface starts in English. Use the language menu in the header or entry details to choose English, 简体中文 or 日本語. The entry link (e.g. `#/item/video-review?lang=ja`) takes precedence over the page query (e.g. `?lang=zh`). Both take precedence over the saved language. Changing language keeps the search, filters and selection. Explicit links alone do not overwrite browser preferences.

Open your project or a new folder in Codex. On the homepage, use **View prompt** to read the message or click **Copy for Codex** right away. Paste it into the folder’s chat and send it, then tell Codex what you want to film.

The silent 15-second animation shows how the conversation can go. Describe a little red car crossing the snowy mountains, watch the first shot, then ask for a sunset and a slower drive. You can pause or jump between scenes. The browser draws this example locally. Playing it doesn’t generate a video.

Open **Mountain drive** on the homepage for a four-second 3D film or **Paper Flight** for a five-second 2D animation. Press Play to hear each example’s original score. You can read and copy the Codex prompt in either preview. Paper Flight includes the music in a single offline file, `paper-plane.html`.

In **Mountain drive** or **Browse library → Recipes** (`#/browse?kind=recipe&lang=en`) → **3D camper example**, copy the prompt to recreate the red camper film. The player offers an MP4 download. Online, you also get a source link, and the prompt includes fixed URLs and file hashes. Offline, Codex checks the current folder, asks for the local toolkit location if needed and copies only missing files from `docs/examples/` without network access or overwrites. Blender renders new frames and FFmpeg adds the soundtrack. The project ZIP stays blank.

We generated a separate instrumental score for each example with Sound. We made the camper scene and the three illustrations in Blender. The MP4 includes an AI-generated English voice and vehicle sounds. The player adds captions during playback. If the example is hidden in Recipes, clear the search and filters.

## Read instructions as you work

For the paper plane example and the project template, choose **Browse library** (`#/browse?lang=en`) → **Recipes → Create my animation with Codex** (`#start/ready`). The `series-project` entry also opens this four-step guide. Expand the instructions to [make your first animation](../templates/video-project/START-HERE.md), start with one episode and one shot, add more as needed, manage shot lists and recover releases. The folder list comes from the verified download. Form entries stay on the page.

In the library, expand the instructions in a tool’s details or try the two-shot exercise inside a production guide chapter.

The [project guide](../templates/video-project/README.md) includes an offline download. The build packages only the reviewed template and its license into `docs/downloads/video-project.zip`. The ZIP has a 256 KiB limit. It excludes demonstration projects, test outputs and any extra files in a working copy.

Open **Developer docs** in the footer of the homepage or library for eight articles on using the library with an agent, the CLI, contributing, catalog format, tool integration, language review, acceptance checks and web development. The homepage footer links to GitHub, Developer docs and Licenses.

Reading the bundled manuals works offline. To open source files locally, keep the full checkout. Links to GitHub or external resources require a network connection.

## Finding and sharing an entry

- Use **Export library · JSON** in the footer for a copy of the full public export, without your comparison selection or query history. The [CLI](../guides/cli.md) and website share this format.
- The video-review entry opens a self-contained page in the same language in a new tab. Choose a clip only in that tab. No clip or review data enters the catalog. The build copies this one reviewed HTML file and ignores other tool programs.
- Press `/` to search. Separate keywords with spaces to require each one. The index covers all three languages, tags, categories, commands and section text. Try `Street 街灯 街路灯 KTX2`. The reader shows relevant aliases for the current language. Search and export include them all.
- Filter by collection, production stage, type, platform, cost, evidence or result. A linked result means a **directly related local or production test**. A failed test remains searchable. An explicit note identifies entries without a linked test. Open the test to check what was measured and under which conditions.
- Browse **Production guide** in chapter order. Start at chapter one, use **Previous** and **Next**, or expand the chapter count in the reader to jump to another chapter. Search within the guide keeps the matching chapters in reading order.
- Use **Add to comparison** on each entry. Once you have two to four entries, open the comparison from the bottom bar to check sources, prices, licenses, platforms and tests side by side. On a phone, swipe across the table or use the arrow buttons to see additional columns. Click an entry or a report to read it. You can remove individual entries or clear the selection.
- Test counts describe individual reports. When several apply, the first visible report prioritizes failures and caveats. Expand **More reports** for the others. **Check rights** flags material for manual review. Check the linked terms for your intended use before obtaining an asset.
- Press `Enter` in search to focus the first result. Open an entry and press `Esc` to return. The URL preserves your filters and page. The copy button in the title bar shares just the entry and language. Files opened locally copy a portable path relative to the repository.
- A web link ends with `#/item/<id>?lang=en`, `#/item/<id>?lang=zh` or `#/item/<id>?lang=ja`.
- Your comparison selection and language preference use this browser's local storage, when available. Opening the page needs no accounts, external fonts, APIs or CDN. External resources and GitHub links require connectivity. Commands are displayed as text and never executed.

## Development

After editing the three `templates/video-project/START-HERE*.md` guides, run `node scripts/starter-page.mjs --write` from `web/`. Open the generated `START-HERE.html` in each language and check the steps. From the repository root, review the translations and follow [the language checklist](../guides/languages.md) before recording the review. The folder explorer is built from the verified blank ZIP member list. It never scans a creator’s project.

The optional five-second example lives in `web/examples/paper-plane.html`. It plays on request with English, Chinese or Japanese controls. Verify the three language links and the local preview before recording a review. The site build checks the file against the review record and keeps it out of the blank ZIP. The single HTML file includes the music and must fit within 160 KiB.

Use Node.js 22.18+ with npm and the Python interpreter required by the root CLI. Run the following commands from `web/`.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
npm run check:site
```

The build first checks that changes to English, Simplified Chinese and Japanese have been reviewed. Run `python3 -B scripts/check_languages.py` at the repository root to see pending items. Follow the [review steps](../guides/languages.md) before updating the checklist.

`npm run build` type-checks the React and Ant Design application, runs `python3 -B avt export` at the repository root, bundles classic scripts via esbuild and copies referenced preview images and the reviewed example files. Set `PYTHON` to select a different interpreter. The build reads [canonical records](../guides/architecture.md) with no sample-data fallback. Update Simplified Chinese and Japanese names for new types in [labels.ts](src/labels.ts). Keep app markup and styles in `web/`. Maintain the manual IDs and source paths in [manuals.ts](src/manuals.ts). The build replaces the generated site in `../docs/`.

`npm test` uses small fixtures and a fresh CLI export to check search, comparison, type labels, test boundaries, local paths and chapter order. `npm run check:site` rebuilds in memory and compares every output byte, including the export, manuals, images, `.nojekyll` and [runtime notices](../docs/licenses.txt).

## Browser checks and hosting

Check all three languages on both an offline checkout and a site under a subpath such as `/agent-video-toolkit/`. Use desktop, 390 px and 320 px widths.

1. Open a direct link, a missing ID and a combined search. Check that the empty state offers a way back.
2. Add one entry and check that the bottom bar appears. Compare two, then three and four entries. Verify that you cannot add a fifth. Open a failed report and press `Esc`. With local storage enabled, reload and verify the selection survives. Remove one entry, then clear the selection and confirm the bar disappears.
3. Search for `manual-review`. Check the rights notice in both the results and the reader.
4. Open the first chapter, advance one chapter, jump to the last chapter and return to the list. The page and reader should fit the screen. Only the table with three or four columns should scroll sideways.
5. Change languages in the open entry and return to results. Verify a deep link overrides the saved language. Open the reviewer in each language and compare the JSON download with `python3 -B avt export`.
6. Check the homepage and its earlier `#start` link. Pause the demo, jump to each scene and copy the prompt without filling out a form. Play both homepage previews, verify that each copied prompt matches the displayed text and close each preview to return. Check that the paper plane prompt requests `paper-plane.html` and that the standalone page still plays. Compare the camper prompts and MP4 downloads on the homepage and in Recipes. Check that only the online version shows a source link and that the offline prompt uses local files. Check both links to the four-step guide and its existing step links. Play the paper plane example. Check offline that both examples stay quiet until Play, that music stays in sync on replay and that closing the preview stops the audio. Expand the four guides, a tool’s instructions and the two-shot exercise. Check both footer links and all eight developer articles. Repeat offline and verify the language of each article.

If the repository owner enables GitHub Pages, the publishing source can be `main` → `/docs`. Building the site does not publish it.
