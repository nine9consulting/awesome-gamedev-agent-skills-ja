<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox Studio ワークフロー

既存の場所内で協働するが、空白テキストリポジトリのように扱うことはない。このスキルが変更の作成と検証を支配し、ドメインスキルがコードが何を実行するかを支配する。

## 作業手順

1. **事実の源を確立する。** 各サブツリー（`*.project.json` マッピング、`PackageLink` オブジェクト）が、Studio、Rojo ファイル、スクリプト同期、パッケージ、または生成されたビルドが所有しているかを決定する。編集は所有者にのみ行う；Rojo マッピングされたスクリプトに対してStudioで編集した内容は、次の同期で上書きされる。
2. **構造提案前のインベントリ。** 特徴の現在の所有者（`rg` を Rojo ツリー上で、または `script_grep` および `search_game_tree` を Studio MCP 上で）を、スクリプト、モジュール、リモート、タグ、属性を検索する。一度実行し、既存の警告を記録し、新たに発生した警告を自分のものとする。
3. **互換性の小さい編集を計画する。** 変更するインスタンスおよび実行場所を名前をつける。既存のリモート、コンポーネント、クリーンアップユーティリティ、タグ、フォルダ、設定パターンを再利用する。解決できなかった所有権に関する質問を明確に述べる。
4. **現実的で意味のあるオブジェクトを作成する** 作成した UI、フォルダ、アタッチメント、制約、リモート、および設定は、エクスプローラーで依然として確認可能。スクリプトは動作を追加し、本質的に動的で繰り返し可能であるが、実行時構築によってすべての機能を隠すことはない。
5. **実行と再現を尊重する**サーバーコンテナ内の権限論理、永続クライアントロジック `StarterPlayerScripts`1文字あたりの論理 `StarterCharacterScripts`,  UIテンプレート `StarterGui`共有モジュールおよびリモート `ReplicatedStorage`サーバー専用コンテナ内のシークレットおよびサーバーアセット。 それぞれを確認してください `Script`'s `RunContext`.
6. **実際に生じるリスクをテストする** 驗証の段階の最も低い段階に該当するもの。
7. **実験を清潔に保つ** 一時的なパーツ、テストリモート、コマンドバーのフィクスチャ、デバッグ UI、プリント、無効化された重複スクリプト、プレースホルダー資産、診断タグまたは属性を削除する。セッションを終了し、編集モードの階層がクリーンであることを確認する（`search_game_tree` または エクスプローラー）。
8. **証拠を正確に報告する** インスタンスおよびファイルの変更、モードおよびクライアント数、ケースの実行、観察された出力、失敗と修正、実行されなかったもの。各主張を実行済み、静的チェック済み、実行前準備済み、未検証とラベル付けする。"正しいように見える" および 静的検証は、スタジオで"テスト"されたものではない。

## スタディオ MCP が接続されているとき

`list_roblox_studios` および `execute_luau` などのツールが利用可能であれば、ユーザーがクリックする必要なく、同じランダムなステップをそれらのツールを通じて駆動する。場所を `list_roblox_studios` で選択し、インベントリを確認し、`multi_edit` で編集し、`start_stop_play` および `execute_luau` で実行し、`get_console_output` および `screen_capture` からサーバーおよびクライアントからの証拠を収集する。リアルタイムデバッグ、ユニットテスト、デバイスキャプチャ、プロファイリングの際に、スタディオの組み込みスキル（`rbx-debug`、`rbx-unit-test`、`rbx-device-simulator-lua`、`rbx-perf-profiling`）を`skill`ツールを通じて呼び出す。`references/studio-mcp.md` を参照してツールマップ、制限、および安全規則を確認する。

ツールが存在しない場合、手動のスタディオおよびRojoのパスが完全なデフォルトとなる。ここにはMCPが必要ない。ユーザーが接続したい場合、Robloxの公式`roblox-get-started`スキルがインストールおよび接続を処理する。

## 実行位置マップ

| 位置 | 典型的な役割 | キー制約 |
|---|---|---|
| `ServerScriptService` | authoritative Scripts and modules | not replicated to clients |
| `ServerStorage` | server-only assets and data | clients cannot access it |
| `ReplicatedStorage` | shared modules, assets, remotes | クライアントに見えるものではなく、秘密なし |
| `StarterPlayerScripts` | client systems across respawns | `PlayerScripts` にクローンされた |
| `StarterCharacterScripts` | per-character client behavior | recreated each character |
| `StarterGui` | UI テンプレートを記述した | `PlayerGui` にクローンされ、ライフサイクルは `ResetOnSpawn` に従う |
| `Workspace` | 世界と生きたキャラクターが再現された | ストリーミングと所有権の変更がクライアントに見える内容を変える |

## 追加する前に再利用

RemoteEvent を作成する前に、目的に応じて検索し、両方のエンドポイントを読み込む。"マネージャー" モジュールを追加する前に、現在の機能の所有者を確認する。フォルダやタグを追加する前に、既存の命名および検索パターンを確認する。入力が2回実行され、保存が2回行われ、UI クローンが2つ作成され、ゲームプレイが2回適用されるようなシステムを複製する場合がある。

属性はインスタンスに小さなタイプのデザイナーが編集可能な値を保持する；`CollectionService` タグは階層全体のインスタンスのセットを検索する；フォルダは所有権とナビゲーションを表現する。システム境界で属性を検証する：

```lua
local CollectionService = game:GetService("CollectionService")

local function setupDoor(instance: Instance)
    if not instance:IsA("Model") then return end
    local accessLevel = instance:GetAttribute("AccessLevel")
    if type(accessLevel) ~= "number" then
        warn(`Door {instance:GetFullName()} needs numeric AccessLevel`)
        return
    end
    attachDoorBehavior(instance, accessLevel)
end

for _, door in CollectionService:GetTagged("Door") do setupDoor(door) end
CollectionService:GetInstanceAddedSignal("Door"):Connect(setupDoor)
```

所有するシステムも、タグが付いたインスタンスが削除された際にその動作を破棄する

## 検証の段階

1. **静的:** プロジェクト JSON およびモデルのビルド (`rojo build default.project.json -o check.rbxlx`) が完了し、リンクが解決され、selene および luau-lsp が使用されている場所で通過する。
2. **1回のセッション:** 正しい実行コンテキストと階層構造を確保し、新しい出力エラーまたは警告が発生しない。正常なパスとクリーンアップが実行される。
3. **ライフサイクル:** リスポーン、リセット、再参加、ストリーミング、またはキャラクターの置き換えが適切に実行される。
4. **サーバーおよびクライアント:** リモートのための少なくとも2つのクライアント、複製、所有権、プレイヤー間の相互作用、参加・離脱、およびターゲット状態の処理が行われる。
5. **デバイスおよび入力:** 代表的なデバイスプロファイル、方向性、タッチ、コントローラーの処理が行われる。
6. **ストレスおよび障害:** マルチフォームな入力、スパム、空または満たされたコンテンツ、急激な遷移、同時に実行されたアクション、接続の切断が検証される。

変更をカバーする最小のラングを使用し、低いラングを高いラングとして報告しない。ラング4〜5は通常、ユーザーに確認を求める：指定されたモードを実行し、サーバーおよびクライアントの出力情報を貼り付ける、または`StudioTestService` をプラグインからスクリプトで実行する。

## 注意事項

| 症状 | 可能性のある原因 | 対策 |
|---|---|---|
| スタジオ編集が同期後に消えてしまう | 生成されたものまたはRojoにマッピングされたサブツリーが編集された | ソースファイルを変更して再同期 |
| 機能が2回実行される | スクリプト、リモート、またはコントローラーのダブルコピー | 最初に確認し、既存の所有者下に統合する |
| クライアントがモジュールまたはオブジェクトにアクセスできない | 誤ったストレージ場所 | 共有コンテンツを意図的に移動する；セクレットをサーバー専用で保持する |
| 作成されたスクリーンがエクスプローラーで読み取り不能 | 一つのLocalScriptによって作成されたすべてのもの | 名前付きインスタンスシェル加え小規模な動作モジュール |
| テストはソロモードでのみ通過 | リプレイクションまたはライフサイクルは未テスト | サーバーとクライアントおよび関連するシミュレーター |
| "clean"出力はクライアントエラーを隠す | サーバーの出力のみを読む | 各クライアントとサーバーをそれぞれ読む |
| 配布された場所にはDebugFolderまたはプリントがある | クリーンアップがスキップされる | クリーンアップリストを保持し、セッション後に階層を確認 |
| `list_roblox_studios` が空である | スタジオが閉じられ、場所が開いていない、またはMCP設定がオフになっている | ユーザーに場所を開き、サーバーを有効にするよう求めること |
| MCPの編集が誤った場所に反映された | 複数のスタジオウィンドウが開く | `studio_id` を `list_roblox_studios` から渡す |
| 属性またはタグの動作が静的になぜか失敗 | スキーマまたはクラスが検証されない | セットアップ時に検証を行い、インスタンスパス全体を警告する |

## リソース

- Studio の検証報告、テストモードの選択、一時的なハーネスの構築、または自動化のギャップを記述する際には、`references/studio-verification.md` を読みましょう
- Studio で MCP ツールが利用可能になる場合や、それらを使用する計画がある場合に、`references/studio-mcp.md` を読みましょう

## 関連 Skills

- `roblox-luau`：サービス、インスタンス、イベント、および実行モデル
- `roblox-ui`, `roblox-networking`, `roblox-characters`, `roblox-physics`, `roblox-datastores`：この検証および確認プロセスを使用する機能開発の仕事

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Studio の MCP ツール名および組み込みの `rbx-` スキルはリリースごとに変更され、古いリストは `references/studio-mcp.md` に記載されています
- サーバーおよびクライアント、および `StudioTestService:ExecuteMultiplayerTestAsync()` はそれぞれ最大8クライアントをサポートします
- デバイスシミュレーターのツールバーおよびネットワークシミュレーターは2026-10-016（テスト→デバイスシミュレーター；ツールバーはビューの上部に配置）でスタディオベータから削除された。一部のクリエイターハブページはまだ古いベータバナーを表示している。
- 現在のリリースは Rojo 7.7.1 です
- エージェント向けの Roblox ドキュメント：Creator Hub の `.md` を任意の URL に追加し、インデックスは `https://create.roblox.com/docs/llms.txt` です

出典：`https://create.roblox.com/docs/studio/testing-modes`、`https://create.roblox.com/docs/studio/mcp`、`https://create.roblox.com/docs/assistant/skills`、`https://create.roblox.com/docs/reference/engine/classes/StudioTestService`、`https://create.roblox.com/docs/reference/engine/classes/TestService`、`https://devforum.roblox.com/t/full-release-new-device-simulator-toolbar-and-network-simulator/4861695`、`https://devforum.roblox.com/t/test-graphics-and-memory-on-lower-end-devices-with-the-performance-simulator/4979313`、`https://github.com/Roblox/roblox-studio-agent-plugin`。
