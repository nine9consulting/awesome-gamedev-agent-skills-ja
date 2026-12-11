<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# RobloxDataStoresセッション、制限およびメタデータ

保存コードを出荷する前に、またはロールバックや複製アイテム、スロット制限のデバッグ時にこの内容を読みましょう。

コンテンツ：
- セッションロック（リーススケッチ付き）
- バージョニングとメタデータ
- 順序付きストア：完全なページネーション
- リクエスト予算とスロット制限
- 忘れられる権利(RTBF)
- オープンクラウド（ゲーム外アクセス）

## セッションロック

プレイヤーは一時的に2つのサーバーに存在する可能性があります（テレポート、再参加レースなど）。2つのサーバーが同じキーをロードし、その後保存する場合、書き込みが失われる可能性があります。セッションロックにより、一度に1つのサーバーがキーを所有するようになります：

1. 負荷に応じて、  `UpdateAsync`このサーバーのセッションIDとタイムスタンプでスタンプを押すためのキーは、ロック解除された場合、またはリース契約が期限切れになった場合に限ります。 リース期間を定期的保存間隔とシャットダウン時間より長くしてください。
2. ライブサーバーが所有している場合、バックオフを繰り返してリトライし、プレイヤーに明確なメッセージを表示して切断または読み取り専用にロードします。
3. 毎回保存時に、コールバック内でこのサーバーがキーを所有しているかを確認し、データとともにリースを更新し、所有権が失われた場合は書き込みをキャンセルします。退出時の最終保存と同時にロックを解放します。

```lua
local HttpService = game:GetService("HttpService")
local SESSION_ID = HttpService:GenerateGUID(false)  -- game.JobId is "" in Studio, so not unique
local LEASE_SECONDS = 600

local function claim(store, key): (boolean, any)
    local claimed, loaded = false, nil
    local ok, err = pcall(function()
        store:UpdateAsync(key, function(record)
            record = record or {}
            local lock = record.lock
            local now = os.time()
            claimed = false                       -- the callback can run more than once
            if lock and lock.owner ~= SESSION_ID and now - lock.at < LEASE_SECONDS then
                return nil                        -- someone else owns it: cancel the write
            end
            record.lock = { owner = SESSION_ID, at = now }
            claimed, loaded = true, record.data
            return record
        end)
    end)
    if not ok then warn("claim failed", key, err) end
    return ok and claimed, loaded
end

local function save(store, key, data, release: boolean)
    return pcall(function()
        store:UpdateAsync(key, function(record)
            if not record or not record.lock or record.lock.owner ~= SESSION_ID then
                return nil                        -- lost ownership: never write a stale snapshot
            end
            record.data = data
            record.lock = if release then nil else { owner = SESSION_ID, at = os.time() }
            return record
        end)
    end)
end
```

スケッチストア  `{ data = ..., lock = ... }`鍵で。 以前のキーは、単純なデータとして保存され、最初の請求で一度限りの移行が必要です。そのルールは、形を推測するのではなく、明示的に決定してください。

`UpdateAsync`正しいプリミティブです。なぜなら、そのコールバックは現在の値を参照するため、チェックアンドセットはリクエストごとに原子です。 検証されたオープンソースのプロファイルライブラリは、より多くのエッジケースがカバーされるという同じアイデアを実装しています。自分で作成する場合は、2台のサーバーでテレポートおよび高速接続ケースをテストしてください(Studioのテストモードとチームテストモードが実行中)  `TeleportAsync`出版をせずに同じ経験の中で、別の場所へ。

## バージョニングとメタデータ

レギュラー  `DataStore`キーはバージョン管理とメタデータをサポートしています。  `OrderedDataStore`しませんか( `DataStoreKeyInfo`いつもそうです  `nil`そこです)。

```lua
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("PlayerData")

-- Attach UserIds (for content tracking) and custom metadata on write.
local options = Instance.new("DataStoreSetOptions")
options:SetMetadata({ schema = 2, region = "eu" })
pcall(function()
    store:SetAsync(key, data, { player.UserId }, options)
end)

-- Read returns a second value, the DataStoreKeyInfo.
local ok, value, keyInfo = pcall(function() return store:GetAsync(key) end)
if ok and keyInfo then
    print(keyInfo.Version, keyInfo.CreatedTime, keyInfo.UpdatedTime)
    print(keyInfo:GetUserIds(), keyInfo:GetMetadata())
end
```

重要:メタデータを設定するとき、または UserIdsすべての書き込みで再供給する必要があります。そうでなければ、クリアされます。 で `UpdateAsync`コールバックは受け取ります  `(currentValue, keyInfo)`そして、再び戻ってくる `(newValue, userIds, metadata)`; 戻ります  `keyInfo:GetUserIds()`そして  `keyInfo:GetMetadata()`変更していないとき。 過去のバージョンをリストアップ  `ListVersionsAsync`そして、1つで取りましょう `GetVersionAsync`または、1つの電流を一度に取得する `GetVersionAtTimeAsync(key, unixMillis)`悪い書き方から立ち直るために。

データに併記された `schema`／バージョン番号により、古いセーブデータを **移行** できる：読み込み時に、もし `data.schema < CURRENT` なら、使用前にテーブルを前向きに変換する．

## 順序付きストア：完全なページネーション

```lua
local boards = DataStoreService:GetOrderedDataStore("Coins")
local ok, pages = pcall(function()
    return boards:GetSortedAsync(false, 50)   -- descending, page size 50
end)
if ok then
    while true do
        for rank, entry in ipairs(pages:GetCurrentPage()) do
            -- entry.key (the data key), entry.value (the number)
        end
        if pages.IsFinished then break end
        pages:AdvanceToNextPageAsync()        -- yields; wrap loops in pcall in production
    end
end
```

`GetSortedAsync(ascending, pageSize, minValue?, maxValue?)`— ページサイズ(1–100)はエントリ数を上限とします  `AdvanceToNextPageAsync`リクエストごとにフェッチします。 `minValue`/ `maxValue`整数でなければなりません。

ボード全体をパグせずに特定のプレイヤーのスコア(友達、パーティー)を表示するには、1つのリクエストで最大100個のキーを読み取ります `boards:BatchGetAsync(keys)`. 注文された店舗でのみサポートされており、以下の辞書を返します。 `key → { value = n }`鍵が不足しており、要求された各キーが注文された読み取り予算に対してカウントされます。

## リクエスト予算とスロット制限

現在の数値はSKILL.mdバージョンノートに記載されています。以下の設計規則はそれらに変化しません。

- リクエストは1分ごとに更新される2つの予算に依存しています。1つは全体の経験体験（同時接続ユーザー数に比例し、Open Cloudのトラフィックと共有）で、もう1つはサーバーごとに1つずつ（そのサーバー内のプレイヤー数に比例）です。`UpdateAsync`は読み取りおよび書き込みの両方の予算から支出します。
- 予算を超えると、リクエストはキューに並び（各キューは30個まで）、その後301〜306のエラーで失敗します。`DataStoreService:GetRequestBudgetForRequestType()`は現在のサーバーの余裕を表示し、`SetRateLimitForRequestType()`はサーバーの割り当てを変更します。
- ホットな共有キーは、経験体験予算に余裕がある場合でも、キーごとの通過量制限(`KeyThrottled`)に従って制限されます。読み取り中心の共有レコードは、不要なリクエストを削除した後、複数のキーに分散させます。
- エラーメッセージの名前は、どの予算が消費されたかを示しています：`...ExperienceThrottled`は共有経験予算、`...GameServerThrottled`はそのサーバーの制限またはキューが満杯であることを意味します。
- ストレージは、各キーの圧縮された最新バージョンを全体経験の範囲で測定され、廃止されたバージョンや削除されたキーはカウントされません。プレーンデータを保存してください。事前に圧縮することは、CPUのコストを追加します。
- ログアウト時、`BindToClose`、および定期的なタイマーで保存します。小さな変更を1回の書き込みにまとめてください。
- 書き込み失敗は、書き込みが適用されなかったことを意味しません。非イデム操作を再実行する前に、キャッシュなし読み取り(`DataStoreGetOptions.UseCache = false`)で確認してください（これは実際のリクエストを消費します）。

## 忘れられる権利(RTBF)

リクエストに応じてユーザーのデータを削除する責任があります。 自動化することをより望ましい  RTBF(2026年のベータ):そのままにしておく  `UserId`静的パターン内のストア名、スコープまたはキー(`Player_{UserId}`) 次に、各ストアまたはキーパターンの削除テンプレートを、クリエイターハブ → 構成 → データストアマネージャー → に追加します **RTBF削除**またはオープンクラウド構成を通じて  API(設定) `user_data_templates`;最大100個のテンプレート。 テンプレートが存在するまで、何も削除されません。 データの場合、テンプレートが一致できません(共有キー、静的パターンの外側のエントリ、データストア外のデータ)。消去する権利を持つWebhookを使用して、Open Cloudデータストアから削除してください API. プレイヤーが触れる店舗やキーのリストを削除完了させるように保管してください。

## オープンクラウド（ゲーム外アクセス）

Open Cloud DataStore API は、信頼できる外部ツールがスコープ付きAPIキーを使って同じストレージを読み書きできるようにします — 管理ダッシュボード、モデレーション、大量移行などに便利です。APIキーを秘密として扱い、クライアントまたはゲームコードに埋め込まないでください。
