<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# タワーディフェンスのバランスとパス計算（深さ）

数学と構造が背後にある `SKILL.md`. エンジンに依存しない擬似コード。数字は初期値であり、プレイテストに合わせて調整が必要。パスファインディングの内部処理については `game-ai` を参照。

コンテンツ：
1. パスの表現（ウェイポイント、マゼンの配置チェック）
2. タワーテーゲットモード
3. DPS と "このレーンは収容できるか？"
4. 敵の波ごとのスケーリング
5. 経済システム
6. リークとライフモデル
7. 波のペース

## 1. パスの表現

3つの一般的なアプローチ：

- **固定ポイント（レーン）：** 一連のポイントの順序付きリスト；敵は次のポイントへ向かって進む。最もシンプルで、完全に手動で設定可能であり、レーン防衛に最適です。多くのTDゲームがこの方式を使用しています。
- **グリッド＋パスフィンドイング（A\*):** エンemiesがスポーンからゴールへ向かう経路を、歩けるグリッド上で定義する。これにより**マゼンTD**が可能になり、タワーを配置することで経路が変更される。タワーの配置が変更された場合に経路を再計算し、ゴールを完全に遮断する配置は禁止する。
- **フロー領域：** 各タイルに対して、ゴールに向かう方向を1方向だけ事前に計算する；すべての敵がその情報を読み取る。大量の敵にスケーリング可能（すべての敵に対して1回の計算）— `game-ai` を参照。

```python
# Waypoint following (pseudocode). Spend this step's whole move distance, carrying any
# leftover past a waypoint, so fast enemies don't lose time at corners or overshoot them.
def update_enemy(e, dt):
    remaining = e.speed * dt
    while remaining > 0:
        target = path[e.wp_index]
        to_go  = distance(e.pos, target)
        if to_go > remaining:
            e.pos = move_toward(e.pos, target, remaining)
            e.progress += remaining
            return
        e.pos = target                     # reached this waypoint exactly
        e.progress += to_go
        remaining -= to_go
        e.wp_index += 1
        if e.wp_index >= len(path):
            leak(e)                        # reached the goal: cost the player a life
            return
```

`e.progress`道に沿って移動した距離は、「先」から「最後の」ターゲティングが読み取ります(§2)。 で  Godot4.7、1  `Path2D`1つで  `PathFollow2D`敵がこれをあなたのためにする:追加  `speed * delta`へ  `PathFollow2D.progress`(設定) `loop = false`) と おやつ  `progress_ratio >= 1.0`リークとして。

**マゼンTDの配置チェック．** タワーを配置する前に、そのセルをブロッキングし、ゴールから幅優先探索（またはフロー・フィールドの構築）を行う。スポーン**または現在フィールド上にある敵**がゴールに到達できなくなった場合、配置を拒否し、それ以外は保持して敵の経路を再計算する。Godot および `AStarGrid2D.set_point_solid()` において、`update()` の呼び出しを必要としない。

## 2. タワーのターゲティングモード

各タワーごとのターゲティング優先度を公開；これは純粋なステータスよりも最適なプレイを変化させる：

| モード | 選択 | Good for |
|------|-------|----------|
| First | 道の奥に敵がいた | default; stops leaks |
| Last | enemy least far along | feeding another tower / slows |
| Closest | nearest to the tower | short-range/splash towers |
| 最も強い | 現在値/最大HPの最高値 | ターンを集中させる |
| 最も弱い | HPの最低値 | 最後のヒット／効率 |

```python
# Pseudocode. Filter to in-range, then pick by mode.
def acquire_target(tower, enemies, mode):
    in_range = [e for e in enemies if distance(tower.pos, e.pos) <= tower.range]
    if not in_range: return None
    if mode == "first":    return max(in_range, key=lambda e: e.progress)
    if mode == "last":     return min(in_range, key=lambda e: e.progress)
    if mode == "closest":  return min(in_range, key=lambda e: distance(tower.pos, e.pos))
    if mode == "strongest":return max(in_range, key=lambda e: e.hp)
    if mode == "weakest":  return min(in_range, key=lambda e: e.hp)
```

## 3. DPS と "このレーンは収容できるか？"

```
tower_dps        = damage * fire_rate            # shots/sec
effective_dps    = tower_dps * (1 - target.armor_reduction)
time_in_range    = path_length_in_range / enemy_speed
damage_dealt     = effective_dps * time_in_range  # what one tower does to one passing enemy
```

ラーンが敵に波を保持する場合、各敵に対して**すべてのカバー塔における damage_dealt の合計**が敵のHP以上である必要があり、同時に範囲内に重なる敵の数を考慮する（1つのタワーは一度に1つのターゲットしか撃ちられないが、スプラッシュやマルチショットを持つ場合を除く）。

## 4. 波動ごとの敵のスケーリング

```python
# Pseudocode. Scale HP (and sometimes count/speed) so towers must be upgraded, not just spammed.
def wave_enemy_hp(base_hp, wave, growth=1.15):
    return int(base_hp * (growth ** wave))     # geometric HP growth

# Mix enemy types so one tower build can't answer everything:
#   fast/low-HP (rush slows), armored (counters low-damage rapid fire),
#   flying (needs anti-air), swarm (needs splash), boss (huge HP spike).
```

幾何学的HP成長（~1.1～1.2× ごとに1波）と線形的な収入曲線の組み合わせがアップグレードを引き起こす。もしHP成長がプレイヤーの収入／DPS より遅い場合、ゲームが単純化され、速すぎると壁が形成される。この2つの曲線を互いに調整する。

## 5. 経済

収入源と支出源をバランスよく設定しなければ、プレイヤーは*ほぼ*各ウェーブをカバーできるようになる。

```
income_per_wave = kill_bounty * enemies_killed + wave_clear_bonus (+ interest, optional)
spend           = tower_costs + upgrade_costs
```

- **殺害報酬：** 1敵あたりのゴールド。漏れが収入*および*ライフを消費するように設定され、漏れが2倍の影響を与える。
- **アップグレードと建設曲線：**により、アップグレードのコストが効率的になり、「高さ」（少ないアップグレードされたタワー）が「幅」（多くの安価なタワー）と競合します。アップグレードの効果が減少することで、神塔1つが生じないことが防がれます。
- **関心・銀行システム（オプション）：**は保存を報酬として与えますが、雪崩を起こす可能性があります。その上限を設ける必要があります。
- **売却返金：** パーティアル (e.g. 70%) なので、再配置は可能だが無料ではない。

## 6. レーキー／ライフモデル

- 敵がゴールに到達するとライフが減少（通常は1、ボスは多い）．ライフが0になるとゲームオーバー．
- 明確な「ライフ」カウンターを表示し、次のウェーブの構成を事前に示すことで、プレイヤーが準備できるようにする．
- ウェーブ間の短い建設／準備フェーズ（または「次のウェーブを早期に開始」するボーナス）により、プレイヤーの意思決定と進行調節が可能になる．

## 7. ウェーブの進行調節

- 交互のプレス：ハードウェーブ、その後のリラクゼーション、そしてスパイク。単調な進行は疲労を誘発する．
- 飛行体やボスなどの特別な敵を UI で1波先に予告することで、カウンターが公平で、ランダムでないようになる。
- プレイヤーが次のウェーブを早期に開始できるようにする経済ボーナスを提供することで、自信を育て、上級者向けに進行を加速させ、新規プレイヤーを責めない．
