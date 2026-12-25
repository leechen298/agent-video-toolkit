# 本地资源清单

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [清单结构](manifest.schema.json) · [示例](../../examples/asset-ledger/demo.py) · [测试](../../examples/asset-ledger/test_ledger.py) · [实测结果](../../benchmarks/asset-ledger.json)

替换一份原件前，先查哪些派生文件、镜头和交付件会受影响。每个项目在本地维护自己的清单。工具只读列出的文件，不扫描目录、不跟随符号链接、不更改文件，也不判断哪些内容可以删除。

## 运行

使用 Python 3.10 以上版本，需支持目录文件描述符和 O_NOFOLLOW 的 POSIX 系统。本次实测为 macOS arm64。只用标准库，无需联网或安装其他软件。下列命令从仓库根目录执行。

```sh
python3 -B examples/asset-ledger/demo.py
python3 -B examples/asset-ledger/demo.py --sample
python3 -B examples/asset-ledger/test_ledger.py -v
```

样例使用临时目录，演示六条相互引用的记录并清理。第二条命令只打印清单模板。实际使用时，将调整后的清单保存在自己的项目中，再替换以下路径。

```sh
python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --impact palette
python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --json
python3 -B avt export | python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --catalog - --json
```

## 首次登记

以下最小清单只登记一份文件和一个逻辑镜头。替换实际文件名、来源和审查备注。首次暂不填大小和摘要，工具会打印实测值并以 1 退出，供人工核实和补录。已有基线不匹配时，先查原因，勿直接用新值覆盖。

```json
{
  "version": 1,
  "root": ".",
  "assets": [
    {
      "id": "palette",
      "kind": "original",
      "path": "palette.txt",
      "source": {"status": "pending", "note": "Confirm the supplied revision"},
      "rights": {"status": "pending", "note": "Check allowed uses"},
      "depends_on": []
    },
    {
      "id": "intro",
      "kind": "shot",
      "source": {"status": "reviewed", "note": "Local shot plan"},
      "rights": {"status": "pending", "note": "Review input terms"},
      "depends_on": ["palette"]
    }
  ]
}
```

| 字段 | 规则 |
| --- | --- |
| `version`, `root` | 版本为 1。根目录是清单所在目录（`.`）或其子目录。 |
| `id` | 项目内唯一。首位是英文字母或数字，其后还可使用点、连字符和下划线。 |
| `kind`, `depends_on` | `original` 的依赖列表为空。`derived`、`shot` 和 `delivery` 必须列出至少一个直接输入 ID，不能重复。 |
| `path` | 使用根目录下不重复的普通文件相对路径。原件和派生文件必填，镜头或交付件可只做逻辑登记。 |
| `bytes`, `sha256` | 有文件时同时填非负字节数和 64 位小写十六进制摘要，首次测量可一起省略。 |
| `source`, `rights` | 两项均需填写非空的 `note` 及 `status`。状态为 `pending` 或 `reviewed`，权利还可标记 `restricted`。 |
| `public_id` | 可选，关联 AVT 公共库中的稳定条目 ID。 |

## 解读结果

- `--impact ID` 列出直接使用者和所有间接使用者。多条路径命中同一条目时按最短距离归类。报告区分缺失依赖和真正参与循环的节点。清单外的引用和其他软件内部的引用无法自动识别。
- `--catalog FILE` 或 `--catalog -` 只核对提供的 AVT v1 导出数据中的公共 ID，未提供时有对应 ID 的条目保持待核。ID 存在不能证明文件版本一致、授权有效或兼容。
- `--json` 输出顺序稳定的报告。有效清单中，`errors` 是错误，`reviews` 是待核项。`integrity_ok` 表示未检出完整性错误。没有错误和待核项时 `ok` 为真，退出码为 0。发现问题或无法读取输入时返回 1，参数语法错误返回 2。`--version` 显示版本并退出。
- 重复候选以本次读到的字节数和 SHA-256 摘要分组。逻辑大小按路径累加，唯一内容按大小和摘要组合计一次。克隆、硬链接、文件系统开销、授权和未登记使用者都会影响判断。两者之差不代表实际可释放空间。

## Python 接口

将 `tools/asset-ledger` 加入模块路径后调用 `asset_ledger.audit(manifest, impact=None, catalog=None)`。后两项只能用关键字传参。配置无效时可能抛出 `ValueError` 或 `OSError`。

请使用稳定、可信的本地目录。清单及可选导出文件需要提供真实路径，含系统别名在内的符号链接都会被拒绝。清单内的文件名以正斜杠分隔，不含点目录。单份 JSON 最多 32 MiB，文件按块读取，不创建全项目快照。报告含相对文件名、摘要和引用关系，建议留在本地。审核备注只检查是否填写，不写进报告。
