<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# カード効果の解決および構造（深さ）

`SKILL.md`の詳細。エンジンネutralな偽コード。カード効果の解決方法、トリガーのスタック、およびデッキ構成がゲームに与える影響をモデル化。

コンテンツ：
1. 効果をデータとしてとし、インタープリターを用いる
2. 解像度キューまたはスタック
3. トリガーとキーワード
4. ターゲティング
5. デッキビルダーと構築
6. シャッフルの公平性と各エンジンのRNG呼び出し
7. マナとリソースのカーブ

## 1. 効果をデータとしてとし、インタープリターを用いる

**操作**の小さな語彙を定義する。すべてのカードはそれらのリストである。カードを追加する際にはデータを追加し、コードを追加しない。これによりカードはテスト可能になり、各カードごとのスパゲッティを防ぐ。

```python
# A handful of ops cover most card games. Extend deliberately.
OPS = {
    "damage":     lambda fx, ctx: deal_damage(ctx.target(fx), fx["amount"]),
    "heal":       lambda fx, ctx: heal(ctx.target(fx), fx["amount"]),
    "draw":       lambda fx, ctx: ctx.owner.draw(fx["amount"]),
    "gain_res":   lambda fx, ctx: add_resource(ctx.owner, fx["amount"]),
    "summon":     lambda fx, ctx: summon(ctx.owner, fx["unit_id"]),
    "buff":       lambda fx, ctx: add_modifier(ctx.target(fx), fx["mod"]),
    "destroy":    lambda fx, ctx: move_to_discard(ctx.target(fx)),
}
def resolve_effect(fx, ctx):
    OPS[fx["op"]](fx, ctx)
```

## 2. 解像度キュー／スタック

効果が他の効果を引き起こす可能性があるとき(e.g. 「被造物が死んだとき、カードを引こう」と、明確な構造を通じて解決し、秩序が決定論的となる。

- **キュー (FIFO):**の効果は追加順に解決される。シンプルなゲームでは直感的である。
- **スタック (LIFO):**が最も最近追加された効果が最初に解決される — これはカードゲームで「応答」をモデル化する方法（最後に言ったことから始まる）である。どちらかを選択し、それを明記する。

```python
# Stack model (pseudocode): pushing during resolution lets responses resolve first.
stack = []
def push_effect(fx, ctx): stack.append((fx, ctx))
MAX_PUSHES = 100                       # per player action; stops A-triggers-B-triggers-A loops
def resolve_stack():
    pushes = 0
    while stack:
        fx, ctx = stack.pop()          # LIFO: last in resolves first
        resolve_effect(fx, ctx)        # may push more (triggers) -> they resolve next
        pushes += 1
        if pushes > MAX_PUSHES:
            stack.clear(); log("trigger loop stopped", fx); break
```

同時性のルールを事前に決定する：複数のトリガーが同時に発動した場合、一定のルール（アクティブプレイヤーから順に、その後タイムスタンプで）で順序を決めて、結果を再現可能にする.

## 3. トリガーとキーワード

- **トリガー：** 「X が起こったとき、Y を実行」（プレイ中、死亡時、描画時、ターンの開始／終了）イベントにリスナーを登録；イベントが発火したとき、トリガーされた効果をキュー／スタックに積み上げます.
- **キーワード：** で名前付き、再利用可能な能力 (e.g：タント／ガード、ライフステール、ポイズン／DoT、シールド) を実装し、それぞれをマーカーまたはトリガーとして1回だけ実装し、カードにタグを付けてください — 1枚のカードごとに再実装しないでください.

```python
# Event bus (pseudocode): triggers subscribe; effects fire when the event is published.
on("creature_died", lambda ev: [push_effect(t, ctx_for(t)) for t in triggers_for("on_death", ev)])
```

## 4. 目標設定

- ターゲットの解決は解決の瞬間（またはプレイ時、ルールに従って）に行い、**validate** してください — ターゲットがゾーンを離れたり、死んでいたりする可能性があります；「フェイズ」の振る舞いを定義してください.
- カードのプレイを **atomic** してください：コストと合法なターゲットをまず検証し、その後支払いと確定を行います。キャンセルまたは不合法なプレイは、ゾーンを元の状態に戻す必要があります.

## 5. デッキビルダーと構築されたデッキ

| | 構築 (TCG/CCG) | デッキビルダー（プレイ中に） |
|---|---|---|
| デッキが構築された | ゲーム開始前、コレクションから | プレイ中のドラフトまたはカード購入時 |
| ばらつき | マュルギアン、引牌順序 | 各「シャッフル」で増えるデッキのリシャッフル |
| 力の成長 | 固定デッキ | デッキが薄れたり増えること；プレイ中にコマボが出現 |
| 継続性 | 収集＋デッキリスト | ラン状態に加え、アンロックのプロフィール |

ローグライクデッキビルダーにおいて、デッキ *is* を構築する：中間の進行中にカードを追加・削除することは、プロセスの核となる。実行状態はメタコレクションと分離すべき（参照 `save-systems`）；実行マップ（戦闘、エリート、商店、休息、イベントの経路）および勝利後の難易度ランクは、一般的なローグライクゲームと同様に機能するが、デッキ自体がキャラクターのシートとなる。

## 6. シャッフルの公平性と一貫性

- 正しい**フィッシャー・ヤース**シャッフルを使用する。よく使われる手動シャッフルの2パターンはバイアスがある：ランダム*比較器*(`sort(cmp=random)`)でのソート、および各インデックスを任意のインデックス`0..n-1`と交換する（`0..i`と交換する）パターン。これらはデッキの順序をいくつかの可能性が高くなるようにする。
- 使用するRNG呼び出しの範囲規約に注意（下表参照）。`j`を`0..i-1`から`0..i`に選ぶと、サトロのアルゴリズムが得られ、カードが場に残る場合がなくなるが、これはバイアスがある：
- 再現可能な実行、リプレイ、または決定論的なアンダーオーバーを実現する場合は、RNG をシードし、実行とともに生成器の **状態**（シードだけではなく）を保存してくださいので、再読み込み時に同じシーケンスが継続されます.
- 小さな状態のPRNGは、大きなデッキ（52枚のカードは約2^226の順列を持つ；64ビットの状態は最大2^64まで到達）のすべての順列に到達できない。ゲームではこれで十分だが、お金や大会で「すべてのシャッフルが等しく確率を持つ」という保証を約束する場合に問題になる。
- デジタルゲームでは、プレイヤーは真のランダムを「ストリック」と感じます。一部のゲームでは、*ピティ* / スムージングシステム (e.g) を使用し、必要なリソースが出現するまでの期間を制限しています。意図的に決定し、バランス計算に反映してください.

```python
def shuffle(cards, rng):                 # Fisher–Yates
    for i in range(len(cards) - 1, 0, -1):
        j = rng.int_inclusive(0, i)      # j in 0..i, both ends included
        cards[i], cards[j] = cards[j], cards[i]
```

| エンジン | シード可能な生成器 | `0..i`に含まれる整数 | ビルトインシャッフル |
|--------|--------------------|-----------------------------|------------------|
| Godot 4.7 | `RandomNumberGenerator` (`seed`, `state`) | `rng.randi_range(0, i)` | `Array.shuffle()` は **グローバル** シードを使用し、インスタンスのシードとは異なります |
| Unity 6.3 | 1回の実行あたり`System.Random`または`Unity.Mathematics.Random` | `rnd.Next(0, i + 1)` / `UnityEngine.Random.Range(0, i + 1)`（最大を除く） | none |
| Phaser 4 | `new Phaser.Math.RandomDataGenerator([seed])` (`state()`) | `rnd.between(0, i)` | `rnd.shuffle(array)` (そのジェネレーターを使用) |

`UnityEngine.Random` はグローバルなジェネレーターであり、他の部分（パーティクル、AIなど）がそれを呼び出すと値が消費され、再現（リプレイ）が不可能になる。デッキには独自のジェネレーターインスタンスを提供すべきである。

## 7. マナ／リソース曲線

- **リソース曲線**（Nターンまでに使える金額）のパワーレベル。初期段階では安価なカードを、後期では高価な報酬を採用する。
- デッキの**コスト配分**（「カーブ」と呼ばれる）は一貫性を決定する：トップに偏りすぎると初期行動ができないし、安価すぎるならエネルギーが尽きる。コストとパワーバランスを調整し、コストの高いカードが確実に大きな影響を与えるようにし、稀なカードがルールを変えるようにする。
