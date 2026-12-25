# ローカルでの再現テストとレポート

[English](test-report.md) · [简体中文](test-report.zh-CN.md) · 日本語 · [映像制作ガイド](../production-guide/README.ja.md) · [コマンドライン](cli.ja.md)

信頼できるリポジトリのルートで Python 3.10 以降を使います。既定の 2 件は標準ライブラリだけで実行できます。素材台帳のテストには、ディレクトリのファイル記述子と `O_NOFOLLOW` をサポートする POSIX 環境も必要です。手持ちの映像、アカウント、ネットワーク接続は不要です。各サンプルは個別の一時ディレクトリで実行され、レポートは標準出力に表示されます。

~~~sh
python3 -B scripts/test_report.py
python3 -B scripts/test_report.py --json
python3 -B scripts/test_report.py --all --json
~~~

## テストの範囲

| サンプル | 必要な環境 | 合格時の確認内容 |
| --- | --- | --- |
| [cut-clock](../examples/production/check_cut.py) | Python | [カードを渡す場面](../examples/production/cut.json)は全 144 フレーム、音声は 288,000 サンプルです。指先がカードに触れるのはフレーム 84、サンプル位置 168,000 です。いずれも 0 から数えます。 |
| [asset-ledger](../examples/asset-ledger/demo.py) | POSIX 上の Python | 6 件のレコードが 3 ファイルを参照します。読み取った 28 バイトのうち、内容の重複を除くと 21 バイトです。重複は 1 組あり、パレットを直接参照する項目と間接的に参照する項目がそれぞれ 2 件あります。 |
| [gltf-inspector](../examples/gltf-inspector/triangle.py) | `--all` · Node.js と[バージョンを固定した依存パッケージ](../tools/gltf-inspector/README.ja.md) | 生成した三角形を逆量子化してもメッシュとノードは各 1 個です。必須の拡張は 1 個（`KHR_mesh_quantization`）から 0 個になります。 |
| [media-packager](../examples/media/demo.py) | `--all` · PATH 上の [FFmpeg と FFprobe](../tools/media-packager/README.ja.md) | 多重化後も映像パケットは 48 個、デコード結果は 48 フレームで、音声と字幕はそれぞれ 2 トラックです。タイミングとパケットの内容を照合し、既存ファイルの上書きが拒否されることも確認します。 |
| [exr-check](../examples/exr-check/demo.py) | `--all` · 使用中の Python に [OpenEXR と NumPy](../tools/exr-check/README.ja.md) が必要 | 6×4 の基本画像で、アルファ値がゼロ以外の画素の割合は 0.666667、完全に不透明な画素の割合は 0.333333 です。複数レイヤーを持つファイルでは、指定した 8 チャンネルは合格し、全 16 チャンネルを調べると、意図的に `[3, 1]` に入れた非有限の深度値が 1 件検出されます。 |

### シリーズの復元を別に試す

シリーズの場合は Python 3.11 以降で[確定版の復元](../templates/series-project/FORMAT.ja.md)を別途実行します。比較できるように v1 の報告はこれまでの 5 項目を維持します。練習用の JSON では `finished_rebuilt`、両カットの `identical`、`shared.archive_only` を確認します。

~~~sh
python3 -B templates/series_demo.py --json
~~~

実行するプログラムと引数はスクリプトで固定されています。カタログ内のコマンドの実行や依存パッケージのインストールは行いません。子プロセスの Python は隔離モードで起動し、ユーザーのサイトパッケージと `PYTHONPATH` を無視します。追加テストでは、必要なパッケージを導入済みの仮想環境を利用できます。外部プログラムの提供元を確認し、`PATH` にはプログラムのあるディレクトリを絶対パスで指定してください。

## 結果の読み方

- **passed** はサンプルが正常に終了し、測定値がテストデータの期待値と一致したことを示します。
- **skipped** は追加テストの依存関係が満たされなかった理由を示します。スキップは合格に数えません。EXR の依存関係に関する表示は、バインディングを読み込めない場合や `File` インターフェースがない場合にも出ます。
- **failed** は子プロセスの異常終了、タイムアウト、環境エラー、想定外の結果を示します。制限時間はツールのバージョン確認が 1 件あたり 8 秒、サンプルが 1 件あたり 90 秒です。詳しく調べるには、上の表にあるサンプルをローカルで個別に実行します。

終了コード 1 は 1 件以上の失敗、2 は引数の誤りを示します。終了コードが 0 でも追加テストがスキップされている場合があります。全件の合格を求めるときは、`scope` が `all` で、合格が 5 件、スキップが 0 件であることも確認します。

~~~python
import json
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-B", "scripts/test_report.py", "--all", "--json"],
    capture_output=True, text=True,
)
report = json.loads(result.stdout)
complete = (result.returncode == 0 and report["scope"] == "all" and
            report["summary"] == {"passed": 5, "failed": 0, "skipped": 0})
print(complete)
~~~

## 適用範囲と共有

[v1 のデータ仕様](../schemas/test-report.schema.json)は JSON Schema Draft 2020-12 に準拠しています。レポートには UTC の日付（`date_utc`）、OS の種類、アーキテクチャ、Python のバージョン（`environment`）、実行対象ごとの結果（`results`）が含まれます。各項目の所要時間 `duration_ms` はミリ秒単位で、環境の準備と依存関係の確認も含みます。識別できないバージョンは `unknown` と表示されます。単発の測定値はマシンの負荷によって変わります。

ホスト名、ファイルパス、アカウント、生ログ、トレースバックはレポートに含まれません。集計値も共有前に確認してください。合成したテストデータでは、実際の作品の画質、プロジェクトのデータ、納品の承認状況は判断できません。このコマンドはカタログを変更しません。結果を公開するには、レビュー後に[映像制作ガイド](../production-guide/README.ja.md)に沿って別途テスト記録を作成します。

~~~sh
python3 -B -m unittest discover -s tests -p test_reproduction_report.py -v
~~~
