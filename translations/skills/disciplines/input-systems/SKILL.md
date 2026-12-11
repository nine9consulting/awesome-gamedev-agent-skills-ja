<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 入力システム

プレイに使用されるアクションの名前が **アクション** (`jump`, `attack`, `move`）であり、キーボード、ボタン、タッチからの入力のバインディングはデータである。リバインディング、マルチデバイスサポート、そして大多数の入力アクセシビリティは、その一つのインデックス化によって自然に得られる。このスキルは Godot 4.7 のコードによるエンジン非依存アーキテクチャである。エンジン自体の入力資産については `unity-input-system` または `unreal-enhanced-input` を使用し、Godot の `InputMap` についてはここに記載されている。

## 使いどころ

- 入力レイヤーの設計：アクション、デバイスごとのバインディング、デバイス検出およびプロンプト.
- スティック処理：デッドゾーン、応答曲線、感度.
- 離散的な押下のバッファリング（回復中の攻撃、回避、コマボリンク、メニュー確認）.
- 再バインディング画面（衝突処理、保存されたバインディング、デフォルトに戻す）.
- アクセシブルなコントロール：完全なリマップ、トグル対応／ホールド、必須チェーンなし、調整可能なウィンドウ.

**このスキルではない：** コイオットタイム、ジャンプバッファリングおよび可変ジャンプ高さは `platformer` に属し、ジャンプコントローラーを所有する。ヒットストップおよびバッファと相互作用する他の要素は `game-feel` である。バインディングファイルの書き出しは `save-systems` である。メニューのフォーカスとナビゲーションルールは `game-ui-ux` である。

## コアワークフロー

1. **編集前にインベントリ.** が存在するアクションをリストアップする（Godot：`project.godot` の `[input]` セクション；Unity：`.inputactions` ファイル；Unreal：`IA_`/`IMC_` アセット）そして、プレイヤー入力の原始的な読み取り（`is_key_pressed`, `KEY_`, `Input.GetKey`）を grep で検索する。原始的な読み取りは最初に置き換えるべきものである。
2. **アクションを意図に従って名前を付ける** はキーバインディングではなく、それぞれにキーボードとゲームパッドのバインディングを割り当てる。タッチは同じアクションを経由する。
3. **読み取りを行動に一致させる** エッジ（このフレームまたはターンで押された）は離散的な動作に用いられ、保持または軸入力は連続的な動作に用いられる。
4. **アナログ入力のフィルタリング** に径方向のデッドゾーンと別途の反応曲線を設定する。
5. **ディスクリートな押下のバッファリング** が法的許容前に到達するもので、ゲーム時間で測定され、発射時に消費される。
6. **リバインディング：** は次の入力を受け取り、物理キーをバインドし、衝突や競合を拒否または交換し、保存し、デフォルトへのリセットを提供する。常にパーズメニューへの戻り方を保持し、その操作を解約できないようにする。
7. **自分で確認し、デバイステストを要求する**（以下「確認」を参照）。

## パターン

### 1. 原始キーではなく行動；エッジ対保持

```gdscript
if Input.is_action_just_pressed("jump"):      # edge: true on the press frame or tick only
    try_jump()
var dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
# get_vector applies a radial deadzone, rescales past it and caps length at 1,
# so diagonals are not faster. Use get_axis for a single axis.
# WRONG: Input.is_key_pressed(KEY_SPACE): unrebindable, keyboard-only, and a held
# check, so jump re-fires every frame.
```

エンジン相当：Unity Input System `InputAction` およびアクションマップ；Unreal Enhanced Input アクションに加えてマッピングコンテキスト。

### 2. アナログのデッドゾーンと感度

```gdscript
# Raw sticks never rest at exactly zero. Apply a RADIAL deadzone (on the vector
# length), not per-axis, so diagonals aren't clipped into the axes.
func apply_deadzone(stick: Vector2, dead := 0.2, curve := 1.0) -> Vector2:
    # dead == 1 cannot be rescaled; report invalid settings before stopping movement.
    if not (dead >= 0.0 and dead < 1.0 and curve > 0.0):
        push_error("apply_deadzone requires 0 <= dead < 1 and curve > 0.")
        return Vector2.ZERO
    var mag := stick.length()
    if mag <= dead:
        return Vector2.ZERO                      # inside deadzone -> no movement
    # Rescale so motion ramps from 0 at the edge of the deadzone, not from `dead`.
    var scaled := minf((mag - dead) / (1.0 - dead), 1.0)  # some pads report > 1 on diagonals
    return stick / mag * pow(scaled, curve)      # curve > 1 = finer aim near center
# WRONG: clamping each axis separately — it carves a square hole and snaps to axes.
```

反応曲線（指数）は感度（結果へのゲイン、通常はカメラの回転速度）と分離し、それぞれ設定に公開する。不正な設定はエラーを報告し、移動量を0として返す。Godot の `get_vector` はすでにこのデッドゾーンとリスケーリングを実行しており、4つのアクションのデッドゾーンの平均（各アクションのデフォルト値は0.2）を使用しているが、指定があればそれを使う。

### 3. ディスクリートな押下に対する行動バッファ

```gdscript
# action_buffer.gd: remember discrete presses briefly so an early press still fires.
extends RefCounted

var window := 0.15                        # seconds; 0.1-0.2 suits attacks and dodges
var _pressed_at := {}                     # action -> game time of its latest press

func press(action: StringName, now: float) -> void:
    _pressed_at[action] = now

func consume(action: StringName, now: float) -> bool:
    if not _pressed_at.has(action) or now - _pressed_at[action] > window:
        return false
    _pressed_at.erase(action)             # one press fires one action
    return true

func clear() -> void:                     # on death, pause, cutscene, scene change
    _pressed_at.clear()
```

入力読み取り (`if Input.is_action_just_pressed("attack"): buffer.press(&"attack", clock)`) を受け取り、アクションが合法になるタイミング（たとえば攻撃回復後の最初のフレーム）で `consume` を呼び出す。`clock` は `_physics_process` におけるゲーム時間の進み方であり、一時停止やヒットストップ中はウィンドウがフリーズする。同じタイクで2つのバッファリングされたアクションが合法になる場合、辞書順ではなく固定優先順位で選択する。ジャンプバッファリングおよびコイートタイムは同じ考えを用いているが、`platformer` に属する。

### 4. 冲突検出付きのリバインディング

```gdscript
# Godot 4.7. Capture the next physical input, reject conflicts, then persist.
var _waiting_for: StringName = &""               # set by the "press a key for Jump" button

func _unhandled_input(event: InputEvent) -> void:
    if _waiting_for != &"" and _is_bindable(event):
        get_viewport().set_input_as_handled()
        if not rebind(_waiting_for, event):
            show_conflict_warning(event)         # offer swap or cancel
        _waiting_for = &""

func _is_bindable(e: InputEvent) -> bool:
    if e is InputEventKey or e is InputEventJoypadButton or e is InputEventMouseButton:
        return e.pressed and not e.is_echo()     # ignore releases and key repeat
    return e is InputEventJoypadMotion and absf(e.axis_value) > 0.5  # ignore stick noise

func rebind(action: StringName, captured: InputEvent) -> bool:
    var event := _to_binding(captured)
    for other in InputMap.get_actions():
        if other != action and not String(other).begins_with("ui_") \
                and InputMap.action_has_event(other, event):
            return false                         # already used -> let UI warn/swap
    for old in InputMap.action_get_events(action):
        if old.get_class() == event.get_class():  # replace only this device kind's binding
            InputMap.action_erase_event(action, old)
    InputMap.action_add_event(action, event)
    save_bindings()                              # persist (see save-systems)
    return true

func _to_binding(e: InputEvent) -> InputEvent:
    if e is InputEventKey:                       # bind the physical key, not the layout's letter
        var k := InputEventKey.new()
        k.physical_keycode = e.physical_keycode
        return k
    var b := e.duplicate() as InputEvent
    b.device = -1                                # all devices: a pad binding must not stick to pad 0
    if b is InputEventJoypadMotion:
        b.axis_value = signf(b.axis_value)       # keep the direction only
    return b
```

キーボードバインディングは `physical_keycode` を使用し、`keycode` を0に保ち、これにより Godot がキーの位置に一致し、WASD が AZERTY またはドヴォラクで動的に保持される。プレイヤー自身のラベルを `DisplayServer.keyboard_get_label_from_physical` で表示する。デフォルトに戻すには `InputMap.load_from_project_settings()` を使用する。Unity：`PerformInteractiveRebinding()` および `SaveBindingOverridesAsJson()`/`LoadBindingOverridesFromJson()`。Unreal：Enhanced Input ユーザー設定にプレイヤー可マッピングキーを含む。

### 5. バインディングの確認（ヘッドレス、問題発生時に1を終了）

```gdscript
# tools/audit_bindings.gd: godot --headless --path . --script res://tools/audit_bindings.gd
extends SceneTree

const KEYBOARD_ONLY := [&"toggle_console"]   # actions allowed to have no gamepad binding

func _initialize() -> void:
    var problems := PackedStringArray()
    var actions := InputMap.get_actions().filter(func(a): return not String(a).begins_with("ui_"))
    for i in actions.size():
        var action: StringName = actions[i]
        var events := InputMap.action_get_events(action)
        if not events.any(func(e): return e is InputEventKey or e is InputEventMouseButton):
            problems.append("%s: no keyboard or mouse binding" % action)
        if action not in KEYBOARD_ONLY and not events.any(
                func(e): return e is InputEventJoypadButton or e is InputEventJoypadMotion):
            problems.append("%s: no gamepad binding" % action)
        for other in actions.slice(i + 1):
            for e in events:
                for o in InputMap.action_get_events(other):
                    if e.is_match(o, true):       # exact: axis direction and modifiers count
                        problems.append("%s and %s share %s" % [action, other, e.as_text()])
    for p in problems:
        printerr("BINDING: ", p)
    print("Checked %d actions, %d problems" % [actions.size(), problems.size()])
    quit(1 if problems.size() > 0 else 0)
```

プロジェクトの `[input]` セクションを読み取る。正確な一致が重要である：デフォルトの緩和マッチングでは、1つのスティック軸の2方向の `move_left` および `move_right` が衝突とみなされる。同時にアクティブにならない2つのアクション（メニュー操作とゲームプレイ操作）はキーを共有できる；そのようなペアをリストアップするようにする。

## 確認する

1. バインディング診断を実行し、すべての表示された行を修正する。Unreal または Unity では、`.inputactions` JSON またはマッピングコンテキストキーをリストアップして同様のレビューを行う。
2. 純粋な部分をヘッドレスで固定入力でユニットテスト：デッドゾーン出力は0、デッドゾーンの境界、および対角線上での出力；バッファリングされた押下は1回発火し、ウィンドウ内に期限をもつ。`godot-gdscript-headless-testing` に従ってランナーおよび終了コードを確認する。
3. ゲームプレイコードをGrepし、raw key readsのカウントを再確認する。デバッグツール以外ではカウントはゼロでなければならない。
4. ゲームパッドを接続してもらい、1つのアクションをフェイスボタンに再設定し、ゲームを再起動した後、新しいバインディングが正常に機能するか、プロンプトがキーボードとパッドの文字を切り替えるか、2つ目のパッドが再設定されたボタンを使用できるかを報告してください。自分でボタンを押すことはできませんので、確認されていないデバイスの動作については報告しないでください。

## 注意事項

- **ホールドと保持の混同問題。** ホールドされたジャンプチェックは毎フレーム再実行される；移動のエッジチェックはホールドされた入力を削除する。
- **各軸のデッドゾーン。** 対角線を切り取り、移動を軸に合わせてスナップする。径状のデッドゾーンを使用する。
- **バッファリングされた押下が2回発火する。**なぜなら  `consume`決してそれをクリアしないし、何も電話がかかってないため、再スポーン後には燃えている `clear()`.
- **ヒットストップまたは一時停止中にバッファが期限切れになる。** はウォールクロック時間 (`Time.get_ticks_msec`) をカウントしている。物理ステップからゲーム時間を使う。
- **衝突処理なしでの再バインディング。** は2つのアクションが同じキーを共有できるようにし、メニューをアンバインドすることでプレイヤーをストランディングする。衝突を検出し、アンバインドできない方法で戻りを確保する。
- **WASD が AZERTY または QWERTZ に誤って配置されている**: キー文字で保存されたバインディングはレイアウトに従っている。物理的な位置を保存し、レイアウトのラベルを表示する。
- **再設定されたゲームパッドボタンはプレイヤー1のみに機能する。**：イベントがキャプチャされたことで、パッド0のデバイスIDが保持された。すべてのデバイスのバインディングを保存する (Godot `device = -1`) ただし、意図的にパッドが割り当てられている場合は除く。
- **InputEvents と `==` を比較する** は、2つの別々のオブジェクトに対して常に偽である。`action_has_event` または `is_match` を使用する。
- **ゲームパッドプレイヤーに「スペースキーを押してください」と表示される。** は最後に入力を行なったデバイスを追跡し、その変更ごとに文字を交換する。再起動は不要である。
- **Steam 入力はすべてのパッドをXboxとして報告する** がコントローラーでオンになっている場合、名前とIDのチェックが誤った文字を選び出す。Steam に問い合わせて実際のタイプを確認する（参照資料に詳述）。
- **ホールドのみのアクション、必須のチェーン、固定感度。** は一部のプレイヤーをブロックする。トグルとホールドの選択肢、シングルインプットの代替手段、感度設定を提供する。

## 参考資料

- `references/buffering-and-accessibility.md`: バッファウィンドウの調整時に読み取り、コントローラファミリごとのボタン文字列の選定（SDL3 ポジション、Steam インプット）、タッチコントロールの構築、またはアクセシビリティチェックリストの確認時に使用

## 関連 Skills

- `platformer`: コイオットタイム、ジャンプバッファリング、可変ジャンプ高さおよびジャンプフィールド
- `unity-input-system`, `unreal-enhanced-input`: エンジンのインプット資産とAPI
- `save-systems`: バインディングとインプット設定の保存
- `game-ui-ux`: メニューのフォーカスとナビゲーション；`camera-systems`: ビューの感度と反転

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- Godot 4.7: `Input.is_action_just_pressed` は押下のフレームまたは物理ターン時に真となる；`InputEvent.is_match(event, exact_match = true)`；`get_joy_info()` は Windows、Linux、macOS および iOS で `raw_name`、`vendor_id`、`product_id` を埋め込み、デスクトップ専用では `steam_input_index` で https://github.com/godotengine/godot/blob/4.7-stable/doc/classes/Input.xml が適用される
- 上記のバインディング診断およびアクションバッファは Godot 4.7.2 ヘッドレスで実行された
