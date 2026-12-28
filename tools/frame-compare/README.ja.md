# 同一フレームの比較

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

**1.0.0** · [テスト](../../tests/test_frame_compare.py)

修正前後の同一フレームの PNG を比較し、変化のない修正対象と、変化した保護範囲を目視確認用に示します。

## 1 フレームで試す

Python 3 と PATH 上の FFmpeg が必要です。リポジトリのルートで実行します。黒い画像の左側に白い長方形を描く例です。出力されたローカルパスを開くと、左側の変化は 640 画素、右側は 0 画素で、どちらの警告もありません。

HTML レポートの言語は `--lang ja` で日本語、`--lang en` で英語（既定）、`--lang zh` で簡体字中国語に指定できます。JSON データはどの言語でも同じです。

```sh
(
  set -e
  work=$(mktemp -d)
  ffmpeg -v error -f lavfi -i "color=black:s=320x180" -frames:v 1 "$work/a.png"
  ffmpeg -v error -i "$work/a.png" -vf "drawbox=x=40:y=60:w=32:h=20:color=white:t=fill" "$work/b.png"
  python3 -B tools/frame-compare/compare.py "$work/a.png" "$work/b.png" --out "$work/review" --target 0,0,160,180 --protect 160,0,160,180 --tolerance 2 --lang ja
  echo "$work/review/index.html"
)
```

## フレームを対応させる

カメラ、時刻、解像度、表示変換をそろえます。ローカルの PNG 2 枚、または大文字と小文字まで同名の PNG をそろえた 2 つのフォルダーを指定します。サブフォルダーは使えません。元の設定で再レンダリングした同形式の入力を --baseline に指定できます。ファイル名順に処理し、PNG 以外の通常ファイルは無視します。全フォルダーで欠落したフレームの検出や位置合わせはできません。

```sh
python3 -B tools/frame-compare/compare.py before after --out review --target 0,0,160,180 --protect 160,0,160,180 --tolerance 2 --baseline repeat
```

## 確認範囲を設定する

--target と --protect は複数回指定でき、各範囲を個別に集計します。左上を原点とし、x,y,幅,高さ を画素単位で指定します。省略時は画面全体のみを測定します。画素ごとの RGB 各チャンネルの絶対差の最大値が、--tolerance（0–255、既定値 0）と、元画像と再レンダリング画像の同一画素での最大差の両方を超えると変化として数えます。再レンダリング時のノイズが大きいと小さな修正を見落とすことがあります。

```sh
python3 -B tools/frame-compare/compare.py a.png b.png --out check --target 40,60,32,20 --protect 0,0,40,60 --protect 160,0,160,180
```

## 結果の読み方

index.html をオフラインで開き、RGB 画像と、しきい値適用前の絶対差を 4 倍にして 255 で切り詰めた差分画像を並べて確認します。report.json の target_unchanged は変化がない対象範囲が一つでもあるフレーム数、protected_changed は保護範囲に変化があるフレーム数です。フレームごとの警告と範囲を修正の意図に照らしてください。画素の変化だけでは画質の向上を判断できません。

各フレームの下の **スライド比較** を開くと、比較用の重ね画像を読み込みます。マウスや指で画像を左右にドラッグするか、Tab キーでスライダーを選び、矢印キーで調整します。左に元画像、右に修正版を同じ縮尺で表示します。スクリプトが無効でも、並べた 3 枚のプレビューを原寸で開けます。

## 指標と制約

フレームごとの full、targets、protected で、総画素数 pixel_count と変化した画素数 changed_pixels を確認します。mae は RGB 全成分の絶対差の平均、max_delta は最大差で、いずれもしきい値適用前の値です。baseline_max_delta は再レンダリングとの最大差、未指定時は null です。デコード後の 8 ビット RGB 値を使い、プロファイルの照合、リニア光や知覚に基づく比較は行いません。背景と表示変換を統一して不透明な画像を書き出してください。

## 処理が停止する場合

信頼できる静止 PNG を使用します。上限は各チャンネル 8 ビット、1 枚 96 MiB、16,777,216 画素、1 辺 32,768 画素です。--out は入力フォルダー外の既存の親フォルダーに新しい出力先を指定します。対応ファイルの欠落、サイズ不一致、破損、透明画素、連番内のシンボリックリンク、範囲指定の誤りがあると終了コード 2 で停止します。警告があってもレポート作成完了時は 0 を返します。
