# アセット台帳

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

**1.0.0** · [スキーマ](manifest.schema.json) · [サンプル](../../examples/asset-ledger/demo.py) · [テスト](../../examples/asset-ledger/test_ledger.py) · [検証結果](../../benchmarks/asset-ledger.json)

ファイルを差し替える前に、直接の派生ファイルから、その先にあるショットや納品物まで、登録済みの影響範囲を確認できます。プロジェクトごとに台帳をローカルに保管します。登録したファイルだけを読み、ディレクトリの一括走査、シンボリックリンクの追跡、ファイルの変更、削除の判断は行いません。

## 実行

ディレクトリのファイル記述子と O_NOFOLLOW に対応する POSIX 環境で Python 3.10 以上を使います。macOS arm64 で検証しました。pip パッケージ、初期設定、ネットワーク、プロジェクト用データベースは不要です。リポジトリのルートから実行します。

```sh
python3 -B examples/asset-ledger/demo.py
python3 -B examples/asset-ledger/demo.py --sample
python3 -B examples/asset-ledger/test_ledger.py -v
```

サンプルは一時プロジェクトに6件の記録を作成し、終了時に削除します。二つ目のコマンドは対応する台帳のひな形だけを表示します。実際に使う場合は、用途に合わせて編集した台帳を非公開のプロジェクトに保存し、次のパスを置き換えてください。

```sh
python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --impact palette
python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --json
python3 -B avt export | python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --catalog - --json
```

## 初回の登録

次はローカルファイル一つと、ファイルのない論理的なショット一つを登録する最小例です。パス、出所、確認メモは実際の情報に置き換えてください。サイズとハッシュ値は意図的に省略しています。初回は計測値を出力して終了コード 1 を返します。元データを確認して基準値を記録してください。既存の基準値と予期せず一致しなかった場合は、自動的に更新せず原因を調べます。

```json
{
  "version": 1,
  "root": ".",
  "assets": [
    {
      "id": "palette",
      "kind": "original",
      "path": "palette.txt",
      "source": {"status": "pending", "note": "Confirm the supplied revision"},
      "rights": {"status": "pending", "note": "Check allowed uses"},
      "depends_on": []
    },
    {
      "id": "intro",
      "kind": "shot",
      "source": {"status": "reviewed", "note": "Local shot plan"},
      "rights": {"status": "pending", "note": "Review input terms"},
      "depends_on": ["palette"]
    }
  ]
}
```

| フィールド | 規則 |
| --- | --- |
| `version`, `root` | バージョンは 1 です。台帳のあるディレクトリ（`.`）またはその配下のディレクトリを指定します。 |
| `id` | プロジェクト内で一意の ID です。先頭は半角英数字、以降はピリオド、ハイフン、アンダースコアも使用できます。 |
| `kind`, `depends_on` | `original` の依存先は空配列です。`derived`、`shot`、`delivery` には直接の入力 ID を重複なく一つ以上記載します。 |
| `path` | ルート配下の通常ファイルを一意の相対パスで指定します。原本と派生ファイルは必須で、ショットと納品物はファイルのない論理レコードでも登録できます。 |
| `bytes`, `sha256` | ファイルの非負のバイト数と、小文字の16進数 64 桁のハッシュ値を両方記録します。初回の測定時は両方を省略できます。 |
| `source`, `rights` | 各項目に空でない `note` と `status` を記載します。状態は `pending` または `reviewed` で、権利には `restricted` も指定できます。 |
| `public_id` | 任意の AVT 公開項目 ID です。リンクは参照用です。 |

## 結果の読み方

- `--impact ID` は直接と間接の参照元を列挙します。両方に該当する項目は直接の参照元として一度だけ表示します。依存先の欠落と、実際に循環に含まれる項目も報告します。未登録のファイルやほかのファイル形式の内部参照は把握できません。
- `--catalog FILE` または `--catalog -` を指定すると、指定した AVT v1 エクスポートで公開 ID の有無を照合します。エクスポートを省略した場合、参照は未確認のままです。ID が見つかっても、ファイルの同一性、ライセンスの有効性、互換性の保証にはなりません。
- `--json` は順序の安定したレポートを出力します。有効な台帳では `errors` と `reviews` を分けて表示します。`integrity_ok` はエラーが検出されなかったことを示します。エラーも要確認項目もない場合に限り、`ok` が真となり終了コード 0 を返します。問題の検出または読み込み失敗は 1、引数の構文エラーは 2 です。`--version` でバージョンを表示して終了します。
- 重複候補は読めたファイルの実測サイズと SHA-256 でまとめます。論理サイズは各パスを、重複を除いたサイズはサイズとハッシュ値の組を一度ずつ数えます。クローン、ハードリンク、ファイルシステムの管理領域、利用権の違い、未登録の参照元があるため、差分から解放できる容量や削除の可否は判断できません。

## Python API

`tools/asset-ledger` をモジュール検索パスに追加し、`asset_ledger.audit(manifest, impact=None, catalog=None)` を呼び出します。後ろの二つはキーワード専用引数です。設定が無効な場合は `ValueError` または `OSError` が発生することがあります。

信頼できる安定したローカルディレクトリを使い、台帳と任意のエクスポートには実体のパスを指定します。システムの別名を含め、パス内のシンボリックリンクは拒否されます。アセットの相対パスはスラッシュで区切り、ドットだけのパス要素は含めません。JSON 入力は各 32 MiB までです。ファイルは順次読み込み、プロジェクト全体のスナップショットは作成しません。レポートには相対パス、ハッシュ値、参照関係が含まれるため、非公開で保管してください。確認メモは記入の有無だけを確認し、レポートには含めません。
