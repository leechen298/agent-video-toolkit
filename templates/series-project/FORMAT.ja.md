# カットの管理と確定版の復元

[English](FORMAT.md) · [简体中文](FORMAT.zh-CN.md) · 日本語

[はじめに](README.ja.md) · [制作規則](Rules/Production.md) · [素材登録](Materials/AGENTS.md)

## 入力を固定する

JSON は UTF-8、パスはプロジェクト直下からの相対パスで `/` 区切りとします。通常ファイルの実際のバイト列から小文字の SHA-256 を求めます。変更時は別の ID とパスで新しい版を登録し、作業中の参照を更新します。確定版が使う旧版は残します。

機械処理用の ID は `[A-Za-z0-9][A-Za-z0-9._-]*` に従います。作品名や説明は制作時の言語で書けます。出力時に素材、カットの版、編集の ID が重ならないよう、最初の空の素材は `sky-v1`、修正版は `sky-v2` のように分けます。

1. [Studio/assets.json](Studio/assets.json) は配列です。各項目に `id`、文字列の `version`、`Materials/<分類>/<版のフォルダー>/` 配下の `path`、`bytes`、`sha256`、`kind`、`depends_on` を記入します。原本 `original` の依存先は空配列、派生物 `derived` は直接の入力 ID の一覧です。`source` と `rights` はそれぞれ確認後に `status` を `reviewed` にし、根拠を `note` に記します。再構築できた場合のみ `rebuildable: true` とします。

2. [Studio/tools.json](Studio/tools.json) はツール ID をキーとし、`id`、`version`、`path`、`sha256`、`helpers`（パスとハッシュの対応）、`environment`（実行環境の版を記した空でないオブジェクト）、`command`（人が確認する記録）を登録します。信頼できるスクリプトと補助ファイルは `Tools/` に置きます。外部ソフトの導入手順は別途残し、自動インストールは行いません。

3. `Processing/v001/` 内の `tools.json` に使用したツールの全項目を ID ごとに写します。`assets.json` には必要な素材とすべての上流入力について、ID ごとに `version`、`path`、`sha256`、`depends_on` をそのまま記入します。準備完了にはツールと素材が各一つ以上必要です。

## 計画からレビューまで

`Build/` には採用した手順、パラメーター、編集可能なソースだけを入れ、試作、ログ、キャッシュは外に置きます。`manifest.json` に正の `frames`、分子と分母の組 `fps`、幅と高さの組 `size`、空配列 `children` と、選定した `Output/` 内のファイルを指す `output` を設定します。`Build/recipe.json` の `decision`、`steps`、`acceptance` を記入後に `state` を `ready` にします。

```sh
shot=Make/S01/EP001/Sequences/SQ010/Shots/SH0010
draft=$shot/Processing/v001
python3 -B Tools/check.py --locks "$draft"
```

実際の承認後に作業版内で `Reports/release.json` を作成します。返された `locks` オブジェクトをそのまま使い、`review` は `approved`、`approval_ref` は承認記録の参照先とします。`outputs` には承認済みの `Output/...` とハッシュの対応のみを入れます。承認記録は別途保存してください。ハッシュの一致と人による承認は別々に確認します。

## 復元を試す

最初にファイル一覧を確認し、信頼できる `report_sha256` を復元先の外に保管します。同じシェルで次のコマンドを実行します。復元先は**未作成の兄弟ディレクトリ**にします。`Review` が既にある場合は名前を変えてください。

```sh
python3 -B Tools/stage_release.py "$draft"
python3 -B Tools/stage_release.py "$draft" --to ../Review
(cd ../Review && python3 -B Tools/verify_release.py "$shot/Finished/v001")
```

別に保管したハッシュを `--report-sha256` の後に渡すと照合できます。再構築には出力を含まない隔離コピーを別に用意します。`--inputs-only` で入力を検証し、コードと環境を確認した上で、取り出したファイルだけを使って確定版の手順で再構築します。再度完全な検証と再生確認を行い、差異は元の記録を変えずに調べます。

復元先はカットごとに分け、メモ、ログ、ハッシュは別の場所に置きます。`.DS_Store` を含む未登録ファイルがあると検証は失敗します。`--inputs-only` は出力ファイルやディレクトリの欠落を許しますが、残っている出力の照合は行います。再構築時には不足した出力先を作成し、既存ファイルの上書きを防ぎます。

## 採用と保管

採用後は検証した `Finished/v001/` のみを対象カットに置き、既存の版を上書きしません。カットの `Studio/status.json` の `Finished` 配列に `v001` を追加し、選択した場合は `selected` に指定します。作業版が残っている間は登録も残します。各話の編集ではカットの版を指定します。次は `Editing/timeline.json` の `tracks` 配列に置くトラックの例です。

```json
{"id":"picture","clips":[{"unit":"S01_EP001_SQ010_SH0010","version":"v001"}]}
```

```sh
python3 -B Tools/check.py --json
python3 -B Tools/check.py --require-outputs --json
python3 -B Tools/check.py --cache-report
```

`ok` が真でも `incomplete` を確認します。通常の検査は復元のために出力の欠落を許容します。`--require-outputs` は別案を含む登録済みの全確定出力を照合します。空のプロジェクトでも成功するので、`versions.Finished` が編集内容と合うかも確認します。再構築できるかは実際に試してください。

### 各話の編集に使うファイルを確認する

その話の `Editing/` を開きます。編集プロジェクトで音楽、せりふ、効果音、字幕、フォント、色変換用ファイル、外部メディアを確認します。編集で追加した素材とその参照元を、カットと同じ固定形式で `assets.json` に記録します。追加素材がないと確認できた場合だけ `{}` を使います。登録済みのツールを使う場合は `Studio/tools.json` の該当レコードを省略せず、任意の `tools.json` に写します。編集用の原本は `Project/` に置きます。埋め込み参照と外部リンクは人が確認します。

プロジェクトのルートで `python3 -B Tools/check.py --edit-locks S01_EP001` を実行すると、確認用の案が表示されます。パス、ハッシュ、参照先を確認し、未解決の項目は `unresolved` のリストに文字列で残します。確認した記録をその話の `Editing/inventory.json` に保存します。未解決の項目を引き継ぐために元の記録を読み込むので、このファイルに直接リダイレクトしないでください。変更後は再確認します。検査範囲はタイムライン、依存関係の宣言、キャッシュを除く入力です。記録自体、空の説明ファイル、場所を確保する印は除きます。直下の `Editing/Cache/` には置き換え可能なキャッシュだけを保存します。

`{"state":"unstarted"}` は未着手と確認済みの空の編集にだけ使えます。記録の欠落、入力の追加・削除・改名・変更、未解決のリンクがあれば、`ok` が真でも `pending_edits` を確認します。未確認の話が一つでもあると、プロジェクト全体で共有素材の整理候補を保留します。台帳には既知の使用箇所が表示され、他の未使用の入力は `Archive.pending-edits` で保護されます。`--require-outputs` はカットの確定版を検査します。各話の納品物は別途確認してください。

[保留リスト](Archive/holds.json) は登録素材とその上流を保護します。`review_candidates` に出るのは、参照がなく再構築可能と明記された派生物だけです。埋め込み参照や実行中の処理も確認します。一つのカットの参照を外してもファイルは消えません。削除には別途許可が必要です。素材登録後は `--ledger` で依存関係を出力し、ルートでツールキットの `asset-ledger` と併用できます。

## 保管済みカットを復元する

作業版を整理した後は保管済みの `Finished` から始めます。固定した `Materials/` と `Tools/` を登録したパスに置きます。確認時に別途保管したハッシュを `REVIEW_SHA256` に設定し、新しい兄弟ディレクトリを使います。

```sh
shot=Make/S01/EP001/Sequences/SQ010/Shots/SH0010
release=$shot/Finished/v001
python3 -B Tools/stage_release.py "$release" --inputs-only --to ../Restore --report-sha256 "$REVIEW_SHA256"
(cd ../Restore && python3 -B Tools/verify_release.py "$release" --inputs-only --report-sha256 "$REVIEW_SHA256")
```

照合した入力だけを取り出します。確定版の `Build/recipe.json` とツール設定を確認し、`Restore` 内で作品の手順に従って再構築します。検証ツールはマニフェスト内のコマンドを実行しません。出力のハッシュをすべて照合し、再生確認が終わるまで元の版を残してください。

```sh
(cd ../Restore && python3 -B Tools/verify_release.py "$release" --report-sha256 "$REVIEW_SHA256")
```
