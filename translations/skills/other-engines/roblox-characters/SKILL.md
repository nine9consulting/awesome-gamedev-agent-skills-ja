<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Robloxキャラクター

`Player`は持続可能な識別子であり、各`Character`はその独自の参照、接続、アニメーショントラック、およびクリーンアップを持つ一時的なセッションである。ほとんどのキャラクターのバグは、1つのキャラクターの状態が次のキャラクターに漏れていることによるものである。

## 作業手順

1. **キャラクター契約を読む。**アバター設定(リグタイプ、移動システム) `StarterCharacter`, `StarterCharacterScripts`, `Players.CharacterAutoLoads`, `Workspace.PlayerCharacterDestroyBehavior`既存のAnimateまたはコントローラスクリプト、ツール、タグ、および衝突グループ。 ある範囲を拡張してください。2つ目のコントローラーを追加してはいけません。
2. **スコープを分離する。**プレイヤースコープの状態はリスポーンで存続しますが、キャラクタースコープの状態は維持しません。 各キャラクターの接続、追跡、および一時的なインスタンスを1つのクリーンアップスコープに配置します。
3. **既存および将来のキャラクターをバインドする** Connect `CharacterAdded`、そして `player.Character` が既に存在する場合はそれをバインドしてください。サーバー側では、すでに `Players:GetPlayers()` に参加しているプレイヤーに対してこれを行う必要があります。
4. **部分を防御的に解決する** `WaitForChild` をタイムアウト付きで `Humanoid`、ルート部分、および `Animator` で実行；各 yield 後に、現在のキャラクターが変わっていないことを確認した上で行動してください。
5. **1つの移動所有者を1つの状態ごとに選択する** スタンダードアバターは Humanoid 移動またはキャラクターコントローラーライブラリを使用します。物理メカニズム（ダッシュ、バッキング、グラップ）はその期間中にインパルスまたは制約を使用し、手の制御をクリーンに返します。
6. **アニメーションライフサイクルを所有する** リグの `Animator` を通じてロードし、キャラクターのスコープ内でトラックとマーカー接続を保持し、クリーンアップ時にそれらを停止します。マーカーはプレゼンテーションを制御します；マーカーがトリガーするすべてのゲームプレイ効果はサーバーで検証されます。
7. **ライフサイクルチェックを実行する** スタディ MCP サーバーに接続した状態でプレイを開始し、`execute_luau` から `Server` データモデル (`for _ = 1, 5 do player:LoadCharacterAsync() task.wait(1) end`) に複数回プレイヤーをリスポーンさせ、`get_console_output` を読み取る：エラーがなく、それぞれのスポーンに対して正確に1つのセットアップログが期待されます。MCP がない場合、ユーザーにテストで5回、サーバーとクライアントで1回（2名プレイヤー）でリセットを実行し、重複したログ、停止したアニメーション、またはエラーを報告してください。

## パターン: キャラクターの置き換え可能なスコープ

```lua
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local generation = 0
local connections: {RBXScriptConnection} = {}
local currentCharacter: Model? = nil

local function clearCharacter()
    generation += 1
    for _, connection in connections do connection:Disconnect() end
    table.clear(connections)
    currentCharacter = nil
end

local function bindCharacter(character: Model)
    -- Guard before teardown: a stale call must not clear a binding that is already current.
    if player.Character ~= character or currentCharacter == character then return end
    clearCharacter()
    currentCharacter = character
    local thisGeneration = generation
    local humanoid = character:WaitForChild("Humanoid", 10)
    local root = character:WaitForChild("HumanoidRootPart", 10)
    -- A respawn during WaitForChild bumps generation and makes this call stale.
    if not humanoid or not root or generation ~= thisGeneration then return end

    table.insert(connections, humanoid.Died:Connect(function()
        if generation ~= thisGeneration then return end
        setCharacterUiEnabled(false)
    end))
    attachCurrentCharacterSystems(character, humanoid, root)
end

player.CharacterRemoving:Connect(function(character)
    if currentCharacter == character then clearCharacter() end
end)
player.CharacterAdded:Connect(bindCharacter)
if player.Character then task.defer(bindCharacter, player.Character) end
```

プロジェクトにクリーンアップユーティリティがある場合は、それを利用し、3つの接続を導入するのを避ける。サーバー側システムは、各`Player`に対してこの接続を繰り返し行い、プレイヤー範囲のテーブルを`PlayerRemoving`でクリアする。

## パターン: Animatorおよびマーカーを通じたアニメーション

```lua
local animation = Instance.new("Animation")
animation.AnimationId = "rbxassetid://1234567890"
local track = animator:LoadAnimation(animation)
local markerConnection = track:GetMarkerReachedSignal("Commit"):Connect(function(parameter)
    playLocalSwingEffect(parameter) -- presentation only; the server validates any hit
end)

track:Play(0.1)
-- On character teardown:
markerConnection:Disconnect()
track:Stop(0.1)
animation:Destroy()
```

リグなし  `Humanoid`必要です  `AnimationController`で `Animator`.  `Humanoid:LoadAnimation()`非推奨です。常に `Animator`.

## 移動およびリグのルール

- R6がサポートされている場合、R15のリムブ名をハードコードしない。アタッチメント、タグ、または小型のリグアダプターを好む。`Humanoid.RigType`の分岐は、トポロジーが本当に異なる場合にのみ行う。
- `HumanoidRootPart`は通常のアセンブリのルートであり、カスタムモデルに対して保証とは限らない。カスタムリグの契約を書くことし、スパーン時にそれを検証する。
- 設定`AssemblyLinearVelocity`は即時変更です；一時的なプッシュには`ApplyImpulse`を使用し、持続的な制御には`LinearVelocity`制約を使用（詳細は`roblox-physics`を参照）
- スプリントやジャンプの再バインドなどの新しいアクションには、Input Action System(`InputContext`, `InputAction`, `InputBinding`)を使用し、原始的な`UserInputService`ハックを避けましょう。コンテキストの優先度をデフォルトのプレイヤーコンテキストよりも高く（`Priority`および`Sink`）設定することで、優先順位を勝ちます。デフォルトのプレイヤースクリプトは、`Workspace.PlayerScriptsUseInputActionSystem`がオンのときにのみそのコンテキストを使用します。スクリプトはその設定を変更できませんので、ユーザーにプロパティで`Enabled`に設定してもらうようにしてください。
- キャラクター制御ライブラリ（アバター設定→移動→能力）または`ControllerManager`を使用している場合、その能力と制御を拡張してください。`HumanoidStateType`の変更をそのライブラリの上にレイヤーすることで、ライブラリと対立を回避します。
- ツールは`Backpack`とキャラクターの装備間で移動します。祖先の情報やツールの`Equipped`/`Unequipped`イベントに反応するようにし、一つの親であると仮定しないでください。
- 外見を`Humanoid:ApplyDescriptionAsync()`で変更し、適用された`HumanoidDescription`を常に最新に保ちましょう。
- サーバーアウトリティ(`Workspace.AuthorityMode = Server`)では、プレイアニメーションがバインドされたシミュレーション関数内で実行され、クライアントはロールバック中にトラックを置き換える可能性があるため、各フレームで`Animator:GetTrackByAnimationId()`を使ってトラックを検索する必要があります。トラックをキャッシュするのではなく、ツールの完全なサポートはまだ行われていないため、`roblox-networking`を参照してください。

## 注意事項

| 症状 | 可能性のある原因 | 対策 |
|---|---|---|
| 1回だけ動作し、リセット後に破損する | キャッシュされたキャラクター、ヒューマイドまたはルート | `CharacterAdded`ごとに再構築；削除時にクリア |
| 死亡後にコールバックが2回発火する | 古いキャラクターの接続が生き残る | キャラクターごとのクリーンアップと生成チェック |
| リスポーンごとにメモリが増加する | 古いキャラクターはただ親を削除され、テーブルがまだそれらを参照している | インスタンスキー付きテーブルをクリア；`PlayerCharacterDestroyBehavior`を確認 |
| 遅延設定が間違ったリグを編集する | 非同期処理がスパーン後に生き残る | 毎回yield後に現在のキャラクターまたは生成を比較する |
| アニメーションはローカルのみまたはまったく再生されない | Animator、側面、またはアセットの権限が不正 | リグのAnimator、それを読み込む側、およびアセット所有者の確認 |
| ヒットマーカーが不可能なヒットを付与する | マーカーが信頼権限として扱われる | タイミングのマーカー；サーバーが戦闘状態を検証する |
| R6またはカスタムリグのエラー | R15名前が仮定されている | リグ契約とアダプタ；すべてのサポートリグをテストする |
| ツールがシステムから消える | BackpackまたはCharacterの親が誤って仮定されている | 装備、脱装備、キャラクターの置き換えを処理する |
| カスタムフォースがヒューマイドを戦う | 2つのコントローラーが運動を所有する | 1つの移動所有者ごとに1つの状態；状態の終了時に復元する |

## リソース

- システムがリスポーンを繰り返す場合や、複数のリグを扱う場合、アニメーションやツールリソースを所有する場合、サーバーのバインディング、死亡と削除の処理、カスタムキャラクターのチェックリスト、ライフサイクルストレスマトリクスをサポートするとき：`references/lifecycle-and-animation.md`を読みましょう。

## 関連 Skills

- `roblox-physics`：力、制約、アセンブリ、およびネットワーク所有権。
- `roblox-networking`：キャラクターの行動を検証し、古くなったリクエストを拒否する。
- `input-systems`：アクションマッピングと即応型移動意図。
- `camera-systems`：置き換え可能なキャラクターを追跡するカメラ。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- `Player:LoadCharacter()`、`Humanoid:ApplyDescription()`、`Humanoid:PlayEmote()`は`LoadCharacterAsync()`、`ApplyDescriptionAsync()`、`PlayEmoteAsync()`に置き換えられることになりました。
- 2026年4月にキャラクターコントローラーライブラリがライブ体験向けにリリースされたが、そのドキュメントページには検証日時点でのベータ記載が残されていた。アバター設定には保存または公開された場所が必要である。
- `Workspace.PlayerCharacterDestroyBehavior`：2026-11-11以降、`Default`は`Enabled`の動作と同等となり、`CharacterRemoving`ハンドラが実行された直後に古いキャラクターが破壊され、`Player`は`PlayerRemoving`ハンドラが実行された5秒後に破壊されます。`Disabled`は一時的な除外オプションであり、Robloxが削除する予定です；`CharacterRemoving`でキャラクターをコピーする必要があります。
- 再確認するには API: 追加  `.md`クリエイターハブへ URLまたは、まずは `https://create.roblox.com/docs/llms.txt`.

出典: `https://create.roblox.com/docs/characters`, `https://create.roblox.com/docs/animation/using`, `https://create.roblox.com/docs/characters/character-controller-library`, `https://create.roblox.com/docs/reference/engine/classes/Player`, `https://create.roblox.com/docs/reference/engine/classes/Humanoid`, `https://create.roblox.com/docs/reference/engine/classes/Workspace`, `https://create.roblox.com/docs/projects/server-authority`, `https://create.roblox.com/docs/input/input-action-system`, `https://devforum.roblox.com/t/4975616`, `https://devforum.roblox.com/t/full-release-the-future-of-character-movement-character-controller-library/4565267`.
