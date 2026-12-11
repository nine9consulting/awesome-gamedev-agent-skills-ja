<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot の2D移動（4.x）

`CharacterBody2D` の接地、走行、ジャンプ、スライドを Godot の物理更新に合わせて実装し、ヘッドレステストで動作を確かめます。対象は **Godot 4.7** です。既存のプロジェクトは `project.godot` の `config/features` を読み、現在のバージョンを使います。

## 作業手順

1. **プレイヤーのシーンを確認する。** プレイヤーの `.tscn` を開きます。ルートには `CharacterBody2D`、子には `CollisionShape2D` または `CollisionPolygon2D` を置きます。スクリプトで使用する入力アクションは `project.godot` の `[input]` に定義します。
2. **移動モードを選ぶ。** プラットフォーマーでは既定の `MOTION_MODE_GROUNDED` を使います。見下ろし型では `MOTION_MODE_FLOATING` を使います。このモードでは床と天井の区別がなく、衝突はすべて壁になります（`is_on_wall()`、`get_wall_normal()`）。スライド時は速度の大きさが一定です。
3. **`velocity` を設定し、`_physics_process()` ごとに `move_and_slide()` を1回呼ぶ。** 引数は不要です。関数が物理ステップのデルタを適用し、衝突後の速度を書き戻します。
4. **呼び出し後に結果を読む。** `is_on_floor()`、`is_on_wall()`、`get_wall_normal()`、`get_slide_collision(i)` が返すのは、直前の `move_and_slide()` の結果です。
5. ジャンプのコヨーテタイム、入力バッファ、可変ジャンプ高、頂点の調整は `platformer` を参照します。Godot 側の接続点は `is_on_floor()` と `velocity` です。
6. **動作を検証する。** 次のパスはこの Skill のフォルダーを基準にしています。
   - `godot-nodes-scenes` を導入済みなら、シーンやスクリプトの追加や移動の後に `python3 ../godot-nodes-scenes/scripts/check_godot_project.py <project>` を実行し、すべての `ERROR` を修正します。
   - `assets/test_character_controller.gd` を `res://tests/` へコピーします。ファイル先頭のアクション名をプロジェクトに合わせ、`godot --headless --path <project> --script res://tests/test_character_controller.gd -- res://player.tscn` を実行します。終了コード0なら接地・ジャンプ・走行、または浮遊モードで両軸の移動と不要なドリフトがないことを確認できています。失敗した挙動は `FAIL` 行で分かります。新たなチェックアウトでは先に `godot --headless --path <project> --import` を実行します。CI で継続的に検証するには `godot-gdscript-headless-testing` を使います。
   - ジャンプ高やキャラクターが止まる速さなど、操作感の確認には実際のプレイを使います。ヘッドレステストは指定した挙動を検証します。

## 実装パターン

### 1. プラットフォーマーのコントローラー

```gdscript
extends CharacterBody2D

@export var speed := 200.0
@export var jump_velocity := -400.0

func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity += get_gravity() * delta   # project gravity plus any Area2D override

    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = jump_velocity

    var dir := Input.get_axis("move_left", "move_right")
    if dir != 0.0:
        velocity.x = dir * speed
    else:
        velocity.x = move_toward(velocity.x, 0.0, speed)   # stops within one tick

    move_and_slide()
```

プロジェクトの重力設定と独立して落下を調整するには、`get_gravity()` をエクスポートした `Vector2(0, gravity)` に置き換えます。加速に重みを持たせるときは `move_toward(velocity.x, dir * speed, accel * delta)` を使います。詳しい実装は参考資料にあります。

### 2. 見下ろし型の8方向移動

```gdscript
extends CharacterBody2D

@export var speed := 220.0

func _ready() -> void:
    motion_mode = CharacterBody2D.MOTION_MODE_FLOATING

func _physics_process(_delta: float) -> void:
    # get_vector applies the action deadzones and caps the length at 1.
    velocity = Input.get_vector("move_left", "move_right", "move_up", "move_down") * speed
    move_and_slide()
```

### 3. 接触相手に応じた処理

```gdscript
func _physics_process(delta: float) -> void:
    # ... set velocity ...
    move_and_slide()
    for i in get_slide_collision_count():
        var other := get_slide_collision(i).get_collider()
        if other and other.is_in_group("enemies"):
            take_damage(1)
```

## 注意事項

- **キャラクターの動きが極端に遅い。** `velocity` に `delta` を掛けていないか確認します。`move_and_slide()` は物理ステップに応じて移動量を計算します。`move_and_collide()` は1ステップ分の移動量を引数に取ります。
- **`is_on_floor()` が常に偽になる。** `MOTION_MODE_FLOATING`、`up_direction` が `Vector2.UP` 以外、衝突形状がない、ボディのマスクに床のレイヤーが入っていない、またはこのステップで `move_and_slide()` をまだ呼んでいない場合に起こります。
- **床をすり抜ける、位置が飛ぶ。** 衝突判定を経由しない `position +=` や `global_position =` を移動に使っていないか確認します。通常移動では `velocity` を変更し、直接位置を変える処理はリスポーンなどに絞ります。
- **移動が細かく揺れる、描画フレームレートで挙動が変わる。** 移動処理を `_process()` から `_physics_process()` に移します。高リフレッシュレートでの描画を滑らかにするには `physics/common/physics_interpolation` を有効にします。
- **停止中に斜面を滑る。** `floor_stop_on_slope` は既定の有効のままにします。下り坂に沿って接地させるには `floor_snap_length`（既定1 px）を大きくします。`floor_max_angle`（既定45度）を超える斜面は壁として扱われます。
- **3.x のコードの構文エラー。** `move_and_slide(velocity, Vector2.UP)` の代わりに `velocity` と `up_direction` をプロパティとして設定し、引数なしで `move_and_slide()` を呼びます。
- **ログに `The InputMap action "jump" doesn't exist` が出て操作できない。** `project.godot` にアクションがありません。同梱テストは欠けているアクションを空で追加して `note:` 行を出すため、実際の入力に問題があっても合格することがあります。ログを見て Input Map を修正します。

## 参考資料

- `references/controller-recipes.md` は一方通行の足場（4.7 の `one_way_collision_direction` を含む）、動く足場、`move_and_collide()` を使った反射、加速、`CharacterBody2D` の主なプロパティを扱います。
- `assets/test_character_controller.gd` は作業手順6で使うヘッドレステストです。

## 関連 Skills

- `platformer` はパターン1を基にしたコヨーテタイム、入力バッファ、可変高ジャンプと操作感を扱います。
- `godot-physics` は衝突レイヤーとマスク、Area、レイキャスト、剛体、3Dキャラクターを扱います。
- `physics-tuning` はエンジン共通のすり抜けや揺れの診断に使えます。
- `godot-animation` は `velocity` と接地状態に応じてスプライトやステートマシンを動かすときに使います。
- `camera-systems` はキャラクターを追従するカメラを扱います。
- `godot-gdscript-headless-testing` は CI でコントローラーテストを実行するときに使います。

## バージョンに関する注意

上流では2026年11月30日に Godot 4.7.2 のクラスリファレンスとヘッドレス実行で確認しています。

- 上流の確認時点では Godot 4.7.2（2026年8月）が安定版で、4.8 は2026年11月27日公開の RC 1 です。
- `CollisionShape2D` と `CollisionPolygon2D.one_way_collision_direction` は、4.7 から一方通行の方向を指定できます。既定値は `Vector2(0, 1)` です。それ以前は衝突形状のローカル上側から進入したときにブロックされます。
- 物理ボディの `get_gravity()` は 4.3 以降で利用できます。
- [Godot のリリース](https://github.com/godotengine/godot/releases)、[CharacterBody2D の API](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html)、[CharacterBody2D の使い方](https://docs.godotengine.org/en/stable/tutorials/physics/using_character_body_2d.html)。
