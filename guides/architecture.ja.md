# ライブラリと公開の仕様 · v1

[English](architecture.md) · [简体中文](architecture.zh-CN.md) · 日本語 · [CLI](cli.ja.md) · [言語レビュー](languages.ja.md) · [ウェブサイト](../web/README.ja.md)

制作者、AI エージェント、オフラインサイトは、同じ ID で同じ公開レコードを参照します。ライブラリが読み込むのは自身のデータだけです。プロジェクトのファイル、別名、選定結果、実行権限は利用側のワークスペースで管理します。

## 1. データの読み込み順

次の表の順に 6 つのコレクションを読み込みます。各ディレクトリの直下にある `*.json` をファイル名順に読み、UTF-8 で記述された各配列の要素順を保持します。存在しないディレクトリは省略します。サブディレクトリにあるソースコードやテスト用データは索引に含めません。

| 読み込み元 | `kind` | 用途 |
| --- | --- | --- |
| `catalog/*.json` | `catalog` | 外部のソフトウェア、モデル、素材、サービス |
| `tools/*.json` | `tool` | 単独で使えるツールとアダプター |
| `recipes/*.json` | `recipe` | 再現可能な制作手法とワークフロー |
| `benchmarks/*.json` | `benchmark` | テスト報告、結果、制約 |
| `showcase/*.json` | `showcase` | 公開作品と技術解説 |
| `production-guide/*.json` | `guide` | 制作計画とリソース管理 |

1 件のレコードを複数の制作工程に分類できます。[分類一覧](../schemas/categories.json)の各要素は `id` と 3 言語の `title` の組で、並び順は次のとおりです。

    pre-production generative-ai 3d-modeling asset-libraries materials environments
    characters animation simulation vfx 2d-animation cinematography rendering
    compositing audio post-production quality-control pipeline

## 2. レコードの形式

[レコード](../schemas/record.schema.json)、[コレクション](../schemas/collection.schema.json)、[エクスポート](../schemas/export.schema.json)のスキーマを参照してください。次の例はコレクションの配列に含まれる 1 件を簡略化したものです。`ffprobe` はすでに登録されています。全項目は `python3 -B avt show ffprobe --json` で確認できます。

```json
{
  "id": "ffprobe",
  "kind": "catalog",
  "type": "software",
  "title": {"en": "FFprobe", "zh": "FFprobe", "ja": "FFprobe"},
  "summary": {
    "en": "Inspect a container and its media streams.",
    "zh": "检查容器及其中的媒体流。",
    "ja": "コンテナと各メディアストリームを確認する。"
  },
  "categories": ["quality-control"],
  "tags": ["FFmpeg", "音轨"],
  "evidence": "research",
  "links": [{"label": "FFprobe manual", "url": "https://ffmpeg.org/ffprobe.html"}],
  "related": [],
  "sections": [
    {
      "heading": {"en": "Usage", "zh": "用法", "ja": "使い方"},
      "body": {
        "en": "Check the time base of each stream first.",
        "zh": "先检查各条流的时基。",
        "ja": "まず各ストリームのタイムベースを確認する。"
      },
      "code": "ffprobe -v error -show_streams -of json input.mp4"
    }
  ],
  "license": "LGPL / GPL by build",
  "cost": "free",
  "platforms": ["macOS", "Linux", "Windows"]
}
```

すべてのレコードに `id`、`kind`、`type`、`title`、`summary`、`categories`、`tags`、`evidence`、`links`、`related`、`sections` が必要です。JSON オブジェクト内のキーの重複や、未定義のフィールドは認めません。

- `id` は全コレクションを通じて一意です。`kind` はディレクトリに対応し、`type` はさらに細かい分類を表します。`id` と `type` には ASCII の英小文字と数字を使い、単語の間をハイフン 1 つでつなぎます。
- `title`、`summary`、各節の `heading` と `body` は `en`、`zh`、`ja` の順に記入します。英語を原文とし、どの言語も空欄にできません。節は 1 つ以上必要です。改行を保持し、HTML を含まないプレーンテキストで書きます。任意で各節に `code`、レコードに `command` を追加できます。いずれも確認用の例として原文を保持し、ライブラリの内容を自動実行しないでください。
- `categories`、`tags`、`related`、`platforms` はそれぞれ重複のない文字列の配列です。最初の 2 項目は少なくとも 1 つの値が必要です。`categories` には制作工程の ID を使います。`related` では登録済みの別のレコードを ID で参照します。後述の必須条件を除き、空の配列も使えます。
- `links` の各要素にはプレーンテキストの `label` と公開 HTTPS リンクの `url` を指定します。認証情報や署名パラメーターを含めないでください。`catalog` の項目と、根拠が `official` または `community` のレコードには 1 件以上の出典が必要です。それ以外ではリンクの配列を空にできます。
- `catalog` では `license`（不明な場合は `Check source`）、`cost`（`free`、`paid`、`mixed`、`unknown`）、`platforms`（空の配列も可）も必須です。他の種類では任意です。再配布の可否は別途確認してください。

## 3. 根拠とファイル

`evidence` は調査資料 `research`、公式資料 `official`、コミュニティの事例 `community`、ローカルでの実測 `local`、実制作での使用 `production` を区別します。`verdict`（`pass`、`conditional`、`fail`、`inconclusive`）を記録できるのは `benchmark` だけです。`local` または `production` の場合、`benchmark` に有効な `date`（`YYYY-MM-DD`）、判定、関連 ID を 1 件以上記録します。第三者が判断できるよう、手順、結果、制約を明記します。失敗例も残してください。採用を決める前に、各テストの判定と適用範囲を確認してください。

- 任意の `entry` はリポジトリ内の既存ファイルを指します。コレクションと参照先のファイルはそれぞれ 4 MiB までです。任意の `thumbnail` には `benchmarks/images/` にある公開許諾済みの PNG または WebP を指定します。上限は 512 KiB です。拡張子を除くファイル名には ASCII の英小文字、数字、ハイフンを使います。リポジトリのルートからの相対パスを `/` で区切り、隠しファイルや隠しディレクトリ、上位への移動、シンボリックリンクを含めないでください。非公開資料、モデルの重み、インストーラー、キャッシュはライブラリの外に置きます。
- `date` と文字列の `version` は必須条件に該当しない限り任意です。`download` を指定する場合、レコードのバージョンを固定し、公開 HTTPS リンクの `url`、正の整数の `bytes`、16 進数 64 桁の `sha256` の 3 項目だけを含めます。`manual-review` タグが付いたレコードには `download` を指定できません。テスト済みでも自動選定から除外してください。

## 4. 読み出しと検証

リポジトリのルートで次のコマンドを実行します。

```sh
python3 -B avt check --json
python3 -B avt search FFmpeg --kind catalog --tested --exclude-manual --json
python3 -B avt show ffprobe --json
python3 -B avt related ffprobe --json
python3 -B avt export
python3 -B scripts/check_languages.py --json
```

- `check` はローカルのデータ、参照、パスを検証し、機密情報によく見られる文字列と画像ヘッダーを調べます。外部リソースの有効性、ライセンスの許諾範囲、テストの質、翻訳の正確さは判定できません。言語の検査では別途、言語キーの順序を検証し、前回レビューした内容と比較します。
- `search --tested` は判定を問わず、`local` または `production` の報告が参照する項目を選びます。`--evidence` はレコード自身の根拠で絞り込みます。`--exclude-manual` は `manual-review` タグ付きのレコードを省きます。`show` は `backlinks` を追加します。`related` は参照元と参照先をまとめ、重複を除きます。
- `export` は数値 1 の `version` と配列 `categories`、`items` を持つ 1 つのオブジェクトを一定の順序で標準出力に書き出します。ビルド時刻、絶対パス、クライアントの状態は含みません。検索索引と逆参照はこの出力か元のレコードから生成し、データの二重管理を避けてください。

## 5. オフラインサイトと公開前の確認

[React と Ant Design のフロントエンド](../web/README.ja.md)は `web/` にあります。言語レビューが済んだら、このディレクトリで `npm run build` を実行して `docs/` を生成します。ビルド時にレビューの状況を確認してからサイトを生成します。`npm run check:site` は生成予定の各ファイルとローカルのビルド結果をバイト単位で比較します。編集用の技術文書は `guides/` に置きます。

静的サイトには `.nojekyll`、相対パスで参照するリソース、ライセンス表記、参照中のサムネイル、エクスポートデータを格納した通常のスクリプトが含まれます。`docs/index.html` はネットワークに接続せずに開けます。GitHub Pages でも同じディレクトリをプロジェクトのサブパスで配信できます。`#/item/ffprobe?lang=ja` などの直リンクとフッターの JSON エクスポートを確認してください。

ホーム（`?lang=ja` または `#/home?lang=ja`）と従来のリンク `#start/ja` は同じ画面を開きます。15 秒の無音アニメはブラウザー内で描画され、Codex 用の依頼文もこの画面でコピーできます。ホームの 2 つの作例は同じ形式のダイアログで再生でき、それぞれの Codex 用の依頼文を確認してコピーできます。「雪山の車」と「ツール一覧 → 制作レシピ → 車の3D作例」（`#/browse?kind=recipe&lang=ja`）は、英語の声、走行音、音楽を含む 4 秒の 3D 動画、MP4 のダウンロード機能、作例を再現する依頼文を共有します。「屋根と紙飛行機」は単独ページでも再生できます。5 秒の 2D アニメと音楽は単一のオフラインファイル `paper-plane.html` に収めています。どちらの作例も再生を押すと音が出ます。プロジェクト作成ガイドの各手順への既存リンクも引き続き使えます。

ビルド時に確認済みの Markdown からオフラインで読める文書を 24 本組み込みます。「ツール一覧 → 制作レシピ → Codex でアニメを作る」（`#start/ja/ready`）の 4 ステップのガイドに 4 本、ツールの使い方に 11 本、制作ガイドに 2 ショットの練習が 1 本あり、ホームとツール一覧のフッターの「開発者向け資料」から 8 本を読めます。既存のリンクを維持するため、`docs/manuals/{en,zh,ja}.html#<id>` に対応する静的ページも生成します。各言語のページには共通の記事 ID と翻訳の確認記録のダイジェストを使います。

サイトに同梱する唯一のツールは `id` が `video-review`、`kind` が `tool`、`entry` が `tools/video-review/index.html` で、512 KiB 以下であることが条件です。他のソースファイルはビルドに含めません。公開前に 3 言語の画面、幅の狭い画面、単独で使えるサンプル、既存の利用側との連携を確認します。インストール、アップロード、リポジトリ操作、デプロイにはそれぞれ個別の許可が必要です。
