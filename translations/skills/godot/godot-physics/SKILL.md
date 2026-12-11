<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot 物理 (4.x, 2D + 3D)

ボディタイプ、ワイヤー衝突レイヤおよびマスク、重なり検出、レーキャスト、Joltが異なる点を把握してください。必要に応じて`2D`/`3D`のサフィックスを切り替えます。ターゲットは**Godot 4.7**（バージョンノートを参照）。2Dは常にGodotの独自の2Dエンジンを使用します。

## 使いどころ

- ボディタイプを選択し、レイヤー/マスクを設定して適切な衝突や重なり検出（トリガー、ハルトボックス）を実現し、`Area` で衝突判定、`RigidBody` に力を加える、またはラインオブサイトや床チェックにレーキャストを使用

***否定*を使用する場合：** `move_and_slide`コントローラー → `godot-2d-movement`；タイル衝突設定 → `godot-tilemap`；エンジンに依存しない体験（タイムステップ、質量、ジャイター、CCD戦略）→ `physics-tuning`。

## コアワークフロー

1. **3Dに関しては、どのエンジンが実行されているかを確認**の動作をデバッグする前に。`project.godot`において、`[physics]` `3d/physics_engine="Jolt Physics"`はJoltを意味し、行がない（`DEFAULT`）場合、GodotPhysics3Dを意味します。新規4.6以降のプロジェクトではJolt行を書きます。APIは同じですが、ジョイント、レイフェイスインデックス、キネマティックコンタクトおよびマージンは異なります（Gotchasを参照）。
2. **ボディのタイプを選択** `StaticBody`は移動しない；`AnimatableBody`はコードまたはアニメーションによって移動され、他のものを押し出します（プラットフォーム、ドアなど）；`RigidBody`はシミュレーションによって移動（力、衝撃、`linear_velocity`を使って動かし、`position`は使わない）；`CharacterBody`はスクリプトによって制御されます；`Area`は重力や減衰の検知および上書きのみが可能です。すべてのボディには空でない`CollisionShape`/`CollisionPolygon`の子要素が必要です。
3. **レイヤーとマスクを設定**レイヤーはボディが*is*するものであり、マスクはそれが*スキャン*するものである。AがBを検知するためには、BのレイヤービットがAのマスクに含まれている必要がある。`project.godot`のビット名を名前付けることで、`.tscn`の値が読みやすいようにする：

   ```ini
   [layer_names]
   2d_physics/layer_1="player"
   2d_physics/layer_2="walls"
   2d_physics/layer_3="enemies"
   ```

   `.tscn`において、`collision_layer = 1`および`collision_mask = 6`（ビット2および3）は単純な整数であり、ビット*n*は`1 << (n - 1)`です。コード上で`set_collision_mask_value(3, true)`はエディタのチェックボックスと同じ1-basedの数値を使用しています。
4. **重なりを検出**と  `Area`信号 (`body_entered`, `area_entered`)  `monitoring`検出領域において、  `monitorable`検出された1つについて。
5. **レイをキャスト**と`RayCast2D/3D`ノード（各物理フレームごとにポールされる）または一時的な`direct_space_state`クエリ（パターン2）
6. **終了前に確認する必要があります**物理学は通常通り下に流れます `--headless`テストランナーでその動作を説明するのではなく、その動作を証明してください(Pattern 3)。 走る  `godot --headless --path . --script res://tests/test_physics.gd`出口コードとその他のコードをお読みください `SCRIPT ERROR`/ `ERROR:`線。 いいえ  Godotバイナリー()`godot`,  `godot4`または `$GODOT_BIN`) ユーザーに実行して出力を貼り付けるよう依頼する。 視覚的なチェックを行うには、ユーザーに実行を依頼してください  `godot --path . --debug-collisions`重複するものを報告する。 編集した場合  `.tscn`ファイルは手作業で実行し、  `godot-nodes-scenes`スキル `scripts/check_godot_project.py <project-dir>`.

## パターン

### 1. RigidBody: インパルス、力、安全なテレポート

```gdscript
extends RigidBody3D

var _teleport_to: Variant = null

func push(direction: Vector3) -> void:
    apply_central_impulse(direction * 8.0)      # one-off velocity change

func teleport(to: Transform3D) -> void:
    _teleport_to = to                           # applied inside the solver step

func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
    if _teleport_to != null:
        state.transform = _teleport_to
        state.linear_velocity = Vector3.ZERO
        state.angular_velocity = Vector3.ZERO
        _teleport_to = null
```

### 2. キャスタをスキップする一時的なレイ

```gdscript
func ground_under(from: Vector2) -> Dictionary:
    var space := get_world_2d().direct_space_state
    var query := PhysicsRayQueryParameters2D.create(from, from + Vector2(0, 64))
    query.collision_mask = 0b10                  # layer 2 only ("walls")
    query.exclude = [get_rid()]                  # Array[RID], not nodes
    return space.intersect_ray(query)            # {} on miss, else collider/position/normal
```

`_physics_process`から呼び出します。物理ステップ中にのみ空間状態データが有効です。

### 3. 頭なしテストでエリアがボディを認識するか

```gdscript
# res://tests/test_physics.gd
extends SceneTree

func _initialize() -> void:
    var level: Node = load("res://levels/test_arena.tscn").instantiate()
    root.add_child(level)
    for _i in 3:
        await physics_frame                      # overlap lists update once per step
    var hurtbox: Area2D = level.get_node("Hurtbox")
    var player: Node2D = level.get_node("Player")
    var ok := hurtbox.overlaps_body(player)
    print("hurtbox sees player: ", ok)
    quit(0 if ok else 1)
```

テストシーンで2つのノードを重なり合うように配置してください。"箱が床に着く"（Nフレーム後の`global_position.y`を比較）や"レイが壁に当たる"といったケースでも、同じ形状を使用できます。複数の断言がある場合、`godot-gdscript-headless-testing`のようにカウンターを追加してください。

## 注意事項

- **レイヤーとマスクの混同**最も一般的なバグです。 検出は一方向である可能性がある。Aは、BのマスクにBの層がある場合、Bのマスクが何と言いようともBを検出できる。
- **RigidBodyを`position`で移動**ソルバーと戦い、トンネル掘削やジッターを引き起こす。 衝動や力を使う。 `linear_velocity`, `freeze`または設定  `state.transform`で  `_integrate_forces`(パターン1)。
- **RigidBody自身の`body_entered`は発火しない**ただし  `contact_monitor = true`そして `max_contacts_reported > 0`.
- **`Area`は発火しない**いつ  `monitoring`もう、もうやってない。  `monitorable`もう一方のエリアでオフになっているか、ビットが重ならない。 苦闘する  `monitoring`入力/出口信号ハンドラの内部からブロックされます(「イン/アウト信号中に機能がブロックされる」)。使用 `set_deferred("monitoring", false)`.
- **`get_overlapping_bodies()`がスポーン直後には空である**→ 物理演算のステップごとにリストが1回更新されます。 待ってください  `physics_frame`または、信号を使用してください。
- **RayCast2D/3Dのデータが古くなっているか、データが存在しない** が `enabled` が false または物理演算が実行される前にお読みした場合、`_physics_process` で読み込み；同じターン中に移動後、`force_raycast_update()` を呼び出してください。
- **高速物体がトンネルを通り抜けてしまう** が薄い壁を通過する → `continuous_cd` を RigidBody に有効にし (`true` 3D で; 2D では enum: `CCD_MODE_CAST_RAY`, またはより正確な `CCD_MODE_CAST_SHAPE`) またはレーキャスト/シェイプキャストでス윕を行う。チューニング戦略は `physics-tuning` に属する。
- **「クエリのフラッシュ中にこの状態を変更することはできません」** で、物理コールバック内でボディまたはシェイプを追加または削除した場合 → `call_deferred` / `set_deferred` を使用する。

### Jolt 物理 (3D) の違い

- **`face_index`は常に`-1`である** が `intersect_ray()` / `RayCast3D` で結果を生成。必要であれば `physics/jolt_physics_3d/queries/enable_ray_cast_face_index=true` を `project.godot` に設定（約 25% バイトの追加メモリが必要で、`ConcavePolygonShape3D` に適用）。
- **ボディが1つだけのジョイントは、エンジンを切り替えると逆の制限が適用される** Jolt では、単体のボディを `node_b` と見なし、`node_a` を世界として扱う; GodotPhysics3D では、`node_a` と見なす。Jolt が期待するスロットにボディを移動するか、`physics/jolt_physics_3d/joints/world_node` を設定して古いプロジェクトとの互換性を確保する。
- **ジョイントのソフト制限プロパティは無効になる**ジョルトの下で: `bias`/`damping`/ `impulse_clamp`上 `PinJoint3D`; `bias`/`softness`/ `relaxation`上  `HingeJoint3D`そして `ConeTwistJoint3D`;  `angular_*`柔らかさ/補償/ダンピングを制限する `SliderJoint3D`・柔らかさ/賠償金/ダンピング/erp を制限する `Generic6DOFJoint3D`.  Godot非デフォルト値に設定されているときに警告する。
- **フリーズされたキネマティック`RigidBody3D`は接触を報告しない** が静的または運動体（kinematic body）の場合、`max_contacts_reported > 0` を含めてもよい。ゲームプレイに必要であれば `physics/jolt_physics_3d/simulation/generate_all_kinematic_contacts` を有効化してください。
- **形状`margin`は形状を縮小する代わりにパディングを行う** はサイズが正確に維持されるが、小さな形状では形状クエリが不正な法線を返す可能性がある；効果的なマージンは `physics/jolt_physics_3d/collisions/collision_margin_fraction` から来ている。
- **`Area3D`が`body_entered`を`SoftBody3D`で発動** における Jolt。ソフトボディはレイヤー／マスクでフィルタリングする。過去の動作が期待される場合。
- **アップグレード後4.7に至っても、`WorldBoundaryShape3D`の床が不適切な高さにある** → Jolt では、4.7版では `plane.d` を Godot の符号規約で読み取り、4.6版とは逆となる。4.6版にチューニングされたプロジェクトでは、`d` の符号を反転する。Jolt は平面の効果的なサイズ（`physics/jolt_physics_3d/limits/world_boundary_shape_size`）を上限設定しており、原点から遠いボディは「無限」の床から落下する可能性がある。

## 参考資料

- `references/bodies-and-queries.md`を読み込むことで、ボディタイプテーブル、完全なRigidBody制御API、形状クエリ(`intersect_shape`, `cast_motion`), RayCastノードオプション、ジョイント、一方向衝突、エリアの重力／減衰オーバーライドが可能
- Jolt の差異が上記リストにない場合、Godot のドキュメントページ [Jolt 物理を使用](https://docs.godotengine.org/en/stable/tutorials/physics/using_jolt_physics.html) を参照する。

## 関連 Skills

- `godot-2d-movement`による`CharacterBody2D`コントローラーの制御
- `godot-tilemap`によるタイル衝突形状とそのレイヤー
- `physics-tuning`によるエンジンに依存しない体験：タイムステップ、質量、ドラッグ、CCD、ジャイター
- `godot-3d-essentials`が3Dシーンに存在するボディを管理
- `godot-gdscript-headless-testing`を用いてPattern 3テストをCIで維持

## バージョンに関する注意

2026-11-03 まで確認済み。Godot 4.7.2-stable（2026-08-18 にリリース）に対応。

- 4.6以降で作成されたプロジェクトには、Jolt Physicsがデフォルトの3Dエンジンであり、古いプロジェクトはGodotPhysics3Dを維持している
- 4.7でJoltが`WorldBoundaryShape3D` `plane.d`の読み取り方法を逆転し、2D衝突形状に`one_way_collision_direction`を追加
- 上の`physics/jolt_physics_3d/*`設定は4.7.2で存在しています。

ソース：[Godot 4.6リリース](https://godotengine.org/releases/4.6)、[4.6から4.7へのアップグレード](https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.7.html)、[ProjectSettings @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/ProjectSettings.xml)、[Area2D @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/Area2D.xml)。
