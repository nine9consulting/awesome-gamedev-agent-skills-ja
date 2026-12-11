<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 互換性

このリポジトリにあるすべてのスキルは、[エージェントスキル](https://agentskills.io) オープンスタンダードのシンプルな `SKILL.md` フォルダです: YAML フロントマター (`name` + `description`) に続いて、Markdown プレインブックが含まれており、オプションの `references/`, `scripts/`, および `assets/` が存在する場合があります。このスタンダードは Anthropic によって作成され、オープンフォーマットとしてリリースされました。現在、多くのAIコードエージェントおよびIDEによって **本質的に** で読み込まれており、編集器に特化したルールファイルを維持する必要も、変換する必要もありません。同じファイルがどこでもインストールされます。

ステップバイステップのインストールコマンドについては、以下を参照してください [`INSTALLATION.md`](INSTALLATION.md).

## TL;DR

- **スキルは、単に`SKILL.md`を持つフォルダである。** エージェントは、最初に `name` および `description` をプリロードし、リクエストが一致したときにボディを読み込み、必要な場合にバンドルファイルをオンデマンドで読み込む（進行的開示）。
- **広くサポートされています** Claude Code, Claude, Cursor, Windsurf, Cline, OpenAI Codex, Gemini CLI, GitHub Copilot, Kiro, Antigravity, VS Code, Roo Code, Junie, Trae, Factory, Tabnine, OpenCode, Goose および [多くの他のもの](https://agentskills.io/clients) はこのスタンダードを直接読み込みます。Windsurf (Devin Desktop), Cline, Antigravity および Oh My Pi (omp) はそれぞれのドキュメントでネイティブサポートを記載していますが、そのクライアントショーケースには掲載されていません。
- **1つのインストーラがそれらの大部分をカバーします** `npx skills add gamedev-skills/awesome-gamedev-agent-skills` はインストール済みのエージェントを検出し、スキル（ルーターを含む）を適切な場所にインストールします。Claude.ai および Oh My Pi はそれぞれ独自のルートを使用しています (参照 [`INSTALLATION.md`](INSTALLATION.md)).
- **ここでのスキルは、ポータブルコアのみを使用しています**なので、すべてのエージェントに1本の木が適用され、ツールごとの変体は不要です。

## 1行でインストール

ザ  [`skills` CLI](https://www.npmjs.com/package/skills)エージェントスキルエコシステムのパッケージマネージャーです。 必要だ  Node.js22.20以降、エージェントを自動検出し、デフォルトで各スキルを1部ずつ保存します  `.agents/skills/`そして、それを互いにエージェントのスキルディレクトリに紐づけます( `--copy`独立コピーを執筆する:

```bash
# install the router + all 79 skills into whatever agent(s) you have
npx skills add gamedev-skills/awesome-gamedev-agent-skills

# preview without installing
npx skills add gamedev-skills/awesome-gamedev-agent-skills --list

# target a specific agent, and/or install globally for every project
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor -g
```

`skills` CLI は `skills/` にあるカタログと、このリポジトリの Claude プラグインマーケットプレイスマニフェスト (`.claude-plugin/marketplace.json`) からマスター [`router/`](../router) スキルを検索します。Claude Code ユーザーは代替的にネイティブプラグインコマンドを使用できます（参照 [`INSTALLATION.md`](INSTALLATION.md)）；Codex は標準 `.agents/skills/` レイアウトおよびユニバーサルインストーラーによってサポートされています。

## 各エージェントがスキルを検索する場所

スキルはプロジェクトごとにインストール（リポにコミットされる）またはグローバルにインストール（すべてのプロジェクトに適用）できる。ツールが進化するにつれてパスが変更される可能性があるため、`skills` CLI が最も信頼できるインストーラとなる。以下の表は、プロジェクト内の各エージェントの場所と、それぞれのエージェントがスキルをトリガーする仕組みを示している。各行はそのエージェントのスキルドキュメントへのリンクを提供している。

| エージェント | プロジェクトスキルディレクトリ | トリガー方法 | ドキュメント |
|-------|--------------------------|-----------------|------|
| **Claude Code** | `.claude/skills/` | 自動で説明から · `/skill-name` · `/skills` メニュー | [ドキュメント](https://code.claude.com/docs/en/skills) |
| **クレア** (claude.ai) | スキルを`.zip`としてアップロード | チャットで自動 | [ドキュメント](https://claude.com/docs/skills/how-to) |
| **カーソル** | `.agents/skills/`または`.cursor/skills/`（`.claude/skills/`、`.codex/skills/`も読み取る） | 自動で説明から · `/skill-name` | [ドキュメント](https://cursor.com/docs/skills) |
| **ウィンズルフ／デビンデスクトップ** (Devin Local agent) | `.devin/skills/` (推奨); また `.agents/skills/` および Legacy `.windsurf/skills/` | 自動で説明から · `/skill-name` | [ドキュメント](https://docs.devin.ai/desktop/devin-local/customizations) |
| **クライン** | `.cline/skills/` (また `.clinerules/skills/`, `.claude/skills/`) | 自動で説明から · `/skill-name` | [ドキュメント](https://docs.cline.bot/customization/skills) |
| **OpenAI Codex** | `.agents/skills/` | `$skill` · `/skills` · 明示的に指定なし | [ドキュメント](https://learn.chatgpt.com/docs/build-skills) |
| **Gemini CLI** | `.agents/skills/` または `.gemini/skills/` | 活性化 + 同意 · `/skills` | [ドキュメント](https://geminicli.com/docs/cli/skills/) |
| **GitHub Copilot** | `.github/skills/`, `.claude/skills/`, または `.agents/skills/` | 説明で自動 | [ドキュメント](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) |
| **アンティグラビティ** (Google) | `.agents/skills/` (グローバル `~/.gemini/config/skills/`) | 自動で説明から · `/skill-name` | [ドキュメント](https://antigravity.google/docs/skills) |
| **キロ** | `.kiro/skills/` (+ `~/.kiro/skills/`) | 自動で説明から · `/skill-name` | [ドキュメント](https://kiro.dev/docs/skills/) |
| **OpenCode** | `.opencode/skills/` (また `.agents/skills/`, `.claude/skills/`) | 説明で自動 | [ドキュメント](https://opencode.ai/docs/skills) |
| **オブマイピ** (omp) | `.omp/skills/` (プロジェクト; 上昇) · `~/.omp/agent/skills/` (グローバル) | 自動で説明から · `/skill:<name>` | [ドキュメント](https://github.com/can1357/oh-my-pi/blob/main/docs/skills.md) |
| **その他**(VSコード、ルーコード、ジュニー、トレイ、ファクトリー、タバニー、グースなど) | 各ツールを参照 | 変動 | [クライアント一覧](https://agentskills.io/clients) |

`.agents/skills/` は多くのツールが読み取る、アグリゲート間で共有されるコンベンションであり、そのため一つのコピーが複数のエージェントに同時に適用できる。`skills` CLI は各エージェントに独自の位置を自動的にマッピングする。注意すべき不一致は、`-a cline` に関して CLI が `.agents/skills/` に書き込み、Cline のスキルページにリストされていないパスであるため、Cline がスキルを表示しない場合、`.cline/skills/` にコピーするようにする。

> **キロの注記** におけるデフォルトの Kiro アジェンタは `.kiro/skills/` からスキルを自動読み込みする
> `~/.kiro/skills/` は追加設定なしで動作。**カスタム** アジェンタはその `resources` および e.g でオプトインを行う必要がある
> `"resources": ["skill://.kiro/skills/*/SKILL.md"]`.

> **クラインの注記** で発見されたスキルはデフォルトで有効；各スキルには独自のオン/オフスイッチがある
> Clineのスキルパネル内

> **予算のリスト**エージェントはスキルの説明をサイズ制限内で事前読み込みし、一部を切り捨てます。
> それ以降の説明。多くのスキルがインストールされている場合、ルーターおよびエンジンのバンドルもインストールする
> スキルのすべてではなく。Claude Code では予算はコンテキストウィンドウの 1% である；これを上げるためには
> `skillListingBudgetFraction`(例えば `0.02`) または `SLASH_COMMAND_TOOL_CHAR_BUDGET`
> ([ドキュメント](https://code.claude.com/docs/en/skills)). Codex リストでは、最大で 2% を使用します。
> コンテキストウィンドウ(ウィンドウが不明な場合は8,000文字)。過去の場合、  Codex短縮
> 説明とスキルの省略が可能です。 セット  `skills.max_context_tokens`で  `~/.codex/config.toml`へ
> change it (10,000トークンまでカapped) ([ドキュメント](https://learn.chatgpt.com/docs/build-skills)).

## 互換性の境界

基本的なスキル——`name`, `description`マークダウン本体、およびオプション `scripts/`, `references/`そして `assets/`—共有契約です。 クライアントは追加の動作を公開する場合がありますが、拡張キーやプラグインのメタデータは携帯性が想定されていません。 献身的なすべて  `SKILL.md`したがって、必要な2つのフロントマターフィールドのみを使用します。 エージェントのプレゼンテーションは、スキルのほかに生き続ける。例えば `agents/openai.yaml`および配布メタデータはリポジトリのルートに存在します。

## 献身的なこととは何か  `SKILL.md`(ポータブルコア)

- **フロントマター：** はちょうど `name`（1～64文字；小文字、数字、ハイフン；フォルダ名に等しい）かつ `description`（1024文字以内；*それが何をやるか* **および** *いつ使うか*を示す）です。
- **ボディ：**はオープンスタンダードのプレイブック（使用タイミング、ワークフロー、パターン、険悪な点、参照資料）を約500行で保持し、深さは`references/`に押し出されています。

バリデータはこのカタログ内の追加のフロントマターを拒否し、同梱されているチェックをチェックします  OpenAIメタデータは別途。 これにより、オープン仕様が他のリポジトリが選択できるオプションフィールドを定義していることを認識しつつ、ソースが曖昧な状態に保たれます。

## インストール後に確認する

1. インストールされたスキルを一覧表示する — `npx skills list`または  `/skills`内部でそれを暴露するエージェント。
2. ルーティングに該当するプロンプトを尋ねる — e.g。*自動タイルをインストールしたタイルマップを設定 Godot* — そしてルーターが対応するスキルをロードしていることを確認してください。

## なぜこの仕組みが移植可能なのか

標準化された2つの要素：**段階的な非表示**（メタデータ → ボディ → リソース）と、非常に小さな必須のフロントマター契約（`name` + `description`）がある。標準を実装するすべてのエージェントは、すべての適合スキルを読み込むことができるため、正しい `SKILL.md` は構造的に移植可能である — 上記の広範な採用が、「一度書く」を「どこでも動く」ということにつながっている。

---

*ソース（確認日：2026-11-3及）：エージェントスキル [仕様](https://agentskills.io/specification) および [クライアント一覧](https://agentskills.io/clients)；[`skills` CLI](https://www.npmjs.com/package/skills) およびその [サポートされているエージェント一覧](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)；上記の表にリンクされている各エージェントのスキルドキュメント。*
