<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox Luau スクリプティング

Luau を書くことで、正しい場所で実行され、自身の後処理を実行し、プレイヤーがPlayを押す前まで静的チェックを通過させる。リモートイベントはここに基本的なメカニズムとして表示されるが、契約設計および検証は`roblox-networking`に属する

## 作業手順

1. **プロジェクトの設定をまず読みましょう。** Rojo `*.project.json`, `selene.toml`, `.luaurc`, Wally または pesde が発生し、その場所の `Workspace.SignalBehavior` と `LuauTypeCheckMode` が関与する。既存のモジュールレイアウトと命名規則に従い、新たに設計しない。
2. **コードが実行される場所を決める** （下記の表）。任意の `Script` に対して `RunContext` を確認する前に、サーバー側コードであると仮定しない。
3. **`game:GetService("Name")` を使ってサービスを取得** をファイルのトップに配置し、`game` によるインデックス化を行わない。
4. **インスタンスを意図的に作成する。** プロパティを設定した後で `Parent` を最後に実行するようにし、インスタンスが最終状態で1回だけ複製され、プロパティ変更ハンドラが各プロパティごとに発火しないようにする。
5. **すべての接続を自ら管理する。** `:Connect` が返す値を保存し、その値を生成したオブジェクトまたはスクリーンで切断する。一時的なハンドラには `:Once` を使用する。
6. **ModuleScripts を通じてコードを共有** はコンテキスト（サーバーおよび各クライアントごとに別々）ごとに1回実行され、`require` はキャッシュされた結果を返すため、モジュールレベルの状態はコンテキストごとに保持され、サーバーとクライアント間で共有されない。
7. **報告する前に確認する。** プロジェクトの静的ツール（下記）を実行する。スタジオ MCP サーバーが接続されている場合、`start_stop_play` を実行し、対応するデータモデルに対して `execute_luau` を実行して変更を試み、その後 `get_console_output` を読み取り、新たなエラーまたは警告があれば報告する。接続がない場合、ユーザーに「Play」を押してもらい、サーバーとクライアントのそれぞれのビューからの出力（Output）を貼り付けるように指示する。

### エージェントが実行できるかを静的チェックする。

```bash
selene .                                      # root selene.toml needs std = "roblox"
rojo sourcemap default.project.json --output sourcemap.json
luau-lsp analyze --sourcemap=sourcemap.json src   # add Roblox type definitions; see --help
```

プロジェクトがすでに使用しているツールだけを実行する。スタディスクリプトシンクプロジェクトはソースマップを持たない場合がある。

## コードが実行される場所

| コンテナ | 実行する | 使い用 |
|---|---|---|
| `ServerScriptService` | サーバー`Script` | authoritative logic; never replicated |
| `ServerStorage` | 実行されない; サーバー専用のストレージ | クライアントが見られないアセットとデータ |
| `ReplicatedStorage` | `Script` と `RunContext = Client` はクライアントで実行される | リモート、共有モジュールおよびアセット |
| `StarterPlayerScripts` | `LocalScript` は1プレイヤーあたり1回実行 | persistent client systems |
| `StarterCharacterScripts` | `LocalScript` は1キャラクターあたり1回実行 | per-character client logic |
| `StarterGui` | `LocalScript` が UI に存在し、`PlayerGui` に複製される | UI の行動 |

`Workspace` に存在する（プレイヤーのキャラクター外）または `ServerScriptService` にある `LocalScript` は実行されない。`Script` が `RunContext = Client` を含む `Starter*` コンテナ内にある場合、2回実行される（オリジナルと複製）ので、`ReplicatedStorage` にそのようなものを保持する必要がある

## パターン

### サーバースクリプト:プレイヤーあたりのセットアップで、初期の参加者も対象とする

```lua
-- ServerScriptService/Leaderboard.server.luau
local Players = game:GetService("Players")

local function onPlayerAdded(player: Player)
    local stats = Instance.new("Folder")
    stats.Name = "leaderstats"          -- this exact name shows on the default leaderboard
    local coins = Instance.new("IntValue")
    coins.Name = "Coins"
    coins.Parent = stats
    stats.Parent = player               -- parent last
end

Players.PlayerAdded:Connect(onPlayerAdded)
for _, player in Players:GetPlayers() do  -- players who joined before this script connected
    task.spawn(onPlayerAdded, player)
end
```

### そのオブジェクトが所有する接続

```lua
local touchedOnce: {[Humanoid]: boolean} = {}
local connection = part.Touched:Connect(function(hit: BasePart)
    local humanoid = hit.Parent and hit.Parent:FindFirstChildOfClass("Humanoid")
    if not humanoid or touchedOnce[humanoid] then return end
    touchedOnce[humanoid] = true
    humanoid:TakeDamage(10)
    task.delay(1, function() touchedOnce[humanoid] = nil end)
end)
part.Destroying:Once(function() connection:Disconnect() end)
```

1つの共有 `debounce` ボールのフラグは、1人のプレイヤーが触れると他のすべてのプレイヤーをブロックする；そのフラグはデボンスされたものとしてキーで管理する

### Basic remote mechanics

```lua
-- LocalScript: request only. The client can send anything.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local buyItem = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("BuyItem")
buyButton.Activated:Connect(function() buyItem:FireServer("sword") end)
```

```lua
-- Script: the server looks up the price and decides.
local PRICES = { sword = 100, shield = 75 }
buyItem.OnServerEvent:Connect(function(player: Player, itemId: unknown)
    if type(itemId) ~= "string" then return end
    local price = PRICES[itemId]
    local leaderstats = player:FindFirstChild("leaderstats")
    local coins = leaderstats and leaderstats:FindFirstChild("Coins")
    if not price or not coins or not coins:IsA("IntValue") or coins.Value < price then return end
    coins.Value -= price
    grantItem(player, itemId)
end)
```

レート制限、インスタンス引数、ハンドラ内に含まれるyield、およびマルチクライアントテスト：`roblox-networking`

### フレームループと共有モジュール

```lua
local RunService = game:GetService("RunService")
RunService.Heartbeat:Connect(function(dt: number)   -- after physics, every frame
    spinner.CFrame *= CFrame.Angles(0, math.rad(90) * dt, 0)
end)
```

```lua
-- ReplicatedStorage/Shared/GameConfig (ModuleScript)
local GameConfig = table.freeze({
    MaxHealth = 100,
    WeaponDamage = table.freeze({ sword = 25, bow = 15 }),
})
return GameConfig
```

共有設定をfreezeすると、誤った書き込みが即座のエラーに変わるため、文脈ごとの静的ずれがsilentに変化するのを防ぐ

## 注意事項

- **遅延イベントの順序が変わる**いつ  `Workspace.SignalBehavior`です  `Deferred`(サーバー権限および将来の計画されたデフォルトによって強制される)、ハンドラーは次の再開地点で実行され、解雇された呼び出しの内部ではない。 物件を設定し、その資産を期待するコード  `Changed`次の行の破損時に実行されたハンドラーの場合、すでに破棄されたインスタンスがハンドラーに表示されることがあります。 ハンドラー内の状態を読み取り、確認してください  `instance.Parent`使用する前に。
- **クライアントに参加直後に `nil` が実行される** リプリケーションとストリーミングは、オブジェクトを時間軸にわたって配信する。クライアントでは`WaitForChild`（オプションコンテンツにはタイムアウトを設定）を使用し、サーバー側では作成したオブジェクトは即座に存在する。
- **古いグローバル変数**`wait()`,  `spawn()`そして  `delay()`制限付きレガシースケジューリングです。使用 `task.wait`, `task.spawn`, `task.defer`, `task.delay`.
- **`type`と`typeof`の比較。** `type(v)`はRobloxのタイプを区別できません（インスタンスとCFrameはどちらも`"userdata"`を報告）。`typeof(v)`を使用して`"Instance"`、`"CFrame"`などにアクセスしてください。
- **廃止された `Async` メソッド** 複数のエンジンメソッドに`...Async`の代替が導入されている（例：`Player:LoadCharacterAsync()`、`Humanoid:ApplyDescriptionAsync()`）。新しいコードで古い名前を使用する前に、APIページを確認する。
- **`BindableEvent` はセキュリティ境界ではありません。** は1台のマシン（サーバー間またはクライアント間）内でのみ動作し、リモートを置き換えることはない。
- **型警告はソルバーに依存する** をソルバーと比較し、実際に使用されている場所（`Workspace.UseNewLuauTypeSolver`、`Workspace.LuauTypeCheckMode`、または `--!strict` / `--!nonstrict` コメント）に合わせてモードを設定する。古い動作とは比較しない。

## リソース

- `references/client-server.md` を読み、再現タイミングの詳細、`WaitForChild` の動作、Bindables、属性および CollectionService タグ、または Studio のテストモードについて知りたい場合に使用してください。

## 関連 Skills

- `roblox-networking`：リモート契約、検証、レート制限、再現、サーバーアウトリーチ。
- `roblox-datastores`：サーバー専用の永続化。
- `roblox-studio-workflow`：既存の場所の編集、Studio MCP、およびテスト証拠。
- `save-systems`、`input-systems`、`game-ai`：Luau に実装するエンジンネutralなパターン。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Luau の New Type Solver は 2025 年 11 月に nocheck および non-strict スクリプト向けに一般公開されました。strict モードの場所は `Workspace.UseNewLuauTypeSolver = Enabled` でオプインされ、`Workspace.LuauTypeCheckMode` がデフォルトモードを設定します。チェックは編集時のみ実行されます。
- `SignalBehavior.Default` は現在 `Immediate` のように動作しています；Roblox は将来 `Deferred` に変更されるとしています。
- `Player:LoadCharacter()` は `LoadCharacterAsync()` に置き換えられました。
- チェック済みのツールバージョン：Rojo 7.7.1、selene 0.32.0、luau-lsp 1.70.1、Luau 0.748。
- 再確認するには API: 追加  `.md`クリエイターハブへ URLまたは、まずは `https://create.roblox.com/docs/llms.txt`.

ソース: `https://create.roblox.com/docs/reference/engine/classes/Workspace`, `https://create.roblox.com/docs/reference/engine/enums/SignalBehavior`, `https://create.roblox.com/docs/scripting/events/deferred`, `https://create.roblox.com/docs/reference/engine/classes/Player`, `https://devforum.roblox.com/t/general-release-luau%E2%80%99s-new-type-solver/4084991`, GitHub による rojo-rbx/rojo, Kampfkarren/selene, JohnnyMorganz/luau-lsp, luau-lang/luau のリリース
