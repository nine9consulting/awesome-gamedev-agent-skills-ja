<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# シグナルとグループパターンの参照 (Godot 4.7)

`godot-signals-groups`の深さ補助。

内容：接続フラグ · bind と unbind · 型付き引数を持つカスタムシグナル · タイムアウトでシグナルを待つ · セーフに接続を解除 · グループ API · シグナルと直接呼び出しの違い · グローバルイベントバス（自動ロード）

## 接続フラグ

`Object.connect` / `Signal.connect` はフラグビットマスクを受け取る：

- `CONNECT_ONE_SHOT` — 1回の発行後に自動的に切断される。
- `CONNECT_DEFERRED` — コールバックはフレーム終了時（アイドル時）に実行される。物理演算中にツリーを変更する場合に有効。
- `CONNECT_PERSIST` — 接続はシーンに保存される（編集時に作成された接続）。
- `CONNECT_REFERENCE_COUNTED`複数の同一の接続が参照数としてカウントされるため、切断回数の一致する必要があります。
- `CONNECT_APPEND_SOURCE_OBJECT` (4.5+) — 発生元オブジェクトを最後の引数として追加するため、1つのハンドラが複数のエミッターを区別できる: `button.pressed.connect(_on_any_pressed, CONNECT_APPEND_SOURCE_OBJECT)` と `func _on_any_pressed(source: Button) -> void`.

```gdscript
sig.connect(cb, CONNECT_ONE_SHOT | CONNECT_DEFERRED)
```

## バインドとアンバインド

- `cb.bind(a, b)` — 呼び出された際に、引数リストの末尾に `a, b` を追加する.
- `cb.unbind(n)` — 最後の `n` シグナル引数を削除する。ハンドラがシグナルのペイロードを無視する場合に便利: `sig.connect(_refresh.unbind(sig_arg_count))`.

## タイプ付き引数を持つカスタムシグナル

```gdscript
signal stat_changed(stat_name: String, old_value: int, new_value: int)

var stats: Dictionary[String, int] = {}

func set_stat(stat: String, value: int) -> void:
    var old: int = stats.get(stat, 0)   # get() returns Variant, so type the variable
    stats[stat] = value
    stat_changed.emit(stat, old, value)
```

型付きパラメータはドキュメントとして機能し、編集器の接続ダイアログで引数名を表示する。`emit()` は宣言と一致をチェックせず、実際のハンドラ呼び出し時に引数数が不一致になるとエラーとなる.

## タイムアウトでシグナルを待つ

`await` には組み込みのタイムアウトが存在しない。タイムアウトを競合させるために、両方の処理が1つの補助シグナルを終了するようにし、その補助シグナルを待機する:

```gdscript
signal _race_finished(signal_won: bool)

## Returns true if `sig` fired within `seconds`, false on timeout.
func await_signal_or_timeout(sig: Signal, seconds: float) -> bool:
    var on_signal := func(..._args: Array) -> void: _race_finished.emit(true)
    var on_timeout := func() -> void: _race_finished.emit(false)
    var timer := get_tree().create_timer(seconds)
    sig.connect(on_signal, CONNECT_ONE_SHOT)
    timer.timeout.connect(on_timeout, CONNECT_ONE_SHOT)
    var won: bool = await _race_finished
    if sig.is_connected(on_signal):          # the loser is still connected
        sig.disconnect(on_signal)
    if timer.timeout.is_connected(on_timeout):
        timer.timeout.disconnect(on_timeout)
    return won

# Usage: if not await await_signal_or_timeout($Door.opened, 2.0): print("door stuck")
```

`..._args` のレストパラメータ (Godot 4.5+) により、1つの補助関数が任意の数の引数を持つシグナルを受け取ることができる。1つのノードごとに1つのレースを実行する。2つの重複する呼び出しは `_race_finished` を共有する.

ゲームプレイの大部分では、`animation_finished`、`timeout`、または`tween_finished` を直接待機する方が簡潔である.

## 安全に切断する

```gdscript
if sig.is_connected(cb):
    sig.disconnect(cb)
```

接続は、エミッターまたはCallableを所有するオブジェクトが解放されたときに自動的に削除される。**ラムダ** はスクリプトが作成したオブジェクトによって所有され、そのノードをキャプチャしているノードとは別である：キャプチャされたノードが解放された場合、ラムダは接続され続け、次のシグナル発火時にエラー（"インデックス0のラムダキャプチャが解放された"）を発生させる。各`func():`式は新たなCallableとなるため、`is_connected()` は繰り返しを検出できず、再接続ごとに呼び出しを積み重ねる。ラムダを変数に保持して接続を解除するか、リスナーにメソッドを接続する：

## グループ: 完全な API

```gdscript
add_to_group("saveable")                       # optional 2nd arg: persistent
remove_from_group("saveable")
is_in_group("saveable")
get_tree().get_nodes_in_group("saveable")      # Array[Node]
get_tree().get_first_node_in_group("player")   # first match or null
get_tree().call_group("enemies", "method", arg)
get_tree().set_group("enemies", "modulate", Color.RED)  # set a property on all
```

`call_group` にはフラグバリエーション (`call_group_flags`) があり、遅延または一時的な呼び出しに使える.

## シグナルと直接呼び出し — どちらを使うべきか

- **シグナル** エミッターが誰がリスナーであるかを知らず、関心を持たない場合（再利用可能なシーン、1対多数、UI と論理の分離）。
- **直接呼び出し**は、明確な所有者→所有された関係があり、結合が適切な場合（コントローラーが自ら作成したコンポーネントにメソッドを呼び出す）に使用する。シグナルを過剰に使用することで、密結合なコードに無駄な間接化をもたらす。

## グローバルイベントバス（自動ロード）

シーン間でイベントが渡される場合、自動ロードされたオブジェクトにシグナルを宣言し、任意のシーンから発行または接続する：

```gdscript
# Events.gd (autoload). Emit: Events.player_died.emit(). Listen: Events.player_died.connect(...)
extends Node
signal player_died
signal level_completed(level_id: int)
```
