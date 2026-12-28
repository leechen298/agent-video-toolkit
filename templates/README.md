# Blank project · 空白工程 · 空のプロジェクト

[Project guide](video-project/README.md) · [工程指南](video-project/README.zh-CN.md) · [繁體中文](video-project/README.zh-TW.md) · [使い方](video-project/README.ja.md)

Copy `templates/video-project/` including hidden files outside the toolkit and open your copy. Or run the commands below from the toolkit root with Python 3.11+ and a new destination.

将 `templates/video-project/` 连同隐藏文件复制到工具库外，直接打开副本。也可以在工具库根目录用 Python 3.11 或更新版本执行下方命令，目标目录必须尚不存在。

`templates/video-project/` を隠しファイルごとツールキットの外にコピーし、コピーを開きます。代わりにツールキットのルートで Python 3.11 以降を使い、未作成のフォルダーを指定して次のコマンドを実行できます。

```sh
python3 -B templates/new_project.py ../MyFilm
(cd ../MyFilm && python3 -B Tools/check.py --json)
```

Start with one episode, one sequence and one shot. A short film uses that episode. Add shots or episodes as needed. See [release recovery](video-project/FORMAT.md).

工程从一集、一个段落、一个镜头开始。短片用这一集即可，按需添加镜头或集数。见[定稿与恢复](video-project/FORMAT.zh-CN.md)。

最初は 1 話、1 シーケンス、1 カットです。短編はその 1 話で完結できます。必要に応じてカットや話を追加します。[復元手順](video-project/FORMAT.ja.md)も参照してください。

## Two-shot rehearsal · 双镜头演练 · 2 カットの復元練習

```sh
python3 -B examples/series_demo.py --json
```

Two shots share a palette. Only this exercise creates fictional review records, inside a temporary project. Add `--preview ../SailboatPreview` to save just the two rebuilt animations in a new folder.

两镜共用调色板。演练中的模拟验收记录只存在于临时项目。追加 `--preview ../SailboatPreview` 可另存两段重建动画，目标要用新目录。

2 カットでパレットを共有します。練習用の承認記録は一時プロジェクト内だけに作成します。`--preview ../SailboatPreview` を追加すると、復元した 2 本のアニメーションだけを新しいフォルダーに保存できます。

## Independent example · 独立参考案例 · 独立した作例

[Paper kite](../examples/paper-kite/README.md) · [纸风筝](../examples/paper-kite/README.zh-CN.md) · [紙の凧](../guides/project-starter.ja.md)

```sh
python3 -B examples/paper-kite/Tools/check.py
python3 -B examples/paper-kite/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
python3 -B examples/paper-kite/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

The default checks raw frames without writing. In a separate copy, append `--write` to make an MP4 with FFmpeg and libx264. Existing outputs are protected.

默认重算并核对原始帧摘要。需观看 MP4 时，在独立副本里追加 `--write`，需要带 libx264 的 FFmpeg。不会覆盖已有输出。

通常は出力せずに元のフレームを検査します。MP4 を作るには別のコピーで `--write` を追加します。libx264 対応の FFmpeg が必要です。既存の出力は上書きしません。

### Shared inputs · 共用素材 · 素材の共有

From the toolkit root on POSIX, use the [asset ledger](../tools/asset-ledger/README.md) on the kite example. The shared sky feeds three shot versions directly and one cut indirectly. Check the kite example's `Archive/holds.json` separately. Run the export in a temporary copy to keep the original intact.

在 POSIX 系统上从工具库根目录运行[依赖检查](../tools/asset-ledger/README.zh-CN.md)。天空素材直接关联三个镜头版本，间接关联一个剪辑版本。风筝示例须另查 `Archive/holds.json`。在临时副本中导出索引，保留原件。

POSIX ではツールキットのルートから[素材台帳](../tools/asset-ledger/README.ja.md)を試せます。空の素材は三つのカット版と、間接的に一つの編集版で使われます。凧の作例では `Archive/holds.json` も別に確認します。一時コピーの中で索引を書き出し、元の作例を保ちます。

```sh
work=$(mktemp -d) &&
cp -R examples/paper-kite "$work/kite" &&
python3 -B "$work/kite/Tools/check.py" --ledger > "$work/kite/ledger.generated.json" &&
python3 -B tools/asset-ledger/asset_ledger.py "$work/kite/ledger.generated.json" --impact sky-v1
```

## Tests · 测试 · テスト

```sh
python3 -B -m unittest discover -s templates -p 'test*.py' -q
```
