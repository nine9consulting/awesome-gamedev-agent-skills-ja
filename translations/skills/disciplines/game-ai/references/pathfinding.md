<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# パスファインディング：A*を完全に実装

コンテンツ：
1. A*の完全実装（エンジンに依存しないPython）およびその正しさに関するポイント
2. 移動タイプに応じたヒューリスティクス
3. グリッドグラフアダプタ（角を切らない）
4. 可採用性の自己テスト
5. Godot `AStarGrid2D` またはエンジンのナビメッシュを使用するタイミング
6. パフォーマンスに関するメモ

A* は **グラフ**（ノードと重み付きエッジ）上で最短経路を求める。グリッドはグラフの一種に過ぎない。アルゴリズムは、ノードがタイル、部屋、ナビメッシュポリゴンであっても同じであり、`neighbors()` と `cost()` が変わるだけ。

A* は優先度キュー（*フロントイア*）を保持し、その順序は `f = g + h` に従い、`g` がスタートからの既知コスト、`h` がゴールへのヒューリスティック推定値である。**if** `h` は実際に残りのコストを過大評価しない（これは *許容される* である）。`h = 0` を用いると、A* はディッジケのアルゴリズ及に退化する。

## 完全なA*（エンジン中立Python）

```python
import heapq, math

def heuristic(a, b):               # nodes are (x, y) tuples; see the table below
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dx + dy) + (math.sqrt(2) - 2) * min(dx, dy)   # octile (8-way grid)

def a_star(graph, start, goal, h=heuristic):   # h=lambda a, b: 0 turns this into Dijkstra
    # Priority queue of (f_score, tie, node). heapq pops the SMALLEST first.
    frontier = [(0, 0, start)]
    came_from = {start: None}      # node -> node we reached it from
    cost_so_far = {start: 0.0}     # node -> best known g cost from start
    counter = 0                    # stable tie-breaker so heapq never compares nodes

    while frontier:
        _, _, current = heapq.heappop(frontier)
        if current == goal:
            break                  # early exit: we popped the goal, path is optimal

        for nxt in graph.neighbors(current):
            new_cost = cost_so_far[current] + graph.cost(current, nxt)
            # Relax: accept this edge only if it improves the best known cost.
            if nxt not in cost_so_far or new_cost < cost_so_far[nxt]:
                cost_so_far[nxt] = new_cost
                priority = new_cost + h(nxt, goal)           # f = g + h
                counter += 1
                heapq.heappush(frontier, (priority, counter, nxt))
                came_from[nxt] = current

    return came_from, cost_so_far

def reconstruct_path(came_from, start, goal):
    if goal not in came_from:
        return None                # unreachable
    path = []
    node = goal
    while node != start:
        path.append(node)
        node = came_from[node]
    path.append(start)
    path.reverse()                 # came_from points backward; flip to start->goal
    return path
```

正しさのポイント：

- 目標をいつ確認するか確認してください *ポッピング*押しているときは、そうではなく。押しの休憩時に、エッジのコストが異なるとすぐにテストする。ポップでのテストは常に正しい。
- **緩和**(`new_cost < cost_so_far[nxt]`後から安価なルートが見つかった場合、ノードを改良できる。これは、不均一な移動コストで不可欠である。
- **並び順決定**ノードと一緒にモノトニックカウンターを押して、ヒープが2つを等しく注文しなく済むようにする。 `f`ノードオブジェクト自体のノード。

## 移動タイプに応じたヒューリスティクス

| 許容される移動 | ヒューリスティック関数 | 式 (`dx=|ax-bx|`, `dy=|ay-by|`) |
|---|---|---|
| 4方向グリッド | マンハッタン距離 | `dx + dy` |
| 8方向グリッド | オクチル | `(dx + dy) + (sqrt(2) - 2) * min(dx, dy)` |
| 任意角度／ユークリッド空間 | ユークリッド | `sqrt(dx*dx + dy*dy)` |

ヒューリスティックを最小ステップコストでスケーリングし、`g`と同じ単位に保つ。もし`h`が真のコストを上回る場合、A*は高速になるが最適な経路を返さない（これは「重み付きA*」のトレードオフ——意図的に使用するべきであり、誤って使用しないこと）。

## グリッドグラフアダプタ

```python
class GridGraph:
    def __init__(self, walls, width, height, diagonal=True):
        self.walls, self.w, self.h, self.diagonal = walls, width, height, diagonal
    def in_bounds(self, p): return 0 <= p[0] < self.w and 0 <= p[1] < self.h
    def passable(self, p):  return p not in self.walls
    def open(self, p):      return self.in_bounds(p) and self.passable(p)
    def neighbors(self, p):
        x, y = p
        result = [c for c in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)] if self.open(c)]
        if self.diagonal:
            for dx, dy in [(1,1),(1,-1),(-1,1),(-1,-1)]:
                # No corner cutting: both orthogonal neighbours must be open too.
                if self.open((x+dx, y+dy)) and self.open((x+dx, y)) and self.open((x, y+dy)):
                    result.append((x+dx, y+dy))
        return result
    def cost(self, a, b):
        diagonal = a[0] != b[0] and a[1] != b[1]
        return math.sqrt(2) if diagonal else 1.0   # multiply by a terrain weight >= 1
```

ステップコストはヒューリスティックと一致しなければならない：オクチルは斜めステップのコストが`sqrt(2)`であると仮定する。斜めステップのコストが1なら、真の距離はチェビシェフ(`max(dx, dy)`)であり、オクチルは過大評価する；4方向グリッド(`diagonal=False`)の場合、ヒューリスティックをマニューファンに変更する。地形の重みが1未満なら、これらのヒューリスティックは不適切（不適当）になる。

## 可採用性の自己テスト

ヒューリスティック、ステップコスト、または地形重みが変更されたときに実行する。ダイクストラ(`h = 0`)は常に最適であり、A*がより高いコストを返す場合、ヒューリスンが過大評価しているということになる。

```python
import random

def check_admissible(trials=50, size=20, wall_ratio=0.25, seed=1):
    rng = random.Random(seed)
    for _ in range(trials):
        walls = {(rng.randrange(size), rng.randrange(size))
                 for _ in range(int(size * size * wall_ratio))}
        start, goal = (0, 0), (size - 1, size - 1)
        walls -= {start, goal}
        graph = GridGraph(walls, size, size, diagonal=True)
        _, a_cost = a_star(graph, start, goal)
        _, d_cost = a_star(graph, start, goal, h=lambda a, b: 0.0)
        if goal in d_cost:
            assert abs(a_cost[goal] - d_cost[goal]) < 1e-9, (a_cost[goal], d_cost[goal])
    return True
```

## エンジンのナビメッシュを使用するタイミング

手動で構築したグリッドA*は2Dタイルゲームやアルゴリズムの理解に最適です。3D世界、任意の幾何学、動的障害回避、およびエージェントの半径／高さに対応する場合、エンジンの事前計算ナビゲーションを優先してください。

- **Unity** — `NavMeshSurface`（AIナビゲーションパッケージ）を事前に計算（バケ）し、`NavMeshAgent`（参照`unity-navmesh`）を操作する。
- **アンリアル** — ナビメッシュ範囲 + `AIController` MoveTo（参照`unreal-behavior-trees`）。
- **Godot** — `NavigationRegion2D/3D` + `NavigationAgent2D/3D`、`NavigationServer2D/3D`を介して経路を問い合わせる。タイルグリッドの場合、組み込みの`AStarGrid2D`がこの機能を実装している：`region`と`cell_size`を設定し、`diagonal_mode`（デフォルトの`DIAGONAL_MODE_ALWAYS`は壁の角を切り取る）を設定し、ヒューリスティックを設定し、`update()`を呼び出し、その後に壁を`set_point_solid()`または`fill_solid_region()`でマークする。なぜなら`update()`はすべての固体フラグと重みをクリアするためである。経路を`get_id_path(from, to)`または`get_point_path`で読み取り、`allow_partial_path = true`を渡すことにより、空の配列ではなく最も近い到達可能なセルを取得できる。`jumping_enabled`は検索を高速化するが、重みスケールを無視する。

これらはパススムーユング、オフマッシュリンク、および人間の回避を再実装しなくても済ませます。世界が離散的なグリッド／グラフである場合、またはコスト関数を完全に制御する必要がある場合に、A*を直接使用してください。

## パフォーマンスに関するメモ

- 最適化前のグラフを縮小する：開いた領域をマージし、密度の高いグリッドではなくウェイポイントグラフを使用する、または接続領域を事前に計算する。
- 1フレームあたりのパスファインディング処理を上限（N回の検索）に設定し、残りをキューに保存する。
- 多くのエージェントが同じ目標に向かう場合、1つの**フロー場**（目標から外側に向かうDijkstraパス）を計算し、すべてのエージェントがその勾配に従って進むようにする、代わりに各エージェのA*を実行するようにしてください。
