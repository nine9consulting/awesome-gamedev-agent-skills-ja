<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ダンジョンおよびレベル生成

内容：A. 部屋と廊下；B. BSP; C. ランダムウォークおよびセルラーセイブ；D. ワーク関数崩壊；接続性検証；報酬・スポーンの分布制御

4つのファミリーグループが2Dレベル生成をカバーしています。すべてが、タイルが描画されるためのシンプルなグリッド（`0 = wall`、`1 = floor`、またはWFCのタイルID）に書き込みます。すべてが、シードされたRNGを受け取ります。

## A. 部屋と廊下

シンプルで読みやすく、認識可能な部屋を生成。長方形を配置し、それらを接続する。

```python
def generate(W, H, rng, attempts=200, rmin=4, rmax=9):
    grid = [[0]*W for _ in range(H)]          # 0 = wall
    rooms = []
    for _ in range(attempts):
        w = rng.randint(rmin, rmax); h = rng.randint(rmin, rmax)
        x = rng.randint(1, W - w - 1); y = rng.randint(1, H - h - 1)
        new = (x, y, w, h)
        if any(_overlap(new, o, pad=1) for o in rooms):
            continue                          # keep at least one tile between rooms
        _carve_room(grid, new)
        if rooms:                             # connect to the previously placed room
            (cx, cy), (px, py) = _center(new), _center(rooms[-1])
            _carve_h(grid, px, cx, py)        # horizontal leg
            _carve_v(grid, py, cy, cx)        # vertical leg -> L-shaped corridor
        rooms.append(new)
    return grid, rooms
```

より興味深い接続を実現するために、「部屋を連鎖的に接続」するのではなく、部屋の中心点間の最小全域木を構築し、さらにいくつかの追加エッジを加えてループを生成する。

## B. BSP（バイナリ空間分割）

空間を再帰的に分割し、部屋が重複せずマップ全体を埋めることを保証。構造的な建物風のダンジョンに適している。

```python
def bsp(node, rng, depth, min_size=8):
    if depth == 0 or (node.w < min_size*2 and node.h < min_size*2):
        node.room = _random_room_inside(node, rng)   # leaf: place one room
        return
    if node.w > node.h:                               # split the longer axis
        cut = rng.randint(min_size, node.w - min_size)
        left, right = node.split_vertical(cut)
    else:
        cut = rng.randint(min_size, node.h - min_size)
        left, right = node.split_horizontal(cut)
    bsp(left, rng, depth-1, min_size); bsp(right, rng, depth-1, min_size)
    node.children = (left, right)
    _connect(left.room_or_subroom(), right.room_or_subroom(), rng)  # join siblings
```

再帰が解体される際に、兄弟部屋を接続するようにし、すべての領域がその兄弟と接続され、全体のツリーが接続されるようにする。

## C. ランダムウォーク／セルラー洞窟

自然な洞窟。酔いの歩行で彫刻するか、ノイズをシードしてセルラー自動機で滑らかに処理する。

```python
# Drunkard's walk: a digger wanders, carving floor, until enough is open.
def drunkard(W, H, rng, target_ratio=0.45, max_steps=None):
    if W < 3 or H < 3 or not 0 <= target_ratio <= 1:
        raise ValueError("need W,H >= 3 and target_ratio in [0,1]")
    goal = int(W*H*target_ratio)             # fraction of the whole map, including its border
    capacity = (W-2)*(H-2)
    if goal > capacity:
        raise ValueError("target exceeds the carveable interior")
    if max_steps is None:
        max_steps = capacity * 100
    if max_steps < 0:
        raise ValueError("max_steps must be non-negative")
    grid = [[0]*W for _ in range(H)]
    x, y = W//2, H//2; carved = 0
    for _ in range(max_steps):
        if carved == goal: return grid
        if grid[y][x] == 0: grid[y][x] = 1; carved += 1
        dx, dy = rng.choice([(1,0), (-1,0), (0,1), (0,-1)])
        x = min(max(x + dx, 1), W-2)        # cardinal steps keep carved floor 4-connected
        y = min(max(y + dy, 1), H-2)
    if carved < goal:
        raise RuntimeError("target not reached within max_steps")
    return grid

# Cellular automata smoothing: a cell becomes wall if most neighbors are walls.
def smooth(grid, W, H, steps=4):
    for _ in range(steps):
        new = [row[:] for row in grid]
        for y in range(1, H-1):
            for x in range(1, W-1):
                walls = sum(1 for dy in (-1,0,1) for dx in (-1,0,1)
                            if grid[y+dy][x+dx] == 0)
                new[y][x] = 0 if walls >= 5 else 1   # 5/9 majority rule
        grid = new
    return grid
```

`target_ratio`は全体のマップをカウントします。固体の境界は削除できません。不可能なターゲットは即座に失敗します。実現可能なターゲットでも、ランダムウォークのステップ予算を消費してしまう場合があります：その失敗を報告するか、明示的に新しいシード/予算を指定して再試行するべきです。スムージングが領域を分割するため、その処理後に再び接続性を検証してください。

## D. 波動関数崩壊（タイル隣接ルール）

WFCグリッドを満たして、隣人のペアがそれ(シンプルなタイルモデル)を与える隣接ルールに従うようにする。 各セルは可能なすべてのタイルから開始します。繰り返します。  **observe**選択肢が最も少ない未定のセルは、  **collapse**重量ごとに1つのタイルに、その後  **propagate**— 隣人をまだ互換性のあるタイルに縮小し、何も変わらないまで広げます。 空の細胞は矛盾である:再起動(または後退)。

```python
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]          # +x, -x, +y, -y

def wfc(W, H, weights, allowed, rng, max_restarts=20):
    """weights: {tile: weight}; allowed[(tile, d)]: tiles that may sit in DIRS[d] of tile."""
    for _ in range(max_restarts):
        cells = [[set(weights) for _ in range(W)] for _ in range(H)]
        failed = False
        # Validate the initial domains too: singleton grids still have adjacency constraints.
        stack = [(x, y) for y in range(H) for x in range(W)]
        while not failed:
            # Propagate: shrink neighbours to tiles some remaining option still allows.
            while stack and not failed:
                cx, cy = stack.pop()
                for d, (dx, dy) in enumerate(DIRS):
                    nx, ny = cx + dx, cy + dy
                    if not (0 <= nx < W and 0 <= ny < H):
                        continue
                    support = set().union(*(allowed[(t, d)] for t in cells[cy][cx]))
                    narrowed = cells[ny][nx] & support
                    if narrowed != cells[ny][nx]:
                        if not narrowed:
                            failed = True                # contradiction: restart
                            break
                        cells[ny][nx] = narrowed
                        stack.append((nx, ny))
            if failed: break
            # Observe only after propagation, including on the first iteration.
            open_cells = [(len(cells[y][x]), x, y) for y in range(H) for x in range(W)
                          if len(cells[y][x]) > 1]
            if not open_cells:
                return [[next(iter(c)) for c in row] for row in cells]
            fewest = min(n for n, _, _ in open_cells)
            _, x, y = rng.choice([c for c in open_cells if c[0] == fewest])
            opts = sorted(cells[y][x])                   # sorted: set order is not stable
            cells[y][x] = {rng.choices(opts, [weights[t] for t in opts])[0]}
            stack = [(x, y)]
    raise RuntimeError("no solution within max_restarts")
```

- 著者対称ルール：BがAの東側に座ることができるならば、AはBの西側に座られるべきである。両方の方向の制約が伝播され、矛盾したルールはグリッドを満たさない可能性を生む。
- オプションの数は最も簡単な「エントロピー」である。残りの選択肢の重み付きシャノンエントロピーが通常の精緻化である。どちらにせよ、グリッドは最初の崩壊から外側へ広がるため、タイル **重み** が全体の組み合わせを決定する。
- 崩壊前における固定セル（境界＝壁、入り口タイル）を確定し、それらから伝播させることでレイアウトを導く。
- WFCは局所的なルールのみを保証します。結果に対して以下の接続性チェックを通常の生成器と同様に実行してください。

## 接続性検証（毎回実行）

生成が領域を分離する可能性がある。スポーン地点からフロアをフloodフィルで探索し、未到達のフロアタイルが残っている場合は、マップを棄却するか、最近の到達点にチューブを掘るか、あるいは最大領域のみを残す。

```python
def reachable_floor(grid, start):    # assumes a solid wall border (no bounds checks)
    seen, stack = set(), [start]
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or grid[y][x] == 0: continue
        seen.add((x, y))
        stack += [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]
    return seen        # compare len(seen) to total floor count; reconnect the rest
```

さらに検証すべきは、スポーン地点からエキスイットまでの経路が存在すること（`game-ai`のA*を使用）、スポーンタイルが安全であること、そして鍵アイテムが自ら閉じたドアの後ろにあること（鍵アイテム自体がそのドアを閉じている場合）です。

## 報酬・スポーンの分布制御

純粋な重み付きロールは連続した出現（10回連続で共通アイテム）を生む。2つの修正：

- **バグ／デッキ**：アイテムを重みに応じて袋に詰め、シャッフルし、代替なしで引く。空になったら補充する。これはウィンドウ内の割合を保証する。
- **ピティタイマー**：最後の稀有なイベントまでの回数を追跡する。閾値を超えた時点で、稀有なイベントの確率を強制または強化する。ガチャや報酬システムでよく見られる。

これらの情報もシードされたRNGに保持してください。これにより、シーケンスが再現可能になります。
