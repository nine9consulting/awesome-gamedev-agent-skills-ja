<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# FPSのシューティングモデルと体験（深さ）

`SKILL.md`の詳細。エンジンに依存しない擬似コード。カメラ/キャラクターのボディおよびレイキャスト/物理APIに関しては、あなたのエンジン3D＋物理スキルに委ねます。このファイルはシューティングの結合部分です。

コンテンツ：
1. ヒットスキャン対決撃
2. ヒットスキャンショットおよびエンジンごとのレイクエリーリールール
3. ダメージの減少
4. 散弾と後座
5. 殺傷までの時間
6. ヒット登録およびラグ補償
7. 敵AIの状態（シングルプレイヤー）

## 1. ヒットスキャン対決撃

| | ヒットスキャン | プロジェクトル |
|---|---|---|
| 移動 | ターゲットへの瞬時レイキャスト | 時間経過でオブジェクトが飛ぶ |
| プレイヤーのスキル | 純粋なアーム/フリック | リード、予測、弧状移動 |
| 感覚 | 鋭い、正確（リフles、ピストル） | 回避可能、読みやすい（ロケット、プラズマ） |
| コスト | 1レーキャストあたり1発 | スポーン＋フレームごとの移動＋衝突判定 |
| 範囲設計 | ダメージの減少を追加して射程を制限 | 速度／寿命による自然な射程制限 |
| 対策 | 隠れたり、うかがったり | 避けたり、横にずらしたり |

多くのシューティングゲームは両方を組み合わせる：ヒットスキャンでヒップファイア／自動撃ち、プロージェクトilesで重い武器や投げ物を使う。遅いプロージェクトilesは大きな読みやすい戦いを可能にし、ヒットスキャンは精度を評価するが、距離が遠い場合にダメージの減少がないと「不正」に感じられる。

## 2. ヒットスキャンショット

```python
# Pseudocode. Cast from the camera along its forward vector; the first hit takes damage.
origin    = camera.world_position
direction = camera.forward
direction = apply_spread(direction, current_spread)     # see §4
hit = raycast(origin, direction, max_dist=RANGE, mask=SHOOTABLE, exclude=[shooter])
if hit:
    dmg = base_damage * falloff(hit.distance)           # see §3
    if hit.is_head: dmg *= HEADSHOT_MULT                # e.g. 2.0
    hit.actor.take_damage(dmg)
    spawn_impact_fx(hit.point, hit.normal)              # decal + particles = feedback
```

エンジンのクエリ詳細で、無音でヒットを無視する設定がある（これらを確認した上で調整を行うこと）

| | Godot 4.7 (`PhysicsRayQueryParameters3D`) | Unity 6.3 (`Physics.Raycast`) |
|---|---|---|
| ショーターをスキップ | `exclude = [shooter.get_rid()]` またはプレイヤーレイヤーのない `collision_mask` | プレイヤーレイヤーのない `layerMask` |
| トリガー／エリアボリューム | `Area3D` は `collide_with_areas = true`（エリアから構成されたヒットボックスが必要）がないと無視される | トリガー**は**ヒットが、プロジェクトの*クエリがトリガーにヒット*設定がオン（デフォルト）のとき（pickupおよびゾーントリガーは弾を停止する）なので、1発ごとに`QueryTriggerInteraction.Ignore`を渡す、または`Collide`を渡す（ヒットボックスがトリガーの場合） |
| レイがコライダーの内部から開始されている | `hit_from_inside = true` が報告されない | そのコライダーにヒットされない |

第三人称またはミズルブロッキングショット：カメラからアーマーポイントまで、その後、ミズルからそのポイントまでキャストするため、銃口の直接前方もまだブロックされる

## 3. ダメージフォールオフ（ヒットスクランの範囲制限）

```python
# Full damage up to a near distance, then lerp down to a floor by a far distance.
def falloff(d, near=20.0, far=60.0, min_mult=0.4):
    if d <= near: return 1.0
    if d >= far:  return min_mult
    t = (d - near) / (far - near)
    return lerp(1.0, min_mult, t)
```

## 4. スペードとリコイル

- **スプレッド**はランダム不正確性（コンエ）であり、発射または移動中は広がり、停止または視線調整中は縮小する。自動武器に適している。最初の撃ちを正確に保つことで、単一タップが正確に感じられるようにする。
- **リコイル**は（パターン化された）カメラの揺れ。*固定*パターンは学習可能でスキルベースである。純粋なランダムな揺れは不快に感じる。時間とともに元の視線に戻る。

```python
# Spread: a random direction inside a cone whose half-angle = spread_rad.
# Picking yaw and pitch independently fills a square, not a cone (corners reach 1.41x spread).
def apply_spread(dir, spread_rad):
    r     = spread_rad * sqrt(rng.float01())   # sqrt -> hits uniform over the disc
    theta = rng.float01() * TAU                # drop the sqrt for a centre-weighted pattern
    return rotate(dir, yaw=r * cos(theta), pitch=r * sin(theta))

# Keep recoil as an offset on top of the player's look, so recovery never fights the mouse.
def on_fire():
    recoil_offset += recoil_pattern[min(shot_index, len(recoil_pattern) - 1)]  # learnable kick
    shot_index += 1
    current_spread = min(current_spread + SPREAD_PER_SHOT, MAX_SPREAD)
def tick(dt):
    current_spread = max(BASE_SPREAD, current_spread - SPREAD_RECOVER * dt)
    recoil_offset  = move_toward(recoil_offset, 0.0, RECOIL_RECOVER * dt)
    if time_since_last_shot > PATTERN_RESET: shot_index = 0     # pattern restarts per burst
    # look_pitch comes only from mouse/stick input; positive = up here, check your engine's sign.
    camera.pitch = clamp(look_pitch + recoil_offset, -MAX_PITCH, MAX_PITCH)   # e.g. ±89°
```

## 5. キルまでの時間 (TTK) — マスターバランスのスライダー

```
shots_to_kill = ceil(target_hp / damage_per_shot)
TTK_seconds   = (shots_to_kill - 1) / fire_rate_per_second   # first shot at t=0
```

- **低い TTK**（即死型）：配置や最初の射撃優位が支配的であり、操作が敏感で、許容範囲が小さい。
- **高い TTK**：追跡／継続的な射撃とチームプレイが重要であり、反応時間と再配置の時間を確保できる。
- `damage_per_shot`、`fire_rate`、`target_hp`を一緒に調整する——これらは一つのシステムである。ヘッドショット倍率により、スキルベースの*速い*TTKを実現し、体のTTKを下げる必要がない。

## 6. ヒット登録と（マルチプレイヤー）ラグ

- **シングルプレイヤー：**を入力と同時にフレームでレーザーをキャストする。ネットワークの問題は発生しない。
- **マルチプレイヤー：**は射手とターゲットがわずかに異なる世界を認識する。よく使われるサーバー側アプローチは**ラグ補償**である——サーバーは射手が見た状態に他のアクターを戻し（射手のタイムスタンプ／ピングを使用）、その後ヒット判定を行う。これは難しいため、ネットワークの実装ではエンジンのマルチプレイヤー機能に頼り、サーバー側で権限を保持する。

## 7. エンemiesのAI状態（シングルプレイヤー）

ほとんどの PvE シューターは小さなステートマシンでカバーされる：

```
IDLE/PATROL --(sees player)--> ALERT --(in range)--> ATTACK
ATTACK --(lost line of sight)--> SEARCH(last known pos) --(timeout)--> PATROL
any --(took damage from unseen)--> ALERT (turn toward source)
```

カバークエリを使用し、再装填の間隔をもつ連射、および反応遅延を導入することで敵に公平な体験を提供する。戦闘の最初の1〜2発は意図的にミスさせる（視線の補正を小さくする）、そして重い攻撃は風上音やフラッシュで予告することで、プレイヤーがダメージの発生源を学習できるようにする。木/FSM と `game-ai` およびエンジンのナビゲーション (`unity-navmesh`, `unreal-behavior-trees`, Godot ナビゲーション) を実装する。
