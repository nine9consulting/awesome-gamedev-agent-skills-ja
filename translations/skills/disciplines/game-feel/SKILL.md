<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ゲームの感触（ジュース）

フィードバックが行動を売ります：一つのイベントに対して複数の短い、強調された反応を連続で発火させること。このスキルは、機能するメカニクスの上にその層を追加します。シミュレーション自体には変化を与えず、カメラの揺れやヒットストップのスケールは、体の移動やゲームプレイの論理を停止させません。

## 使いどころ

- ヒット、ジャンプ、着地、ダッシュ、アイテムの取得、死亡、ボタン押下などは機能しますが、弱い感じに見えます。
- 揺れ、ヒットストップ、スムーズ化、スクラッチとストレッチ、フラッシュ、バックストローク、数字のポップなどを追加または調整します。
- どの程度のジュースが適切かを決定し、揺れとフラッシュを減らすオプションを追加します。

**このスキルではない：** ジャンプコントローラーの数学 (`platformer`), 一般入力のバッファリングとリバインディング (`input-systems`), カメラフォロー、デッドゾーンおよびリードアヘッド (`camera-systems` がこのスキルが書いたオフセットを公開する、`audio-design`), ミックスとダック (`shader-programming`), シェーダーの溶解 (`godot-animation`), テイインとパーティクルノードAPI (`unity-animation`).

## 作業手順

1. **イベントのハンドルポイントを特定します。** Juiceは離散イベント（`hit`、`landed`、`picked_up`、`died`）に接続される。メカニズムがイベントを発行しない場合は、最初にシグナルまたはC#イベントを追加する。ポールで監視しない。
2. **各イベントに階層（タイア）を割り当てます。**（下記の表）に基づき、1つの`feedback(tier, pos)`呼び出しでその階層のバンドルを発火させることで、全体のゲームが比例するようにする。
3. **1イベントにつき2〜3チャンネルを開始します。** (音声、粒子、揺れ) を再生し、チャンネルを追加してイベントが読み込まれるまで続ける。ヒットストップと揺れは最も強力で、最も使われているため、衝突時に保持する。
4. **動きをすべてスムーズ化します。** オーバーシュート (`back`) はパップに、エイズアウトは落ち着きに、エイズインは予見にのみ使用する。
5. **ヒットストップ中に何が実行されるかを決定します。** タイムスケールはタイマー、スムーズアニメーションおよび`_process`/`Update`のデルタを遅くする。揺れの減衰およびUIのスムーズアニメーションは通常、実時間で行うべきであり、フローズンポーズは行わない。
6. **船のアクセスを切り替えます**：揺れ強度0～100％、フラッシュを減らし、カメラの動きを抑える。
7. **ヘッドレスチェックで確認し、目で確認します** でイベントを2回30 ms間隔で発火し、長期間の停止後にタイムスケールが1.0に戻ることを確認し、トラウマが`1 / decay`秒以内に0に達し、すべてのスケールTweenが正確にリセット値に終了する。その後、ユーザーにプレイを依頼し、ヒットが正しく読み取られているか、吐き気を感じているか、そして停止中に入力が正常に認識されているかを報告してもらう。

## 段階

| 段階 | 創傷 | ヒットストップ | 粒子効果 | 追加項目 | 事例イベント |
|------|:------:|:--------:|:---------:|-------|----------------|
| small | 0.10-0.20 | none | 0-4 | tick SFX | 足音、コイン、UI ホバー |
| medium | 0.30-0.50 | 0.04-0.06 s | 6-12 | flash | normal hit, landing, pickup |
| large | 0.70-1.00 | 0.10-0.15 s | 20-40 | flash, zoom, number | 物がくし、上司が殴り、死が、爆発 |

## パターン

### 1. 崩壊する心的外傷による画面の揺れ

```gdscript
# Godot 4.7 Camera2D script. Shake = trauma^2, so light hits barely move and heavy hits punch.
# Writes the camera OFFSET (visual only). Uses real time so the shake keeps decaying during
# hit-stop instead of freezing the camera off-centre.
# Camera2D.ignore_rotation defaults to true; set it false or the roll does nothing.
extends Camera2D
@export var decay := 1.2          # trauma lost per real second
@export var max_offset := Vector2(12, 8)
@export var max_roll := 0.1       # radians
@export var strength := 1.0       # player setting, 0..1
var trauma := 0.0
var _t := 0.0

func add_trauma(amount: float) -> void:
    trauma = clampf(trauma + amount, 0.0, 1.0)   # hits add; they don't reset

func _process(dt: float) -> void:
    if trauma <= 0.0:
        return
    var real_dt := dt / maxf(Engine.time_scale, 0.0001)
    trauma = maxf(trauma - decay * real_dt, 0.0)
    var shake := trauma * trauma * strength
    _t += real_dt * 30.0
    # Summed sines at unrelated rates: smooth, never a per-frame random buzz.
    offset = Vector2(max_offset.x * shake * sin(_t * 1.7), max_offset.y * shake * sin(_t * 2.3))
    rotation = max_roll * shake * sin(_t * 1.1)
    if trauma == 0.0:
        offset = Vector2.ZERO
        rotation = 0.0
```

Unity: `CinemachineBasicMultiChannelPerlin` `AmplitudeGain`/`FrequencyGain` を `trauma * trauma` から駆動し、`Time.unscaledDeltaTime` で減少；一時的なヒットには、ヒッター側に `CinemachineImpulseSource` を、カメラ側に `CinemachineImpulseListener` を使用する

### 2. 重なり合うヒットを生き延びるヒットストップ

```gdscript
# Godot 4.7. Slow time, restore after a REAL-TIME delay; only the newest call restores.
var _hit_stop_id := 0

func hit_stop(duration := 0.08, slow := 0.05) -> void:
    _hit_stop_id += 1
    var my_id := _hit_stop_id
    Engine.time_scale = slow
    # 4th arg ignore_time_scale=true: the timer still fires while the game is slowed.
    await get_tree().create_timer(duration, true, false, true).timeout
    if my_id == _hit_stop_id:       # a newer hit-stop owns the restore
        Engine.time_scale = 1.0
```

```csharp
// Unity. WaitForSecondsRealtime ignores Time.timeScale; WaitForSeconds never finishes at 0.
int _hitStopId;
IEnumerator HitStop(float duration = 0.08f, float slow = 0.05f) {
    int myId = ++_hitStopId;
    Time.timeScale = slow;
    yield return new WaitForSecondsRealtime(duration);
    if (myId == _hitStopId) Time.timeScale = 1f;
}
```

### 3. Squash, stretch and overshoot

```gdscript
# Godot 4.7. Keep area roughly constant: stretch one axis, squash the other, spring back.
func pop(node: Node2D) -> void:
    node.scale = Vector2(1.3, 0.7)
    var tw := node.create_tween()
    tw.tween_property(node, "scale", Vector2.ONE, 0.18) \
      .set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)   # overshoots past 1, settles
```

イベントが再発する場合、同じプロパティ（`if _tw: _tw.kill()`）上の前のTweenを殺すか再利用するか、あるいは2つのTweenが競い合い、ノードが誤ったスケールで終了する

## 注意事項

- **体を揺らすのではなくカメラを揺らす** では衝突と視覚的なターゲットのズレがずれてしまう。カメラオフセットまたは視覚のみのピボットを揺らす。
- **フレームごとにランダムなオフセット** は静電気のような音を出す。減衰するトラウマ値に基づいてノイズまたは合成サインを使用する。
- **ヒットストップが終了しない**：Unity `WaitForSeconds` または Godot タイマーで`ignore_time_scale`がなければ、タイムスケール0では進行せず、0.05ではわずかに進行する。リアルタイムで待機する。
- **重複するヒットストップ**（2回のヒット、30 ms間隔）では、最初のタイマーが2番目のフリーズ中にタイムを回復する。ただし、最新の呼び出しのみがタイムを回復する。
- **ヒットストップ中の中心外での揺れが停止する** がスケールされたデルタで減衰する場合。リアルタイムで減衰する（Godot `dt / Engine.time_scale`、Unity `Time.unscaledDeltaTime`）。
- **UI およびメニューTweenはヒットストップ中に進む** Godot `Tween.set_ignore_time_scale(true)`; Unity コルーチンに`Time.unscaledDeltaTime`を適用。
- **タイムスケールが音声を遅くしない** においてGodotまたはUnityで、長期間のフリーズでは衝突音が凍結した画面上で再生される。停止時間を短くするか、あるいは`AudioServer.playback_speed_scale`を下げることで対応する。
- **保持または複数ヒット攻撃のすべてのフレームにヒットストップが発生する**が衝突時にゲームをロックする。アクティブな停止中は、衝突が発生した場合をスキップする。
- **ジュースが元に戻らない**（スケールズドリフト、減衰しない振動）はフィードバックとして読み込まれなくなる。各効果の終了時にリセット値にスナップする。
- **ルーティン動作に過剰にジュースをかける**はめまいを引き起こし、実際の衝突を隠す。足音は小型レベルまたは何も与えられない。
- **入力がブロックされるフィードバック**による長時間のフリーズやキャンセル不可アニメーションは、遅延のように感じられる。フリーズ時間を0.15秒未満に抑え、その間の入力はバッファリングする。
- **フォトセンシティビリティの限界を越えて瞬時に通過する** 大きな明るいフラッシュは1秒あたり3つ以内（WCAG 2.3.1）に保たれなければならない。また、それらをテントに置き換えるオプションを提供すべきである。

## 参考資料

- `references/feedback-recipes.md`: より正確なスムーズ化のチェックシートが必要な場合、Unity に対してTweenパッケージなしのスムーズなポップ、フラッシュ、バウンス、数字のポップ、粒子のレシピ、またはエンジンごとのバインディング要約（Godot, Unity, Phaser）を参照

## 関連 Skills

- `camera-systems`: フォローおよびフレーミングを所有；このスキルはのみシェイクオフを書き込む
- `godot-animation`, `unity-animation`: Tween、AnimationPlayer および粒子API
- `audio-design`: 各フィードバックバンドルの音声レイヤー
- `physics-tuning`: キャンセル力と安定したタイムステップ。
- `platformer`: ジャンプの体験をコントロールする機能で、ジュースがトップに座っている状態。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Godot 4.7: `SceneTree.create_timer(time_sec, process_always, process_in_physics,   ignore_time_scale)`, `Tween.set_ignore_time_scale()`, `Camera2D.ignore_rotation` (デフォルト `true`); `Engine.time_scale` は `_process`/`_physics_process` デルタ、`Timer` および `SceneTreeTimer` をスケーリングするが、音声 (https://docs.godotengine.org/en/4.7/classes/class_engine.html) には影響しない。
- Unity 6.3 LTS と Cinemachine 3.1 (最新リリースは 3.1.8、2026年11月23日)：`CinemachineBasicMultiChannelPerlin`, `CinemachineImpulseSource`, `CinemachineImpulseListener` (https://packages.unity.com/com.unity.cinemachine).
- WCAG 2.2 の成功基準 2.3.1、3回のフラッシュまたは閾値以下 (https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html).
- トラウマベースの揺れは、Squirrel EiserlohのGDC 2016年の講演「Game Programmers for Math: Juicing Your Cameras With Math」を参考にしている。
