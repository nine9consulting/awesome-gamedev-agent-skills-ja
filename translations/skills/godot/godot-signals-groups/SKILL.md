<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot シグナル & グループ (4.x)

シグナルを使ってノードを分離し、複数のノードに対して一度に動作を実行するようにし、シーン間のハードコーディングされた参照を避けます。**Godot 4.7** をターゲットとしています（バージョンノートを参照）。

## 使いどころ

- ノードは「何かが起きた」と発表しなければならない（プレイヤーが死亡、アイテムを取得、ウェーブがクリアなど）が、そのリスナーへの参照を保持しない必要がある。
- 一カテゴリのノードが一つの呼び出し（「すべての敵を一時停止」、「すべてのチェックポイントを保存」）を必要とする。

***否定* を使用する場合：** 一般的な GDScript 文法 → `godot-gdscript`; シーン構造および自動ロード登録 → `godot-nodes-scenes`.

## コアワークフロー

1. **方向を決定する。** 子またはサブシーン*発行する*を上位に配置する。親は*接続する*となる。子は再利用可能であり、誰がリスニングしているかを知らぬ。自ら所有する子に呼び出すのは、単純なメソッド呼び出しであり、シグナルではない。
2. **タイプのシグナルを宣言する** がエミッターにあり、`emit()` が正確に宣言された引数と一致している。
3. **Callableで接続する** (`sig.connect(_on_sig)`). `CONNECT_ONE_SHOT` を使用して一時的に発火し、`bind()` を使って追加のコンテキストを渡す。
4. **エディタの接続とグループは`.tscn`においてプレーンテキストである**なので、Nodeドックを使わずに読み書きできます：

   ```ini
   [node name="Goblin" type="CharacterBody2D" parent="Enemies" groups=["enemies"]]

   [connection signal="pressed" from="UI/StartButton" to="." method="_on_start_pressed"]
   ```

   `from`/`to` はシーンルートに対して相対パスであり、`method` は `to` ノードのスクリプト上に存在しなければならない
5. **複数ノードへのブロードキャストにはグループを使用する**: `add_to_group()`、その後 `get_tree().call_group(...)` または `get_nodes_in_group(...)` を繰り返す。
6. **シーン間イベントの場合、自動ロードにシグナルを設定する** (イベントバス、参照を参照)。
7. **終了前に確認する必要があります**
   - もし `.tscn` の接続を編集した場合は、`godot-nodes-scenes` スキルの `scripts/check_godot_project.py <project-dir>` を実行してください。その結果、`[connection]` 個のエントリが `from` / `to` ノードが存在しないと報告されます。メソッド名はチェックされず、Godot が欠落した場合でも報告しません（注意点を参照）。
   - 実行時における接続の確認はヘッドレステスト（パターン4）で行い、あるいはシーンをスモーク実行しログから検索する：

     ```bash
     godot --headless --path . --fixed-fps 60 --quit-after 300 --scene res://level.tscn > run.log 2>&1
     grep -nE "^ *(SCRIPT ERROR|ERROR):" run.log   # signal errors print as ERROR: lines
     ```

     Godot バイナリ（`godot`、`godot4`、または `$GODOT_BIN`）が存在しない場合は、ユーザーに実行を依頼し、`run.log` を貼り付けます。

## パターン

### 1. 上流へ発行し、親から接続する

```gdscript
# coin.gd (reusable pickup; knows nothing about the player or HUD)
extends Area2D
signal collected(value: int)

func _ready() -> void:
    body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node2D) -> void:
    if body.is_in_group("player"):
        collected.emit(10)
        queue_free()
```

```gdscript
# level.gd (the parent wires coins to game state)
func _ready() -> void:
    for coin in get_tree().get_nodes_in_group("coins"):
        coin.collected.connect(_on_coin_collected)

func _on_coin_collected(value: int) -> void:
    GameState.add_score(value)
```

### 2. 一時的なかつ引数を束縛した呼び出し

```gdscript
func _ready() -> void:
    $Door.opened.connect(_on_door_opened, CONNECT_ONE_SHOT)   # auto-disconnects
    # bind() appends its arguments after the signal's own arguments.
    $RedButton.pressed.connect(_on_button.bind("red"))

func _on_button(color: String) -> void:
    print("Pressed the %s button" % color)
```

### 3. グループ：複数ノードにブロードキャストする

```gdscript
func pause_all_enemies() -> void:
    get_tree().call_group("enemies", "set_paused", true)   # skips nodes without the method
```

### 4. シグナルがハンドラに一度だけ到達することを確認するヘッドレステスト

```gdscript
# res://tests/test_signals.gd
extends SceneTree

func _initialize() -> void:
    var level: Node = load("res://level.tscn").instantiate()
    root.add_child(level)                          # parent _ready() connects the coins
    await process_frame
    var coin: Node = get_first_node_in_group("coins")
    var failed := 0
    if coin == null or coin.collected.get_connections().size() != 1:
        failed += 1
        push_error("coin.collected should have exactly one connection")
    print("Results: %d failed" % failed)
    quit(1 if failed > 0 else 0)
```

`godot --headless --path . --script res://tests/test_signals.gd` で実行し、終了コードを読み取ります。ハンドラーの影響を確認するには、テスト中にシグナルを発行し、その状態が変化すべきことをアサートします。

## 注意事項

- **3.xのconnect署名は消滅した** `connect("died", self, "_on_died")` → `died.connect(_on_died)`. `Object.connect("died", Callable(self, "_on_died"))` はまだ機能するが、メソッド名の文字列形式は機能しない。`died.emit()` を `emit_signal("died")` に優先する：誤ったシグナル名はパースエラーとなり、実行時エラーにはならない。
- **同じメソッドを2回接続する** が "シグナル '...' に既に指定されたコールラブルが接続されている" と表示し、1つの接続を維持する。新しいラムダを毎回作成すると *異なる* コールラブルとなり、静黙的にスタックされ、ハンドラが接続ごとに1回だけ実行される。ラムダを変数に保持するか、`if not sig.is_connected(cb):` で保護する。
- **ラムダ関数は、キャプチャするノードを越えて存在する** Godot はエミッターまたはコールラブルの所有者を解放した際に接続を削除するが、ラムダはそのラムダを作成したスクリプトに属しているため、後に解放されるノードをキャプチャするラムダは引き続き実行され、エラーを引き起こす。ラムダをメソッドとして接続するか、保存されたラムの接続を自分で解除する。
- **引数の不一致はエミット時において失敗する** `emit()` は引数を `signal` の宣言と検証しない。異なる数の引数を持つハンドラは "エミッターからの呼び出しエラー：メソッドがN引数を期待している" とログ出力する。型付きパラメータを宣言し、正確にそれらを発行する。
- **グループは SceneTree にグローバルに存在します。** はシーンごとにではなく、2つのレベルが同じグループ名を使用する場合、そのメンバーは共有される。名前空間名が重要であれば、それを使う。
- **`call_group` はメソッドを持たないノードを無視します。** はタイプミスが静かに失敗するようにする。契約が重要であれば、タイプ付きシグナルを優先する。
- **メソッドが存在しない `[connection]` は静かに失敗します。**: シーンが読み込まれ、接続が確立され、発行時にエラーが出ないため、チェックツールや煙実行もそれを検出しない。各`method=`を`func`と`to`ノードのスクリプトに照らし合わせるか、ヘッドレステストでインスタンス化されたシーン内のノードに死んでいる入力接続がないことをアサートする：各`n`について、`[scene] + scene.find_children("*", "", true, false)`内の各`c`を`n.get_incoming_connections()`で`not c.callable.is_valid()`が成立する場合を数える。
- **物理演算中にツリーを変更するハンドラ** ("クエリのフラッシュ" エラー) → `CONNECT_DEFERRED` または `call_deferred` で変更を接続する。

## 参考資料

- 読む  `references/signal-patterns.md`接続フラグがすべて必要なとき、 `unbind()`タイムアウト、安全な切断、そして満員の生涯にわたるメッセージを待ちながら、全グループ APIオートロードイベントバス、または信号対直接通話の判定。

## 関連 Skills

- `godot-gdscript` によるシグナルと `await` の文法。
- `godot-nodes-scenes` による自動ロードのグローバルイベントバスおよびチェック機能。
- `godot-gdscript-headless-testing` を使用してパターン4を CI に保持します。
- `game-ai` がイベントを駆動および消費するための状態マシンに使用されます。

## バージョンに関する注意

2026-11-03 まで確認済み。Godot 4.7.2-stable（2026-08-18 にリリース）に対応。

- 変長引数 (`..._args`) は、参照のタイムアウトヘルパーで使用されており、GDScript 4.5 から存在します。
- 「既に接続済み」と「メソッドに N 個の引数を期待しています」というメッセージは、4.7.2 の `object.cpp` および `variant.cpp` と一致します。

ソース：[object.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/core/object/object.cpp)、[variant.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/core/variant/variant.cpp)、[シグナル @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/Signal.xml)、[シグナルの使用](https://docs.godotengine.org/en/stable/getting_started/step_by_step/signals.html)。
