<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# カメラシステム

良好なカメラは、どのフレームレートでもスムーズに追従し、アクションをリードし、レベルの外側を表示せず、壁にクラッシュすることなく動作する。このスキルは、その技術をそれぞれのエンジンのカメラノードまたはリグに適用している。エンジンの組み込みリグを優先する。

## 使いどころ

- 2Dカメラはスムーズに追従し、小さな移動を無視し、動きをリードし、範囲内に留まるべきである。
- 3Dの第三人称のオービット制御または第一人称の視点制御、または複数のターゲットをフレームするもの。
- ジャッター、スナップ、動悸、またはカメラがレベルを越えて表示される問題を解決する。

**このスキルではない：** シャケの大きさとトリガー（`game-feel`；このスキルはオフセットのみを公開）、ボディ自体の物理ジャイアント（`physics-tuning`）、`Camera3D` および環境設定（`godot-3d-essentials`）、プレイヤーの移動（`godot-2d-movement` またはエンジンの移動スキル）、視線感度の入力カーブ（`input-systems`）を含む。

## コアワークフロー

1. **カメラがどのような役割を果たすかを決定する** プラットフォームゲーム（ジャンプをリードし、危険を確認）、上から見たゲーム（デッドゾーンで中心に配置）、第三人称視点（オービット＋衝突判定）、第一人称視点（視線のみ）。
2. **組み込みのリグを使用する**: Godot `Camera2D` のスムージング、制限およびドラッグマージン、または `SpringArm3D`；Unity シネマシーン3（`CinemachineCamera` および Position Composer、Orbital Follow、Deoccluder、Confiner）を使用。リグが行えない部分のみ手動で調整する。
3. **スムーズに`1 - exp(-rate * dt)`**または極端に減衰したスプリング(`SmoothDamp`), 1フレームあたりの固定`lerp(a, b, 0.1)`を決めることがない。
4. **デッドゾーンを追加し、プレビューを先読みする** が目標へスムーズに近づくように設定され、方向の逆転によるウィップを防ぐ。
5. **視界を制限する、中心を制限しない** がレベル矩形に合わせる際、ズームを考慮する。
6. **3Dの場合、視線と衝突判定を分離する**: インピュータの回転（ヨーとピッチ）をピボットを中心に、スプリングアームまたはレイがカメラを引き寄せ、ピッチをカーブする。
7. **ターゲットが移動した後に更新する**（遅延更新または物理演算後）で、物理演算が有効な場合、ターゲットの補間されたトランスフォームにフォローする。
8. **実行可能なチェックで確認し、目で確認する** ステップして、ターゲットが 300 px/s で 2 秒間 `dt = 1/30` に、そして `dt = 1/144` に移動するようにして、カメラがターゲットをどれだけ追いついていないかを比較する。`rate = 8` 指数平滑化では遅れが約 33 px および 37 px であり、固定 `lerp(..., 0.1)` の場合、約 90 px および 19 px となる。これはフォローアイテムがフレームレートに依存していることを示している。次に、ユーザーがコーナー、壁、レベルの端に低速および高速フレームレートで突入し、ジャイター、ピーク、またはスナップの有無を報告してもらう。

## パターン

### 1. Godot 2D内蔵フォロー: スムーズ化＋境界値（最初は手動で実装しない）

```gdscript
# Godot 4.7 Camera2D. Engine-provided smoothing + hard limits + drag margins.
@onready var cam := $Camera2D
func _ready() -> void:
    cam.make_current()
    cam.position_smoothing_enabled = true
    cam.position_smoothing_speed = 6.0           # higher = snappier; lower = floatier
    cam.limit_left = 0; cam.limit_top = 0        # clamp to the level rect (pixels)
    cam.limit_right = level_width; cam.limit_bottom = level_height
    cam.drag_horizontal_enabled = true           # built-in deadzone via drag margins
```

### 2. フレームレートに依存しないスムーズフォロー（手動で実装した場合）

```gdscript
# RIGHT: exponential smoothing — same feel at any FPS. `rate` ~ 5..12.
func _follow(dt: float) -> void:
    var t := 1.0 - exp(-rate * dt)               # converges correctly regardless of dt
    global_position = global_position.lerp(target.global_position, t)
# WRONG: global_position = global_position.lerp(target.global_position, 0.1)
#        → faster smoothing at higher FPS; different feel on every machine.
# Unity 6.3 LTS: Vector3.SmoothDamp(transform.position, target.position, ref vel, smoothTime) in
# LateUpdate gives the same spring behavior with built-in frame-rate correction.
```

### 3. デッドゾーン＋先読み（プレイヤーをリードし、ジャイアントを無視）

```gdscript
# Camera only chases once the target leaves the deadzone box, then aims AHEAD of motion.
func _camera_target(dt: float) -> Vector2:
    var to := target.global_position - _focus
    var dz := deadzone_half_extents                  # e.g. Vector2(48, 32)
    # Only move the focus by the overflow beyond the deadzone (per axis).
    _focus.x += clampf(absf(to.x) - dz.x, 0, INF) * signf(to.x)
    _focus.y += clampf(absf(to.y) - dz.y, 0, INF) * signf(to.y)
    var lead := target.velocity.normalized() * look_ahead_dist    # aim ahead of travel
    return _focus + lead
```

### 4. 3D第三人称の回転で衝突判定による押し込み

```gdscript
# Godot 4.7. Yaw/pitch a pivot; a SpringArm3D auto-pulls the camera in when blocked.
func _unhandled_input(e):
    if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
        # screen_relative is unscaled; `relative` is scaled by the stretch settings, so
        # sensitivity would change with window size. The docs recommend screen_relative
        # for captured-mouse aiming.
        _yaw -= e.screen_relative.x * sensitivity
        _pitch = clampf(_pitch - e.screen_relative.y * sensitivity,
                        deg_to_rad(-80.0), deg_to_rad(45.0))       # clamp pitch!
func _process(_dt):
    pivot.rotation = Vector3(_pitch, _yaw, 0)
    # $SpringArm3D handles wall collision: set spring_length + collision_mask; the child
    # Camera3D slides in automatically. RIGHT: spring arm. WRONG: camera clips through walls.
# Unity 6.3 LTS: a Cinemachine 3 CinemachineCamera (namespace Unity.Cinemachine) with an Orbital
# Follow + Cinemachine Deoccluder; the CinemachineBrain on the Camera blends automatically.
```

### 5. スクリーンシェイクハック（所有するトリガーは`game-feel`内に存在）

```gdscript
# Expose an additive offset the game-feel trauma model writes to; follow + shake compose.
var shake_offset := Vector2.ZERO                 # set each frame by game-feel (trauma^2 * noise)
func _apply(final_focus: Vector2) -> void:
    global_position = final_focus + shake_offset  # shake rides ON TOP of smooth follow
# Unity Cinemachine 3: CinemachineBasicMultiChannelPerlin (AmplitudeGain/FrequencyGain) for
# continuous noise driven by trauma; for one-off impacts, a CinemachineImpulseSource on the
# hitter plus a CinemachineImpulseListener on the camera.
```

## 注意事項

- **1フレームあたり`lerp(pos, target, const)`** はフレームレートに依存する：30 FPS では緩やかで、144ではスムーズ。`1 - exp(-rate * dt)` または `SmoothDamp` を使用する。
- **物理ボディを追いかける際のジャイター**：体は物理ターンで動く (60 Hz) であり、カメラは表示レートで動く。物理補間 (Godot `physics/common/physics_interpolation`) を有効にし、`_process` (`get_global_transform_interpolated()` 3Dの場合) における体の補間された変換を追う、または`Camera2D.process_callback = CAMERA2D_PROCESS_PHYSICS`で物理ステップに追う。両者の混合がジャッジを引き起こす。
- **1フレーム遅延**は、ターゲットが移動していない状態で通常の更新中に追跡する。`LateUpdate` (Unity) または移動と物理処理が解決された後に追跡する。
- **カメラが移動するプレイヤーに親付けられている**はすべての衝突を継承し、補間を戦う。カメラは独自のブランチ（または`top_level = true`）に置き、コードまたはリグで追跡する。
- **センターをclampするのではなく、ビューをclampする**は、端に黒い部分を表示する。`[min + half_view, max - half_view]`にクリップし、レベルがビューより小さい軸すべてで中央に配置する。
- **ツイッター系ゲームではデッドゾーンなし**は、微細な移動ごとにカメラを揺らす。箱型のデッドゾーンと円型のデッドゾーンは異なる感覚を与えるため、意図的に選択する。
- **ピッチがアンクランプされている**はカメラを頂点の上に反転させる。オービットの場合、約 -80° から +45°、最初の視点の場合、±80°
- **ウィンドウサイズによってマウスリーダーの感度が変化する** における Godot: `InputEventMouseMotion.relative` はスケーリング設定によってスケールされる；`screen_relative` を参照してマウスキャッチアイマイングを確認する。
- **壁を透過する** における 3D: スプリングアームまたは遮蔽レイを使用し、カメラのネアプレーン半径よりわずかに大きいプローブ半径を設定する。
- **テレポートまたはリスポーン後にスリングショット**: カメラがスムーズにレベルを横切る。ハードカットを行い、スムージング状態（Godot `Camera2D.reset_smoothing()`）をリセットするか、意図的にフェードインを実行する。
- **フォロー対象にシェイクが組み込まれている** が戦闘のフォローに揺れをもたらす。まずフォローをスムーズにし、最後に揺れオフセットを加える。

## 参考資料

- `references/follow-and-framing.md`: スムーズ化の導出値を読み取り、完全なデッドゾーン＋予見値＋境界値2D機構、オービットおよび第一人称詳細、グループフレーム、スプリットスクリーン、カットシーンのブレンド、およびGodot/Cinemachine 3コンポーネントマッピング表。

## 関連 Skills

- `game-feel`: シェイクトラウマおよびトリガー；このスキルのオフセットを記録。
- `godot-2d-movement`, `godot-3d-essentials`: カメラがフレームするプレイヤーと世界。
- `physics-tuning`: フォローされているボディのタイムステップおよびインターパレート。
- `input-systems`: ロックセンシティビティ、反転およびステイクレスポンスカーブ。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Godot 4.7: `Camera2D.position_smoothing_*`, `limit_*`, `drag_*`, `process_callback`, `reset_smoothing()`; `InputEventMouseMotion.screen_relative`; 物理演算のインターパレートおよび手動カメラインターパレート。
  https://docs.godotengine.org/en/4.7/tutorials/physics/interpolation/advanced_physics_interpolation.html.
- Unity 6.3 LTS と Cinemachine 3.1 (3.1.8 が最新リリース、2026年11月23日；名前空間 `Unity.Cinemachine`）。2.x の名前 `CinemachineVirtualCamera`, `CinemachineCollider`, `CinemachineFramingTransposer` は 3.x で非推奨となった (https://packages.unity.com/com.unity.cinemachine）。
- PhantomCamera (Godot アドオン) 最新リリース v0.12、2026年11月17日（Godot 4.4 以降が必要；`dead_zone_width`/`dead_zone_height` が `Vector2` となった）(https://github.com/ramokz/phantom-camera/releases/tag/v0.12）。
