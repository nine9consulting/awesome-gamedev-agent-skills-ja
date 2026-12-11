# ゲーム開発 Agent Skills 日本語版

[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) の非公式日本語リファレンスです。12エンジンの全79 Skills、付属資料、ルーター、インストール手順と、CampanellaHuB 向けの独自ガイド7件を収録しています。

翻訳元は 2026-12-07 の上流 main [38c4a0267b7fc7e454a53186992ba30d209f04ac](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commit/38c4a0267b7fc7e454a53186992ba30d209f04ac) です。各翻訳ページの「原文」から対応する上流文書に移動できます。

[GitHub Pages で日本語版を開く](https://nine9consulting.github.io/awesome-gamedev-agent-skills-ja/)

## ローカルで閲覧

Python 3.12 で動作確認しています。サイトのビルドと閲覧に Python の追加パッケージ、Node.js、API キーは不要です。

~~~sh
git clone https://github.com/nine9consulting/awesome-gamedev-agent-skills-ja.git
cd awesome-gamedev-agent-skills-ja
python scripts/generate-site.py --clean
python -m http.server 8000 --bind 127.0.0.1 --directory _site
~~~

ブラウザーで [http://127.0.0.1:8000/](http://127.0.0.1:8000/) を開きます。環境に応じて **python3** または **py -3** を使用してください。停止は **Ctrl+C** です。検索と絞り込みが参照する JSON もローカルの HTTP サーバーが配信します。

### Agent Skills をインストールする場合

サイト内に表示されるコマンドは上流の Skills を取得します。日本語版は閲覧用の文書を提供します。エージェントに追加する場合は、上流が指定する Node.js 22.20 以降と **npx** を使います。

~~~sh
npx skills add gamedev-skills/awesome-gamedev-agent-skills
~~~

## 文書を更新する

| 場所 | 内容 |
|---|---|
| **upstream.json** | 翻訳元コミット、原文パス、コンテンツの SHA-256、コード例の照合用データ |
| **translations/** | 上流と同じパス構成の Markdown の日本語訳。Skills 本文、付属資料、導入文書 |
| **skill-catalog.tsv** | Skill ID・日本語の表示名・日本語の概要 |
| **guides/** | CampanellaHuB 向けの独自ガイド |
| **scripts/** | 上流の Python ジェネレーター、Markdown レンダラー、CSS・JavaScript を利用した日本語サイト |

1. 作業ツリーの隣に上流を取得し、対象コミットに切り替えます。

   ~~~sh
   git clone https://github.com/gamedev-skills/awesome-gamedev-agent-skills.git ../gamedev-upstream
   python scripts/upstream_inventory.py ../gamedev-upstream
   ~~~

2. 表示された追加・更新・削除を確認し、該当する **translations/** の Markdown を同期します。コードフェンス、コマンド、API 名、ファイル名、Skill ID を原文どおりに扱います。翻訳 Markdown には上流の YAML フロントマターを置きません。エンジン構成や対応バージョンが変わったら **scripts/generate-site.py** と **scripts/ja_catalog.py**、出典を記載している **README.md** と **NOTICE** も更新します。
3. 著作権表示・ライセンス・付属素材を確認したうえでマニフェストを更新し、ビルドと検証を実行します。

   ~~~sh
   python scripts/upstream_inventory.py ../gamedev-upstream --write
   python scripts/generate-site.py --clean
   python scripts/check-site.py
   ~~~

検証スクリプトはページのメタデータ、内部リンクとアンカー、上流の固定コミットに含まれるリンク先、翻訳ファイルの対応、コードフェンスとインラインコード、検索インデックスを確認します。上流の更新を自動取り込みする処理は最初の差分表示までです。訳文にはローカル機械翻訳を使用しており、技術用語と記述を原文と照らし合わせて校正できます。ジャンルの関連付けと CampanellaHuB ガイドは日本語版で追加しました。

## ライセンスと運用

上流の [Apache License 2.0](LICENSE) と著作権表示を [NOTICE](NOTICE) に同梱しています。原著者は Abhishek Barali と上流のコントリビューターです。上流の配布する背景画像と CSS・JavaScript を使用しています。同梱フォントのライセンスは **scripts/site/fonts/** を参照してください。エンジン・製品名は識別のために使用しています。

サイトは静的ファイルのみで動作します。公開サイトは `main` への Push 後に GitHub Actions がビルド・検証し、GitHub Pages にデプロイします。実行結果は [Deploy GitHub Pages](https://github.com/nine9consulting/awesome-gamedev-agent-skills-ja/actions/workflows/pages.yml) で確認できます。
