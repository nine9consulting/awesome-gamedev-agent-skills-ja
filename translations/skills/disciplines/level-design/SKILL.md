<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# レベル設計

レベルとは、空間を通じて提供される意図された体験の連続である。順序は以下の通り：キャラクターのサイズを測定し、基本形状でブロックアウトを行う、達成可能性とペースを確認し、プレイヤーのプレイテスト報告を得、最後に装飾を行う。このスキルはGodot 4.7チェックに耐えられるエンジン中立性を持つ。グリッドを塗りつぶすのは`godot-tilemap`または`unity-tilemap-2d`；レイアウトの生成は`procedural-gen`である。

## 使いどころ

- レベルの構造を計画：重要な経路、オプションブランチ、ゲート順序、遭遇、およびメカニクスが教えられるかテストされるかの場所を決定する。
- ブロックアウトを作成し、すべての必須ジャンプおよびゲートが可能であるかを確認する。
- プレイヤーが混乱したり、興味を失ったり、ソフトロックするレベルを検討する。

**このスキルではない：** レイアウト生成器およびダンジョンアルゴリズム (`procedural-gen`), ジャンプおよび移動チューニング (`platformer`、エンジンの移動スキル), 敵の行動 (`game-ai`), カメラのフレーム (`camera-systems`).

## コアワークフロー

1. **ゲームのメトリクスを測定するが、記憶からではなく。** プレイヤーのスクリプトから移動定数を読み取り、ジャンプ測定（パターン1）を実行して実際の頂点、到達点および空中時間を得る。すべてのギャップ、レッド、コルリドーをその単位でサイズ化する。
2. **全体のレベルをブロックアウトする** 未テクスチャ化のプリミティブを真のスケールで使用：Godot `CSGBox3D` および仲間たちに`use_collision`をオン、Unity ProBuilder (`com.unity.probuilder`), Unreal Modeling Mode、または2Dのシンプルグレイタイルセットを使用。CSG はプロトタイピングにのみ使用；`bake_static_mesh()`および`bake_collision_shape()`で焼き込みを実行して配布前に使用する。
3. **部屋のグラフを書く** (ルーム、エキスト、各エキストが何を必要とするか、各ルームが何を提供するか) およびレベルに隣接するビートリスト。これらは、以下のチェックが読み取る小さなデータファイルである。
4. **重要な経路を配置し、その後、ゴールドパスを配置する** (プレイヤーが最も多く取るルート) に加え、オプションのブランチが再接続するもの。
5. **ペースと教える**の強度は、それぞれのピークの前に休息を取る锯齿波のように上昇する。各メカニズムは、失敗が簡単な場所で最初に登場し、その後プレッシャー下で現れる。
6. **意図を持ってゲートを設定**を使用する際のキー、スキル、一方向のドロップ。光、進行線、ランドマークを使って案内し、壁に頼らない。
7. **チェックを実行**（「確認」を参照）、ブロッキングを修正し、その後にユーザーに特定の質問を伴ってプレイテストを依頼する。
8. **最後に衣装を着ける**、および幾何学の変更後、チェックを再実行する。

## パターン

### 1. 実際のジャンプを測定（ヘッドレス）

```gdscript
# tools/measure_jump.gd: godot --headless --path . --script res://tools/measure_jump.gd
# Runs the real player scene on flat ground with run + jump held and prints the reach.
extends SceneTree

const PLAYER := "res://player.tscn"            # the game's player scene
const RUN := &"move_right"
const JUMP := &"jump"

func _initialize() -> void:
    var ground := StaticBody2D.new()
    var shape := CollisionShape2D.new()
    shape.shape = WorldBoundaryShape2D.new()     # infinite floor at y = 0, normal up
    ground.add_child(shape)
    root.add_child(ground)
    var player: CharacterBody2D = load(PLAYER).instantiate()
    player.position = Vector2(0, -64)
    root.add_child(player)
    for i in 30:                                 # let the player land and settle
        await physics_frame
    Input.action_press(RUN)
    for i in 30:                                 # reach full run speed
        await physics_frame
    var start := player.position
    Input.action_press(JUMP)
    var apex := 0.0
    var ticks := 0
    var airborne := false
    while ticks < 600:
        await physics_frame
        ticks += 1
        apex = maxf(apex, start.y - player.position.y)
        if not player.is_on_floor():
            airborne = true
        elif airborne:
            break                                # landed back on the same height
    Input.action_release(JUMP)
    Input.action_release(RUN)
    var dt := 1.0 / Engine.physics_ticks_per_second
    print("JUMP apex=%.1f distance=%.1f airtime=%.3fs" % [apex, player.position.x - start.x, ticks * dt])
    quit(0 if airborne else 1)
```

ジャンプを保持することで、完全なジャンプを測定し、コントローラーが高さを変化できる場合、1ターン後にリリースすることで短いジャンプを測定できる。式`h = v² / 2g`および`d = run_speed * 2v / g`は理想のアーカイブに過ぎず、コントローラーが`RUN_SPEED` 240、`JUMP_VELOCITY` 42及び重力980の場合、紙上および実際の測定値で90 pxおよび206 pxが得られ、測定された93.6 pxの頂点および212 pxの到達距離が得られ、これは固定ステップが整数ターンで積分されるためである。落下時の重力、空気中加速度、コライダーの幅、着地時の高さがすべて、その数値を再び変化させる。必要なギャップは測定された到達距離の約0.7、選択的な課題用のギャップは約0.95を維持する。3Dの場合、`StaticBody3D`、`WorldBoundaryShape3D`および`CharacterBody3D`を代入する。

### 2. ペースをデータとして、チェックを行う

```gdscript
# Author the level as beats with an intended intensity (0..1), then check the curve.
const BEATS := [
    { "room": "entry",      "type": "teach",   "intensity": 0.1 },
    { "room": "hall_1",     "type": "combat",  "intensity": 0.5 },
    { "room": "vista",      "type": "rest",    "intensity": 0.1 },  # breather + reward
    { "room": "gauntlet",   "type": "combat",  "intensity": 0.8 },
    { "room": "save_room",  "type": "rest",    "intensity": 0.2 },  # before the boss
    { "room": "boss",       "type": "climax",  "intensity": 1.0 },
]

# Returns the pacing problems in a beat list; empty means it passes.
func pacing_problems(beats: Array, high := 0.7, max_high_run := 2) -> PackedStringArray:
    var problems := PackedStringArray()
    var run := 0
    for i in beats.size():
        var beat: Dictionary = beats[i]
        run = run + 1 if beat["intensity"] >= high else 0
        if run > max_high_run:
            problems.append("%s: %d high-intensity beats in a row" % [beat["room"], run])
        if beat["type"] == "climax" and (i == 0 or beats[i - 1]["type"] != "rest"):
            problems.append("%s: no rest beat right before the climax" % beat["room"])
    if not beats.is_empty() and beats[0]["type"] != "teach":
        problems.append("%s: the level does not open with a teach beat" % beats[0]["room"])
    return problems
```

閾値はユーザーのゲームの出発点となる。スポーン密度と音楽の強度を同じテーブルから制御し、構築されたレベルが計画と一致することを実現する。

### 3. ゲートとクリティカルパス（小さなグラフ）

```gdscript
# Model the level as rooms + gated connections. Validate that the goal is
# reachable with the keys/abilities the player can actually obtain in order.
const ROOMS := {
    "entry":   { "exits": [ { "to": "hall_1" } ] },
    "hall_1":  { "exits": [ { "to": "vista", "needs": "double_jump" },
                            { "to": "side_room" } ] },           # optional branch
    "side_room": { "exits": [ { "to": "hall_1" } ], "grants": "double_jump" },
    "vista":   { "exits": [ { "to": "boss", "needs": "red_key" } ] },
}

# Search (room, held keys) states: keys from mutually exclusive one-way branches
# must not be combined. Keys are never consumed and doors never re-lock; model
# consumable keys as counts and persistent door changes as additional state.
# States grow exponentially with distinct keys; fine for hand-built room graphs.
func goal_reachable(rooms: Dictionary, start: String, goal: String) -> bool:
    var pending: Array[Dictionary] = [{"room": start, "keys": {}}]
    var visited := {}                             # "room|sorted keys" -> true
    while not pending.is_empty():
        var state: Dictionary = pending.pop_back()
        var room: String = state["room"]
        var have: Dictionary = state["keys"].duplicate()
        var info: Dictionary = rooms.get(room, {})
        var grant = info.get("grants")
        if grant != null:
            have[grant] = true
        var names := PackedStringArray(have.keys())
        names.sort()
        var id := room + "|" + ",".join(names)
        if visited.has(id):
            continue                              # cycles stop only at an equivalent state
        visited[id] = true
        if room == goal:
            return true
        for exit in info.get("exits", []):
            var open: bool = not exit.has("needs") or have.has(exit["needs"])
            if open:
                pending.append({"room": exit["to"], "keys": have})
    return false
# goal_reachable(ROOMS, "entry", "boss") is FALSE for the table above: no room
# grants "red_key". That is exactly the soft-lock this check exists to catch.
```

出口は片側のみ：通常のドアは両方向を記述し、落下は一方のみを記述する。また、プレイヤーがスタート地点またはセーブポイントに戻れるすべてのルームに対して、`goal_reachable`を呼び出す必要がある。レベルがプレイヤーを閉じ込めない場合、片側の落下が死端に落ちることを許さない。

## 確認する

1. **到達可能性：**実行  `goal_reachable`ヘッドレステストでゴールをスタートする(フォロー) `godot-gdscript-headless-testing`) と、各片道ドロップの着陸ルームからセースまたは出口まで戻ってからさらに。 何でも  `false`何よりもまず修正できるソフトロックです。
2. **メトリクス：** すべての移動変更後にパターン1を実行する。ブローカットに記載された各ギャップおよびレッドを確認し、臨界パスにおける達成距離の約0.7を超えるものは、理由を明確にしなければならない。
3. **ペース：** `pacing_problems(BEATS)`が空返りする、または残りの各行はユーザーに説明できる意図的な選択である。
4. **プロキシによるプレイヤー試験** プレイヤーを観察できないため、ユーザーに具体的な報告を求める。たとえば："スタートからボスまでを手助けなしでプレイし、どこで進むのが不安だったか、3回以上失敗したジャンプ、苦痛に感じた部屋、そしてプレイ時間の長さを教えてください。" その報告をルームグラフにマッピングし、ブローカットを修正する。アートは修正しない。

## 注意事項

- **プレイ前に衣装を整える** 未検証ブローカット上のアートは、レイアウトで最も変更されやすい作業であり、最もコストが高い。
- **式から得られるメトリクスのみ** 理想的なアーカーは、ステップ、落下重力、コライダーに応じて実際の達成距離を過大または過小評価する。実際のコントローラーを測定する。
- **接続性は確認しているが順序は確認していない** フlood fillは、鍵が自室の門の後ろに残っている状態ですべての部屋が接続されていると示すが、保持鍵を追跡する必要がある。パターン3がそのようにしている。
- **両方向のエッジは単一方向として記述** （または逆）レベルがプレイヤーを閉じ込める場合にチェックを通過させ、閉じ込まない場合にチェックを失敗させる。各エキストをプレイヤーが実際に使えるように記述する。
- **フラットなペース** 壁に沿った戦闘または壁に沿った静けさはプレイヤーを麻痺させる。交替し、クライマックスの前に休息とセーブを設ける。
- **メカニクスをテストしてから教えること** ハザードに初めて出会うとき、安全な状態でなければならない。
- **壁によるガイド** ロストプレイヤーは通常、視界、光、またはランドマークが必要であり、障壁は不要である。
- **片側のみの落下を、標識なしで実現** ストランドやプレイヤーに驚きをもたらす。逆転不可の動きを事前に伝える。
- **ジェネレータが期待されるペースの設計** 生成は多様性をもたらすが、意図をもたらさない。多様性は`procedural-gen`で、意図が必要なビートは作者が作成する。

## 参考資料

- `references/pacing-and-flow.md`：緊張曲線の設計時、新しいメカニズムの導入・発展・転換・検証のループ設計時、ゲートツールの選定時、プレイヤーを2Dまたは3D空間に導く時、またはブロックアウトレビューの際。

## 関連 Skills

- `platformer`：ジャンプ調整によって得られるメトリクス；変化後は再測定を行う。
- `procedural-gen`：作者が設計した構造を補完するレイアウトの生成。
- `godot-tilemap`、`unity-tilemap-2d`：2Dグリッドの塗りつぶし。
- `game-ai`：空間をナビゲートする敵；`camera-systems`：プレイヤーが見える範囲。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- Godot4.7:  `CSGShape3D`ドスが言う  CSG重要な存在である  CPUコストはプロトタイピングのためのものです。  `bake_static_mesh()`そして  `bake_collision_shape()`静的リソースにしてください(https://github.com/godotengine/godot/blob/4.7-stable/modules/csg/doc_classes/CSGShape3D.xml)
- Godot 4.7.2 ヘッドレス環境でのジャンプ測定、ペースチェック、到達可能性チェックが実行された
