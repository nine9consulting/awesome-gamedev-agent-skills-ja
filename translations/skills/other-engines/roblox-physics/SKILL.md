<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox 物理

シミュレーション、キャラクター制御、ヒット検出、視覚のみの運動は異なる仕事。まずメカニズムを選び、その後に API を決定する。ヒットが成立するかどうかはサーバーの検証決定であり、これは `roblox-networking` が所有するものである。このスキルは使用するクエリを提供する。

## メカニズムの決定

| 目的 | メカニズム |
|---|---|
| 持続的な物理相互作用 | アンチッチャスアセンブリ加算現代の制約または力 |
| 一時的な物理変化 | `ApplyImpulse` / `ApplyAngularImpulse` |
| 運動学プラットフォームまたは経路 | スクリプトによるピボットまたはCFrameと明示的な乗客ポリシー |
| キャラクターの移動 | ヒューマノイドまたはキャラクターコントローラーライブラリ (`roblox-characters`) |
| ヒットテスト | サーバーのレイキャスト、シェイプキャスト、またはフィルタ付きオーバーラップ |
| コスメティックなトレールまたはリコイル | ローカルな視覚運動；ゲームプレイの権限なし |

## 作業手順

1. **メカニズムを確認する**Studioで、アセンブリ、制約、ネットワーク所有者によるビジュアライゼーションをオンにするか、読み取ります `part.AssemblyRootPart`, `part.AssemblyMass`,  `part.Anchored`そして  `part:GetNetworkOwner()`コードから。 アセンブリルートを特定し、誰が所有すべきかを特定する。
2. **相互作用ポリシーを記述する**衝突グループマトリクス、その後`CanCollide`、`CanTouch`、`CanQuery`はそれぞれの役割ごとに決定。`Workspace:RegisterCollisionGroup()`および`CollisionGroupSetCollidable()`（または衝突グループエディタ）に一度に登録し、スクリプト内でその登録を競合させないよう実行
3. **シミュレーションかクエリかを選択する**線分に対するレーザー、移動体に対するシェイプキャスト、静的体に対するオーバーラップ、物理反応が必要な場合のみのシミュレーション接触。`.Touched`はヒット検出として信頼性も安全性も欠ける
4. **アセンブリレベルで運動を適用する** がどこにあっても、全体のアセンブリに影響を与える。`LinearVelocity`、`AngularVelocity`、`VectorForce`、`AlignPosition`および`AlignOrientation`を使用し、BodyMoversに触れたらそのシステムを移行する。
5. **所有権を意図的に設定する** 必要に応じてサーバー側でゲームプレイに影響を与える自由なアセンブリを所有し、クライアント側の所有は応答性を向上させるが、結果を認可しない。
6. **コストとライフタイムを制限する** クエリパラメータを再利用し、クエリ頻度と結果数を制限し、一時的な制約、接続、および接続を一括で破棄する。
7. **コードから確認する** スタディMCPサーバーが接続されている場合、プレイを開始し、`execute_luau`を`Server`データモデルに適用して、変更に依存する事実を出力する：`AssemblyRootPart`、`AssemblyMass`、`GetNetworkOwner()`、`workspace:CollisionGroupsAreCollidable(a, b)`、および1つのテストクエリの結果。その後、`get_console_output`を読み込む。MCPがない場合、ユーザーにプレイ中にコマンドバーから同じスニペットを実行し、出力結果を貼り付けてもらう。高速移動、所有権の譲渡、および2クライアント間の相互作用には、サーバーとクライアントの実行が必要である。

## パターン: フィルタリングされたサーバーレイキャスト

```lua
local Workspace = game:GetService("Workspace")

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.FilterDescendantsInstances = {shooterCharacter}
params.IgnoreWater = true
params.CollisionGroup = "WeaponQuery"

local direction = aimDirection.Unit * MAX_RANGE   -- direction length is the range
local result = Workspace:Raycast(muzzlePosition, direction, params)
if result then
    local model = result.Instance:FindFirstAncestorOfClass("Model")
    local humanoid = model and model:FindFirstChildOfClass("Humanoid")
    if humanoid and serverCanDamage(shooter, model, result.Position) then
        humanoid:TakeDamage(serverWeaponDamage(shooter))
    end
end
```

`muzzlePosition` および `aimDirection` はサーバーが認識可能なキャラクターと武器の状態から来なければならない。クライアントが提供した原点からのレイキャストは検証ではない（参照 `roblox-networking`）。

## パターン: オーバーラップボリュームと明示的なポリシー

```lua
local params = OverlapParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.FilterDescendantsInstances = {sourceCharacter}
params.CollisionGroup = "DamageQuery"
params.MaxParts = 64

local seen: {[Model]: boolean} = {}
for _, part in Workspace:GetPartBoundsInBox(hitboxCFrame, hitboxSize, params) do
    local model = part:FindFirstAncestorOfClass("Model")
    if model and not seen[model] then
        seen[model] = true
        validateAndApplyHit(model)
    end
end
```

ボーンクエリは境界ボックスをテストし、ターゲットに対して複数の部分を返すため、モデルごとに重複を削除する。`WorldRoot:GetPartsInPart()` は正確だがコストが大きい。`OverlapParams.RespectCanCollide` はクエリを `CanQuery` から `CanCollide` に切り替える；意図的に設定するか、それとも無意識にフラグポリシーを上書きするか。

## アセンブリ、力、および所有権

- 結合されたパーツは1つの剛体アセンブリとして形成され、力、衝撃、速度、質量、および所有権はこのアセンブリに作用する。1つの固定されたパーツが全体のアセンブリを固定する。
- 意図した加速度時間から`AssemblyMass`を調整し、試行値で調整しないでください。
- 自動所有権は周辺の未固定アセンブリをクライアントに移動します。重要なオブジェクトについては`SetNetworkOwner(nil)`を呼び出し、サーバーのコストと反応性を測定してください。アンカーの変更後も所有権を再確認してください。すべての状況で保持されるとは限りません。
- クライアント所有者は物理結果を偽り、`.Touched`イベントを発生させることができます。サーバーは結果の衝突、位置、タイミング、権限を独立して検証します。
- もし`Workspace.AuthorityMode`が`Server`なら、サーバーがシミュレーションを所有し、クライアントは周辺アセンブリを予測してロールバックします。`RunService:BindToSimulation()`側および`Heartbeat`側、またはクライアント専用スクリプトから予測力と制約を駆動するようにし、場所のモードが変更された場合、カスタム物理スクリプトが変更が必要になることを想定してください。

## 注意事項

| 症状 | 可能性のある原因 | 対策 |
|---|---|---|
| 結合されたメカニズムは移動しない | 1つのパーツが固定されている | 全体のアセンブリを確認し、世界のルートのみを固定する |
| 力が強すぎるか弱すぎる | アセンブリの質量が無視されている | `AssemblyMass`を読み、意図した加速度に応じた力を設定してください。 |
| 高速の弾が通過する | 接触サンプリングが離散的である | 各ステップごとにス윕クエリ(`Blockcast`, `Spherecast`, `Shapecast`)を実行；`physics-tuning`を参照。 |
| レーザーが射手または効果に当たる | フィルターやクエリグループが存在しない | 明示的なパラメータとクエリ衝突グループを再利用 |
| 一つのターゲットに複数回ダメージを受ける | 重なりが複数のボディ部分を返す | モデル、攻撃ID、またはコールドダウンで重複を削除 |
| 不可能な接触を活用 | クライアントが関連部分を所有する | サーバークエリに加えてコンテキスト検証；意図的な所有権 |
| 見えないトリガーがプレイヤーまたはクエリをブロックする | Can*フラグが混同される | `CanCollide`, `CanTouch`, `CanQuery`を独立して設定してください。 |
| アタッチメントが積もる | テンポラリーコンストラインツライフサイクルが欠落している | 制約、接続、アタッチメントを一括して作成・破棄する |
| 開始時における衝突グループ「存在しない」 | 複数のスクリプトからグループが登録されている | 割り当て前に一つのスクリプトで登録する |

## リソース

- 衝突グループ、クエリフィルタ、車両、または所有権に敏感なオブジェクト、またはBodyMoverの移行を設計する際には`references/queries-and-ownership.md`を読み、フラグロール、クエリ選択、所有権デバッグ、および物理テストマトリクスを確認してください。

## 関連 Skills

- `physics-tuning`：タイムステップ、ジャイター、トンネリング、質量比、および体感。
- `roblox-characters`：リスポーン時のヒューマノイドおよびカスタム移動。
- `roblox-networking`: クライアントが要求した物理操作の信頼性のある検証
- `roblox-studio-workflow`: 可視化、出力、および複数クライアントによる検証

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- 衝突グループは`Workspace`または`WorldModel`（`WorldRoot`メソッド）に登録され、衝突ガイドに記載されている。古い`PhysicsService`メソッド（`CreateCollisionGroup`、`SetPartCollisionGroup`、`GetCollisionGroupId`など）は非推奨であり、その名前ベースの`RegisterCollisionGroup()`ファミリーは非推奨ではない。`WorldModel`は、`UseWorkspaceCollisionGroups`がオフの場合に独自のマトリクスを保持する
- BodyMovers（`BodyPosition`、`BodyVelocity`、`BodyGyro`など）は、制約ベースのモーダーに置き換わっている
- サーバーアウトリティは2026年7月に完全リリースされた；`roblox-networking`を参照
- 再確認するには API: 追加  `.md`クリエイターハブへ URLまたは、まずは `https://create.roblox.com/docs/llms.txt`.

出典: `https://create.roblox.com/docs/physics/assemblies`, `https://create.roblox.com/docs/physics/network-ownership`, `https://create.roblox.com/docs/workspace/raycasting`, `https://create.roblox.com/docs/workspace/collisions`, `https://create.roblox.com/docs/projects/server-authority`, `https://create.roblox.com/docs/reference/engine/deprecated`, `https://create.roblox.com/docs/physics/mover-constraints`.
