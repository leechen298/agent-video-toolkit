# glTF インスペクター · 1.0.0

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

[オフラインのサンプル](../../examples/gltf-inspector/triangle.py) · [検証結果](../../benchmarks/gltf-inspector.json)

ローカルの glTF 2.0 アセットを読み込む前に検査します。読み込み先が Meshopt 圧縮のジオメトリ、量子化した頂点、BasisU テクスチャに対応していない場合は、展開済みの GLB を別に作成できます。将来の読み込みに備えて元ファイルは保管してください。

## インストールと試用

リポジトリのルートで次のコマンドを実行します。Python 3.9 以上と、ESM、WebAssembly、同期版の `import.meta.resolve` に対応する新しい Node.js が必要です。PATH から node と npm を呼び出せるようにしてください。macOS arm64、Python 3.14.7、Node.js 26.0.0、npm 11.12.1 で検証しました。ほかのバージョンやプラットフォームは未検証です。

```sh
npm ci --prefix tools/gltf-inspector --ignore-scripts --no-fund --no-audit
python3 -B examples/gltf-inspector/triangle.py
python3 -B tools/gltf-inspector/test_inspector.py -v
```

インストール時に [package-lock.json](package-lock.json) で固定したバージョンの依存パッケージを取得し、このツールの node_modules を置き換えます。その後のサンプルとテストには pip パッケージ、レンダラー、ネットワーク接続は不要です。一時ディレクトリにファイルを作成し、終了時に削除します。サンプルが成功すると、出力 JSON の `ok` が true、`after` が空のリストになります。テストでは復元した座標、外部バッファ、不正なパス、依存先の欠落、未対応のマテリアル、既存ファイルの上書き防止も確認します。

## アセットを検査する

`assets` をローカルの作業ディレクトリに置き換え、モデル名をそのディレクトリからの相対パスで指定します。

```sh
python3 -B tools/gltf-inspector/inspector.py validate scene.gltf --root assets --json
python3 -B tools/gltf-inspector/inspector.py validate model.glb --root assets --json
python3 -B tools/gltf-inspector/inspector.py prepare model.glb --root assets --out expanded --json
python3 -B tools/gltf-inspector/inspector.py validate expanded/model.glb --root assets --json
```

| 引数 | 内容 |
| --- | --- |
| `validate SOURCE` | ファイルを新規作成せずに GLB または glTF を読み、構造、拡張機能の宣言、ローカルの依存先を検査します。 |
| `prepare SOURCE` | 対応する圧縮 GLB を展開し、結果を検証して変換レポートを返します。 |
| `--root DIR` | 作業ルートです。既定は現在のディレクトリです。入出力パスはこのルートの下で解決し、絶対パスもルート内に限定します。 |
| `--out DIR` | prepare では必須です。新しいディレクトリを指定します。既存のファイルやディレクトリは拒否します。 |
| `--json` | 一つの JSON オブジェクトを出力します。省略すると読みやすい要約を出力します。 |

終了コード 0 は `ok` が true であることを示します。1 は入力の不備、未対応の拡張機能、不完全な検査、ツールのエラーを示します。2 は引数の構文エラーで、使用方法を標準エラーに出力します。エラーがゼロでも、検証対象外の拡張機能が含まれる場合があります。`unsupported`、`truncated`、`warnings` も確認してください。件数は検証ツールの集計値です。`issues` にはエラーを優先して最大 12 件の例を表示します。検証ツールは 400 件で収集を打ち切り、打ち切られた検査は合格しません。

展開に成功すると、新しいディレクトリに `model.glb` と `prepare.json` が作成されます。レポートには入出力の SHA-256、`before` と `after` の検査結果、変換したアクセサーとテクスチャ、マテリアル拡張の名前、処理時間（秒）が含まれます。後半の処理で失敗すると、ディレクトリと失敗レポートが残る場合があります。内容を確認し、別の新しい出力先を指定して再試行してください。コマンドが成功し、レポートの `ok` が true の場合に限りコピーを使用します。

## Python API

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/gltf-inspector").resolve()))
from inspector import validate, prepare

root = Path("assets")
result = validate(root, Path("model.glb"))
print(result["ok"], result["unsupported"], result["issues"])
# Only for an eligible compressed asset, with a fresh destination.
copy = prepare(root, Path("model.glb"), Path("expanded-python"))
print(copy, validate(root, copy)["ok"])
```

`validate` は検査に失敗した場合も結果を辞書で返します。`prepare` は検証を終えたファイルのパスを返し、失敗時は例外を送出します。同じディレクトリの Node スクリプトは信頼できるプログラム向けの内部インターフェースです。標準入力から一つの JSON オブジェクトを受け取り、標準出力の最終行に結果を返します。検証側の `{source, dependencies, extensions}` には正規化済みの絶対ソースパス、読み取りを許可したデコード済みの相対依存パス一覧、拡張機能名一覧を指定します。変換側の `{source, target}` は両方とも絶対パスです。Python のエントリーポイントが実行前後の検証、タイムアウト、出力のチェックを担当します。

## 適用範囲と注意点

- 信頼できる作業ディレクトリを使用し、処理中に変更しないでください。選択したルートから外れるパスとルート配下のシンボリックリンクは拒否します。外部バッファと画像の参照先はモデル自身のディレクトリ配下に限定します。検証時は埋め込みデータ URI も使用できますが、展開できるのは URI 参照のない GLB チャンクだけです。ローカル入力を想定しており、プロセスのサンドボックス機能はありません。大型モデルでは多くのメモリを使用します。各 Node プロセスは 120 秒でタイムアウトします。
- 展開には `EXT_meshopt_compression`、`KHR_mesh_quantization`、`KHR_texture_basisu` のいずれか一つ以上が必要です。通常の非圧縮ファイル、Draco、対応範囲外の拡張機能は拒否します。対応する圧縮拡張が検証対象外の場合、展開後に再検証できることがあります。元ファイルの検証でエラーが出た場合は変換を中止します。
- 整数の POSITION、NORMAL、TANGENT、TEXCOORD などの頂点属性を展開し、ベースプリミティブの法線と接線を正規化します。シーン内のノード変換は維持します。KTX2 は単一の 2D 画像で最大 16,777,216 ピクセルまで対応し、最高解像度のミップレベルを RGBA PNG にデコードします。大きくなるコピーのために空き容量を確保してください。
- メッシュ、ノード、マテリアル、テクスチャ、アニメーション、スキンの数を比較します。マテリアル名と、クリアコート、スペキュラー、放射強度、透過の各拡張機能で使用するスカラー値や色を確認します。拡張機能内のテクスチャマップや未対応のフィールドは拒否します。これらの検査だけでは見た目の一致は保証できません。使用先のアプリケーションで法線、色、アニメーション、寸法、スケールを確認してください。
- レポートにはアセット名や診断情報が含まれる場合があります。共有前に確認してください。ツールにはリポジトリのライセンスを適用します。依存パッケージと素材のライセンスは個別に確認してください。

## 実際のモデルでの再検証（任意）

`python3 -B avt show tevy-street-lamp --json` で入手元と固定バージョンのダウンロード情報を確認します。条件に一致する v1-lod0 の GLB をご自身で用意してください。スクリプトはローカルファイルのサイズとハッシュ値を照合し、一時コピーで検査します。元ファイルを保持し、ダウンロードは行いません。

```sh
python3 -B examples/gltf-inspector/verify_lamp.py street-lamp.glb
```

初回の検査では未対応の拡張機能が二つ検出される想定です。検証した環境では、展開後のコピーは接空間の警告が二つ残った状態で検証を通過しました。再度の書き込みは失敗し、どのファイルにも変更がないことを確認します。検証対象はファイルの互換性だけです。

## 更新履歴

**1.0.0 · 2026-12-25** 初版で CLI と Python API、ローカル依存先の確認、任意の GLB 互換コピー、オフラインテスト、再現可能なカタログ掲載モデルの検証を追加しました。
