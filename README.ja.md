# Agent Video Toolkit · 映像制作ツール集

[English](README.md) · [简体中文](README.zh-CN.md) · 日本語

**Agent Video Toolkit** は、映像制作者と AI エージェントのための公開資料集です。制作の進め方はそのままに、必要なツール、モデル、素材、手法、検証レポートを選べます。

[ツール一覧](https://leechen298.github.io/agent-video-toolkit/#/browse?lang=ja) · [エージェント向け利用ガイド](guides/agents.ja.md)

既存のプロジェクトか新しいフォルダーを Codex で開きます。[ホーム](https://leechen298.github.io/agent-video-toolkit/?lang=ja)で「Codex 用にコピー」を押し、そのフォルダーのチャットに貼り付けて送信します。まずは撮りたい場面を Codex に伝えましょう。

ホームの 15 秒の無音アニメで、やりとりの例を見られます。赤い小さな車が雪山を越える場面を頼み、最初のカットを見てから、夕暮れにして車を少し遅くするように伝えます。一時停止や場面の移動もできます。再生中に動画の生成は行いません。

ホームの「雪山の車」で 4 秒の 3D 動画を、「屋根と紙飛行機」で 5 秒の 2D アニメを見られます。再生を押すと、それぞれのオリジナル曲が流れます。どちらの画面でも Codex 用の依頼文を確認してコピーできます。紙飛行機のアニメと音楽は、オフラインで再生できる単一ファイル `paper-plane.html` に収めています。

<details>
<summary>音声付きの 4 秒の 3D 作例を再現する</summary>

ホームの「雪山の車」または[ツール一覧 → 制作レシピ](https://leechen298.github.io/agent-video-toolkit/#/browse?kind=recipe&lang=ja)の「車の3D作例」を開きます。プレーヤーから MP4 をダウンロードできます。Blender スクリプトへのリンクはオンライン版だけに表示されます。

<a href="https://leechen298.github.io/agent-video-toolkit/#/browse?kind=recipe&lang=ja"><img src="web/examples/highland.jpg" alt="次は雪山へ。雪山のふもとを走る赤いキャンピングカー。" width="520"></a>

1. **見る。** ブラウザーで「音声付きで再生」を押します。英語の声、走行音、音楽が流れ、字幕はページの言語に合わせて変わります。
2. **作例を再現する。** 「Codex 用の依頼文をコピー」を押します。ツール集の外に新しい空のフォルダーを作り、Codex で開いて貼り付け、送信します。
3. **確かめる。** `MyDrive/highland.mp4` を再生します。`MyDrive/highland.blend` が編集用です。「山頂が見えるように少しカメラを引いて」と頼んでみましょう。

再生にはブラウザーだけで十分です。制作時は Codex が Blender と FFmpeg を確認し、インストールの前に許可を求めます。映像は新しく描画し、音声には作例の音を使います。

オフラインでは、Codex がまず現在のフォルダーを確認します。ファイルが足りない場合は、手元のツール集の場所を尋ね、`docs/examples/` から不足分だけをコピーします。ネットワーク接続も上書きも行いません。

</details>

<details>
<summary>空のテンプレートで自分の物語を作る</summary>

## 最初のアニメを作る

[新しいパソコンでここから始める](templates/video-project/START-HERE.ja.md) · [プロジェクトの使い方](templates/video-project/README.ja.md)

まず完成例を見たい場合は、ツールキット全体を展開して `docs/index.html` を開き、日本語に切り替えます。「ツール一覧 → 制作レシピ → Codex でアニメを作る → 紙飛行機の作例を見る（5 秒）」から「再生」を押します。オフラインでも再生でき、空のプロジェクト ZIP には作例が含まれません。

[ChatGPT デスクトップアプリ](https://learn.chatgpt.com/docs/app)を開き、ログインして **Codex** を選びます。すでに使っていれば次のどちらかへ進みます。端末操作は不要です。

- **空のプロジェクト ZIP**　[video-project.zip を入手](docs/downloads/video-project.zip)します。GitHub のファイル画面では[右上のダウンロードアイコン](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-files-from-github#downloading-a-single-file)を使います。展開後、`AGENTS.md`、`Make/`、`Studio/` が並ぶフォルダーをツールキット外に移し、「**屋根と紙飛行機**」に改名します。`START-HERE.html` をダブルクリックするとオフラインで案内を読めます。Codex で「**屋根と紙飛行機**」を直接開きます。ここが作品のプロジェクトです。
- **ツールキット一式**　リポジトリのトップで [Code → Download ZIP](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives) を選び、すべて展開して `docs/index.html` をダブルクリックします。日本語に切り替え、「ツール一覧 → 制作レシピ」から「[Codex でアニメを作る](docs/index.html#start/ja/ready) → Codex を使っている → ツールキット一式がある」を選びます。ツールキットの外に「**自分のアニメ**」を作って Codex で開きます。練習では作品名に「屋根と紙飛行機」と入力できます。作品名も物語の案も任意です。「依頼文をコピー」を押し、そのフォルダーの Codex チャットに貼って送ります。サイトは文章を作るだけです。Codex がプロジェクトを作るには Python 3.11 以上が必要です。返信後は Codex で新しい「**自分のアニメ → 屋根と紙飛行機**」を開き直します。

**作品フォルダーで** Codex の新規チャットに次の文を貼り付けます。空のプロジェクトでこの練習をするのに Python や Blender は不要です。

> ツールキットの外にある自分の空のプロジェクトか確認し、AGENTS.md と最初のカットの計画を読んでください。オレンジの紙飛行機が屋根をかすめ、降下してまた上昇する 5 秒の試写を作ってください。再生とリプレイができる単独のオフラインページを Make/S01/EP001/Sequences/SQ010/Shots/SH0010/Processing/v001/Previews/first-look.html に保存します。空の試写フォルダーだけに書き込み、.gitkeep があれば残し、作品があれば止めてください。ダウンロード、インストール、上書きはせず、再生を確認してリンクをください。

ブラウザーで開いて 2 回再生し、何秒目のどこを変えたいか伝えます。翌日は同じプロジェクトを開いて進捗の確認と前回の試写を頼みます。本番を見てカットごとに承認し、1 話分の出力を `Make/S01/EP001/Delivery/` に保存してもらいます。

### 空のプロジェクトの中身

最初は 1 話、1 シーケンス、1 カットです。短編はその 1 話で完結できます。物語に合わせてカットや話を追加します。

```text
AGENTS.md                    Codex への指示
Design/                      物語と美術の方針
Materials/                   共有素材の原本
Studio/                      作品、素材、ツールの登録
Make/
└── S01/                     シーズン 1
    └── EP001/               第 1 話
        ├── Editing/         編集、音声、字幕、色調整
        ├── Delivery/        1 話分の完成映像
        └── Sequences/SQ010/ シーケンス
            └── Shots/SH0010/         最初のカット
                ├── Processing/v001/  作業版、Build/ の手順と試写
                └── Finished/         確定まで空のまま
```

確定版ごとに採用手順、設定、固定した入力、確認記録を保管します。別途バックアップし、[復元テスト](templates/video-project/FORMAT.ja.md)を終えてから整理を許可するか決めます。完成映像が再生できても `Processing/` を空にしないでください。

<a href="benchmarks/glb-imports.json"><img src="benchmarks/images/tevy-hatchback.png" width="28%" alt="赤いハッチバックの読み込みテスト"></a>
<a href="benchmarks/glb-imports.json"><img src="benchmarks/images/tevy-street-lamp.png" width="28%" alt="形状とテクスチャの圧縮を解除した街路灯"></a>
<a href="benchmarks/screening.json"><img src="benchmarks/images/ph-wooden-crate-01.png" width="28%" alt="木箱のマテリアルと複数チャンネルの確認"></a>

*手元の環境で読み込みを試したときの縮小画像です。[車と街路灯](catalog/tevy.json)、[木箱](catalog/objects.json) の各項目から配布元をたどれます。*

</details>

<details>
<summary>ツールの検索、検証、開発への参加</summary>

オフラインサイトと Python のコマンドラインでは、英語、簡体字中国語、日本語の同じデータを参照できます。エージェントはコマンドラインで検索するか、出力した JSON を直接読めます。

**カットごとに作業を再開しやすくします。** いつもの構成を使っても、[ファイル整理のヒント](templates/video-project/README.ja.md)を参考にしても構いません。素材の場所、最新の試写、編集で使った版をエージェントに記録してもらいましょう。

## ブラウザーですぐに見る

リポジトリをダウンロードし、[docs](docs/) フォルダーを丸ごと残して **`docs/index.html`** を開きます。JavaScript が有効なブラウザーで、サーバー、ログイン、CDN、追加のインストールなしで閲覧できます。初期表示は英語です。言語メニューで日本語か簡体字中国語を選べます。リンクに言語指定があればそちらが優先されます。GitHub のリポジトリ内で HTML ファイルを開くとソースが表示されます。

[ホーム](docs/index.html#/home?lang=ja)で依頼文をコピーできます。テンプレートや紙飛行機の作例は「ツール一覧 → 制作レシピ → Codex でアニメを作る」にあります。ツールの詳細で使い方を、制作ガイドの各章で 2 ショットの練習を開けます。ホームとツール一覧のフッターには「開発者向け資料」があります。

「ツール一覧」で **KTX2** を検索し、関連テストのある素材に絞って **街路灯** を開きます。[最初のテスト](benchmarks/compatibility.json)では形式上のエラーは 0 件でしたが、圧縮拡張が二つ未検査で、Blender への直接の読み込みに失敗しました。[圧縮を解除したコピー](benchmarks/glb-imports.json)ではテクスチャが 3 枚読み込まれ、警告は 2 件残りました。夜景の照明は別に試す必要があります。

各項目の「比較に追加」で 2〜4 件を選び、画面下部のバーから比較表を開くと、費用、利用条件、検証結果を並べて確認できます。選択は 1 件ずつでも一括でも解除できます。ブラウザのローカルストレージが利用できる場合は選択内容が保存されます。ページ下部の JSON 出力には索引全体が含まれ、選択内容や検索履歴は含まれません。

## 制作プロジェクトから使う

Python 3.10 以降の標準ライブラリだけで検索できます。初期言語は英語です。日本語は `--lang ja`、簡体字中国語は `--lang zh` を指定します。次の例はリポジトリのルートで実行します。ほかの作業場所では `avt` をツール集の起動ファイルへのパスに置き換えます。参照には固定 ID を使い、素材の保存場所、作業用コピー、使用の承認は制作プロジェクト内で管理します。

質感がプラスチックのように見えたら、気になる箇所を Codex に伝えます。[質感の診断](docs/index.html#/item/material-lookdev?lang=ja)から始め、条件を一つずつ変えて同一フレームを比較します。

```sh
python3 avt show material-lookdev --lang ja
python3 avt related material-lookdev --kind recipe --json
python3 avt search KTX2 --kind catalog --tested --lang ja
python3 avt related tevy-street-lamp --kind benchmark --json
python3 avt show raw-street-lamp --lang ja
python3 avt search 街路灯 --lang ja
python3 avt search --tag manual-review
python3 avt search --kind catalog --exclude-manual --limit 5
python3 avt doctor
python3 avt check --json
python3 avt export
```

[コマンドラインのガイド](guides/cli.ja.md)には Python からの使用例があります。ほかの環境では[出力スキーマ](schemas/export.schema.json)を参照してください。検索だけでツールがインストールされたり起動されたりすることはありません。掲載されたコマンドは実行前に内容を確認してください。

## 制作の目的から探す

| 目的 | 入口 | 確認できること |
| --- | --- | --- |
| 一連の動作を設計し、確認する | [全 14 章の制作ガイド](production-guide/README.ja.md) | カードを手渡す 2 ショットで 144 フレームと 288,000 サンプルをそろえる |
| 短編やシリーズを作る | [プロジェクトの作成](guides/project-starter.ja.md) · [使い方](templates/video-project/README.ja.md) · [復元手順](templates/video-project/FORMAT.ja.md) | カットを追加し、素材を共有して別の場所で確定版を検証する |
| ツールや素材を探す | [カタログ](catalog/) · [18 の制作分類](schemas/categories.json) | 出所、版、利用条件、動作環境、最初の試し方 |
| 手法を再現する | [制作手順](recipes/) | 入力、固定する条件、最小限の比較 |
| 他の制作者に学ぶ | [作品分析](showcase/) | 作者の公開資料、手法、まだ再現していない点 |
| 根拠を比べる | [検証報告](benchmarks/) · [31 モデルの一次検査](benchmarks/gltf-sample.csv) | 検査範囲、失敗、未解決の警告 |
| 自分の環境で再検査する | [テスト報告の生成](guides/test-report.ja.md) | 実測結果、足りない依存関係、処理時間 |

スクリプトで空のプロジェクトを作りたい場合は、ツールキットのルートで Python 3.11 以降を使って次を実行し、作成先の README を開きます。

```sh
python3 -B templates/new_project.py ../MyFilm
```

## ツールを実行する

必要なツールの依存関係だけを用意してください。各ツールに呼び出し方、使用例、独立したテスト用入力があります。

| ツール | 使用例 | 必要な環境 |
| --- | --- | --- |
| [素材台帳](tools/asset-ledger/README.ja.md) | ファイルを削除せずに依存先と重複候補を探す | POSIX 環境の Python |
| [glTF 検査](tools/gltf-inspector/README.ja.md) | モデルを検査して圧縮解除版の GLB を別に作る | Python、Node.js、固定された npm 依存パッケージ |
| [同一フレームの比較](tools/frame-compare/README.ja.md) | 2 組の PNG で修正対象と保護範囲の変化を検査 | Python、FFmpeg |
| [等速の映像比較](tools/motion-compare/README.ja.md) | 2 版を上下に並べ、圧縮前後の輝度と暖色の明部を比較 | Python、FFmpeg、FFprobe |
| [指摘の追跡と修正索引](tools/cut-trace/README.ja.md) | 素材フレームとルックを特定し、症状から確認方法を選ぶ | Python |
| [モデルのテスト撮影](tools/model-audition/README.ja.md) | 3 距離で元の材質、グレー、側光を比較し、必要なら周回も撮影 | Blender、Cycles |
| [遮蔽と接触の検査](tools/contact-check/README.ja.md) | CSV で深度、可視 ID、接触面の間隔を照合 | Python |
| [画面上の軌跡と反転](tools/motion-trace/README.ja.md) | 基準点に対する動き、反転、見かけの大きさの変化を調べる | Python |
| [雲の連続性](tools/cloud-continuity/README.ja.md) | 同じ領域の輝度の急変と緩やかな変化を比較する | Python |
| [試写の再利用と追加レンダー](tools/pilot-plan/README.ja.md) | 試写リールにまたがる不足区間、連続区間、音声サンプル境界を求める | Python |
| [差し替え範囲外のパケット](tools/packet-guard/README.ja.md) | 保護区間の映像パケットと AAC 音声全体を照合する | Python、FFprobe |
| [EXR 検査](tools/exr-check/README.ja.md) | レイヤー、チャンネル、画素値を確認する | Python、OpenEXR、NumPy |
| [多言語パッケージ化](tools/media-packager/README.ja.md) | 1 本の映像を複数言語で共用する | Python、FFmpeg、FFprobe |
| [映像の品質検査](tools/video-qc/README.ja.md) | 映像パケット、時刻、デコード結果を比較する | Python、FFmpeg、FFprobe |
| [映像レビュー](tools/video-review/README.ja.md) | 手元の映像をショットごとに確認し、メモを書き出す | JavaScript が有効なブラウザー |
| [レンダーキュー](tools/render-queue/) | 複数のプロジェクトで同時実行数を制限する | 対応する POSIX 環境の Python |
| [テスト報告](guides/test-report.ja.md) | 合成サンプルを実行し、失敗と未実施を区別する | Python、追加テスト用の依存関係 |

```sh
python3 -B examples/production/check_cut.py examples/production/cut.json
python3 -B examples/asset-ledger/demo.py
python3 -B examples/media/demo.py
python3 -B scripts/test_report.py --json
```

## 更新と共有

[6 種類の資料](guides/architecture.ja.md)で項目ごとに一つの記録を管理します。英語を原文とし、[言語の規約](guides/languages.ja.md)に従って簡体字中国語と日本語を同時に見直してください。[参加と検証の手順](CONTRIBUTING.ja.md)も確認してください。独立した [web/](web/) は React、TypeScript、Ant Design を使用します。[ビルド](web/README.ja.md)すると相対パスだけで動く静的サイトが `docs/` に出力されます。公開用ファイルをリポジトリに反映した後、管理者が [GitHub Pages の設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)で `main` の `/docs` を選べます。ローカルビルドでは公開されません。

調査、公式デモ、第三者の事例、ローカルでの検証、制作上の承認を区別します。失敗もテストの一つです。採用する前に判定とその限界を読んでください。`manual-review` の項目は自動選定や自動取得の対象から外してください。制作側とライブラリ側の分担は[アダプターの接続](guides/adapters.ja.md)を参照してください。

独自の成果物には [Apache 2.0 ライセンス](LICENSE)を適用します。第三者の素材や[同梱ソフトウェア](docs/licenses.txt)にはそれぞれの利用条件があります。用途ごとに権利を確認してください。大きなメディア、モデルの重み、キャッシュ、専有コード、非公開の制作記録はリポジトリの外で管理します。

</details>

[制作ガイド](production-guide/README.ja.md) · [コマンドライン](guides/cli.ja.md) · [ウェブ開発](web/README.ja.md) · [参加方法](CONTRIBUTING.ja.md)
