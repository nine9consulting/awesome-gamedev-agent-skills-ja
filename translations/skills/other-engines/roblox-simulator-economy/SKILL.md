<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox シミュレーター経済

ペイシングテーブルを使って経済の数字を選び、ゲームプレイコードを書く前にその数値を決定した上で、サーバーがすべての金額を所有するように実装する。バンドルされたスクリプトは純粋Luauであり、スタジオ外でLune（`https://github.com/lune-org/lune/releases`からインストール；`lune --version`で確認）で実行される。

## 作業手順

1. **インスペクト** 現在の通貨、アップグレード、再生まれの値がどこにあるか、およびそれらを変更するスクリプトを特定する。すべての RemoteEvent が通貨に触れているかをリストアップし、それぞれが送信する内容を記録する。
2. **数字を1つの設定テーブルとして記述**: 基本収入；各アップグレードの `baseCost`、`costGrowth`、効果、および `maxLevel`；再生まれの `baseRequirement`、`requirementGrowth`、`multiplierPerRebirth`；オフライン時の `maxHours`、`efficiency`。サーバーおよびクライアントが両方読み込む。
3. **ペース計算機を実行** スキルディレクトリ（そのパスはそれに対して相対的）から：`lune run scripts/balance.luau --print-defaults > economy.json` を編集し、その後 `lune run scripts/balance.luau economy.json` を実行する。`wait` および `vs prev` の列を読み取り、目標値と一致するまで調整する。`--help` はすべてのフィールドとその許容範囲をリストしている；ファイルが存在しない、JSON が無効、または範囲外のフィールドがある場合、エラーを表示し、終了コード1を返す。
4. **サーバー上で実装** 以下のパターンで使用します；完全なハンドラについては[references/server-patterns.md](references/server-patterns.md)を参照してください。テストした数学式を`scripts/economy_math.luau`のままModuleScriptにコピーすることで、実行される数学式とテストした数学式が一致します。
5. **検証を行う。**が変更された後、`lune run scripts/test_economy_math.luau`を実行（失敗時には終了コード1を返す）し、数理モジュールの最終設定で計算器を再実行する。スタジオにおいて、MCPサーバーに接続した状態で、プレイを開始し、`execute_luau`から`Server`データモデルに有効なID、不明なID、`0/0`、`math.huge`、および負の値を用いて購入ハンドラを発火する。その後、`get_console_output`とウォレットを読み取る。2人のプレイヤーからの購入、再誕、そして離脱・再加入はサーバーとクライアントで実行する必要があり、ユーザーにそれらを実行して実行前後でのバランスを報告してもらう。

## フォーマルズ

| 数量 | フォーマル | 補足 |
|---|---|---|
| 次のレベルの価格 | `floor(baseCost * costGrowth ^ owned)` | 1.07〜1.15 は繰り返し購入されたアップグレードに、1.5〜3 は稀で大きなものに適用 |
| レベルaからbまでのコスト | `baseCost * g^a * (g^(b-a) - 1) / (g - 1)` | プレイヤーが各レベルごとに床を取った合計を支払うが、わずかに少ない |
| 最大購入 | 現実の価格を歩きながら、次の価格がバランスを超えるか、あるいは`maxLevel`を超えるまで進める | 床を取った価格のログフォーマルよりも安全 |
| 再誕要件k | `baseRequirement * requirementGrowth ^ k` | |
| 再誕倍率 | `1 + k * multiplierPerRebirth` | 加算はゆっくりと成長する；乗算(`q ^ k`)は指数的に成長する |
| オフライン収入 | `floor(min(away, maxHours * 3600) * rate * efficiency)` | 0または負の離脱時間（時計が戻った）は0を支払う |

[references/formulas.md](references/formulas.md) を読み、導出が必要な場合、またはパラメータを解く必要がある場合、あるいは計算機の出力を説明する必要がある場合に使用する.

## 進行目標（開始点であり、ルールではない）

- **早期アップグレードは秒単位でかかる** デフォルト設定では、最初の10レベルはそれぞれ3〜10秒かかる。
- **それぞれの再誕は、前回よりもわずかに長くなるべきである** 例えば x1.2-x1.5。計算機の `vs prev` 列はその比率である。加算倍率を持つ場合、時間とともに `requirementGrowth` に近づき、`requirementGrowth = 3` は x2.0 から x2.7 に上昇し、リビルド8はデフォルト収入で137日かかる。`requirementGrowth = 1.8` は x1.2 から x1. 6 に上昇する。
- **オフラインでの獲得はオンラインに比べて少ない** 0.25-0.5 の効率と8-12時間の上限により、プレイが休憩よりも価値があり、ログアウトしたプレイヤーをゼロにしない。

## サーバー所有の購入

RemoteEventはプレイヤーが望むもの（"アップグレード`Income`を購入"）を保持し、金額や価格を保持しない。サーバーは価格を検索し、バランスを確認し、支出を行い、授与を行うが、その間で譲渡しない。

```lua
-- ServerScriptService/Economy.server.luau (excerpt; full version in references/server-patterns.md)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local EconomyMath = require(ReplicatedStorage.Shared.EconomyMath)
local Config = require(ReplicatedStorage.Shared.EconomyConfig)

ReplicatedStorage.Remotes.BuyUpgrade.OnServerEvent:Connect(function(player: Player, upgradeId: unknown)
	local session = sessions[player]
	if not session or type(upgradeId) ~= "string" then return end
	local upgrade = Config.upgrades[upgradeId]
	if not upgrade then return end -- unknown id
	local owned = session.levels[upgradeId] or 0
	if owned >= upgrade.maxLevel then return end
	local price = EconomyMath.levelCost(upgrade.baseCost, upgrade.costGrowth, owned)
	if EconomyMath.trySpend(session.wallet, { [upgrade.currency] = price }) then
		session.levels[upgradeId] = owned + 1
	end
end)
```

- `trySpend`はマルチカウンシーリストのすべての通貨をチェックし、いずれかを減算する前に拒否し、負のまたは非有限なコストを許容しない。
- **サーバー上で再誕**: サーバーのバランスを要件と比較し、ウォレットとレベルをリセットし、カウントをインクリメントする。クライアントからの「再生まれ」とバランスを受け入れない。
- プレイヤーごとに各リモートをトークンバケット(`roblox-networking`)でレート制限する。

## セーブデータとオフライン時間

- **読み込み時に修理を行う；エラーを起こさない** を使用する（非数字は `sanitizeAmount`、NaN、無限大および負の数は 0 に変換；小数は床関数で切り捨て）および `sanitizeLevel`（現在の `maxLevel` にクリップされる）。不明なアップグレード ID を削除し、修復された項目のリストを返す。これにより、古いバージョンや編集されたデータが正常に読み込まれる。
- **NaNまたは無限大は保存しない。** でゼロ除算がウォレットに到達した場合、保存前に同じサニタイザーでキャッチされるべきである。
- **オフライン時間はサーバークロックのみから得られる**: プレイヤーが離脱した際にサーバーに `os.time()` を保存し、参加時には `away = os.time() - lastSeen` を実行する。存在しないまたは将来の `lastSeen` は現在値とみなされ、報酬が一切発生しない。
- **精度：** Luau はダブル型であり、整数は `2^53` まで正確（約 `9e15`）。バランスが `1e15` を超える場合、マントイサ/指数ペアまたは10進数対数を保存する。

## 大きな数値の表示

`EconomyMath.formatNumber(value, decimals?)`はK、M、B、T、Qa、Qi、Sx、Sp、Oc、No、Dc、Ud、Dd、Td、Qad、Qid、Sxd、Spd、Ocd、Nod、Vg(`1e63`)の接頭辞を使用し、その後科学記法に変換する。

- **ローランバグ：** `999950 / 1000 = 999.95` は `"1000.0K"` に丸められる。まず丸めを行い、丸め後の値が 1000 に達した場合、次の接頭辞 (`"1.0M"`) に移行する。テストはこのケースをカバーしている。
- クライアント側での表示用フォーマットであり、フォーマットされた文字列を数値にパースすることは決してしない。

## 有料ランダムアイテム（たとえば、卵、箱、スピン）

Robloxの支払いランダムアイテムポリシーは、Robuxで直接購入、ゲーム内通貨でRobuxで購入されたもの、または有料パック内でのランダムアイテム購入時に適用されます。現在のルールはバージョンノートにまとめられています；配信前にポリシーページを再読してください。実装ルールは変わりません：オーダーパネルとロールを1つのリストとして構築し、そのリスト内のすべての結果にプレイヤーに価値を付与します（「何も起こらない」結果は存在しません）

オddsパネルを `EconomyMath.oddsPercent(outcomes)` で構築し、サーバー上で `EconomyMath.pickWeighted(outcomes, rng:NextNumber())` を **同じ** リストからロール（任意のボスを適用後）することで、表示値と実際の odds がずれないようにする。スペンディング前に `PolicyService:GetPolicyInfoForPlayerAsync()` を確認し、`ArePaidRandomItemsRestricted` が true の場合にプレイヤー制限処理を適用する。

ライブチューニング用の価格および報酬設定、およびファンnelおよび通貨の分析のために、スタジオの組み込み`rbx-configs-experimentation`および`rbx-instrument-analytics`スキル（スタジオMCP`skill`ツールを通じて）はConfigServiceおよびAnalyticsServiceをカバーしています；このスキルが数値を提供します

## 注意事項

- **リバイタリズム6は数週間かかる** → `requirementGrowth` が倍率成長の上に非常に高い位置にある；`vs prev` 列を読み取り、`requirementGrowth` を下げたり、乗算型倍率に切り替えよう
- **20レベルを超えると価格が収入を上回る**→  `costGrowth`1.5+のアップグレードで50回購入予定(レベル50は約6億3700万回、レベル0)、1.07～1.15を使用。
- **数回リバイタリズム後にゲームが終了する** → 乗算型倍率 (`1.5 ^ k`) に要件曲線が一致していない；`requirementGrowth / q` を望む比率に近づけよう
- **プレイヤーが獲得しなかった通貨を得る** → 遥遠なリモートが金額または価格を受け取る、またはチェックはクライアントのみで行われる；サーバーでIDと価格を送信しよう
- **2つの購入が1つのバランスチェックを通過する** → ハンドラーがチェックと支出の間でyieldする；`task.wait`、DataStore の呼び出し、または他のyieldの前に支出を行う
- **最大購入によりサーバーがフリーズする** → 無制限ループまたは価格が0；`maxLevel` を渡し、`baseCost >= 1` を保持（永遠にループするのではなく、`maxAffordable` エラーを返す）
- **オフラインプレイで数日分の収入を得る** → クライアント時刻、上限なし、または`lastSeen`が破損している；サーバー時刻を使用し、上限を設定し、未来の時刻を「現在」として扱う
- **HUDが「1000.0K」と表示** → `math.floor(x * 10) / 10` を選択する前に `formatNumber` を使用する。
- **セーブが失敗するか、不正なデータで読み込まれる** → NaN または無限に達した場合、ウォレットに保存または読み込み前にクリーンアップ処理を行う。
- **1人1匹のペットを所有している場合、オドズパネルが誤っている** → プレイヤーが取得できなくなった結果は、表示およびロールされたリストから削除され、共通のフィルタリングされたリストから再構築される。

## リソース

スクリプトのパスはスキルディレクトリに対して相対パスである

- `scripts/balance.luau`：経済データを変更または選択した際には、必ず(`--help`)を実行してください。レベルごとの価格、総額、収入、待機時間、再生成要件、倍率、待機時間、比率、オフライン最大値を表示します
- `scripts/economy_math.luau`：ModuleScriptにそのままコピーし、関数の引数を確認するためだけに読み込みます。式、`trySpend`、クリーンアップ処理、確率、`formatNumber`
- `scripts/test_economy_math.luau`：数式モジュールの変更後（失敗時には終了コード1を返す）に実行してください
- [references/formulas.md](references/formulas.md): 導出が必要または再誕待ち比率の式を求める場合に読み
- [references/server-patterns.md](references/server-patterns.md)：ハンドラを実装した際に読み込みます：設定レイアウト、収入ターン、購入上限、再誕、オフライン収入での修理読み込み、および支払いランダムアイテムのロール

## 関連 Skills

- `roblox-luau` — サービス、ModuleScripts、クライアント/サーバーの分離
- `roblox-networking` — 遠隔検証およびトークンバケットレート制限
- `roblox-datastores` — セッションの読み込みおよび保存をこのスキルが修復します
- `roblox-ui` — ショップ、アップグレード、および確率パネル
- `roblox-studio-workflow` — サーバーとクライアントのプレーテスト。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- スクリプトとテストはLune 0.11.1（13テスト）で通過；`references/formulas.md`に示された例は0.11.0で生成され、0.11.1の出力と一致している。
- クリエイターハブページおよびコミュニティ規範から要約された、有料ランダムアイテムのポリシー：
  - 購入前には、すべての結果とその実際の確率をパーセンテージで表示し、合計が正確に100%になるようにする。長さの多い小数は、最初の非ゼロ桁の下で4桁以上に丸められ、表示される合計が100%と一致しない可能性があることを記載する。
  - リストが表示しきれない場合、購入前に表示されている「Info」または「Details」というコントロールから開くべきであり、「(i)」アイコンだけでは不十分である
  - 運勢アップ、ピティシステムおよびその他の確率調整が適用される：購入前にその効果を数値で説明し、アクティブな状態での確率を表示する必要があります
  - プレイヤーが結果を1回だけ取得できる場合、そのプレイヤーの残り確率を更新する必要があります
  - すべての結果は購入者に利益をもたらす必要があり、結果が単に支払いを失うことはない
  - 有料パックまたは単一取引にランダムアイテムが含まれている場合、その取引全体が有料ランダムアイテムとみなされる
  - `ArePaidRandomItemsRestricted`：そのプレイヤーにリストされた処置を適用（無料取得可能なパス、公開された順序、期待値での直接購入、非表示、メッセージでブロック、または移動）。`IsPaidItemTradingAllowed`：falseのとき、そのプレイヤーは支払い結果の交換を実行できない。
  - コンテンツ成熟度調査書に支払い可能なランダムアイテムを明記する。スタジオのプレイヤーエミュレーター（テストメニュー）は、テストのため`ArePaidRandomItemsRestricted`と`IsPaidItemTradingAllowed`を切り替える。

出典：`https://create.roblox.com/docs/production/monetization/paid-random-items`、`https://about.roblox.com/community-standards#roblox-economy-paid-random-items`、`https://create.roblox.com/docs/reference/engine/classes/PolicyService`、`https://create.roblox.com/docs/reference/engine/datatypes/Random`、`https://create.roblox.com/docs/assistant/skills`、`https://github.com/lune-org/lune/releases`（0.1-11.1、2026-10-21）。
