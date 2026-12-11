<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox クライアント/サーバーモデルによる Luau スクリプト

このドキュメントを読み、コードがサーバーとクライアントで挙動が異なる場合、クライアント上でオブジェクトが欠落している場合、またはBindables、Attributes、タグ、または適切なStudioテストモードが必要な場合に参照してください。リモート契約の設計と検証は`roblox-networking`スキルに含まれます。

## スプリット

サーバーは权威的な世界をシミュレートし、各クライアントは独自のビューをレンダリングし、入力情報を送信します。クライアントからサーバーへの再現は常にフィルタリングされ、クライアントはサーバーが所有する状態を直接変更することはできません。代わりに、リモート経由で要求する必要があります。`player`が`OnServerEvent`にエンジンが渡す引数は信頼できるものであり、それ以降のすべての引数は信頼できません。

サーバー専用コンテナ(`ServerScriptService`, `ServerStorage`)はクライアントに到達しません。`ReplicatedStorage`および`Workspace`はすべてのクライアントに再現され、そこに配置されたすべてのコンテンツが悪意ある攻撃者によって読み取れるため、モジュールソースコードも含みます。

## 再現タイミングとWaitForChild

クライアントが開始されたとき、DataModelが徐々にストリーミングされ、インスタンスストリーミングにより`Workspace`の一部が到着しない場合があります。クライアント側では：

```lua
local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("BuyItem")
local hud = player:WaitForChild("PlayerGui"):WaitForChild("HUD")
local optional = workspace:WaitForChild("Lobby", 5)  -- returns nil after 5 s instead of hanging
```

タイムアウトがない場合、`WaitForChild`は数秒後で無限ループの可能性を警告し、待機を続けます。サーバー側では、作成したインスタンスは即座に存在するため、直接インデックスアクセスは問題ありません。

## BindableEvent と BindableFunction

1台のマシン内（サーバースクリプト間、またはクライアント間）でメッセージを送信するために使用します。ネットワークを越えてはおらず、セキュリティ境界を持ちません。多くのプロジェクトでは小さなシグナルモジュールを使用しています；プロジェクトが既に採用しているものを従ってください。

## 接続とクリーンアップ

```lua
local conn = part.Touched:Connect(onTouch)
conn:Disconnect()                       -- when the owner goes away

part.Touched:Once(onFirstTouch)         -- disconnects itself after one fire

Players.PlayerRemoving:Connect(function(player)
    cleanupFor(player)                  -- clear every table keyed by this player
end)
```

`Destroy()`は破壊されたインスタンスの接続を切断しますが、まだ参照しているテーブルはそのインスタンスをメモリ上に保持します。プレイヤーキー付きおよびインスタンスキー付きテーブルを自らクリアしてください。

## 属性とCollectionServiceタグ

- **属性**はインスタンスに小型の型付き値を保存し、クライアントに再現します：`part:SetAttribute("Damage", 25)`、`part:GetAttribute("Damage")`、`part:GetAttributeChangedSignal("Damage"):Connect(...)`。読み取った型を検証してください。デザイナーはプロパティパネルで何でも入力できるため、型のチェックを怠らないでください。
- **タグ**はインスタンスをグループ化し、データ駆動型システムに適用します。既存のメンバーおよび将来のメンバーを処理します。

```lua
local CollectionService = game:GetService("CollectionService")
for _, door in CollectionService:GetTagged("Door") do setupDoor(door) end
CollectionService:GetInstanceAddedSignal("Door"):Connect(setupDoor)
CollectionService:GetInstanceRemovedSignal("Door"):Connect(teardownDoor)
```

ストリーミングにより、タグ付きインスタンスはプレイヤーの移動に伴ってクライアント上で削除され、再追加されるため、`setupDoor`は一度以上実行されるべきです。

## スタジオのテストモード

- **テスト／ここをテスト**: 1名のプレイヤー；実行中にクライアント/サーバー表示を切り替える．
- **実行**: プレイヤーなしのシミュレーション。
- **サーバーとクライアント**: サーバーと最大8つのクライアントウィンドウ；プレイヤー間のリモートや再現の相互作用を確認するための唯一の方法．各ウィンドウの出力欄を確認する．
- **スタジオMCPサーバー**: 接続時に、`start_stop_play` がシングルセッションを開始し、`execute_luau` が `Edit`、`Server` または `Client` データモデル内でコードを実行し、`get_console_output` が出力値を返す．

## 主要参照

- `https://create.roblox.com/docs/projects/client-server`
- `https://create.roblox.com/docs/scripting/events/bindable`
- `https://create.roblox.com/docs/studio/testing-modes`
- `https://create.roblox.com/docs/studio/mcp`
