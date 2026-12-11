<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# リプリケーションとRPCリファレンス(Godot 4.7)

`godot-multiplayer`の深さ補助。

コンテンツ：@rpcアノテーションの完全版 · MultiplayerSpawner · MultiplayerSynchronizer（リプリケーションモード、可視性）· SceneMultiplayer認証 · トランスファー方式のガイドライン · ディテイテッドサーバーのエクスポート · ミニマムなロビーフロー

## @rpc 注釈が全文に表示されている

```gdscript
@rpc(mode, sync, transfer_mode, transfer_channel)
```

デフォルト設定 — `@rpc` は `@rpc("authority", "call_remote", "reliable", 0)` と同等：

- **モード**: `"authority"`（マルチプレイヤーの権限を持つノードのみがリモートで呼び出せる）または`"any_peer"`（どのクライアントでも呼び出せる — プレイヤーの入力に必要）。
- **同期**: `"call_remote"`（ローカル／送信側のペアで実行されない）または`"call_local"`（ローカルでも実行される — ホストがプレイヤーの場合に使用）。
- **transfer_mode**: `"reliable"`（承認され、順序あり、遅い）、`"unreliable"`（送信後に無視、パケットが失われたり順序が崩れたりするが、頻繁な位置更新に適する）、または `"unreliable_ordered"`（遅いパケットを削除して順序を維持する）。
- **transfer_channel**: インターグルチャンネルインデックス；最初の3つの引数は順序に依存せず、チャンネルは4番目の引数でなければならないため、すべての3つの引数がチャンネルの前に与えられる必要がある。関連のないストリームをブロッキングしないように、別々のチャンネルを使用する。

メソッドの呼び出し形（`Callable`上で）：

```gdscript
my_method.rpc(args...)            # call on all peers (per mode/sync rules)
my_method.rpc_id(peer_id, args)   # call on one peer (1 = server)
multiplayer.get_remote_sender_id()  # inside the method: who invoked it
```

## MultiplayerSpawner

遠隔地にいる同業者が権威を放つシーンを自動で威信する。

1. `MultiplayerSpawner`ノードを追加し、その**スポウン・パス**をスポーンするインスタンスを保持する親に設定します。
2. その**オートスポーンリスト**にスポーン可能なシーンを追加します（コードでは`add_spawnable_scene()`）。
3. 権限を持つ側で、スポーンパス内のそのシーンのいずれかを`add_child()` — スポーン者により、名前が一致するクライアントにリプリケーションされる。カスタム設定の場合、`spawn_function`を割り当て（あなたの`data`を受け取り、ノードを返す）し、`spawner.spawn(data)`を呼び出し；`spawn()`エラーが`spawn_function`がない場合に発生する。

```gdscript
@onready var spawner: MultiplayerSpawner = $MultiplayerSpawner

func server_spawn_player(id: int) -> void:
    var p := preload("res://player.tscn").instantiate()
    p.name = str(id)                 # deterministic name = authority id
    $Players.add_child(p, true)      # true = readable, replicated name
```

## MultiplayerSynchronizer

選択したプロパティを権限から他のピアに複製し、各ネットワークのチェックマークを設定します。

- ノードの子として同期するために追加してください。 プロパティパスを追加する(e.g. `.:position`, `.:velocity`, `Sprite2D:modulate`相対的な `root_path`) 編集者の  **レプリケーション**パネル、またはコード付き  `SceneReplicationConfig.add_property()`設定を割り当てます  `replication_config`親の中で  `_enter_tree()`(in  `_ready()`スパーンコピーには遅すぎます。
- 各プロパティごとに：**スポーン**（ノードが生成されたときに1回送信）と、**リプレイク** モード：*常に*（信頼性なし、毎 `replication_interval` 回）、*変更時*（信頼性あり、毎 `delta_interval` 回チェックし、値が変更されたときにのみ送信）または *決して*。コードでは `SceneReplicationConfig.property_set_replication_mode()` を使用します。`property_set_sync` および `property_set_watch` は廃止されています。
- `replication_interval` / `delta_interval`（同期器上で）帯域幅を調整。
- ペアごとのデータに対する可視性フィルタリング。ペアが受信するノードは、すべてのフィルタが `true` **および** でそのペアがそのノードを可視としている場合に限る — `public_visibility`（デフォルト `true`) または `set_visibility_for(peer, true)`。したがって `set_visibility_for` は `public_visibility` がオフになるまで何もしない。
  ```gdscript
  sync.public_visibility = false                 # otherwise every peer still receives it
  sync.set_visibility_for(peer_id, true)
  sync.add_visibility_filter(func(peer): return _can_see(peer))
  sync.update_visibility()
  ```

権限を持つ側の値のみが送信され、リモートペアは読み取り専用の更新を受け取る。各プレイヤーの同期器がそのプレイヤーの状態をプッシュするように、ノードごとの権限を`_enter_tree()`で設定する。

## SceneMultiplayer認証

未認証のペアからRPCを保護するための組み込みハンドシェイクを使用する

```gdscript
# Both sides set auth_callback BEFORE assigning multiplayer_peer.
@onready var sm := multiplayer as SceneMultiplayer   # auth API lives on SceneMultiplayer

func setup_server_auth() -> void:
    sm.auth_timeout = 3.0
    sm.auth_callback = func(peer_id: int, data: PackedByteArray) -> void:
        var info: Variant = JSON.parse_string(data.get_string_from_utf8())
        if info is Dictionary and _valid(info):
            sm.complete_auth(peer_id)

func setup_client_auth() -> void:
    # The client needs an auth_callback too, or it skips the handshake entirely.
    sm.auth_callback = func(_peer_id: int, _data: PackedByteArray) -> void:
        pass                                 # read the server's reply here, if any
    sm.peer_authenticating.connect(func(peer_id: int) -> void:
        var payload := JSON.stringify({"token": _token}).to_utf8_buffer()
        sm.send_auth(peer_id, payload)
        sm.complete_auth(peer_id)            # the client must complete its side too
    )
```

`connected_to_server` / `peer_connected` は、双方が `complete_auth()` を呼び出したときにのみ1回だけ発火する。クライアントが呼び出さない場合、ハンドシェイクがタイムアウトし、`peer_authentication_failed` が発火する；クライアントが `auth_callback` を持たない場合、サーバーはデータを待つが、データが来ないため待機が続く。

## トランスファーモードのガイド

- **プレイヤー入力／コマンド** → 可靠（失われてはならない）。
- **位置／回転更新** → 可靠またはunreliable_orderedを`MultiplayerSynchronizer`（頻繁に発生し、最新値が優先）。
- **チャット／状態変更** → 可靠で、特定のチャンネル上で実行される可能性がある。

## 専用サーバーのエクスポート

サーバー用に **ヘッドレス** ビルド（GPU なし）をエクスポートします。詳細は `godot-export` を参照。リーグを調整し、サーバーをプレイヤーとしてカウントせず、最初に参加したクライアントがマッチを開始できるようにします。サーバー機能タグと `--headless` を使用して実行します。

## ミニマムなロビーフロー

1. ホスト: `create_server`; id 1 でキーを設定して `players` に自身を追加する。
2. `peer_connected(id)` において：その id にプレイヤー情報の送信を行う `rpc_id` を使用する。
3. 各ペアは他のペアを登録する (`@rpc("any_peer")` が `get_remote_sender_id()` を使用して関数を登録する)。
4. `peer_disconnected(id)` において：`players` から削除し、UI シグナルを発行する。
5. サーバーは RPC を使って `load_game(path)` (`@rpc("call_local","reliable")`) を開始し、すべてのペアが `change_scene_to_file` に参加するようにする。
