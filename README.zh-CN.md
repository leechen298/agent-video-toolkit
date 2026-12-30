# Agent Video Toolkit · 视频制作工具库

[English](README.md) · 简体中文 · [日本語](README.ja.md)

**Agent Video Toolkit** 是面向视频创作者和 AI Agent 的公共资源库。按需查找工具、模型、素材、制作方法和测评报告，沿用自己的创作流程。

[浏览工具库](https://leechen298.github.io/agent-video-toolkit/#/browse?lang=zh) · [Agent 使用说明](guides/agents.zh-CN.md)

用 Codex 打开已有工程或新文件夹。在[首页](https://leechen298.github.io/agent-video-toolkit/?lang=zh)点「复制给 Codex」，回到对话框粘贴并发送，接着说说你想拍的第一个画面。

首页的 15 秒无声动画演示了这段对话。先说想让一辆红色小车穿过雪山，看到第一镜后，再让车开慢一点，把时间换成日落。演示可以暂停或跳段，播放时不会实际生成影片。

在首页点「雪山小车」看 4 秒 3D 短片，或点「屋顶纸飞机」看 5 秒 2D 动画。点播放才会听到各自的原创配乐。两个弹窗都能查看和复制对应的 Codex 指令。纸飞机动画和配乐都在一个可离线播放的网页文件 `paper-plane.html` 里。

<details>
<summary>照着示例制作 4 秒有声 3D 小车短片</summary>

在首页点「雪山小车」，或进入[浏览工具库 → 制作方案](https://leechen298.github.io/agent-video-toolkit/#/browse?kind=recipe&lang=zh)，展开「3D 小车示例」。可从播放区下载 MP4，只有在线版显示 Blender 脚本链接。

<a href="https://leechen298.github.io/agent-video-toolkit/#/browse?kind=recipe&lang=zh"><img src="web/examples/highland.jpg" alt="下一站，雪山。一辆红色露营车驶过雪山脚下。" width="520"></a>

1. **先看片。** 在浏览器里点「播放有声示例」，听英文配音、行车声和配乐。网页字幕跟随你选择的语言。
2. **照着做。** 点「复制给 Codex 的指令」。在工具库外新建一个空文件夹，用 Codex 打开，粘贴并发送。
3. **看自己的版本。** 打开 `MyDrive/highland.mp4`，留好能继续修改的 `MyDrive/highland.blend`。还可以说“镜头退远一点，让我看到山顶”。

看示例只要浏览器。自己做时，Codex 会检查 Blender 和 FFmpeg，缺软件会先问你是否安装。小车的画面会重新渲染，声音沿用示例。

离线时，Codex 先检查当前文件夹。如果缺少文件，它会询问本机工具库的位置，只从 `docs/examples/` 复制缺少的文件，不联网，也不覆盖已有文件。

</details>

<details>
<summary>用空白模板做自己的故事</summary>

## 做出第一段动画

[从这里开始，新电脑也能跟着做](templates/video-project/START-HERE.zh-CN.md) · [工程使用指南](templates/video-project/README.zh-CN.md)

想先看看效果？解压完整工具库，双击 `docs/index.html`，切换到简体中文，点「浏览工具库 → 制作方案 → 使用 Codex 创建我的动画 → 看 5 秒纸飞机示例」，再点「播放」。这段示例可以离线观看，空白工程 ZIP 里不含示例作品。

打开 [ChatGPT 桌面应用](https://learn.chatgpt.com/docs/app)，登录后选择 **Codex**。已经有 Codex 就直接选下面一种方式。两种都不用自己敲命令。

- **只下载空白工程**　[获取 video-project.zip](docs/downloads/video-project.zip)。在 GitHub 文件页可点[右上角的下载图标](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-files-from-github#downloading-a-single-file)。解压后找到同时含 `AGENTS.md`、`Make/`、`Studio/` 的文件夹，把它移到工具库外，改名为「**屋顶纸飞机**」。双击 `START-HERE.html` 可以离线看指南。在 Codex 直接打开「**屋顶纸飞机**」，这就是你的工程，无需再建一层。
- **下载完整工具库**　在仓库首页点 [Code → Download ZIP](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives)，全部解压后双击 `docs/index.html`。切到简体中文，点「浏览工具库 → 制作方案」打开「[使用 Codex 创建我的动画](docs/index.html#start/zh/ready) → 我已有 Codex → 我有完整工具库」。在工具库外新建「**我的动画**」文件夹，用 Codex 打开。回到网页，练习时可以填作品名「屋顶纸飞机」。作品名和创意均可留空。点「复制提示词」，粘贴到当前文件夹的 Codex 对话框里发送。网页只生成文字。Codex 创建工程需要 Python 3.11 或更新版本。收到回复后，在 Codex 改为打开新建的「**我的动画 → 屋顶纸飞机**」。

**在作品文件夹里**新建 Codex 聊天，粘贴下面这段。用空白工程做这个练习，无需 Python 或 Blender。

> 请确认当前是工具库外我自己的空白工程。读 AGENTS.md 和首镜计划。做一段 5 秒预演，让橙色纸飞机掠过屋顶，先俯冲再爬升。保存为带「播放」和「重播」按钮的单个离线网页，位置是 Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/Previews/first-look.html。只写入空的预演目录，保留可能已有的 .gitkeep 占位文件，已有作品就停下。不要下载、安装或覆盖文件。检查播放后发我链接。

用浏览器打开文件，连看两遍。告诉 Codex 第几秒要改哪里。第二天打开同一工程，让它读镜头状态、给你看上次的预演。逐镜看过正式画面再确认定稿，最后让它把整集成片放到 `Make/S01/EP001/Delivery/`。

### 空白工程里有什么

工程起步时有一集、一个段落和一个镜头。短片用这一集就够了，后续按剧情需要增加镜头或集数。

```text
AGENTS.md                    Codex 的工作说明
Design/                      故事与美术规划
Materials/                   共用素材原件
Studio/                      工程、素材和工具登记
Make/
└── S01/                     第 1 季
    └── EP001/               第 1 集
        ├── Editing/         剪辑、音轨、字幕和调色
        ├── Delivery/        整集成片
        └── Sequences/SQ010/ 剧情段落
            └── Shots/SH0010/         第一镜
                ├── Processing/v001/  在制版、Build/ 制作方法和预演
                └── Finished/         定稿前为空
```

每次定稿都要保留采用的方法、参数、锁定的输入和验收记录。另做备份，先单独[演练恢复](templates/video-project/FORMAT.zh-CN.md)，再决定是否授权清理。成片能播也不能直接清空 `Processing/`。

<a href="benchmarks/glb-imports.json"><img src="benchmarks/images/tevy-hatchback.png" width="28%" alt="红色两厢车导入试渲"></a>
<a href="benchmarks/glb-imports.json"><img src="benchmarks/images/tevy-street-lamp.png" width="28%" alt="解压几何和纹理后的街灯"></a>
<a href="benchmarks/screening.json"><img src="benchmarks/images/ph-wooden-crate-01.png" width="28%" alt="木箱材质与多通道检查"></a>

*本机导入试渲的小图。原模型和来源见[汽车与街灯](catalog/tevy.json)、[木箱](catalog/objects.json)条目。*

</details>

<details>
<summary>查找工具、运行检查和参与贡献</summary>

离线网站和 Python 命令行共用同一套英、中、日三语条目。Agent 可以调用命令行，也可以直接读取导出的 JSON。

**让每个镜头都能接着做。** 可以沿用自己的目录，也可以参考[工程文件整理建议](templates/video-project/README.zh-CN.md)。让 Agent 记下素材位置、最新预演和已采用的版本。

## 直接浏览

下载仓库后，保留完整的 [docs](docs/) 文件夹，双击 **`docs/index.html`** 即可离线查看。浏览器需启用 JavaScript。网页默认英文，可在语言菜单切换简体中文或日文。指定语言的链接会优先使用链接里的语言。无需启动服务、登录或安装前端依赖。在 GitHub 仓库里点 HTML 文件会看到源码。

在[首页](docs/index.html#/home?lang=zh)就能复制指令。想用模板或看纸飞机示例，点「浏览工具库 → 制作方案 → 使用 Codex 创建我的动画」。工具详情里可以展开使用说明，制片指南章节里可以展开两镜练习。首页和工具库页脚都能打开「开发者文档」。

点「浏览工具库」，试着搜 **KTX2**，筛选有关联实测的资源，打开「街灯」。[第一次测试](benchmarks/compatibility.json)显示格式检查零错误，Blender 却导入失败。校验器没覆盖两项压缩扩展。[解压后](benchmarks/glb-imports.json)成功读入三张纹理，仍有两条警告。用在夜景前，还得单独测试灯光。

在 2 到 4 个条目上点击「加入对比」，从底栏打开对比表，并排查看费用、许可和测试结果。你可以移除单项或清空选择。浏览器允许时，选择会保存在本地。页脚的「导出全部条目 · JSON」会导出完整索引，不含对比选择和搜索记录。

## 在制作工程里调用

命令行默认英文，加 `--lang zh` 可选中文，`--lang ja` 可选日文。在工具库根目录运行下列命令，只需 Python 3.10 以上版本和标准库。在其他工程中，把 `avt` 换成工具库启动文件的路径即可。用稳定的条目编号建立关联，素材本地路径、具体工程参数、使用审批与验收结果由制作工程自己保管。

画面有塑料感时，告诉 Codex 哪里看着不对。从[画质诊断](docs/index.html#/item/material-lookdev?lang=zh)开始，每次只改一项，拿同一帧的前后画面做对照。

```sh
python3 avt show material-lookdev --lang zh
python3 avt related material-lookdev --kind recipe --json
python3 avt search KTX2 --kind catalog --tested --lang zh
python3 avt related tevy-street-lamp --kind benchmark --json
python3 avt show raw-street-lamp --lang zh
python3 avt search 街路灯 --lang ja
python3 avt search --tag manual-review
python3 avt search --kind catalog --exclude-manual --limit 5
python3 avt doctor
python3 avt check --json
python3 avt export
```

[命令行指南](guides/cli.zh-CN.md)有 Python 调用示例，其他语言可以读取[导出结构](schemas/export.schema.json)。查询时不会安装或执行条目中的工具。运行示例命令前请先检查参数和来源。

## 从制作问题出发

| 想做什么 | 从这里开始 | 可以查到什么 |
| --- | --- | --- |
| 规划一段动画并交给下一个人 | [14 篇制片指南](production-guide/README.zh-CN.md) | 两镜递卡练习，从动作到剪接，再对齐 144 帧和 288,000 个采样 |
| 制作短片或系列动画 | [新建工程](guides/project-starter.zh-CN.md) · [工程指南](templates/video-project/README.zh-CN.md) · [恢复说明](templates/video-project/FORMAT.zh-CN.md) | 添加镜头、共用原件，在独立目录核验定稿 |
| 找工具、模型或素材 | [第三方资源](catalog/) · [18 个制作分类](schemas/categories.json) | 出处、版本、平台、使用范围和试用方法 |
| 复现一种效果 | [制作方案](recipes/) | 要准备哪些输入，固定哪些条件，如何做对照 |
| 学习其他作者的办法 | [作品与技术拆解](showcase/) | 作者原始资料、制作过程和待复现部分 |
| 分辨哪些结论可以复用 | [测评记录](benchmarks/) · [31 件模型初筛](benchmarks/gltf-sample.csv) | 测过什么、哪里失败、还有哪些警告 |
| 在自己的机器上复测 | [生成本机报告](guides/test-report.zh-CN.md) | 实测数值、用时、缺失依赖与跳过原因 |

如果想用脚本创建空白工程，可以在工具库根目录用 Python 3.11 或更新版本运行以下命令，再打开新目录中的 README。

```sh
python3 -B templates/new_project.py ../MyFilm
```

## 运行通用工具

按需要单独安装依赖。每个工具都配有代码、命令示例和独立的测试输入。

| 工具 | 适用任务 | 依赖 |
| --- | --- | --- |
| [资源清单](tools/asset-ledger/README.zh-CN.md) | 查替换影响、相同内容与缺失文件，保留原件 | Python 和支持相应操作的 POSIX 系统 |
| [glTF 模型检查](tools/gltf-inspector/README.zh-CN.md) | 检查模型和贴图，另存解压后的 GLB | Python、Node.js 和锁定的 npm 依赖 |
| [同帧画面对照](tools/frame-compare/README.zh-CN.md) | 对比两版 PNG，检查目标区和保护区 | Python 和 FFmpeg |
| [原速视频对照](tools/motion-compare/README.zh-CN.md) | 上下同步播放，核对编码前后的局部亮度与暖亮面积 | Python、FFmpeg 和 FFprobe |
| [审片意见追溯与返修索引](tools/cut-trace/README.zh-CN.md) | 查意见落在哪个源帧和着色区间，按症状选排查方案 | Python |
| [三维模型试镜](tools/model-audition/README.zh-CN.md) | 远中近景对照原材质、灰模与侧光，可加环绕镜头 | Blender 和 Cycles |
| [遮挡与接触检查](tools/contact-check/README.zh-CN.md) | 用 CSV 采样表核对深度、可见编号和接触间距 | Python |
| [画面轨迹与折返](tools/motion-trace/README.zh-CN.md) | 比较目标与参照点的运动，检查折返与大小变化 | Python |
| [云层连续性](tools/cloud-continuity/README.zh-CN.md) | 比较同一区域的亮度突变与渐变 | Python |
| [试拍复用与补拍](tools/pilot-plan/README.zh-CN.md) | 找出多卷试拍的缺帧、连续区间和声音样本边界 | Python |
| [局部换画的保护区](tools/packet-guard/README.zh-CN.md) | 核对保护区画面包和完整 AAC 音轨 | Python 和 FFprobe |
| [EXR 检查](tools/exr-check/README.zh-CN.md) | 核对图层、通道和数值 | Python、OpenEXR 和 NumPy |
| [多语封装](tools/media-packager/README.zh-CN.md) | 一条画面配多种音轨和可切换字幕 | Python、FFmpeg 和 FFprobe |
| [视频质检](tools/video-qc/README.zh-CN.md) | 比对画面数据包、时间戳和解码情况 | Python、FFmpeg 和 FFprobe |
| [离线审片](tools/video-review/README.zh-CN.md) | 打开本机视频，按帧查看和导出意见 | 支持 JavaScript 的浏览器 |
| [渲染队列](tools/render-queue/) | 限制多个工程协同启动的并发任务数 | Python 和支持相应操作的 POSIX 系统 |
| [实测报告](guides/test-report.zh-CN.md) | 运行合成示例，区分失败和跳过的检查 | Python，选测项另配依赖 |

```sh
python3 -B examples/production/check_cut.py examples/production/cut.json
python3 -B examples/asset-ledger/demo.py
python3 -B examples/media/demo.py
python3 -B scripts/test_report.py --json
```

## 维护和分享

资料改在[六类原始记录](guides/architecture.zh-CN.md)里，按[贡献指南](CONTRIBUTING.zh-CN.md)验证。[web/](web/) 是独立的 React、TypeScript 和 Ant Design 前端工程。[构建命令](web/README.zh-CN.md)把静态站点输出到 `docs/`，网页资源使用相对路径。将构建结果推送至 GitHub 后，仓库管理者可以在 [GitHub Pages 设置](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)中选择 `main` 分支的 `/docs` 目录。本地构建不会自动发布。

资料调研、官方演示、作者案例、本地实测和制片验收分开标注。失败也计入实测。选用时请阅读结论和边界，带 `manual-review` 的条目仅供人工核查，跳过自动选用和下载。跨工程复用前请看[接入约定](guides/adapters.zh-CN.md)。

英文为主版本，修改时照[语言规范](guides/languages.zh-CN.md)同步核对简体中文和日文。

本项目原创部分采用 [Apache 2.0](LICENSE)。第三方资源和[随网页分发的组件](docs/licenses.txt)各自保留原许可，使用前请核对具体用途。大文件、模型权重、缓存、专有代码和私人制片记录留在仓库外。

</details>

[制片指南](production-guide/README.zh-CN.md) · [命令行](guides/cli.zh-CN.md) · [网页开发](web/README.zh-CN.md) · [贡献指南](CONTRIBUTING.zh-CN.md)
