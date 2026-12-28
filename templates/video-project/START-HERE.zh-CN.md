# 用 Codex 做第一段动画

[English](START-HERE.md) · 简体中文 · [日本語](START-HERE.ja.md)

**已经用 Codex 打开了工程？** 直接告诉它你想拍什么。短片和系列用同一个工程，镜头和集数以后随时可以增加。

> 请读 AGENTS.md。如果我还没说想拍什么，先问我。直接用这个工程，给我一个第一镜的构思，等我反馈后再渲染。

如果想先练习，可以跟着下文做《**屋顶纸飞机**》。让一架橙色纸飞机掠过屋顶，俯冲，再爬升，做成一段能在浏览器里播放的 5 秒预演。

工具库帮你查软件、素材、方法和实测。模板给你一套放作品的文件夹。你在聊天里描述想法，Codex 在作品文件夹里制作。故事怎么讲、画面是否满意、保留哪一版，由你决定。

## 0 · 我从零开始

**我已有 Codex**　能打开本机文件夹，就直接去第 1 步。

1. 打开 [ChatGPT 桌面应用指南](https://learn.chatgpt.com/docs/app)，选适合电脑的版本，下载后打开安装程序，按提示操作。Windows 在「设置 → 系统 → 系统信息」查看系统类型。[Mac](https://help.openai.com/en/articles/9275200-downloading-the-chatgpt-macos-app) 在苹果菜单的「关于本机」查看芯片和系统版本。[Linux 预览版](https://learn.chatgpt.com/docs/linux/linux-app) 要核对发行版及 x64 或 ARM64。需要命令行或管理员权限时，请管理员协助。
2. 打开 ChatGPT，用 ChatGPT 账号登录。还没有账号就先注册。按[官方入门说明](https://learn.chatgpt.com/docs/quickstart)在侧栏选 **Codex**。这套本机练习无需 API 密钥。找不到 Codex 时，检查[账号方案和工作区权限](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)，或请管理员协助。
3. 在 Codex 找「打开文件夹」。支持本地文件夹时也可以用[快捷键](https://learn.chatgpt.com/docs/app/commands) Ctrl+O，Mac 用 ⌘O。看到选文件夹的窗口就准备好了。按下一步选位置，只开放需要的目录。

## 1 · 打开作品工程

### A · 只下载空白工程，第一次试做最简单

1. 已经有 `video-project.zip` 就不用再下载。工具库网页里依次点「使用 Codex 创建我的动画 → 设置工程 → 我只下载了空白工程 → 下载空白工程 ZIP」。
2. 解压 ZIP。Windows 右键选「全部解压缩」，Mac 双击，Linux 选「解压」。找到同时含 `AGENTS.md`、`Make/`、`Materials/` 和 `Studio/` 的那层文件夹。把它整个移到工具库外，改名为「**屋顶纸飞机**」。双击里面的 `START-HERE.html` 就能离线读本指南。
3. 在 Codex 里打开「**屋顶纸飞机**」，在这个文件夹下新建聊天。把下面这段粘贴到对话框里发送。看到第一镜建议后，继续留在这里做。

> 请核实当前是工具库外的空白工程。读 AGENTS.md 和 Studio/project.json。片名为空时填「屋顶纸飞机」。直接在这里工作，不要再套一层工程。先用系统自带方式检查已有软件，无需先运行 Python。给我一个橙色纸飞机的开场建议，暂不安装、下载或渲染。

### B · 下载完整工具库，方便查资料、开新片

1. 打开 [GitHub 仓库](https://github.com/leechen298/agent-video-toolkit)，按[下载说明](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives)点 **Code → Download ZIP**。全部解压，找到同时有 `avt`、`templates/` 和 `docs/` 的文件夹。双击其中的 `docs/index.html`，在语言菜单选简体中文。
2. 在工具库外新建一个能保存文件的文件夹「**我的动画**」。在 Codex 里打开「**我的动画**」。先别建「屋顶纸飞机」，这个文件夹留给 Codex 创建。
3. 回到网页，点「浏览工具库 → 制作方案 → 使用 Codex 创建我的动画 → 我已有 Codex → 我有完整工具库」。练习时可填作品名「屋顶纸飞机」。作品名和创意都可以留空。
4. 点「**复制提示词**」，粘贴到 Codex「我的动画」的对话框里发送。复制失败时点「全选」，按 Ctrl+C，Mac 用 ⌘C。缺 Python 可看第 3 步，或改走 A。重名就换个新名字。
5. 按 Codex 给出的位置打开新工程，例如「**我的动画 → 屋顶纸飞机**」。在这里继续聊。你可以沿用习惯的目录，也可以参考[文件整理建议](README.zh-CN.md)。

## 2 · 让第一镜动起来

在「屋顶纸飞机」里发送下面这段。网页「预演和交付 → 首镜 5 秒预演」也有示例。

> 读 AGENTS.md、首镜状态和计划。做一段 5 秒预演，让一架橙色纸飞机掠过屋顶，先俯冲再爬升。做成一个能离线播放的网页，带「播放」和「重播」按钮。存到 Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/Previews/first-look.html。只写入空的预演目录，保留可能已有的 .gitkeep 占位文件，已有作品就停下。不要安装、下载或覆盖文件。检查播放后给我文件链接。

点链接，或双击工程里的 `first-look.html`。先点「播放」再点「重播」，两遍都能看到飞机俯冲再爬升就成功了。只看到文字时，用浏览器打开文件。如果画面不动，把现象告诉 Codex，请它离线检查这个网页。预演是按你的要求新做的，空白 ZIP 里没有影片。

**试改一处。** 对照两版再选。

> 第 2 秒俯冲幅度小一点，在最后一座屋顶上方多停半秒。保留原稿，另出一版预演给我对比。把我的意见、当前版本和下一步记在工程里。

**第二天续做**，在 Codex 打开同一个作品文件夹，新建聊天。

> 读 AGENTS.md、镜头的 Studio/status.json、计划和上次记录。给我最近一次预演的链接，说说上次做到哪了。只接着做约好的下一步。

## 3 · 要用什么，再装什么

策划和空白 ZIP 的浏览器预演无需额外制作软件。ZIP 不含安装包或大模型。下载前先发这段。

> 先用电脑自带的方式核对系统、处理器和已有版本，也查常见的应用安装位置。说清这一步需要什么、缺什么、从哪获取。按已有授权操作，超出授权的下载、安装或升级先问我，避免重复安装。装好后试用，把版本记在我的工程里。

可以自己安装，也可以说「请只帮我安装刚才确认缺少的那一项」。系统要求授权时自己处理，安装包留在工具库外。

- **用脚本建工程、做检查**时用 [Python 3.11 或更新版本](https://www.python.org/downloads/)。[Windows](https://docs.python.org/3/using/windows.html) 打开 Python 安装管理器的安装包，点「安装」。再让 Codex 确认能实际运行的 Python 也已装好。[Mac](https://docs.python.org/3/using/mac.html) 打开 universal2 安装包。[Linux](https://docs.python.org/3/using/unix.html) 用发行版提供的软件包。保留系统的 Python。请 Codex 报出实际版本并运行 `Tools/check.py`。
- **做三维模型或渲染**时选择与电脑兼容的 [Blender 稳定版](https://www.blender.org/download/)。Windows 按处理器选安装包，Mac 拖到「应用程序」，Linux 解压对应版本。打开 Blender 看版本。Mac 上按名称找不到时，请 Codex 查[应用内的程序](https://docs.blender.org/manual/en/latest/advanced/command_line/launch/macos.html) `/Applications/Blender.app/Contents/MacOS/Blender`。
- **导出和检查影片**时打开 [FFmpeg 下载页](https://ffmpeg.org/download.html)。Linux 选发行版软件包。Windows 和 Mac 可从官网列出的第三方下载点选适合处理器的版本。解压后把 FFmpeg 和 [ffprobe](https://ffmpeg.org/ffprobe.html) 的位置告诉 Codex。请它核对两者的版本、试导一小段，再检查时长和音轨。

## 4 · 从预演到整集成片

**制作正式镜头。** 网页预演用来看动作。先想好结尾，看过连起来的效果再做正式画面。

> 加第二镜，纸飞机落在窗台上。保存计划，先低成本试剪，给我看两镜连播。等我确认动作后再制作正式视频，逐镜给我看片并标明版本。

**看完正式镜头后**再逐个确认具体版本。分不清版本时先让 Codex 说清镜号和版本号。

> 我批准刚看过的这个正式镜头版本。保留采用的 Build/ 可编辑工程、方法、参数、素材与工具版本、验收记录和成片。在空目录试着重建。采用前给我看结果和 Finished/、状态登记的变更方案。保留在制版和旧剪辑。

核对后可以说「只采用已核验的这个版本，更新登记并检查工程。已有剪辑继续用原来选定的版本」。模板能整理和校验文件。采用版本和实际重建仍要按作品的具体方法操作。

**全部镜头定稿后**，再要整集成片。

> 在 Make/S01/EP001/Editing/ 按定稿镜头剪辑。保存镜头顺序和版本、剪辑独用素材、原始音轨和字幕、混音与导出设置。把整集另存到 Make/S01/EP001/Delivery/。核对播放和同步后发我文件链接。

在 **Delivery** 里打开新文件，看到最后一帧。逐个切换你要求的音轨和字幕。工程与成片另做备份。

## 5 · 先验证能恢复，再考虑清理

> 保持原工程不动。在全新目录里，只用定稿方法、锁定输入、工具和剪辑记录，逐镜重建，再恢复整集。不要拿 Processing/、旧成片或缓存当输入。对照独立保存的验收记录，比对文件摘要、画面、声音、字幕和时间。实际播放，列出差异和缺项。

检查通过也不能凭空找回丢失的原画或录音。保留 `Materials/` 的共用原件、`Studio/` 的登记、各镜头 `Finished/` 中的定稿方法。人工核对剪辑里隐含的引用。能播放成片也不能直接清空 `Processing/`。

让 Codex 列出还有哪些集的剪辑没有核对完（`pending_edits`）。一起逐集确认配乐、对白、字幕和链接的文件。有一集没查清，就先保留全部共享素材。核对结果按[单集剪辑盘点步骤](FORMAT.zh-CN.md)保存。

> 只列出已证明能重做且闲置的缓存。核对运行中的任务、全部镜头和剪辑、各版定稿、归档保留项、备份和恢复结果。列出大小和理由，没把握的先保留。没有我另行批准，什么都不要删。

**工具库搬家了**，不影响继续制作。需要查资料时可以请 Codex 重新查找。完整工具库生成的工程用 `Studio/toolkit.local.json` 保存可选的本机位置，分享工程时排除它。空白 ZIP 没有关联。

**要做下一部作品**，回到第 1 步，另起名字，用全新的副本，保留这部作品。
