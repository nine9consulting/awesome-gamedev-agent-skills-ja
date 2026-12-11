<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 2D コントローラー レシピ (Godot 4.7)

`godot-2d-movement` の深度補助。Coyote時間、ジャンプバッファリング、可変ジャンプ高さは `platformer` スキルで実現。

## 片方向のプラットフォーム

プラットフォームの`CollisionShape2D` / `CollisionPolygon2D` に**片方向衝突**を設定する（または`one_way_collision = true`を設定）。デフォルトの`one_way_collision_direction`（`Vector2(0, 1)`）では、体が上に着地し、下から通過する。方向プロパティは4.7で新規導入された；以前のバージョンでは常にシェイプのローカルダウンを使用していたため、1方向の壁を得るためにノードを回転させなければならなかった。`one_way_collision_margin`（デフォルト1）を上げる必要がある場合がある。

意図的に落下する場合、体のマスクからプラットフォームのレイヤーを `set_collision_mask_value(layer, false)` で一時的に除外し、物理フレーム数だけをクリアした後、元に戻す。

## 移動可能なプラットフォーム

プラットフォームを `AnimatableBody2D` にし、`AnimationPlayer`、`Tween`、またはコードで移動させる。`sync_to_physics` をオン（デフォルト）に保つことで、物理計算と同期した動きを実現。その上に立つ `CharacterBody2D` は `move_and_slide()` によって運ばれる。

- `platform_floor_layers`（デフォルト：すべてのレイヤー）は、どのフロアが体を支えるかを決定する。
- `platform_on_leave` が、体がプラットフォームを離れた際にプラットフォームの速度にどう影響を与えるかを決定する：`PLATFORM_ON_LEAVE_ADD_VELOCITY`（デフォルト、体の運動量を保持）、`ADD_UPWARD_VELOCITY`、または`DO_NOTHING`。

## move_and_collide(): 手動衝突反応

自らの反応（たとえば跳ね返り）を実現したい場合に使用する。

```gdscript
func _physics_process(delta: float) -> void:
    var collision := move_and_collide(velocity * delta)   # this one takes per-frame motion
    if collision:
        velocity = velocity.bounce(collision.get_normal())
```

`KinematicCollision2D` は `get_normal()`、`get_collider()`、`get_position()`、`get_remainder()`、`get_travel()` を公開する。`move_and_collide(motion, true)` は移動のみをテストする。

## 加速度と摩擦

```gdscript
@export var accel := 1500.0
@export var friction := 1800.0

func _physics_process(delta: float) -> void:
    var dir := Input.get_axis("move_left", "move_right")
    var target := dir * speed
    var rate := accel if dir != 0.0 else friction
    velocity.x = move_toward(velocity.x, target, rate * delta)
    move_and_slide()
```

摩擦が低い場合、バンドルテストの「1秒以内に停止」のチェックが意図的に失敗することがあるため、スライドが意図されている場合はフレーム数を上げるのではなく、摩擦を上げるべきである。

## CharacterBody2D の重要なプロパティ（4.及第標準値）

| プロパティ | 既定値 | なぜそれが重要なのか |
|---|---|---|
| `up_direction` | `Vector2.UP` | 床、壁、天井を定義する。 |
| `floor_max_angle` | 45°（0.785 ラジアン） | 傾きの大きい斜面は壁として扱われる。 |
| `floor_snap_length` | 1 px | 下り坂を歩くときに貼り付き状態を維持するように上げる。 |
| `floor_stop_on_slope` | true | 斜面での無駆動滑りを停止する。 |
| `floor_constant_speed` | false | trueは上り坂と下り坂での速度を等しく保つ。 |
| `max_slides` | 4 | `move_and_slide()`ごとに衝突判定の繰り返し回数 |
| `safe_margin` | 0.08 | 高い値は床や壁の検出をより確実にし、精度はやや低くなる。 |
| `slide_on_ceiling` | true | falseは天井に当たった際に上向きの移動を停止する。 |
