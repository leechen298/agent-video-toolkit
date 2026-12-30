# Agent Video Toolkit

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**Agent Video Toolkit** is a public reference library for filmmakers and AI agents. Pick the tools, models, assets, techniques and test reports that fit your project. Keep your own production workflow.

[Browse library](https://leechen298.github.io/agent-video-toolkit/#/browse?lang=en) · [Agent usage guide](guides/agents.md)

Open your project or a new folder in Codex. On the [homepage](https://leechen298.github.io/agent-video-toolkit/?lang=en), click **Copy for Codex**. Paste the message into that folder’s chat, send it and describe the first scene you want to see.

The silent 15-second animation shows how the conversation can go. Describe a little red car crossing the snowy mountains, watch the first shot, then ask for a sunset and a slower drive. You can pause or jump between scenes. The browser draws this example locally. Playing it doesn’t generate a video.

Open **Mountain drive** on the homepage for a four-second 3D film or **Paper Flight** for a five-second 2D animation. Press Play to hear each example’s original score. You can read and copy the Codex prompt in either preview. Paper Flight includes the music in a single offline file, `paper-plane.html`.

<details>
<summary>Recreate the four-second 3D camper film</summary>

Open **Mountain drive** on the homepage or go to [Browse library → Recipes](https://leechen298.github.io/agent-video-toolkit/#/browse?kind=recipe&lang=en) and expand **3D camper example**. You can download the MP4 from the player. The Blender script link appears online only.

<a href="https://leechen298.github.io/agent-video-toolkit/#/browse?kind=recipe&lang=en"><img src="web/examples/highland.jpg" alt="Next stop, the mountains. A red camper drives past snowy peaks." width="520"></a>

1. **Watch.** Play the demo in your browser. It has English dialogue, road sounds, music and captions in the language you choose on the site.
2. **Recreate the film.** Click **Copy prompt for Codex**. Open a new empty folder outside the toolkit in Codex, paste the message and send it.
3. **See what you made.** Open `MyDrive/highland.mp4`. Keep `MyDrive/highland.blend` for edits. Try asking “Pull the camera back so I can see the mountaintops.”

Playback only needs a browser. To make your version, Codex checks for Blender and FFmpeg and asks before installing missing software. The example renders new frames and reuses the soundtrack.

Offline, Codex checks the current folder first. If anything is missing, it asks where you keep the toolkit and copies only the missing files from `docs/examples/`, without going online or overwriting files.

</details>

<details>
<summary>Build your own story with a blank template</summary>

## Make your first animation

[Start here, even on a new computer](templates/video-project/START-HERE.md) · [Project guide](templates/video-project/README.md)

Want to see the result first? Open `docs/index.html` in the extracted toolkit. Choose **Browse library → Recipes → Create my animation with Codex → Watch the 5-second example**. Press **Play** to see the paper plane dive and climb. The example runs offline and stays outside the blank ZIP.

Open the [ChatGPT desktop app](https://learn.chatgpt.com/docs/app), sign in and select **Codex**. Already have it? Pick one route. Both routes work without typing commands.

- **Blank project ZIP** — [Get video-project.zip](docs/downloads/video-project.zip). On GitHub use the [download icon at the top right](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-files-from-github#downloading-a-single-file) if needed. Extract it, find the folder with `AGENTS.md`, `Make/` and `Studio/`, and move it outside the toolkit. Rename it **Paper Flight**. Double-click `START-HERE.html` for the offline guide. Open **Paper Flight** directly in Codex. This is already your project.
- **Full toolkit** — Choose [Code → Download ZIP](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives) on the repository home. Extract everything and double-click `docs/index.html`. Choose **Browse library → Recipes** to open [Create my animation with Codex](docs/index.html#start/ready) → **I have Codex → I have the full toolkit**. Outside the toolkit, create **My animations** and open it in Codex. You can enter **Paper Flight** for the exercise. Both name and idea are optional. Click **Copy prompt** and send it in that folder’s Codex chat. The site only generates text. Codex needs Python 3.11+ to create the project. Open the new **My animations → Paper Flight** folder in Codex when it replies.

**In the film folder**, paste this in a new Codex chat. The blank project can do this exercise without Python or Blender.

> Check that this is my own blank project outside the toolkit. Read AGENTS.md and the first shot’s plan. Make a five-second preview of an orange paper plane dipping and climbing over rooftops. Save a single offline page with Play and Replay at Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/Previews/first-look.html. Use only the empty preview folder. Keep any .gitkeep placeholder. Stop if it holds work. No downloads, installs or overwrites. Check playback and send me the link.

Open the file in a browser and play it twice. Tell Codex which second to change. Tomorrow, open the same project and ask it to read the shot status and show the last preview. Review each final shot before approving it. Ask for the completed episode in `Make/S01/EP001/Delivery/`.

### Inside the blank project

Every project starts with one episode, one sequence and one shot. A short film fits in that episode. Add shots or episodes as the story grows.

```text
AGENTS.md                    Instructions for Codex
Design/                      Story and visual direction
Materials/                   Shared originals
Studio/                      Project, asset and tool records
Make/
└── S01/                     Season 1
    └── EP001/               Episode 1
        ├── Editing/         Cut, audio, subtitles and color
        ├── Delivery/        Episode exports
        └── Sequences/SQ010/ Story sequence
            └── Shots/SH0010/         First shot
                ├── Processing/v001/  Draft, Build/ method and previews
                └── Finished/         Empty until a version is approved
```

Keep the approved method, settings, locked inputs and review record with each release. [Rehearse recovery](templates/video-project/FORMAT.md) separately before authorizing any cleanup. Keep a backup. A playable export alone cannot replace `Processing/`.

<a href="benchmarks/glb-imports.json"><img src="benchmarks/images/tevy-hatchback.png" width="28%" alt="Red hatchback, isolated import test"></a>
<a href="benchmarks/glb-imports.json"><img src="benchmarks/images/tevy-street-lamp.png" width="28%" alt="Street lamp after geometry and texture decompression"></a>
<a href="benchmarks/screening.json"><img src="benchmarks/images/ph-wooden-crate-01.png" width="28%" alt="Wooden crate, material and multi-channel test"></a>

*Local import checks. The [car and lamp](catalog/tevy.json) and [wooden crate](catalog/objects.json) are small previews. Each source record links to the original asset.*

</details>

<details>
<summary>Find tools, run checks and contribute</summary>

The offline site and Python CLI read the same records in English, Simplified Chinese and Japanese. Agents can query the CLI or read the exported JSON directly.

**Make each shot easy to resume.** Keep your own layout or adapt the [project guide](templates/video-project/README.md). Ask the agent to record where the inputs are, which preview is current and which version is in the cut.

## Start in a browser

Download the repository, keep the entire [docs](docs/) folder together and open **`docs/index.html`** in a browser with JavaScript enabled. No server, login, CDN or package installation is required to browse. The site starts in English. Use the language menu to switch to Simplified Chinese or Japanese. A link can also specify a language. The checked-in HTML viewer on GitHub shows the source code.

Copy the message directly from the [homepage](docs/index.html#/home?lang=en). For the blank project and the paper plane example, choose **Browse library → Recipes → Create my animation with Codex**. Open a tool for its instructions or a production guide chapter for the two-shot exercise. The homepage and library both have **Developer docs** in the footer.

In **Browse library**, try **KTX2**. Filter to resources with linked tests and open **Street lamp**. The [first check](benchmarks/compatibility.json) reported zero format errors but Blender could not import the raw file. Two compressed extensions had gone unchecked. The [unpacked copy](benchmarks/glb-imports.json) imported with three textures and two remaining warnings. Night lighting still needs a separate test.

Use **Add to comparison** on two to four entries, then open the comparison from the bottom bar to see costs, terms and test results side by side. You can remove individual entries or clear the selection. This browser saves your selection locally when storage is available. **Export library · JSON** in the footer includes the complete index without your selection or search history.

## Use the library from a project

English is the default. Add `--lang zh` or `--lang ja` for translated output. Run from this repository with Python 3.10+ and its standard library. From a different checkout, point Python to this checkout’s `avt` file. Keep stable IDs in your project and leave private paths, local copies and approval decisions there.

If a shot looks like plastic, tell Codex which part feels wrong. Start with [the diagnostic workflow](docs/index.html#/item/material-lookdev?lang=en) and compare the same frame before and after a single change.

```sh
python3 avt show material-lookdev
python3 avt related material-lookdev --kind recipe --json
python3 avt search KTX2 --kind catalog --tested
python3 avt related tevy-street-lamp --kind benchmark --json
python3 avt show raw-street-lamp
python3 avt search 街路灯 --lang ja
python3 avt search --tag manual-review
python3 avt search --kind catalog --exclude-manual --limit 5
python3 avt doctor
python3 avt check --json
python3 avt export
```

Read the [CLI guide](guides/cli.md) for a Python client and the [export schema](schemas/export.schema.json) for integrations. Lookups do not install or run any listed tool. Treat embedded commands as examples to review.

## Choose a starting point

| Goal | Start here | What to check |
| --- | --- | --- |
| Plan and review a sequence | [14 production chapters](production-guide/README.md) | Trace a two-shot handoff through 144 frames and 288,000 audio samples |
| Make a short film or a series | [Project starter](guides/project-starter.md) · [Project guide](templates/video-project/README.md) · [Recovery](templates/video-project/FORMAT.md) | Add shots, share originals and verify a release in isolation |
| Research a tool or resource | [Catalog](catalog/) · [18 stages](schemas/categories.json) | Source, version, access terms, platform and what to try |
| Reproduce a technique | [Recipes](recipes/) | Inputs, fixed conditions and the smallest useful comparison |
| Learn from a production | [Breakdowns](showcase/) | Creator sources, methods and what has yet to be replicated |
| Compare evidence | [Reports](benchmarks/) · [31-model screening](benchmarks/gltf-sample.csv) | Exact test scope, failures and unresolved warnings |
| Repeat local checks | [Reproduction reports](guides/test-report.md) | Compare observed results, missing dependencies and runtime |

To generate a blank project with the optional script, run this in the toolkit root with Python 3.11+. Open the README in the new folder.

```sh
python3 -B templates/new_project.py ../MyFilm
```

## Run a tool

Only set up the dependencies needed for your task. Each tool includes a programmatic entry point, commands and independent test inputs.

| Tool | Example | Requirements |
| --- | --- | --- |
| [Asset ledger](tools/asset-ledger/README.md) | Trace dependents and flag duplicate content without deleting files | Python on POSIX |
| [glTF inspector](tools/gltf-inspector/README.md) | Check a model and prepare a separate unpacked GLB | Python, Node.js and locked npm dependencies |
| [Frame comparison](tools/frame-compare/README.md) | Review changes inside target and protected areas in paired PNGs | Python and FFmpeg |
| [Motion comparison](tools/motion-compare/README.md) | Stack two cuts at native speed and check regional luma and warm highlights | Python, FFmpeg and FFprobe |
| [Trace review notes](tools/cut-trace/README.md) | Find the source frame, look change and next check for each note | Python |
| [Model audition](tools/model-audition/README.md) | Render three distances, gray and side lighting, plus an optional orbit | Blender with Cycles |
| [Occlusion and contact](tools/contact-check/README.md) | Check depth order, visible IDs and measured contact gaps from a CSV | Python |
| [Screen motion](tools/motion-trace/README.md) | Check reversals, anchor motion and size changes | Python |
| [Cloud continuity](tools/cloud-continuity/README.md) | Check abrupt and gradual luma shifts in matched regions | Python |
| [Render from approved frames](tools/pilot-plan/README.md) | Map gaps, continuous runs and audio samples across trial reels | Python |
| [Protected packets](tools/packet-guard/README.md) | Verify untouched picture packets and the entire AAC track | Python, FFprobe |
| [EXR check](tools/exr-check/) | Check image layers, channels and numerical values | Python, OpenEXR and NumPy |
| [Media packager](tools/media-packager/README.md) | Share one picture track across languages | Python, FFmpeg and FFprobe |
| [Video QC](tools/video-qc/README.md) | Compare picture packets, timing and decoding | Python, FFmpeg and FFprobe |
| [Video review](tools/video-review/) | Open a local file, step through shots and export notes | Browser with JavaScript |
| [Render queue](tools/render-queue/) | Limit concurrent jobs across cooperating projects | Python on a supported POSIX host |
| [Test report](guides/test-report.md) | Run synthetic examples and distinguish failures from skipped checks | Python, optional tool dependencies |

```sh
python3 -B examples/production/check_cut.py examples/production/cut.json
python3 -B examples/asset-ledger/demo.py
python3 -B examples/media/demo.py
python3 -B scripts/test_report.py --json
```

## Maintain and share

Maintain one record per item across the [six collections](guides/architecture.md). Write in English first and [review both translations](guides/languages.md) in the same change. Use the [validation and contribution checklist](CONTRIBUTING.md). The standalone [web/](web/) project uses React, TypeScript and Ant Design. Its [build](web/README.md) writes the static site to `docs/`. Runtime assets use relative URLs. A repository owner can select the `main` branch and `/docs` folder in [GitHub Pages settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) after publishing the build. No hosting is enabled by a local build.

Separate research, vendor demos and independent cases from local tests and production reviews. A failure still counts as a test. Read the verdict and limits before choosing a resource. Keep `manual-review` entries out of automated selection and acquisition. See [integrating an adapter](guides/adapters.md) for a safe division between library and project.

The [Apache 2.0 license](LICENSE) applies to original contributions. Upstream resources and [bundled software](docs/licenses.txt) retain their own terms. Confirm rights for each intended use. Keep large media, weights, caches, proprietary code and private production records out of this repository.

</details>

[Production guide](production-guide/README.md) · [CLI](guides/cli.md) · [Web development](web/README.md) · [Contributing](CONTRIBUTING.md)
