# 素材引用与清理 / Asset usage and cleanup

## 创建分类 / Create a category

新工程的 `Materials/` 只带[入库规则](../Materials/AGENTS.md)。分类随实际素材增加。下表是三个独立项目的例子，每个项目只建自己用到的目录。

A new Materials folder starts with its local rules. Let actual inputs determine the categories. These examples belong to three separate projects.

| 首份素材 / First input | 可选路径 / Example path |
| --- | --- |
| 手绘片头字 / Drawn title | `Materials/Lettering/title-v1/title.svg` |
| 实录雨声 / Field recording | `Materials/Ambience/rain-v1/rain.wav` |
| 定格动画布景 / Stop-motion background | `Materials/Backdrops/alley-v1/plate.png` |

1. 查 [Studio/assets.json](../Studio/assets.json) 中的来源、摘要、依赖和授权。已有合适原件就引用其 ID。相同摘要只作为复核线索。
   Check source, digest, dependencies and rights. Reference an existing ID when suitable. A matching digest alone needs review.
2. 优先沿用已有分类的名称与大小写。缺少合适分类时，按稳定用途起简短名称。避免近义分类、按镜号建库和预建空目录。
   Reuse existing names and capitalization. When needed, choose a short, lasting category by use. Avoid synonyms, shot-based folders and empty placeholders.
3. 在分类下建立有版本的素材目录。保留成套文件的内部相对路径。按[字段约定](../FORMAT.md)给每个文件分配工程内唯一的版本 ID，逐件登记。更新时另建版本目录，复用未变化的依赖。
   Create a versioned folder and preserve internal relative paths. Register each file under its own project-wide versioned ID. Give revisions a fresh directory and reuse unchanged dependencies.
4. 在目标在制版的 `assets.json` 锁定所用 ID、路径和摘要，从工程根执行 `python3 -B Tools/check.py` 核对使用方。目录说明和规则文件不登记为素材。
   Pin IDs, paths and hashes in the draft. Run the project checker to verify consumers. Leave instructional files out of the asset registry.

## 同步与保护 / Sync and protect

- 先登记新素材，再引用。素材 ID 含版本。锁定文件摘要、关联贴图、库文件、模型权重或取用方法、来源及授权。共享文件有变化就登记新 ID，旧镜头不跟随升级。
  Register versioned assets before use. Pin file digests, dependencies, sources and rights, including textures, linked scenes and weights or retrieval instructions. Give replacements a new ID. Keep existing consumers pinned.
- 每版清单决定它使用什么。全局反向索引由所有在制版、定稿版、段落和归档保留项汇总生成。单镜解除引用只改该镜清单。禁止同步删除全局原件、其他镜头或旧版本。
  Each version owns its references. Rebuild reverse usage from all drafts, releases, assemblies and archive holds. Removing a local reference affects only that unit. Never propagate deletion upstream or sideways.
- 登记和实物不一致、镜头意外消失、权限不明、缺依赖、校验变化、链接越界或仍有写入时，停止相关清理并报告。零引用只是复查候选。检查工程内部间接引用和未登记依赖后再判断。
  Block cleanup on missing units, manifest drift, unknown rights, missing inputs, changed hashes, unsafe links or active writes. Zero references only trigger review. Check embedded and undeclared dependencies too.

## 清理边界 / Cleanup boundaries

清理前在工程根目录运行 `python3 -B Tools/check.py --cache-report`，再核对[归档保留项](../Archive/README.md)。检查失败时暂停清理并报告。
Before cleanup, run the cache report from the project root and review [archive holds](../Archive/README.md). Stop and report failed checks.

- **默认只列清单。** 先确认无人写入、路径归属、可重建依据、保留范围和备份。报告候选路径、逻辑大小、原因、影响及恢复步骤。执行需有对应授权，执行后重新核对剩余引用和实际可用空间。
  **Preview only by default.** Confirm idle writers, ownership, rebuild evidence, retention and backups. Report paths, logical bytes, reasons, impact and recovery. Require scoped authorization and recheck references and free space afterward.
- 日常清理仅考虑已确认可重算且无人使用的 Cache。整个 Processing 含未定稿的工作，删除等于放弃修改。试验、试片、历史定稿、原件和唯一成果分别核对。未定稿或未明确放弃的版本不得整目录删除。
  Routine candidates are idle, proven regenerable caches. Dropping Processing discards edits. Review trials, previews, old releases, originals and unique results separately. Never bulk-delete unfinished work unless explicitly abandoned.
- 不可重建或不确定的内容先保留。退役前按约定归档，记录包名、位置、逐件摘要和恢复方法，核实归档成功。禁止根据目录名、文件大小、时间、相同摘要或引用数直接批量删除。
  Keep uncertain or unrecoverable items. Archive retired work as agreed, record location, member digests and restore steps, and confirm successful storage. Never delete based on folder name, size, age, matching hashes or reference count alone.
