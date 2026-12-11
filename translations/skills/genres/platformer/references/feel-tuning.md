<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# プラットフォーム操作のチューニング（深さ）

`SKILL.md`の奥深さ。エンジンに依存しない擬似コード；数学は標準的な運動学である。結果（高さのタイル数、頂点までの秒数）で調整し、その後`scripts/jump_tuner.py`から物理値を読み取る。

コンテンツ：
1. ジャンプ物理と半ステップインテグレーターの導出
2. 可変ジャンプ高さ：ホールド（サステイン）モデル
3. アペックスハングと高速落下
4. コーナー補正
5. 一方向プラットフォームとドロップスルー
6. エンジンごとの移動プラットフォーム
7. カメラフォロー（ポインタ）
8. 教えることと進度の管理
9. 壁に滑り落ちるおよび壁にジャンプする

## 1. ジャンプの物理を導出

ジャンプは単なる投射運動である。デザイナーが実際に感じることができる2つの値 — **頂点の高さ** `h` と **頂点に達するまでの時間** `t` — を選択し、残りを計算する。y軸が下向き（ほとんどの2Dエンジン）の場合：

```
gravity        g  = 2h / t²
jump_velocity  v0 = -2h / t          # negative = upward
peak reached after t seconds; total airtime ≈ 2t (symmetric gravity)
```

非対称な重力は、頂点の高さを変えずに落下を上昇より速くする:

```
rise_gravity = g
fall_gravity = g * fall_multiplier   # 1.5–2.0 feels good
# airtime shortens; the arc looks like a fast, weighty drop after a quick pop up.
```

ジャンプ速度がわかっている場合、高さを求めるには：`h = v0² / (2g)`

これらの式は連続運動を記述します。 ゲームはステップで統合され、通常の「速度に重力を加え、次に位置に速度を追加する」と、ピークを短く更新する `v0 · dt / 2`: で  56 pxジャンプと0.35秒の頂点(〜) 2.7 pxで  60 Hzそして〜 5 pxで 30 Hz. 固定ティック物理は、すべてのマシンで同じエラーを保ちます(目で調整して受け入れます)。 設計した高さを正確に把握するには、移動前に重力の半分を、次に半分を塗布してください。

```python
velocity.y += 0.5 * g * dt
position.y += velocity.y * dt       # or move_and_slide() / CharacterController.Move here
velocity.y += 0.5 * g * dt
```

## 2. 変動ジャンプ高さ：保持（継続）モデル

リリースカットは`SKILL.md`のデフォルトです。精度の高いプラットフォームゲーム（例：Celeste）では、ボタンが保持されている間は発進速度を保持し、一定時間まで保持し、リリースまたは天井に衝突したときに保持を終了します。この場合、タップ時の高さは重力のみによって決まり、それゆえ小さくなります（Celesteの数値では、完全ジャンプの約25%）であり、完全ジャンプの高さは重力だけでなく保持時間にも大きく依存します

```python
# On jump: start the hold.
velocity.y = -LAUNCH_SPEED
hold_ticks = round(HOLD_TIME * TICK_RATE)        # Celeste: 0.2 s

# Every tick, after applying gravity:
if hold_ticks > 0:
    if jump_held and not hit_ceiling:
        velocity.y = min(velocity.y, -LAUNCH_SPEED)  # keep rising at launch speed
        hold_ticks -= 1
    else:
        hold_ticks = 0                           # release or bonk ends the hold for good
```

このモデルでは、完全ジャンプ高さ＝`LAUNCH_SPEED * HOLD_TIME`＋自由上昇`LAUNCH_SPEED^2 / (2g)`（頂点での保持時間によって減少）となるため、`jump_tuner.py`の高さと時間の解は直接適用できません。完全ジャンプ高さのためには保持時間を調整し、タップ高さのためには重力値を調整します

## 3. 頂点での吊り下げと急な落下

```python
# Reduced gravity near the apex gives a moment of extra air control ("hang time").
if abs(velocity.y) < APEX_THRESHOLD and not on_floor:
    g = g * 0.5

# Optional fast-fall: holding Down past the apex increases downward gravity.
if holding_down and velocity.y > 0:
    g = g * 1.5
```

## 4. 角の補正（天井および端の微調整）

上昇中のジャンプが角を1ピクセル程度クリップした場合、プレイヤーはゲームが『粘着』であると感じてしまう。その代わりに、ジャンプを完全に止めるのではなく、プレイヤーを角を越えて微調整するようにする:

```python
# On hitting a ceiling while rising, if only the outer 1–4 px are blocked, shift the body
# sideways into the free space and keep the upward velocity. Test both directions, at the
# position the body is trying to move to this step.
if blocked_overhead and velocity.y < 0:
    target = position + Vector2(0, velocity.y * dt)
    for offset in (1, 2, 3, 4):                        # smallest nudge first
        for side in (-1, +1):
            if free_at(target + Vector2(side * offset, 0)):
                position.x += side * offset
                break                                  # keep rising; don't zero velocity.y
        else:
            continue
        break
```

ブロックされた部分がコーナーの場合のみわずかに調整し、プレイヤーが固体の天井の下に数ピクセル以上存在する場合は調整しないでください。4 pxの上限がその制限を実現しています

ランドイングエッジにおける同じ考え方（数pxの「ledge grab」／スナップ）により、プラットフォームが広いように感じられる

## 5. 一方向プラットフォームとドロップスルー

- プラットフォームの衝突を一方向としてマークします(プレイヤーが上方にいて下へ移動している場合にのみ、固体です)。 エンジンが直接これを公開する――手で動かさないで( Godot`CollisionShape2D.one_way_collision`,   Unity`PlatformEffector2D`**一方向プラットフォームを使用**,  Phaserアーケード `body.checkCollision.down`,  `.left`そして  `.right`プラットフォーム上で false に設定するか、またはその側面が依然としてブロックします。
- **ドロップスルー：**プレイヤーが一方通行のプラットフォームでダウン+ジャンプを保持しているとき、その衝突を0.1～0.2秒(またはプレイヤーのトップがプラットフォームの下を通過するまで)無効にし、その後再度有効にします。 で Godotプラットフォームのレイヤーをプレイヤーのレイヤーからクリアしてください  `collision_mask`その窓は形を無効化するのではなく、他の体がまだその上に着地する。

## 6. 動くプラットフォーム

- プレイヤーを運ぶ：プレイヤーがそのプラットフォームのフレームごとのデルタに加算され、そのプラットフォームを乗って移動するようにする
- ジャンプ時にプラットフォームの速度をプレイヤーに適用することで、動くプラットフォームからの飛び出しに物理的な感覚を与える。水平速度の継承を上限値で制限し、プレイヤーを無制限に飛ばさない
- **エンジンが既に実装している機能を確認した上で、いずれも追加しない**Godot4.7  `CharacterBody2D`床の上のボディをフォローしてください  `platform_floor_layers`期間中  `move_and_slide()`デフォルトでは、プラットフォームを離すときの速度が加算されます。`platform_on_leave =   PLATFORM_ON_LEAVE_ADD_VELOCITY`;  `ADD_UPWARD_VELOCITY`下向きの部分を落とし、  `DO_NOTHING`オフにしてください。 プラットフォームを次のように移動してください  `AnimatableBody2D`つまり、速度を報告する。  Phaserアーケードは、プラットフォームが動かない状態のときにライダーを水平方向に運ぶ  *dynamic*動いている体()`body.friction`デフォルト `(1, 0)`); 静的なボディは無効です。 Unity's  `CharacterController`ライダーを乗せないでください。デルタを自分で追加してください。

## 7. カメラのフォロー（ポインタ）

プラットフォームゲームのカメラには、デッドゾーン、向きを向いた方向の予見、フレームレートに依存しないスムージング、およびレベル境界の制限が必要です。垂直方向のフォローは通常のジャンプ中にロックまたは遅延されます。この処理は`camera-systems`のスキルが担当しており、ここでは再構築せず、それを読み込みます

## 8. 教育とペース（`level-design`へ手渡し）

- 1つのメカニズムを孤立して導入し、プレイヤーが安全に練習できるようにし、*then* それを既知のメカニズムと組み合わせる。同じ危険状況で2つの新しい要素を導入しない。
- 最初の致命的な危険物を、失敗が安い場所（チェックポイントの近く、長距離の再通過を避ける場所）に配置する。
- チェックポイント間のセグメントは初期段階では短く、後期では長くする。リスポーンは即時である必要がある。

## 9. 壁滑りと壁ジャンプ

壁の移動は既存のジャンプ解決器の一部として扱い、独立したジャンプスクリプトとはしない。固定物理ターンと入力の保持エッジを使用する。以下は、Y軸が下向きの静的垂直壁に対するエンジンに依存しない擬似コードである。コントローラー状態を名前として使用している。接触検出をプロジェクトの衝突判定システムにバインドする。壁と床・天井を接触法線で区別し、最新の物理ステップの接触情報または明示的なプローブを使用する。プレイヤーが押していない場合、衝突フラグが消える可能性がある。

最後の有効な壁側（`-1` 左、`+1` 右）を記憶し、短い**wall-coyote** ウィンドウで保持する。プレイヤーが壁を離れた後は、記憶された接触情報をもとにスライド摩擦を適用しない。両側が接触している狭い通路の場合、プレイヤーが押している側を決定的に選ぶ。リスポーン、テレポート、シーン変更時に壁の状態をクリアする。

| カーブ | 実験の開始時点、普遍的なデフォルトではない |
|------|---------------------------------------------|
| 壁ジャンプのウィンドウ | 0.08–0.12 s |
| 壁ジャンプの高さ | 約0.8 × 地面ジャンプ高さ |
| 水平方向のキック速度 | 約1.25倍のラン速度 |
| キック後のステアリングロック | 0.10–0.15 s |
| スライド時の最大落下速度 | 通常の終端速度の約0.2倍 |
| 壁接触時に空気ジャンプをリフレッシュ | 明示的なブール値；falseは限定された空中ジャンプを保持 |

高さから上昇速度を導く：`-sqrt(2 * rise_gravity * WALL_JUMP_HEIGHT)`。これらの値はレベルの世界単位で調整します。壁に接触した際に空気ジャンプを再読み込みすることで、長距離の登り道を可能にします。再読み込みしない場合、既存の空気ジャンプの予算が重要になります。この例では、壁ジャンプ自体が**否定**の空気ジャンプを消費します

```python
# At each fixed tick, before moving. side is current contact; 0 means no wall.
# Grace windows are tick stamps as in SKILL.md Pattern 1 (X_TICKS = round(X * TICK_RATE));
# stamps start at NEVER and, with air_jumps_left, persist between ticks.
tick += 1
steering = tick > steer_lock_until
if jump_pressed_this_tick:
    last_press_tick = tick
if on_floor:
    last_ground_tick = tick
    air_jumps_left = MAX_AIR_JUMPS
    last_wall_tick = NEVER
elif side != 0 and steering:
    wall_side = side
    last_wall_tick = tick
    if REFRESH_AIR_JUMPS_ON_WALL:
        air_jumps_left = MAX_AIR_JUMPS

# Run normal horizontal steering only when steering is true.
# After steering, remove only velocity INTO a current wall; retain velocity away.
if side != 0 and velocity.x * side > 0:
    velocity.x = 0

jumped = False
if tick - last_press_tick <= BUFFER_TICKS:
    if on_floor or tick - last_ground_tick <= COYOTE_TICKS:        # ground/coyote wins
        velocity.y = jump_velocity
        jumped = True
    elif tick - last_wall_tick <= WALL_COYOTE_TICKS and steering:  # then wall, remembered side
        velocity.x = -wall_side * WALL_KICK_SPEED
        velocity.y = -sqrt(2 * rise_gravity * WALL_JUMP_HEIGHT)
        steer_lock_until = tick + WALL_STEER_LOCK_TICKS
        jumped = True
    elif air_jumps_left > 0:                  # finally air jump
        velocity.y = air_jump_velocity
        air_jumps_left -= 1
        jumped = True
if jumped:
    last_press_tick = last_ground_tick = last_wall_tick = NEVER    # consume the press once

# Apply the existing variable-height/gravity rules once, then cap wall descent.
# Keep the cap after gravity so gravity does not immediately exceed it.
if not on_floor and side != 0 and velocity.y > 0 and input_x * side > 0:
    velocity.y = min(velocity.y, WALL_SLIDE_MAX_FALL)
# Move/collide once; refresh contacts for the next tick.
```

ロックは、キックの最初のフレームで通常のステアリングがキックをキャンセルしないようにする。また、前の接触が即座に壁のグレースをリフレッシュされないよう防ぐ。ロック中は衝突反応が適用される。着地時に通常の地面/空中ジャンプ状態が復元され、ジャンプ後に通常の物理更新を通じて接地フラグをクリアする。ゲームが同じ壁から繰り返しジャンプを禁止する場合、壁の識別を別途追跡する。

左側と右側の壁をそれぞれテスト：壁の側に地面ジャンプ；壁接触を失った直後にジャンプ；キック中に壁に向かって保持；落下中に方向を解放；壁接触の前後で両方のリフレッシュポリシーでダブルジャンプ；各ジャンプに1回の押下が有効。1回の押下に対して1つのブランチのみが発火する。キックが弱い場合、ステアリングがX速度を上書きしている可能性がある；壁を離れた後に不思議な発射が起こる場合、壁内への速度が取り除かれていない可能性がある。壁から離れて上昇または壁から離れた状態でスライドしている場合、上限条件が過大である。

接触検索の意味に関する例として、主な[Godot CharacterBody2D リファレンス](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html)は前回の移動呼び出しから壁の法線と接触フラグを記録します。実際のエンジン/バージョンと同等の意味を確認してください。
