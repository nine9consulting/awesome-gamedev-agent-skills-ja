<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 固定ステップ、補間、CCD、および安定性

コンテンツ：固定フレーム間隔の理由；積分ループ；レンダリングの補間；サブステップ；連続衝突検出；ソルバー反復と安定性；睡眠状態；安定性チェックリスト。

## 固定フレーム間隔の理由

数値積分と衝突判定はステップサイズに敏感である。変動する`dt`の場合は、30と144 FPSでのシーンの挙動が異なる——スプリングがエネルギーを蓄積し、高速物体がトンネルしやすく、積み重ねた物が異なるように安定する。**定常** `dt` により、シミュレーションが一貫し、さらに再現性が高まる。

## 積分ループ（エンジン中立）

エンジンがこれを行っています。これを理解することで設定の意味がわかります。

```python
PHYSICS_HZ = 60
FIXED_DT = 1.0 / PHYSICS_HZ
accumulator = 0.0
MAX_STEPS = 5            # cap to avoid the "spiral of death" after a hitch

def frame(render_dt):
    global accumulator
    accumulator += min(render_dt, FIXED_DT * MAX_STEPS)   # clamp giant dt spikes
    steps = 0
    while accumulator >= FIXED_DT and steps < MAX_STEPS:
        store_previous_state()        # for interpolation
        physics_step(FIXED_DT)        # ALL simulation uses the constant dt
        accumulator -= FIXED_DT
        steps += 1
    alpha = accumulator / FIXED_DT    # leftover fraction toward the next tick
    render(interpolate(prev_state, curr_state, alpha))
```

- 1フレームあたり0、1、または複数の物理ステップを実行するのは正常で正しい。
- `render_dt`（および`MAX_STEPS`）の範囲を制限することで、遅いフレームが数十回のステップを要求しなくなる。これによりゲームがさらに遅くなる「死のスパイラル」を回避できる。
- クランプのコスト：レンダリングが`PHYSICS_HZ / MAX_STEPS` FPSを下回ると、ゲームが遅延モードで動作する。Godotの対応は`physics/common/max_physics_steps_per_frame`（デフォルト8；チックレートを大幅に上げた場合はこれを上げる）；Unityの対応は*許容される最大フレーム間隔*であり、フレームごとの`FixedUpdate`呼び出しを`maximumDeltaTime / fixedDeltaTime`に制限する。

## レンダリング補間

レンダリングフレームが物理シミュレーションのターンに正確に合致することはほとんどありませんので、物理変換をそのまま描画するとスムーズさが失われます。前の物理状態と現在の物理状態の間の*視覚*を`alpha`で補間してください。

```
visual_pos = lerp(prev_pos, curr_pos, alpha)
visual_rot = slerp(prev_rot, curr_rot, alpha)   # rotations: spherical lerp
```

これにより1ステップの物理遅延が発生するが、ジャッジの不自然さを解消する。エンジンはこれを直接公開している：Unity `Rigidbody.interpolation = Interpolate`（または`Extrapolate`）、Godot `physics/common/physics_interpolation` / `get_physics_interpolation_fraction()`。組み込み機能を優先し、エンジンがカバーしていないオブジェクトについては手動で実装する。テレポート後は履歴をリセットする（移動後にGodot `reset_physics_interpolation()`を実行；手動実装版では`prev_state = curr_state`を設定）

## サブステップ

非常に速い体や硬い関節の場合、各物理演算をサブ分割してNのサブステップ(小さい)にします `dt`) 正確さのため、  CPUコスト。 多くのエンジンは、最大サブステップ/ソルバーサブステップカウントを公開します。 高速または硬直したシステムが不適切な行動をしたときは上げ、保存するために下げます CPU.

## 連続衝突検出(CCD)

離散衝突テストは1ステップごとに位置を検証する。物体が1ステップあたり自身の厚さを超える距離を移動すると、薄いコライダーを完全に通過してしまう（トンネリング）。CCDは物体の移動方向に沿ってスキャンし、最初の接触を検出する。

- CCD を必要とする物体（小さい・速いもの：弾、球）にのみ有効にする（離散チェックよりもコストが高い）
- モードは異なる：静的幾何学のみに適用するスweep、または動的物体にも適用する（より高コスト）。ケースに合った最も安いモードを使用する。Unity はそれらを `Continuous`（静的幾何学のみ）、`ContinuousDynamic`（静的および動的）、`ContinuousSpeculative`（静的および動的だが、より安いが「幽霊衝突」と呼ばれる現象を引き起こす可能性がある）と名付けている。Godot `RigidBody3D.continuous_cd` はブール値；`RigidBody2D.continuous_cd` は `CCD_MODE_DISABLED`、`CCD_MODE_CAST_RAY` または `CCD_MODE_CAST_SHAPE`。4.7.2バージョンのGodotテストでは、レイモードが薄い壁に小さな高速円を停止させた。
- 補完的な修正：最大速度を制限して `speed / PHYSICS_HZ < thinnest_collider`；薄い壁を厚くする；PHYSICS_HZを上げる。弾については、フレームの運動方向にレイまたは形状をキャストすることが、高速剛体の使用よりも簡単である。

## ソルバー反復と安定性

拘束解決器は各ステップで固定された回数のイテレーションを実行する；イテレーション数が増えると、スタックやジョイントがより硬くなり、安定性が高まるが、CPU のコストが増える。

- **爆発/貫通スタック**：ソルバー（位置/速度）の反復回数を増やす。コントロールの場所：Unity `Physics.defaultSolverIterations`（デフォルト6）および`defaultSolverVelocityIterations`（デフォルト1）、または各ボディごと。Godot 4.6以降では、新しいプロジェクトが**ジャルト物理**（`physics/3d/physics_engine`）で作成されます；Joltを使用する場合は`physics/jolt_physics_3d/simulation/velocity_steps`（デフォルト10、2以上を維持してください、摩擦が機能しなくなる）および`position_steps`（デフォルト2）— `physics/3d/solver/solver_iterations`はGodotPhysics3Dにのみ影響します。
- **極端な質量比**（例：岩の下に置かれた軽い羽）は本質的に不安定です — できるだけ1:10の比以内に保ってください。
- **揺れる静止接触**：小さな接触オフセット／許容貫通を有効にし、ボディが眠るよう設定してください。

## 睡眠状態

静止しているボディは**睡眠**（シミュレーションを停止）すべきです。これによりCPUが節約され、静止物体におけるマイクロジャッターが防止されます。線形および角運動量の睡眠しきい値および睡眠までの時間の調整を行い、ゲームプレイに重要なボディが適切なイベント（衝突、力の適用）で目覚めるようにしてください。

## 安定性チェックリスト

- 物理的に固定ステップで実行；描画は補間されている。
- `render_dt` およびステップ数は、ジャイロ（ジャイロの不具合）を防ぐために制限される。
- CCD を高速・小型物体に適用し、最大速度を制限する。
- 質量比は控えめ；gravity_scale/抵抗は操作感に合わせて調整し、質量を調整するものではない。
- ソルバー反復回数がスタック／ジョイントの要求に十分である。
- 睡眠機能が適切なしきい値で有効になっている。
- 衝突レイヤ／マスクマトリクスが両方向で検証されている。
- 低速および高速フレームレートでのテストを行い、CPU ロード下で検証した。
