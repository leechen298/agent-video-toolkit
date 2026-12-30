# レビューメモと素材フレームの照合

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

リポジトリ直下で Python 3.10 以上を使います。隣の video-review フォルダーも必要です。指定したメモの JSON と CSV のみを読みます。

## 実行例

```sh
python3 -B tools/cut-trace/trace.py examples/video-review/review.json examples/cut-trace/ranges.csv
python3 -B tools/cut-trace/trace.py examples/video-review/review.json examples/cut-trace/ranges.csv --expect-look glaze
```

最初のコマンドは JSON を出力します。次は意図的に 1 を返します。フレーム 24 は insert の 6 と glaze、71 は plate の 79 と base です。44 でルックが戻り、48 で素材が変わります。

## 編集表の作成

[映像レビュー](../video-review/README.ja.md) から avt-review/1 を書き出し、別途編集版とレートを確認します。4 MiB 以下の UTF-8 CSV で次のヘッダーを使います。

```csv
start,end,source,first,look,fps_num,fps_den
0,24,plate,8,base,24000,1001
24,44,insert,6,glaze,24000,1001
44,48,insert,26,base,24000,1001
48,72,plate,56,base,24000,1001
```

0 起点の [start,end) で全編を隙間なく指定します。first は start に対応するハンドル込みの素材フレームです。素材かルックが変わるたびに行を分けます。別名は半角英数字で始め、以降は _ と - も使えます。最大 64 文字です。数値は符号なしの 1〜10 桁、末尾 2 列はレートの分子と分母です。

## 結果の読み方

notes は指定フレームと 0 起点のメモ番号を示し、check は境界の前後を示します。同一素材の source_step は 1 が連続、0 が反復、1 より大きい値が飛び、負の値が逆戻りです。素材変更時は null です。静止や飛びの判断には実際の編集を確認します。

終了コード 0 は処理完了、1 は --expect-look との不一致、2 は入力エラーです。指定がない場合やメモが空の場合、0 でも修正範囲は確認できません。単一素材の等速区間のみが対象です。ディゾルブ、速度変更、素材のハッシュ、絵の変化は別途確認します。

```sh
python3 -B -m unittest discover -s tests -p test_cut_trace.py -v
```

## 症状から次の確認へ

表の ID をライブラリで検索するか、次のコマンドを使います。レシピは試験の進め方です。実際に検証済みの条件は関連するテスト記録で確認します。

```sh
python3 -B avt search "カット修正" --kind recipe --lang ja
```

| 症状 | レシピ ID |
| --- | --- |
| 静止画と再生時で違う | `motion-review-loop` · `motion-false-alarms` |
| 溶融物が固く見え、破片が似ている | `crater-uplift` · `melt-visibility` · `fragment-silhouettes` |
| 雲が急に現れ、稜線に継ぎ目がある | `cloud-entry` · `ridge-haze` · `plume-overturn` |
| 樹冠や建物が繰り返す | `forest-fire-occlusion` · `settlement-repetition` |
| 再入水でしぶきが出ない | `water-recontact` · `visibility-accounting` |
| 再レンダーの差や長い待ち時間 | `repeat-render-isolation` · `render-admission-order` |
| 作業の引き継ぎと復元 | `revision-handoff` · `archive-rebuild-map` |

## 質感・照明・反射の失敗例

完全版またはオフラインガイドで以下の ID を検索し、不採用案、比較条件、未確認の範囲を確認します。

| 症状 | 項目 ID |
| --- | --- |
| 熱い亀裂が金色の面につながる | `melt-root` · `glint-zones` · `emission-bridges` · `basalt-reference` |
| 塗装の艶が不自然、窓や開口が暗い | `canopy-reflection` · `imported-dark-glass` · `intake-contrast` · `emitter-overwrite` |
| 建物の別の部分が変わる、明るくても平板 | `roof-target` · `window-span` · `wood-reveal` |
| 海の光が帯になる、再開後に反射が変わる | `sunglint-breakup` · `glow-on-water` · `reflection-restart` · `crest-rejection` |
| 雲の影が欠ける、人工的な森、霞の境界 | `cloud-shadow-receiver` · `foliage-light-trial` · `snow-leaf` · `ridge-path` |
| 反射のちらつきと測定ミス | `glint-footprint` · `compression-pulse` · `sample-interval` · `finish-controls` |

完全版または配布版のルートで合成例を実行します。「失敗」は単一指標による判定が成立しないことを示します。

```sh
python3 -B examples/finish-controls/demo.py
```

以下は完全版のルート専用です。新しいディレクトリを指定して三言語のガイドと ZIP を作ります。

```sh
python3 -B scripts/shot_revision_pack.py --out output/shot-review-new
```
