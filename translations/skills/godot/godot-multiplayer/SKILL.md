<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot マルチプレイ (4.x ハイレベル)

ペア間を接続し、`@rpc` を使用して関数をリモートで呼び出し、権限を割り当て、状態を再現する `MultiplayerSpawner` / `MultiplayerSynchronizer` を使用します。**Godot 4.7** に ENet を使用（バージョンノートを参照）。すべてのクライアント入力を信頼せず、サーバーが権限を持つようにします。

## 使いどころ

- ENetを介したホスト／参加、RPCの送受信、ノードごとの権限の割り当て、またはペア間でのノードの自動スポーン／同期

***否定* を使用する場合：** ローカルスプリットスクリーン（ネットワークなし）；原始的な TCP / UDP / WebSocket プロトコルの実装（`PacketPeer`）；HTTP 要求；Roblox → `roblox-networking`；永続性 → `save-systems`。

## コアワークフロー

1. **ペアを生成する** (`ENetMultiplayerPeer`), `create_server(port, max_clients)` または `create_client(address, port)` を呼び出し、返された `Error` を確認し、それを `multiplayer.multiplayer_peer` に代入する。サーバー側の ID は常に `1` であり、クライアントはランダムな正の ID を取得する。
2. **接続シグナルを処理する** が `multiplayer` に適用される：`peer_connected(id)`, `peer_disconnected(id)`, `connected_to_server`, `connection_failed`, `server_disconnected`。それぞれを出力し、スモークテスト（ステップ8）がその行を読み取る。
3. **RPCを定義する** が `@rpc(...)` とし、そのメソッドの `Callable` に `rpc()`（すべてのペア）または `rpc_id(peer_id)`（1つのペア）に呼び出す。内部で `multiplayer.get_remote_sender_id()` が送信元を示す。
4. **RPC を同じに保つ** がスクリプトを実行するすべてのビルドで実行：Godot はスクリプトのすべての `@rpc` メソッドの名前をチェックし、一致しない場合に、関連のない RPC を名前で示すエラーを出力します。
5. **権限を割り当てる** がノードごとに `set_multiplayer_authority(id)` を持つ；ゲートの入力と移動は `is_multiplayer_authority()` に設定する。
6. **状態を再現する** が `MultiplayerSpawner`（クライアントにシーンをインスタンス化）および `MultiplayerSynchronizer`（選択されたプロパティを同期）を行う。どちらもコードで設定可能（パターン4）なので、再現ドックのクリックは不要。
7. **サーバーで検証する** クライアントが意図を送信し、サーバーがそれを確認し、結果をブロードキャストする。
8. **完了する前に2つのヘッドレスインスタンスで確認する** ゲームホストまたはコマンドライン引数から参加する（パターン5）後：

   ```bash
   timeout 20 godot --headless --path . -- --host > server.log 2>&1 &
   sleep 2
   timeout 15 godot --headless --path . -- --join 127.0.0.1 > client.log 2>&1
   wait
   grep -nE "^ *(SCRIPT ERROR|ERROR):" server.log client.log   # no output = pass
   grep -n "connected" server.log client.log                   # your step-2 prints
   ```

   パスとは、両方のログにハンドシェイクの出力が表示され、エラーログが表示されない状態（RPC "許可されていない"、チェックサムエラーおよび"ノード未見"エラーはすべて`ERROR:`として表示）である。Godotバイナリ（`godot`、`godot4`、`$GODOT_BIN`）がない場合、ユーザーにこれらの行を実行させ、両方のログを貼り付けてもらう。ゲームプレイの体験はまだ人間の介入が必要である：ユーザーに2つ以上のウィンドウを開始（エディタメニュー Debug > Customize Run Instances...）してもらい、どの部分でズレが発生したかを報告してもらう。

## パターン

### 1. ホストまたは参加 (ENet)

```gdscript
const PORT := 7000
const MAX_PLAYERS := 8

func host() -> void:
    var peer := ENetMultiplayerPeer.new()
    var err := peer.create_server(PORT, MAX_PLAYERS)
    if err != OK:
        push_error("Cannot host: %s" % error_string(err)); return
    multiplayer.multiplayer_peer = peer
    multiplayer.peer_connected.connect(func(id: int): print("peer_connected ", id))

func join(address := "127.0.0.1") -> void:
    var peer := ENetMultiplayerPeer.new()
    var err := peer.create_client(address, PORT)
    if err != OK:
        push_error("Cannot join: %s" % error_string(err)); return
    multiplayer.multiplayer_peer = peer
    multiplayer.connected_to_server.connect(func(): print("connected_to_server"))

func leave() -> void:
    multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
```

### 2. RPCs: クライアントがサーバーに入力を送信 (any_peer, call_local)

このスクリプトは所有クライアントが権限を持つプレイヤーのアバターに配置されており（パターン3）、サーバーはそのノードの権限を *否定* しています。このようなノードに対してサーバーからクライアントへ送信される RPC は `"any_peer"` でなければならず、送信元がサーバーであることを確認する必要があります。

```gdscript
func _unhandled_input(event: InputEvent) -> void:
    if event.is_action_pressed("fire") and is_multiplayer_authority():
        request_fire.rpc_id(1)          # send only to the server (id 1)

# Clients may call this; it runs on the server (and locally if server is a player).
@rpc("any_peer", "call_local", "reliable")
func request_fire() -> void:
    if not multiplayer.is_server():     # ignore copies relayed to other clients
        return
    var sender := multiplayer.get_remote_sender_id()
    if not _can_fire(sender):           # server-side validation
        return
    spawn_projectile.rpc(sender)        # tell everyone to spawn it

# "authority" here would make clients reject the server's call (the client is the
# authority), so accept any peer and keep only calls that come from the server.
@rpc("any_peer", "call_local", "reliable")
func spawn_projectile(owner_id: int) -> void:
    if multiplayer.get_remote_sender_id() != 1:
        return
    _do_spawn(owner_id)
```

### 3. ノードごとの権限（各プレイヤーが自らのアバターを制御）

```gdscript
extends CharacterBody2D

func _enter_tree() -> void:
    # The node name is the owning peer's id; that peer is the authority.
    # Set it here, not in _ready(): a MultiplayerSpawner applies spawn data
    # before _ready() runs.
    set_multiplayer_authority(name.to_int())

func _physics_process(delta: float) -> void:
    if not is_multiplayer_authority():
        return                          # only the owner reads input & moves
    velocity = Input.get_vector("left", "right", "up", "down") * 200.0
    move_and_slide()
```

### 4. MultiplayerSynchronizer はコードから設定される

```gdscript
func _enter_tree() -> void:
    # Before the synchronizer enters the tree, so spawned copies get the config.
    # Paths are relative to sync.root_path (default "..", the synchronizer's parent).
    var sync: MultiplayerSynchronizer = $MultiplayerSynchronizer
    var config := SceneReplicationConfig.new()
    config.add_property(^".:position")
    config.property_set_replication_mode(^".:position",
        SceneReplicationConfig.REPLICATION_MODE_ALWAYS)    # unreliable, every interval
    config.add_property(^".:health")
    config.property_set_replication_mode(^".:health",
        SceneReplicationConfig.REPLICATION_MODE_ON_CHANGE) # reliable, only when changed
    sync.replication_config = config
```

パターン3ではこれは同じ `_enter_tree()` です。各クライアントの視認性 (`public_visibility`, `set_visibility_for`) は参照に記載されています。

### 5. コマンドラインからホストまたは参加（煙テスト用)

```gdscript
func _ready() -> void:
    var args := OS.get_cmdline_user_args()   # only the arguments after `--`
    if "--host" in args:
        host()
    elif "--join" in args:
        var i := args.find("--join")
        join(args[i + 1] if i + 1 < args.size() else "127.0.0.1")
```

## 注意事項

- **RPC のチェックサム。**すべて  `@rpc`スクリプト内のメソッドは、クライアントおよびサーバービルド上に存在しなければなりません。 *使われていないものも含む*:  Godotチェックサムズ  RPCメソッド名とプリント  `The rpc node checksum   failed`不一致について。 注釈、引数名、およびカウントはチェックされないため、異なる  `@rpc(...)`ラインは報告されず、各側がそれぞれ独自の設定を適用します。 注釈を同一に維持するように、1つのスクリプトを共有してください。
- **デフォルトの `@rpc` は `"authority"` です。**他のピアからの通話は、モードがない限り取り下げららされます `"any_peer"`. 追加  `"call_local"`ホストがプレイヤーであるとき。
- **`RPC 'x' is not allowed on node ... from: 1. Mode is "authority"`** → サーバーが、クライアントが所有するノードに対して`"authority"` RPCを呼び出しました。"Authority"とは、そのノードの権限を指し、サーバーの権限ではありません。`"any_peer"`と`get_remote_sender_id() == 1`のチェックを用いる、またはサーバーが所有するノード（e.g。ゲームマネージャー）にサーバー側のRPCを移動してください。
- **NodePaths はすべてのクライアント間で一致しなければなりません。**RPCルーティングはノードパスを使用します。どこでも同じ名前を持つスペイン(`MultiplayerSpawner`または  `add_child(node, true)`設定後 `name`)
- **クライアントが `... unable to process the pending spawn since it has no network ID` または `Condition "!node || !sync->get_replication_config_ptr()" is true` を出力する**→ スパーノードは、その権限または同期ノードを設定する  `replication_config`で `_ready()`. 両方をセットしてください  `_enter_tree()`(パターン3および4)。
- **クライアントに頼る**クライアントに、権威ある状態(健康状態、立場、ヒット)を直接設定させてはいけません。 意図を送信し、サーバー上で検証し、その後ブロードキャストします。
- **RPCはノードに存在し、シンプルなデータを運ぶ** `@rpc` は `Node` から派生したクラスにのみ適用され、`Resource`/`RefCounted` には適用されず、オブジェクトやコールラブルはシリアライズされません。整数、文字列、配列、辞書、パッケージ配列を送信してください。
- **ペアをリセットして切断**: `multiplayer.multiplayer_peer =   OfflineMultiplayerPeer.new()`.
- **ポートが既に使用中** を煙テストで実行 → 前のサーバーがまだ実行中です；`timeout` ワッパーがそれを終了するか、別のポートを選択してください。
- **Android のエクスポートには INTERNET の権限が必要です**エクスポートプリセット、またはすべてのネットワークがブロックされます。

## 参考資料

- 読む  `references/replication-and-rpc.md`必要なとき、あなたはその人を完全に  `@rpc`引数ルール  `MultiplayerSpawner`習慣を使って `spawn_function`同期可視化フィルター  `SceneMultiplayer`認証、転送モードの選択、またはロビーの骨格。

## 関連 Skills

- `godot-nodes-scenes` を使用してスパーンされ、同期されるシーンをインスタンス化する
- `godot-signals-groups` を使用して接続信号とイベントフローを管理します。
- `godot-export` を使用してヘッドレス専用サーバーのビルドを実現します。
- `godot-gdscript-headless-testing` を使用してサーバーロジックテストを CI に保持します。

## バージョンに関する注意

2026-11-03 まで確認済み。Godot 4.7.2-stable（2026-08-18 にリリース）に対応。

- `SceneReplicationConfig.property_set_sync` / `property_set_watch` は廃止されています。`property_set_replication_mode()` を使用してください。
- `MultiplayerSynchronizer.public_visibility` はデフォルトで `true` に設定されています。`MultiplayerSpawner.spawn()` は `spawn_function` を指定しないとエラーになります。

ソース：[SceneReplicationConfig @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/modules/multiplayer/doc_classes/SceneReplicationConfig.xml)、[ENetMultiplayerPeer @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/modules/enet/doc_classes/ENetMultiplayerPeer.xml)、[OS.get_cmdline_user_args @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/OS.xml)、[ハイレベルマルチプレイ](https://docs.godotengine.org/en/stable/tutorials/networking/high_level_multiplayer.html)。
