<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 物理ボディおよび空間クエリの参照 (Godot 4.7)

深度用の補助 (`godot-physics`). `2D`/`3D` のサフィックスを使用して世界に合わせる.

## ボディタイプのチェックシート

| ノード | 移動？ | シミュレート？ | 移動方法： | 使い用 |
|------|--------|-----------|-----------|---------|
| `StaticBody2D/3D` | いいえ | いいえ | （しない） | レベルの幾何学、壁、床 |
| `AnimatableBody2D/3D` | はい（スクリプト/アニメーション） | いいえ | アニメーション / `position` | 移動プラットフォーム、ドア |
| `RigidBody2D/3D` | はい | はい | 力 / インパルス / `linear_velocity` | 道具、破片、ボール |
| `CharacterBody2D/3D` | はい（スクリプト） | いいえ | `velocity` + `move_and_slide()` | プレイヤー、敵 |
| `Area2D/3D` | はい | いいえ（検出のみ） | `position` | トリガー、ダメージ/ヒットボックス、水 |

## 衝突レイヤー/マスクヘルパー

```gdscript
set_collision_layer_value(bit, enabled)   # 1-based bit (matches editor checkboxes)
set_collision_mask_value(bit, enabled)
get_collision_layer_value(bit) -> bool
collision_layer = 0b0101                   # raw bitmask (advanced)
```

プロジェクト設定 > レイヤー名 > 2D/3D 物理でレイヤーを名前付けし、エディタのチェックボックスが `Player`, `Walls`, `Enemies` と表示されるようにする.

## RigidBody の制御

```gdscript
apply_central_impulse(v)     # instant velocity change at center of mass
apply_impulse(v, pos)        # impulse at an offset -> adds spin
apply_central_force(v)       # continuous force (apply each _physics_process)
apply_torque_impulse(t)      # instant angular change
linear_velocity = v          # direct set (use sparingly)
freeze = true                # stop simulation; freeze_mode = FREEZE_MODE_KINEMATIC|STATIC
gravity_scale = 0.0          # disable gravity for this body
```

`_integrate_forces` を通じた完全な制御

```gdscript
func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
    state.linear_velocity = state.linear_velocity.limit_length(max_speed)
    # To teleport safely: state.transform = new_transform; state.linear_velocity = Vector3.ZERO
```

`contact_monitor` を有効にし、`max_contacts_reported > 0` が `body_entered`/`body_exited` を RigidBody で受信するように設定する。

## 空間状態クエリ（コード駆動、ノードなし）

```gdscript
var space := get_world_3d().direct_space_state

# Ray
var rq := PhysicsRayQueryParameters3D.create(from, to)
rq.collision_mask = 0b0010
rq.exclude = [self.get_rid()]
var hit := space.intersect_ray(rq)   # {position, normal, collider, collider_id, rid, shape, face_index}

# Shape overlap (e.g. "what's inside this sphere?")
var shape := SphereShape3D.new(); shape.radius = 2.0
var sq := PhysicsShapeQueryParameters3D.new()
sq.shape = shape
sq.transform = Transform3D(Basis(), global_position)
var hits := space.intersect_shape(sq, 32)  # array of {collider, rid, shape}
```

`intersect_point`（ポイントピック）および `cast_motion`/`collide_shape`（スweep および コンタクトテスト）は、2D および 3D の空間状態に存在する。空間状態のクエリは、物理演算 (`_physics_process`) の中に実行しなければ、正しいデータを得られない。

## RayCast ノードのヒント

- `target_position`（ノード相対）および `enabled = true` を設定する。
- `is_colliding()`, `get_collider()`, `get_collision_point()`, `get_collision_normal()`.
- `collide_with_areas` / `collide_with_bodies` が検出する内容を切り替える。
- フレーム内にレイを移動した後は、読み取る前に `force_raycast_update()` を呼び出す。
- `add_exception(node)` / `add_exception_rid(rid)` で特定のコライダーをスキップする。

## ジョイント

`PinJoint`, `HingeJoint`, `SliderJoint`,  `Generic6DOFJoint`(3D)および `PinJoint2D`, `GrooveJoint2D`,  `DampedSpringJoint2D`(2D)は二つの体をつなぐ。 割り当て `node_a`/ `node_b`体の道へ。 ラグドール、チェーン、車両、スイングプラットフォームの使用。

## 片方向衝突

`CollisionShape2D`/`CollisionPolygon2D` に **one_way_collision** を有効にし、ボディが一方のみを通過するようにする（プラットフォーム）。形状は、`one_way_collision_direction` 方向に運動をブロックする（Godot 4.7+ 以降のデフォルトは `Vector2(0, 1)`：物が上に着地し、下から通過する）；4.7 以前では、ローカルダウン方向は固定されていた。

## 物理影響を受ける領域

`Area` は、その領域（`gravity_space_override` + `gravity`, `linear_damp_space_override` + `linear_damp`）で重力や減衰を上書きできる（値は、上書きモードが `SPACE_OVERRIDE_DISABLED`（デフォルト）のとき無効になる）— 水、風、低重力ゾーンなどに適用できる。任意の RigidBody がその領域内に存在する場合に有効。
