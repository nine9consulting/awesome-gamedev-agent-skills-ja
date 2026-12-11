<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# エンジン検出 — プロジェクトの完全な指紋

ルーター本文はエンジンごとの主要なシグナルを保持している。このファイルは **完全** フィンガープリントテーブル、区別ルール、および二次シグナルを保持している。検出は **排他的**：ターゲットプロジェクトに1つのエンジンを特定する。カタログスキルを持たないカスタム・プロプライエタリエンジンは、エンジンのカタログスキルがなくても認識可能であり、その場合、ルーターのカスタムエンジンフォールバックを使用する。

信頼度の高いシグナルをスキャンし、この優先順位で最初に一致するものに到達するまで停止する。

| # | エンジン | 主要シグナル（プロジェクトファイル） | 補助シグナル | スキルセットルート |
|:-:|--------|--------------------------------|-------------------|----------------|
| 1 | Godot | `project.godot` | `*.tscn`, `*.gd`, `*.gdshader`, `*.tres`, `export_presets.cfg` | `skills/godot/` |
| 2 | アンリアル | `*.uproject` | `Source/**/*.Build.cs`, `Config/Default*.ini`, `*.uasset`, `Content/` | `skills/unreal/` |
| 3 | Unity | `Assets/` **および** `ProjectSettings/ProjectVersion.txt` | `*.unity`, `*.prefab`, `*.asmdef`, `Packages/manifest.json` | `skills/unity/` |
| 4 | Ebitengine | `go.mod` が `github.com/hajimehoshi/ebiten/v2` を必要とする | `ebiten.RunGame`モジュールのGoインポート、`*.kage` | `skills/ebitengine/` |
| 5 | Bevy | `Cargo.toml` に `bevy` 依存 | `*.rs` と `App::new()` / `use bevy::prelude` | `skills/other-engines/bevy-ecs/` |
| 6 | Phaser | `package.json` が `phaser` に依存 | `import Phaser`, `new Phaser.Game` | `skills/web-engines/phaser-core`, `skills/web-engines/phaser-arcade-physics` |
| 7 | PixiJS | `package.json` が `pixi.js` に依存 | `import * as PIXI`, `new PIXI.Application` | `skills/web-engines/pixijs-rendering/` |
| 8 | three.js | `package.json` が `three` に依存 | `import * as THREE`, `*.gltf` / `*.glb` | `skills/web-engines/threejs-scene-setup`, `threejs-gltf-loading`, `threejs-materials-lighting` |
| 9 | Defold | `game.project` | `*.collection`, `*.go`, `*.script`, `*.gui_script`, `*.atlas`, `*.input_binding`, `/builtins/` パス | `skills/other-engines/defold-core/` |
| 10 | LÖVE | `conf.lua` または `main.lua` が `love.*` を呼び出す | `*.love` | `skills/other-engines/love2d-core/` |
| 11 | pygame | `*.py` に `import pygame` | `pygame.init()`, `pygame.display.set_mode` | `skills/other-engines/pygame-core/` |
| 12 | Roblox | `*.rbxl` / `*.rbxlx` または `*.project.json` (Rojo) | `*.luau`, `DataStoreService`, `game:GetService` | `skills/other-engines/roblox-*` (`roblox-luau` まず、その後にフォーカスされた Roblox スキル) |

## インストールされたバージョンを検出

エンジンの識別情報だけでは不十分。バージョンソースを読み込み、バージョンに依存するAPIを使用する前に必ず確認する：

| スタック | バージョンソース |
|-------|----------------|
| Godot | `project.godot` に記載された機能タグ、その後プロジェクトのドキュメント化されたツールチェーンまたは `godot --version` が存在する場合 |
| Unity | `ProjectSettings/ProjectVersion.txt` に含まれるパッケージバージョン、`Packages/manifest.json` / `packages-lock.json` でのバージョン情報 |
| アンリアル | `EngineAssociation` が `*.uproject` に含まれる、プロジェクトドキュメント、または選択されたインストール済みエンジン |
| Ebitengine | `go.mod` モジュールバージョン、`replace` ディレクティブおよび `go.work`; ローカル置き換えが有効な場合、置き換えチェックアウトを確認 |
| Phaser / PixiJS / three.js | `package.json` **解決されたロックファイル**、チュートリアルのバージョンではない |
| Bevy | `Cargo.toml` と解決された `Cargo.lock` エントリ |
| pygame-ce | `pyproject.toml`、要件/ロックファイル、その後にアクティブな環境 |
| Defold | `game.project`エンジンバージョンキーはありません:エディタを使用してください。  `bob.jar`バージョンはプロジェクトが(リリースまたはsha1にピン留めされた)で構築されています  CIまたはドキュメント; `java -jar bob.jar --version`)、および  `library.defold_min_version`現在 |
| LÖVE | 宣言された `conf.lua` バージョン、その後にインストールされたランタイム |
| Roblox | プラットフォームAPIは進行中；現在のCreator Hubドキュメントを確認し、不安定なAPIを検討 |

新しいプロジェクトの場合は、エンジンスキルに記載されたベースライン（カタログ全体のテーブルは `docs/VERSION-SUPPORT.md` に記載されている）を使用する。既存のプロジェクトの場合は、検出されたバージョンを維持する。ユーザーが明示的に移行を要求する場合を除く。

## 曖昧性の解消ルール（すべての曖昧性を処理する必要あり）

- **Godot C# と Unity と Bevy** — すべての項目には `.csproj` または `Cargo.toml` が含まれる可能性がある。`project.godot` が存在する場合、**Godot**（ルート `godot-csharp` で C# の処理）が発生する場合があり、`.csproj` が存在しても同様である。Unity には `Assets/` と `ProjectSettings/` の組み合わせが必要であり、単に `.cs` だけでは不十分である。Bevy には `bevy` の依存関係が必要であり、単に Rust のクレートだけでは不十分である。
- **Ebitengine と関係のない Go コード** — 一般的な `go.mod` はエンジン信号ではない。Ebitengine v2 の依存関係またはインポートを必要とするが、求められたパッケージがゲームであることを確認する。編集ツールや他のエンジンのプロジェクトがこの依存関係を使用しても、それが Ebitengine ゲームであるとは限らない。ブラウザ起動用のフレームワークは、Go ゲームのエンジンを JavaScript レンダラーに変えることはない。
- **Defold と LÖVE と純粋な Lua** — すべてが Lua である。プロジェクトルートにある `game.project` ファイルは **Defold** を意味し、`main.lua` モジュールが存在しても同様である。Defold コードは `.script`/`.gui_script` ファイルおよび `require` されたモジュールに存在し、`love.*` を呼び出さない。LÖVE には `conf.lua` または `main.lua` が呼び出されている必要があり、`love.*` が呼び出される必要がある。Lua ファイルまたは `.rockspec` に信号が存在しないものはエンジンプロジェクトではない：未知エンジンのフォールバックを使用する。Roblox Luau はその場所および Rojo ファイルによって検出され、`.lua` によって検出されない。
- **複数のウェブ依存関係** — `package.json` は `phaser` / `pixi.js` / `three` の複数をリストに含む可能性がある。議論中のファイルに実際にインポートされているライブラリを優先する；不明な場合は、タスクが対象とするレンダラーを確認した上でWeb エンジンスキルをロードする。
- **一つのリポジトリ／複数のエンジン** — 複数のエンジンフィンガープリントが存在する場合、リクエストが対象となるファイルまたはサブディレクトリに従ってルーティングを行う。それでも不明な場合は、1つのターゲット質問を投げて確認する。
- **エンジンファイルが一切ない** — 未知のエンジンへのフォールバック（ルーター本文 §7）へ進む。多くのディスクリン/ジャンル/ワークフロータスクはエンジンを一切必要としない。
- **カスタム／専用エンジン** — 指定されたエンジンのビルドファイル、ランタイムエントリポイント、ローカル SDK/docs およびサンプルを検査する。一般的な CMake プロジェクト、`.csproj`、Lua ファイル、またはバンドルされたレンダラーだけでは、カタログエンジンを確立しない。既存のエンジンを維持し、ビルドメタデータまたはローカルドキュメントからリビジョンを記録し、`custom-engines.md` を用いて API にバインディングを行う。

## テキスト形式のエンジン記載

プロジェクトファイルが存在しないが、リクエストにエンジン名が文章で記載されている場合（"in Unity"、"using Phaser"、"a Godot game"）は、そのエンジンを採用する。ファイル信号もエンジン名も存在しない場合、推測に基づいてエンジンスキルを読み込むことは決してしない。

## タスクファイルからの信頼性向上要因

いくつかの非プロジェクトファイルが *タスク*（エンジンではなく）に関する信頼性を高めている。

- `*.yarn` / `*.ink` → `dialogue-systems`（かつゲーム全体が一つの場合に `visual-novel`）
- `steam_appid.txt` / Steamworks SDK → `steam-publish`.
- `.itch.toml` / `butler` の使用方法 → `itch-publish`.
- `*.inputactions` → `unity-input-system`; `IA_`/`IMC_` のアセット → `unreal-enhanced-input`.
- `NavMesh.asset` / バケドナビメッシュ → `unity-navmesh`; `BT_`/`BB_` のアセット → `unreal-behavior-trees`.
