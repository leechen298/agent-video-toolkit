# テンプレートを選ぶ

[English](project-starter.md) · [简体中文](project-starter.zh-CN.md) · 日本語 · [制作ガイド](../production-guide/README.ja.md)

ツールキットのルートで Python 3.11 以降を使い、どちらかを選びます。シリーズやパイロット版は **series**、短編の練習は **compact** を指定します。作成先は新しいディレクトリにしてください。既存のコマンドとの互換性のため `--layout` を省略すると簡易構成になります。

## シリーズを始める

```sh
python3 -B templates/new_project.py --layout series ../MySeries
(cd ../MySeries && python3 -B Tools/check.py --json)
```

コピー内の[シリーズ制作ガイド](../templates/series-project/README.ja.md)を読みます。最初は空のカットが一つ登録されています。シーズン、話、シーケンスに意図を書き、編集と納品は各話で、作業版と確定版は各カットで管理します。隠しファイルを含む `templates/series-project/` 全体のコピーでも開始できます。

## 本番の外で復元を試す

```sh
python3 -B templates/series_demo.py --json
```

帆船の二つのカットは同じパレットを使います。一時プロジェクトを作成し、確定版を取り出して別の場所で再構築します。[復元手順](../templates/series-project/FORMAT.ja.md)も参照してください。二つのカットを見るには未作成のディレクトリを指定して `--preview ../SailboatPreview` を追加します。

## 短編の練習用の凧

以下は[短編の例](../templates/video-project/README.md)です。このセグメントとショットの構成は短編向けです。

### 一つの変更の影響を追う

赤い紙の凧が舞い上がり、夕焼けの空を滑空します。制作者は 2 番目のショットで青い紙を試しています。共用素材を差し替える前に、どの確定版が引き続き赤い紙を使うかを調べます。以下のコマンドは読み取り専用です。

```sh
python3 -B templates/video-project/Tools/check.py
python3 -B templates/video-project/Tools/check.py --cache-report
python3 -B templates/video-project/Tools/kite_v1.py Make/SEQ01/open/Finished/v001
```

| ID | 保持する参照先 |
| --- | --- |
| `sky-v1` | 両ショットの確定版と作業中の改訂版 |
| `red-v1` | 両ショットの確定版 |
| `blue-v1` | 2 番目のショットの改訂版だけ |
| `gold-v1` | 使用中のショットがなくても[アーカイブの記録](../templates/video-project/Archive/holds.json)により保持 |

最後のコマンドは元の RGB 画像を 24 fps で 96 フレーム再計算し、ハッシュ値を[確定版のマニフェスト](../templates/video-project/Make/SEQ01/open/Finished/v001/manifest.json)と照合します。[実測記録](../benchmarks/starter.json)には映像の出力テストもあります。MP4 を作成するときは、別の場所にコピーしたサンプルで動画の手順に従ってください。libx264 対応の FFmpeg が必要です。

### 確定時に残すファイルを確認する

```sh
python3 -B templates/video-project/Tools/stage_release.py Make/SEQ01/open/Shots/drift/Processing/v002
```

青い紙の版を確定する場合のファイル一覧が表示されます。承認済みの編集は赤い紙の版を参照したままです。一覧は直接の依存関係だけを示します。原本を退役させる前に、ファイル内の参照、許諾、実行中の処理、アーカイブでの保持指定を調べてください。キャッシュの報告はファイル数と論理バイト数を集計するだけです。

### 空の短編を作る

まだ存在しないディレクトリを選びます。次のコマンドはツール集の隣に新しいフォルダーを作成し、そこへ移動して初期記録を調べます。既存の出力先は拒否されます。

```sh
python3 -B templates/new_project.py --layout compact ../MyFilm
cd ../MyFilm
python3 -B Tools/check.py
```

1. 生成された `AGENTS.md` を読みます。最初のショットの `Studio/status.json` に動作、対象の観客、画角、尺、承認条件を記録します。
2. `Processing/v001/` の `Research/` に出所、`Plans/` に候補、`Build/` に採用した手順を保存します。作業前に仮のタイムラインを更新します。
3. `Studio/assets.json` で原本に ID を付け、`Studio/tools.json` にソフトウェアを登録します。版ごとに実際の入力を固定します。公開資料の ID、利用許諾の記録、ローカルの保存場所は区別します。
4. 変更を試す間も承認済みの版を残します。[マニフェストの項目](../templates/video-project/FORMAT.md)を確認し、整理する前にもう一度復元を試します。

引き継ぎには[最初のショットのチェックリスト](../templates/START.md)と[素材台帳](../tools/asset-ledger/README.ja.md)を使えます。
