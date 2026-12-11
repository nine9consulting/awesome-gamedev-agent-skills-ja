<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox DataStores

セッション間でデータを保持しつつ、削除や複製を回避する。すべての DataStore 呼び出しはサーバー `Script` からのネットワークリクエストであり、失敗したり、制限されたり、同じキーを書き込む別のサーバーと競合する可能性があります。

## 作業手順

1. **既存の永続化レイヤーを確認する** `DataStoreService`、`GetDataStore`、およびプロファイルやセッションライブラリを検索し、新しいコードを書く前に確認する。プロジェクトが既にそれを使っている場合は、それを拡張する。2つのシステムが同じキーを書くことが、ロールバックの最も一般的な原因である。
2. **スタディー用のテスト場所を使用する** スタディはプレイヤーと同じリアルタイムデータを読み書きする。別途公開されたテスト場所で、ファイル →経験設定 →セキュリティ →*スタジオアクセスを API サービスに有効化*を有効にし、無効の場合、リクエストは`StudioAccessToApisNotAllowed`で失敗する。
3. **キーを `UserId` で指定**、名前ではなく：`"Player_" .. player.UserId`。
4. **すべての呼び出しを `pcall` で保護**失敗に終わった *load*セッションを未読み込みの状態で表示し、保存を拒否します。そのため、デフォルトは実際のデータを上書きしません。
5. **`PlayerAdded` で読み込み、`PlayerRemoving` および `game:BindToClose` で保存** に加えて、定期的な保存（60～120秒ごと）が行われ、値の変更ごとに保存は行われない。
6. **`UpdateAsync` で書き込みを行い、セッション所有権を保持する** `UpdateAsync` は書き込む前に最新の値を読み込む；セッション所有権（`references/sessions-and-limits.md` において）は、古いスナップショットが新しい進行状況を上書きしないようにする。
7. **`OrderedDataStore` を数値ランキング用にのみ使用する**（ランキング）。
8. **報告する前に確認する。**下の静的チェックを実行し、すべてのヒットを修正してください。 その後、スタジオで  MCPサーバー接続  APIテスト場所でのアクセスと、ユーザーのアクセス  MCP権限 →  **データの保存と読み込み**そのゲームで有効になっているスコープ(`universe-datastores.objects:read`プラス  `:update`書き込みの場合は、エージェントがこれらを有効にすることはできません。再生、値の変更、停止、再度再生、およびキャッシュされていない読み取りで読み返す  `execute_luau`オン・ザ  `Server`データモデル。 A  `502 … Access    forbidden`エラーはスコープがオフであることを意味します。 なし MCPユーザーが参加、変更、退出、テスト場所への再参加、および再参加後に確認された値および出力警告を報告するよう依頼します。 レート制限動作には、実行モードではなく、チーム作成が必要です。

```bash
# Every DataStore call should sit inside pcall; this lists the lines to inspect by hand.
rg -n ":(GetAsync|SetAsync|UpdateAsync|IncrementAsync|RemoveAsync|GetSortedAsync)\(" src
rg -n "BindToClose" src        # expect at least one save-everyone handler
rg -n ":SetAsync\(" src        # each one on a player profile key needs a reason
```

## パターン

### 参加時に読み込み

```lua
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local store = DataStoreService:GetDataStore("PlayerData")

local DEFAULT = { Coins = 0, Level = 1 }

Players.PlayerAdded:Connect(function(player)
    local key = "Player_" .. player.UserId
    local ok, data = pcall(function()
        return store:GetAsync(key)
    end)
    if not ok then
        warn("Load failed for", player.UserId, data)  -- network failure, not a new player
        player:SetAttribute("DataLoaded", false)
        return
    end
    player:SetAttribute("DataLoaded", true)
    applyToLeaderstats(player, data or table.clone(DEFAULT))  -- nil means a genuinely new player
end)
```

### UpdateAsync で保存（セッション所有権は依然として必要）

このコールバックは `old` を無視しており、他のサーバーからの最新の進行状況を上書きする可能性がある。配信前に、`references/sessions-and-limits.md` のセッションチェックをコールバック内に追加するか、信頼できるプロファイルライブラリを使用する。

```lua
local function savePlayer(player)
    -- `~= true` also covers a player who left while GetAsync was still in flight.
    if player:GetAttribute("DataLoaded") ~= true then return end
    local key = "Player_" .. player.UserId
    local newData = gatherDataFor(player)    -- plain, JSON-serializable table

    local ok, err = pcall(function()
        store:UpdateAsync(key, function(old)
            -- Must not yield and may run more than once. Return nil to cancel the write
            -- when this session no longer owns the key.
            return newData
        end)
    end)
    if not ok then warn("Save failed for", player.UserId, err) end
end
```

### 離脱およびシャットダウン時に保存

```lua
Players.PlayerRemoving:Connect(savePlayer)

game:BindToClose(function()
    local players = Players:GetPlayers()
    local remaining = #players
    for _, player in players do
        task.spawn(function()
            savePlayer(player)
            remaining -= 1
        end)
    end
    while remaining > 0 do task.wait() end  -- the server waits at most 30 s in total
end)
```

### 安全に繰り返せる部分のみを再試行

```lua
local function withRetry(fn, attempts)
    attempts = attempts or 3
    for i = 1, attempts do
        local ok, result = pcall(fn)
        if ok then return true, result end
        if i < attempts then task.wait(2 ^ i + math.random()) end  -- jitter: servers don't retry in step
    end
    return false
end
```

書き込みが失敗したことは、書き込みが実行されなかったことを意味しない；サーバーは応答を漏らした可能性がある。`UpdateAsync` で全状態を書き込む操作を再実行しても問題ないが、`IncrementAsync` を再実行すると2回分のデータが追加される。結果が重要である場合は、再実行前にキャッシュされていない読み取り（`DataStoreGetOptions` と `UseCache = false`）で確認する。

### OrderedDataStore を使用したランクボード

```lua
local board = DataStoreService:GetOrderedDataStore("Coins")
pcall(function() board:SetAsync("Player_" .. player.UserId, coins) end)  -- on change, throttled

local ok, pages = pcall(function()
    return board:GetSortedAsync(false, 10)   -- false = descending, highest first
end)
if ok then
    for rank, entry in pages:GetCurrentPage() do
        print(rank, entry.key, entry.value)
    end
end
```

値は整数でなければならない。特定のプレイヤー（友達、パーティ）については、`BatchGetAsync(keys)` が1つのリクエストで最大100キーを読み取るようになっている。

## 注意事項

- **デフォルト値は実際のデータを上書きする** 読み込みに失敗した場合を「新規プレイヤー」と扱い、次回のセーブ時に進行状況が削除される。ゲートは「読み込み成功」に基づいてセーブを行う。
- **`SetAsync` がサーバー間で競合する。** テレポートまたは高速再接続中に、2つのサーバーが同じプレイヤーを保持できる。最後のブレイン書き込みが勝ち。`UpdateAsync`とセッション所有権を組み合わせる。
- **`UpdateAsync` コールバック内でyieldまたは副作用が発生する。** コールバックはyieldを許さず、Robloxがキーを最初に変更した場合に再実行されるため、アイテムの付与、リモートの発火、カウンターの増加などが2回起こる。コールが終了後に処理を行う。
- **`BindToClose` による保存が行われない。**シャットダウン時のサーバー内のプレイヤーは、前回の定期セース以降、すべてを失ってしまう。
- **`PlayerRemoving` 内のyield後にプレイヤーの読み取り。**2026年11月11日以降、サーバーは5秒後にプレイヤーを破壊した  `PlayerRemoving`ハンドラーが実行します。 初回の利回りの前に、節約した価値をすべて読んでください。
- **すべての変更に対して保存を行う** ロードの制限は、リクエストをキューに格納し、その後301〜306エラーで削除する。変更をコールド化し、タイマーおよび離脱時にセーブを行う。
- **古い読み取り値の問題** `GetAsync`は、最初の読み取り後に約4秒間キーをキャッシュするため、書き込み直後の直ちな再読み取りでは古い値が返される可能性がある。
- **シリアル化不可能な値** 保存されるのはJSONタイプのデータのみ：数値、文字列、ブール値、および文字列または順序付き数値キーを持つテーブル。まず`Vector3`、`CFrame`、`Color3`およびインスタンスをシンプルなテーブルに変換する。
- **メタデータおよびUserIdsが書き込み時にクリアされます。**一度キーにメタデータがあるか、または UserIdsすべての文章は、再びそれらを供給しなければならないか、あるいは削除される。
- **順序付きストアの場合、`DataStoreKeyInfo`はnilです。**バージョン設定やメタデータはありません。通常のデータを使用してください  `DataStore`必要なとき。
- **一時的な跨サーバー状態** マッチングおよびラウンドごとのデータは`MemoryStoreService`に属するべきであり、DataStoresには属すべきではない。

## リソース

- セーブコードを配布する前に、またはロールバック、複製、またはスロット制限のデバッグ時に`references/sessions-and-limits.md`を読み取ります：セッションロック、バージョニングおよびメタデータ、ページネーション、リクエスト予算、ストレージ制限、忘れられる権利、およびOpen Cloud。

## 関連 Skills

- `roblox-luau`：サービス、イベント、およびサーバー/クライアントモデル。
- `roblox-simulator-economy`：読み込まれた値の修復およびオフライン収益の処理。
- `save-systems`：エンジンに依存しないシリアル化、スロット、およびマイグレーション。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- 2026-07-29以降、ゲーム内およびOpen Cloudのリクエストは、各経験に対して1つのリクエストタイプごとの予算を共有しています：1分あたり300、さらにCCUごとの乗数（順序付きストアおよび標準ストアの場合、読み取り40、書き込み20、リスト2）。`UpdateAsync`は読み取りおよび書き込みの両方から消費されます。サーバーごとの上限は引き続き適用されます。
- 各経験に対するストレージ制限：1ライフタイムユーザーあたり500 MB＋1 MB、各キーの圧縮された最新バージョンをもとに測定されます。
- 各キーあたり：読み取り1分あたり約25 MB、書き込み1分あたり約4 MB。値のサイズ：4,194,304文字。キー、ストア、スコープ名：50文字。
- `BindToClose`ハンドラは合計30秒の時間を持ちます。スタジオのランモードは独自の低い静的制限を使用し、チーム作成時にテスト用のレート制限を確認してください。
- 2026年にデータストアにおける自動的な「忘れ去る権利」処理はベータ版でした。その状態を確認した上で信頼して使用してください。

ソース: `https://create.roblox.com/docs/cloud-services/data-stores`, `https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits`, `https://create.roblox.com/docs/reference/engine/classes/GlobalDataStore`, `https://create.roblox.com/docs/reference/engine/classes/DataModel` (BindToClose), `https://devforum.roblox.com/t/unifying-data-stores-open-cloud-and-game-apis-and-increasing-storage-limits/4739240`, `https://create.roblox.com/docs/studio/mcp-open-cloud`, `https://devforum.roblox.com/t/4975616`.
