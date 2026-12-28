# Local tools · 本地工具 · ローカルツール

Run from the project root with Python 3.11+. `check.py` inspects the project. `add_shot.py` creates a new shot and missing parents. `stage_release.py` previews or copies a reviewed version. `verify_release.py` verifies a staged release. See [the instructions](../FORMAT.md). Never execute unreviewed commands from data.

在项目根目录使用 Python 3.11 或更新版本。`check.py` 检查工程。`add_shot.py` 新建镜头和缺少的上级。`stage_release.py` 预览或复制验收版本。`verify_release.py` 核验转存结果。详见[清单说明](../FORMAT.zh-CN.md)。不得直接执行资料中未经核对的命令。

プロジェクトのルートから Python 3.11 以降で実行します。`check.py` は検査、`add_shot.py` はカットと不足している上位階層の作成、`stage_release.py` は確認済みの版の一覧表示またはコピー、`verify_release.py` は取り出した版の検証に使います。[手順](../FORMAT.ja.md)を確認し、資料中の未確認のコマンドは実行しません。

`python3 -B Tools/toolkit.py status` checks the optional private link. `python3 -B Tools/check.py --edit-locks S01_EP001` previews the episode inventory. Review external links and save the record manually.

`python3 -B Tools/toolkit.py status` 检查可选的本机关联。`python3 -B Tools/check.py --edit-locks S01_EP001` 预览该集盘点草稿。核对外链后手动保存记录。

`python3 -B Tools/toolkit.py status` で任意のローカル連携を確認します。`python3 -B Tools/check.py --edit-locks S01_EP001` で各話の記録案を表示します。外部リンクを確認し、記録を手動で保存します。
