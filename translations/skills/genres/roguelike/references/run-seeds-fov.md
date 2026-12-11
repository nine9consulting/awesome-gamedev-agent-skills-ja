<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ローグライクの床、シード、FOVおよびラン状態（深さ）

`SKILL.md`の深さ。エンジンに依存しない擬似コード。生成アルゴリズム（部屋と廊下、BSP、細胞洞窟、酔いの散歩、WFC、ノイズ）および装備テーブルのメカニズムは`procedural-gen`に属する；このファイルはローグライクがその出力から求めることをカバーする。

コンテンツ：
1. 床の受容チェック
2. シードとRNGストリーム
3. 視野範囲：対称的なシャドウキャスト
4. スポーン予算と深さ外の脅威
5. 1回の実行ごとのアイテム識別
6. 実行状態とプロファイル状態

## 1. 床の受容チェック

生成されたすべての床に対して実行し、失敗時には次のサブシードで再生成する。バッチ実行時に失敗率をログに記録し、数パーセント以上の場合には生成器を修正する。

```python
def accept(floor):
    reached = flood_fill(floor, floor.start)              # 4- or 8-way, as movement allows
    if floor.stairs_down not in reached: return False
    if any(cell not in reached for cell in floor.floor_cells): return False   # or carve/fill
    if any(dist(floor.start, m.pos) < SAFE_START for m in floor.monsters): return False
    for key, door in floor.locks:                         # every key reachable without its door
        if key.pos not in flood_fill(floor, floor.start, blocked=door): return False
    return True
```

6〜8タイルの`SAFE_START`は、1ターン目の死を防ぐ。洞窟の場合、連結領域の最大部分だけを保持することは、「すべての床セルが到達可能」というルールを満たすための安価な方法である。

## 2. シードとRNGストリーム

```python
def sub_seed(run_seed, *parts):                           # stable across processes and platforms
    data = repr((run_seed,) + parts).encode()
    return int.from_bytes(hashlib.blake2b(data, digest_size=8).digest(), "little")

map_rng    = Rng(sub_seed(run_seed, "map", depth))       # floor layout
spawn_rng  = Rng(sub_seed(run_seed, "spawn", depth))     # monsters and items placed at gen time
combat_rng = Rng(sub_seed(run_seed, "combat"))           # hits and damage; consumed by play
loot_rng   = Rng(sub_seed(run_seed, "loot"))             # drops; consumed by play
```

床Nは、シードとNだけに依存し、1からN-1までの床での攻撃回数に依存しない。したがって、同じシードで2人のプレイヤーが同じ床を見ることになる。この用途では、言語の標準的な`hash()`を使用しない：Pythonではプロセスごとに文字列ハッシュがランダム化される。毎日ランでは`sub_seed("daily", utc_date)`を使用し、同じUTC日のプレイヤーが同じシードを得る。

## 3. 視野範囲：対称的なシャドウキャスト

視認したいプロパティ：**対称**（フロアタイルAがフロアタイルBを見れば、BもAを見ること）、盲点のない角、そして歩くたびに壁が光る。古典的な再帰的シャドウキャスト（8オクタン、視認可能な傾斜範囲に接するタイルのみ表示）は高速だが、対称性を破る。*対称的なシャドウキャスト*（アレクサンダー・フォード、2020）は1つのルールでこれを解決します：**床**タイルが視認されるのは、その**センター**が視認可能な傾斜範囲内にある場合のみであり、**壁**タイルが視認されるのは、その一部が範囲内にある場合です。

```python
# Pseudocode. Scan each of the 4 quadrants (N, E, S, W) row by row, moving away from the origin.
# Slopes are col/depth; keep them as exact fractions (rationals), not floats, so the edge
# tests do not wobble. (depth, col) is mapped to (x, y) per quadrant by a small transform.
def scan(quadrant, depth, start, end):           # first call: depth=1, start=-1, end=+1
    prev_wall = None
    for col in range(round_half_up(depth * start), round_half_down(depth * end) + 1):
        wall = is_wall(quadrant, depth, col)
        centre_inside = depth * start <= col <= depth * end
        if wall or centre_inside:
            mark_visible(quadrant, depth, col)
        if prev_wall is True and not wall:        # leaving a wall: narrow the start
            start = Fraction(2 * col - 1, 2 * depth)
        if prev_wall is False and wall:           # hitting a wall: scan the gap before it
            scan(quadrant, depth + 1, start, Fraction(2 * col - 1, 2 * depth))
        prev_wall = wall
    if prev_wall is False:                        # row ended on floor: continue outward
        scan(quadrant, depth + 1, start, end)
```

`round_half_up(x)`は`floor(x + 1/2)`であり、`round_half_down(x)`は`ceil(x - 1/2)`である。原点タイルは常に表示され、ブロックとして扱われない。マップの境界または照明半径に達した時点で再帰を終了し、丸いチェック(`dx*dx + dy*dy <= R*R`)を用いて丸い照明を実現する。

テスト：ランダムなマップにおいて、すべての床タイルからFOVを計算し、AがBを視認できる場合にBがAを視認できることが保証されていることを確認する。このバージョンはこのテストを通過している；古典的な再帰的シャドウキャストは通過しない。

- `explored`を別途保持し、視認されていないが探索済みのセルを暗めに描画する。
- 視聴者が動くとき、またはドアや壁が変わった場合にのみ、すべてのフレームを再計算してください。

## 4. 予算と深刻度の低い脅威

各フロアに、深さを増す脅威予算を与え、固定モンスターカウントではなく、深さをフィルタリングされたモンスターリストから使いましょう。

```python
budget = BASE_THREAT + THREAT_PER_DEPTH * depth
while budget > 0:
    choices = [m for m in MONSTERS if m.min_depth <= depth and m.threat <= budget]
    if not choices: break
    if spawn_rng.random() < OUT_OF_DEPTH_CHANCE:          # rare spike, e.g. 0.05
        choices = [m for m in MONSTERS if m.min_depth <= depth + 3] or choices
    m = weighted_pick(choices, spawn_rng)                 # table mechanics: procedural-gen
    place(m); budget -= m.threat
```

予算により、密度はあらゆる深さで読みやすくなり、奥行きのないロールは、2階で忘れられない「ドラゴン」のような瞬間を作り出し、それらを一般的にすることなくします。 物を自分の予算で与えて、床に強いモンスターが巻きついたときに戦利品が縮小しないようにする。

## 5. 実行ごとの商品識別

ランごとに不明な外観をシャッフルして、前回のランからの知識が持ちこたえられないようにする。

```python
looks = ["murky", "fizzing", "violet", "smoky", "golden", "oily"]
id_rng = Rng(sub_seed(run_seed, "id"))
id_rng.shuffle(looks)
appearance = dict(zip(POTION_KINDS, looks))               # e.g. healing -> "violet" this run
known = set()                                             # kinds identified so far this run
```

アイテムを使用して、識別物や店舗価格をスクロールすると、その種類が明らかになることがあります。 安価でリスクの低い特定方法を少なくとも1つ与えてください。そうしないと、プレイヤーは未知のアイテムの使用をまったくやめましょう。

## 6. ラン状態とプロファイル状態

- **ラン状態**（フロア、HP、インベントリ、シード、RNG状態、識別表）：実行中にのみ存在します。厳密なパーマデースを実現するには、読み込み直後に保存データを削除または無効化し、保存および終了時に再び書き込みます。原子的に書き込みます（参照`save-systems`）。
- **プロファイル状態**（アンロック、ベストスコア、実行履歴、メタ通貨、難易度ランク）：死亡を越えて継続します。これはローグリートがメタプログレッシブに費やすものであり、まさにそれです。
- 別ファイルに保持するようにし、ランが削除された場合でもプロファイルに影響を与えないようにする。
