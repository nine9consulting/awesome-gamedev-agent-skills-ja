<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Robloxネットワーキング

サーバーが权威的な状態を決定し、クライアントは入力や意図を送信する。このスキルは、その境界におけるリクエスト契約を所有する：何が送信されるか、誰がそれを検証するか、誰が結果を受け取るか、そして複数のクライアントでテストされる方法である。

## 作業手順

1. **既存のプロトコルを把握する。** すべてのリモートと両方のエンドポイントを確認する前に1つを追加する：`rg -n "OnServerEvent|OnServerInvoke|OnClientEvent|InvokeClient|FireAllClients" src`（またはスタディMCPの`script_grep`ツール）。それぞれについて、方向、送信者、ペイロード、頻度、検証、および消費者を記録する。標準的なリモートフォルダを再利用する。発見がスキップされた結果、ダブルリモートが作成された場合、通常は2つのハンドラーが同じアクションを適用していることを意味する。
2. **各メッセージを分類する。** クライアントリクエスト、サーバーファクト、または一時的なコスメティックサンプル。その中から信頼できるイベント、信頼できないイベント、またはリクエスト/レスポンスを選択する。便利さから選ぶのではなく。
3. **パケットサイズを最小限に抑える。** ステートIDと意図を送信する。価格、ダメージ、所有権結果、任意のパス、またはサーバーが導出できるすべての結果を送信しない。
4. **段階的に検証し、最も安い層から始める。** ラテブюダの予算、タイプ/形状/有限性、許容値、インスタンスクラスと祖先、プレイヤーの権限と状態、距離または視界、コールドダウン。それらの条件を満たした場合にのみ、コストの高い処理を行う。
5. **サーバー上で適用する。** サーバーがターゲットを解決し、健康、インベントリ、通貨、コールドダウン、および進捗を変更する。クライアントのチェックはUXのみである。
6. **再現範囲を狭くする。** `FireClient` でプライベートまたはローカルな事実を、共有事実のみをブロードキャストする。再現プロパティは既に状態チャネルであるため、リモートを通じてそれらを鏡に反映しない。
7. **時間とライフサイクルを扱う。** 要求は死亡、リスポーン、ストリーミング変更、または接続切断後に到達する。処理中に現在のキャラクターを解決し、`PlayerRemoving` でプレイヤーごとのテーブルをクリアする。
8. **悪用マトリクスを実行し、すべての側面からの出力をキャプチャする。** スタディMCPサーバーが接続されている（`list_roblox_studios` が場所を返す）場合、`start_stop_play` でプレイを開始し、`execute_luau` に接続された`Server`データモデル上で純粋なバリデーターを駆動する。正しく、誤って、NaN、不正なインスタンスおよびブースト入力、そして`get_console_output`を読み取る。`start_stop_play` は1クライアントのソロクライアントであるため、ターゲット対応とブロードキャスト配信および2プレイヤーの場合、ユーザーにサーバーとクライアントを2台で実行してもらい、サーバーおよび両方のクライアントの出力パネルを貼り付けてもらう。各ケースを実行、準備済みで実行されていない、または未検証として報告する。

## トランスポートを選択する。

| プリミティブ | 用途 | 使用しない |
|---|---|---|
| `RemoteEvent` | 順序付きで信頼できる一方向のリクエストと事実 | 新しいサンプルが古いサンプルを置き換える連続サンプル |
| `UnreliableRemoteEvent` | 一時的な装飾または連続状態で、失われたり順序がずれても許容される | 購入、損傷、在庫、一時的な遷移 |
| `RemoteFunction` | クライアントからサーバーへの限定クエリで、実際に返答が必要な場合 | サーバーからクライアントへの呼び出し、長時間の処理、通常のコマンド |

サーバーから`InvokeClient`を絶対に受け取らない：クライアントがエラーを起こすとサーバーもエラーになり、クライアントが離脱するとサーバーが例外を投げ、クライアントが返ってこない場合、サーバーは永遠に終了する。`FireClient`と、別途の応答イベントを使用する。

デリバリー規則がハンドラ設計を変える場合（接続ごと、方向ごと）：

- `RemoteEvent` メッセージは送信順に到着し、異なる`RemoteEvent`間でも同じ順番になるが、各ハンドラー*開始*での処理順序は別である。ハンドラーが`task.wait`、`WaitForChild`、またはDataStore呼び出しを発生させることで、同じプレイヤーからの次のメッセージが開始されるため、チェック→yield→適用コードは2つのリクエストを承認できる。最初のyield前に、冷却期間を確保またはリクエストを進行中としてマークする。
- クライアントがスロットル速度を超えて`RemoteEvent`を発火する場合、遅延されるだけで削除されない；バックログは依然として到着する。スロットル速度やサイズ制限を超える、またはハンドラーが接続されていない`UnreliableRemoteEvent`トラフィックは削除される。
- ハンドラーが接続される前に送信されたメッセージは、`RemoteEvent`および`RemoteFunction`に対してキュー（上限付き）に格納される。`RemoteFunction`と`RemoteEvent`の間の順序保証は存在しない；順序が重要であれば、1つのリモートタイプまたは独自のシーケンス番号を使用する。
- クライアントからサーバーへのスロットルは、体験内で同じタイプのリモートすべてに共有されるため、正当なプレイヤーがフレームごとに信頼できるイベントを送信する際に、攻撃者より前にスロットルが適用される

## パターン：実行前に検証を行う

```lua
-- ServerScriptService/CombatRequests.server.luau
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local attack = ReplicatedStorage.Remotes.Attack
local lastRequest: {[Player]: number} = {}
local RANGE = 12
local COOLDOWN = 0.25

attack.OnServerEvent:Connect(function(player: Player, target: unknown)
    local now = Workspace:GetServerTimeNow()
    if now - (lastRequest[player] or -math.huge) < COOLDOWN then return end
    lastRequest[player] = now

    if typeof(target) ~= "Instance" or not target:IsA("Model") then return end
    if not target:IsDescendantOf(Workspace.Characters) then return end
    local targetHumanoid = target:FindFirstChildOfClass("Humanoid")
    local targetRoot = target:FindFirstChild("HumanoidRootPart")
    local character = player.Character
    local root = character and character:FindFirstChild("HumanoidRootPart")
    local humanoid = character and character:FindFirstChildOfClass("Humanoid")
    if not targetHumanoid or not targetRoot or not root or not humanoid then return end
    if humanoid.Health <= 0 or targetHumanoid.Health <= 0 then return end
    if (root.Position - targetRoot.Position).Magnitude > RANGE then return end
    if not serverCombatStateAllowsAttack(player, now) then return end

    targetHumanoid:TakeDamage(serverDamageFor(player))
end)

Players.PlayerRemoving:Connect(function(player)
    lastRequest[player] = nil
end)
```

距離チェックだけではセキュリティが得られない。実際の近接戦闘システムには、サーバーが知っている攻撃時間帯、形状や視界チェック、チームルール、およびラグポリシーが必要である

**遠距離武器のヒット検証** クライアントは「T時刻にDへ撃ちました」と報告する可能性があります。サーバーはサーバーが知っている状態からショットを再構築します：マズルの位置はサーバーのキャラクター位置近く、撃ち率は武器のクールダウン、弾薬、方向は主張された方向に許容範囲内です。その後、サーバーは独自のレイキャスト（APIを`roblox-physics`でクエリ）を実行し、遅延ポリシーを明示的に決定します：記録されたターゲット位置に基づいて限定されたリワインドウィンドウ内のヒットを受け入れる、または現在のサーバーが見ているものだけを受け入れる。クライアントのヒット`Instance`またはヒット位置を結果として受け入れてはいけません。

## パターン：境界でのトークンバケット

```lua
type Bucket = {tokens: number, updatedAt: number}
local buckets: {[Player]: Bucket} = {}
local CAPACITY, REFILL_PER_SECOND = 6, 3

local function consume(player: Player, cost: number): boolean
    local now = os.clock()
    local bucket = buckets[player] or {tokens = CAPACITY, updatedAt = now}
    bucket.tokens = math.min(CAPACITY,
        bucket.tokens + (now - bucket.updatedAt) * REFILL_PER_SECOND)
    bucket.updatedAt = now
    if bucket.tokens < cost then buckets[player] = bucket; return false end
    bucket.tokens -= cost
    buckets[player] = bucket
    return true
end
```

サーバーへの影響度でコストを割り当てる。DataStore呼び出し、クローン、レイキャスト、広範な再現処理の前に、コストの低いものを拒否する。1パケットごとに警告を出さず、集計された悪用信号をログに記録する。`PlayerRemoving`時にバケットをクリアする。

## リプリケーション、ストリーミング、および予測

- インスタンスストリーミングでは、サーバー側に存在する有効なインスタンスがクライアント側に存在しない可能性がある。安定したIDを送信し、存在しないことを許容する。オプションのストリーミングコンテンツを永遠に待つことはしない
- 不確実なサンプルをそれぞれ独立した単位にし、シーケンス番号またはタイムスタンプを追加して、受信側が古い到着をドロップするようにする。1つの必須遷移を複数の不確実なメッセージに分割してはならない
- サーバーオーナーのない場合、予測は遅延に敏感な、逆転可能な表示に限られる。クライアントからのコマンドにシーケンのIDを付与し、サーバーは権限的な状態と承認を返し、クライアントはスムーズに補正する。予測はダメージ、通貨、インベントリ、または進捗を付与しない
- ネットワークオーナーシップはクライアントを反応性にするが、物理を影響する。オーナーシップは認可ではない：結果をサーバーで検証する

## サーバーアuthorityを使用する場所

まず`Workspace.AuthorityMode`を読み取る（プロパティパネル、ファイル場所、または`execute_luau`）。`Server`になると、エンジンがクライアント予測、ロールバック、再シミュレーションを提供し、ゲームオブジェクトは入力遅延なしでサーバー所有が可能になる。並列スキームを構築するのではなく、これに従う。

- コアゲームプレイを、サーバー`Script`およびクライアント`LocalScript`の両方に必要なModuleScriptに配置し、`RunService:BindToSimulation()`コールバックに論理を配置する。のみ、ラベルが*シミュレーションアクセス*に設定されたメンバーがその場所に存在する。`time()`（再シミュレーション時に同期され、巻き戻される）を使用し、`os.clock()`、`tick()`、または`os.time()`は使用しない。
- シミュレーション効果の入力を送信してください `InputAction`s (彼らの  `InputContext`所有地の下に座らなければならない `Player`)、ない  `UserInputService`イベント。 予測インスタンスの属性に同期されたカスタム状態を保存し、それらを拘束された関数内にのみ記述してください。
- `Destroy()`および再親子関係は、バインドされた関数内で使用できない。意図を属性に記録し、サーバーの`PostSimulation`接続時にインスタンスを削除する。`Humanoid:EquipTool()`もシミュレーション安全ではないため、装備可能なアイテムは属性で追跡されるモデルに溶接される。
- リモートは依然として個別の事実や要求を持ちながら、プロパティや属性の複製で順序は入力されていません。 クライアントからエフェクトやサウンドを再生できます  `RunService.PreRender`接続(交換用) `RenderStepped`) シミュレーション結果を読み取ることで、誤ったフレームが2回引き起こして元に戻せないようにする。
- `RunService:SetPredictionMode()`（クライアント専用）は各インスタンスごとに予測を強制し、`RunService:GetPredictionStatus()`は予測内容を表示する。スタジオのネットワークシミュレーター（遅延、ジャッジ、損失）を使ってテストする。

サーバーアuthorityはプロジェクト全体にわたる移行です。既存の場所に`AuthorityMode`を切り替えることは、他のタスクの副作用として行わないでください。代わりにそのオプションとして報告してください。

## 注意事項

| 症状 | 可能性のある原因 | 対策 |
|---|---|---|
| exploiterがダメージまたは価格を選択 | クライアントからの結果が承認される | 意図またはIDを送信し、サーバー上で導出・適用 |
| 任意のオブジェクトが削除可能 | only `typeof(x) == "Instance"` チェック済み | クラス、継承、所有権、状態、および許可された操作の検証 |
| サーバーが1人のプレイヤーに対してブレーキをかける | サーバーが`InvokeClient`を呼び出します | イベントに置き換える |
| 誠実なプレイヤーがスロットルされる | フレームごとの信頼性のあるメッセージ | 低いレートでは、再現、バッチ処理、または信頼性のないコスメティックを用いる |
| 古いパケットが新しい効果を逆転させる | 信頼性のないサンプルはコマンドとして扱われる | バージョンサンプル；遷移には信頼性のあるイベントを使用 |
| リモートがリスポーン後に切断される | キャラクターまたはルートのキャッシュ | ハンドラ内で現在のキャラクターを解決し、陳腐な状態を拒否 |
| プライベートデータの漏洩 | `FireAllClients`がデフォルトで有効 | `FireClient`で最小のパラメータを用いる |
| 距離チェックがスキップされる | クライアント所有のパーツがターゲットに近づいた | サーバー所有の重要なパーツ；サーバー観測状態で検証 |
| 1つのクールダウンが2つのリクエストを通過させる | ハンドラーがチェックと適用の間でyieldする | 最初のyield前に、クレームクールダウンまたは進行中の状態を設定 |
| サーバーアウトリティの下で効果が2回再生される | 効果がリシミュレーションコード内でトリガーされる | `PreRender`からトリガー（`RenderStepped`の読み込みを置き換える）によりシミュレーション状態を読み取る |
| "ラグ"報告 | フレーム時間の可能性もあり、ネットワークによるものではない | リモートを再設計する前にMicroProfiler（またはスタジオの`rbx-perf-profiling`スキル）を確認してください |

## リソース

- リモート契約の作成や変更、またはエクスプロイトやデシンクの調査時に`references/validation-and-testing.md`を読み取る：パラメータ規則、バリデーション順序、および完全なマルチクライアントの悪用マトリクス。

## 関連 Skills

- `roblox-luau`：実行場所と基本的なリモートメカニズム。
- `roblox-characters`：再生成が安全なキャラクター解決方法。
- `roblox-physics`: レイキャストとオーバーラップAPI、ネットワーク所有権メカニズム。
- `roblox-studio-workflow`: サーバーとクライアントのテスト、スタジオMCP、そして信頼できる証拠。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- `UnreliableRemoteEvent`のペイロードが1,000バイトを超える場合、ドロップされ、スタジオ出力が超過を報告。
- クライアントからサーバーへのスロットル：1クライアントあたり約500リクエスト/秒、同じタイプのすべてのリモート（`RemoteEvent`および`UnreliableRemoteEvent`はそれぞれ独自のプールを持つ）。
- サーバーアウトリティは2026年7月にフルリリース（オプトイン）。`AuthorityMode = Server`を設定するには、次世代のレプリケーション`PlayerScriptsUseInputActionSystem`、遅延`SignalBehavior`、`UseFixedSimulation`、`StreamingEnabled`が必要。リリース後、カメラ`InputAction`の同期が停止；`Player:GetCameraState()`を使用。予測インスタンス上のレプリケート属性：各インスタンスあたり最初の64個、名前と文字列値は50文字まで。ツールはまだ完全にサポートされていない。
- スタジオのネットワークシミュレーターはデバイスシミュレータツールバー（テスト → デバイスシミュレーター）に含まれており、2026-10-016以降、ベータ版から外れている
- 再確認：Creator HubドキュメントURLに`.md`を追加するか、`https://create.roblox.com/docs/llms.txt`からスタートする。スタジオMCPが接続されている場合、`http_get`および組み込みの`rbx-docs-search`スキルが同じページを取得。

出典：`https://create.roblox.com/docs/scripting/events/remote`、`https://create.roblox.com/docs/reference/engine/classes/UnreliableRemoteEvent`、`https://create.roblox.com/docs/projects/server-authority`、`https://create.roblox.com/docs/scripting/security/client-server-boundary`、`https://create.roblox.com/docs/physics/network-ownership`、`https://create.roblox.com/docs/studio/testing-modes`、`https://devforum.roblox.com/t/full-release-ship-fair-and-competitive-games-with-server-authority/4727993`、`https://create.roblox.com/docs/reference/engine/classes/RunService`。
