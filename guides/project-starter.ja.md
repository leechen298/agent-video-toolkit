# プロジェクトを作る

[English](project-starter.md) · [简体中文](project-starter.zh-CN.md) · 日本語 · [制作ガイド](../production-guide/README.ja.md)

`video-project.zip` をツールキットの外に展開します。`AGENTS.md`、`Make/`、`Studio/` が並ぶフォルダーの名前を変えて開きます。`START-HERE.html` の案内に沿って Python なしで最初の試写を作れます。

## ツールキット一式から作る

隠しファイルを含む `templates/video-project/` 全体をツールキットの外にコピーします。Python 3.11 以降があれば、代わりにツールキットのルートで次のコマンドを実行できます。作成先は未作成のフォルダーにします。

```sh
python3 -B templates/new_project.py ../MyFilm
(cd ../MyFilm && python3 -B Tools/check.py --json)
```

自分のコピーを開き、[使い方](../templates/video-project/README.ja.md)に沿って 1 話、1 シーケンス、1 カットから始めます。短編はその 1 話で完結できます。必要に応じてカットや話を追加します。編集と納品は各話で、作業版と確定版は各カットで管理します。

## ツールキットのルートで復元を試す

```sh
python3 -B examples/series_demo.py --json
```

帆船の二つのカットは同じパレットを使います。一時プロジェクトを作成し、確定版を取り出して別の場所で再構築します。[復元手順](../templates/video-project/FORMAT.ja.md)も参照してください。二つのカットを見るには未作成のディレクトリを指定して `--preview ../SailboatPreview` を追加します。

## 独立した紙の凧の作例

[凧の作例](../examples/paper-kite/README.md)には独自のフォルダー構成があります。以下の確認はツールキットのルートで実行します。

### 一つの変更の影響を追う

赤い紙の凧が舞い上がり、夕焼けの空を滑空します。制作者は 2 番目のショットで青い紙を試しています。共用素材を差し替える前に、どの確定版が引き続き赤い紙を使うかを調べます。以下のコマンドは読み取り専用です。

```sh
python3 -B examples/paper-kite/Tools/check.py
python3 -B examples/paper-kite/Tools/check.py --cache-report
python3 -B examples/paper-kite/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

| ID | 保持する参照先 |
| --- | --- |
| `sky-v1` | 両ショットの確定版と作業中の改訂版 |
| `red-v1` | 両ショットの確定版 |
| `blue-v1` | 2 番目のショットの改訂版だけ |
| `gold-v1` | 使用中のショットがなくても[アーカイブの記録](../examples/paper-kite/Archive/holds.json)により保持 |

最後のコマンドは元の RGB 画像を 24 fps で 96 フレーム再計算し、ハッシュ値を[確定版のマニフェスト](../examples/paper-kite/Make/SEQ01/open/Finished/v001/manifest.json)と照合します。[実測記録](../benchmarks/starter.json)には映像の出力テストもあります。MP4 を作成するときは、別の場所にコピーしたサンプルで動画の手順に従ってください。libx264 対応の FFmpeg が必要です。

### 確定時に残すファイルを確認する

```sh
python3 -B examples/paper-kite/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

青い紙の版を確定する場合のファイル一覧が表示されます。承認済みの編集は赤い紙の版を参照したままです。一覧は直接の依存関係だけを示します。原本を退役させる前に、ファイル内の参照、許諾、実行中の処理、アーカイブでの保持指定を調べてください。キャッシュの報告はファイル数と論理バイト数を集計するだけです。
