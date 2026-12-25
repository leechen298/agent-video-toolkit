# リソースを探し、検証結果を読む

[English](cli.md) · [简体中文](cli.zh-CN.md) · 日本語 · [映像制作ガイド](../production-guide/README.ja.md) · [ローカルでの再現テスト](test-report.ja.md) · [データ仕様](architecture.ja.md) · [エージェント向けの手順](../skills/agent-video-toolkit/SKILL.md)

リポジトリのルートで Python 3.10 以降を使います。Unix では `./avt` でも実行できます。起動スクリプトの場所を基準に、問い合わせのたびに 6 種類の公開データを読み込みます。Python 標準ライブラリだけで動作し、データベース、追加パッケージ、素材のダウンロード、アカウント、ネットワーク接続は不要です。

## 制作上の疑問から調べる

圧縮テクスチャを使ったモデルは、そのまま読み込めるでしょうか。形式で検索し、モデルに関連付けられた実測レポートをたどって、元ファイルと変換後の結果を比べます。

```sh
python3 avt check --lang ja
python3 avt categories --lang ja
python3 avt search KTX2 --kind catalog --tested --exclude-manual --lang ja
python3 avt show tevy-street-lamp --lang ja
python3 avt related tevy-street-lamp --kind benchmark --lang ja
python3 avt search 街路灯 --kind benchmark --lang ja
python3 avt show raw-street-lamp --lang ja
python3 avt show import-street-lamp --lang ja
```

`街路灯` で検索した 3 件のレポートは、モデルにひも付くテストと一致します。元の GLB は検証エラーが 0 件でも、Blender 5.2.2 で読み込めませんでした。検証ツールは圧縮に関わる 2 種類の拡張を検査していませんでした。変換後は読み込めましたが、街路灯の底面は原点より約 10 cm 下にあります。夜間の照明は未検証です。採用前に**入力ファイル、変換手順、ソフトウェアのバージョン、検証の範囲**を自分のカットの条件と照らし合わせます。

表示言語にかかわらず、英語、簡体字中国語、日本語をまとめて検索します。大文字・小文字や全角表記を正規化し、空白で区切った検索語をすべて含む項目を抽出します。ID やタイトルに一致した項目から順に表示します。手法を探すときは項目の種類や制作工程で絞り込めます。

```sh
python3 avt search --kind recipe --category post-production --lang ja
python3 avt search --category rendering --cost free --platform macOS --lang ja
python3 avt search --kind benchmark --verdict fail --lang ja
python3 avt search --kind guide --limit 5 --lang ja
python3 avt search --help
```

| オプション | 使い方 |
|---|---|
| `--kind` | 外部リソース `catalog`、汎用ツール `tool`、制作手順 `recipe`、テスト・評価 `benchmark`、事例 `showcase`、ガイド `guide` から選びます。 |
| `--category` | `avt categories` にある工程 ID を指定します。1 件が複数の工程に該当することがあります。 |
| `--type`、`--tag`、`--platform` | サブタイプ、タグ全体、明記された対応プラットフォームで絞り込みます。対応状況が不明なものは一致しません。 |
| `--cost` | 無料 `free`、有料 `paid`、無料・有料の両方 `mixed`、不明 `unknown`。使用前に提供元で料金とライセンスを確認してください。 |
| `--evidence` | 項目自体の根拠を指定します。調査 `research`、公式資料 `official`、第三者の事例 `community`、ローカルでの実測 `local`、実制作での検証 `production` が対象です。 |
| `--tested` | ローカルまたは実制作のレポートが参照している項目を抽出します。失敗や条件付きの結果も含みます。 |
| `--exclude-manual` | `manual-review` タグの付いた項目を除きます。これらは人による権利確認が必要なため、自動選択や自動ダウンロードの対象から外します。検索に残った項目も用途ごとに利用条件を確認します。 |
| `--verdict` | 合格 `pass`、条件付き `conditional`、失敗 `fail`、判定保留 `inconclusive` のいずれかでレポートを探します。 |
| `--limit` | 最大表示件数を正の整数で指定します。 |
| `--lang en`、`--lang zh`、`--lang ja` | テキスト表示は英語が既定で、簡体字中国語と日本語に切り替えられます。JSON の多言語フィールドには常に 3 言語が含まれます。 |

検索語とフィルターはすべて AND 条件です。該当件数が 0 なら、現在のカタログに一致する項目がありません。`python3 avt doctor` は OS、アーキテクチャ、Python のバージョンと、PATH 上にあるコマンドを表示します。対象のプログラムは起動しません。インストールしてあっても PATH にないものは検出されません。

## 別のプロジェクトから読み取る

ローカルのリポジトリにある `avt` の絶対パスを指定します。次の関数は項目と参照関係を読み取ります。ライブラリのコピーや共有索引への書き込み、項目に含まれるコマンドの実行は行いません。

```python
import json, subprocess, sys
from pathlib import Path

def read_entry(checkout: Path, record_id: str):
    result = subprocess.run(
        [sys.executable, str(checkout / "avt"), "show", record_id, "--json"],
        capture_output=True, check=True, encoding="utf-8",
    )
    return json.loads(result.stdout)
```

| コマンド | `--json` 指定時の標準出力 |
|---|---|
| `search` | 項目の全フィールドを含む配列です。検索語もフィルターもなければ、全項目を規定の順に返します。 |
| `show ID` | 指定した項目に、それを参照する ID の配列 `backlinks` を加えて返します。テキスト表示では参照先に →、参照元に ← が付きます。 |
| `related ID` | 参照先と参照元をまとめ、重複を除いた項目を返します。`--kind` で絞り込めます。 |
| `categories` | 工程 ID、3 言語の名称、件数を返します。 |
| `check` | 検証結果、種類ごとの件数、工程数を返します。 |
| `doctor` | `python`、`os`、`arch` と、各コマンドが PATH 上に存在するかを真偽値で示す `on_path` を返します。 |
| `export` | 常に JSON で出力します。v1 は `version`、`categories`、`items` を含み、逆参照は付けません。 |

終了コードは成功が 0、不明な ID や無効なデータが 1、引数の誤りが 2 です。エラーは標準エラー出力に送られます。終了コードを確認してから標準出力を解析してください。エディターとの連携には v1 の[コレクション仕様](../schemas/collection.schema.json)、[項目仕様](../schemas/record.schema.json)、[エクスポート仕様](../schemas/export.schema.json)をオフラインで使えます。

## 公開前の確認

`python3 avt check` と `python3 -B -m unittest discover -s tests -p 'test_avt*.py'` を実行します。データ形式、日付、ID の参照関係、ローカルファイル、URL の構文、公開時に漏れやすい一部の情報を検査します。コレクションの JSON と参照するエントリーファイルは各 4 MiB、PNG または WebP のプレビューは各 512 KiB が上限です。大きな素材は提供元へのリンクを掲載します。公開前にメタデータ、検証の根拠、リンク、利用条件、画像を人の目で確認してください。オフラインの検査では、外部 URL にアクセスできるか、結論が正しいか、ライセンスが特定の用途を認めるかまでは確認できません。
