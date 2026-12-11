<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 実用例：守備AI、村人ニーズ、ハイブリッドエージェント

コンテンツ：
1. 敵の警戒：パトロールと戦闘行動ツリー (`Patrol`, `AttackTarget`, `GuardAgent`)
2. 村人ニーズ：ユーティリティAI
3. ハイブリッド：選択をユーティリティAIに委任するBTの葉 (`UtilitySelectorNode`)

このスキルによるBT実行とユーティリティスコアの組み立てを実際のエージェントに構築するための3つのテンプレート。これらの型がすでにプロジェクトに存在していると仮定する。移動と攻撃の葉をエンジンのトランスフォーム、ナビゲーション、戦闘にバインドする。

## 1. 敵対者守備 — パトロール → 戦闘行動木

伝統的な守備AI：プレイヤーを発見するまでパトロールポイントを巡り、その後プレイヤーに近づき、冷却期間を経て攻撃し、プレイヤーが逃げた場合に再びパトロールに戻る。コアが約束した2つの追加葉がこれで完成する。

```csharp
// Patrol: walk a waypoint ring, pausing at each. Always Running (a patrol never "finishes").
public sealed class Patrol : Leaf
{
    private readonly Vector2[] _points;
    private readonly float _speed, _pause;
    private int _i;
    private float _waited;

    public Patrol(Vector2[] points, float speed = 3f, float pause = 1f)
    { _points = points; _speed = speed; _pause = pause; }

    public override Status Tick(Blackboard bb, float dt)
    {
        var pos = bb.Get<Vector2>("position");
        var goal = _points[_i];
        if ((goal - pos).magnitude > 0.2f)
        {
            bb.Set("position", pos + (goal - pos).normalized * _speed * dt);
            return Status.Running;
        }
        _waited += dt;                                  // reached a waypoint: pause, then advance
        if (_waited >= _pause) { _waited = 0f; _i = (_i + 1) % _points.Length; }
        return Status.Running;
    }

    public override void Reset() => _waited = 0f;
}

// AttackTarget: one swing. Wrap in a Cooldown decorator to rate-limit (see the assembly below).
public sealed class AttackTarget : Leaf
{
    public override Status Tick(Blackboard bb, float dt)
    {
        if (!bb.TryGet<IDamageable>("target", out var target)) return Status.Failure;
        target.ApplyDamage(10f);
        return Status.Success;
    }
}
```

構築し、実行します。認識システムは黒板に `targetPos`/`target` を書き込み、ツリーはただ *決定* だけを行います。

```csharp
public sealed class GuardAgent
{
    private readonly BehaviorTree _tree;
    private readonly Blackboard _bb = new();
    private float _decisionTimer;
    private const float TickRate = 1f / 10f;             // decide at 10 Hz, not every frame

    public GuardAgent(Vector2[] patrolRoute)
    {
        _tree = new BehaviorTree(
            new ReactiveSelector()                       // reactive: seeing the player preempts patrol
                .Add(new ReactiveSequence()              // --- combat branch (higher priority) ---
                    .Add(new CanSeeTarget(sightRange: 12f))          // re-checked every tick
                    .Add(new MoveToTarget(speed: 6f, arriveRadius: 1.5f))
                    .Add(new ForceSuccess().Wrap(new Cooldown(0.8f).Wrap(new AttackTarget()))))
                .Add(new Patrol(patrolRoute)),           // --- fallback ---
            _bb);
    }

    // Call every frame; the tree itself only ticks on the decision cadence.
    public void Update(float dt, PerceptionResult perception)
    {
        _bb.Set("position", perception.SelfPos);
        if (perception.SeesPlayer) { _bb.Set("targetPos", perception.PlayerPos); _bb.Set("target", perception.Player); }
        else _bb.Remove("targetPos");

        _decisionTimer += dt;
        if (_decisionTimer < TickRate) return;
        _tree.Tick(_decisionTimer);
        _decisionTimer = 0f;
    }
}
```

## 2. ビルジャーアイテム — ユーティリティAI

行動が競合する *必要なもの* によって駆動される場合、ユーティリティAIの方が適している。村人たちは飢え、疲労、社会的ニーズを評価し、最も望ましい行動を実行する。

```csharp
UtilityEvaluator BuildVillagerBrain()
{
    // Each action: weight * combined considerations (all 0..1). Curves shape the "want".
    var eat = new UtilityAction("Eat") { Weight = 1.2f }
        .With(new Consideration("hunger", bb => bb.Get<float>("hunger01"),
                                 t => Curves.Sigmoid(t, k: 10f, mid: 0.5f)))     // want food as hunger rises
        .With(new Consideration("hasFood", bb => bb.Get<float>("food01"), Curves.Linear));

    var sleep = new UtilityAction("Sleep") { Weight = 1f }
        .With(new Consideration("fatigue", bb => bb.Get<float>("fatigue01"),
                                 t => Curves.Quadratic(t)))                       // only strong when very tired
        .With(new Consideration("isNight", bb => bb.Get<float>("night01"), Curves.Smoothstep));

    var socialize = new UtilityAction("Socialize") { Weight = 0.8f }
        .With(new Consideration("lonely", bb => bb.Get<float>("loneliness01"), Curves.Linear))
        .With(new Consideration("friendsNear", bb => bb.Get<float>("friendsNear01"), Curves.Smoothstep));

    var work = new UtilityAction("Work") { Weight = 0.7f }
        .With(new Consideration("daytime", bb => bb.Get<float>("day01"), Curves.Smoothstep))
        .With(new Consideration("notTooTired",
              bb => 1f - bb.Get<float>("fatigue01"), Curves.Linear));            // inverted fact

    return new UtilityEvaluator().Add(eat).Add(sleep).Add(socialize).Add(work);
}

// Per decision step: pick and dispatch. Hysteresis stops the villager thrashing between near-ties.
void UpdateVillager(UtilityEvaluator brain, Blackboard bb)
{
    var choice = brain.SelectBest(bb, inertiaBonus: 0.05f);
    if (choice == null) return; // no available action; preserve the game's idle behavior
    Dispatch(choice.Name);      // route "Eat"/"Sleep"/... to your gameplay handlers
}
```

## 3. ハイブリッド — ベースAIが選択をユーティリティAIに委任するBT

両者の長所を融合：行動木はトップレベルの *構造と優先順位* を提供し、ユーティリティノードがブランチ内で *段階的なサブ選択*（対象、攻撃）を決定する。`UtilityEvaluator` を所有する葉ノードを介して、勝者に属する `Behavior` のサブツリーを実行する。

```csharp
// A BT leaf that scores utility actions and ticks the chosen action's Behavior subtree.
public sealed class UtilitySelectorNode : Leaf
{
    private readonly UtilityEvaluator _evaluator;
    private readonly float _inertia;
    private UtilityAction _running;

    public UtilitySelectorNode(UtilityEvaluator evaluator, float inertia = 0.05f)
    { _evaluator = evaluator; _inertia = inertia; }

    public override Status Tick(Blackboard bb, float dt)
    {
        var choice = _evaluator.SelectBest(bb, _inertia);
        if (choice != _running) { _running?.Behavior?.Reset(); _running = choice; }  // switched: clean up
        var s = _running?.Behavior?.Tick(bb, dt) ?? Status.Failure;
        if (s != Status.Running) Reset();             // the chosen subtree may be entered again
        return s;
    }

    public override void Reset() { _running?.Behavior?.Reset(); _running = null; }
}
```

```csharp
// Combat structured by a BT; "which attack" chosen by utility each tick.
var attackChoice = new UtilityEvaluator()
    .Add(new UtilityAction("Melee")  { Weight = 1f, Behavior = new MeleeCombo() }
        .With(new Consideration("close", bb => Curves.InverseLerp01(bb.Get<float>("distToPlayer"), 6f, 1f), Curves.Smoothstep)))
    .Add(new UtilityAction("Ranged") { Weight = 1f, Behavior = new FireVolley() }
        .With(new Consideration("far",  bb => Curves.InverseLerp01(bb.Get<float>("distToPlayer"), 2f, 14f), Curves.Smoothstep))
        .With(new Consideration("ammo", bb => bb.Get<float>("ammo01"), Curves.Linear)));

var hybrid = new BehaviorTree(
    new ReactiveSelector()
        .Add(new ReactiveSequence()                       // keeps re-checking sight while attacking
            .Add(new CanSeeTarget(12f))
            .Add(new UtilitySelectorNode(attackChoice)))   // BT picks "engage"; utility picks how
        .Add(new Patrol(route)),
    blackboard);
```

このレイヤリングは戦闘AIの推奨デフォルトです：「エンゲージ・ディスエンゲージ・パトロール」の読みやすくデバッグしやすいBTを維持し、ユーティリティAIが連続的なトレードオフを処理するようにします。ユーティリートセットを1つのブランチ内に小さく保つことで、スコアリングのコストを抑えることを推奨します。
