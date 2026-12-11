<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# フィードバックレシピ

コンテンツ：
1. トラウマモデルとチューニング範囲
2. エアスリープシートと、TweenパッケージなしでUnityに緩やかなポップを適用
3. フィードバックメニューの残りの部分(フラッシュ、ノックバック、数字のポップ、粒子、フリーズ)
4. アクセシビリティのトンジャス
5. エンジンごとの拘束力の概要

スニペットはGodot 4.7およびUnity 6.3 LTSをターゲットとしている

## 1. トラウマモデル(なぜシェイクが気持ちいいのか)

1つの`trauma`値を`[0, 1]`で追跡する。イベントが**追加**を引き起こし、その値は各フレームで**劣化**線形に増加する。実際の揺れ量は`trauma^2`（または`trauma^3`）であるため：

- 小さな出来事や頻繁な出来事が画面をかすかにかすかに(低外傷、四角形→小さじ)、
- 大きな出来事が辛い(高外傷、四角形→ほぼ満足)
- **常に終了** を独自にシェイクする。トラウマ値は0に減少する。

オフセットと回転は`max_* * shake * noise(t)`。時間軸上でノイズ関数またはサマリーされたサインをサンプルする — 1フレームごとに新しい`rand()`を生成するのは、揺れではなく鋭いブズを生む

```gdscript
# 1D value-noise-ish sampler without an addon: layered sines at incommensurate rates.
func _shake_axis(seed: float, t: float) -> float:
    return 0.6 * sin(t * 11.0 + seed) + 0.4 * sin(t * 23.0 + seed * 2.0)
```

調整可能な初期値：`max_offset = (8..16, 6..10) px`、`max_roll = 0.05..0.12 rad`、`decay = 1.0..1.5`トラウマ/秒、ヒットごとのトラウマ`0.15`（軽）→`0.8`（重）

## 2. エイズシート — どのカーブがどの用途に適するか

| 目的 | エイズ | Godot `Tween` | 補足 |
|------|------|---------------|-------|
| UI/要素の「ポップ」 | オーバーシュート | `TRANS_BACK`, `EASE_OUT` | 目標を越えて射出し、戻る |
| バウンス、活気ある着地 | バウンス／弾性 | `TRANS_ELASTIC`/`TRANS_BOUNCE`, `EASE_OUT` | 稀に使用すべき；カートゥニッシュに見える |
| settling / 减速 | ease-out | `TRANS_CUBIC`/`TRANS_QUAD`, `EASE_OUT` | "来止まる" のデフォルト値 |
| anticipation / wind-up | ease-in | `TRANS_CUBIC`, `EASE_IN` | 高速動作前の緩やかな開始 |
| A→Bの両端を滑らかに | ease-in-out | `TRANS_SINE`, `EASE_IN_OUT` | カメラの移動、メニューのスライド |

Unity6.3  LTSライブラリが内蔵されていません。オプションはお好みで順に設定:  `Vector3.SmoothDamp`春らしいフォロー用に、 `Mathf.SmoothStep`プロジェクトがすでに使用している場合、コロウチン、アニメーターカーブ、またはサードパーティ製の2つのパッケージで簡単に手巻きで簡単に使用できます。 そのままにしてください  *カーブの選択*ツールに関わらず同じ。

```csharp
// Unity 6.3 LTS: an eased scale "pop" in a coroutine (no external deps).
static float EaseOutBack(float k) {                     // 0 -> 1, peaks ~10% past 1
    const float c1 = 1.70158f, c3 = c1 + 1f;
    float m = k - 1f;
    return 1f + c3 * m * m * m + c1 * m * m;
}

IEnumerator Pop(Transform t, float dur = 0.18f) {
    var squash = new Vector3(1.3f, 0.7f, 1f);            // squash on the event
    for (float e = 0f; e < dur; e += Time.deltaTime) {
        // Unclamped, so the overshoot past Vector3.one survives the lerp.
        t.localScale = Vector3.LerpUnclamped(squash, Vector3.one, EaseOutBack(e / dur));
        yield return null;
    }
    t.localScale = Vector3.one;
}
```

## 3. フィードバックメニューの残りの項目

- **Flash:**ヒット時にスプライト/素材を1～3フレームに白く着色(`modulate`/material color)、その後、再び2つ。 安くて、とても手ごたもり。
- **カウンター：** にヒットノーマル方向からイミュースを適用し、カーブと短い時間で制限；`physics-tuning` の安定性を任せること。短いコントロールロックアウトを組み合わせ、長時間のロックアウトは避ける。
- **数値/テキストポップ：** にダメージナンバーをスポーンし、増加・フェードアウト・緩和を実行；水平方向のズレをランダムに設定することで、重ねたヒットが広がるようにする。
- **パーティクル：** に接触点で短いバースト（スパーク、ダスト、破片）を発生させる。それらをプール（`performance-optimization`）し、1回のヒットごとにインスタンス化して解放しない。
- **フリーズフレーム：** にヒットストップを適用し、重要度に応じて持続時間を調整（0.04秒（軽）→0.15秒（重））。選択的に攻撃者とターゲットだけをフリーズし、全体世界をフリーズしない。
- **予備動作とフォロースルー：** に大きな行動の前後に小さな準備と落ち着きをもたらす。これはアニメーションであり、コードではない（エンジンアニメーションスキル）。
- **色調変化/ビンテージ/ズームパンチ：** に大きな瞬間に対してポストプロセスでわずかなずれを加える。ただし短時間で終わらせる。

## 4. 設定のアクセシビリティ（これらのスイッチを搭載）

- **画面の揺れを減らす** （トラウマ出力に0～100%の設定を乗算、デフォルトは~60～80%）。
- **フラッシュを減らす／無効にする** （フォトセンシティビティ）— 白いフラッシュを静的テントに置き換える。フラッシュがオンであっても、大面積のフラッシュは1秒間で3回以内に抑えなければならない（[WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) 一般フラッシュしきい値；[Xbox アクセシビリティガイドライン 118](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/118) フォトセンシティビティ）
- **カメラの動きを減らす** — シャケを切り、ロールとズームでパンチを実行する.

これらは`game-ui-ux`（設定メニュー）および`input-systems`（アクセシビリティセクション）とペアで動作する

## 5. エンジンごとのバインディング要約

- **Godot 4.7:** `create_tween()` + `tween_property().set_trans().set_ease()`；`GPUParticles2D/3D`ワンショット；`Engine.time_scale` + `ignore_time_scale`タイマー；`Camera2D.offset`でのシェイク
- **Unity 6.3 LTS:** コルーチン + `SmoothDamp`/カーブ（またはTweenパッケージ）；`ParticleSystem.Play()`；`Time.timeScale` + `WaitForSecondsRealtime`；`CinemachineBasicMultiChannelPerlin`による揺れを`trauma^2`の振幅/周波数で制御、または`CinemachineImpulseSource.GenerateImpulse()`で一時的な衝撃（参照`camera-systems`）。
- **ウェブ（Phaser/Pixi/three）：** をエンジン／ライブラリの tween でアニメーション；`this.cameras.main.shake()` に Phaser；その他の場所では `requestAnimationFrame` によってスムーズに変化する.
