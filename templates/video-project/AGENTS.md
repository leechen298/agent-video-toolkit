# 影片工程 / Video project

Read `Studio/project.json`, the target's `Studio/status.json` and version manifests. Check needed versions with OS tools and app folders first, including Blender.app. Explain gaps and obtain any missing permission before downloads, installs or upgrades. Run `python3 -B Tools/check.py` at start and handoff. If Python is missing, defer checks for a browser preview and report the gap.

先读项目登记、目标状态和版本清单。先用系统工具查所需版本，也查应用目录和 Blender.app。说明缺项，下载、安装、升级须有授权。开工与交接时运行工程检查。缺 Python 时可先做网页预演，注明检查待补。

作品登録、進捗、版の一覧を読み、OS の機能とアプリの保存先で必要な版を確認します。Blender.app も探します。不足を説明し、入手、導入、更新は許可の範囲内で行います。開始時と引き渡し時に検査します。Python がなければブラウザーで先に試写し、未検査と伝えます。

Work only in a personal copy outside the toolkit. Run the bundled kite example with `--write` only from that copy. Use the optional private `Studio/toolkit.local.json` via `Tools/toolkit.py` for read-only lookup. Preserve locked methods, tools and inputs.
只在工具库外的个人副本中制作。风筝示例的 `--write` 也只在副本里运行。本机私有关联可选，工具库只读，保留锁定的方法、工具和输入。
制作と凧のサンプルの `--write` はツールキット外の自分のコピーでのみ行います。任意の非公開連携は読み取り専用とし、固定した手順、ツール、入力を守ります。

按本次任务读取对应规则 / Read the rules for the task at hand.

- [目录、开工与返工 / Production](Rules/Production.md)
- [清单字段与命令 / Manifests](FORMAT.md)
- [定稿与恢复 / Release and recovery](Rules/Release.md)
- [素材入库 / Add assets](Materials/AGENTS.md) · [引用与清理 / Usage and cleanup](Rules/Assets.md)
- [归档与取回 / Archives](Archive/README.md)

只改指定在制版，保护原件和定稿。清理须获授权，先验证可恢复性。检查失败立即停止清理。
Edit only the assigned draft. Protect originals and releases. Require authorization and verified recovery before cleanup. Stop cleanup on failed checks.
