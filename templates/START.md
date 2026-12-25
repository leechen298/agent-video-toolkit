# Start a short film · 短片入门 · 短編を作る

[English](#english) · [简体中文](#简体中文) · [日本語](#日本語)

## English

Open the new **film folder** in Codex. Look for `AGENTS.md`, `Make/` and `Studio/` together. This is the **Short film** layout. Keep your work, originals, caches and exports in this project, outside the read-only toolkit. Start a new chat here.

### Plan and play the first shot

> Read AGENTS.md. Confirm the action, duration, picture size and review criteria with me. Check existing assets and methods. Record the first shot’s goal and plan. List missing inputs, permissions and likely disk use. No downloads, rendering or deletion yet.

Once you agree, try **Paper Flight** or describe your own idea.

> Make a five-second preview of an orange paper plane dipping and climbing over rooftops. Save one self-contained offline page with Play and Replay at Make/SEQ01/open/Shots/first/Processing/v001/Previews/first-look.html. Write only to the empty preview folder. Stop if it holds work. No downloads, installs or overwrites. Check playback and give me the file link.

Open the link or double-click `first-look.html` in a browser. Play it twice. Try “Make the dip shallower at 2 seconds. Keep both versions and record my feedback.” Tomorrow, open this same project and ask “Read the current status and plan, show me the latest preview and continue the next agreed step.”

### Use only the tools you need

The browser preview needs no production software. Ask Codex to check existing versions first using system tools and common app folders, including Blender.app on Mac. Have it explain gaps and get any missing permission before downloading, installing or upgrading. Use the build for your system and processor. Ask it to verify and record the actual versions.

- [Python 3.11+](https://www.python.org/downloads/) runs the project checks below. [Blender](https://www.blender.org/download/) is for 3D. For video, use [FFmpeg](https://ffmpeg.org/download.html) and [ffprobe](https://ffmpeg.org/ffprobe.html) to export and check a short sample. Some linked builds come from third parties.
- Full-toolkit creation adds an optional private `Studio/toolkit.local.json`. Exclude it from shared copies. Ask Codex to check link status and verify the location and version before reconnecting a moved or changed library. You can continue without the link. It never replaces locked tools or inputs.

### Make and review the film

1. Register unique segment and shot IDs in `Studio/project.json`. The first segment is `Make/SEQ01/open/`. Its first shot is `Shots/first/`. Write the shot’s `goal` in its own `Studio/status.json`.
2. In each unit’s `Processing/v001/`, use `Research/sources.json` and `Plans/plan.json` for research and planning. Replace the `manifest.json` placeholders of 1920×1080, 24 fps and 0 frames with actual values. Choose a renderer. Save the working method, editable files and settings in `Build/`. Complete `Build/recipe.json` before changing `planning` to `ready`.
3. Read `Materials/AGENTS.md` and create categories as needed. Register originals and tools in `Studio/assets.json` and `Studio/tools.json`. Pin each version’s inputs and tools. Use `FORMAT.md` for details.
4. Watch and approve the actual video shots individually. Rehearse each release, then pin the exact approved versions in order in the segment manifest’s `children`. Ask Codex to save the source tracks and edit settings, export the segment and check playback and sync. The first draft defaults to `Make/SEQ01/open/Processing/v001/Output/movie.mp4`. After adoption, look under that segment’s `Finished/v001/Output/` or the version and file named in its manifest.
5. The read-only checker assumes constant frame rates and whole shots cut together. Adapt the checks for other edits. `Tools/stage_release.py` prepares a release after review. You still need a real rebuild. Follow `Rules/Release.md` to rebuild shots and segment in a clean copy without `Processing/`, previous exports or caches. Compare timing, picture, sound and subtitles before switching versions.

Back up originals, tools, project files, locks and outputs separately. Ignore rules and placeholders cannot restore a file. Cache size alone never authorizes removal. Check active jobs, shared inputs and archive holds. Preserve uncertain items and unfinished work. Delete nothing without separate approval.

## 简体中文

在 Codex 打开新建的**作品文件夹**，确认里面同时有 `AGENTS.md`、`Make/` 和 `Studio/`。这里采用「短片」结构。公共工具库只读，作品、素材原件、缓存和成片都留在库外自己的工程里。在这里新建聊天。

### 先想好第一镜，再看预演

> 请读 AGENTS.md。和我确认第一镜的动作、时长、画幅和验收标准。查现有素材与可用方案，记下首镜目标和计划。列出缺少的输入、所需授权和预计磁盘用量。暂不下载、渲染或删除。

商量好后，试试《屋顶纸飞机》，也可以换成自己的创意。

> 做一段 5 秒预演，让橙色纸飞机掠过屋顶，先俯冲再爬升。保存为带「播放」和「重播」按钮的单个离线网页，位置是 Make/SEQ01/open/Shots/first/Processing/v001/Previews/first-look.html。只写入空的预演目录，已有作品就停下。不要下载、安装或覆盖。检查播放后给我文件链接。

点链接，或双击 `first-look.html` 用浏览器连看两遍。想改时说「第 2 秒俯冲幅度小一点。保留两版，记下我的反馈」。明天打开同一工程，新建聊天说「读当前状态和计划，给我看上次预演，接着做约好的下一步」。

### 缺什么再装什么

浏览器预演无需额外制作软件。先让 Codex 用系统自带方式查已有版本，也查常见安装位置，包括 Mac 的 Blender.app。请它解释缺项，在授权范围内下载、安装或升级。没有授权先问。按系统和处理器选版本，装好后请它实测并记录版本。

- 文末的工程检查需要 [Python 3.11 或更新版本](https://www.python.org/downloads/)。三维制作用 [Blender](https://www.blender.org/download/)。视频用 [FFmpeg](https://ffmpeg.org/download.html) 试导一小段，再用 [ffprobe](https://ffmpeg.org/ffprobe.html) 检查。下载页列出的部分版本由第三方提供。
- 用完整工具库创建时会生成可选的本机私有关联 `Studio/toolkit.local.json`，分享副本时排除它。工具库搬家或更新后，请 Codex 查关联状态，核实位置和版本，再重新关联。没有关联也能继续制作，锁定的工具和输入保持不变。

### 制作和验收短片

1. 在 `Studio/project.json` 登记段落和镜头，编号不能重复。首段为 `Make/SEQ01/open/`，首镜是其下的 `Shots/first/`。在首镜自己的 `Studio/status.json` 填 `goal`。
2. 段落和镜头各有 `Processing/v001/`。调研记在 `Research/sources.json`，计划写在 `Plans/plan.json`。把 `manifest.json` 中的 1920×1080、24 fps、0 帧换成实际规格。选好渲染器，把有效方法、可编辑工程和参数放进 `Build/`。补齐 `Build/recipe.json` 后再将 `planning` 改为 `ready`。
3. 读 `Materials/AGENTS.md`，素材按需建类。在 `Studio/assets.json` 和 `Studio/tools.json` 登记原件与工具，每版锁定实际使用的输入和工具。细则见 `FORMAT.md`。
4. 逐镜看过正式视频、确认定稿并演练恢复后，按顺序把选定的版本写进段落清单的 `children`。让 Codex 保存源音轨和剪辑设置，导出短片并实播检查同步。首段第一版默认输出到 `Make/SEQ01/open/Processing/v001/Output/movie.mp4`。采用定稿后查段落的 `Finished/v001/Output/`，实际版本和文件名以清单为准。
5. 只读检查器按恒定帧率、整镜顺接核对。剪法变化时同步调整检查。审片后用 `Tools/stage_release.py` 整理定稿，还要实际重建。按 `Rules/Release.md` 在干净副本里恢复镜头和段落，不读 `Processing/`、旧成片或缓存。核对时间、画面、声音和字幕，再切换版本。

原件、工具、工程、锁定清单和成片另做备份。忽略规则和占位文件无法恢复数据。缓存大小不能决定能否清理。先查在跑任务、共用素材和归档保留项，保留未完成的工作和拿不准的文件。没有另行批准，什么都不要删。

## 日本語

Codex で新しい**作品フォルダー**を開き、`AGENTS.md`、`Make/`、`Studio/` が並んでいることを確認します。ここでは「短編」の構成を使います。ツールキットは読み取り専用にし、作品、原本、キャッシュ、出力はその外の個人プロジェクトに置きます。ここで新しいチャットを始めます。

### 最初のカットを計画して試写する

> AGENTS.md を読んで、最初のカットの動き、長さ、画面サイズ、確認点を私と決めてください。既存の素材と手法を調べ、狙いと計画を記録し、不足する入力、必要な許可、容量の見込みを教えてください。まだダウンロード、レンダー、削除はしないでください。

合意したら『屋根と紙飛行機』を試すか、自分の案に置き換えます。

> オレンジの紙飛行機が屋根をかすめ、降下してまた上昇する 5 秒の試写を作ってください。再生とリプレイができる単独のオフラインページを Make/SEQ01/open/Shots/first/Processing/v001/Previews/first-look.html に保存します。空の試写フォルダーだけに書き込み、作品があれば止めてください。ダウンロード、インストール、上書きはせず、再生を確認してリンクをください。

リンクか `first-look.html` をブラウザーで開いて 2 回再生します。「2 秒目の降下を浅くしてください。両方の版を残して指摘を記録してください」と頼んでみましょう。翌日は同じ作品で新しいチャットを開き「現状と計画を読み、直近の試写を見せて、合意した次の作業を進めてください」と伝えます。

### 必要なソフトを用意する

ブラウザーでの試写に制作ソフトは不要です。まず Codex に OS の機能で導入済みの版を調べ、Mac の Blender.app など通常の保存先も探してもらいます。不足分の説明を受け、未承認のダウンロード、導入、更新は先に相談します。OS とプロセッサーに合う版を選び、動作確認と版の記録を頼みます。

- 文末の検査は [Python 3.11 以上](https://www.python.org/downloads/)、3D 制作は [Blender](https://www.blender.org/download/) を使います。動画は [FFmpeg](https://ffmpeg.org/download.html) で短く書き出し、[ffprobe](https://ffmpeg.org/ffprobe.html) で確認します。配布案内には第三者提供の版もあります。
- ツールキット一式から作成すると、任意の非公開の連携情報 `Studio/toolkit.local.json` ができます。共有するコピーからは除きます。移動や更新の後は Codex に状態、場所、版の確認を頼んでから再接続します。接続なしでも制作でき、固定したツールと入力は変わりません。

### 短編を制作して確認する

1. `Studio/project.json` に区間とカットを一意の ID で登録します。最初の区間は `Make/SEQ01/open/`、最初のカットはその中の `Shots/first/` です。カット内の `Studio/status.json` の `goal` に狙いを書きます。
2. 各区間とカットの `Processing/v001/` で調査は `Research/sources.json`、計画は `Plans/plan.json` に記録します。`manifest.json` の仮値 1920×1080、24 fps、0 フレームを実際の値に更新します。レンダラーを選び、手順、編集データ、設定を `Build/` に置きます。`Build/recipe.json` を記入してから `planning` を `ready` に変えます。
3. `Materials/AGENTS.md` を読み、素材の分類を必要に応じて追加します。原本とツールを `Studio/assets.json` と `Studio/tools.json` に登録し、版ごとに入力とツールを固定します。詳細は `FORMAT.md` を参照してください。
4. 本番のカットを一つずつ見て承認し、復元を試したら、採用する版を区間のマニフェストの `children` に順に記録します。元の音声と編集設定の保存、短編の出力、再生と同期の確認を頼みます。初回の出力先は `Make/SEQ01/open/Processing/v001/Output/movie.mp4`、確定後は区間の `Finished/v001/Output/` です。実際の版とファイル名はマニフェストで確認します。
5. 読み取り専用の検査は一定のフレームレートで各カットを全尺つなぐ前提です。別の編集には検査方法も合わせます。確認後に `Tools/stage_release.py` で確定版を準備し、実際に復元を試します。`Rules/Release.md` に従い、新しいコピーで `Processing/`、旧出力、キャッシュを使わずに各カットと区間を復元し、時刻、画、音、字幕を確認してから切り替えます。

原本、ツール、作品データ、固定した一覧、出力は別途バックアップします。除外設定や空のファイルでは復元できません。容量だけで削除を決めず、実行中の作業、共有素材、保管指定を確認します。未完成の作業や不明なファイルは残し、別途承認を得るまで削除しません。

## Optional checks · 可选检查命令 · 任意の検査コマンド

Run in the film folder, or ask Codex to do it. Use the last command only if `Tools/toolkit.py` exists.  
在作品文件夹运行，或请 Codex 代劳。有 `Tools/toolkit.py` 时才运行最后一条。  
作品フォルダーで実行するか Codex に頼みます。`Tools/toolkit.py` がある場合だけ最後の行も実行します。

```sh
python3 -B Tools/check.py
python3 -B Tools/check.py --cache-report
python3 -B Tools/toolkit.py status
```
