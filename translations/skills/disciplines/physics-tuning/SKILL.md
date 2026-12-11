<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 物理チューニング

ほとんどの「悪い物理」は、固定レートシミュレーションと可変レートレンダリングループの間のズレ、または未調整のCCD、質量、ダンピングおよびレイヤー設定によるものである。このスキルは、エンジンに中立的な決定事項とそれらを証明するチェックを所有する。エンジンのボディ、コールバック、設定は`godot-physics`、`unity-physics`、`roblox-physics`から来ている；エンジン内でチューニングする際は、両方を読み込むこと。

## 使いどころ

- 動きのジャイアント、ボディが壁を通り抜ける、スタックが爆発、ジョイントが揺れる、または速度がフレームレートに依存する
- 固定ステップで実行されるものとレンダリングフレームで実行されるものの区別、および補間方法を決定する
- 重力、質量、減衰、反発係数、ソルバー反復回数、睡眠状態およびレイヤーマトリクスのチューニング

**このスキルではない：**エンジン API (`godot-physics`, `unity-physics`, `roblox-physics`), チャラクター制御コード (`godot-2d-movement`), ジャンプアーカーと許容ウィンドウ (`platformer`), カメラスムーティング (`camera-systems`), CPUシミュレーションのコスト (`performance-optimization`).

## コアワークフロー

1. **現在の設定をまず確認する**：ターンレート、1フレームあたりの最大ステップ数、補間、物理エンジン (Godot `[physics]` に `project.godot`; Unity `ProjectSettings/TimeManager.asset` および `DynamicsManager.asset`）。1つのスライダーを一度に変更する。
2. **固定ステップでシミュレーションを行う** は `_physics_process` / `FixedUpdate` に力、速度、衝突判定が記録され、そのステップの `dt` を使用する。
3. **レンダリングの補間を行う** はエンジンの組み込みオプションで、タイクの間を処理する前に実行される。
4. **トンネリングを停止する**：`speed / tick_rate` を最も薄い壁の下に保ち、または小型の高速体に対して CCD を有効にし、または弾の場合はレイまたは形状キャストを使用する。
5. **ボディを調整する、シーンを調整しない**：質量は相対的な重さ、減衰は抵抗、重力スケールは各オブジェクトごと、跳ね返りと摩擦は物理マテリアルで設定される。
6. **スタックとジョイントを安定化する** は質量比が適度に小さい場合、より多くのソルバー反復と睡眠を用いる。
7. **レイヤーマトリクスを計画する** を名前付きテーブルとして：各レイヤーが何であるか、および何をスキャンするかを定義する。
8. **チェックを実行**以下の場合、ユーザーに「体感」を特定の質問で評価させる。

## パターン

### 1. シミュレーションは固定ステップ、表示は補間で行う

```gdscript
func _physics_process(dt):                  # Unity: FixedUpdate()
    velocity += gravity * dt                # integrate with the FIXED dt
    move_and_slide()
# WRONG: forces or movement in _process/Update with the frame dt: speed and collisions then
# depend on frame rate.
```

Godot `physics/common/physics_interpolation = true` を有効に：デフォルトでは無効（2Dおよび3Dノードに適用）、プレイヤーおよびカメラが追尾するボディに対して Unity `Rigidbody.interpolation = Interpolate` を適用。エンジンがカバーしていない場合のみ、`Engine.get_physics_interpolation_fraction()`（前フレームの値を現在値に補間）を手動で実装し、1つのノードに両方を適用しない。

### 2. テンネル現象：CCD および速度制限

```gdscript
body.continuous_cd = true                    # RigidBody3D: a bool
body2d.continuous_cd = RigidBody2D.CCD_MODE_CAST_RAY   # RigidBody2D: an enum; see Gotchas
# Unity: CollisionDetectionMode.ContinuousSpeculative (cheap, covers dynamic bodies) or
# ContinuousDynamic (fast vs fast). Plain Continuous only sweeps against static colliders.
const MAX_SPEED := 40.0
if velocity.length() > MAX_SPEED:
    velocity = velocity.normalized() * MAX_SPEED
# Rule of thumb: speed / ticks_per_second < thinnest wall, or CCD, or a ray cast.
```

### 3. ボディの調整

```gdscript
body.mass = 2.0               # relative weight in collisions; does not change fall speed
body.linear_damp = 0.5        # drag (Unity 6: linearDamping, formerly drag)
body.gravity_scale = 1.5      # per-object gravity (Unity: Rigidbody2D.gravityScale)
var material := PhysicsMaterial.new()
material.bounce = 0.2         # restitution 0..1 (Unity: PhysicsMaterial.bounciness)
material.friction = 0.8
body.physics_material_override = material
```

### 4. 衝突レイヤーマトリクスをデータとして扱う

```gdscript
# A body is ON its layers and SCANS its mask. Name the bits once and build masks from names.
const LAYER := { "world": 1 << 0, "player": 1 << 1, "enemy": 1 << 2, "pickup": 1 << 3 }
player.collision_layer = LAYER.player
player.collision_mask  = LAYER.world | LAYER.enemy
pickup.collision_layer = LAYER.pickup
pickup.collision_mask  = LAYER.player        # the pickup only reacts to the player
```

エンジンのレイヤー名に同じテーブルを記述（Godot `[layer_names]` に `project.godot`；Unity の物理衝突マトリクス）することで、エディタとコードの認識を一致させる。

### 5. トンネルテスト（ヘッドレス、失敗時に1を出力）

```gdscript
# tools/tunnel_test.gd: godot --headless --path . --script res://tools/tunnel_test.gd
# Fires a small fast body at a thin wall; exits 1 if it ends up on the far side.
extends SceneTree

const SPEED := 3000.0                          # px/s: the fastest body in the game
const WALL := 4.0                              # px: the thinnest wall it must not cross
const RADIUS := 4.0                            # px: that body's collision radius
const MODE := RigidBody2D.CCD_MODE_CAST_RAY    # the CCD mode the game uses

func _initialize() -> void:
    var wall := StaticBody2D.new()
    var wall_shape := CollisionShape2D.new()
    wall_shape.shape = RectangleShape2D.new()
    wall_shape.shape.size = Vector2(WALL, 400)
    wall.add_child(wall_shape)
    wall.position = Vector2(500, 0)
    root.add_child(wall)
    var body := RigidBody2D.new()
    var shape := CollisionShape2D.new()
    shape.shape = CircleShape2D.new()
    shape.shape.radius = RADIUS
    body.add_child(shape)
    body.gravity_scale = 0.0
    body.continuous_cd = MODE
    body.position = Vector2(23, 0)             # not a multiple of the step distance
    body.linear_velocity = Vector2(SPEED, 0)
    root.add_child(body)
    for i in 60:
        await physics_frame
    var crossed := body.position.x > wall.position.x
    print("TUNNEL mode=%d x=%.1f %s" % [MODE, body.position.x, "FAIL: crossed" if crossed else "ok"])
    quit(1 if crossed else 0)
```

定数をゲーム内で最も速い体および最も薄い壁に設定する。3Dの場合、`RigidBody3D` と `continuous_cd = true`、`BoxShape3D` および `SphereShape3D` を使用し、GodotPhysics3D および Jolt に渡された値を用いる。

### フレームレートに依存しないプローブ

```gdscript
# tools/rate_probe.gd: print a node's position after 2 s of game time. Run at two frame rates:
#   godot --headless --path . --fixed-fps 30  --script res://tools/rate_probe.gd -- res://main.tscn Player
#   godot --headless --path . --fixed-fps 144 --script res://tools/rate_probe.gd -- res://main.tscn Player
extends SceneTree

func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var scene: Node = load(args[0]).instantiate()
    root.add_child(scene)
    var target: Node = scene.get_node(args[1]) if args.size() > 1 else scene
    for i in Engine.physics_ticks_per_second * 2:  # 2 s of simulated time at any frame rate
        await physics_frame
    print("RATE position=%s" % [target.position])
    quit(0)
```

物理ステップで行われた移動は、両方のレートで同じ位置を表示する。落下体が `_process` で移動した場合、2秒後に30フレームと 144 FPS フレームでのテストにおいて、23 px だけずれ、一方で `_physics_process` にマッチした結果が最後の桁と一致した。いずれの差異がある場合、シミュレーションコードがフレーム `dt` を読み取っていると判断できる。

## 確認する

1. ゲーム内で最も速い体と最も薄い壁を使用したトンネルテストを実行し、`ok` が表示されるべきである。
2. プレイヤーまたは投げられた物体に対して `--fixed-fps 30` および `--fixed-fps 144` でのレートプローブを実行し、位置が一致しているか確認する。
3. 力に関するコードを検索し、`velocity` が `move_and_slide` を `_process` / `Update` に書き込み、それらを固定ステップに移動する。
4. ユーザーに、速度制限付きの低いフレームレートと制限なしの高いフレームレート（Godot `--max-fps 30`、その後 `--disable-vsync`）でプレイしてもらい、最も速い物体を最も薄い壁に投げ、10個の箱を積み上げて押し、ジャイター、通過、爆発、動きがフロートしているか重い感じかを報告してもらう。感覚はユーザーの判断に委ねる。上記の数字はあなたの責任である。

## 注意事項

- **固定ステップでもジャイターが発生** はレンダリングの補間を意味しており、物理計算と表示のフレームレートが互いに競合する状態を表す。
- **Godot 2D `CCD_MODE_CAST_SHAPE` はトンネル現象を停止していない** 4.7.2 GodotPhysics2Dテストにおいて、4 px円が600-6000 px/sで4 px壁を正確に通過し、CCDオフのときと同様に`CCD_MODE_CAST_RAY`がすべてのケースでそれを停止した。レイモードを使用し、トンネルテストでこれを証明する
- **離散的な衝突がボディを遠側側に押し出す** が1ステップで薄い壁の中央を通過した場合、形状が重なり合う速度でもトンネル現象が発生する。
- **重い物体が速く落ちると期待している** は重力が加速度であり、質量が衝突反応を変化させる。形状の重力スケールとダンピングによって、物理的な感覚が変わる。
- **爆発するスタックと揺れるジョイント**：極端な質量比（約1:10以内）またはソルバー反復回数が不足している。
- **眠らないボディ** が CPU を消費し、振動する。睡眠機能を有効にし、しきい値を確認する。
- **一側だけのレイヤー設定**：AがBをスキャンするが、BはAをスキャンしない。マトリクスの両方向を確認する。
- **巨大な `dt` が発生した** はボディをスパーンする。1フレームあたりのステップ数を制限 (Godot `physics/common/max_physics_steps_per_frame`、デフォルト値は8；Unity 最大許容タイムステップ）。`tick_rate / max_steps` FPS 以下では遅延モーションが発生する。
- **テレポートが画面をスメアする** に補間が有効な場合。Godot：ノードを移動した後で `reset_physics_interpolation()` を呼び出す。Unity：補間が有効な場合、物理システムが変換を所有しており、直接 `transform` を書き換えることは無効であり、その代わりに `Physics.SyncTransforms()` が続く場合にのみ許可される。ノードのRigidbodyを移動させる。
- **タックレートを上げた後に感覚が変化する**：Godot（GodotPhysics および Jolt とも）は、各ターンで速度を `1 - damp * step` で乗算し、0にクリップされるため、大きなダンピング値は別のターンレートでは異なる動作を示す。`physics_ticks_per_second` を変更した後、再度調整を行う。
- **Godot `solver_iterations` を上げても効果なし**：その設定は GodotPhysics3D にのみ影響する。Jolt は独自の `velocity_steps` および `position_steps` を使用する（参照を参照）。

## 参考資料

- `references/timestep-and-ccd.md`: アクセュレータループとクラムのトレードオフ、補間計算およびテレポートリセット、サブステップ、エンジンごとの CCD モード、ソルバー反復回数（Joltの設定を含む）、睡眠状態、安定性チェックリストを読む場合

## 関連 Skills

- `godot-physics`, `unity-physics`, `roblox-physics`: エンジンのボディ、コライダーおよびコールバック
- `platformer`: ジャンプアーカー、コイートタイムおよびジャンプバッファリングの調整
- `camera-systems`: 補間されたボディを追跡する際のジャイアント
- `performance-optimization`: 物理ステップ自体が遅すぎる場合

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- Godot4.7:  `physics/common/physics_interpolation`(デフォルトは false)  `max_physics_steps_per_frame`(デフォルト8)  `physics_ticks_per_second`(デフォルト60);減衰は  `velocity *= max(1 - damp * step, 0)`両方において  `modules/jolt_physics/objects/jolt_body_3d.cpp`そして  `modules/godot_physics_3d/godot_body_3d.cpp`4.7 安定したタグにて。
- チューニングテスト、CCD モードの結果およびレートプローブは Godot 4.7.2 ヘッドレスで実行
- Unity 6.3: 補間が変換を制御し、直接書き込み後に `Physics.SyncTransforms` が必要（https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/rigidbody/interpolation）
