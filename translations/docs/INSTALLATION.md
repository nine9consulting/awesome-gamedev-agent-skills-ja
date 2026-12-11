<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# インストール

使用するエージェントに上流の Skills を追加する手順です。エージェントごとの配置先、起動条件、任意フィールドの対応状況は [`COMPATIBILITY.md`](COMPATIBILITY.md) を参照してください。手早く追加するには [共通の `skills` CLI](#universal-installer-any-agent) を使います。

## 1つのルール

スキルはここに保存されています:

```
skills/<category>/<name>/SKILL.md
```

Skill の単位は `SKILL.md` を直接含む `<name>/` フォルダーです。名前は `name` フィールドと一致します。手動で追加する場合は `<name>/` を、付属の `references/`、`scripts/`、`assets/` ごとエージェントの Skills ディレクトリにコピーします。このリポジトリの Skill 名はすべて一意なので、同じ階層にまとめて配置できます。

**ルーターも追加してください。** [`router/`](../router) フォルダーも1つの Skill です。その `SKILL.md` が依頼に合う Skill を振り分けます。ほかの Skill と同じ場所に `cp -R router <agent-skills-dir>/router` でコピーしてください。下の一括インストール例では `skills/` 以下をすべてコピーします。Claude Code の手動導入に記載したルーターの追加行も実行してください。

> 以下の例では、1つのスキル (`godot-tilemap`) と POSIX シェルを使用しています。Windows PowerShell では、
> `cp -R src dest` を `Copy-Item -Recurse src dest` に、`mkdir -p` を `mkdir` に置き換えてください。

## 共通インストーラー（すべてのエージェント）

[`skills` CLI](https://www.npmjs.com/package/skills) は Agent Skills のパッケージマネージャーです。インストール済みのエージェントを検出し、それぞれにルーターと79件のカタログ Skills を追加します。リポジトリのクローンは不要です。Node.js 22.20 以降を使用してください。対話モードでは追加対象の Skills とエージェントを選べます。既定では各 Skill を `.agents/skills/` に置き、エージェントの配置先にシンボリックリンクを作ります。個別にコピーする場合は `--copy`、確認を省略する場合は `-y` を指定します。

```bash
# install into whatever agent(s) you have
npx skills add gamedev-skills/awesome-gamedev-agent-skills

# preview the skill list without installing anything
npx skills add gamedev-skills/awesome-gamedev-agent-skills --list

# target one agent · install globally for all projects · grab a subset
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor
npx skills add gamedev-skills/awesome-gamedev-agent-skills -g
npx skills add gamedev-skills/awesome-gamedev-agent-skills --skill godot-tilemap --skill platformer
```

同伴者: `npx skills list` (インストール済みのもの), `npx skills check` (アップデートを確認), `npx skills update` (最新版を取得), および `npx skills remove` (アンインストール). これは Cursor, Windsurf, Codex, Gemini CLI, GitHub Copilot, Kiro およびほとんどの他のエージェントにとって推奨される方法です。Cline の場合、スキルがその後に表示されることを確認してください: CLI は Cline がインストールしたスキルを `.agents/skills/` に記録しており、Cline 自身のドキュメントにはリストされていません (以下参照 [クライン](#cursor--windsurf--cline-native-skills)). 以下のセクションでは、CLI を使用せず、各エージェントの本家または手動ルートを説明しています。

## Claude Code (プラグイン — 推奨)

このリポジトリはClaude Codeプラグインマーケットプレイス（[`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json)を参照）であり、ファイルをクローンまたはコピーせずにインストールできます。マーケットプレイスを一度だけ追加してください：

```bash
claude plugin marketplace add gamedev-skills/awesome-gamedev-agent-skills
```

最も簡単な方法は、ルーターとすべての79スキルを1つのコマンドでインストールすることです:

```bash
claude plugin install gamedev@awesome-gamedev-agent-skills
```

または、実際に使用するものだけをインストール（各エンジンとカテゴリはそれぞれプラグインとして独立しています）:

```bash
claude plugin install router@awesome-gamedev-agent-skills        # always install this
claude plugin install godot@awesome-gamedev-agent-skills         # engine: godot | unity | unreal | ebitengine | web-engines | other-engines
claude plugin install disciplines@awesome-gamedev-agent-skills   # cross-engine concepts
claude plugin install genres@awesome-gamedev-agent-skills        # genre templates
claude plugin install workflows@awesome-gamedev-agent-skills     # jam / prototype / shipping
```

確認する  `/plugin`または  `/skills`内側 Claude Codeまたは  `claude plugin list`あなたの殻の中。 プラグインスキルはプラグインによって名前空間として記述されるため、あるタイプを直接呼び出します `/<plugin>:<skill>`たとえば  `/gamedev:router`または `/godot:godot-tilemap`; 記述による自動選択は通常通り機能します。

`--scope project` を `claude plugin marketplace add` および `claude plugin install` に追加し、プロジェクトの設定に記録してチームと共有してください。新しいリリースを取得するには、まず `claude plugin marketplace update awesome-gamedev-agent-skills` を実行し、その後 `claude plugin update gamedev@awesome-gamedev-agent-skills`（またはインストールしたプラグイン）を実行してください。

**多くのスキルがインストールされていますか？**Claude Code予算内でスキルの説明を一覧表示します  1%コンテキストウィンドウの場合、リストが長い場合にいくつかの説明がカットされます。 インストール  `router`エンジンの代わりに、エンジンのバンドルをプラスしてください `gamedev`予算を増額するか、  `skillListingBudgetFraction`設定(例: `0.02`) または  `SLASH_COMMAND_TOOL_CHAR_BUDGET`環境変数(文字数)。 参照 [Claude Code スキル](https://code.claude.com/docs/en/skills). 他のエージェントも同様の制限があるため、インストールが小さいほど、その際にも役立ちます。

## Claude Code（手動コピー）

ファイルのコピーを好み、プラグインシステムを使用しないでください:

```bash
# project-local
mkdir -p .claude/skills
cp -R skills/godot/godot-tilemap .claude/skills/

# …or every skill (names are globally unique, so flattening is safe)
find skills -name SKILL.md -type f -exec dirname {} \; | while read -r d; do
  cp -R "$d" .claude/skills/
done
cp -R router .claude/skills/router   # the dispatcher — install it too
```

すべてのプロジェクトにおいて、`~/.claude/skills/` にコピーしてください。Claude Code はその `description` からスキルを自動的にトリガーします。`/skills` はインタラクティブなメニューを開きます。

## キロ

```bash
mkdir -p .kiro/skills          # or ~/.kiro/skills for global
cp -R skills/godot/godot-tilemap .kiro/skills/
```

デフォルトのアジェンタは両方の場所からスキルを自動読み込みする。**カスタム** アジェンタはその `resources` でオプトインを行う必要がある

```json
{ "name": "my-agent",
  "resources": ["skill://.kiro/skills/*/SKILL.md", "skill://~/.kiro/skills/*/SKILL.md"] }
```

説明に一致して自動的にトリガーするか、あるいは `/skill-name` で明示的にトリガーできます。

## オブライ・ピ（omp）

omp はスキルをネイティブに発見します — コンバージョンは不要です。各スキルの `<name>/` フォルダ（上記のフラット形式）をネイティブプロジェクトまたはユーザーディレクトリにコピーしてください：

```bash
# project-local (committed; omp walks up to find .omp/skills/)
mkdir -p .omp/skills
cp -R skills/godot/godot-tilemap .omp/skills/
cp -R router .omp/skills/router   # the dispatcher — install it too

# …or every skill (names are globally unique, so flattening is safe)
find skills -name SKILL.md -type f -exec dirname {} \; | while read -r d; do
  cp -R "$d" .omp/skills/
done
```

すべてのプロジェクトにおいて、`~/.omp/agent/skills/` にコピーしてください。omp は共有 `.agents/skills/` パスも読み取りますので、その場所に1つのコピーを置くことで omp および Codex、Gemini CLI、Copilot すべてに共有できます。

スキルは説明に一致して自動的にトリガーされ、あるいは `skills.enableSkillCommands` がオンのときに `/skill:<name>` で明示的にトリガーできます。

## Gemini CLI と Codex CLI (共有場所)

どちらも `.agents/skills/` を読み込むため、1つのコピーで両方をサービス：

```bash
mkdir -p .agents/skills        # repo-local; or ~/.agents/skills for user-global
cp -R skills/godot/godot-tilemap .agents/skills/
```

Gemini CLI および Codex は、ユニバーサル CLI によってターゲットとなる可能性があり、クローンは不要：

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a gemini-cli   # or: -a codex
```

- **Gemini CLI:**を`/skills`で管理および検証し、承認のためのインタラクティブプロンプトを表示します。
- **Codex CLI:**を`/skills`でリスト表示する、または`$godot-tilemap`をメンションする。説明による暗黙的なアクティブ化も可能です。

## クレード・エージェント SDK (Python)

スキルは `.claude/skills/` (プロジェクト) または `~/.claude/skills/` (ユーザー) の下にあるファイルシステムアーティファクト。デフォルトの `query()` オプションは両方のソースを読み込み、自分で `setting_sources` を設定した場合は、`"user"` および `"project"` を含める必要がある。そうでなければスキルが見つからない：

```python
from claude_agent_sdk import ClaudeAgentOptions

options = ClaudeAgentOptions(
    cwd="/path/to/project",                 # contains .claude/skills/
    setting_sources=["user", "project"],    # only needed when overriding the default sources
    skills="all",                           # or ["godot-tilemap", ...]; adds the Skill tool for you
    allowed_tools=["Read", "Write", "Bash"],
)
```

## Claude.ai

スキルはクラウドのコードサンドボックス内で実行され、無料、プロ、マックス、ユーティラ、チーム、エンタープライズプランで利用可能 ([クラウドでスキルを使用](https://support.claude.com/en/articles/12512180-use-skills-in-claude); パッケージング: [クレイドのスキルドキュメント](https://claude.com/docs/skills/how-to)).

1. 設定 → 能力 → **コードの実行とファイルの作成** をオンにする（新しい設定レイアウトでは **ファイルの作成と編集** と呼ばれる）。チームおよびエンタープライズプランでは、オーナーが組織設定 → プラグイン＆スキル → **ポリシー** でこれを制御し、**コードの実行とファイルの作成** および **スキル** がオン（チームではデフォルトでオン）である必要がある。
2. スキルフォルダを親ディレクトリからZIPに圧縮し、フォルダ名が正確に `name` と一致し、`SKILL.md` がその中に含まれるようにする：`zip -r godot-tilemap.zip godot-tilemap/`.
3. カスタム設定 → スキル → ZIP をアップロードし、スキルを有効にする。

完全なスキルフォルダをアップロードしてください。これにより、バンドルされた参照、スクリプト、アセットが常に利用可能になります。

## カーソル／ウィンズサーフ／クライン（ネイティブスキル）

これらのエディタは `SKILL.md` をネイティブに読み込む — ルールファイルの変換は不要。最も簡単なインストールはユニバーサル CLI (`npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor`; `devin` を入れ替えると `.devin/skills/`（デビン・デスクトップが好む）または `cline` が選択可能）。ファイルを手動で配置する場合：

```bash
# Cursor — project; use ~/.cursor/skills for global. Cursor also reads .agents/skills and .claude/skills
mkdir -p .cursor/skills && cp -R skills/godot/godot-tilemap .cursor/skills/

# Windsurf / Devin Desktop — .devin/skills is preferred; .agents/skills and the legacy
# .windsurf/skills are also read. Global: ~/.config/devin/skills/ or ~/.codeium/windsurf/skills/
mkdir -p .devin/skills && cp -R skills/godot/godot-tilemap .devin/skills/

# Cline — also reads .clinerules/skills/ and .claude/skills/ ; global: ~/.cline/skills/
mkdir -p .cline/skills && cp -R skills/godot/godot-tilemap .cline/skills/
```

`router`を同じディレクトリにコピーすることで、エージェントがリクエストをルートできるようになります。Cursor、ClineおよびDevin Desktopも`/skill-name`を指定してスキルを強制的に使用できます。各エージェントのパスは[`COMPATIBILITY.md`](COMPATIBILITY.md)に記載されています。

## GitHub Copilot

Copilot は `.github/skills/`, `.claude/skills/`, または `.agents/skills/` からプロジェクトスキルを、`~/.copilot/skills/` または `~/.agents/skills/` から個人スキルを読み取ります ([ドキュメント](https://docs.github.com/en/copilot/concepts/customizations/agent-skills)). 上記の方法でスキルをそのディレクトリにコピーするか、GitHub CLI 2.90.0 以降を使用し、その `gh skill` コマンドは公開プレビュー中です:

```bash
gh skill install gamedev-skills/awesome-gamedev-agent-skills --all           # every skill + router
gh skill install gamedev-skills/awesome-gamedev-agent-skills godot-tilemap   # one skill
```

`gh skill`インストールされた各データにソーストラッキングメタデータを書き込み  `SKILL.md`だから  `gh skill update`新しいバージョンを見つけることができます。  `--agent`そして  `--scope project|user`ファイルの行先を選択してください。

## インストール後に確認する

あなたのエージェントを開き、スキルがリストされていることを確認（e.g. `/skills` が Claude Code に、キロ、Codex、またはジェイミン）。その後、スキルが活性化されるべき質問を投げること（`godot-tilemap` に対して、「Godot にタイルマップをセットアップし、オートタイルを有効にする」など）— そしてスキルが実際に活性化されていることを確認する。
