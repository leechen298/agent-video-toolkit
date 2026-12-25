# Project templates · 工程模板 · 制作テンプレート

From the toolkit root, use Python 3.11+ and a new destination. Both layouts work without an account or network connection. Run `Tools/check.py` from the new project root.

在工具库根目录使用 Python 3.11 或更高版本，目标必须尚不存在。两种结构均可离线工作，进入新目录后运行 `Tools/check.py`。

ツールキットのルートで Python 3.11 以降を使います。未作成のディレクトリを指定してください。どちらもオフラインで使えます。作成後はプロジェクト直下で `Tools/check.py` を実行します。

## 1. Animated series · 多集动画 · シリーズ制作

[Start a series](series-project/README.md) · [新建多集工程](series-project/README.zh-CN.md) · [シリーズを始める](series-project/README.ja.md)

```sh
python3 -B templates/new_project.py --layout series ../MySeries
(cd ../MySeries && python3 -B Tools/check.py --json)
```

You can also copy `series-project/` in full, including hidden files. Start with a blank episode and a first shot. A sequence can span locations. Only shots have drafts and releases. See [release recovery](series-project/FORMAT.md).

也可整目录复制 `series-project/`，包括隐藏文件。以空白首集和首镜开始，段落可以跨场景，只有镜头区分在制与定稿。见[定稿与恢复](series-project/FORMAT.zh-CN.md)。

隠しファイルを含めて `series-project/` 全体をコピーしても使えます。最初は空の第 1 話と 1 カットです。シーケンスは複数の場面にまたがれます。作業版と確定版は各カットにのみ置きます。[復元手順](series-project/FORMAT.ja.md)を参照してください。

### Two-shot rehearsal · 双镜头演练 · 2 カットの復元練習

```sh
python3 -B templates/series_demo.py --json
```

Two shots share a palette. Only this exercise creates fictional review records, inside a temporary project. Add `--preview ../SailboatPreview` to save just the two rebuilt animations in a new folder.

两镜共用调色板。演练中的模拟验收记录只存在于临时项目。追加 `--preview ../SailboatPreview` 可另存两段重建动画，目标要用新目录。

2 カットでパレットを共有します。練習用の承認記録は一時プロジェクト内だけに作成します。`--preview ../SailboatPreview` を追加すると、復元した 2 本のアニメーションだけを新しいフォルダーに保存できます。

## 2. Compact short · 精简短片 · 短編

[Worked example](video-project/README.md) · [风筝示例](video-project/README.zh-CN.md) · [短編の手順](../guides/project-starter.ja.md) · [First task](START.md) · [Manifest fields](video-project/FORMAT.md)

```sh
python3 -B templates/new_project.py --layout compact ../MyFilm
(cd ../MyFilm && python3 -B Tools/check.py)
```

For compatibility, omitting `--layout` selects this compact layout. The following checks use the existing kite example with its fictional edit history.

省略 `--layout` 会沿用精简结构。以下命令使用带有完整虚构修改记录的风筝示例。

互換性のため `--layout` を省略すると簡易構成になります。次の検査では編集履歴のある凧のサンプルを使います。

```sh
python3 -B templates/video-project/Tools/check.py
python3 -B templates/video-project/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

### Recover the compact edit · 恢复短片定稿 · 短編を復元する

[Locked cut](video-project/Make/SEQ01/open/Finished/v001/manifest.json) · [Draft review](video-project/Make/SEQ01/open/Shots/drift/Processing/v002/Reports/release.json)

```sh
cd templates/video-project
python3 -B Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

The default checks raw frames without writing. In a separate copy, append `--write` to make an MP4 with FFmpeg and libx264. Existing outputs are protected.

默认重算并核对原始帧摘要。需观看 MP4 时，在独立副本里追加 `--write`，需要带 libx264 的 FFmpeg。不会覆盖已有输出。

通常は出力せずに元のフレームを検査します。MP4 を作るには別のコピーで `--write` を追加します。libx264 対応の FFmpeg が必要です。既存の出力は上書きしません。

### Shared inputs · 共用素材 · 素材の共有

From the toolkit root on POSIX, use the [asset ledger](../tools/asset-ledger/README.md) on the compact sample. The shared sky feeds three shot versions directly and one cut indirectly. Check the compact example's `Archive/holds.json` separately. This export creates a disposable local index.

在 POSIX 系统上从工具库根目录运行[依赖检查](../tools/asset-ledger/README.zh-CN.md)。天空素材直接关联三个镜头版本，间接关联一个剪辑版本。精简示例须另查 `Archive/holds.json`。导出会在本地写入临时索引。

POSIX ではツールキットのルートから[素材台帳](../tools/asset-ledger/README.ja.md)を試せます。空の素材は三つのカット版と、間接的に一つの編集版で使われます。短編では `Archive/holds.json` も別に確認します。ローカルに一時索引が作成されます。

```sh
python3 -B templates/video-project/Tools/check.py --ledger > templates/video-project/ledger.generated.json
python3 -B tools/asset-ledger/asset_ledger.py templates/video-project/ledger.generated.json --impact sky-v1
```

## Tests · 测试 · テスト

```sh
python3 -B -m unittest discover -s templates -p 'test*.py' -q
```
