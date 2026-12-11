<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Robloxシミュレーター経済のサーバーパターン

経済を実装する際には、共有設定、収入ターン、最大購入、再誕、参加時のオフライン収入、読み込みデータの修理、購入ランダムアイテムのロールを参照してください。永続性呼び出し（`GetAsync`/`UpdateAsync`、セッションロック、リトライ）は`roblox-datastores`に属し、リモートレート制限およびパラメータの詳細検証は`roblox-networking`に属する。

コンテンツ：
- レイアウト
- セッションと収入のターン
- 1つ購入し、最大購入
- 再誕
- 読み込み：まず修理を行い、その後オフライン収入を支払う
- 有料ランダムアイテム（たとえば、卵、箱、スピン）

スニペットは`Players`、`ReplicatedStorage`、`PolicyService`、`RemoteEvent`、`Random`、`task`、`os.time()`のみを使用しています。これらはLune 0.11.0でコンパイル・実行され、そのサービスのための最小限のスタンドイン（このスキルに含まれていない）を使用しています。スタジオ内の動作については、サーバーとクライアントのプレイテストが必要です。

## レイアウト

```text
ReplicatedStorage/
  Shared/EconomyMath      ModuleScript: scripts/economy_math.luau, unchanged
  Shared/EconomyConfig    ModuleScript: the numbers (same shape as balance.luau's JSON)
  Remotes/BuyUpgrade      RemoteEvent  (client -> server: upgrade id)
  Remotes/BuyMax          RemoteEvent  (client -> server: upgrade id)
  Remotes/Rebirth         RemoteEvent  (client -> server: no arguments)
  Remotes/WalletChanged   RemoteEvent  (server -> client: wallet snapshot)
ServerScriptService/
  Economy.server.luau     owns every session table
```

設定は`ReplicatedStorage`に保存されており、クライアントがサーバーが使用するテーブルから価格やオッズを表示できるようになります。これは安全です。サーバーはクライアントからの金額を読み取らないためです。

```lua
-- ReplicatedStorage/Shared/EconomyConfig
return {
	baseIncome = 1,
	upgrades = {
		Income = { currency = "Coins", baseCost = 10, costGrowth = 1.15, incomePerLevel = 1, maxLevel = 100 },
	},
	rebirth = { baseRequirement = 1e6, requirementGrowth = 1.8, multiplierPerRebirth = 0.5 },
	offline = { maxHours = 8, efficiency = 0.5 },
	eggs = {
		Basic = {
			price = { Coins = 500 },
			outcomes = {
				{ id = "Cat", weight = 70 },
				{ id = "Dog", weight = 25 },
				{ id = "Dragon", weight = 5 },
			},
		},
	},
}
```

## セッションと収入のターン

```lua
-- ServerScriptService/Economy.server.luau
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EconomyMath = require(ReplicatedStorage.Shared.EconomyMath)
local Config = require(ReplicatedStorage.Shared.EconomyConfig)
local Remotes = ReplicatedStorage.Remotes

type Session = {
	wallet: { [string]: number },
	levels: { [string]: number },
	rebirths: number,
	carry: number, -- fractional income not yet paid
}
local sessions: { [Player]: Session } = {}

local function incomePerSecond(session: Session): number
	local upgrade = Config.upgrades.Income
	local base = Config.baseIncome + (session.levels.Income or 0) * upgrade.incomePerLevel
	return base * EconomyMath.rebirthMultiplier(Config.rebirth.multiplierPerRebirth, session.rebirths)
end

local function pushWallet(player: Player, session: Session)
	Remotes.WalletChanged:FireClient(player, table.clone(session.wallet))
end

task.spawn(function()
	while true do
		local elapsed = task.wait(1)
		for player, session in sessions do
			session.carry += incomePerSecond(session) * elapsed
			local whole = math.floor(session.carry)
			session.carry -= whole
			session.wallet.Coins = (session.wallet.Coins or 0) + whole
			pushWallet(player, session)
		end
	end
end)
```

`task.wait`は実際に経過した時間を返すため、フレームが遅れても収入が失われず、`carry`フィールドは分数倍率（41/sでのx1.5）が毎秒切り捨てられることを防ぎます。

## 1つ購入し、最大購入

```lua
Remotes.BuyUpgrade.OnServerEvent:Connect(function(player: Player, upgradeId: unknown)
	local session = sessions[player]
	if not session or type(upgradeId) ~= "string" then return end
	local upgrade = Config.upgrades[upgradeId]
	if not upgrade then return end
	local owned = session.levels[upgradeId] or 0
	if owned >= upgrade.maxLevel then return end
	local price = EconomyMath.levelCost(upgrade.baseCost, upgrade.costGrowth, owned)
	if EconomyMath.trySpend(session.wallet, { [upgrade.currency] = price }) then
		session.levels[upgradeId] = owned + 1
		pushWallet(player, session)
	end
end)

Remotes.BuyMax.OnServerEvent:Connect(function(player: Player, upgradeId: unknown)
	local session = sessions[player]
	if not session or type(upgradeId) ~= "string" then return end
	local upgrade = Config.upgrades[upgradeId]
	if not upgrade then return end
	local owned = session.levels[upgradeId] or 0
	local money = session.wallet[upgrade.currency] or 0
	local count, total = EconomyMath.maxAffordable(upgrade.baseCost, upgrade.costGrowth, owned, money, upgrade.maxLevel)
	if count > 0 and EconomyMath.trySpend(session.wallet, { [upgrade.currency] = total }) then
		session.levels[upgradeId] = owned + count
		pushWallet(player, session)
	end
end)
```

バランスチェックと支出の間でどちらのハンドラーもyieldを発生させないため、同じプレイヤーからの2つのリクエストがどちらもチェックを通過することはありません。発送前に、両方の前にプレイヤーごとのトークンバケット（参照`roblox-networking`）を設置してください。

## 再誕

```lua
Remotes.Rebirth.OnServerEvent:Connect(function(player: Player)
	local session = sessions[player]
	if not session then return end
	local rb = Config.rebirth
	local requirement = EconomyMath.rebirthRequirement(rb.baseRequirement, rb.requirementGrowth, session.rebirths)
	if (session.wallet.Coins or 0) < requirement then return end
	session.wallet.Coins = 0
	table.clear(session.levels)
	session.carry = 0
	session.rebirths += 1
	pushWallet(player, session)
end)
```

## 読み込み：まず修理を行い、その後オフライン収入を支払う

`saved`は`roblox-datastores`がロードしたもの（または新規プレイヤーの場合の`nil`）です。修復処理はエラーを起こさず、変更内容を報告するため、改ざんや古いバージョンデータをログに記録できます。

```lua
local function repair(saved: any, now: number): (Session, { string })
	local notes = {}
	local data = if type(saved) == "table" then saved else {}
	local session: Session = { wallet = {}, levels = {}, rebirths = 0, carry = 0 }

	local wallet = if type(data.wallet) == "table" then data.wallet else {}
	for currency, amount in wallet do
		local fixed = EconomyMath.sanitizeAmount(amount)
		if fixed ~= amount then table.insert(notes, `wallet.{currency}`) end
		if type(currency) == "string" then session.wallet[currency] = fixed end
	end

	local levels = if type(data.levels) == "table" then data.levels else {}
	for id, level in levels do
		local upgrade = Config.upgrades[id]
		if upgrade then
			local fixed = EconomyMath.sanitizeLevel(level, upgrade.maxLevel)
			if fixed ~= level then table.insert(notes, `levels.{id}`) end
			session.levels[id] = fixed
		else
			table.insert(notes, `dropped unknown upgrade {tostring(id)}`)
		end
	end

	session.rebirths = EconomyMath.sanitizeAmount(data.rebirths)

	-- Offline income from the server clock only. A missing, non-number or future
	-- timestamp counts as "now", which pays nothing.
	local lastSeen = data.lastSeen
	if type(lastSeen) ~= "number" or not (lastSeen <= now) then
		lastSeen = now
	end
	local off = Config.offline
	local paid = EconomyMath.offlineIncome(now - lastSeen, incomePerSecond(session), off.maxHours, off.efficiency)
	session.wallet.Coins = (session.wallet.Coins or 0) + paid
	return session, notes
end
```

離脱時に、サーバーから`lastSeen = os.time()`を保存し、ウォレット、レベル、再生まれ回数とともに保存した上で、`sessions[player]`を`Players.PlayerRemoving`内からクリアします。クライアントからのタイムスタンプを受け入れないでください。

## 有料ランダムアイテム（たとえば、卵、箱、スピン）

ルールは Roblox の [購入ランダムアイテムに関する支払いガイドライン](https://create.roblox.com/docs/production/monetization/paid-random-items) から来ている。本セクションでは、表示された確率とサイコロの結果を維持する方法を示しているだけ

```lua
local PolicyService = game:GetService("PolicyService")
local rng = Random.new()

local function paidRandomItemsRestricted(player: Player): boolean
	local ok, policy = pcall(PolicyService.GetPolicyInfoForPlayerAsync, PolicyService, player)
	-- If the policy lookup fails, treat the player as restricted.
	return not ok or policy.ArePaidRandomItemsRestricted
end

local function openEgg(player: Player, eggId: string): string?
	local session = sessions[player]
	local egg = Config.eggs[eggId]
	if not session or not egg then return nil end
	-- Only needed when the price currency can be bought with Robux.
	if paidRandomItemsRestricted(player) then return nil end
	if sessions[player] ~= session then return nil end -- player left during the lookup
	if not EconomyMath.trySpend(session.wallet, egg.price) then return nil end
	local outcomes = egg.outcomes -- apply luck boosts here and show this same list
	return EconomyMath.pickWeighted(outcomes, rng:NextNumber())
end
```

クライアントは`EconomyMath.oddsPercent(Config.eggs[eggId].outcomes)`からオッズパネルを構築し（またはブーストが有効な場合にサーバーが送信する強化リストを使用）、パネルがサーバーがロールする内容と正確に一致します。`GetPolicyInfoForPlayerAsync`はyieldを発生させ、支出の前に実行され、支出後にもセッションが再度チェックされます。制限されたプレイヤーの場合、ガイドラインには許容される処置が記載されています（たとえば、無料の獲得パス、購入前の固定非ランダム順序の表示、またはアイテムの非表示またはブロックなど）；一つを意図的に選択してください。
