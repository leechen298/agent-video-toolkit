# シリーズアニメの制作を始める

[English](README.md) · [简体中文](README.zh-CN.md) · 日本語

**[Codex で 5 秒の試写を作る](START-HERE.ja.md)**を読むか、コピー内の `START-HERE.html` をダブルクリックします。新しいパソコンでのソフトの準備から、修正、納品、復元まで案内します。

空の ZIP を使う場合は、展開して名前を変えた作品フォルダーを Codex で直接開きます。一式から始めるときは、隠しファイルを含む**空のフォルダー全体**をコピーするか、`--layout series` を使います。ツールキット外の自分の作品で[企画概要](Design/Brief.md)と[第 1 話の脚本](Make/S01/EP001/Studio/script.md)を記入します。最初のカットは計画中で、確定版はまだありません。

## ツールキットとの連携は任意

一式の作成ツールは、保存場所とカタログの照合用ダイジェストを `Studio/toolkit.local.json` に記録します。Git の対象外です。コピーを共有する際も除きます。空の ZIP は未接続です。移動後は Codex に新しい場所と版の確認、再接続を頼めます。検索は読み取り専用で、接続なしでも制作できます。再接続しても固定した入力やツールは変わりません。

Python 3.11 以上で、作品内から `python3 -B Tools/toolkit.py status` を実行して確認します。`status` を `link "PATH"` に替えると `avt` のあるツールキット一式のフォルダーに接続または再接続できます。`search TERM` で検索、`show ID` で項目を表示、`unlink` でローカルの連携だけを解除します。PATH、TERM、ID は実際の場所、検索語、項目 ID に置き換えます。

## コピーを確認する

Python 3.11 以降を使い、コピーしたプロジェクトのルートで実行します。`AGENTS.md` を確認し、[プロジェクト登録表](Studio/project.json)に作品名を記入します。追加パッケージやツール集への接続は不要です。

```sh
python3 -B Tools/check.py
python3 -B Tools/check.py --json
```

JSON の `incomplete` と `versions.Finished` を確認します。最初は計画中のカットが一つです。引き渡し前に `python3 -B Tools/check.py --require-outputs` で登録済みの出力を確認します。レビューと復元テストは別に行います。

## 各階層の役割

| 階層 | 管理する内容 | 参照先 |
|---|---|---|
| 作品 | 物語、画作り、素材、ツールの版 | [企画](Design/) · [素材](Materials/AGENTS.md) · [登録表](Studio/) |
| シーズン | 全体の展開と話をまたぐつながり | [S01](Make/S01/) · [制作メモ](Make/S01/Studio/) |
| 話 | 脚本、絵コンテ、制作、つながり、編集と納品 | [EP001](Make/S01/EP001/) · [制作メモ](Make/S01/EP001/Studio/) · [編集](Make/S01/EP001/Editing/) · [納品](Make/S01/EP001/Delivery/) |
| シーケンス | 複数の場面にまたがることもある一連の出来事 | [SQ010](Make/S01/EP001/Sequences/SQ010/) · [レイアウト](Make/S01/EP001/Sequences/SQ010/Studio/layout.md) |
| カット | ひと続きの画、狙い、前後とのつながり | [SH0010](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/) · [狙い](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Studio/brief.md) |

上位の規則を引き継ぎ、各階層の `AGENTS.md` に例外を、`README.md` に意図と確認点を、`Studio/status.json` に進捗を記録します。空欄に追加の指示はありません。各話の `Editing/` に編集データ、タイムライン、音声、字幕、色調整をまとめます。[作業版](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/)と[確定版](Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Finished/)はカットだけに置きます。

## カットと次の話を追加する

最初のコマンドは第 1 話の 2 カット目を、次のコマンドは第 2 話とその最初のシーケンス、カットを作ります。コピー内で必要なものだけを一度実行します。完全な ID を使うので別の話で同じカット番号を使えます。既存のカットは上書きしません。

```sh
python3 -B Tools/add_shot.py S01_EP001_SQ010_SH0020
python3 -B Tools/add_shot.py S01_EP002_SQ010_SH0010
python3 -B Tools/check.py
```

カット追加が中断して `Studio/.add_shot.pending` が残った場合は、まず書き込み中の処理を確認します。保留中の一覧と `Studio/project.json`、実際のフォルダーを照合してから手動で解決し、使用中の登録表を上書きしないでください。

## 開始、再開、引き継ぎ

1. **初回**は[話とシーケンス](Rules/Production.md)を読み、既存の方法、素材、制約を[調査](Rules/Research.md)します。[カット計画](Rules/ShotPlanning.md)を作り、短い比較試験の後、前後のつながりを含む低負荷の全尺プレビューを見ます。
2. **再開時**は状態、計画、直近の確認点から続け、新しい課題だけを調べます。確定版を変える場合は[新しい作業版](Rules/Revision.md)を作ります。
3. **レビュー**では実際の映像に対して[フレーム番号付きの記録](Rules/Review.md)を残します。採用手順、依存関係、承認記録、選定した納品物をそろえ、[マニフェストと復元の手順](FORMAT.ja.md)を確認してから採用します。
4. **整理前**に[保管指定](Archive/README.md)、共有素材、実行中の作業、[保管規則](Rules/Storage.md)を確認します。ツールによる検査は削除許可になりません。Git ではレンダー出力が無視されるため、納品物を別途バックアップします。
