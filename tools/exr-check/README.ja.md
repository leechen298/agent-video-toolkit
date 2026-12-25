# OpenEXR のチャンネル検査

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

**1.0.0** · [サンプル](../../examples/exr-check/demo.py) · [検証結果](../../benchmarks/exr-check.json)

合成前にフラットな EXR のチャンネルを読み取り専用で検査します。独立した Python 環境で OpenEXR と NumPy を使用してください。macOS arm64、Python 3.12.13、OpenEXR 3.5.5、NumPy 2.5.5 で検証しました。OpenEXR の Python ストリーム API を使用します。

## サンプルで試す

必要に応じて検証時と同じパッケージを仮想環境にインストールします。リポジトリのルートから実行してください。サンプルとテストはレンダラーを使わずに一時ファイルを作成し、終了時に削除します。

```sh
python3 -m pip install OpenEXR==3.5.5 numpy==2.5.5
python3 -B examples/exr-check/demo.py
python3 -B examples/exr-check/test_exr.py -v
```

6×4 のサンプルでは Left レイヤーが合格しました。全体走査で Right.Depth.Z の (3, 1) に無限大を検出しました。レイヤー未指定のプリセットでは対象を特定できず、不合格になりました。

## ローカルファイルを検査する

まず全チャンネルを調べて実際の名前を確認します。例のパス、レイヤーの接頭辞、寸法を納品条件に合わせて置き換えます。対象を絞り込むと、結果はその範囲に限られます。

```sh
python3 -B tools/exr-check/exr_check.py frame.exr --json
python3 -B tools/exr-check/exr_check.py frame.exr --preset passes --prefix Left --size 1920x1080 --json
python3 -B tools/exr-check/exr_check.py frame.exr --prefix Left --channel Depth.Z --channel Combined.A --alpha Combined.A --json
```

| オプション | 検査内容 |
| --- | --- |
| `--preset all` | 既定のモードです。各チャンネルで NaN と正負の無限大を検査します。 |
| `--preset rgba` | R、G、B、A を必須とし、アルファの被覆率を確認します。 |
| `--preset passes` | float32 の Combined.R/G/B/A、Normal.X/Y/Z、Depth.Z を必須とし、Combined.A を検査します。 |
| `--prefix NAME` | 末尾のドットは付けません。rgba または passes の候補が複数ある場合はレイヤーを明示します。接頭辞なしの場合は `.` を指定します。 |
| `--channel NAME` | 接頭辞からの相対チャンネル名を正確に指定します。複数回指定できます。プリセットとは併用できません。 |
| `--alpha NAME` | 全体検査または個別選択時に、選択済みのチャンネルをアルファとして検査します。 |
| `--size WxH`, `--dtype TYPE` | データウィンドウの寸法または選択したチャンネルの型を指定します。型は float16、float32、uint32 です。 |
| `--max-mib N` | デコード前に全チャンネル配列の推定サイズを制限します。既定の上限は 1024 MiB です。 |
| `--json` | 簡潔な JSON を標準出力に書き出します。省略するとインデントを付けます。 |
| `--version` | バージョンを表示して終了します。 |

## API と結果の読み方

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/exr-check").resolve()))
from exr_check import check, inspect

report = check("frame.exr", preset="passes", prefix="Left")
print(report["ok"], report["issues"])
```

- `check` は辞書を返します。`inspect(filename, *, prefix=None)` は厳密な8チャンネルのプリセットを実行し、要約を返すか `ValueError` を送出します。コマンドの終了コードは合格が 0、不合格または検査不能が 1、引数の構文エラーが 2 です。
- `finite` は選択したチャンネルだけに適用されます。null は検査が完了しなかったことを示します。最小値と最大値は有限値だけで求めます。`first_xy` はデータウィンドウのオフセットを含む座標です。HDR の色値は 1 を超えることがあります。深度を検査対象に含めた場合、背景を表す無限大も不合格になります。
- アルファには正の値が存在し、各値が許容誤差 0.00001 で 0～1 の範囲に収まる必要があります。coverage はゼロを超える画素の割合、opaque は 0.999 以上の画素の割合です。両方とも分母はデータウィンドウの全画素数です。既定モードではアルファチャンネルを自動判定しません。
- 信頼できるローカルファイルを使用します。単一パートで、全解像度のスキャンライン形式または単一レベルのタイル形式が対象です。Deep、マルチパート、サブサンプリング、複数レベルのタイルは対象外です。一部のチャンネルを選んでも内部では全配列を読み込みます。推定値は1画素1チャンネルあたり4バイトで、作業用メモリは含みません。ネイティブデコーダーのエラーは標準エラーにも出力されることがあります。数値検査だけで画質は判定できません。
