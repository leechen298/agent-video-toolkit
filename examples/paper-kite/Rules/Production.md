# 制作与返工 / Production and revisions

开工前明确本次单元、版本、可写范围和验收方法。已有工作归属不清时，暂停相关写入。
State the unit, version, write scope and acceptance check. Pause conflicting writes when ownership is unclear.

## 内容放在哪里 / Where work belongs

| 位置 / Location | 唯一职责 / Ownership |
| --- | --- |
| `Materials/<category>/<asset-version>/` | 正式原件、不可稳定重建的生成结果及依赖。每个版本只存一份。 / Keep one canonical copy per version, including irreplaceable generated inputs and dependencies. |
| `Studio/` | 全局登记。project 列单元路径，assets 列素材，tools 列工具。 / Register units, assets and tools once. |
| `Make/<sequence>/<segment>/` | 段落的剪辑、声音与交付。段落和单镜沿用下列同一结构。 / Edit, mix and deliver here. Use the same layout for segments and shots. |
| `…/Shots/<shot>/` | 单镜的制作单元。不要再建第二个素材库或单镜 Source。 / A shot is one work unit. Do not duplicate the library or add a shot Source tree. |
| `<unit>/Studio/` | 目标、当前状态、有效意见与版本列表。 / Keep intent, state, outstanding feedback and the version list. |
| `<unit>/Processing/vNNN/` | 本版本的在制方法、清单和试片。只有 Cache 专放可重算文件。 / Working recipe, manifests and previews. Reserve Cache for reproducible intermediates. |
| `<unit>/Finished/vNNN/` | 已定稿的独立重建方法、锁定清单、成片与验收记录。 / Freeze the released recipe, input locks, output and review record. |
| `Tools/` | 跨单元共用的版本化制作工具。 / Version shared production helpers. |
| `Archive/` | 历史索引、保留项和恢复凭据。 / Keep retention holds, receipts and recovery instructions. |

## 开工和修改 / Start or revise

1. 先核对故事目的、帧率、尺寸、前后镜动作和切点。查现有素材、以往失败和成熟方案，记录使用条件、许可和选用理由。先做最短有效试验，再按验收标准看完整动作。不得自动安装、上传、付费或发布。
   Check story intent, frame rate, dimensions, neighboring action and cuts. Review existing assets, past failures and established methods. Record use terms, licensing and the decision. Run a small test before reviewing the full motion. No implicit installs, uploads, purchases or publication.
2. 仅在目标单元已登记的 `Processing/vNNN` 工作。返工从选定定稿复制清单和 Build 到新版本，另记来源，不复制成片、缓存和旧签核。版本号在单元内递增，禁止改写旧定稿。
   Work in one registered draft. Fork manifests and Build from a chosen release into a new, higher version. Record its origin. Leave outputs, caches and old approvals behind. Never edit a released recipe in place.
3. 每个版本保留 `manifest.json`、`assets.json`、`tools.json` 和 `Build/`。记录时间基、镜头范围、合成顺序、相机、随机种子、工具版本、运行入口与输出规格。帧从 0 起，区间左闭右开。用工程相对路径和精确版本。不得依赖“最新版”、临时路径或本机隐含配置。
   Every version needs the three manifests and Build. Record the time base, ranges, assembly order, camera, seeds, tool versions, invocation and expected output as applicable. Use zero-based half-open ranges, relative paths and exact versions. No floating “latest”, temporary inputs or hidden local setup.
4. 每个在制版按下表组织。分批制作，记录峰值与断点。选用某次试验后，把有效步骤与参数写入 Build，把无法重算的输入登记进 Materials。清空临时目录后仍要能复现。
   Use the following layout for each draft. Work in batches and track peak usage and restart points. Promote effective steps and settings into Build. Register irreplaceable inputs in Materials so recovery works without temporary work.

| Processing/vNNN/ | 用途与去向 / Purpose and disposition |
| --- | --- |
| `Research/` · `Plans/` | 本轮调研和计划。仅提炼采用的方案和必要出处。 / Working research and plans. Extract the chosen method and required provenance. |
| `Experiments/` · `Previews/` | 对照试验、废案和临时试片，留在在制区。 / Trials, rejected options and rough cuts stay in the draft. |
| `Cache/Simulation/` · `Cache/Renders/` · `Cache/Proxies/` | 已确认可重算的模拟、帧和代理。 / Reproducible simulations, frames and proxies only. |
| `Logs/` · `Reports/` | 日志和短测结果。只选用验收记录 `Reports/release.json`。 / Logs and trial results. Select only the release record. |
| `Build/` | 只放最终采用的工程、脚本、参数和重建步骤。 / Only the selected project files, scripts, settings and rebuild steps. |
| `Output/` | 待交付母版和必要的观看版。按验收记录逐件选取。 / Candidate master and required viewing copies. Select each approved file explicitly. |
