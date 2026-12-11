<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# バージョンサポート

最後に確認した **2026-11-30**：以下の各行は、各スキルのバージョンノートがそのリリースを指摘していることから、公式リリースページにリンクされているものと比較された。これらは **新プロジェクト** の作成ベースであり、強制的なアップグレードターゲットではない。既存プロジェクトは、マニフェスト、ロックファイル、またはエンジンメタデータで宣言されたバージョンを維持し、ユーザーが明示的に移行を要求する場合を除き、それ以外は変更しない。

| スタック | 新プロジェクトのベースライン | 最後に確認されたバージョン | 検出／ソース |
|-------|----------------------|---------------|--------------------|
| Godot | 4.7 (4.7.2 stable) | 2026-11-30 | `project.godot`；[4.7.2-stable リリース](https://github.com/godotengine/godot/releases/tag/4.7.2-stable)、[公式アーカイブ](https://godotengine.org/download/archive/) および [安定したドキュメント](https://docs.godotengine.org/en/stable/) |
| Godot .NET | Godot 4.7 + .NET 8 にターゲット（Androidのエクスポートターゲット .NET 9）；.NET 10 LTS SDK をインストールし、.NET 8 および 9 は 2026-11-10 以降サポート終了であるため、Godot 4.8（RC）は .NET 10 を要する | 2026-11-30 | `.csproj`; [Godot C# ベーシック](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html) および [.NET サポートポリシー](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core) |
| Unity | Unity 6.3 LTS / 6-000.3（6000.3.29f1、2026-11-19 にリリース） | 2026-11-30 | `ProjectSettings/ProjectVersion.txt`; [6000.3.29f1 リリースノート](https://unity.com/releases/editor/whats-new/6000.3.29f1) および [Unity 6サポート](https://unity.com/releases/unity-6/support) |
| Unreal Engine | 5.8 (5.8.4 ホットフィックス)。5.9 は2026-11-09以降プレビュー中であり、ベースラインではない | 2026-11-30 | `*.uproject`；[5.8.4 ホットフィックス](https://forums.unrealengine.com/t/5-8-4-hotfix-released/2842775)、[UE 5.8 リリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8) および [5.9 プレビュー](https://forums.unrealengine.com/t/preview-2-unreal-engine-5-9-preview/2852840) |
| Ebitengine | v2.10.6 / Go 1.25+ | 2026-11-30 | `go.mod`, `go.work` および `replace` ディレクティブ；[v2.10.6 リリース](https://github.com/hajimehoshi/ebiten/releases/tag/v2.10.6), [ツールチェーン要件](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/go.mod) および [API リファレンス](https://pkg.go.dev/github.com/hajimehoshi/ebiten/v2@v2.10.6) |
| Phaser | 4.2 (4.2.1) | 2026-11-30 | `package.json` + ロックファイル；[v4.2.1 リリース](https://github.com/phaserjs/phaser/releases/tag/v4.2.1) および [3→4 ミグレーション](https://phaser.io/news/2026/04/migrating-from-phaser-3-to-phaser-4-what-you-need-to-know) |
| PixiJS | 8.23 (8.23.0) | 2026-11-30 | `package.json` + ロックファイル；[v8.23.0 リリース](https://github.com/pixijs/pixijs/releases/tag/v8.23.0) |
| three.js | r187 (npm 0.187.0) リリース | 2026-11-30 | `package.json` + ロックファイル；[r187 リリース](https://github.com/mrdoob/three.js/releases/tag/r187) |
| Bevy | 0.20 (0.20.1) / Rust 1.97.1+ | 2026-11-30 | `Cargo.toml` + `Cargo.lock`；[v0.20.1 リリース](https://github.com/bevyengine/bevy/releases/tag/v0.20.1)、[ツールチェーン要件](https://github.com/bevyengine/bevy/blob/v0.20.1/Cargo.toml)、[Bevy 0.20](https://bevy.org/news/bevy-0-20/) および [ミグレーションガイド](https://bevy.org/learn/migration-guides/0-19-to-0-20/) |
| pygame-ce | 2.5.8 | 2026-11-30 | Pythonの依存関係/ロックファイル；[2.5.8 リリース](https://github.com/pygame-community/pygame-ce/releases/tag/2.5.8) |
| LÖVE | 11.5 (12.0 まだリリースされていない) | 2026-11-30 | `conf.lua` / `main.lua`；[11.5 リリース](https://github.com/love2d/love/releases/tag/11.5) および [バージョン履歴](https://love2d.org/wiki/Version_History) |
| Defold | 1.14.1(ボブ1.14.1を搭載し、1.14.1ヘッドレスエンジンを搭載して動作している例) | 2026-11-30 | `game.project`バージョンキーはありません:エディタ/ `bob.jar`プロジェクトが構築されたバージョンは、 `library.defold_min_version`; [stable release info](https://d.defold.com/stable/info.json),  [1.14.1 release](https://github.com/defold/defold/releases/tag/1.14.1)そして [Bob manual](https://defold.com/manuals/bob/) |
| Roblox | ローリングプラットフォームAPI；2026-11-03日にクリエイターハブでスキルを確認。Luau 0.748 | 2026-11-30 | Rojo プロジェクト / ファイルを配置; [Creator Hub](https://create.roblox.com/docs) および [Luau 0.748](https://github.com/luau-lang/luau/releases/tag/0.748) |

### Roblox ツール

| Tool | バージョン | 出典 |
|------|---------|--------|
| Rojo | 7.7.1 | [release](https://github.com/rojo-rbx/rojo/releases/tag/v7.7.1) |
| selene | 0.32.0 | [release](https://github.com/Kampfkarren/selene/releases/tag/0.32.0) |
| luau-lsp | 1.70.1 | [release](https://github.com/JohnnyMorganz/luau-lsp/releases/tag/1.70.1) |
| Lune | 0.11.1 | [release](https://github.com/lune-org/lune/releases/tag/v0.11.1) |

## バージョンに敏感な作業に関するルール

1. APIを提案する前に、プロジェクトのバージョンを確認してください。
2. インストール済みのバージョンとそのパッケージロックファイルを維持してください。
3. 異なるエンジンマジャーバージョンまたはBevyマイナーバージョンのスニペットを組み合わせてはいけない。
4. プロジェクトが上記のベースラインより新しい場合、その旨を明記し、その間のエンジンのリリースノートを読んだ上で、スキルのAPI詳細を信頼する。
5. 移行が求められた場合、すべての公式移行ガイドを読み、移行を関連ない他の機能開発から分離してください。
6. プロジェクトに合致するエンジン／コンパイラ／ブラウザのビルドを実行し、実際の出力結果を確認してください。

## メンテナンスサイクル

この表を確認し、少なくとも四半期ごとにすべてのスキルを検索し、カバーされているスタックが安定版またはLTSリリースを出した際には検索を行う。ベースラインの更新にはコードレビュー、ルーティング／カタログの更新、主要ソースリンク、バリデーター／テストの追加が必要であり、バージョン番号だけの変更は許されない。
