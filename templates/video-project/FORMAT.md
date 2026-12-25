# 清单怎么填 / Manifest fields

工程只维护一份素材登记。每个版本记录自己实际使用的部分。以下文件均为 UTF-8 JSON，路径相对工程根，使用 `/`。版本内部的 `output` 和 `locks` 键相对该版本。摘要取文件原始字节的 SHA-256，写成小写十六进制。清单中不要保存账户凭据。

Maintain one material registry. Pin the subset consumed by each version. Use UTF-8 JSON and project-relative paths with forward slashes. Output paths and lock keys are relative to the version. Hash raw bytes using lowercase SHA-256. Keep credentials out of all records.

## 1. 登记 / Register

- `Studio/project.json` 中的 `units` 是 `{id, path}` 数组。单元 ID 在工程内唯一，使用字母、数字、短横线或下划线。真实项目保持 `example: false`。 / Give each unit a unique ASCII ID and path. Keep example mode disabled for actual work.
- `<unit>/Studio/status.json` 记录 `id`、`kind`、`goal`、`feedback`、`Processing`、`Finished` 和 `selected`。后两个版本列表必须与目录一致。同一版本号只在一处出现。未定稿时选用版本为 null。 / Track intent and feedback. Match both version lists to disk. A version belongs to one stage. Select a released version or null before first release.
- `Studio/assets.json` 每个文件一条。用 `depends_on` 列出派生文件的输入 ID。来源和授权必须有相应核对依据。待核项不得伪填已核。检查器遇到待核项会停止。 / Use one row per file. A derived row names input IDs. Record actual source and usage evidence. A pending review stops the check.

以下是字段示意，省略值必须替换。 / Replace all placeholders with real values.

```json
[
  {
    "id": "cloth-v1",
    "kind": "original",
    "path": "Materials/Textures/cloth-v1/albedo.png",
    "bytes": 0,
    "sha256": "<file digest>",
    "depends_on": [],
    "source": {"status": "pending", "note": "<creator and source>"},
    "rights": {"status": "pending", "note": "<license, use and attribution>"}
  }
]
```

实际核对后才把对应的 `status` 改为 `reviewed`。修改原件要新建 ID。 / Mark a field reviewed only after checking it. Use a new ID when replacing an input.

## 2. 锁定一版 / Pin one version

- `assets.json` 以素材 ID 为键，值为同一 `path` 和 `sha256`。整段只引用子镜时可留空对象。 / Map asset IDs to their registered path and digest. Assemblies with only child inputs can use an empty object.
- `Studio/tools.json` 以工具 ID 为键，每项记录一个可复用的构建入口。版本内的 `tools.json` 存所选入口的完整值。未开工可用空对象并保留 `Build/recipe.json` 中的 `state: planning`。 / Register entry points by ID. Copy the chosen record into the version's tools file. An empty tool record is allowed while planning.

```json
{
  "id": "build-v1",
  "path": "Tools/build_v1.py",
  "sha256": "<script digest>",
  "helpers": {"Tools/encode_v1.py": "<helper digest>"},
  "environment": {"python": "<version>", "renderer": "<version and settings>"},
  "command": "python3 -B Tools/build_v1.py <version-folder>"
}
```

- `manifest.json` 中 `size` 是宽高，`fps` 是帧率分子与分母，`frames` 是帧数。单镜的 `children` 为空数组。段落按顺序填入 `{"unit":"first","version":"v001"}` 等定稿引用。 / Record width and height, rational frame rate and frame count. A shot has no children. An assembly lists its pinned releases in order.
- `Build/` 收录生效的工程文件，`recipe.json` 写明如何重建。不可重复生成的音画先登记为素材。 / Include effective project files and a rebuild recipe. Register irreplaceable results as materials.

## 3. 准备定稿 / Prepare a release

在工程根运行。下面第一条命令对应空白工程的首镜，需先登记实际输入与工具。第二条用于查看缓存。

Run at the project root. The first command targets a new project's first shot after inputs and tools are registered. The second measures draft caches.

```sh
python3 -B Tools/check.py --locks Make/SEQ01/open/Shots/first/Processing/v001
python3 -B Tools/check.py --cache-report
```

`--locks` 打印三份清单和 Build 下的文件摘要。先核对每一项确实要留下，再把结果中的 `locks` 放入本版 `Reports/release.json`。另记验收范围、恢复命令、输出校验结果和局限。实际验收后才记录 `review` 为 `approved` 和非空的 `approval_ref`。检查器只能核对字段和摘要，签核人由项目负责人核实。

The locks command prints hashes for the three manifests and Build files. Inspect every item before adding the locks to this version's `Reports/release.json` alongside scope, restore command, output checks and limits. After actual review, record approved status and a non-empty approval reference. A person must verify the sign-off.

在报告的 `outputs` 对象中逐个列出交付文件和 SHA-256。主输出名要与 `manifest.json` 的 `output` 一致。按需保留观看版。以下仅示意报告中的一个字段，须填写真实摘要。

List each required deliverable and SHA-256 in the report's outputs map. Include the primary output named in the manifest. Keep a viewing copy only when required. Replace the example values below with actual digests.

```json
{
  "outputs": {
    "Output/master.mov": "<master digest>",
    "Output/preview.mp4": "<preview digest>"
  }
}
```

## 4. 从在制版提取定稿 / Stage the selected version

第一条命令预览迁移清单。加 `--to` 才会写入工程外全新的目录。命令不会创建签核、切换版本、覆盖旧文件或删除原件。

Preview first. Only `--to` writes to a fresh directory outside the working project. The script never approves, switches versions, overwrites or removes the source.

```sh
python3 -B Tools/stage_release.py Make/SEQ01/open/Shots/first/Processing/v001
python3 -B Tools/stage_release.py Make/SEQ01/open/Shots/first/Processing/v001 --to ../review-first
```

目标为 `../review-first/Make/SEQ01/open/Shots/first/Finished/v001/`。只选取本版已核对的 Build、三份清单、交付文件和验收报告。临时报告不会随行。示例工程允许 `review: example` 和空的输出表，真实工程须含已验收的主输出。

The target is `../review-first/Make/SEQ01/open/Shots/first/Finished/v001/`. It receives the locked recipe and project files, three manifests, selected outputs and the release report. Other reports stay behind. Only a fictional example can use example status and omit the primary output.

共用的 Materials、Tools 和子镜定稿继续按锁定版本引用。演练时另备这些依赖，在副本中移开 Output 并执行重建。按[定稿和恢复规则](Rules/Release.md)完成复验和版本切换，再运行 `python3 -B Tools/check.py`。若整理中断，`pending/` 仅含未完成的副本，不能直接作为定稿。

Shared materials, tools and child releases remain separate. Supply the pinned versions for rehearsal. Set Output aside in the copy and rebuild. Follow the [release rules](Rules/Release.md) for verification and promotion, then rerun the inventory. An interrupted copy in `pending/` is incomplete.
