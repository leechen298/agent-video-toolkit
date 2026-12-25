# Your first animation with Codex

English · [简体中文](START-HERE.zh-CN.md) · [日本語](START-HERE.ja.md)

In **Paper Flight**, an orange paper plane dips over the rooftops and climbs again. Your first goal is to play those five seconds twice in a browser. You can start with a computer, a browser and internet access. No programming, Git or terminal skills required.

The toolkit helps you find production tools, assets, methods and test results. The template gives your film a home. Codex can make files there in response to your messages. You choose the story, watch each version and decide what to keep.

## 0 · I’m starting from zero

**I have Codex** — go to step 1 if you can already open a local folder.

1. Open the [ChatGPT desktop app guide](https://learn.chatgpt.com/docs/app). Pick the download for your computer, open it and follow the installer. On Windows check Settings → System → About for the processor type. On a [Mac](https://help.openai.com/en/articles/9275200-downloading-the-chatgpt-macos-app) check Apple menu → About This Mac for the chip and system version. For the [Linux preview](https://learn.chatgpt.com/docs/linux/linux-app), check your distribution and x64 or ARM64. If setup needs commands or administrator access, ask your administrator to help.
2. Open ChatGPT and sign in with your ChatGPT account. Create one if needed. [Select Codex](https://learn.chatgpt.com/docs/quickstart) in the sidebar. This local exercise needs no API key. If Codex is missing, check your [plan and workspace permissions](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) or ask your administrator.
3. Find **Open folder** in Codex. Where available, the [shortcut](https://learn.chatgpt.com/docs/app/commands) is Ctrl+O or ⌘O on Mac. Once you see a folder chooser, use the route below to pick the right folder. Allow access only where needed.

## 1 · Choose one way to start

### A · Just the blank project, quickest for a first try

1. If you already have `series-project.zip`, skip the download. In the toolkit site choose **Create my animation with Codex → Set up project → I only downloaded the blank project → Download blank series ZIP**.
2. Extract the ZIP. On Windows right-click → **Extract All**, on Mac double-click, on Linux use **Extract**. Find the folder containing `AGENTS.md`, `Make/`, `Materials/` and `Studio/` together. Move that whole folder outside the toolkit and rename it **Paper Flight**. Double-click `START-HERE.html` to read this guide offline.
3. Open **Paper Flight** in Codex. Start a chat in this folder. Paste the following message in the chat box and send it. You should get a first-shot idea. Stay in this folder.

> Check that this is my blank series copy outside the toolkit. Read AGENTS.md and Studio/project.json. If the title is blank, set it to Paper Flight. Work here directly, without creating another project. Check available software without using Python first. Suggest an opening shot with an orange paper plane. No installs, downloads or rendering yet.

### B · Full toolkit, for browsing and creating more projects

1. On [GitHub](https://github.com/leechen298/agent-video-toolkit), choose [Code → Download ZIP](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives). Extract everything. Find the folder with `avt`, `templates/` and `docs/`. In that folder, double-click `docs/index.html`.
2. Outside the toolkit, make a writable folder called **My animations**. Open **My animations** in Codex. Leave the **Paper Flight** folder for Codex to create.
3. On the site choose **Create my animation with Codex → I have Codex → I have the full toolkit → Series**. Enter **Paper Flight**. Leave the parent blank to use the open folder. Enter the toolkit folder location if known. You can add a story idea.
4. Click **Copy prompt**. If it fails, choose **Select all**, then Ctrl+C or ⌘C. The page only prepares text. Check the locations, paste into the Codex chat for **My animations**, and send. If Python is missing, use step 3 or choose A instead. If the name already exists, choose a fresh name.
5. When Codex reports the new folder, open **My animations → Paper Flight** in Codex. Start a chat there. All creative work, originals, caches and exports belong in this personal project. Keep the toolkit read-only.

## 2 · Make your first shot move

Send this in **Paper Flight**. You can also use **Preview & deliver → First 5 seconds** on the site.

> Read AGENTS.md and the first shot’s status and plan. Make a five-second preview of an orange paper plane gliding over rooftops, dipping and climbing again. Give it Play and Replay buttons. Save one self-contained offline page at Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/Previews/first-look.html. Write only in the empty preview folder. Keep any .gitkeep placeholder. Stop if it holds work. No installs, downloads or overwrites. Check playback and give me the file link.

Open the link or double-click `first-look.html` in the project. Click **Play**, then **Replay**. Watch the dip and climb both times. If you see text, open the file with a browser. If it stays still, tell Codex what you saw and ask it to check that single file offline. The preview is created on request. The blank ZIP contains no film.

**Try a change.** Watch both versions before choosing.

> Make the dip shallower at 2 seconds. Let the plane linger half a second above the last roof. Keep the first preview and show me a second one. Record my feedback, the current version and the next step in the project.

**Tomorrow**, open the same film folder in Codex and start a new chat.

> Read AGENTS.md, the shot’s Studio/status.json, plan and last notes. Show me the latest preview and where we stopped. Continue only the next agreed step.

## 3 · Add software when needed

Planning and the ZIP browser preview need no extra production software. The ZIP includes no installers or large models. Before downloading anything, send this.

> Check my system, processor and existing versions using the computer’s own tools first. Check common app folders too. Tell me what this step needs, what’s missing and where to get it. Follow existing permissions. Ask before any new download, install or upgrade. Avoid duplicates. After setup, test the tools and record the versions in my project.

Install the needed item yourself or tell Codex “Please help install only the missing item we just agreed on.” Handle system permission prompts yourself. Keep installers outside the library.

- **Create or check a project with scripts** — use [Python 3.11+](https://www.python.org/downloads/). On [Windows](https://docs.python.org/3/using/windows.html) open the Python install manager installer and choose Install. Have Codex confirm a compatible Python runtime is installed too. On [Mac](https://docs.python.org/3/using/mac.html) open the universal2 package. On [Linux](https://docs.python.org/3/using/unix.html) use the distribution’s packages. Leave system Python alone. Ask Codex to report the runtime version and run `Tools/check.py`.
- **Model and render in 3D** — choose a compatible stable [Blender](https://www.blender.org/download/) build. Use the Windows installer matching the processor, drag the Mac app to Applications or extract the Linux package. Open Blender and check its version. If Codex cannot find it by name on Mac, ask it to check [inside the app](https://docs.blender.org/manual/en/latest/advanced/command_line/launch/macos.html) at `/Applications/Blender.app/Contents/MacOS/Blender`.
- **Export and inspect video** — use [FFmpeg’s download page](https://ffmpeg.org/download.html). Choose a Linux package or a linked third-party Windows or Mac build for your processor. Extract both FFmpeg and [ffprobe](https://ffmpeg.org/ffprobe.html) and tell Codex where they are. Ask for both versions and a short test export with a duration and track check.

## 4 · From preview to finished episode

**Make the actual shots.** The HTML was a motion study. Plan the ending and review the whole sequence before spending time on final quality.

> Add a second shot where the plane lands on a windowsill. Save our plan and test the cut cheaply. Show me both shots together. After I approve the motion, make the final video shots and show me each version with its name.

**After watching the final shot**, approve one exact version at a time. Have Codex name it first if there is any doubt.

> I approve the final shot version we just reviewed. Keep its editable Build/ method and settings, asset and tool versions, review record and output. Rehearse rebuilding in an empty location. Show me the result and the proposed Finished/ and status changes before adopting it. Keep drafts and earlier edits.

After checking the result, say “Adopt only the verified version, register it and check the project. Keep existing edits pinned.” The template can prepare and check files. Adoption and the actual rebuild still need your project’s steps.

**Once each shot is approved**, ask for the complete episode.

> Use the approved shots in Make/S01/EP001/Editing/. Save the cut order, exact versions, edit-only sources, original sound and subtitle tracks, mix and export settings. Export a new episode to Make/S01/EP001/Delivery/. Check playback and sync. Send me the file link.

Open the new file in **Delivery** and watch through the last frame. Try each soundtrack and subtitle choice you requested. Keep a separate backup of the project and deliveries.

## 5 · Check recovery before considering cleanup

> Keep the original project intact. In a fresh location rebuild each approved shot and the episode using only saved methods, locked inputs and tools, and editing records. Use no Processing/, old exports or caches as inputs. Compare file hashes, pictures, sound, subtitles and timing against the trusted review record. Play the results and list any gaps.

A check alone cannot recreate missing artwork or recordings. Keep shared originals in `Materials/`, records in `Studio/`, and the approved methods in each shot’s `Finished/`. Check hidden links in the edit manually. Never empty `Processing/` just because a video played.

Ask Codex to show which episodes still need an edit review (`pending_edits`). Check each episode’s music, dialogue, subtitles and linked files with it. While any review is open, keep all shared assets. The [edit inventory procedure](FORMAT.md) records what you have checked.

> List only unused caches proven reproducible. Check active jobs, all shots and edits, releases, archive holds, backups and recovery results. Show sizes and reasons. Keep uncertain items. Delete nothing without my separate approval.

**If the toolkit moves**, ask Codex to verify its new folder and reconnect from this project. The full generator sets an optional private link in `Studio/toolkit.local.json`. Leave it out of shared copies. A ZIP starts unlinked. You can continue without the catalog. Reconnecting preserves locked inputs and tools.

**For another film**, repeat step 1 with a new name and a clean copy. Keep this project intact.
