# 查找资源和核对实测

[English](cli.md) · 简体中文 · [日本語](cli.ja.md) · [制片指引](../production-guide/README.zh-CN.md) · [本地复测报告](test-report.zh-CN.md) · [数据约定](architecture.zh-CN.md) · [Agent 指引](../skills/agent-video-toolkit/SKILL.md)

在仓库根目录使用 Python 3.10 及以上版本即可。Unix 下也可执行 `./avt`。程序每次从入口文件所在的仓库读取六类公开条目，使用 Python 标准库，查询期间无需安装额外的包、下载素材、登录、联网或使用数据库。

## 从一个制作问题入手

拿到一个使用压缩纹理的模型，怎么判断是否可以直接导入？先按格式检索，跟着模型的关联记录找到实测报告，再对比原包导入和转换后的结果。

```sh
python3 avt check --lang zh
python3 avt categories --lang zh
python3 avt search KTX2 --kind catalog --tested --exclude-manual --lang zh
python3 avt show tevy-street-lamp --lang zh
python3 avt related tevy-street-lamp --kind benchmark --lang zh
python3 avt search 街路灯 --kind benchmark --lang zh
python3 avt show raw-street-lamp --lang zh
python3 avt show import-street-lamp --lang zh
```

用日文关键词 `街路灯`（路灯）查到的三份报告，与模型关联的测评一致。原始 GLB 在验证时错误数为零，但验证器没有覆盖两个压缩扩展，Blender 5.2.2 导入失败。转换后可以导入，灯座底部比原点低约 10 cm，夜景照明也未测试。采用结论前，先对照自己镜头的需求，逐项核实**输入文件、转换步骤、软件版本和适用范围**。

无论显示哪种语言，检索都会同时匹配英文、简体中文和日文，兼容大小写和全角字符。用空白字符分隔的词须全部命中，编号、标题匹配的条目优先。也可以按制作阶段寻找方案。

```sh
python3 avt search --kind recipe --category post-production --lang zh
python3 avt search --category rendering --cost free --platform macOS --lang zh
python3 avt search --kind benchmark --verdict fail --lang zh
python3 avt search --kind guide --limit 5 --lang zh
python3 avt search --help
```

| 选项 | 作用 |
|---|---|
| `--kind` | 第三方资源 `catalog`、通用工具 `tool`、方案 `recipe`、测评 `benchmark`、案例 `showcase`、指南 `guide` |
| `--category` | 按 `avt categories` 列出的制作环节查找。一条记录可以跨多个环节。 |
| `--type`、`--tag`、`--platform` | 匹配细分类型、完整标签、明确列出的平台。平台未知时不推定兼容。 |
| `--cost` | 免费 `free`、付费 `paid`、混合 `mixed`、未知 `unknown`。使用前仍须核实原页价格和许可。 |
| `--evidence` | 该条记录自身的依据。支持调研 `research`、官方 `official`、社区 `community`、本地实测 `local`、生产验证 `production`。 |
| `--tested` | 被本地或生产实测报告引用的条目，包含失败和有条件通过。 |
| `--exclude-manual` | 跳过带 `manual-review` 的条目。这些条目需要人工核权，不参与自动选择或下载。保留的条目仍需按具体用途核实许可。 |
| `--verdict` | 查找标记为通过 `pass`、有条件 `conditional`、失败 `fail` 或无定论 `inconclusive` 的报告。 |
| `--limit` | 最多返回的条数，填写正整数。 |
| `--lang en`、`--lang zh`、`--lang ja` | 文本默认显示英文，也可选择简体中文或日文。JSON 中的多语言字段始终保留三语。 |

检索词和过滤条件须同时满足。没有结果只说明当前记录中未找到匹配项。`python3 avt doctor` 查看系统、架构、Python 版本和 PATH 中能找到的常用命令，全程不启动被检测的软件。未加入 PATH 的软件仍可能已经安装。

## 给本机其他项目取用

用本地仓库的绝对路径调用 `avt` 入口。下列函数只读取记录，不复制工具库、不写入共享索引，也不执行条目里的命令。

```python
import json, subprocess, sys
from pathlib import Path

def read_entry(checkout: Path, record_id: str):
    result = subprocess.run(
        [sys.executable, str(checkout / "avt"), "show", record_id, "--json"],
        capture_output=True, check=True, encoding="utf-8",
    )
    return json.loads(result.stdout)
```

| 命令 | 使用 `--json` 时的输出 |
|---|---|
| `search` | 完整记录数组。无条件时按约定顺序列出全部。 |
| `show ID` | 一条记录，加上引用它的编号数组 `backlinks`。文本模式标记正向 → 与反向 ←。 |
| `related ID` | 两个方向的关联条目经过合并去重，可按 `--kind` 缩小范围。 |
| `categories` | 制作环节编号、三语名称和条目计数。 |
| `check` | 校验状态、各类条目和环节计数。 |
| `doctor` | `python`、`os`、`arch` 和 `on_path`。后者用布尔值标记各命令能否在 PATH 中找到。 |
| `export` | 固定输出 JSON。v1 包含 `version`、`categories` 和 `items`，不添加反向引用。 |

成功返回 0，找不到编号或数据校验失败返回 1，命令参数错误返回 2。先核对退出码，再解析标准输出。错误信息走标准错误流。编辑器可使用[集合规范](../schemas/collection.schema.json)、[条目规范](../schemas/record.schema.json)和[导出规范](../schemas/export.schema.json)。

## 公开前的检查

运行 `python3 avt check` 和 `python3 -B -m unittest discover -s tests -p 'test_avt*.py'`。检查范围包括数据格式、日期、编号关联、本地文件、网址写法和部分容易泄露的信息。单份目录 JSON 和被引用的入口文件各不超过 4 MiB，单张 PNG 或 WebP 预览不超过 512 KiB。大型素材只留取得方式。公开前逐项核对授权、图片、元数据、链接和实测依据。离线检查无法确认外站是否可访问、测试结论是否属实或授权是否适用于某个用途。
