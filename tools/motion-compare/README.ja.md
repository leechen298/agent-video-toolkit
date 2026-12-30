# 等速の映像比較

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[1.0.0](compare.py) · [test_motion_compare.py](../../tests/test_motion_compare.py)

基準映像を上、候補を下に並べて等速で再生します。両方の素材と書き出し後の映像で、指定範囲の輝度と暖色の明部を確認します。

## 素材をそろえる

Python 3 と ffprobe、libx264 を備えた FFmpeg を使います。ローカルの MP4 または MOV のフレーム数、レート、サイズをそろえます。映像はプログレッシブの 1 トラック、正方画素、BT.709 リミテッドレンジの yuv420p タグが必要です。先頭時刻は 0、各フレームの長さは一定の整数ティックにします。動きとカメラを先に合わせます。

回転を適用済みの信頼できる完成素材を使います。入力に音声があっても、音声、字幕トラック、チャプターは出力から除外します。既定では全区間を使い、--end のフレームは含みません。出力の親フォルダーは事前に用意します。全フレームを調べて複数回デコードするため、短いクリップを推奨します。時刻が正確でも重複画像や動きのずれはあり得ます。比較映像は非可逆圧縮で高さが 2 倍になるため、再生端末の互換性も確認してください。

## 合成素材で試す

リポジトリのルートで実行します。例では一時フォルダーに 60 fps の短い映像を 2 本作り、無音の 64 × 96 H.264 ファイルのパスを表示します。下段の矩形がフレーム 12 でオレンジ色になります。まず等速で見てからフレーム 11、12 をコマ送りで確認します。

```sh
(
  set -e
  work=$(mktemp -d)
  tags="setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
  for version in before after; do
    vf=null
    if [ "$version" = after ]; then
      vf="drawbox=x=8:y=8:w=32:h=24:color=orange:t=fill:enable='gte(n,12)'"
    fi
    ffmpeg -nostdin -n -v error -f lavfi -i color=black:s=64x48:r=60 -vf "$vf,$tags" -frames:v 24 -c:v libx264 -threads 1 -pix_fmt yuv420p "$work/$version.mp4"
  done
  python3 -B tools/motion-compare/compare.py "$work/before.mp4" "$work/after.mp4" --start 0 --end 24 --roi 8,8,32,24 --out "$work/review"
)
```

## 無音の比較映像を書き出す

新しいフォルダーを指定します。例では 0 から 23 フレームまでを使います。片側の映像の左上を原点として x、y、幅、高さをすべて偶数で指定します。両入力と comparison.mp4 のデコード結果からフレーム数と各表示時刻を検査します。

```sh
python3 -B tools/motion-compare/compare.py before.mp4 after.mp4 --start 0 --end 24 --roi 8,8,32,24 --out review
```

## 結果の読み方

測定枠は画面上で固定されます。report.json の frames は素材と出力の 0 始まりのフレーム番号の対応を示します。before と top、after と bottom を比較し、それぞれの素材と書き出し後にデコードした映像の差を確認します。中央値が安定しても一瞬のちらつきを見落とすことがあります。この例で下段の warm_fraction は 0 から 1 に変化します。半分を覆うフレームがなくても時間方向の中央値は 0.5 です。

lower_median_y は 8 ビットのリミテッドレンジ Y 値の中央値で、偶数個の場合は中央の小さい方を採用します。warm_fraction は両しきい値を満たす画素数を枠内の全画素数で割った値です。min_unclipped_r_prime_minus_b_prime は R′ − B′ のしきい値です。BT.709 でクリップ前のフルレンジ値の差を求めます。2 × 2 画素で色差を共有します。medians は各指標の時間方向の中央値で、偶数フレームの場合は中央 2 値の平均を取ります。--min-y と --min-rb は 0–255 で指定できます。

## 暖色の明部が減る段階を調べる

report.json の before と after で素材の変化を、after と bottom で圧縮の影響を確認します。合成チャート用の既定の暖色マスクは Y ≥ 128 かつ R′ − B′ ≥ 64 です。両しきい値を基準映像に合わせて調整します。等速でちらつき、露出変化、遮蔽を確認します。面積比だけでは温度や材質は判断できません。

```sh
python3 -B tests/test_motion_compare.py -v
```
