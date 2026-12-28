# 工具库与发布规范 · v1

[English](architecture.md) · 简体中文 · [日本語](architecture.ja.md) · [命令行](cli.zh-CN.md) · [语言审校](languages.zh-CN.md) · [网站](../web/README.zh-CN.md)

创作者、AI Agent 和离线网站按同一个 ID 查阅同一条公开记录。工具库只读取自身的数据。使用方在自己的工作区保存项目文件、别名、选用结果和执行权限。

## 1. 数据来源与顺序

按表格顺序读取六个集合。各目录只收录直接位于其中的 `*.json` 文件，按文件名排序，保留每个 UTF-8 数组内的原始顺序。缺少的目录会跳过。子目录里的源代码和测试样例不进入索引。

| 数据来源 | `kind` | 用途 |
| --- | --- | --- |
| `catalog/*.json` | `catalog` | 第三方软件、模型、素材与服务 |
| `tools/*.json` | `tool` | 独立工具与适配器 |
| `recipes/*.json` | `recipe` | 可复现的制作方法与流程 |
| `benchmarks/*.json` | `benchmark` | 测试报告、结果与局限 |
| `showcase/*.json` | `showcase` | 公开作品与技术拆解 |
| `production-guide/*.json` | `guide` | 制片规划与资源管理 |

一条记录可以涉及多个制作阶段。[分类表](../schemas/categories.json)中每项包含 `id` 和三语 `title`，顺序固定如下。

    pre-production generative-ai 3d-modeling asset-libraries materials environments
    characters animation simulation vfx 2d-animation cinematography rendering
    compositing audio post-production quality-control pipeline

## 2. 记录格式

数据结构见[单条记录](../schemas/record.schema.json)、[集合](../schemas/collection.schema.json)和[导出](../schemas/export.schema.json)的定义。下面的精简示例是集合数组中的一个对象。库内已有 `ffprobe`，可用 `python3 -B avt show ffprobe --json` 查看完整记录。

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

每条记录必填 `id`、`kind`、`type`、`title`、`summary`、`categories`、`tags`、`evidence`、`links`、`related` 和 `sections`。JSON 对象中不允许重复的键或未定义的字段。

- `id` 在全部集合中唯一。`kind` 与目录对应。`type` 用于细分类型。`id` 和 `type` 只能使用 ASCII 小写字母和数字，单词之间用单个连字符连接。
- `title`、`summary` 和各节的 `heading`、`body` 都要按 `en`、`zh`、`ja` 的顺序填写非空文本。以英文为主。至少提供一节，保留换行，使用不含 HTML 的纯文本。可在每节增加 `code`，也可在整条记录增加 `command`。两者都保留原文供使用者审阅，禁止自动执行库中的内容。
- `categories`、`tags`、`related` 和 `platforms` 各自存放不重复的字符串。前两项至少各有一个值。`categories` 使用制作阶段 ID。`related` 中的每个 ID 都须指向库内其他记录，除下文要求的情形外可以留空数组。
- `links` 中的每项包含纯文本 `label` 和公开的 HTTPS `url`。链接不可带凭据或签名参数。`catalog` 条目及证据为 `official` 或 `community` 的记录至少提供一个来源，其余记录的链接数组可以为空。
- `catalog` 还须填写 `license`（不明确时写 `Check source`）、`cost`（`free`、`paid`、`mixed`、`unknown`）和 `platforms`（允许空数组）。其他类型可选填。再分发权限须另行确认。

## 3. 证据与文件

`evidence` 区分调研资料 `research`、官方资料 `official`、社区案例 `community`、本地实测 `local` 和实际制片使用 `production`。只有 `benchmark` 可填写 `verdict`（`pass`、`conditional`、`fail`、`inconclusive`）。标为 `local` 或 `production` 时，必须是 `benchmark`，含有效的 `date`（`YYYY-MM-DD`）、测试结论和至少一个关联 ID。请写清步骤、结果和限制，让他人可以独立判断。失败记录也要保留。决定是否采用前，须查看各项测试的结论与适用范围。

- 可选的 `entry` 指向仓库内已有的文件。集合文件与入口文件每个上限为 4 MiB。可选的 `thumbnail` 指向 `benchmarks/images/` 中已确认可公开的 PNG 或 WebP 文件，大小不超过 512 KiB。扩展名前的文件名只用 ASCII 小写字母、数字和连字符。使用以仓库根目录为基准的相对路径，按 `/` 分隔，禁止隐藏路径段、上级目录跳转和符号链接。私人资料、模型权重、安装包和缓存留在库外。
- 除特定必填情形外，`date` 与字符串 `version` 可选填。若提供 `download`，须在记录中指定固定版本，下载信息只含三个字段，分别为公开的 HTTPS `url`、正整数 `bytes` 和 由 64 个十六进制字符组成的 `sha256`。带 `manual-review` 标签的记录禁止包含 `download`。自动选用时须排除这些记录，即便它们已经过测试。

## 4. 读取与验证

从仓库根目录执行以下命令。

```sh
python3 -B avt check --json
python3 -B avt search FFmpeg --kind catalog --tested --exclude-manual --json
python3 -B avt show ffprobe --json
python3 -B avt related ffprobe --json
python3 -B avt export
python3 -B scripts/check_languages.py --json
```

- `check` 校验本地数据、引用和路径，筛查常见隐私信息并检查图片文件头。它无法确认远端资源可用性、授权范围、测试质量或翻译准确性。独立的语言检查会验证语言键顺序，并把当前内容与上次审校记录比较。
- `search --tested` 选出 `local` 或 `production` 报告指向的条目，包含所有测试结论。`--evidence` 按条目自身的证据类型筛选。`--exclude-manual` 跳过有 `manual-review` 标签的记录。`show` 补充 `backlinks`。`related` 合并并去重正向与反向关联。
- `export` 向标准输出写入一个顺序稳定的对象，含数值为 1 的 `version` 和两个数组 `categories`、`items`。导出不附加构建时间戳、绝对路径或客户端状态。检索索引与反向关联由这份导出或原始记录生成，避免维护两套数据。

## 5. 离线网站与发布检查

[React 与 Ant Design 前端工程](../web/README.zh-CN.md)位于 `web/`。语言审校完成后，在该目录运行 `npm run build` 生成 `docs/`。构建程序会在生成网站前检查审校结果。`npm run check:site` 将预期文件与本地构建产物逐字节比较。可编辑的技术手册放在 `guides/`。

静态产物包含 `.nojekyll`、使用相对路径的资源、许可声明、引用的缩略图和载有导出数据的普通脚本。可断网打开 `docs/index.html`。GitHub Pages 可从项目子路径提供同一目录。请验证 `#/item/ffprobe?lang=ja` 等直达链接和页脚的 JSON 导出。

首页（`?lang=zh` 或 `#/home?lang=zh`）与旧链接 `#start/zh` 打开同一屏，显示 15 秒无声演示和可复制给 Codex 的指令。演示由浏览器在本地绘制。首页两个示例采用相同的弹窗布局，都能播放示例、查看和复制对应的 Codex 指令。「雪山小车」与「浏览工具库 → 制作方案 → 3D 小车示例」（`#/browse?kind=recipe&lang=zh`）共用包含英文配音、行车声和配乐的 4 秒 3D 短片、MP4 下载和照原片制作的指令。「屋顶纸飞机」保留独立播放页，5 秒 2D 动画和配乐内嵌在同一个离线文件 `paper-plane.html` 中。两个示例都在点击播放后才出声。工程向导保留原来的分步链接。

构建时从已复核的 Markdown 内嵌 24 篇离线文档。「浏览工具库 → 制作方案 → 使用 Codex 创建我的动画」（`#start/zh/ready`）的四步向导中有 4 篇，工具说明有 11 篇，制片指南附 1 篇两镜练习，首页和工具库页脚的「开发者文档」收录 8 篇。为兼容旧链接，构建仍生成 `docs/manuals/{en,zh,ja}.html#<id>` 对应的静态页。三语页面使用固定的文档编号和同一份语言复核摘要。

随网站打包的唯一工具须同时满足 `id` 为 `video-review`、`kind` 为 `tool`、`entry` 为 `tools/video-review/index.html`，且文件不超过 512 KiB。其他源码入口保留在构建目录外。发布前验证三语界面、窄屏布局、独立样例和既有使用方的集成。安装、上传、仓库操作和部署均须分别获得授权。
