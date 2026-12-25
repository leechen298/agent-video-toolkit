# 多言語 MP4 パッケージャー

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

**1.0.0** · [映像の品質検査](../video-qc/README.ja.md) · [サンプル](../../examples/media/demo.py) · [検証結果](../../benchmarks/media.json)

MOV または MP4 から一本の映像ストリームを再エンコードせずにコピーし、指定したミックス音声を AAC にエンコードします。切り替え可能なテキスト字幕も追加できます。元ファイルの音声、字幕、チャプターは引き継ぎません。マスターを保管し、翻訳を切り替える場合は字幕を焼き込んでいない映像を用意します。

## リポジトリのルートから実行する

Python 3.9 以上と、隣接する video-qc ディレクトリが必要です。PATH から新しい FFmpeg と FFprobe を呼び出せるようにします。pip パッケージは不要です。オフラインのサンプルとテストは、標準の MPEG-4 エンコーダー、lavfi、二つのテスト音で一時的なクリップを作成し、終了時に削除します。検証した FFmpeg 9.1 のビルドでは AAC、SRT、mov_text のエンコーダーを利用できました。お使いのビルドで対応コーデックと利用条件を確認してください。

```sh
python3 -B examples/media/demo.py
python3 -B examples/media/test_media.py -v
```

ファイル名を置き換えて最初のコマンドで計画を確認します。内容を確認してから、そのコマンドの末尾に `--execute` を追加して実行してください。その後、二つ目のコマンドで新規ファイルを検証します。

```sh
python3 -B tools/media-packager/media_packager.py picture.mp4 --audio zho=zh.wav --audio eng=en.wav --default-audio eng --subtitle zho=zh.srt --out release.mp4 --json
python3 -B tools/video-qc/video_qc.py release.mp4 --compare picture.mp4 --decode --json
```

| オプション | 内容 |
| --- | --- |
| `SOURCE` | 映像ストリームが一本だけの MOV または MP4 です。 |
| `--audio LANG=FILE` | ミックス音声ごとに指定します。最低一本が必要で、各ファイルにはモノラルかステレオの音声トラックを一本だけ入れます。 |
| `--subtitle LANG=FILE` | 任意の UTF-8 プレーンテキスト SRT です。1ファイルあたり最大 8 MiB です。 |
| `--default-audio LANG`, `--default-subtitle LANG` | 種類ごとに既定トラックを変更できます。省略時はそれぞれ先頭です。 |
| `--out NEW.mp4` | ハードリンクを利用できる既存のディレクトリに新しいファイル名を指定します。 |
| `--execute` | 一時コピーを作成して検証後、既存ファイルを上書きせずに出力します。 |
| `--json` | JSON を簡潔に出力します。`mode`、`written`、`qc` を確認します。 |
| `--version` | バージョンを表示して終了します。 |

## Python API

`tools/media-packager` をモジュール検索パスに加え、言語とファイル名の組を渡します。成功時は辞書が返り、失敗時には例外が発生します。計画の確認だけなら `written` は false、`qc` は null です。コマンドの終了コードは計画または実行の成功が 0、失敗が 1、引数の構文エラーが 2 です。

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/media-packager").resolve()))
import media_packager

report = media_packager.package(
    "picture.mp4", "release.mp4", audio=[("zho", "zh.wav"), ("eng", "en.wav")],
    subtitles=[], default_audio="eng", execute=False,
)
print(report["mode"], report["written"], report["qc"])
```

## 利用上の制約

- トラックの種類ごとに重複のない英小文字3文字の言語コードを使います。`und`、`mul`、`zxx` は拒否されます。実際の言語は自分で確認してください。各ミックスと映像の開始時刻はゼロ、尺は既知で差は 50 ms 以内とします。AAC の目標ビットレートは 128 kb/s で、切り詰めや伸縮は行いません。
- SRT の各字幕には番号と空でない本文が必要です。映像の尺内で時間を重ねず、`HH:MM:SS,mmm --> HH:MM:SS,mmm` の形式で指定します。
- 実行時には映像パケットのハッシュ値と時刻を比較し、映像と音声をデコードして言語と既定トラックを照合します。字幕の文面とタイミングも読み戻します。安定したディレクトリで信頼できるローカルファイルを使い、出力一本分の空き容量を確保してください。計画を確認しただけではコーデックの互換性は保証されません。同期、ミックスの品質、言語の切り替えは実際のプレーヤーで確認してください。
