<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# プロシージャル生成

ルールとシードからレベル、地形、ドロップを生成。最も重要なプロパティは **決定性** である。1つのシードが1つのワールドを再現するため、バグが再現され、プレイヤーがシードを共有できる。このスキルはアルゴリズムおよびその検証を所有し、ジャンルスキル（`roguelike` および `survival-crafting`）が何を生成し、いつ生成するかを決定する。

## 使いどころ

- マップ、ダンジョン、洞窟、地形、アイテムドロップ生成器など、どのエンジンにおいても
- シードから再現可能な結果（デバッグ、日課チャレンジ、共有可能なワールド）
- 生成コンテンツの検証：到達可能な部屋、安全なスポーンポイント、出口へのパス、自らの鍵の後ろに鍵がない

**このスキルではない：**の実行構造、永久死亡とメタプログレッション（`roguelike`）、デッキとカードプール（`card-game`）、タイルの引く動作（`godot-tilemap`, `unity-tilemap-2d`）、その結果に基づくパスファインディング（`game-ai`）、手動ペースのレベル（`level-design`）

## コアワークフロー

1. **ランダム性を所有する** 1つのシードをもつ RNG を作成し、すべての選択を行う関数にそれを渡す。グローバルなランダム呼び出しは、呼び出し順序や他のシステムに依存するため、結果が不確実になる。
2. **コンテンツに適した技術を選択する**：連続地形はノイズ。部屋と廊下は BSP または配置加算とスパンツリー。洞窟はランダムウォークまたはセルオートマトン。タイルの隣接ルールは WFC。稀有度は重み付きテーブル。
3. **プレインデータに生成**（整数のグリッド、部屋のリスト）はレンダリングとは別に存在し、エンジンなしでテスト可能である。
4. **すべての結果を検証**: スポーンからのフloodフィル補完、スポーンの安全性、出口への経路、キーの順序。導出されたシードで拒否・再生成、または修復を行う。
5. **シードを固定してチューニング**により、各パラメータの変更が視覚的に確認可能になるようにし、多数のシードをスキャンして分布と失敗率を確認する。
6. **シードス윕を実行**（パターン4）の数値を報告する。

## パターン

### 1. RNG にシードを設定

```python
import random
rng = random.Random(seed)        # a dedicated instance, never the module-level random.*
room_count = rng.randint(5, 12)
sub = random.Random(rng.getrandbits(64))   # derive a child stream per system or per chunk
```

エンジン対応: Godot 4.7 `var rng := RandomNumberGenerator.new(); rng.seed = s` (保存データ`rng.state`を読み込むことで、シーケンスの途中から継続); Unity `new Unity.Mathematics.Random(seed)` (非ゼロの`uint`) または `new System.Random(seed)`. 生成時に`UnityEngine.Random.InitState`を避ける: すべてのスクリプトが1つのグローバルジェネレータにシードを共有するため。レイアウト、アイテム、装飾などのシステムごとに子シードを導出するようにし、装飾のロールを追加してもレイアウトが再シャッフルされないようにする。

### 2. 自分が所有するPRNGのシーケンス

```python
class SplitMix64:
    """Tiny PRNG whose sequence you own: same seed, same numbers, on every version."""
    MASK = (1 << 64) - 1

    def __init__(self, seed: int):
        self.state = seed & self.MASK

    def next_u64(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & self.MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        return z ^ (z >> 31)

    def below(self, n: int) -> int:            # 0 <= result < n, without modulo bias
        limit = self.MASK - (self.MASK + 1) % n
        while (x := self.next_u64()) > limit:
            pass
        return x % n

# Pin the first outputs in a test so a refactor cannot change every shared seed.
rng = SplitMix64(0)
assert [rng.next_u64() for _ in range(3)] == [
    0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
```

シードがエンジン、実行時、ライブラリの更新に耐性を持つ必要がある場合（毎日チャレンジ、シードのみのセーブ、クロスプラットフォーム共有シード）に使用する。C#に`ulong`またはGDScriptに同じ算術を移植する際は注意: GDScript `int`は符号付き64ビット値であり、シフトや比較は無符号として行う。

### 3. 重み付きドロップテーブル

```python
def weighted_pick(rng, table):           # table: list of (item, weight); weights are relative
    total = sum(w for _, w in table)
    roll = rng.uniform(0, total)
    upto = 0.0
    for item, w in table:
        upto += w
        if roll < upto:
            return item
    return next(i for i, w in reversed(table) if w > 0)  # roll == total (float edge)
```

標準関数も同様: Python `rng.choices(items, weights)`, Godot `rng.rand_weighted(PackedFloat32Array(weights))` (インデックスを返す)。純粋なロールは連続性を生む；確実な確率を確保するには、バグやピティタイマー(`references/dungeon-generation.md`)を使用する。

### 4. シードスweep（決定性、接続性、分布）

```python
import hashlib, json, random, statistics

def sweep(generate, seeds=range(200), spawn=None):
    """generate(rng) -> grid (0 wall, 1 floor, solid border). Prints and returns a report."""
    bad, ratios, digests = [], [], set()
    for seed in seeds:
        grid = generate(random.Random(seed))
        if grid != generate(random.Random(seed)):
            bad.append((seed, "not deterministic"))
            continue
        floor = [(x, y) for y, row in enumerate(grid) for x, v in enumerate(row) if v]
        if not floor:
            bad.append((seed, "no floor"))
            continue
        start = spawn(grid) if spawn else floor[0]
        if len(reachable_floor(grid, start)) != len(floor):   # from dungeon-generation.md
            bad.append((seed, "unreachable floor"))
        ratios.append(len(floor) / (len(grid) * len(grid[0])))
        digests.add(hashlib.sha1(json.dumps(grid).encode()).hexdigest())
    report = {"seeds": len(seeds), "failure_count": len(bad), "failures": bad[:10],
              "distinct_maps": len(digests),
              "floor_ratio": (min(ratios), statistics.median(ratios), max(ratios)) if ratios else None}
    print(report)
    return report

# report = sweep(lambda rng: drunkard(40, 30, rng)); raise SystemExit(report["failure_count"] > 0)
```

別々のプロセスで2回実行し、ハッシュ値を比較する：これにより、ハッシュがランダムにセットの順序を決定するほか、プロセスごとの状態がキャッチできる。ゲームに必要なチェック（危険地帯にスポーンしていない、エキットが到達可能、キーがそのドアの前にある）を、さらに`bad.append`として追加する。

## 確認する

1. 少なくとも200のシードに対してシードスweepを実行：失敗がないこと、および`distinct_maps`がシード数に近いこと（低い数は、シードが生成器に到達していないことを意味する）。
2. 新しいプロセスで再実行（`PYTHONHASHSEED`は通常、実行ごとに異なる）し、同じシードに対して同じハッシュ値が得られるか確認する。
3. シードが共有または保存されている場合、PRNGの最初の出力をテスト（パターン2）でピン留める。
4. エンジン側の生成器については、ヘッドレステストにスweepを移植（Godot：`godot-gdscript-headless-testing`を参照）し、同じレポートを出力する。
5. ユーザーにいくつかの名前付きシードをプレイしてもらい、不自然、同じく、不公正に感じたマップをシードとともに報告してもらい、それを再実行できるようにする

## 注意事項

- **生成中にグローバルRNG** が呼び出し順序が変更された瞬間、世界が再現不可能になる。
- **文字列のセットまたは辞書を繰り返す**（Python `rng.choice(list(some_set))`)はプロセスごとにハッシュランダム化のため順序が変わる。まずソートを行う。
- **更新後に一致しなくなるシード** Pythonは各バージョンで`random()`を保証する（`randint`または`choice`は保証しない）.NETは`System.Random`が主要バージョン間で変化する可能性を示し、GodotはPCG32を実装詳細と呼んでいる。自前でPRNG（パターン2）を提供するか、生成結果を保存するようにする。
- **すべてに1つのストリーム**: 1つのデコレーションロールを追加すると、その後のすべての部屋がリシェイフされる。システムごとに子シードを導出する。
- **相関するノイズフィールド**: 同一のシードとオフセットによる標高および湿度が、バイオームを帯状に並べる。各フィールドを再シードまたはオフセットする。
- **オクターブの合計が範囲外**: 振幅の合計を割り、ライブラリの範囲を知る（FastNoiseLiteおよび`noise.snoise`は-1〜1、`Mathf.PerlinNoise`は0〜1）。
- **整数座標におけるフラットノイズ**: パーリンノイズは格子点で0であるため、整数タイル座標での原始`noise(x, y)`は定数となる。非整数の周波数でスケーリングし、FastNoiseLiteが`frequency`（デフォルト0.01）を適用する。
- **接続性チェックなし**: 隔離された部屋や洞窟。スポーンポイントからフロードフィルを行い、拒否または再接続し、スムージング処理後に再チェックを行う。スムージングが領域を分割する可能性がある。
- **制限なしの配置ループ**（「Nつの部屋が収まるまで繰り返す」）は、小さなグリッドでは無限ループする可能性がある。試行回数を上限に設定し、部屋数を減らすことにする。
- **すべての実行でWFCに矛盾がある** は通常、非対称隣接ルールを意味する：BがAの東側に座ることができるならば、AがBの西側に座できるようにしなければならない。

## 参考資料

- `references/dungeon-generation.md`：ルームやコルダの実装時に読む、BSP、ドランカーの散歩、セルラー・ケイブ、ウェーブ関数の崩壊、`reachable_floor`フロアフィル、またはバッグとピティの分布。Pythonの実装はリポジトリでテストされている。
- `references/noise.md`：地形やバイオームの構築時に読む：頻度、オクテート、再分配、リッジとテラス、2フィールドバイオーム検索、島の形状化、散在配置、そしてシームレスなラップアラウンド。

## 関連 Skills

- `roguelike`、`survival-crafting`：生成の種類とタイミングを決定するジャンル。
- `level-design`: 生成されたペースが作者の意図に一致し、キー順のチェックを行う
- `godot-tilemap`, `unity-tilemap-2d`: グリッドを描画；`game-ai`: その上でのパスファインディングを行う
- `save-systems`: シードとジェネレーターのバージョン、または生成結果を保存する

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- Python `random`: あるシード（https://docs.python.org/3/library/random.html#notes-on-reproducibility）に対して、`random()`だけがバージョン間で繰り返し保証される
- .NET `System.Random`: アルゴリズムは重大バージョンアップで変更される可能性がある（https://learn.microsoft.com/en-us/dotnet/api/system.random）
- Godot 4.7 `RandomNumberGenerator`: 今日のPCG32は実装詳細として記述されている；`rand_weighted`が存在する；`FastNoiseLite.frequency`は0.01（https://github.com/godotengine/godot/blob/4.7-stable/doc/classes/RandomNumberGenerator.xml）としてデフォルト値となる
- シードスキャンとSplitMix64出力はPython 3.12で実行された
