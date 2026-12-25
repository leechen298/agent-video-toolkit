# 映像の品質検査

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

**1.0.0** · [多言語 MP4 パッケージャー](../media-packager/README.ja.md) · [オフラインのサンプル](../../examples/media/demo.py) · [検証結果](../../benchmarks/media.json)

ローカル動画のトラック、タイムスタンプ、デコードしたフレーム数を確認します。再多重化した後は、元ファイルを指定して圧縮映像パケットを比較できます。

## 実行

Python 3.9 以上を使い、PATH から FFprobe を呼び出せるようにします。デコードとサンプルには FFmpeg も必要です。pip パッケージは不要です。検証環境は macOS arm64 と FFmpeg 9.1 です。リポジトリのルートから実行します。

```sh
python3 -B examples/media/demo.py
python3 -B examples/media/test_media.py -v
```

2秒間のサンプルでは 48 フレームをデコードし、映像パケット 48 個すべての内容とタイミングを保持できました。同じタイミングの別映像はペイロード照合で不一致になりました。次のファイル名を手元のものに置き換えてください。最初のコマンドはメタデータだけを読みます。

```sh
python3 -B tools/video-qc/video_qc.py release.mp4 --json
python3 -B tools/video-qc/video_qc.py release.mp4 --timestamps --decode --json
python3 -B tools/video-qc/video_qc.py release.mp4 --compare picture.mp4 --decode --json
```

| オプション | 検査内容 |
| --- | --- |
| 既定 | ストリームのメタデータ、言語、既定フラグ、記録されていれば宣言されたフレーム数を読みます。 |
| `--video N` | 両ファイルで使う映像ストリームの番号です。0 から始まり、既定は 0 です。カバー画像は選べません。 |
| `--timestamps` | PTS で並べた表示区間の連続性と、ファイル順の DTS の単調増加を検査します。B フレームの並べ替えは許容します。 |
| `--compare ORIGINAL` | 両ファイルの時間検査も行います。パケット数、順序を含むペイロード、有理数のタイムスタンプ、コーデック、画面サイズ、追加設定データを照合します。 |
| `--decode` | FFmpeg で選択した映像とすべての音声をデコードし、フレーム数の宣言があれば実測値と比較します。 |
| `--json` | JSON を簡潔に出力します。`null` は検査を実行しなかった項目です。 |
| `--version` | バージョンを表示して終了します。 |

## Python API

`tools/video-qc` をモジュール検索パスに追加し、戻り値の辞書の `ok` を確認してください。入力やプロセスのエラーは例外になります。コマンドの終了コードは、指定した全検査に合格した場合は 0、失敗は 1、引数の構文エラーは 2 です。

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/video-qc").resolve()))
import video_qc

report = video_qc.inspect("release.mp4", video=0, timestamps=True,
                          full_decode=True, reference="picture.mp4")
print(report["ok"], report["comparison"])
```

## 結果の読み方

- メタデータを読み取れた場合でも、パケットやフレームの検証は別途必要です。パケット数とデコードしたフレーム数は別々に集計します。映像パケットごとの SHA-256 のバイナリ値を順に連結し、その SHA-256 を計算します。各パケットの PTS、DTS、長さは秒単位の正確な有理数で扱います。元ファイルとの照合には音声、字幕、コンテナのメタデータ、ストリームのサイドデータ、デコード後の画素は含みません。
- 信頼できるローカルの MOV/MP4 または Matroska/WebM を使用します。厳密な時間検査には PTS、DTS、正の長さが必要です。項目の欠落、意図的なタイムラインの編集、コンテナの時間精度不足が原因で失敗する場合があります。パケット数に応じて一時メタデータとメモリ使用量が増えます。ヘッダーの検査は 60 秒、ほかのコマンドはそれぞれ 4 時間でタイムアウトします。
- 空ファイルやシンボリックリンクは入力できません。`--decode` は検査対象のファイルに適用します。画面の欠陥、同一画像の繰り返し、ラウドネス、台詞の同期、プレーヤーの動作は別途確認してください。
