<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# フォローアンドフレイミング

コンテンツ：
1. なぜ `1 - exp(-rate*dt)`（フレームレートに依存しないスムージング）なのか
2. 2Dリグ（完全）：デッドゾーン、リードアフター、バウンド
3. 3D第三人称オービット
4. 第一人称視点操作
5. マルチターゲットおよびグループフレイミング、スプリットスクリーン
6. カイネマティクスのブレンドとトランジション
7. 各エンジンのルート要約 (Godot 4.7, Cinemachine 3)

スニペットは Godot 4.7 および Unity 6.3 LTS と Cinemachine 3 で動作する

## 1. なぜ `1 - exp(-rate*dt)`（フレームレートに依存しないスムージング）なのか

単純な `pos = lerp(pos, target, k)` は `k` *フレームごと* を適用するため、144 FPS では1秒あたりに比べて 30 FPS では遠くにスムーズ化する——体験はハードウェアによって変わる。指数的スムージングにより、スムーズ化の速度 *秒ごと* が修正される。

```text
t = 1 - exp(-rate * dt)      # rate ≈ 5 (floaty) .. 12 (snappy)
pos = lerp(pos, target, t)   # identical convergence at any frame rate
```

極めて減衰されたスプリング (Unity `Vector3.SmoothDamp`、または手動で作成されたスプリング `smoothTime`) は、フレームレートに依存しない性質と速度連続性（オーバーシュートなし）を提供する。エンジンが提供する内蔵スプリング/スムージングを優先する。

## 2. 2Dリグ（完全）：デッドゾーン + リードアフター + バウンド

各フレームにおける操作順序（ターゲットの移動後に実行）

1. **デッドゾーン**（ボックスまたは円）を超える目標オーバーフローを計算 → オーバーフロー分だけフォーカスを移動します。
2. **フォワードプレビュー**: `focus += dir_of_motion * lookAheadDist` を追加するが、目標に向かって **フォワードプレビューのオフセットをスムーズに** を設定することで、視点が反転して画面がズレないようにする。
3. **スムーズ** をカメラに適用し、焦点（セクション1）に向ける。
4. **クリップ** を実行して、*可視矩形* が範囲内に残るようにする：カメラの中心を各軸で `[min + halfView, max - halfView]` に制限（視野を制限し、中心を制限しない）。

```gdscript
# Godot 4.7: clamp the VIEW, accounting for zoom and viewport size.
func _clamp_to_level(center: Vector2) -> Vector2:
    var half := get_viewport_rect().size * 0.5 / zoom
    return Vector2(
        clampf(center.x, level_rect.position.x + half.x, level_rect.end.x - half.x),
        clampf(center.y, level_rect.position.y + half.y, level_rect.end.y - half.y))
# If the level is smaller than the view on an axis, center on that axis instead of clamping.
```

調整項目：デッドゾーン `32–64 px`、リード `40–120 px` の緩和 `0.2–0.4 s`、スムージング `rate 6–10`.

## 3. 3D第三人称回転

- **リグ:** をキャラクターの肩または頭の高さに配置する不可視のピボットを作成し、ピボットに対してヨー、子オブジェクトに対してピッチを適用する。カメラはローカルZ軸上に `-springLength` を配置する。
- **衝突判定:** スプリングアーム (Godot `SpringArm3D`) を設置し、またはピボットから望ましいカメラ位置への遮蔽レイキャストを行い、最初のヒットまで短縮することで、カメラが壁に透過しないようにする。
- **ピッチクリップ:** ~`[-80°, +45°]` を適用し、カメラが床に反転したり埋もれたりしないようにする。
- **感度と反転設定：** 視線の感度とY軸の反転を公開（参照`input-systems`）。
- **シネマシン3(Unity 6.3 LTS):** が `CinemachineCamera`（名前空間 `Unity.Cinemachine`）に属し、**オービタルフォロー** コンポーネントと **シネママシンデオクルーダー**（衝突判定）を備えている；`CinemachineBrain` は `Camera` におけるカメラ間でブレンドされている。これは v2 の `CinemachineVirtualCamera` / `CinemachineCollider` 名前を置き換える。

## 4. フィーストパーソン視線

- ヨーは体を回転させ（移動が視線と一致する）；ピッチはカメラのヘッドだけを回転させる。
- ピッチを制限し、ロールが蓄積しないようにする。
- マウス：カーソルをキャプチャ（`Input.mouse_mode = Input.MOUSE_MODE_CAPTURED`）し、`InputEventMouseMotion.screen_relative` を読み取る。これはスケーリング設定によってスケールされない。
- スティック：応答曲線とデッドゾーン（`input-systems` を参照）を適用し、フレームレートスケーリングされた回転速度を適用する。

## 5. 複数ターゲット／グループのフレーム

- すべてのターゲットの境界ボックスを計算し、カメラをそのボックスの中心に配置する。
- **2D:** を使用してズームを設定し、ボックス（パディングを含む）がビューに収まるようにし、ズームの最小/最大値を制限します。
- **3D:** でカメラを後ろに動かす／FOV を調整してボックスに収める。Cinemachine 3 では、カメラのトラッキングターゲットを `CinemachineTargetGroup` に向け、`CinemachineGroupFraming` を追加してください。
- **スプリットスクリーン：** 1つのカメラ1人のプレイヤーが視界矩形にレンダリング；追加のレンダリングコスト（`performance-optimization`）を予算化する。

## 6. シネマブレンドおよびトランジション

- ゲームプレイカメラとカットシーンカメラの間を短時間でブレンド（ease-in-out）。Cinemachine はアクティブカメラの優先度を変更する際に自動的にブレンドを行う。Godot では、マーカー変換間のリグをトゥイーンするか、`current` カメラをフェードで切り替える。
- ハードカットやテレポート時にスムージング状態をリセットし、カメラがマップをスリングショットするのを防ぐ。

## 7. エンジンごとのリグ要約

Unity 列：Cinemachine 3.x、名前空間 `Unity.Cinemachine`。v2 コンポーネント (`CinemachineVirtualCamera`, `CinemachineCollider`, `CinemachineFramingTransposer`) は 3.x で非推奨となり、`CinemachineCamera`, `CinemachineDeoccluder`, `CinemachinePositionComposer` に移行しています。新しいコードではこれらを使用しないでください。`CinemachineDeoccluder` はターゲットを視界内に保ちます；`CinemachineDecollider` はカメラが交差する幾何学的形状から引き離します。

| 必要 | Godot 4.7 | Unity 6.3 LTS |
|------|-----------|---------|
| 2Dフォロー + スムージング + 限界 | `Camera2D` (`position_smoothing_*`, `limit_*`, `drag_*`) | `CinemachineCamera` + `CinemachinePositionComposer` (減衰、死ゾーン、プレビュー) + `CinemachineConfiner2D` |
| 3Dフォロー／オービット | ピボット + `SpringArm3D` + `Camera3D` | `CinemachineCamera` + `CinemachineOrbitalFollow` + `CinemachineDeoccluder` (または `CinemachineDecollider`) |
| 揺れ | 加算 `offset` from `game-feel` | `CinemachineBasicMultiChannelPerlin` (ノイズ)； `CinemachineImpulseSource` + `CinemachineImpulseListener` (衝突) |
| 範囲制限 | `limit_*` / 手動で範囲を制限 | `CinemachineConfiner2D/3D` |
| グループフレーム | 手動でボーディングボックス + ズーム | `CinemachineTargetGroup` + `CinemachineGroupFraming` |
| アドオンオプション | `PhantomCamera` (宣言型 2D/3D リグ) | 組み込みのCinemachine |
