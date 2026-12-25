# 贡献指南

[English](CONTRIBUTING.md) · 简体中文 · [日本語](CONTRIBUTING.ja.md) · [工具库](README.zh-CN.md) · [数据约定](guides/architecture.zh-CN.md)

## 提交什么

先写下要解决的一个具体制作问题。用关键词、编号和出处查重。没有本机环境也可以整理官方资料，说明下一步如何试用。测试要写清任务、输入、环境和限制。失败、有条件通过和无法判定的记录都值得保留。

1. 在相应分类的 JSON 数组内编辑，参照[字段规范](schemas/record.schema.json)。使用稳定的小写编号。英文为主版本，同步提供简体中文和日文。日期、单位、结论对应。用 `related` 关联直接相关的条目。含义变化时另建编号。
2. 第三方资料列出作者、原始链接、许可、费用、适用平台、取用办法与最小试验。许可有疑问写 `Check source`。需单独核权的条目用 `manual-review` 标记，不加自动下载配置。遵守来源站点的访问条件，不抓取网站内容。
3. 通用工具放在 `tools/<id>/`，补充工具条目、说明、依赖、独立的离线示例、测试、失败案例、限制和版本记录。显式选择输入，保护已有输出文件。可选依赖独立安装。
4. 本地实测单独写入 `benchmarks/`，列明时间、环境、方法、结果、限制和实测对象链接。写明实测波动。画面与声音写明实际看过、听过的范围。分别记录探测、导入、视觉效果和制作验收。引用外部案例时保留一手出处，效果描述以出处能证明的范围为限。
5. 仓库收录文本、代码和少量已获许可的小图。每张 PNG 或 WebP 不超过 512 KiB，清除个人元数据。大型素材、软件、视频和完整外部工程只留获取方式。私人项目编号、原始数据、本地路径、账号信息、凭据、非公开服务地址、缓存、人声音色、渲染分层文件与未授权内容不进仓库。映射表归使用方保管。
6. 改完资料或前端后重新构建，补齐[类型译名](web/src/labels.ts)。保留原始[许可文件](LICENSE)和随站点分发的依赖声明。公开分享前人工复看变更清单和缩略图。

## 同步三种语言

运行 `python3 -B scripts/check_languages.py`，逐一对照英文原文核查列出的条目和手册。核实名称、数字、命令、适用范围和失败记录。全部复核完再运行一次 `python3 -B scripts/check_languages.py --record-reviewed` 并检查[复核记录](schemas/languages.lock.json)的变更。详见[语言约定](guides/languages.zh-CN.md)。网页构建只检查记录，不会代替人确认。

## 验证

在仓库根目录执行。需要 Python 3.10 以上版本和 Node.js 22.18 以上版本。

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

按改动范围运行对应工具的测试与示例。核对手机、桌面和子目录访问时的英中日三语搜索、失败报告、收藏和条目直达。自动检查后，仍需单独核实授权、外部链接和实际效果。
